"""Entry point: python -m dashboard [--emulate | --hardware] [--fake] [--page claude|anim|live]
                                   [--anim NAME] [--snapshot out.png]

Three modes, switched at runtime with the `ledmatrix` CLI (dashboard/control.py):
  anim    plays the animations in dashboard/anim at up to animation.fps (dashboard.yaml);
  live    shows frames streamed by the relay (dashboard/live.py), e.g. from Resolume. A stream
          also takes over from the other two modes while it runs (ledmatrix live auto on|off);
  claude  the example data page: polls Claude plan usage every few minutes (only after a login
          with your own credentials) and redraws only when the frame changes.
The usage poll keeps running in the other modes, so switching back is instant. The power button (dashboard/power.py)
toggles the screen with a tap; holding it shows a power-off bar while systemd shuts down.
While Wi-Fi is down (dashboard/wifi.py) the panel shows the connection attempts instead,
in eco mode so NetworkManager gets the CPU; after (re)connecting it shows the network briefly.
"""
from __future__ import annotations

import argparse
import logging
import signal
import socket
import time
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml
from PIL import Image, ImageDraw

import ledwire

# Import everything up front: once the hardware matrix exists, the process runs as 'daemon',
# which cannot read the code directory (home directories are mode 700 on Raspberry Pi OS).
from . import CONFIG_DIR, claude_page, fonts, power, specimen, wifi
from .anim import ANIMATIONS, Player
from .claude_auth import TOKEN_FILE
from .claude_usage import MIN_POLL_SECONDS, AuthError, RateLimited, Usage, UsageClient, Window
from .control import DEFAULT_PORT, STATE_FILE, ControlServer, Controller, Settings
from .display import Display, Mode
from .live import LiveReceiver, render_waiting
from .matrix import create_matrix, load_matrix_config

log = logging.getLogger("dashboard")
CLOCK_WAIT = 60        # after connecting, poll even if the clock never reports synced
NETWORK_ERRORS = ("offline", "no internet")


def load_dashboard_config(path: Path | None = None) -> dict:
    with open(path or CONFIG_DIR / "dashboard.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def fake_usage(now: float) -> Usage:
    utc = datetime.fromtimestamp(now, tz=timezone.utc)
    return Usage(session=Window(82, utc + timedelta(hours=2, minutes=14)),
                 week=Window(37, utc + timedelta(days=3, hours=4)),
                 fetched_at=now)


def choose_view(net: wifi.WifiStatus | None, mono: float, grace: float, splash: float) -> str:
    """'wifi' (offline: connection attempts), 'connected' (network splash) or 'page'."""
    if net is None:
        return "page"
    if net.connected:
        return "connected" if mono - net.connected_since < splash else "page"
    if net.ever_connected and mono - net.offline_since < grace:
        return "page"                   # a brief drop (roaming) shouldn't flash the screen
    return "wifi"


def network_ready(net: wifi.WifiStatus | None, mono: float, synced: bool) -> bool:
    """Fetch only when connected and the clock is right: before timesyncd sets it, countdowns
    are wrong and the jump would make the poller fire twice in a row."""
    if net is None:
        return True
    return net.connected and (synced or mono - net.connected_since > CLOCK_WAIT)


class Poller:
    """Fetch on a schedule with backoff; never faster than MIN_POLL_SECONDS on success."""

    def __init__(self, client: UsageClient, interval: float):
        self.client = client
        self.interval = max(interval, MIN_POLL_SECONDS)
        self.next_at = 0.0
        self.failures = 0
        self.refused_token: float | None = None   # mtime of a token file the API refused

    def due(self, now: float) -> bool:
        return now >= self.next_at

    def _token_mtime(self) -> float | None:
        try:
            return self.client.token_path.stat().st_mtime
        except OSError:
            return None

    def poll(self, state: claude_page.PageState, now: float) -> None:
        mtime = self._token_mtime()
        if mtime is None:
            # The usage page is optional: without a login, check again quietly (and keep
            # `ledmatrix status` free of it).
            state.auth_needed, state.error = True, None
            self.next_at = now + 60
            return
        if mtime == self.refused_token:
            # Refused before and unchanged since: don't call the API again until a new login
            # rewrites the token file.
            self.next_at = now + 60
            return
        try:
            state.usage = self.client.fetch()
            state.error, state.auth_needed, self.failures = None, False, 0
            self.refused_token = None
            self.next_at = now + self.interval
            log.info("usage: session %s%%, week %s%%",
                     state.usage.session and round(state.usage.session.percent),
                     state.usage.week and round(state.usage.week.percent))
        except AuthError as e:
            log.error("auth: %s", e)
            state.auth_needed, state.error = True, "login needed"
            self.refused_token = self._token_mtime()   # after any rewrite during the attempt
            self.next_at = now + 60      # cheap local check for a new login
        except RateLimited as e:
            log.warning("%s", e)
            state.error = "rate limited"
            self.next_at = now + e.retry_after
        except urllib.error.HTTPError as e:
            # The API answered with an error (e.g. 5xx): wait a full interval, like a success.
            log.warning("usage API error HTTP %s; retry in %ss", e.code, self.interval)
            state.error = "server error"
            self.next_at = now + self.interval
        except (urllib.error.URLError, OSError, ValueError) as e:
            self.failures += 1
            # Network errors never reach the API, so retry quickly until the first data
            # arrives (e.g. Wi-Fi still coming up after boot), then back off normally.
            base = 15 if state.usage is None else 60
            delay = min(base * 2 ** (self.failures - 1), self.interval)
            log.warning("fetch failed (%s); retry in %ss", e, delay)
            state.error = "offline"
            self.next_at = now + delay


def usage_summary(state: claude_page.PageState) -> dict:
    """For `ledmatrix status`: the usage numbers as the page shows them."""
    parts = []
    if state.usage:
        for label, window in (("session", state.usage.session), ("week", state.usage.week)):
            if window is not None:
                parts.append(f"{label} {round(window.percent)} %")
    text = ", ".join(parts)
    if state.error:
        text = f"{text} ({state.error})" if text else state.error
    return {"usage": text} if text else {}


def draw_fps(img: Image.Image, fps: float) -> Image.Image:
    """Frame-rate overlay for animation mode (ledmatrix fps on)."""
    text = f"{fps:.0f} fps"
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, len(text) * 4 + 1, 7), fill=(0, 0, 0))
    draw.text((1, 1), text, font=fonts.load("4x6"), fill=(255, 220, 0))
    return img


