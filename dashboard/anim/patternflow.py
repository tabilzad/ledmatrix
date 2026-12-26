# SPDX-License-Identifier: CC-BY-SA-4.0
"""Six patterns ported from Patternflow (https://github.com/engmung/Patternflow).

Patterns by Seunghun LEE, licensed CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/).
Changes: rewritten from per-pixel JavaScript to whole-frame numpy, knobs fixed at the
originals' default values, and laid out for a 128x128 screen instead of 128x64.
As an adaptation, this file is licensed CC BY-SA 4.0 too (the rest of the repo is not affected).
"""
from __future__ import annotations

import numpy as np

from .base import F32, TAU, Animation, hsv, stack, to_u8

CREDIT = "Patternflow '{}' by Seunghun LEE, CC BY-SA 4.0"


class Neon(Animation):
    name = "neon"
    title = "liquid plasma with warped neon ridges"
    credit = CREDIT.format("a big hit")

    def frame(self, t):
        s, chaos = F32(0.1), F32(1.0)
        nx, ny = self.x * s, self.y * s
        v1 = np.sin(nx + t)                                    # row
        v2 = np.cos(ny - t * 0.8)                              # column
        warp_x = np.sin(ny * 2.0 + t) * chaos                  # column
        warp_y = np.cos(nx * 2.0 - t * 1.2) * chaos            # row
        v3 = np.sin((nx + warp_x) * 1.5 + t * 1.5)
        v4 = np.cos((ny + warp_y) * 1.5 - t)
        field = np.abs(v1 + v2 + v3 + v4)
        val = np.clip(1.0 - field * 0.5, 0.0, 1.0) ** 3
        val = np.clip(val * 2.5, 0.0, 1.0)
        hue = 0.5 + nx * 0.1 + ny * 0.1 + field * 0.05
        return to_u8(hsv(hue, 1.0 - val * 0.2, val))


class Vortex(Animation):
    name = "vortex"
    title = "fluid colour field stirred by three moving vortices"
    credit = CREDIT.format("0524")

    def __init__(self, width, height, seed=None):
        super().__init__(width, height, seed)
        self.nx = (self.x / width * 2.0 - 1.0) * F32(width / height)
        self.ny = self.y / height * 2.0 - 1.0

    def frame(self, t):
        t = F32(t * 0.5)
        wx, wy = self.nx, self.ny
        for i in range(3):                                     # 1 + floor(vortices=2)
            cx = F32(0.5 * np.sin(t * (0.8 + i * 0.3) + i * 1.5))
            cy = F32(0.3 * np.cos(t * (0.6 + i * 0.4) + i * 2.0))
            dx, dy = wx - cx, wy - cy
            dist = np.sqrt(dx * dx + dy * dy) + 0.1
            swirl = np.sin(dist * 3.0 - t) * 0.5 / dist        # radius knob 0.5
            c, s = np.cos(swirl), np.sin(swirl)
            wx, wy = dx * c - dy * s + cx, dx * s + dy * c + cy
        fluid = np.sin(wx * 4.0) * np.cos(wy * 4.0) + np.sin(wx * 2.0 + t)
        norm = (fluid + 2.0) * 0.25
        hue = 0.6 + norm * 0.3 + 0.5 * np.sin(wx * wy + t)     # colour spread 0.5
        bright = np.minimum(1.0, norm * 1.5)
        rgb = hsv(hue, 0.9 - (1.0 - bright) * 0.4, bright)
        rgb *= 255.0
        rgb[norm > 0.75] += np.array([150, 150, 255], dtype=F32)   # hot cores
        rgb[norm <= 0.1] = 0.0
        return to_u8(rgb, 1.0)


class Tendrils(Animation):
    name = "tendrils"
    title = "bio-luminescent tendrils drifting through each other"
    credit = CREDIT.format("0520")

    def frame(self, t):
        freq, thick = F32(0.09), F32(1.75)                     # density 0.5, thickness 0.5
        nx, ny = self.x * freq, self.y * freq
        f1 = np.sin(nx + t) * np.cos(ny + t * 0.5)             # separable: row * column
        f2 = np.sin(ny - t * 0.7) * np.cos(nx - t * 0.3)
        v1 = np.sin((nx + f1 * 1.5) * 2.0 - t * 0.8)
        v2 = np.cos((ny + f2 * 1.5) * 2.0 + t * 1.1)
        centre = np.abs(v1 + v2)
        val = np.clip(np.exp(-((centre - 0.4) ** 2) * thick) * 1.8, 0.0, 1.0)
        hue = 0.2 + 0.5 * (self.x / self.w) + f1 * 0.1 + t * 0.04
        return to_u8(hsv(hue, np.clip(1.0 - val * 0.4, 0.5, 1.0), val))


