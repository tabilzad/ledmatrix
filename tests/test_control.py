import importlib.machinery
import importlib.util
import json
import socket
from pathlib import Path

import pytest
import yaml

from dashboard import CONFIG_DIR, REPO_ROOT
from dashboard.anim import ANIMATIONS, Player
from dashboard.control import DEFAULT_PORT, ControlServer, Controller, Settings


class FakeDisplay:
    class normal:
        brightness = 50

    def set_brightness(self, value):
        self.normal.brightness = value


@pytest.fixture
def ctl(tmp_path):
    FakeDisplay.normal.brightness = 50
    return Controller(Settings(), Player((64, 32)), FakeDisplay(), tmp_path / "display.json",
                      extra_status=lambda: {"usage": "session 6 %"})


def load_cli():
    path = REPO_ROOT / "scripts" / "ledmatrix"
    loader = importlib.machinery.SourceFileLoader("ledmatrix_cli", str(path))
    spec = importlib.util.spec_from_loader("ledmatrix_cli", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def test_mode_switch_persists(ctl, tmp_path):
    r = ctl.handle({"cmd": "mode", "arg": "anim"})
    assert r["ok"] and r["status"]["mode"] == "anim"
    saved = Settings.load(tmp_path / "display.json", list(ANIMATIONS))
    assert saved.mode == "anim"
    assert not ctl.handle({"cmd": "mode", "arg": "disco"})["ok"]


def test_anim_commands(ctl):
    names = list(ANIMATIONS)
    r = ctl.handle({"cmd": "anim", "arg": "torus"})
    assert r["status"]["anim"] == "torus" and r["status"]["anim_pinned"]
    assert ctl.settings.mode == "anim" and ctl.settings.anim == "torus"
    r = ctl.handle({"cmd": "anim", "arg": "next"})
    assert r["status"]["anim"] == names[(names.index("torus") + 1) % len(names)]
    r = ctl.handle({"cmd": "anim", "arg": "cycle"})
    assert not r["status"]["anim_pinned"] and ctl.settings.anim is None
    r = ctl.handle({"cmd": "anim", "arg": "nope"})
    assert not r["ok"] and "ledmatrix list" in r["error"]


def test_brightness_screen_fps_and_errors(ctl):
    assert ctl.handle({"cmd": "brightness", "arg": "30"})["status"]["brightness"] == 30
    assert ctl.settings.brightness == 30
    for bad in ("0", "101", "bright", None and "x"):
        if bad is not None:
            assert not ctl.handle({"cmd": "brightness", "arg": bad})["ok"]
    assert ctl.handle({"cmd": "screen", "arg": "off"})["status"]["screen"] == "off"
    assert ctl.handle({"cmd": "mode", "arg": "claude"})["status"]["screen"] == "on"
    assert ctl.handle({"cmd": "fps", "arg": "on"})["status"]["fps_overlay"] is True
    assert not ctl.handle({"cmd": "__init__"})["ok"]
    assert not ctl.handle({"cmd": None})["ok"]
    assert ctl.handle({"cmd": "status"})["status"]["usage"] == "session 6 %"


def test_settings_load_ignores_garbage(tmp_path):
    f = tmp_path / "display.json"
    f.write_text('{"mode": "rm -rf", "anim": "nope", "brightness": 900, "fps_overlay": "yes"}')
    assert Settings.load(f, list(ANIMATIONS)) == Settings()
    f.write_text("not json")
    assert Settings.load(f, list(ANIMATIONS)) == Settings()


def test_server_round_trip_on_loopback(ctl):
    server = ControlServer(ctl, port=0)
    try:
        assert server.sock.getsockname()[0] == "127.0.0.1"
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as c:
            c.settimeout(2)
            c.sendto(json.dumps({"cmd": "list"}).encode(), ("127.0.0.1", server.port))
            c.sendto(b"\xff not json", ("127.0.0.1", server.port))
            assert server.on_readable()
            first = json.loads(c.recvfrom(65536)[0])
            second = json.loads(c.recvfrom(65536)[0])
        assert first["ok"] and len(first["animations"]) == len(ANIMATIONS)
        assert second == {"ok": False, "error": "bad request"}
    finally:
        server.close()


def test_cli_parse_and_port_match_the_dashboard():
    cli = load_cli()
    assert cli.DEFAULT_PORT == DEFAULT_PORT
    cfg = yaml.safe_load((CONFIG_DIR / "dashboard.yaml").read_text())
    assert cfg["control"]["port"] == DEFAULT_PORT
    assert cli.parse([]) == ("status", None)
    assert cli.parse(["claude"]) == ("mode", "claude")
    assert cli.parse(["anim"]) == ("anim", None)
    assert cli.parse(["anim", "torus"]) == ("anim", "torus")
    assert cli.parse(["mode", "animation"]) == ("mode", "anim")
    assert cli.parse(["brightness", "40"]) == ("brightness", "40")
    assert cli.parse(["off"]) == ("screen", "off")
    assert cli.parse(["fps", "on"]) == ("fps", "on")
    for bad in (["bogus"], ["anim", "a", "b"], ["fps", "maybe"]):
        with pytest.raises(SystemExit):
            cli.parse(bad)


def test_cli_live_commands(capsys):
    cli = load_cli()
    assert cli.parse(["live"]) == ("live", None)
    assert cli.parse(["live", "auto", "off"]) == ("live_auto", "off")
    assert cli.parse(["mode", "live"]) == ("mode", "live")
    with pytest.raises(SystemExit):
        cli.parse(["live", "auto", "maybe"])
    base = {"mode": "claude", "screen": "on", "brightness": 50, "anim": "fire",
            "anim_pinned": False, "cycle_seconds": 30, "live_auto": True}
    cli.show_status({**base, "showing": "live",
                     "live": {"active": True, "source": "192.168.1.10:5000", "port": 47338,
                              "fps": 59.8, "kb_per_frame": 9.1, "codec": "jpeg",
                              "incomplete_pct": 0.4}})
    out = capsys.readouterr().out
    assert "live stream from 192.168.1.10 (over Claude usage)" in out and "59.8 fps" in out
    cli.show_status({**base, "mode": "live", "showing": "live",
                     "live": {"active": False, "port": 47338, "source": "1.2.3.4:5", "idle_seconds": 300}})
    out = capsys.readouterr().out
    assert "waiting for the relay (UDP port 47338)" in out and "5 min ago" in out


class FakeLive:
    def active(self, now):
        return True

    def stats(self, now):
        return {"active": True}


def test_white_test(ctl, tmp_path):
    import time
    st = ctl.handle({"cmd": "white"})["status"]
    assert st["showing"] == "white" and 59 <= st["white_seconds_left"] <= 60
    assert ctl.white_left(time.monotonic() + 61) == 0 and ctl.white_until is None
    assert ctl.status()["showing"] == "anim" and "white_seconds_left" not in ctl.status()
    assert ctl.handle({"cmd": "white", "arg": "5"})["status"]["white_seconds_left"] == 5
    assert ctl.handle({"cmd": "brightness", "arg": "80"})["status"]["showing"] == "white"
    assert ctl.handle({"cmd": "white", "arg": "off"})["status"]["showing"] == "anim"
    for bad in ("0", "601", "x", "1.5"):
        r = ctl.handle({"cmd": "white", "arg": bad})
        assert not r["ok"] and "ledmatrix white" in r["error"]

    # over a live stream too
    ctl.live = FakeLive()
    assert ctl.status()["showing"] == "live"
    assert ctl.handle({"cmd": "white"})["status"]["showing"] == "white"
    ctl.live = None

    # screen off (CLI or power button) and mode commands end it
    ctl.handle({"cmd": "screen", "arg": "off"})
    assert ctl.white_until is None
    ctl.handle({"cmd": "screen", "arg": "on"})
    assert ctl.status()["showing"] == "anim"
    ctl.set_screen(False)
    ctl.handle({"cmd": "white"})                 # turns the screen on
    assert ctl.screen_on
    ctl.set_screen(False)
    assert ctl.white_until is None
    ctl.handle({"cmd": "white"})
    ctl.handle({"cmd": "anim", "arg": "fire"})
    assert ctl.white_until is None and ctl.status()["showing"] == "anim"
    assert "white" not in (tmp_path / "display.json").read_text()   # never saved


def test_cli_white(capsys):
    cli = load_cli()
    assert cli.parse(["white"]) == ("white", None)
    assert cli.parse(["white", "90"]) == ("white", "90")
    assert cli.parse(["white", "off"]) == ("white", "off")
    with pytest.raises(SystemExit):
        cli.parse(["white", "1", "2"])
    assert round(cli.led_drive(50), 3) == 0.184 and cli.led_drive(100) == 1.0
    cli.show_status({"mode": "anim", "showing": "white", "screen": "on", "brightness": 80,
                     "white_seconds_left": 45, "anim": "fire", "anim_pinned": False,
                     "cycle_seconds": 30})
    out = capsys.readouterr().out
    assert "full white at 80 % brightness = 57 % of full LED drive, 45 s left" in out