def anim_snapshot(name: str, size: tuple[int, int], seconds: float = 3.0) -> Image.Image:
    """Run an animation for `seconds` of simulated time at 60 fps; return the last frame."""
    anim, frame = ANIMATIONS[name](*size), None
    for k in range(1, int(seconds * 60) + 1):
        frame = anim.frame(k / 60)
    return Image.fromarray(frame)


def main() -> int:
    ap = argparse.ArgumentParser(prog="dashboard")
    backend = ap.add_mutually_exclusive_group()
    backend.add_argument("--emulate", action="store_true", help="force RGBMatrixEmulator")
    backend.add_argument("--hardware", action="store_true", help="force the real panel")
    ap.add_argument("--fake", action="store_true", help="show sample data, no network/login")
    ap.add_argument("--page", choices=["claude", "anim", "live", "specimen"],
                    help="start in this mode instead of the saved one (specimen: font test)")
    ap.add_argument("--anim", choices=list(ANIMATIONS), help="stay on this animation")
    ap.add_argument("--snapshot", type=Path, metavar="PNG",
                    help="render one frame to a PNG (scaled x4) and exit; needs no matrix")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("RGBME").propagate = False
    logging.getLogger("tornado.access").setLevel(logging.WARNING)

    mcfg = load_matrix_config()
    cfg = load_dashboard_config()
    dcfg, wcfg = cfg.get("claude", {}), cfg.get("wifi", {})
    acfg, ccfg, lcfg = cfg.get("animation", {}), cfg.get("control", {}), cfg.get("live", {})
    size = (mcfg["cols"] * mcfg.get("chain", 1), mcfg["rows"] * mcfg.get("parallel", 1))
    for name in fonts.available():      # before the matrix: privilege drop
        fonts.load(name)

    state = claude_page.PageState(
        stale_after=float(dcfg.get("stale_after_seconds", 900)),
        thresholds=claude_page.Thresholds(**dcfg.get("thresholds", {})),
    )
    poller = None if args.fake else Poller(UsageClient(TOKEN_FILE), dcfg.get("poll_seconds", 300))

    settings = Settings.load(STATE_FILE, list(ANIMATIONS))
    if args.page in ("claude", "anim", "live"):
        settings.mode = args.page
    if args.anim:
        settings.mode, settings.anim = "anim", args.anim
    player = Player(size, fps=float(acfg.get("fps", 60)),
                    cycle_seconds=float(acfg.get("cycle_seconds", 30)),
                    fade_seconds=float(acfg.get("fade_seconds", 0.6)), pinned=settings.anim)

    def frame(now: float):
        if args.page == "specimen":
            return specimen.render(size)
        if args.fake:
            state.usage = state.usage or fake_usage(now)
        return claude_page.render(state, now, size)

    if args.snapshot:
        if settings.mode == "anim" and args.page != "specimen":
            image = anim_snapshot(settings.anim or player.current, size)
        else:
            if poller:
                poller.poll(state, time.time())
            image = frame(time.time())
        image.resize((size[0] * 4, size[1] * 4), resample=0).save(args.snapshot)
        print(f"wrote {args.snapshot}")
        return 0

    live = None
    if args.page != "specimen" and lcfg.get("enabled", True):
        try:
            live = LiveReceiver(int(lcfg.get("port", ledwire.DEFAULT_PORT)),
                                allow=lcfg.get("allow") or (),
                                timeout=float(lcfg.get("timeout_seconds", 3)), size=size)
        except (OSError, ValueError) as e:
            log.error("live mode unavailable: cannot listen on UDP %s (%s)", lcfg.get("port"), e)

    emulate = True if args.emulate else False if args.hardware else None
    button = power.PowerButton.open()      # device files before the matrix: privilege drop
    led = power.StandbyLed.open()
    matrix, which = create_matrix(mcfg, emulate=emulate)
    hardware = which == "hardware"
    eco = (Mode(int(wcfg["eco_pwm_bits"]), int(wcfg.get("eco_brightness", matrix.brightness)))
           if wcfg.get("eco_pwm_bits") else None)
    display = Display(matrix, pwm_bits=mcfg.get("pwm-bits", 11) if hardware else None, eco=eco,
                      threaded=hardware)
    ctl = Controller(settings, player, display, extra_status=lambda: usage_summary(state),
                     live=live)
    try:
        server = ControlServer(ctl, int(ccfg.get("port", DEFAULT_PORT)))
    except OSError as e:
        log.error("ledmatrix control socket unavailable (%s); modes stay as they are", e)
        server = None
    log.info("running on %s (mode=%s%s)", which,
             args.page if args.page == "specimen" else settings.mode,
             ", fake data" if args.fake else "")

    net = None
    if args.page != "specimen" and wcfg.get("enabled", True):
        mono = time.monotonic()
        net = (wifi.FakeWifi(mono) if args.fake
               else wifi.WifiMonitor.start(wcfg.get("interface", "wlan0"), mono))
    grace = float(wcfg.get("reconnect_grace_seconds", 3))
    splash = float(wcfg.get("connected_splash_seconds", 6))

    # Signals interrupt the select() below through a wakeup socket (a pipe would not work
    # with select() on Windows, where the emulator dev loop runs).
    stop = False
    wake_r, wake_w = socket.socketpair()
    for sock in (wake_r, wake_w):
        sock.setblocking(False)
    signal.set_wakeup_fd(wake_w.fileno())

    def on_signal(*_):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGTERM, on_signal)

    gesture, was_connected, shown_live = power.Gesture(), False, None
    black = Image.new("RGB", size)
    white = Image.new("RGB", size, (255, 255, 255))     # `ledmatrix white`: power test
    if net:
        display.show(black, eco=True)      # eco before the first (slow) NetworkManager query
    while not stop:
        now, mono = time.time(), time.monotonic()
        status = None
        if net:
            net.tick(mono)
            status = net.status()
            if status.connected and not was_connected and poller and state.error in NETWORK_ERRORS:
                poller.next_at = 0        # those never reached the API: retry as soon as ready
            was_connected = status.connected
        ready_to_fetch = network_ready(status, mono, args.fake or wifi.clock_synced())
        if poller and ready_to_fetch and poller.due(now):
            poller.poll(state, now)
            if status is not None and state.error == "offline":
                state.error = "no internet"          # Wi-Fi is up, the internet isn't

        view = choose_view(status, mono, grace, splash)
        progress = gesture.hold_progress(mono)
        screen_on = ctl.screen_on
        white_test = screen_on and ctl.white_left(mono) > 0
        streaming = ctl.streaming(mono) and not white_test
        animating = (screen_on and settings.mode == "anim" and not streaming and not white_test
                     and args.page != "specimen")
        if progress is not None:
            image, eco_mode = power.render_hold(progress, size), False
            animating = False
        elif not screen_on:
            image, eco_mode = black, True             # standby: give the CPU back too
        elif white_test:                              # over everything, until it times out
            image, eco_mode = white, False
        elif streaming:                               # live frames, whatever the mode
            # The loop wakes for every datagram; push only once a new frame is complete.
            image, eco_mode = (None if live.frame is shown_live else live.frame), False
            if image is not None and settings.fps_overlay:
                image = draw_fps(image.copy(), live.stats(mono).get("fps", 0.0))
        elif animating:                               # (no Wi-Fi screens over animations)
            try:
                image = Image.fromarray(player.render(mono))
                if settings.fps_overlay:
                    draw_fps(image, player.fps)
            except Exception:                         # a broken animation must not kill the panel
                log.exception("animation %s failed; dropping it from the playlist", player.current)
                player.drop_current()
                settings.anim = player.pinned
                image = black
            eco_mode = False
        elif view == "wifi":
            image, eco_mode = wifi.render_connecting(status, mono, size), True
        elif view == "connected":
            image, eco_mode = wifi.render_connected(status, size), True
        elif settings.mode == "live" and live and args.page != "specimen":
            image = render_waiting(size, live.port, status.ip if status else None,
                                   live.source, live.ended)
            eco_mode = False
        else:
            image, eco_mode = frame(now), False
        if streaming and image is not None:
            shown_live = live.frame
        elif not streaming:
            shown_live = None
        if image is not None and display.show(image, eco=eco_mode):
            log.debug("frame pushed (%d total)", display.frames_pushed)
        led.set(not screen_on)

        # Wake at the next minute boundary (countdowns) or the next poll, whichever is first;
        # every second on the Wi-Fi screen (timer, animation); every 0.1 s while the button
        # is held, to animate the bar.
        wake = (now // 60 + 1) * 60 + 0.5
        if poller and ready_to_fetch:
            wake = min(wake, poller.next_at)
        timeout = wake - time.time()
        if net:
            timeout = min(timeout, net.next_wake() - mono)
            if view == "wifi" and screen_on:
                timeout = min(timeout, 1.0 - mono % 1.0)
            elif view == "connected":
                timeout = min(timeout, status.connected_since + splash - mono)
            elif status.connected and not ready_to_fetch:
                timeout = min(timeout, 1.0)           # waiting for the clock to sync
        if animating:
            timeout = min(timeout, player.due_in(time.monotonic()))
        if streaming:
            timeout = min(timeout, live.until_inactive(time.monotonic()) + 0.01)
        if white_test:
            timeout = min(timeout, ctl.white_left(time.monotonic()) + 0.01)
        if gesture.down_at is not None:
            timeout = min(timeout, 0.1)
        fds = [wake_r.fileno()] + ([button.fd] if button else [])
        if server:
            fds.append(server.fileno())
        if live:
            fds.append(live.fileno())
        net_fd = net.fileno() if net else None
        if net_fd is not None:
            fds.append(net_fd)
        ready = power.wait(fds, max(0.0 if animating else 0.02, timeout))
        if wake_r.fileno() in ready:
            try:
                wake_r.recv(64)
            except BlockingIOError:
                pass
        if net_fd is not None and net_fd in ready:
            net.on_readable(time.monotonic())
        if server and server.fileno() in ready:
            server.on_readable()
        if live and live.fileno() in ready:
            live.on_readable(time.monotonic())
        if button and button.fd in ready:
            for pressed, t in button.read():
                if pressed:
                    gesture.press(t)
                elif gesture.release(t):
                    ctl.set_screen(not ctl.screen_on)
                    log.info("screen %s", "on" if ctl.screen_on else "off")
    if net:
        net.close()
    if server:
        server.close()
    if live:
        live.close()
    display.close()
    matrix.Clear()                 # leave the shift registers dark for the halt
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
