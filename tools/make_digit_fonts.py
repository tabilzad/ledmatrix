"""Generate the big-number BDF fonts (dashboard/fonts/digits<H>.bdf) from DejaVu Sans Mono Bold.

The misc-fixed BDF fonts top out at ~15 px digits; the usage page wants much bigger ones
(36 px on 64-row bands, 30 px on 32-row bands). Rasterizing once here (no anti-aliasing, glyphs cropped to their ink,
uniform advance) keeps the Pi on plain BDF: identical pixels everywhere, no FreeType at runtime.

  .venv-cad/Scripts/python tools/make_digit_fonts.py      (needs Pillow + matplotlib for the TTF)

DejaVu fonts: Bitstream Vera license + public-domain DejaVu changes; see dashboard/fonts/LICENSE-DejaVu.txt.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib
from PIL import Image, ImageDraw, ImageFont

TTF_DIR = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
TTF = TTF_DIR / "DejaVuSansMono-Bold.ttf"
OUT = Path(__file__).resolve().parents[1] / "dashboard" / "fonts"
CHARS = "0123456789-"
HEIGHTS = (36, 30, 20)     # digit height in pixels
GAP = 2                     # blank columns between digits


def font_for_height(h: int) -> ImageFont.FreeTypeFont:
    for size in range(8, 120):
        f = ImageFont.truetype(str(TTF), size)
        if ink(f, "0")[0].height >= h:
            return f
    raise ValueError(h)


def ink(font, ch):
    """(cropped 1-bit image, top offset from the drawing origin) of one glyph."""
    img = Image.new("1", (font.size * 2, font.size * 2), 0)
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    d.text((font.size // 2, font.size // 2), ch, font=font, fill=1)
    box = img.getbbox()
    return img.crop(box), box[1] - font.size // 2, box[0] - font.size // 2


def write_bdf(h: int, path: Path) -> None:
    font = font_for_height(h)
    zero, zero_top, _ = ink(font, "0")
    baseline = zero_top + zero.height          # digit bottoms sit on the baseline
    glyphs = {ch: ink(font, ch) for ch in CHARS}
    digit_w = max(glyphs[c][0].width for c in "0123456789")
    adv = digit_w + GAP
    lines = ["STARTFONT 2.1",
             f"COMMENT Rasterized from DejaVu Sans Mono Bold by tools/make_digit_fonts.py",
             f"FONT -ledmatrix-digits-bold-r-normal--{h}-{h * 10}-72-72-c-{adv * 10}-iso10646-1",
             f"SIZE {h} 72 72",
             f"FONTBOUNDINGBOX {adv} {h} 0 0",
             "STARTPROPERTIES 2", f"FONT_ASCENT {h}", "FONT_DESCENT 0", "ENDPROPERTIES",
             f"CHARS {len(CHARS) + 1}"]
    space = [("space", 32, Image.new("1", (1, 1), 0), 0, 0)]
    entries = space + [(f"U+{ord(c):04X}", ord(c), g, baseline - (top + g.height), 0)
                       for c, (g, top, _) in glyphs.items()]
    for name, code, g, yoff, _ in entries:
        xoff = (digit_w - g.width) // 2 if code != 32 else 0      # centre narrow glyphs ("1", "-")
        lines += [f"STARTCHAR {name}", f"ENCODING {code}", f"SWIDTH {adv * 1000 // h} 0",
                  f"DWIDTH {adv} 0", f"BBX {g.width} {g.height} {xoff} {yoff}", "BITMAP"]
        row_bytes = (g.width + 7) // 8
        for y in range(g.height):
            v = 0
            for x in range(g.width):
                v = (v << 1) | (1 if g.getpixel((x, y)) else 0)
            v <<= row_bytes * 8 - g.width
            lines.append(f"{v:0{row_bytes * 2}X}")
        lines.append("ENDCHAR")
    lines.append("ENDFONT")
    path.write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")
    print(f"{path.name}: digits {digit_w}x{h}, advance {adv}")


def main():
    for h in HEIGHTS:
        write_bdf(h, OUT / f"digits{h}.bdf")
    shutil.copyfile(TTF_DIR / "LICENSE_DEJAVU", OUT / "LICENSE-DejaVu.txt")


if __name__ == "__main__":
    main()
