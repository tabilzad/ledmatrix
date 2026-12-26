"""Animations written for this display, each exercising something the Patternflow fields don't:
cellular simulation (fire, life), many moving particles with motion trails (warp) and real-time
3D with perspective, lighting and a depth buffer (torus)."""
from __future__ import annotations

import numpy as np

from .base import F32, TAU, Animation, hsv, to_u8


class _Stepped(Animation):
    """Simulations advance in fixed steps (STEP_HZ), so they look the same at any frame rate."""

    STEP_HZ = 60.0
    MAX_STEPS = 4            # after a stall, catch up a little instead of fast-forwarding

    def __init__(self, width, height, seed=None):
        super().__init__(width, height, seed)
        self._sim_t = 0.0

    def frame(self, t):
        steps = 0
        while self._sim_t + 1.0 / self.STEP_HZ <= t and steps < self.MAX_STEPS:
            self._sim_t += 1.0 / self.STEP_HZ
            self.step()
            steps += 1
        if self._sim_t + 1.0 / self.STEP_HZ <= t:          # still behind: drop the backlog
            self._sim_t = t
        return self.draw(t)

    def step(self):
        raise NotImplementedError

    def draw(self, t):
        raise NotImplementedError


def _palette(stops) -> np.ndarray:
    """[(position 0..1, (r, g, b)), ...] -> a 256-entry uint8 lookup table."""
    pos = [p for p, _ in stops]
    idx = np.linspace(0.0, 1.0, 256)
    return np.stack([np.interp(idx, pos, [c[i] for _, c in stops]) for i in range(3)],
                    axis=-1).astype(np.uint8)


class Fire(_Stepped):
    name = "fire"
    title = "flames rising from a flickering bed of embers"
    FIRE = _palette([(0.0, (0, 0, 0)), (0.18, (40, 0, 0)), (0.38, (170, 20, 0)),
                     (0.58, (255, 90, 0)), (0.78, (255, 190, 20)), (1.0, (255, 255, 200))])

    def __init__(self, width, height, seed=None):
        super().__init__(width, height, seed)
        self.heat = np.zeros((height + 2, width), dtype=F32)   # two hidden source rows below
        self.fuel = self.rng.random(width).astype(F32)

    def step(self):
        h, rng = self.heat, self.rng
        # Embers: slowly wandering fuel along the bottom, with random flicker on top.
        self.fuel += rng.normal(0.0, 0.08, self.w).astype(F32)
        self.fuel = np.clip(self.fuel, 0.0, 1.0)
        bed = np.convolve(self.fuel, np.ones(9, dtype=F32) / 9, mode="same")
        h[-2:] = np.clip(bed * 1.25 + rng.random((2, self.w), dtype=F32) * 0.5 - 0.1, 0.0, 1.0)
        # Each row takes the average of three cells below it and one two rows down, minus a
        # random cooling; the wind shifts the source column so flames lick sideways.
        below, below2 = h[1:-1], h[2:]
        wind = int(rng.integers(-1, 2))
        src = np.roll(below, wind, axis=1)
        avg = (np.roll(src, 1, axis=1) + src + np.roll(src, -1, axis=1) + below2) * 0.25
        cool = rng.random(avg.shape, dtype=F32) * (0.045 * 64 / self.h)
        h[:-2] = np.clip(avg - cool, 0.0, 1.0)

    def draw(self, t):
        return self.FIRE[(self.heat[:-2] * 255.0).astype(np.uint8)]


