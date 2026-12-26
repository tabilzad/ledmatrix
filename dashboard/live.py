"""Live mode: frames streamed by the relay (relay/ledrelay, e.g. Resolume's NDI output) are
shown as they arrive.

The relay sends each frame as a JPEG split into UDP datagrams (wire format: ledwire). This side
reassembles them, decodes only the newest complete frame (a JPEG takes 1.5-3 ms on the Zero 2 W)
and drops older or incomplete ones: on Wi-Fi a late frame is worth less than the next one.

The socket listens on every interface (live.port in dashboard.yaml, default 47338), so anything
on the network can send frames; live.allow limits it to given addresses. A stream "takes over"
the screen from the other modes while it runs (ledmatrix live auto on|off), and the panel goes
back when the relay says the stream ended or nothing arrives for live.timeout_seconds.
"""
from __future__ import annotations

import io
import ipaddress
import logging
import socket
from collections import deque
from dataclasses import dataclass, field

from PIL import Image, ImageDraw, JpegImagePlugin  # noqa: F401  (plugin: before the privilege drop)

import ledwire

from . import fonts

log = logging.getLogger(__name__)

MAX_PIXELS = 1024 * 1024        # refuse JPEGs that claim to be larger (decompression bombs)
MAX_PARTIAL = 4                 # incomplete frames kept while waiting for their missing chunks
STATS_WINDOW = 2.0              # seconds of history behind fps / loss figures


@dataclass
class _Partial:
    codec: int
    size: tuple[int, int]
    count: int
    started: float
    chunks: dict[int, bytes] = field(default_factory=dict)

    @property
    def complete(self) -> bool:
        return len(self.chunks) == self.count

    def data(self) -> bytes:
        return b"".join(self.chunks[i] for i in range(self.count))


def decode(codec: int, size: tuple[int, int], data: bytes, panel: tuple[int, int]) -> Image.Image:
    """An RGB image of the panel's size; raises ValueError for anything undecodable."""
    try:
        if codec == ledwire.JPEG:
            img = Image.open(io.BytesIO(data))
            if img.format != "JPEG" or img.width * img.height > MAX_PIXELS:
                raise ValueError(f"not a usable JPEG ({img.format} {img.size})")
            img = img.convert("RGB")
        elif codec == ledwire.RAW_RGB:
            img = Image.frombytes("RGB", size, data)
        else:
            raise ValueError(f"codec {codec}")
    except (OSError, SyntaxError, Image.DecompressionBombError) as e:
        raise ValueError(str(e)) from None
    return img if img.size == panel else img.resize(panel, Image.BILINEAR)


