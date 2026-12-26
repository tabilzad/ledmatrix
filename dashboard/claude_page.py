"""The Claude usage page: session (5 h) and weekly limits as big numbers + bars + countdowns,
filling the 128x128 screen (two 128x64 panels, one limit each).

Pure function of (state, now) -> Pillow image, so the same code feeds the panel, the
emulator and PNG snapshots/tests. Output only changes when data changes or a countdown
ticks over a minute, which keeps redraws rare on the single-core Pi.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from PIL import Image, ImageDraw

from . import fonts
from .claude_usage import Usage, Window

GREEN = (40, 200, 90)
AMBER = (255, 160, 0)
RED = (255, 45, 45)
LABEL = (150, 150, 150)
MUTED = (100, 100, 100)
TRACK = (30, 30, 30)
WARM = (230, 120, 80)


@dataclass
class Thresholds:
    warn: float = 50
    critical: float = 80

    def color(self, percent: float) -> tuple[int, int, int]:
        return RED if percent >= self.critical else AMBER if percent >= self.warn else GREEN


@dataclass
class PageState:
    usage: Usage | None = None
    error: str | None = None          # short text for the most recent failure
    auth_needed: bool = False
    stale_after: float = 900          # seconds without a successful fetch
    thresholds: Thresholds = field(default_factory=Thresholds)


def fmt_countdown(seconds: float) -> str:
    if seconds <= 0:
        return "now"
    minutes = int(seconds // 60)
    days, rem = divmod(minutes, 1440)
    hours, mins = divmod(rem, 60)
    if days:
        return f"{days}d{hours}h"
    if hours:
        return f"{hours}h{mins:02d}m"
    return f"{max(mins, 1)}m"


def _dim(c, f=0.45):
    return tuple(int(v * f) for v in c)


# Layout: two 64-row bands, one per physical panel: SESSION on top, WEEK below. In each band:
#
#    rows 1..13   label (left) and reset countdown with a clock icon (right)
#    rows 16..51  big percentage, left-aligned with the label, "%" on its baseline
#    rows 54..62  segmented meter bar across the full width (3 lit + 1 dark column)
#    last row     status rule when the data is stale (amber) or the last fetch failed (red)
#    at >= 100 %  "LIMIT" replaces the small countdown, and number + bar become one frame with
#                 the countdown inside, big: a full bar carries no information, the reset time does
BAND = 64
MARGIN = 2                     # blank columns at the left and right edges
NUMBER_TOP, NUMBER_BOTTOM = 16, 51
BAR_TOP, BAR_BOTTOM = 54, 62
BIG_FONTS = ("digits36", "digits30", "digits20")   # largest that fits the width wins
SEGMENT = 4
CLOCK = ("..###..",
         ".#...#.",
         "#..#..#",
         "#..##.#",
         "#.....#",
         ".#...#.",
         "..###..")


def _icon(draw, x, y, pattern, fill):
    for j, row in enumerate(pattern):
        for i, ch in enumerate(row):
            if ch == "#":
                draw.point((x + i, y + j), fill=fill)


def _text_right(draw, x_right, y, text, font, fill):
    draw.text((x_right - font.getlength(text), y), text, font=font, fill=fill)


def _ink(font, text) -> tuple[int, int, int, int]:
    """Bounding box of the pixels actually drawn, relative to the text origin."""
    return font.getmask(text).getbbox() or (0, 0, 0, 0)


def _draw_ink_left(draw, x_left, bottom, text, font, fill) -> int:
    """Draw text so its ink starts at column x_left and its lowest row is bottom - 1;
    returns the column just right of the ink."""
    x0, y0, x1, y1 = _ink(font, text)
    draw.text((x_left - x0, bottom - y1), text, font=font, fill=fill)
    return x_left + (x1 - x0)


def scaled_text(img, cx, cy, text, font, fill, scale=2) -> None:
    """Bitmap text blown up `scale` times (crisp blocks, no smoothing), centred on (cx, cy).
    For words bigger than the largest bundled font."""
    x0, y0, x1, y1 = _ink(font, text)
    if x1 <= x0:
        return
    tile = Image.new("L", (x1 - x0, y1 - y0))
    ImageDraw.Draw(tile).text((-x0, -y0), text, font=font, fill=255)
    tile = tile.resize((tile.width * scale, tile.height * scale), Image.NEAREST)
    left, upper = cx - tile.width // 2, cy - tile.height // 2
    img.paste(fill, (left, upper, left + tile.width, upper + tile.height), tile)


def _number(draw, top, text, color, W, unit="%") -> int:
    """Biggest digits whose 'NN%' fits the width, ink bottom on row NUMBER_BOTTOM;
    returns the column just right of the ink."""
    unit_font = fonts.load("9x15B")
    unit_w = (_ink(unit_font, unit)[2] - _ink(unit_font, unit)[0] + 2) if unit else 0
    for name in BIG_FONTS:
        big = fonts.load(name)
        x0, _, x1, _ = _ink(big, text)
        if MARGIN + (x1 - x0) + unit_w <= W - MARGIN:
            break
    bottom = top + NUMBER_BOTTOM + 1
    right = _draw_ink_left(draw, MARGIN, bottom, text, big, color)
    if unit:
        right = _draw_ink_left(draw, right + 2, bottom, unit, unit_font, color)
    return right


def _bar(draw, top, percent, color, W):
    x0, y0, y1 = MARGIN, top + BAR_TOP, top + BAR_BOTTOM
    n = W - 2 * MARGIN
    filled = round(min(max(percent, 0), 100) / 100 * n)
    hi = tuple(min(255, v + (255 - v) * 2 // 5) for v in color)
    for i in range(n):
        if i % SEGMENT == SEGMENT - 1:
            continue
        lit = i < filled
        draw.line([x0 + i, y0, x0 + i, y1], fill=color if lit else TRACK)
        if lit:
            draw.point((x0 + i, y0), fill=hi)          # lighter top edge for a little depth


def _row(img, draw, top, label, window: Window | None, now_dt, th: Thresholds, stale: bool,
         W: int):
    head = fonts.load("7x13B")
    draw.text((MARGIN, top + 1), label, font=head, fill=LABEL)
    if window is None:
        _number(draw, top, "-", MUTED, W, unit="")
        _bar(draw, top, 0, MUTED, W)
        return
    color = th.color(window.percent)
    if stale:
        color = _dim(color)
    countdown = None
    if window.resets_at is not None:
        countdown = fmt_countdown((window.resets_at - now_dt).total_seconds())
    if countdown and window.percent >= 100:
        # At the limit a full bar says nothing new; when it frees up is what matters.
        _text_right(draw, W - MARGIN, top + 1, "LIMIT", head, color)
        _limit_box(img, draw, top, countdown, color, W)
        return
    right = _number(draw, top, str(round(window.percent)), color, W)
    if countdown:
        _countdown(draw, top, countdown, right, W)
    _bar(draw, top, window.percent, color, W)


def _countdown(draw, top, countdown, number_right, W):
    """'resets in' + countdown, right-aligned beside the number (if there's room)."""
    small, font = fonts.load("6x10"), fonts.load("9x15B")
    x0, y0, x1, y1 = _ink(font, countdown)
    if W - MARGIN - (x1 - x0) < number_right + 6:
        return
    bottom = top + NUMBER_BOTTOM + 1
    draw.text((W - MARGIN - x1, bottom - y1), countdown, font=font, fill=LABEL)
    caption = "resets in"
    cx0, cy0, cx1, cy1 = _ink(small, caption)
    y = bottom - (y1 - y0) - 6 - (cy1 - cy0)
    draw.text((W - MARGIN - cx1, y - cy0), caption, font=small, fill=MUTED)
    _icon(draw, W - MARGIN - (cx1 - cx0) - len(CLOCK[0]) - 4, y + (cy1 - cy0 - len(CLOCK)) // 2,
          CLOCK, MUTED)


def _limit_box(img, draw, top, countdown, color, W):
    """Number + bar area as one frame with the reset countdown inside, big."""
    x0, y0, x1, y1 = MARGIN, top + NUMBER_TOP, W - 1 - MARGIN, top + BAR_BOTTOM
    draw.rectangle([x0, y0, x1, y1], outline=color, width=2)
    small = fonts.load("6x10")
    _text_centred(draw, W, y0 + 5, "resets in", small, LABEL)
    scaled_text(img, (x0 + x1 + 1) // 2, (y0 + 17 + y1) // 2, countdown, fonts.load("9x15B"),
                color)


def _text_centred(draw, W, y, text, font, fill):
    draw.text(((W - font.getlength(text)) // 2, y), text, font=font, fill=fill)


def _message(img, title, *lines):
    """Big title + small lines, centred as one block on the whole panel."""
    draw = ImageDraw.Draw(img)
    W, H = img.size
    title_font, line_font = fonts.load("9x15B"), fonts.load("6x10")
    x0, y0, x1, y1 = _ink(title_font, title)
    scale = 2 if (x1 - x0) * 2 <= W - 2 * MARGIN else 1
    title_h, line_h, gap = (y1 - y0) * scale, 12, 10
    y = (H - (title_h + gap + line_h * len(lines) - 2)) // 2
    scaled_text(img, W // 2, y + title_h // 2, title, title_font, WARM, scale)
    y += title_h + gap
    for line in lines:
        _text_centred(draw, W, y, line, line_font, LABEL)
        y += line_h
    return img


def render(state: PageState, now: float, size=(128, 128)) -> Image.Image:
    img = Image.new("RGB", size)
    W, H = size
    if state.auth_needed:
        return _message(img, "CLAUDE", "login needed", "run claude-login.sh")
    if state.usage is None:
        return _message(img, "CLAUDE", *((state.error, "retrying...") if state.error
                                          else ("fetching usage...",)))

    stale = now - state.usage.fetched_at > state.stale_after
    now_dt = datetime.fromtimestamp(now, tz=timezone.utc)
    draw = ImageDraw.Draw(img)
    _row(img, draw, 0, "SESSION", state.usage.session, now_dt, state.thresholds, stale, W)
    _row(img, draw, BAND, "WEEK", state.usage.week, now_dt, state.thresholds, stale, W)
    if stale or state.error:
        # Status rule on the otherwise empty bottom row: amber = stale data, red = last fetch failed.
        draw.line([0, H - 1, W - 1, H - 1], fill=_dim(RED if state.error else AMBER, 0.6))
    return img