class Warp(Animation):
    name = "warp"
    title = "flying through a starfield, with hyperspace jumps"
    STARS = 900
    TRAIL = 6                 # sub-steps drawn between frames, so fast stars leave streaks

    def __init__(self, width, height, seed=None):
        super().__init__(width, height, seed)
        n = self.STARS
        self.pos = np.empty((3, n), dtype=F32)
        self.pos[0:2] = self.rng.uniform(-1.0, 1.0, (2, n))
        self.pos[2] = self.rng.uniform(0.05, 1.0, n)
        self.hue = self.rng.uniform(0.5, 0.75, n).astype(F32)   # blue..violet, a few warm ones
        self.hue[self.rng.random(n) < 0.12] = 0.08
        self.buf = np.zeros((height, width, 3), dtype=F32)
        self.last_t = 0.0
        self.focal = F32(min(width, height) * 0.45)

    def speed(self, t):
        # Cruise, then every ~12 s a jump: accelerate hard, hold, drop out.
        phase = t % 12.0
        jump = np.clip(np.sin((phase - 8.0) / 4.0 * np.pi), 0.0, 1.0) ** 2 if phase > 8 else 0.0
        return 0.25 + 2.2 * jump

    def frame(self, t):
        dt = min(t - self.last_t, 0.1)
        self.last_t = t
        v = self.speed(t)
        self.buf *= F32(0.6 if v > 1.0 else 0.4)            # longer trails at warp speed
        roll = F32(t * 0.15)                                # slow barrel roll
        c, s = np.cos(roll), np.sin(roll)
        x, y, z = self.pos
        cx, cy = self.w / 2, self.h / 2
        for k in range(self.TRAIL):
            zk = z + v * dt * (1.0 - k / self.TRAIL)        # from the old depth to the new one
            sx = cx + (x * c - y * s) / zk * self.focal
            sy = cy + (x * s + y * c) / zk * self.focal
            ok = (sx >= 0) & (sx < self.w) & (sy >= 0) & (sy < self.h) & (zk > 0.02)
            b = np.clip(1.25 - zk, 0.0, 1.0) ** 1.3 * (0.5 + 0.5 * (k == 0))
            col = hsv(self.hue[ok], 0.4, b[ok])
            ix, iy = sx[ok].astype(np.int32), sy[ok].astype(np.int32)
            self.buf[iy, ix] = np.maximum(self.buf[iy, ix], col)
        z -= v * dt
        dead = (z <= 0.02)
        if dead.any():                                       # respawn far away
            self.pos[0:2, dead] = self.rng.uniform(-1.0, 1.0, (2, int(dead.sum())))
            z[dead] = 1.0
        return to_u8(self.buf)


