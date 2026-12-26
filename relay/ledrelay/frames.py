"""Scale a source frame to the panel and encode it as JPEG within a byte budget."""
from __future__ import annotations

import io

from PIL import Image

MIN_QUALITY = 50
QUALITY_STEP = 5               # 95 -> 90 -> 85 ...: just under the budget, not far below it


def fit(img: Image.Image, size: tuple[int, int], mode: str = "cover") -> Image.Image:
    """An RGB image of `size`. cover crops the middle to fill the panel, contain letterboxes,
    stretch ignores the aspect ratio. Shrinking averages the source pixels (BOX), so detail
    blends instead of aliasing. Transparent areas (RGBA) show as black, as on Resolume's output."""
    W, H = size
    w, h = img.size
    box = (0.0, 0.0, float(w), float(h))
    out = size
    if mode == "cover":
        scale = max(W / w, H / h)
        cw, ch = W / scale, H / scale
        box = ((w - cw) / 2, (h - ch) / 2, (w + cw) / 2, (h + ch) / 2)
    elif mode == "contain":
        scale = min(W / w, H / h)
        out = (max(1, round(w * scale)), max(1, round(h * scale)))
    elif mode != "stretch":
        raise ValueError(f"fit must be cover, contain or stretch, not {mode!r}")
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA" if "A" in img.getbands() else "RGB")
    shrinking = out[0] <= box[2] - box[0] and out[1] <= box[3] - box[1]
    small = img.resize(out, Image.BOX if shrinking else Image.BICUBIC, box=box)
    if small.mode == "RGB" and out == size:
        return small
    canvas = Image.new("RGB", size)
    offset = ((W - out[0]) // 2, (H - out[1]) // 2)
    canvas.paste(small.convert("RGB"), offset, small if small.mode == "RGBA" else None)
    return canvas


def encode_jpeg(img: Image.Image, quality: int, max_bytes: int) -> tuple[bytes, int]:
    """JPEG bytes and the quality used: `quality`, or lower (in steps) for frames that would go
    over max_bytes. Full-resolution colour (4:4:4): on LEDs, halved chroma smears edges."""
    q = quality
    while True:
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=q, subsampling=0)
        data = buf.getvalue()
        if len(data) <= max_bytes or q <= MIN_QUALITY:
            return data, q
        q = max(MIN_QUALITY, q - QUALITY_STEP)
