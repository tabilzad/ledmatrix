"""Runtime control of what the panel shows, for the `ledmatrix` CLI (scripts/ledmatrix).

The dashboard listens on a UDP socket bound to 127.0.0.1 only: one JSON request per datagram,
one JSON reply. UDP keeps the server trivial and select()-able next to the button and Wi-Fi fds;
binding to loopback means only processes on the Pi itself (i.e. over ssh) can switch modes.

The chosen mode, animation, brightness, overlay and live takeover persist in
STATE_DIR/display.json, so they survive restarts and reboots. Screen on/off does not: after a
reboot the screen is always on.

Modes: anim (animations, the default), live (frames from the relay, dashboard/live.py), and
claude (the example usage page, which needs your own credentials).
With live_auto on (the default), a running stream is shown whatever the mode, and the panel
goes back to the mode when the stream stops.

`ledmatrix white` shows full white at the current brightness for a while (power measurement:
the worst case the supply has to carry), over everything else, and then goes back. It is not
saved, so a restart ends it; a mode command or turning the screen off ends it early.
"""
from __future__ import annotations

import json
import logging
import os
import socket
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

from . import STATE_DIR
from .anim import catalog   # imported up front: the code dir is unreadable after the drop

log = logging.getLogger(__name__)

DEFAULT_PORT = 47337          # scripts/ledmatrix uses the same default
MODES = ("claude", "anim", "live")
MAX_REQUEST = 512
WHITE_SECONDS = 60            # `ledmatrix white` without a duration
WHITE_MAX_SECONDS = 600
STATE_FILE = STATE_DIR / "display.json"


@dataclass
class Settings:
    mode: str = "anim"
    anim: str | None = None           # pinned animation; None = cycle through all of them
    brightness: int | None = None     # None = matrix.yaml's brightness
    fps_overlay: bool = False
    live_auto: bool = True            # a live stream takes over the screen while it runs

    @classmethod
    def load(cls, path: Path, animations: list[str]) -> "Settings":
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        s = cls()
        if raw.get("mode") in MODES:
            s.mode = raw["mode"]
        if raw.get("anim") in animations:
            s.anim = raw["anim"]
        if isinstance(raw.get("brightness"), int) and 1 <= raw["brightness"] <= 100:
            s.brightness = raw["brightness"]
        s.fps_overlay = raw.get("fps_overlay") is True
        s.live_auto = raw.get("live_auto") is not False
        return s

    def save(self, path: Path) -> None:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(asdict(self)), encoding="utf-8")
            os.replace(tmp, path)
        except OSError as e:
            log.warning("could not save display settings: %s", e)


