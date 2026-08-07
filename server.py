"""
server.py — ChristmanImageEngine
FastAPI backend. Same pattern as ChristmanVideoEngine.
Port: 8619
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

import uvicorn
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from core.jobs import create_job, get_job, update_job
from engine.cve_bridge import export_to_cve
from engine.image_engine import model_is_cached, run_image_job

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "data" / "output"
CLIENT_HTML = ROOT / "client.html"
LORA_DIR = ROOT / "models" / "loras"

app = FastAPI(title="ChristmanImageEngine API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class GenerateRequest(BaseModel):
    prompt: str
    negative: str = ""
    style: str = "steampunk"
    being: str = "vega"
    platform: str = "instagram"
    resolution: str = ""
    steps: int = Field(default=30, ge=10, le=60)
    cfg: float = Field(default=7.5, ge=1.0, le=20.0)
    seed: int = -1
    model: str = ""
    export_to_cve: bool = True


def _job_response(job) -> dict:
    out = None
    if job.output_path and os.path.isfile(job.output_path):
        out = f"/api/output/{os.path.basename(job.output_path)}"
    return {
        "job_id": job.id,
        "jobId": job.id,
        "status": job.status,
        "progress": round(job.progress, 1),
        "lines": job.lines,
        "output_url": out,
        "outputUrl": out,
        "cve_asset_path": job.cve_asset_path,
        "error": job.error,
    }


@app.get("/")
async def serve_client():
    if not CLIENT_HTML.exists():
        return {"status": "ok", "engine": "ChristmanImageEngine", "note": "client.html missing"}
    return FileResponse(
        str(CLIENT_HTML),
        media_type="text/html",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )


@app.get("/api/health")
async def health():
    try:
        import torch
        mps = torch.backends.mps.is_available()
    except Exception:
        mps = False

    lora_files = sorted(p.name for p in LORA_DIR.glob("*.safetensors")) if LORA_DIR.exists() else []

    return {
        "status": "ok",
        "engine": "ChristmanImageEngine",
        "version": "1.0.0",
        "device": "mps" if mps else "cpu",
        "port": 8619,
        "model_cached": model_is_cached(),
        "loras_available": lora_files,
        "cve_bridge": True,
    }


@app.post("/api/render")
async def start_render(req: GenerateRequest, bg: BackgroundTasks):
    if not req.prompt.strip():
        raise HTTPException(400, "Prompt is required.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    job_id = create_job(req.prompt)

    payload = {
        "prompt": req.prompt,
        "negative": req.negative,
        "style": req.style,
        "being": req.being,
        "platform": req.platform,
        "resolution": req.resolution,
        "steps": req.steps,
        "cfg": req.cfg,
        "seed": req.seed,
        "model": req.model,
        "export_to_cve": req.export_to_cve,
        "output_dir": str(OUTPUT_DIR),
    }

    bg.add_task(run_image_job, job_id, payload)
    return {"jobId": job_id, "job_id": job_id, "status": "queued"}


@app.post("/api/generate")
async def generate_alias(req: GenerateRequest, bg: BackgroundTasks):
    return await start_render(req, bg)


@app.post("/api/export-to-cve/{job_id}")
async def export_job_to_cve(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if not job.output_path or not os.path.isfile(job.output_path):
        raise HTTPException(400, "Job has no output image yet")

    try:
        exported = export_to_cve(job.output_path, job_id)
    except Exception as exc:
        raise HTTPException(500, str(exc)) from exc

    update_job(job_id, cve_asset_path=exported["cve_asset_path"])
    return exported


@app.get("/api/render/{job_id}/stream")
async def stream(job_id: str):
    async def events():
        seen = 0
        last_progress = -1.0
        for _ in range(600):
            job = get_job(job_id)
            if not job:
                yield f"event: fail\ndata: {json.dumps({'s': 'Job not found'})}\n\n"
                return
            while seen < len(job.lines):
                line = job.lines[seen]
                yield f"event: log\ndata: {json.dumps({'k': line['k'], 's': line['s']})}\n\n"
                seen += 1
            if job.progress != last_progress:
                yield f"event: progress\ndata: {json.dumps({'progress': job.progress})}\n\n"
                last_progress = job.progress
            if job.status == "done":
                out = None
                if job.output_path and os.path.isfile(job.output_path):
                    out = f"/api/output/{os.path.basename(job.output_path)}"
                payload = {"outputUrl": out, "cve_asset_path": job.cve_asset_path}
                yield f"event: done\ndata: {json.dumps(payload)}\n\n"
                return
            if job.status == "failed":
                yield f"event: fail\ndata: {json.dumps({'s': job.error or 'Generation failed'})}\n\n"
                return
            await asyncio.sleep(0.5)
        yield f"event: fail\ndata: {json.dumps({'s': 'Stream timeout'})}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@app.get("/api/jobs/{job_id}")
async def job_status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return _job_response(job)


@app.get("/api/render/{job_id}")
async def render_status(job_id: str):
    return await job_status(job_id)


@app.get("/api/output/{filename}")
async def serve_output(filename: str):
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(400, "Invalid filename")
    path = OUTPUT_DIR / filename
    if not path.is_file():
        raise HTTPException(404, "Output not found")
    return FileResponse(str(path), media_type="image/png", filename=filename)


if __name__ == "__main__":
    print("""
==================================================
  ChristmanImageEngine — TCAP's Own Image Engine
  The Christman AI Project · Luma Cognify AI
  Port 8619 · SDXL · Apple Silicon MPS
==================================================
""")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    LORA_DIR.mkdir(parents=True, exist_ok=True)
    uvicorn.run(app, host="127.0.0.1", port=8619)