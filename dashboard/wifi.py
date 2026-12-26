"""Wi-Fi on the panel: connection attempts while offline, SSID and signal once connected.

NetworkManager is the source of truth:
  - `nmcli monitor` runs for the life of the dashboard and prints a line on every network event.
    It sleeps on D-Bus in between, so it costs nothing while nothing happens. Its lines are a
    trigger (plus the "connecting (prepare)" line, which marks each new attempt);
  - `nmcli -t -f GENERAL.STATE,... device show wlan0` gives the device state as NetworkManager's
    numeric code (locale-independent), read shortly after each event and every few seconds
    as a safety net;
  - signal strength (/proc/net/wireless) and the address (SIOCGIFADDR) come from the kernel.

Runs as the unprivileged 'daemon' user after the matrix drops root: reading NetworkManager state
over D-Bus needs no privileges. All times here are time.monotonic(): the wall clock jumps by
days when the Pi (no RTC) syncs it after connecting.

The screens use full-intensity colours only, because they are shown in eco mode (few bit
planes, see Display), where dim colours would vanish.
"""
from __future__ import annotations

import logging
import os
import shutil
import socket
import struct
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw

from . import fonts

log = logging.getLogger(__name__)

# NetworkManager device states (NMDeviceState)
UNMANAGED, UNAVAILABLE, DISCONNECTED = 10, 20, 30
PREPARE, CONFIG, NEED_AUTH, IP_CONFIG, IP_CHECK, SECONDARIES = 40, 50, 60, 70, 80, 90
ACTIVATED, DEACTIVATING, FAILED = 100, 110, 120
ACTIVATING = range(PREPARE, ACTIVATED)

PHASES = {
    UNMANAGED: "starting", UNAVAILABLE: "starting", DISCONNECTED: "searching",
    PREPARE: "joining", CONFIG: "joining", NEED_AUTH: "needs password",
    IP_CONFIG: "getting IP", IP_CHECK: "checking", SECONDARIES: "checking",
    ACTIVATED: "connected", DEACTIVATING: "disconnecting", FAILED: "failed",
}

# Why the last attempt failed, from NetworkManager's reason text (nmcli runs with LC_ALL=C).
HINTS = (
    ("secrets were required", "check password"),
    ("could not be found", "not in range"),
    ("took too long", "auth timed out"),
    ("supplicant", "auth failed"),
    ("dhcp", "no IP address"),
)

ENV = {"LC_ALL": "C", "PATH": "/usr/bin:/bin"}
QUERY_AFTER_EVENT = 0.3      # coalesce a burst of events into one query
POLL_OFFLINE = 10.0          # safety-net polls, in case an event is missed
POLL_ONLINE = 60.0
DETAILS_EVERY = 5.0         # seconds between signal-strength / IP refreshes while connected
RESPAWN_AFTER = 5.0          # nmcli monitor exited (e.g. D-Bus not up yet early in boot)
SYNCED_FLAG = Path("/run/systemd/timesync/synchronized")


def hint_for(reason: str) -> str | None:
    text = reason.lower()
    return next((hint for key, hint in HINTS if key in text), None)


def signal_words(dbm: int) -> str:
    return ("great" if dbm >= -55 else "good" if dbm >= -67 else
            "fair" if dbm >= -75 else "weak")


def clock_synced() -> bool:
    """True once systemd-timesyncd has set the clock (the Pi has no RTC)."""
    return SYNCED_FLAG.exists()


# --- state tracking (pure) ----------------------------------------------------------------

@dataclass
class WifiStatus:
    state: int | None = None           # NM device state; None = NetworkManager not reachable
    ssid: str | None = None
    attempt: int = 0                   # activation attempts since the link was last up
    offline_since: float = 0.0
    connected_since: float | None = None
    hint: str | None = None            # why the last attempt failed, if NM said
    ever_connected: bool = False
    signal_dbm: int | None = None
    ip: str | None = None

    @property
    def connected(self) -> bool:
        return self.state == ACTIVATED

    @property
    def phase(self) -> str:
        return PHASES.get(self.state, "starting")


