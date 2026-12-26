"""UDP to the Pi in the ledwire format."""
from __future__ import annotations

import logging
import random
import socket
import time

import ledwire

log = logging.getLogger(__name__)


class Sender:
    RESOLVE_EVERY = 30.0          # re-resolve a host name now and then (DHCP may move the Pi)

    def __init__(self, host: str, port: int, clock=time.monotonic):
        self.host, self.port, self.clock = host, port, clock
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 1 << 20)
        # A restarted relay starts its frame numbers elsewhere; the Pi tells streams apart by
        # address and port, so the number only has to increase within one run.
        self.frame = random.getrandbits(32)
        self.frames_sent = 0
        self.bytes_sent = 0
        self.errors = 0
        self._addr: tuple[str, int] | None = None
        self._resolved_at = float("-inf")
        self._error_logged_at = float("-inf")

    def _target(self) -> tuple[str, int] | None:
        now = self.clock()
        if self._addr is None or now - self._resolved_at > self.RESOLVE_EVERY:
            self._resolved_at = now
            try:
                info = socket.getaddrinfo(self.host, self.port, socket.AF_INET, socket.SOCK_DGRAM)
                self._addr = info[0][4][:2]
            except OSError as e:
                self._fail(f"cannot resolve {self.host}: {e}")
        return self._addr

    def _fail(self, message: str) -> None:
        self.errors += 1
        now = self.clock()
        if now - self._error_logged_at > 10:
            self._error_logged_at = now
            log.warning("%s", message)

    def send(self, data: bytes, codec: int, size: tuple[int, int]) -> None:
        addr = self._target()
        if addr is None:
            return
        self.frame = (self.frame + 1) & 0xFFFFFFFF
        try:
            for datagram in ledwire.split(data, codec, size[0], size[1], self.frame):
                self.sock.sendto(datagram, addr)
                self.bytes_sent += len(datagram)
            self.frames_sent += 1
        except OSError as e:
            self._fail(f"sending to {addr[0]}:{addr[1]} failed: {e}")

    def end(self) -> None:
        """Tell the Pi the stream stopped (twice: either may get lost on Wi-Fi)."""
        addr = self._target()
        if addr is None:
            return
        for _ in range(2):
            try:
                self.sock.sendto(ledwire.end_of_stream(self.frame), addr)
            except OSError as e:
                self._fail(f"sending to {addr[0]}:{addr[1]} failed: {e}")

    def close(self) -> None:
        self.sock.close()
