"""Export ChristmanImageEngine outputs into ChristmanVideoEngine assets."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

def _default_cve_root() -> Path:
    env = os.environ.get("CVE_ROOT")
    if env:
        return Path(env)
    sibling = Path(__file__).resolve().parent.parent.parent / "ChristmanVideoEngine"
    if sibling.is_dir():
        return sibling
    return Path("/Users/EverettN/ChristmanVideoEngine")


DEFAULT_CVE_ROOT = _default_cve_root()
CVE_IMAGES_DIR = DEFAULT_CVE_ROOT / "assets" / "images"


def export_to_cve(source_png: str | Path, job_id: str) -> dict:
    """
    Copy a generated PNG into CVE's assets/images folder.
    Returns paths usable by CVE timelines (relative to CVE root).
    """
    src = Path(source_png)
    if not src.is_file() or src.stat().st_size < 1024:
        raise FileNotFoundError(f"Source image missing or empty: {src}")

    CVE_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"cie_{job_id}.png"
    dest = CVE_IMAGES_DIR / filename
    shutil.copy2(src, dest)

    if not dest.is_file():
        raise RuntimeError(f"CVE export failed: {dest}")

    return {
        "cve_root": str(DEFAULT_CVE_ROOT),
        "cve_asset_path": f"assets/images/{filename}",
        "cve_absolute_path": str(dest),
    }