class Tracker:
    """Folds NetworkManager state observations into a WifiStatus."""

    def __init__(self, now: float):
        self.status = WifiStatus(offline_since=now)
        self._counted = False          # current attempt already counted from a monitor line

    def new_attempt(self) -> None:
        if not self.status.connected:
            self.status.attempt += 1
            self._counted = True

    def update(self, state: int | None, reason: str, now: float) -> None:
        s = self.status
        prev, s.state = s.state, state
        if state == prev:
            return
        if state in ACTIVATING and (prev is None or prev not in ACTIVATING):
            if not self._counted:      # the monitor line was missed (or not parsed)
                s.attempt += 1
        if state not in ACTIVATING:
            self._counted = False
        if state == ACTIVATED:
            s.connected_since, s.attempt, s.hint, s.ever_connected = now, 0, None, True
        elif prev == ACTIVATED:
            s.offline_since, s.connected_since = now, None
        if state in (DISCONNECTED, FAILED) and s.attempt:
            s.hint = hint_for(reason) or s.hint


# --- NetworkManager + kernel ----------------------------------------------------------------

def _unescape(value: str) -> str:
    return value.replace("\\:", ":").replace("\\\\", "\\")


def parse_device_show(text: str) -> tuple[int | None, str, str]:
    """`nmcli -t -f GENERAL.STATE,GENERAL.REASON,GENERAL.CONNECTION device show` ->
    (state code, reason text, connection name)."""
    fields = {}
    for line in text.splitlines():
        key, _, value = line.partition(":")
        fields[key] = _unescape(value)
    try:
        state = int(fields.get("GENERAL.STATE", "").split()[0])
    except (IndexError, ValueError):
        state = None
    return state, fields.get("GENERAL.REASON", ""), fields.get("GENERAL.CONNECTION", "")


def parse_wireless(text: str, iface: str) -> int | None:
    """Signal level in dBm from /proc/net/wireless."""
    for line in text.splitlines():
        name, _, rest = line.strip().partition(":")
        if name == iface:
            try:
                return int(float(rest.split()[2]))
            except (IndexError, ValueError):
                return None
    return None


def ipv4_address(iface: str) -> str | None:
    try:
        import fcntl
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            packed = fcntl.ioctl(s.fileno(), 0x8915,                     # SIOCGIFADDR
                                 struct.pack("256s", iface.encode()[:15]))
        return socket.inet_ntoa(packed[20:24])
    except (ImportError, OSError):
        return None


