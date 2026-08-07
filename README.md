# ChristmanImageEngine

**The Christman AI Project's own image generation engine.**

Not a wrapper. Not a third-party call. Ours.

---

## Start It

```bash
# 1. Install dependencies (one time — downloads ~7GB model on first generate)
pip install -r requirements.txt --break-system-packages

# 2. Run
cd /Users/EverettN/ChristmanImageEngine
python server.py

# API live at http://localhost:8619
# UI at http://localhost:8619/ (client.html)
```

---

## ChristmanVideoEngine Bridge

Every successful render exports to:

`ChristmanVideoEngine/assets/images/cie_{jobId}.png`

CVE can use that path in timelines, or call CIE automatically with `"generate_broll": true` on `POST http://localhost:8618/api/render`.

Optional per-being LoRA: drop `.safetensors` into `models/loras/` (see `models/loras/README.md`).

---

## Any Being Calls It Like This

```python
import urllib.request, json

payload = json.dumps({
    "prompt":   "A child finds their voice for the first time",
    "style":    "steampunk",
    "being":    "alphavox",
    "platform": "instagram",
    "steps":    30,
}).encode()

req = urllib.request.Request(
    "http://localhost:8619/api/render",
    data=payload,
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as r:
    result = json.loads(r.read())

job_id = result["jobId"]
# Then stream: GET http://localhost:8619/api/render/{job_id}/stream
```

---

## Move This Folder

```bash
mv /path/to/outputs/ChristmanImageEngine /Users/EverettN/ChristmanImageEngine
```

---

*The Christman AI Project · Luma Cognify AI · Patent Pending TCAP-2026-001*
