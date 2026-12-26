"""Bitmap fonts for Pillow, converted from the bundled BDF files on first use.

Load fonts BEFORE creating the hardware matrix: creating it drops root privileges
to the 'daemon' user, which may not be able to read or write the cache directory.
"""
from __future__ import annotations

import functools
import os
from pathlib import Path

from PIL import BdfFontFile, ImageFont

FONT_DIR = Path(__file__).resolve().parent / "fonts"
CACHE_DIR = Path(os.environ.get("LEDMATRIX_CACHE", Path.home() / ".cache" / "ledmatrix")) / "fonts"


def available() -> list[str]:
    return sorted(p.stem for p in FONT_DIR.glob("*.bdf"))


@functools.cache
def load(name: str) -> ImageFont.ImageFont:
    """Load a bundled font by name, e.g. load("5x7")."""
    src = FONT_DIR / f"{name}.bdf"
    if not src.exists():
        raise FileNotFoundError(f"font {name!r} not found; available: {', '.join(available())}")
    target = CACHE_DIR / name
    pil = target.with_suffix(".pil")
    if not pil.exists() or pil.stat().st_mtime < src.stat().st_mtime:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        with open(src, "rb") as fp:
            BdfFontFile.BdfFontFile(fp).save(str(target))  # writes <name>.pil + <name>.pbm
    return ImageFont.load(str(pil))
