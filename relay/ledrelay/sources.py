"""Where frames come from: an NDI source (Resolume's composition output) or a test pattern.

A source has read(timeout) -> PIL image or None, `connected` (frames are arriving), `name`
and close().
"""
from __future__ import annotations

import logging
import math
import time

import numpy as np
from PIL import Image, ImageDraw

log = logging.getLogger(__name__)


class PatternSource:
    """A moving pattern at `fps` (SOURCE=test): checks the relay -> Wi-Fi -> Pi path without
    Resolume. 4:3 on purpose, so the panel shows the cover crop."""

    def __init__(self, fps: float = 60.0, size: tuple[int, int] = (320, 240),
                 clock=time.monotonic, sleep=time.sleep):
        self.fps, self.size, self.clock, self.sleep = fps, size, clock, sleep
        self.name = "test pattern"
        self.connected = True
        self.frame_size = size
        w, h = size
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        self._diag = (x / w + y / h) / 2
        self._x, self._y = x, y
        self._t0 = clock()
        self._n = 0

    def read(self, timeout: float) -> Image.Image | None:
        due = self._t0 + self._n / self.fps
        wait = due - self.clock()
        if wait > timeout:
            self.sleep(timeout)
            return None
        if wait > 0:
            self.sleep(wait)
        t = self._n / self.fps
        self._n += 1
        w, h = self.size
        h6 = (self._diag + t * 0.15) % 1.0 * 6          # hue sweep, fully saturated
        rgb = np.stack([np.clip(np.abs(h6 - 3) - 1, 0, 1),
                        np.clip(2 - np.abs(h6 - 2), 0, 1),
                        np.clip(2 - np.abs(h6 - 4), 0, 1)], axis=-1)
        bx, by = w / 2 + w * 0.32 * math.cos(t * 1.3), h / 2 + h * 0.32 * math.sin(t * 1.9)
        ball = ((self._x - bx) ** 2 + (self._y - by) ** 2) < (h * 0.12) ** 2
        rgb[ball] = 1.0
        img = Image.fromarray((rgb * 255).astype(np.uint8))
        ImageDraw.Draw(img).text((6, 6), f"relay test {t:6.1f}s", fill=(255, 255, 255))
        return img

    def close(self) -> None:
        pass


class NdiSource:
    """Receives one NDI source (the first whose name contains `name_filter`). The NDI runtime is
    loaded here, not at import, so tests and SOURCE=test work without it.

    bandwidth "lowest" asks the sender for its preview stream (Resolume: 640 px on the long side,
    full frame rate), which is plenty for a 128 px panel and a quarter of the decoding work."""

    RECONNECT_AFTER = 10.0         # no video for this long: drop the receiver, look again

    def __init__(self, name_filter: str, extra_ips: tuple[str, ...] = (), bandwidth: str = "lowest",
                 timeout: float = 3.0, clock=time.monotonic):
        import NDIlib as ndi
        self.ndi, self.filter, self.timeout, self.clock = ndi, name_filter.lower(), timeout, clock
        self.bandwidth = (ndi.RECV_BANDWIDTH_LOWEST if bandwidth == "lowest"
                          else ndi.RECV_BANDWIDTH_HIGHEST)
        if not ndi.initialize():
            raise RuntimeError("the NDI runtime did not start (it supports x86-64 with SSE4.2 and arm64)")
        fc = ndi.FindCreate()
        fc.show_local_sources = True
        if extra_ips:
            fc.extra_ips = ",".join(extra_ips)
        self.finder = ndi.find_create_v2(fc)
        if self.finder is None:
            raise RuntimeError("could not start NDI discovery")
        self.recv = None
        self.name: str | None = None
        self.frame_size: tuple[int, int] | None = None
        self.last_frame_at = float("-inf")
        self._connected_at = float("-inf")
        self._logged_at = float("-inf")

    @property
    def connected(self) -> bool:
        return self.recv is not None and self.clock() - self.last_frame_at < self.timeout

    def _connect(self) -> bool:
        ndi = self.ndi
        sources = ndi.find_get_current_sources(self.finder)
        match = [s for s in sources if self.filter in s.ndi_name.lower()]
        now = self.clock()
        if not match:
            if now - self._logged_at > 30:
                self._logged_at = now
                log.info("waiting for an NDI source matching %r; seen: %s", self.filter,
                         ", ".join(s.ndi_name for s in sources) or "none")
            return False
        rc = ndi.RecvCreateV3()
        rc.color_format = ndi.RECV_COLOR_FORMAT_RGBX_RGBA
        rc.bandwidth = self.bandwidth
        rc.ndi_recv_name = "ledmatrix-relay"
        self.recv = ndi.recv_create_v3(rc)
        if self.recv is None:
            raise RuntimeError("could not create an NDI receiver")
        ndi.recv_connect(self.recv, match[0])
        self.name, self._connected_at = match[0].ndi_name, now
        log.info("receiving NDI from %s (%s)", match[0].ndi_name, match[0].url_address)
        return True

    def _disconnect(self, why: str) -> None:
        log.info("NDI: %s; looking for the source again", why)
        self.ndi.recv_destroy(self.recv)
        self.recv = None

    def read(self, timeout: float) -> Image.Image | None:
        ndi = self.ndi
        if self.recv is None and not self._connect():
            ndi.find_wait_for_sources(self.finder, int(timeout * 1000))
            return None
        t, v, a, m = ndi.recv_capture_v2(self.recv, int(timeout * 1000))
        now = self.clock()
        if t == ndi.FRAME_TYPE_VIDEO:
            try:
                rgba = v.FourCC == ndi.FOURCC_VIDEO_TYPE_RGBA
                img = Image.frombytes("RGBA" if rgba else "RGB", (v.xres, v.yres), v.data,
                                      "raw", "RGBA" if rgba else "RGBX", v.line_stride_in_bytes)
                self.frame_size = (v.xres, v.yres)
            finally:
                ndi.recv_free_video_v2(self.recv, v)
            self.last_frame_at = now
            return img
        if t == ndi.FRAME_TYPE_AUDIO:
            ndi.recv_free_audio_v2(self.recv, a)
        elif t == ndi.FRAME_TYPE_METADATA:
            ndi.recv_free_metadata(self.recv, m)
        since = max(self.last_frame_at, self._connected_at)
        if now - since > self.RECONNECT_AFTER:
            self._disconnect(f"no video for {self.RECONNECT_AFTER:.0f} s")
        return None

    def close(self) -> None:
        if self.recv is not None:
            self.ndi.recv_destroy(self.recv)
        self.ndi.find_destroy(self.finder)
        self.ndi.destroy()


def open_source(cfg):
    if cfg.source == "test":
        return PatternSource(fps=cfg.max_fps)
    return NdiSource(cfg.ndi_source, cfg.ndi_extra_ips, cfg.ndi_bandwidth)
