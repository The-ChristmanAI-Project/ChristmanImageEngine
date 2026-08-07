"""Optional per-being LoRA weights for visual consistency."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LORA_DIR = ROOT / "models" / "loras"

# Drop safetensors here as {being_id}.safetensors to activate per-being LoRA.
BEING_LORA_MAP = {
    "vega":       {"file": "vega.safetensors",       "weight": 0.85},
    "alphavox":   {"file": "alphavox.safetensors",   "weight": 0.80},
    "alphawolf":  {"file": "alphawolf.safetensors",  "weight": 0.80},
    "inferno":    {"file": "inferno.safetensors",    "weight": 0.75},
    "aegis":      {"file": "aegis.safetensors",      "weight": 0.80},
    "alphaden":   {"file": "alphaden.safetensors",   "weight": 0.80},
    "omegaalpha": {"file": "omegaalpha.safetensors", "weight": 0.80},
    "sierra":     {"file": "sierra.safetensors",     "weight": 0.80},
    "derek":      {"file": "derek.safetensors",      "weight": 0.80},
    "brockston":  {"file": "brockston.safetensors",  "weight": 0.75},
}


def resolve_lora(being: str) -> tuple[Path | None, float]:
    being = (being or "").lower()
    entry = BEING_LORA_MAP.get(being)
    if not entry:
        return None, 0.0
    path = LORA_DIR / entry["file"]
    if not path.is_file():
        return None, 0.0
    return path, float(entry.get("weight", 0.8))