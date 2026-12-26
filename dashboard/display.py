"""Push Pillow frames to the matrix, but only when the pixels (or the mode) actually changed.

Identical frames are skipped: every SetImage/SwapOnVSync costs CPU (on a single-core Pi
Zero W it competes with the refresh thread).

threaded=True pushes frames from a background thread. A push is ~10 ms of SetImage (it fills
every PWM bit plane) plus up to one refresh period waiting in SwapOnVSync; with the bindings
built with patches/rgbmatrix-nogil.patch both run without the GIL, so the main thread renders
the next animation frame on another core meanwhile. Without that patch it still works, just
without the overlap.

Eco mode trades colour depth for CPU: fewer PWM bit planes per frame, so with the refresh
rate capped (matrix.yaml limit-refresh + no-busy-waiting) the refresh thread sleeps for most
of each frame. A single-core Pi Zero W needs it while Wi-Fi (re)connects; the Zero 2 W leaves
it off (dashboard.yaml).
"""
from __future__ import annotations

import logging
import queue
import threading
from dataclasses import dataclass

from PIL import Image

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Mode:
    pwm_bits: int | None       # None: leave the canvas as created
    brightness: int


class Display:
    def __init__(self, matrix, pwm_bits: int | None = None, eco: Mode | None = None,
                 threaded: bool = False):
        """pwm_bits: the configured (normal) bit planes; None (emulator) disables eco mode."""
        self.matrix = matrix
        self.canvas = matrix.CreateFrameCanvas()
        self.normal = Mode(pwm_bits, int(matrix.brightness))
        self.eco = eco if eco and pwm_bits else None
        self.mode = self.normal
        self._last: bytes | None = None
        self.frames_pushed = 0
        self._queue: queue.Queue | None = None
        if threaded:
            self._queue = queue.Queue(maxsize=1)     # one frame waiting at most: backpressure
            self._thread = threading.Thread(target=self._worker, name="display", daemon=True)
            self._thread.start()

    @property
    def size(self) -> tuple[int, int]:
        return self.matrix.width, self.matrix.height

    def new_frame(self) -> Image.Image:
        return Image.new("RGB", self.size)

    def show(self, image: Image.Image, eco: bool = False) -> bool:
        """Display image; returns False if it was identical to the current frame."""
        image = image.convert("RGB")           # a copy: the caller may keep drawing on its own
        data = image.tobytes()
        mode = self.eco if eco and self.eco else self.normal
        if data == self._last and mode == self.mode:
            return False
        self._last, self.mode = data, mode
        self.frames_pushed += 1
        if self._queue is None:
            self._push(image, mode)
        else:
            self._queue.put((image, mode))       # waits while the previous frame is going out
        return True

    def _push(self, image: Image.Image, mode: Mode) -> None:
        if mode.brightness != self.matrix.brightness:
            self.matrix.brightness = mode.brightness    # applies to pixels set from now on
        if mode.pwm_bits is not None:
            self.canvas.pwmBits = mode.pwm_bits         # per canvas: the one about to be shown
        self.canvas.SetImage(image)
        self.canvas = self.matrix.SwapOnVSync(self.canvas)

    def _worker(self) -> None:
        while True:
            item = self._queue.get()
            if item is None:
                return
            try:
                self._push(*item)
            except Exception:
                log.exception("pushing a frame failed")

    def close(self) -> None:
        """Let the last frame go out and stop the push thread (before matrix.Clear())."""
        if self._queue is not None:
            self._queue.put(None)
            self._thread.join(timeout=2)
            self._queue = None

    def set_brightness(self, percent: int) -> None:
        # The library applies brightness when pixels are written, so the current frame is
        # pushed again (by the next show()) for the change to show.
        percent = max(1, min(100, int(percent)))
        showing_normal = self.mode == self.normal
        self.normal = Mode(self.normal.pwm_bits, percent)
        if showing_normal:
            self.mode = self.normal
            self._last = None
