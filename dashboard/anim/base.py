"""Shared pieces for the animations: the Animation interface and vectorised colour helpers.

Every animation is computed with numpy on whole frames (float32), never per pixel in Python:
a 128x128 frame is 16384 pixels, and a per-pixel Python loop would take ~0.5 s on the Zero 2 W.
Terms that depend only on x or only on y are computed on a single row/column and broadcast.
"""
from __future__ import annotations

import numpy as np

F32 = np.float32
TAU = np.float32(2 * np.pi)


class Animation:
    """One animation. frame(t) returns a (height, width, 3) uint8 array for t seconds after start;
    t only increases (the player restarts the animation instead of rewinding it)."""

    name = ""          # CLI name: short, lowercase
    title = ""         # one line for `ledmatrix list`
    credit = ""        # origin / licence, for ported work

    def __init__(self, width: int, height: int, seed: int | None = None):
        self.w, self.h = width, height
        self.rng = np.random.default_rng(seed)
        # Pixel coordinates as a row (1, w) and a column (h, 1): broadcast to (h, w) on use.
        self.x = np.arange(width, dtype=F32)[None, :]
        self.y = np.arange(height, dtype=F32)[:, None]

    def frame(self, t: float) -> np.ndarray:
        raise NotImplementedError


def hsv(h, s, v) -> np.ndarray:
    """HSV (0..1, broadcastable arrays or scalars) -> float32 RGB (..., 3) in 0..1. Hue wraps.

    Each channel is a clipped triangle wave of the hue, computed in place: on the Pi this is
    one of the hottest paths, and temporaries cost as much as the maths."""
    h6 = (np.asarray(h, dtype=F32) % 1.0) * 6.0
    vs = np.asarray(v, dtype=F32) * np.asarray(s, dtype=F32)
    base = np.asarray(v, dtype=F32) - vs                   # the channel value at its minimum
    shape = np.broadcast_shapes(h6.shape, vs.shape)
    out = np.empty(shape + (3,), dtype=F32)
    k = np.empty(shape, dtype=F32)                         # scratch, reused per channel
    for c, (centre, sign) in enumerate(((3.0, 1.0), (2.0, -1.0), (4.0, -1.0))):   # R, G, B
        np.subtract(h6, centre, out=k)
        np.abs(k, out=k)
        if sign > 0:
            k -= 1.0                                       # R: |h-3| - 1
        else:
            np.subtract(2.0, k, out=k)                     # G, B: 2 - |h-c|
        np.clip(k, 0.0, 1.0, out=k)
        k *= vs
        k += base
        out[..., c] = k
    return out


def to_u8(rgb: np.ndarray, scale: float = 255.0) -> np.ndarray:
    """Float RGB (0..1 by default) -> uint8, truncating like the JS originals' Math.floor.
    Never modifies rgb (animations pass their persistent buffers)."""
    out = np.clip(rgb, 0.0, 255.0) if scale == 1.0 else rgb * F32(scale)
    if scale != 1.0:
        np.clip(out, 0.0, 255.0, out=out)
    return out.astype(np.uint8)


def stack(r, g, b, shape) -> np.ndarray:
    """Three broadcastable channels -> (h, w, 3) float32."""
    out = np.empty(shape + (3,), dtype=F32)
    out[..., 0], out[..., 1], out[..., 2] = r, g, b
    return out