class WifiMonitor:
    def __init__(self, iface: str, now: float):
        self.iface = iface
        self.tracker = Tracker(now)
        self._details_at, self._details_for = 0.0, None
        self._proc: subprocess.Popen | None = None
        self._buf = b""
        self._next_query = now
        self._next_spawn = now
        self._ssids: dict[str, str] = {}

    @classmethod
    def start(cls, iface: str, now: float) -> "WifiMonitor | None":
        if shutil.which("nmcli", path=ENV["PATH"]) is None:
            return None                   # not a NetworkManager system (e.g. the emulator)
        return cls(iface, now)

    # -- main-loop hooks --
    def fileno(self) -> int | None:
        return self._proc.stdout.fileno() if self._proc else None

    def next_wake(self) -> float:
        return min(self._next_query, self._next_spawn if self._proc is None else float("inf"))

    def on_readable(self, now: float) -> None:
        try:
            data = os.read(self.fileno(), 4096)
        except BlockingIOError:
            return
        if not data:
            log.info("nmcli monitor exited (rc %s); restarting", self._proc.wait())
            self._proc, self._buf = None, b""
            self._next_spawn = now + RESPAWN_AFTER
            return
        *lines, self._buf = (self._buf + data).split(b"\n")
        for line in lines:
            if line.decode(errors="replace").startswith(f"{self.iface}: connecting (prepare)"):
                self.tracker.new_attempt()
        self._next_query = min(self._next_query, now + QUERY_AFTER_EVENT)

    def tick(self, now: float) -> None:
        if self._proc is None and now >= self._next_spawn:
            self._spawn(now)
        if now >= self._next_query:
            self._query(now)
            self._next_query = now + (POLL_ONLINE if self.tracker.status.connected else POLL_OFFLINE)

    def status(self) -> WifiStatus:
        s = self.tracker.status
        now = time.monotonic()
        # Reading /proc/net/wireless asks the Wi-Fi firmware and takes ~9 ms on the Zero 2 W;
        # the main loop calls this every frame in animation mode, so refresh it now and then.
        fresh_link = self._details_for != s.connected_since      # (re)connected since last read
        if s.connected and (fresh_link or now - self._details_at >= DETAILS_EVERY):
            self._details_at, self._details_for = now, s.connected_since
            try:
                s.signal_dbm = parse_wireless(Path("/proc/net/wireless").read_text(), self.iface)
            except OSError:
                s.signal_dbm = None
            s.ip = ipv4_address(self.iface)
        return s

    def close(self) -> None:
        if self._proc:
            self._proc.terminate()

    # -- internals --
    def _spawn(self, now: float) -> None:
        try:
            self._proc = subprocess.Popen(["nmcli", "--colors", "no", "monitor"], env=ENV,
                                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                          stderr=subprocess.DEVNULL)
            os.set_blocking(self._proc.stdout.fileno(), False)
        except OSError as e:
            log.warning("nmcli monitor: %s", e)
            self._proc, self._next_spawn = None, now + RESPAWN_AFTER

    def _nmcli(self, *args: str) -> str | None:
        try:
            r = subprocess.run(["nmcli", *args], env=ENV, capture_output=True, text=True,
                               timeout=15)
        except (OSError, subprocess.TimeoutExpired) as e:
            log.warning("nmcli %s: %s", args[-1], e)
            return None
        return r.stdout if r.returncode == 0 else None

    def _query(self, now: float) -> None:
        out = self._nmcli("-t", "-f", "GENERAL.STATE,GENERAL.REASON,GENERAL.CONNECTION",
                          "device", "show", self.iface)
        state, reason, connection = parse_device_show(out) if out else (None, "", "")
        before = self.tracker.status.state
        self.tracker.update(state, reason, now)
        if state != before:
            log.info("wifi: %s (%s)%s", PHASES.get(state, "NetworkManager not reachable"),
                     state, f" - {reason}" if state in (DISCONNECTED, FAILED) and reason else "")
        ssid = self._ssid(connection) if state is not None else None
        if ssid:
            self.tracker.status.ssid = ssid

    def _ssid(self, connection: str) -> str | None:
        """SSID of the active connection, else of the first saved Wi-Fi profile (cached)."""
        if not connection:
            if self.tracker.status.ssid:
                return None
            out = self._nmcli("-t", "-f", "NAME,TYPE", "connection", "show") or ""
            names = [n for n, _, t in (line.rpartition(":") for line in out.splitlines())
                     if t == "802-11-wireless"]
            if not names:
                return None
            connection = _unescape(names[0])
        if connection not in self._ssids:
            out = self._nmcli("-t", "-g", "802-11-wireless.ssid", "connection", "show", connection)
            if out is None:
                return None
            self._ssids[connection] = _unescape(out.strip()) or connection
        return self._ssids[connection]


class FakeWifi:
    """Scripted boot for --fake (emulator demo): a failed attempt, then a connection."""

    SCRIPT = ((0, None, ""), (3, DISCONNECTED, ""), (5, CONFIG, ""),
              (9, FAILED, "802.1X supplicant took too long to authenticate"),
              (10, DISCONNECTED, ""), (12, CONFIG, ""), (15, IP_CONFIG, ""), (17, ACTIVATED, ""))

    def __init__(self, now: float):
        self.t0 = self._now = now
        self.tracker = Tracker(now)
        self.tracker.status.ssid = "HomeWiFi"

    def fileno(self):
        return None

    def next_wake(self) -> float:
        return self.t0 + next((t for t, *_ in self.SCRIPT if self.t0 + t > self._now), 1e9)

    def tick(self, now: float) -> None:
        self._now = now
        state, reason = next((s, r) for t, s, r in reversed(self.SCRIPT) if now - self.t0 >= t)
        self.tracker.update(state, reason, now)

    def status(self) -> WifiStatus:
        s = self.tracker.status
        if s.connected:
            s.signal_dbm, s.ip = -52, "192.168.1.50"
        return s

    def close(self) -> None:
        pass


