"""The relay loop: source frame -> panel-sized JPEG -> Pi, with a frame-rate cap, skipping of
unchanged frames, a keepalive while the picture stands still, and an end-of-stream message when
the source goes away (the Pi then goes back to its own mode at once)."""
from __future__ import annotations

import logging
import threading
import time
from collections import deque

import ledwire

from . import frames

log = logging.getLogger(__name__)

KEEPALIVE = 1.0               # resend an unchanged frame this often (the Pi times out after 3 s)


class Stats:
    """Thread-safe numbers for the status page; the relay loop writes, HTTP threads read."""

    def __init__(self, cfg, clock=time.monotonic):
        self.cfg, self.clock = cfg, clock
        self.lock = threading.Lock()
        self.started = clock()
        self.beat_at = clock()
        self.source_name: str | None = None
        self.source_connected = False
        self.source_size: tuple[int, int] | None = None
        self.streaming = False
        self.quality = cfg.quality
        self.last_jpeg: bytes | None = None
        self._sent: deque[tuple[float, int]] = deque()    # (time, bytes) over the last 2 s
        self._received: deque[float] = deque()            # source frame times, last 2 s
        self.unchanged = 0                                # frames skipped as identical

    def sent(self, now: float, size: int, quality: int, jpeg: bytes) -> None:
        with self.lock:
            self._sent.append((now, size))
            while self._sent and self._sent[0][0] < now - 2.0:
                self._sent.popleft()
            self.quality, self.last_jpeg = quality, jpeg

    def received(self, now: float) -> None:
        with self.lock:
            self._received.append(now)
            while self._received and self._received[0] < now - 2.0:
                self._received.popleft()

    @staticmethod
    def _rate(times: list[float]) -> float:
        span = times[-1] - times[0] if len(times) > 1 else 0.0
        return (len(times) - 1) / span if span > 0 else 0.0

    def snapshot(self) -> dict:
        now = self.clock()
        with self.lock:
            sent = [s for s in self._sent if s[0] >= now - 2.0]
            received = [t for t in self._received if t >= now - 2.0]
        fps = self._rate([s[0] for s in sent])
        total = sum(s[1] for s in sent)
        c = self.cfg
        return {
            "target": f"{c.host}:{c.port}", "panel": f"{c.size[0]}x{c.size[1]}", "fit": c.fit,
            "source": c.source if c.source == "test" else f"ndi '{c.ndi_source}'",
            "source_name": self.source_name, "source_connected": self.source_connected,
            "source_size": "x".join(map(str, self.source_size)) if self.source_size else None,
            "source_fps": round(self._rate(received), 1), "unchanged_frames": self.unchanged,
            "streaming": self.streaming, "fps": round(fps, 1),
            "kb_per_frame": round(total / max(len(sent), 1) / 1024, 1),
            "mbps": round(total * 8 / 2.0 / 1e6, 2), "jpeg_quality": self.quality,
            "max_fps": c.max_fps, "max_mbps": c.max_mbps,
            "uptime_s": round(now - self.started), "loop_age_s": round(now - self.beat_at, 1),
        }


class Relay:
    def __init__(self, cfg, source, sender, stats: Stats | None = None, clock=time.monotonic):
        self.cfg, self.source, self.sender, self.clock = cfg, source, sender, clock
        self.stats = stats or Stats(cfg, clock)
        self.streaming = False
        # Frame-rate cap as a budget refilled 5 % faster than max_fps (at most 2 frames saved
        # up): a source at exactly max_fps passes whole despite jitter in its frame times, a
        # faster one is held to ~max_fps.
        self._credit, self._credit_at = 2.0, clock()
        self.last_sent_at = float("-inf")
        self._pixels: bytes | None = None
        self._jpeg: bytes | None = None

    def step(self, timeout: float = 0.5) -> None:
        img = self.source.read(timeout)
        now = self.clock()
        st = self.stats
        st.beat_at = now
        st.source_name = getattr(self.source, "name", None)
        st.source_connected = self.source.connected
        st.source_size = getattr(self.source, "frame_size", None)
        if img is None:
            if self.streaming and not self.source.connected:
                log.info("source stopped; told the Pi the stream ended")
                self.sender.end()
                self._set_streaming(False)
            elif self.streaming and now - self.last_sent_at >= KEEPALIVE:
                self._send(self._jpeg, now, st.quality)
            return
        st.received(now)
        self._credit = min(2.0, self._credit + (now - self._credit_at) * self.cfg.max_fps * 1.05)
        self._credit_at = now
        if self._credit < 1.0:
            return                                           # above max_fps: skip this one
        small = frames.fit(img, self.cfg.size, self.cfg.fit)
        pixels = small.tobytes()
        if pixels == self._pixels and now - self.last_sent_at < KEEPALIVE:
            st.unchanged += 1
            return                                           # nothing changed on the panel
        jpeg, quality = frames.encode_jpeg(small, self.cfg.quality, self.cfg.frame_budget)
        self._pixels, self._jpeg = pixels, jpeg
        self._credit -= 1.0
        self._send(jpeg, now, quality)

    def _send(self, jpeg: bytes, now: float, quality: int) -> None:
        self.sender.send(jpeg, ledwire.JPEG, self.cfg.size)
        self.last_sent_at = now
        self.stats.sent(now, len(jpeg), quality, jpeg)
        if not self.streaming:
            log.info("streaming to %s:%d", self.cfg.host, self.cfg.port)
            self._set_streaming(True)

    def _set_streaming(self, on: bool) -> None:
        self.streaming = self.stats.streaming = on

    def run(self, stop: threading.Event) -> None:
        while not stop.is_set():
            self.step()

    def close(self) -> None:
        if self.streaming:
            self.sender.end()
            self._set_streaming(False)
