"""The single power button and its LED ring.

Wiring: momentary button GPIO3 (pin 5) <-> GND (pin 6),
LED ring GPIO26 (pin 37) <-> GND (pin 39). scripts/pi-button.sh sets up the kernel side:
  - dtoverlay=gpio-shutdown: GPIO3 becomes a KEY_POWER input device. GPIO3 is also the pin a
    halted Pi wakes on, so a tap while the Pi is off boots it, with no software involved.
  - dtoverlay=gpio-led: GPIO26 becomes /sys/class/leds/standby, on from early boot.
    (Both pins belong to the Triple Bonnet's port 3, which stays unused; GPIO25 is a panel address line.)
  - logind: HandlePowerKey=ignore, HandlePowerKeyLongPress=poweroff (a 5 s hold, done by
    systemd, so the dashboard never needs root to shut down).

What the user sees:
  tap               screen off <-> on (instant; the Pi stays on Wi-Fi, data stays fresh)
  hold              after HOLD_FEEDBACK_AFTER a bar fills; release early to cancel
  hold 5 s          systemd powers off; the screen goes dark, then the LED
  tap while off     boots
  LED ring          on = booting or screen off (standby), off = screen on or fully off

Device files are opened before the matrix is created: the LED library then drops root.
"""
from __future__ import annotations

import logging
import math
import os
import select
import struct
import time
from pathlib import Path

from PIL import Image, ImageDraw

from . import fonts

log = logging.getLogger(__name__)

EV_KEY = 1
KEY_POWER = 116
EVENT = struct.Struct("llHHi")      # struct input_event: timeval (2 x native long), type, code, value
LONG_PRESS = 5.0                    # logind's long-press threshold
TAP_MAX = 0.8                       # anything longer is a hold, not a tap
HOLD_FEEDBACK_AFTER = TAP_MAX
LED_PATH = Path("/sys/class/leds/standby/brightness")
WARM = (230, 120, 80)
LABEL = (150, 150, 150)
TRACK = (30, 30, 30)


# --- gesture logic (pure) -------------------------------------------------------------

class Gesture:
    """Turns press/release times into taps and a hold-progress fraction."""

    def __init__(self, tap_max: float = TAP_MAX, long_press: float = LONG_PRESS):
        self.tap_max, self.long_press = tap_max, long_press
        self.down_at: float | None = None

    def press(self, t: float) -> None:
        if self.down_at is None:
            self.down_at = t

    def release(self, t: float) -> bool:
        """True if this release completes a tap."""
        if self.down_at is None:
            return False
        held, self.down_at = t - self.down_at, None
        return held <= self.tap_max

    def hold_progress(self, t: float) -> float | None:
        """None while not held (or still within a tap), else 0..1 toward power-off."""
        if self.down_at is None or t - self.down_at < HOLD_FEEDBACK_AFTER:
            return None
        return min(1.0, (t - self.down_at) / self.long_press)


# --- kernel input device ----------------------------------------------------------------

def _has_key(bitmap_hex: str, code: int) -> bool:
    """/proc/bus/input/devices 'B: KEY=' is space-separated hex longs, most significant first."""
    words = bitmap_hex.split()
    bits_per_word = struct.calcsize("l") * 8      # kernel long == C long on Linux
    idx = len(words) - 1 - code // bits_per_word
    return 0 <= idx < len(words) and bool(int(words[idx], 16) >> (code % bits_per_word) & 1)


def find_power_button(devices: str) -> str | None:
    """Event node of the gpio-keys device that sends KEY_POWER (not e.g. HDMI-CEC remotes)."""
    for block in devices.strip().split("\n\n"):
        fields = {}
        for line in block.splitlines():
            kind, _, rest = line.partition(": ")
            fields.setdefault(kind, []).append(rest)
        phys = " ".join(fields.get("P", []))
        handlers = " ".join(fields.get("H", []))
        keys = next((b[4:] for b in fields.get("B", []) if b.startswith("KEY=")), "")
        event = next((h for h in handlers.replace("Handlers=", "").split() if h.startswith("event")),
                     None)
        if "gpio-keys" in phys and event and _has_key(keys, KEY_POWER):
            return f"/dev/input/{event}"
    return None


