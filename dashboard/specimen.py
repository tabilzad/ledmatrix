"""Font specimen frame: every bundled font at 1:1 on a 128x64 canvas, for picking sizes."""
from __future__ import annotations

from PIL import Image, ImageDraw

from . import fonts

SAMPLE = "Week 82% 4h12m"
COLORS = [(255, 255, 255), (255, 170, 0), (0, 200, 255), (120, 255, 120), (255, 90, 90)]


def render(size: tuple[int, int] = (128, 128)) -> Image.Image:
    img = Image.new("RGB", size)
    draw = ImageDraw.Draw(img)
    y = 0
    for i, name in enumerate(fonts.available()):
        font = fonts.load(name)
        top, bottom = font.getbbox("Ag")[1], font.getbbox("Ag")[3]
        if y + bottom > size[1]:
            break
        draw.text((0, y - top), f"{name} {SAMPLE}", font=font, fill=COLORS[i % len(COLORS)])
        y += bottom - top + 1
    return img