class LiveReceiver:
    def __init__(self, port: int = ledwire.DEFAULT_PORT, host: str = "0.0.0.0", allow=(),
                 timeout: float = 3.0, size: tuple[int, int] = (128, 128)):
        self.size = size
        self.timeout = timeout
        self.allow = [ipaddress.ip_network(a, strict=False) for a in allow]
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
        self.sock.setblocking(False)
        self.sock.bind((host, port))
        self.frame: Image.Image | None = None      # newest decoded frame
        self.frame_id: int | None = None
        self.last_frame_at = float("-inf")         # monotonic time the newest frame completed
        self.ended = False                         # the relay said the stream stopped
        self.source: str | None = None             # "ip:port" of the newest frame's sender
        self.codec: str | None = None
        self.frames = 0                            # frames shown since start
        self.rejected = 0                          # datagrams refused (allowlist, garbage, decode)
        self._partial: dict[int, _Partial] = {}
        self._end: tuple[str, int] | None = None      # (sender, its last frame) from an END
        self._events: deque[tuple[float, bool, int]] = deque()   # (time, complete?, bytes)

    @property
    def port(self) -> int:
        return self.sock.getsockname()[1]

    def fileno(self) -> int:
        return self.sock.fileno()

    # --- receiving -------------------------------------------------------------------------

    def on_readable(self, now: float) -> bool:
        """Read every waiting datagram; returns True if a new frame replaced `frame`."""
        newest = None                              # (frame id, partial, addr) of newest complete
        while True:
            try:
                data, addr = self.sock.recvfrom(2048)
            except (BlockingIOError, InterruptedError):
                break
            except OSError:
                break
            if self.allow and not any(ipaddress.ip_address(addr[0]) in n for n in self.allow):
                self.rejected += 1
                continue
            chunk = ledwire.parse(data)
            if chunk is None:
                self.rejected += 1
                continue
            done = self._add(chunk, addr, now)
            if done and (newest is None or ledwire.newer(chunk.frame, newest[0])):
                newest = (chunk.frame, done, addr)
        if newest is None:
            return False
        frame_id, part, addr = newest
        if self._stale(f"{addr[0]}:{addr[1]}", frame_id):
            return False                           # completed just before an END in this batch
        try:
            img = decode(part.codec, part.size, part.data(), self.size)
        except ValueError as e:
            self.rejected += 1
            log.warning("undecodable live frame from %s: %s", addr[0], e)
            return False
        if self.source != f"{addr[0]}:{addr[1]}" or self.ended or self.frame is None:
            log.info("live stream from %s:%d (%s %dx%d)", addr[0], addr[1],
                     ledwire.CODECS[part.codec], *part.size)
        self.frame, self.frame_id, self.last_frame_at = img, frame_id, now
        self.source, self.codec, self.ended = f"{addr[0]}:{addr[1]}", ledwire.CODECS[part.codec], False
        self.frames += 1
        return True

    def _add(self, chunk: ledwire.Chunk, addr, now: float) -> _Partial | None:
        """File a chunk; returns its frame once complete. Frames older than the one on screen
        are ignored, unless they come from another sender (a restarted relay has a new port and
        counts anew) or the stream went quiet."""
        sender = f"{addr[0]}:{addr[1]}"
        if chunk.codec == ledwire.END:
            if self.source is None or self.source == sender:
                if not self.ended and self.frame is not None:
                    log.info("live stream from %s ended", addr[0])
                self.ended = True
                self._end = (sender, chunk.frame)
                self._partial.clear()
            return None
        if self._stale(sender, chunk.frame):
            return None                            # still in flight when the stream ended
        fresh = now - self.last_frame_at < self.timeout and not self.ended
        if (fresh and self.source == sender and self.frame_id is not None
                and not ledwire.newer(chunk.frame, self.frame_id)):
            return None
        part = self._partial.get(chunk.frame)
        if part is None:
            if len(self._partial) >= MAX_PARTIAL:
                oldest = min(self._partial.values(), key=lambda p: p.started)
                self._drop([k for k, p in self._partial.items() if p is oldest], now)
            part = self._partial[chunk.frame] = _Partial(
                chunk.codec, (chunk.width, chunk.height), chunk.count, now)
        if chunk.count != part.count or chunk.codec != part.codec:
            return None
        part.chunks[chunk.index] = chunk.payload
        if not part.complete:
            return None
        del self._partial[chunk.frame]
        # Anything still incomplete and older than this frame is never going to be shown.
        self._drop([k for k in self._partial if ledwire.newer(chunk.frame, k)], now)
        self._event(now, True, sum(map(len, part.chunks.values())))
        return part

    def _stale(self, sender: str, frame: int) -> bool:
        """A frame its sender had already sent before saying the stream ended."""
        return (self._end is not None and self._end[0] == sender
                and not ledwire.newer(frame, self._end[1]))

    def _drop(self, keys, now: float) -> None:
        for k in keys:
            del self._partial[k]
            self._event(now, False, 0)

    def _event(self, now: float, complete: bool, size: int) -> None:
        self._events.append((now, complete, size))
        while self._events and self._events[0][0] < now - STATS_WINDOW:
            self._events.popleft()

    # --- for the main loop -----------------------------------------------------------------

    def active(self, now: float) -> bool:
        """A stream is running: frames arrived recently and the relay hasn't said stop."""
        return self.frame is not None and not self.ended and now - self.last_frame_at < self.timeout

    def until_inactive(self, now: float) -> float:
        """Seconds until active() turns False without new frames (inf if it isn't active)."""
        return max(0.0, self.last_frame_at + self.timeout - now) if self.active(now) else float("inf")

    def stats(self, now: float) -> dict:
        events = [e for e in self._events if e[0] >= now - STATS_WINDOW]
        done = [e for e in events if e[1]]
        fps = (len(done) - 1) / (done[-1][0] - done[0][0]) if len(done) > 1 and done[-1][0] > done[0][0] else 0.0
        out = {"active": self.active(now), "port": self.port, "source": self.source,
               "codec": self.codec, "frames": self.frames, "rejected": self.rejected}
        if out["active"]:
            out.update(fps=round(fps, 1),
                       kb_per_frame=round(sum(e[2] for e in done) / max(len(done), 1) / 1024, 1),
                       incomplete_pct=round(100 * (len(events) - len(done)) / max(len(events), 1), 1))
        elif self.frame is not None:
            out["idle_seconds"] = round(now - self.last_frame_at)
        return out

    def close(self) -> None:
        self.sock.close()


# --- waiting screen (live mode, no stream) -----------------------------------------------------

MAGENTA = (255, 0, 200)
WHITE = (255, 255, 255)
CYAN = (0, 255, 255)
GREY = (110, 110, 110)


def render_waiting(size: tuple[int, int], port: int, ip: str | None, last_source: str | None,
                   ended: bool) -> Image.Image:
    """Live mode with nothing streaming: where to send frames, and what came last."""
    img = Image.new("RGB", size)
    draw = ImageDraw.Draw(img)
    W, H = size
    cx, cy = W // 2, 26
    draw.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=MAGENTA)          # broadcast icon
    for r in (10, 17):
        draw.arc([cx - r, cy - r, cx + r, cy + r], 140, 220, fill=MAGENTA, width=2)
        draw.arc([cx - r, cy - r, cx + r, cy + r], -40, 40, fill=MAGENTA, width=2)
    big, small = fonts.load("9x15B"), fonts.load("6x10")

    def centred(y, text, font, color):
        draw.text(((W - font.getlength(text)) // 2, y), text, font=font, fill=color)

    centred(50, "LIVE", big, WHITE)
    centred(70, "stream ended" if ended else "waiting for", small, CYAN)
    centred(81, "the relay", small, CYAN)
    centred(98, f"{ip or 'this Pi'}:{port}", small, GREY)
    if last_source:
        centred(H - 12, f"last: {last_source.split(':')[0]}", small, GREY)
    return img