class PowerButton:
    def __init__(self, fd: int):
        self.fd = fd
        self._buf = b""

    @classmethod
    def open(cls, devices_file: str = "/proc/bus/input/devices") -> "PowerButton | None":
        if not Path(devices_file).exists():          # not Linux (emulator dev loop): no button
            return None
        try:
            path = find_power_button(Path(devices_file).read_text())
            if path is None:
                log.info("no power button found (run scripts/pi-button.sh after wiring it)")
                return None
            log.info("power button: %s", path)
            return cls(os.open(path, os.O_RDONLY | os.O_NONBLOCK))
        except OSError as e:
            log.warning("power button unavailable: %s", e)
            return None

    def read(self) -> list[tuple[bool, float]]:
        """Pending KEY_POWER transitions as (pressed, monotonic time)."""
        try:
            self._buf += os.read(self.fd, EVENT.size * 32)
        except BlockingIOError:
            pass
        out, now = [], time.monotonic()
        while len(self._buf) >= EVENT.size:
            _, _, etype, code, value = EVENT.unpack_from(self._buf)
            self._buf = self._buf[EVENT.size:]
            if etype == EV_KEY and code == KEY_POWER and value in (0, 1):
                out.append((value == 1, now))
        return out


def wait(fds: list[int], timeout: float) -> list[int]:
    """select() on the given fds; returns the readable ones (empty on timeout)."""
    if not fds:
        time.sleep(max(0.0, timeout))
        return []
    ready, _, _ = select.select(fds, [], [], max(0.0, timeout))
    return ready


# --- standby LED ------------------------------------------------------------------------

class StandbyLed:
    def __init__(self, fd: int | None):
        self.fd = fd
        self.state: bool | None = None

    @classmethod
    def open(cls, path: Path = LED_PATH) -> "StandbyLed":
        try:
            return cls(os.open(path, os.O_WRONLY))
        except OSError:
            return cls(None)                 # no LED wired/configured: silently do nothing

    def set(self, on: bool) -> None:
        if self.fd is None or on == self.state:
            return
        try:
            os.lseek(self.fd, 0, os.SEEK_SET)
            os.write(self.fd, b"1" if on else b"0")
            self.state = on
        except OSError as e:
            log.warning("standby LED: %s", e)
            self.fd = None


# --- screens ------------------------------------------------------------------------------

def _power_symbol(draw, cx, cy, r, width, fill):
    """IEC power symbol (same as the one debossed next to the button)."""
    draw.arc([cx - r, cy - r, cx + r, cy + r], start=310, end=230, fill=fill, width=width)
    draw.rectangle([cx - width // 2, cy - r - 1, cx - width // 2 + width - 1, cy + 1], fill=fill)


HOLD_BAR_X, HOLD_BAR_Y, HOLD_BAR_H = 8, 90, 8      # 'keep holding' bar (left, top, height)


def _centred(draw, W, y, text, font, fill):
    draw.text(((W - font.getlength(text)) // 2, y), text, font=font, fill=fill)


def render_hold(progress: float, size=(128, 128)) -> Image.Image:
    """'Keep holding' feedback, centred stack: seconds left in big digits, what holding does,
    a bar filling up. At 1.0 systemd is shutting down: a big power symbol."""
    img = Image.new("RGB", size)
    draw = ImageDraw.Draw(img)
    W, H = size
    title, small, big = fonts.load("9x15B"), fonts.load("6x10"), fonts.load("digits36")
    if progress >= 1.0:
        _power_symbol(draw, W // 2, 40, 24, 4, WARM)
        _centred(draw, W, 74, "SWITCHING", title, WARM)
        _centred(draw, W, 90, "OFF", title, WARM)
        _centred(draw, W, 112, "tap = on", small, LABEL)
        return img
    seconds = str(max(1, math.ceil((1.0 - progress) * LONG_PRESS - 1e-9)))
    x0, y0, x1, y1 = big.getmask(seconds).getbbox()
    draw.text(((W - (x1 - x0)) // 2 - x0, 8 - y0), seconds, font=big, fill=WARM)
    _centred(draw, W, 52, "HOLD TO", title, WARM)
    _centred(draw, W, 68, "SWITCH OFF", title, WARM)
    bx0, bx1 = HOLD_BAR_X, W - 1 - HOLD_BAR_X
    draw.rectangle([bx0, HOLD_BAR_Y, bx1, HOLD_BAR_Y + HOLD_BAR_H - 1], fill=TRACK)
    filled = round((bx1 - bx0 + 1) * progress)
    if filled:
        draw.rectangle([bx0, HOLD_BAR_Y, bx0 + filled - 1, HOLD_BAR_Y + HOLD_BAR_H - 1], fill=WARM)
    _centred(draw, W, 106, "let go: cancel", small, LABEL)
    return img