class Controller:
    """Applies CLI commands to the settings, the animation player and the display."""

    def __init__(self, settings: Settings, player, display, state_file: Path | None = STATE_FILE,
                 extra_status: Callable[[], dict] = dict, live=None):
        self.settings = settings
        self.player = player
        self.display = display
        self.live = live                  # dashboard.live.LiveReceiver, or None if unavailable
        self.state_file = state_file
        self.extra_status = extra_status
        self.screen_on = True
        self.white_until: float | None = None   # monotonic end of the white test, if running
        if settings.brightness is not None:
            display.set_brightness(settings.brightness)

    def handle(self, req: dict) -> dict:
        cmd, arg = req.get("cmd"), req.get("arg")
        try:
            handler = getattr(self, f"_cmd_{cmd}") if isinstance(cmd, str) else None
        except AttributeError:
            handler = None
        if handler is None:
            return {"ok": False, "error": f"unknown command {cmd!r}"}
        try:
            extra = handler(arg) or {}
        except ValueError as e:
            return {"ok": False, "error": str(e)}
        return {"ok": True, "status": self.status(), **extra}

    def streaming(self, now: float) -> bool:
        """Is a live stream on screen (in live mode, or taking over from the others)?"""
        return (self.screen_on and self.live is not None and self.live.active(now)
                and (self.settings.mode == "live" or self.settings.live_auto))

    def white_left(self, now: float) -> float:
        """Seconds left of the white test; 0 when it isn't running."""
        if self.white_until is None:
            return 0.0
        left = self.white_until - now
        if left <= 0:
            self.white_until = None
            log.info("white test over")
            return 0.0
        return left

    def set_screen(self, on: bool) -> None:
        """Screen on/off (CLI or power button); off also ends the white test."""
        self.screen_on = on
        if not on:
            self.white_until = None

    def _changed(self) -> None:
        if self.state_file is not None:
            self.settings.save(self.state_file)

    # --- commands ------------------------------------------------------------------------

    def _cmd_status(self, arg):
        return None

    def _cmd_list(self, arg):
        return {"modes": list(MODES), "animations": catalog()}

    def _cmd_mode(self, arg):
        if arg not in MODES:
            raise ValueError(f"mode must be one of: {', '.join(MODES)}")
        self.settings.mode = arg
        self.screen_on, self.white_until = True, None
        self._changed()

    def _cmd_anim(self, arg):
        """No arg: animation mode as last set. 'cycle': all of them in turn. 'next'/'prev': step
        through the list (and stay there). Otherwise the name of one animation to stay on."""
        if arg in ("next", "prev"):
            self.settings.anim = self.player.step(1 if arg == "next" else -1)
        elif arg == "cycle":
            self.player.pin(None)
            self.settings.anim = None
        elif arg is not None:
            try:
                self.player.pin(arg)
            except KeyError:
                raise ValueError(f"no animation {arg!r} (see: ledmatrix list)") from None
            self.settings.anim = arg
        self.settings.mode = "anim"
        self.screen_on, self.white_until = True, None
        self._changed()

    def _cmd_live(self, arg):
        if arg is not None:
            raise ValueError("usage: ledmatrix live  (or: ledmatrix live auto on|off)")
        if self.live is None:
            raise ValueError("live mode is unavailable: the dashboard could not open its UDP port")
        self.settings.mode = "live"
        self.screen_on, self.white_until = True, None
        self._changed()

    def _cmd_live_auto(self, arg):
        if arg not in ("on", "off"):
            raise ValueError("live auto must be on or off")
        self.settings.live_auto = arg == "on"
        self._changed()

    def _cmd_brightness(self, arg):
        if arg is None:
            return None
        try:
            value = int(arg)
        except (TypeError, ValueError):
            raise ValueError("brightness must be a number from 1 to 100") from None
        if not 1 <= value <= 100:
            raise ValueError("brightness must be a number from 1 to 100")
        self.settings.brightness = value
        self.display.set_brightness(value)
        self._changed()

    def _cmd_screen(self, arg):
        if arg not in ("on", "off"):
            raise ValueError("screen must be on or off")
        self.set_screen(arg == "on")
        log.info("screen %s (ledmatrix)", arg)

    def _cmd_white(self, arg):
        """Full white at the current brightness for `arg` seconds (default WHITE_SECONDS),
        or 'off' to end it. `ledmatrix brightness N` during the test applies at once."""
        if arg in ("off", "stop"):
            if self.white_until is not None:
                log.info("white test stopped")
            self.white_until = None
            return None
        usage = f"usage: ledmatrix white [seconds, 1-{WHITE_MAX_SECONDS}] | off"
        try:
            seconds = WHITE_SECONDS if arg is None else int(arg)
        except (TypeError, ValueError):
            raise ValueError(usage) from None
        if not 1 <= seconds <= WHITE_MAX_SECONDS:
            raise ValueError(usage)
        self.screen_on = True
        self.white_until = time.monotonic() + seconds
        log.info("white test: full white at %d %% brightness for %d s",
                 self.display.normal.brightness, seconds)

    def _cmd_fps(self, arg):
        if arg not in ("on", "off"):
            raise ValueError("fps overlay must be on or off")
        self.settings.fps_overlay = arg == "on"
        self._changed()

    # --- status --------------------------------------------------------------------------

    def status(self) -> dict:
        s, p, now = self.settings, self.player, time.monotonic()
        white = self.white_left(now) if self.screen_on else 0.0
        streaming = self.streaming(now) and not white
        out = {
            "mode": s.mode,
            "showing": "white" if white else "live" if streaming else s.mode,
            "screen": "on" if self.screen_on else "off",
            "brightness": int(self.display.normal.brightness),
            "anim": p.current,
            "anim_pinned": p.pinned is not None,
            "cycle_seconds": p.cycle,
            "fps_overlay": s.fps_overlay,
            "live_auto": s.live_auto,
        }
        if white:
            out["white_seconds_left"] = round(white)
        if self.live is not None:
            out["live"] = self.live.stats(now)
        if s.mode == "anim" and self.screen_on and not streaming and not white:
            out.update(fps=round(p.fps, 1), render_ms=round(p.render_ms, 1),
                       target_fps=round(1.0 / p.interval))
        out.update(self.extra_status())
        return out


class ControlServer:
    def __init__(self, controller: Controller, port: int = DEFAULT_PORT, host: str = "127.0.0.1"):
        self.controller = controller
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setblocking(False)
        self.sock.bind((host, port))

    @property
    def port(self) -> int:
        return self.sock.getsockname()[1]

    def fileno(self) -> int:
        return self.sock.fileno()

    def on_readable(self) -> bool:
        """Serve every waiting request; returns True if any arrived."""
        served = False
        while True:
            try:
                data, addr = self.sock.recvfrom(MAX_REQUEST + 1)
            except (BlockingIOError, InterruptedError):
                return served
            except OSError:              # e.g. ICMP port unreachable from a vanished client
                return served
            served = True
            try:
                req = json.loads(data) if len(data) <= MAX_REQUEST else None
                reply = (self.controller.handle(req) if isinstance(req, dict)
                         else {"ok": False, "error": "bad request"})
            except ValueError:
                reply = {"ok": False, "error": "bad request"}
            log.info("ledmatrix %s -> %s", data[:80], "ok" if reply.get("ok") else reply.get("error"))
            try:
                self.sock.sendto(json.dumps(reply).encode(), addr)
            except OSError as e:
                log.warning("control reply failed: %s", e)

    def close(self) -> None:
        self.sock.close()