# --- screens ---------------------------------------------------------------------------------

WHITE = (255, 255, 255)
YELLOW = (255, 255, 0)
CYAN = (0, 255, 255)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
# Layout (128x128): Wi-Fi fan centred in the top third, then a centred title and up to three
# lines, then "try N" (left) and time offline (right) on the bottom row.
ICON_CX, ICON_CY = 64, 46          # dot of the Wi-Fi fan; arcs open upward from it
ARC_RADII = (11, 22, 33)
ARC_WIDTH = 4
TITLE_Y, LINES_Y, LINE_H = 54, 74, 12
MARGIN = 2


def _fit(text: str, font, width: int) -> str:
    if font.getlength(text) <= width:
        return text
    while text and font.getlength(text + "..") > width:
        text = text[:-1]
    return text + ".."


def _elapsed(seconds: float) -> str:
    s = int(max(0, seconds))
    return f"{s // 60}:{s % 60:02d}" if s < 3600 else f"{s // 3600}h{s % 3600 // 60:02d}m"


def _fan(draw, lit: int, color, cx=ICON_CX, cy=ICON_CY):
    """Wi-Fi symbol: a dot plus `lit` of the three arcs."""
    draw.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=color)
    for r in ARC_RADII[:lit]:
        draw.arc([cx - r, cy - r, cx + r, cy + r], start=225, end=315, fill=color,
                 width=ARC_WIDTH)


def _centred(draw, W, y, text, font, fill):
    text = _fit(text, font, W - 2 * MARGIN)
    draw.text(((W - font.getlength(text)) // 2, y), text, font=font, fill=fill)


def _block(draw, W, title, title_color, lines):
    """Centred title + up to three (text, colour) lines below the icon."""
    _centred(draw, W, TITLE_Y, title, fonts.load("9x15B"), title_color)
    font = fonts.load("6x10")
    for i, (text, color) in enumerate(lines):
        if text:
            _centred(draw, W, LINES_Y + LINE_H * i, text, font, color)


def render_connecting(status: WifiStatus, now: float, size=(128, 128)) -> Image.Image:
    """Offline: which network, what NetworkManager is doing, attempt count and time offline.
    The arcs light up one by one each second while it keeps trying."""
    img = Image.new("RGB", size)
    draw = ImageDraw.Draw(img)
    W, H = size
    failed = status.state == FAILED
    _fan(draw, 3 if failed else int(now) % 4, RED if failed else YELLOW)
    _block(draw, W, "RECONNECTING" if status.ever_connected else "CONNECTING", WHITE, [
        (status.ssid or "Wi-Fi", CYAN),
        (status.phase, YELLOW),
        (status.hint, RED),
    ])
    small = fonts.load("6x10")
    if status.attempt:
        draw.text((MARGIN, H - 11), f"try {status.attempt}", font=small, fill=WHITE)
    clock = _elapsed(now - status.offline_since)
    draw.text((W - MARGIN - small.getlength(clock), H - 11), clock, font=small, fill=WHITE)
    return img


def render_connected(status: WifiStatus, size=(128, 128)) -> Image.Image:
    """Shown for a few seconds after (re)connecting, before the usage page."""
    img = Image.new("RGB", size)
    draw = ImageDraw.Draw(img)
    _fan(draw, 3, GREEN)
    signal = (f"{status.signal_dbm} dBm {signal_words(status.signal_dbm)}"
              if status.signal_dbm is not None else None)
    _block(draw, size[0], "CONNECTED", GREEN,
           [(status.ssid or "Wi-Fi", WHITE), (signal, CYAN), (status.ip, CYAN)])
    return img
