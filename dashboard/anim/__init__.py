"""Animation mode: a playlist of numpy-rendered animations (dashboard/anim/*.py).

The Player cycles through them (or stays on a pinned one), fades between them, keeps the frame
rate, and measures what the Pi actually achieves (fps, render time per frame).
"""
from __future__ import annotations

import time

import numpy as np

from .base import Animation
from .originals import ORIGINALS
from .patternflow import PATTERNS

ANIMATIONS: dict[str, type[Animation]] = {cls.name: cls for cls in PATTERNS + ORIGINALS}


def catalog() -> list[dict]:
    return [{"name": c.name, "title": c.title, "credit": c.credit} for c in ANIMATIONS.values()]


class Player:
    def __init__(self, size: tuple[int, int], fps: float = 60.0, cycle_seconds: float = 30.0,
                 fade_seconds: float = 0.6, pinned: str | None = None):
        self.size = size
        self.order = list(ANIMATIONS)
        self.interval = 1.0 / max(1.0, fps)
        self.cycle = max(5.0, cycle_seconds)
        self.fade = max(0.0, min(fade_seconds, self.cycle / 4))
        self.pinned = pinned if pinned in ANIMATIONS else None
        self.index = self.order.index(self.pinned) if self.pinned else 0
        self.anim: Animation | None = None
        self.started = 0.0               # monotonic time the current animation started
        self.last = None                 # monotonic time of the last frame
        self.next_at = 0.0
        self.fps = 0.0                   # measured, smoothed
        self.render_ms = 0.0

    @property
    def current(self) -> str:
        return self.order[self.index]

    # --- control -------------------------------------------------------------------------

    def pin(self, name: str | None) -> None:
        """Stay on one animation (name), or cycle through all of them (None)."""
        if name is not None and name not in self.order:
            raise KeyError(name)
        self.pinned = name
        if name is not None and name != self.current:
            self._switch(self.order.index(name))

    def step(self, delta: int) -> str:
        """Pin the next (delta=1) or previous (-1) animation; returns its name."""
        name = self.order[(self.index + delta) % len(self.order)]
        self.pin(name)
        return name

    def drop_current(self) -> None:
        """Take the current animation out of the playlist (it raised); unpin, move on."""
        if len(self.order) > 1:
            self.order.pop(self.index)
            self.index %= len(self.order)
        self.pinned = None
        self.anim = None

    def _switch(self, index: int) -> None:
        self.index = index
        self.anim = None                 # built on the next frame, at its own time 0

    # --- rendering -----------------------------------------------------------------------

    def due_in(self, mono: float) -> float:
        return max(0.0, self.next_at - mono)

    def render(self, mono: float) -> np.ndarray:
        if self.last is not None and mono - self.last > 0.5:
            self.started += mono - self.last - self.interval   # paused (other mode, screen off)
            self.fps = 0.0
        if self.anim is not None and self.pinned is None and mono - self.started >= self.cycle:
            self._switch((self.index + 1) % len(self.order))
        if self.anim is None:
            self.anim = ANIMATIONS[self.current](*self.size)
            self.started = mono
        t = mono - self.started

        t0 = time.perf_counter()
        frame = self.anim.frame(t)
        level = 1.0 if self.fade <= 0 else min(1.0, t / self.fade)
        if self.pinned is None and self.fade > 0:
            level = min(level, (self.cycle - t) / self.fade)
        if level < 1.0:
            frame = (frame * max(0.0, level)).astype(np.uint8)
        ms = (time.perf_counter() - t0) * 1000.0
        self.render_ms = ms if self.render_ms == 0 else self.render_ms * 0.9 + ms * 0.1

        if self.last is not None and 0 < mono - self.last <= 0.5:
            fps = 1.0 / (mono - self.last)
            self.fps = fps if self.fps == 0 else self.fps * 0.95 + fps * 0.05
        self.last = mono
        # Schedule from the previous deadline (steady pacing). Behind schedule (rendering takes
        # longer than a frame): the next frame is due at once, with no pause in between.
        self.next_at = min(max(self.next_at + self.interval, mono), mono + self.interval)
        return frame