class Torus(Animation):
    name = "torus"
    title = "a lit, glossy 3D torus tumbling in space (depth-buffered)"
    SPACING = 0.027            # surface units between samples: under 2 px at the nearest point,
                               # and each sample is drawn as a 2x2 dot, so the surface is closed

    def __init__(self, width, height, seed=None):
        super().__init__(width, height, seed)
        big, small = 1.0, 0.45
        # Even spacing over the surface: rings round the outside of the torus are longer than
        # those inside, so they get more samples (a plain angle grid wastes them on the inside).
        tube = int(np.ceil(TAU * small / self.SPACING))
        ths, phs = [], []
        for th in np.linspace(0, TAU, tube, endpoint=False):
            n = int(np.ceil(TAU * (big + small * np.cos(th)) / self.SPACING))
            ths.append(np.full(n, th))
            phs.append(np.linspace(0, TAU, n, endpoint=False) + th * 0.37)   # stagger the rings
        th, ph = np.concatenate(ths).astype(F32), np.concatenate(phs).astype(F32) % TAU
        ring = big + small * np.cos(th)
        # Separate contiguous 1-D arrays: on the Pi, 1-D take() is several times faster than
        # fancy-indexing a (6, n) block, and explicit multiply-adds beat a tiny matmul.
        self.X, self.Y, self.Z = ring * np.cos(ph), ring * np.sin(ph), small * np.sin(th)
        self.NX, self.NY, self.NZ = np.cos(th) * np.cos(ph), np.cos(th) * np.sin(ph), np.sin(th)
        self.hue0 = ph / TAU
        self.dist = F32(3.6)
        self.focal = F32(min(width, height) * 1.05)
        light = np.array([-0.5, -0.8, -0.6], dtype=F32)
        self.light = light / np.linalg.norm(light)
        half = self.light + np.array([0, 0, -1], dtype=F32)   # Blinn half-vector, viewer at -z
        self.half = half / np.linalg.norm(half)

    @staticmethod
    def _rotation(a, b, c):
        ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
        rx = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]], dtype=F32)
        ry = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]], dtype=F32)
        rz = np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]], dtype=F32)
        return rz @ ry @ rx

    def frame(self, t):
        r = self._rotation(t * 0.9, t * 0.55, t * 0.3)
        # Cull most back-facing samples: only the rotated normal's z is needed for that.
        nz = r[2, 0] * self.NX + r[2, 1] * self.NY + r[2, 2] * self.NZ
        front = np.flatnonzero(nz < 0.15)
        x0, y0, z0 = self.X.take(front), self.Y.take(front), self.Z.take(front)
        z = r[2, 0] * x0 + r[2, 1] * y0 + r[2, 2] * z0 + self.dist
        inv = self.focal / z
        sx = ((r[0, 0] * x0 + r[0, 1] * y0 + r[0, 2] * z0) * inv + self.w / 2).astype(np.int32)
        sy = ((r[1, 0] * x0 + r[1, 1] * y0 + r[1, 2] * z0) * inv + self.h / 2).astype(np.int32)
        ok = (sx.view(np.uint32) < self.w - 1) & (sy.view(np.uint32) < self.h - 1)
        if not ok.all():                                     # (it normally fits the screen)
            front, z, sx, sy = front[ok], z[ok], sx[ok], sy[ok]
        # Each sample covers a 2x2 block, so the surface stays closed where it is seen at an
        # angle; the depth buffer keeps the nearest sample per pixel.
        idx = sy * self.w + sx
        idx = np.concatenate((idx, idx + 1, idx + self.w, idx + self.w + 1))
        z = np.tile(z, 4)
        zbuf = np.full(self.w * self.h, np.inf, dtype=F32)
        np.minimum.at(zbuf, idx, z)
        win = np.flatnonzero(z <= zbuf.take(idx))
        sel, idx = np.tile(front, 4).take(win), idx.take(win)
        # Light the winners with their unrotated normals: L . (R n) = (R^T L) . n
        nx, ny, nz = self.NX.take(sel), self.NY.take(sel), self.NZ.take(sel)
        lt, hf = r.T @ self.light, r.T @ self.half
        diffuse = np.clip(lt[0] * nx + lt[1] * ny + lt[2] * nz, 0.0, 1.0)
        s1 = np.clip(hf[0] * nx + hf[1] * ny + hf[2] * nz, 0.0, 1.0)
        s4 = (s1 * s1) ** 2
        s8 = s4 * s4
        spec = s8 * s8 * s8 * s4                             # ^28, without the slow pow()
        col = hsv(self.hue0.take(sel) + t * 0.04, 0.85 - 0.6 * spec, 0.12 + 0.75 * diffuse)
        col += spec[:, None] * 0.8
        img = np.zeros((self.w * self.h, 3), dtype=F32)
        img[idx] = col
        return to_u8(img.reshape(self.h, self.w, 3))


class Life(_Stepped):
    name = "life"
    title = "Conway's Game of Life with glowing trails; reseeds when it settles"
    STEP_HZ = 14.0
    MAX_STEPS = 2

    def __init__(self, width, height, seed=None):
        super().__init__(width, height, seed)
        self.glow = np.zeros((height, width, 3), dtype=F32)
        self.history: list[int] = []
        self.hue = 0.0
        self._seed_board()
        self.last_t = 0.0

    def _seed_board(self):
        self.alive = self.rng.random((self.h, self.w)) < 0.32
        self.age = np.zeros((self.h, self.w), dtype=F32)
        self.history.clear()
        self.hue = float(self.rng.random())

    def step(self):
        a = self.alive.astype(np.uint8)
        n = sum(np.roll(np.roll(a, dy, 0), dx, 1)
                for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        self.alive = (n == 3) | (self.alive & (n == 2))
        self.age = np.where(self.alive, self.age + 1.0, 0.0)
        # Settled (a still life or a short cycle) or nearly empty: start a new board.
        key = hash(self.alive.tobytes())
        if key in self.history or self.alive.mean() < 0.02:
            self._seed_board()
        self.history = (self.history + [key])[-24:]
        # Newborn cells take the board's hue; survivors drift away from it as they age.
        hue = self.hue + np.minimum(self.age, 30.0) * 0.015
        self.col = hsv(hue, 0.8, 1.0)

    def draw(self, t):
        dt = min(t - self.last_t, 0.2)
        self.last_t = t
        self.glow *= F32(0.06 ** dt)                         # dead cells fade over ~0.5 s
        if hasattr(self, "col"):
            self.glow[self.alive] = self.col[self.alive]
        return to_u8(self.glow)


ORIGINALS = (Fire, Warp, Torus, Life)
