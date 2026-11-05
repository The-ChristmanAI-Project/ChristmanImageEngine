"""
engine/image_engine.py — ChristmanImageEngine
TCAP's own image generation pipeline.
"""

from __future__ import annotations

import logging
import os
import random
from pathlib import Path

from core.jobs import append_line, update_job
from core.prompt_brain import PromptBrain
from engine.cve_bridge import export_to_cve
from engine.lora_registry import resolve_lora

logger = logging.getLogger("cie.engine")

DEFAULT_MODEL = "stabilityai/stable-diffusion-xl-base-1.0"

RESOLUTION_MAP = {
    "1080x1350": (1024, 1280),
    "1080x1080": (1024, 1024),
    "1920x1080": (1280, 768),
    "1080x1920": (768, 1280),
    "1200x628": (1280, 640),
}

PLATFORM_DEFAULTS = {
    "instagram": "1080x1350",
    "tiktok": "1080x1920",
    "linkedin": "1200x628",
    "facebook": "1200x628",
    "x": "1200x628",
    "clapper": "1080x1920",
}

_pipeline = None
_active_lora: str | None = None


def _get_device():
    forced = os.environ.get("CIE_DEVICE")
    if forced:
        return forced
    try:
        import torch
        if torch.backends.mps.is_available():
            return "mps"
    except Exception:
        pass
    return "cpu"


def _apply_lora(pipe, being: str, job_id: str, step) -> None:
    global _active_lora
    lora_path, weight = resolve_lora(being)
    if not lora_path:
        if _active_lora:
            try:
                pipe.unload_lora_weights()
            except Exception:
                pass
            _active_lora = None
        step(28, f"lora: none for being={being} (drop weights in models/loras/)")
        return

    key = f"{being}:{lora_path.name}"
    if _active_lora == key:
        step(28, f"lora: {lora_path.name} · weight {weight}", "ok")
        return

    try:
        if _active_lora:
            try:
                pipe.unload_lora_weights()
            except Exception:
                try:
                    pipe.unfuse_lora()
                except Exception:
                    pass
        pipe.load_lora_weights(str(lora_path))
        try:
            pipe.fuse_lora(lora_scale=weight)
        except Exception:
            pass
        _active_lora = key
        step(28, f"lora: loaded {lora_path.name} · weight {weight}", "ok")
    except Exception as exc:
        step(28, f"lora: failed to load {lora_path.name} — {exc}", "warn")


def _load_pipeline(model_id: str = DEFAULT_MODEL):
    global _pipeline
    if _pipeline is not None:
        return _pipeline

    try:
        import torch
        from diffusers import StableDiffusionXLPipeline
    except ImportError:
        raise ImportError(
            "diffusers and torch are required.\n"
            "Run: pip install diffusers transformers accelerate torch --break-system-packages"
        )

    device = _get_device()
    logger.info(f"[CIE] Loading {model_id} on {device}...")

    dtype = None
    try:
        import torch
        dtype = torch.float16 if device == "mps" else torch.float32
    except Exception:
        pass

    pipe = StableDiffusionXLPipeline.from_pretrained(
        model_id,
        use_safetensors=True,
        **({"torch_dtype": dtype} if dtype else {}),
    )
    pipe = pipe.to(device)

    try:
        pipe.enable_attention_slicing()
    except Exception:
        pass

    _pipeline = pipe
    logger.info(f"[CIE] Pipeline ready on {device}")
    return _pipeline


def model_is_cached(model_id: str = DEFAULT_MODEL) -> bool:
    try:
        from huggingface_hub import scan_cache_dir
        cache_info = scan_cache_dir()
        for repo in cache_info.repos:
            if model_id in repo.repo_id:
                return True
    except Exception:
        pass
    cache = Path.home() / ".cache" / "huggingface" / "hub"
    slug = model_id.replace("/", "--")
    return any(cache.glob(f"models--{slug}*"))


def run_image_job(job_id: str, payload: dict) -> None:
    def step(pct: float, msg: str, kind: str = "step"):
        update_job(job_id, progress=pct)
        append_line(job_id, kind, msg)

    def fail(msg: str):
        update_job(job_id, status="failed", error=msg, progress=100)
        append_line(job_id, "err", msg)

    output_dir = Path(payload["output_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)

    update_job(job_id, status="running", progress=2)

    brain = PromptBrain()
    enriched = brain.enrich(
        prompt=payload.get("prompt", ""),
        style=payload.get("style", "steampunk"),
        being=payload.get("being", "vega"),
        negative=payload.get("negative", ""),
    )

    step(8, f"brain: style={enriched['style_used']} being={enriched['being_used']}")
    step(12, f"→ {enriched['positive'][:100]}", "ok")
    if payload.get("negative", "").strip():
        step(13, "negative: custom terms merged with base guardrails", "ok")

    platform = payload.get("platform", "instagram")
    res_key = payload.get("resolution") or PLATFORM_DEFAULTS.get(platform, "1080x1350")
    width, height = RESOLUTION_MAP.get(res_key, (1024, 1024))
    step(14, f"resolution: {res_key} → {width}×{height} (SDXL native)")

    step(16, "engine: loading SDXL pipeline (first run downloads ~7GB, cached after)")
    try:
        pipe = _load_pipeline(payload.get("model") or DEFAULT_MODEL)
    except ImportError as exc:
        return fail(str(exc))
    except Exception as exc:
        return fail(f"Pipeline load failed: {exc}")

    step(24, f"engine: pipeline ready on {_get_device()}", "ok")
    _apply_lora(pipe, enriched["being_used"], job_id, step)

    seed = payload.get("seed", -1)
    steps = int(payload.get("steps", 30))
    cfg = float(payload.get("cfg", 7.5))

    if seed == -1:
        seed = random.randint(0, 2**31)

    step(32, f"generate: {steps} steps · cfg {cfg} · seed {seed}")

    try:
        import torch
        generator = torch.Generator().manual_seed(seed)
        step(35, "generate: diffusion running... (~60-120s on Apple Silicon)")
        result = pipe(
            prompt=enriched["positive"],
            negative_prompt=enriched["negative"],
            width=width,
            height=height,
            num_inference_steps=steps,
            guidance_scale=cfg,
            generator=generator,
        )
        image = result.images[0]
    except Exception as exc:
        return fail(f"Diffusion failed: {exc}")

    step(92, "generate: diffusion complete", "ok")

    out_filename = f"cie_{job_id}.png"
    out_path = output_dir / out_filename

    try:
        image.save(str(out_path), "PNG")
    except Exception as exc:
        return fail(f"Failed to save image: {exc}")

    if not out_path.exists() or out_path.stat().st_size < 1024:
        return fail("Image file missing or empty after save.")

    size_kb = out_path.stat().st_size / 1024
    step(96, f"validate: {size_kb:.0f} KB · {out_filename}", "ok")

    cve_asset_path = None
    if payload.get("export_to_cve", True):
        try:
            exported = export_to_cve(out_path, job_id)
            cve_asset_path = exported["cve_asset_path"]
            step(98, f"cve: exported → {cve_asset_path}", "ok")
        except Exception as exc:
            step(98, f"cve: export skipped — {exc}", "warn")

    update_job(
        job_id,
        status="done",
        progress=100,
        output_path=str(out_path),
        cve_asset_path=cve_asset_path,
    )
    append_line(
        job_id,
        "done",
        f"done → {out_filename} · {size_kb:.0f} KB · {width}×{height} · seed {seed}",
    )