class Kaleido(Animation):
    name = "kaleido"
    title = "five-fold kaleidoscope around a twisting vortex"
    credit = CREDIT.format("0526")

    def __init__(self, width, height, seed=None):
        super().__init__(width, height, seed)
        nx = (self.x / width * 2.0 - 1.0) * F32(width / height)
        ny = self.y / height * 2.0 - 1.0
        self.radius = np.sqrt(nx * nx + ny * ny) + 0.001
        angle = np.arctan2(ny, nx) % (TAU / 5)                 # 5 sectors (k1 = 0.3)
        slice_ = TAU / 5
        self.angle = np.where(angle > slice_ * 0.5, slice_ - angle, angle)
        self.kx = np.cos(self.angle) * self.radius
        self.ky = np.sin(self.angle) * self.radius
        self.vdist = np.sqrt((self.kx - 0.2) ** 2 + self.ky ** 2) + 0.05
        self.ring = np.abs(self.radius - 0.8) < 0.02

    def frame(self, t):
        t = F32(t * 0.96)                                      # speed k2 = 1.6
        force = np.sin(self.vdist * 1.2 - t) * (0.75 / self.vdist)
        c, s = np.cos(force), np.sin(force)
        wx = self.kx * c - self.ky * s
        wy = self.kx * s + self.ky * c
        norm = np.abs(np.sin(wx * 6.0 + t) * np.cos(wy * 6.0 - t))
        hue = 0.55 + self.radius * 0.2 + np.cos(self.angle * 4.0 + t) * 0.15
        br = np.minimum(1.0, norm * 1.6) * (1.1 - self.radius * 0.5)
        rgb = stack((np.sin(hue * 6.28) * 0.5 + 0.5) * 255.0 * br,
                    (np.sin(hue * 6.28 + 2.0) * 0.5 + 0.5) * 230.0 * br,
                    255.0 * br, norm.shape)
        lit = norm > 0.15
        rgb[lit & self.ring] = 255.0
        rgb[~lit] = 0.0
        return to_u8(rgb, 1.0)


class Contours(Animation):
    name = "contours"
    title = "topographic contour lines over a moving landscape"
    credit = CREDIT.format("0529")

    def frame(self, t):
        t = F32(t * 0.8)                                       # speed 2.0
        levels, thick = F32(13.0), F32(0.106)
        rx = (self.x - self.w * 0.5) / self.w
        ry = (self.y - self.h * 0.5) / self.h
        field = (np.sin(rx * 6.0 + t) + np.sin(ry * 5.0 - t * 0.8)
                 + np.sin((rx + ry) * 4.0 + F32(np.sin(t) * 2.0)))
        lf = (field / 3.0 * 0.5 + 0.5) * levels
        level = np.floor(lf)
        frac = lf - level
        di = np.minimum(frac, 1.0 - frac)
        core = np.clip(1.0 - di / thick, 0.0, 1.0)
        rgb = hsv(0.55 + level * 0.09, 1.0 - core * 0.7, core ** 0.6)
        rgb[di >= thick] = 0.0
        return to_u8(rgb)


class Spiral(Animation):
    name = "spiral"
    title = "rainbow spiral with chromatic aberration"
    credit = CREDIT.format("0629")

    def __init__(self, width, height, seed=None):
        super().__init__(width, height, seed)
        dx, dy = self.x - width / 2, self.y - height / 2
        self.dist = np.sqrt(dx * dx + dy * dy)
        self.angle = np.arctan2(dy, dx)

    def frame(self, t):
        t = F32(t * 1.5)                                       # speed 1.5
        shift, k = F32(3.2), F32(0.25)                         # split 0.4, density 2.0
        d = self.dist * 0.05 - t
        base = self.angle - t * 2.0
        chans = []
        for phase, amount in ((0.0, 1.0), (1.0, 0.5), (2.0, -0.5)):
            wave = np.sin((self.dist + np.sin(d + phase) * shift * amount) * k + base + phase)
            chans.append(wave * 0.5 + 0.5)
        r, g, b = chans
        rgb = stack(r * 191.25, g * 216.75, b * 165.75, r.shape)   # colour bias 0.5
        rgb[(r > 0.85) & (g > 0.85) & (b > 0.85)] = 255.0
        return to_u8(rgb, 1.0)


PATTERNS = (Neon, Vortex, Tendrils, Kaleido, Contours, Spiral)
