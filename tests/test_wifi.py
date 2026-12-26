import os

import pytest
from PIL import Image

from dashboard import wifi
from dashboard.__main__ import CLOCK_WAIT, choose_view, network_ready
from dashboard.display import Display, Mode
from dashboard.matrix import apply_options
from dashboard.wifi import ACTIVATED, CONFIG, DISCONNECTED, FAILED, IP_CONFIG, Tracker

SHOW = ("GENERAL.STATE:100 (connected)\n"
        "GENERAL.REASON:0 (No reason given)\n"
        "GENERAL.CONNECTION:netplan-wlan0-Core\\:IoT\n")
WIRELESS = """Inter-| sta-|   Quality        |   Discarded packets               | Missed | WE
 face | tus | link level noise |  nwid  crypt   frag  retry   misc | beacon | 22
 wlan0: 0000   58.  -52.  -256        0      0      0      0      7        0
"""


def test_parses_nmcli_device_show_and_unescapes():
    assert wifi.parse_device_show(SHOW) == (100, "0 (No reason given)", "netplan-wlan0-Core:IoT")
    assert wifi.parse_device_show("") == (None, "", "")


def test_parses_signal_level():
    assert wifi.parse_wireless(WIRELESS, "wlan0") == -52
    assert wifi.parse_wireless(WIRELESS, "wlan1") is None


def test_failure_hints():
    assert wifi.hint_for("7 (Secrets were required, but not provided)") == "check password"
    assert wifi.hint_for("53 (The Wi-Fi network could not be found)") == "not in range"
    assert wifi.hint_for("11 (802.1X supplicant took too long to authenticate)") == "auth timed out"
    assert wifi.hint_for("0 (No reason given)") is None


def test_tracker_counts_attempts_and_resets_on_connect():
    t = Tracker(0)
    t.update(None, "", 0)                       # NetworkManager not up yet
    t.update(DISCONNECTED, "", 5)
    t.new_attempt()                             # "wlan0: connecting (prepare)"
    t.update(CONFIG, "", 6)                     # same attempt: not counted twice
    t.update(FAILED, "53 (The Wi-Fi network could not be found)", 9)
    t.update(DISCONNECTED, "", 10)
    t.update(IP_CONFIG, "", 12)                 # monitor line missed: counted from the state
    s = t.status
    assert (s.attempt, s.hint, s.phase, s.ever_connected) == (2, "not in range", "getting IP", False)
    t.update(ACTIVATED, "", 15)
    assert (s.connected, s.attempt, s.hint, s.connected_since) == (True, 0, None, 15)
    t.update(DISCONNECTED, "", 100)             # link lost
    assert (s.offline_since, s.connected_since, s.ever_connected) == (100, None, True)


def test_views():
    t = Tracker(0)
    assert choose_view(None, 0, 3, 6) == "page"              # no Wi-Fi monitoring
    assert choose_view(t.status, 1, 3, 6) == "wifi"          # boot: connecting
    t.update(ACTIVATED, "", 10)
    assert choose_view(t.status, 12, 3, 6) == "connected"    # splash
    assert choose_view(t.status, 17, 3, 6) == "page"
    t.update(DISCONNECTED, "", 50)
    assert choose_view(t.status, 52, 3, 6) == "page"         # brief drop: grace
    assert choose_view(t.status, 54, 3, 6) == "wifi"         # reconnect screen


def test_fetch_waits_for_wifi_and_clock():
    t = Tracker(0)
    assert network_ready(None, 0, False)
    assert not network_ready(t.status, 0, True)
    t.update(ACTIVATED, "", 10)
    assert network_ready(t.status, 11, True)
    assert not network_ready(t.status, 11, False)
    assert network_ready(t.status, 10 + CLOCK_WAIT + 1, False)


def _colours(img):
    return {c for _, c in img.getcolors(1 << 16)}


def test_connecting_screen_is_eco_safe_and_animates():
    t = Tracker(0)
    t.status.ssid = "A very long network name"
    t.update(DISCONNECTED, "", 1)
    t.new_attempt()
    t.update(FAILED, "7 (Secrets were required, but not provided)", 2)
    a, b = wifi.render_connecting(t.status, 70.2), wifi.render_connecting(t.status, 71.2)
    # Eco mode shows only full-intensity channels; anything dimmer would vanish on the panel.
    assert all(v in (0, 255) for c in _colours(a) for v in c)
    t.update(CONFIG, "", 3)
    frames = {wifi.render_connecting(t.status, n + 0.5).crop((0, 0, 128, wifi.ICON_CY + 4)).tobytes()
              for n in range(4)}
    assert len(frames) == 4                                   # the arcs light up in turn
    assert a.tobytes() != b.tobytes()                         # timer ticks


def test_connected_screen_is_eco_safe():
    t = Tracker(0)
    t.update(ACTIVATED, "", 1)
    s = t.status
    s.ssid, s.signal_dbm, s.ip = "HomeWiFi", -52, "192.168.1.50"
    img = wifi.render_connected(s)
    assert all(v in (0, 255) for c in _colours(img) for v in c)
    assert img.getpixel((wifi.ICON_CX, wifi.ICON_CY)) == wifi.GREEN


def test_fake_wifi_script():
    f = wifi.FakeWifi(0)
    for t in range(20):
        f.tick(t)
    s = f.status()
    assert s.connected and s.ssid == "HomeWiFi" and s.ip
    assert f.tracker.status.ever_connected


class FakeProc:
    def __init__(self, fd):
        self.stdout = type("S", (), {"fileno": lambda _self: fd})()

    def wait(self):
        return 0


def test_monitor_lines_trigger_query_and_count_attempts():
    r, w = os.pipe()
    m = wifi.WifiMonitor("wlan0", 0)
    m._proc, m._next_query = FakeProc(r), 100
    os.write(w, b"wlan0: connecting (prepare)\nwlan0: connecting (config")
    m.on_readable(10)
    assert m.tracker.status.attempt == 1 and m.next_wake() == pytest.approx(10.3)
    os.close(w)
    m.on_readable(11)                                         # EOF: nmcli monitor exited
    assert m.fileno() is None and m._next_spawn == pytest.approx(11 + wifi.RESPAWN_AFTER)
    os.close(r)


def test_ssid_comes_from_the_connection_profile():
    m = wifi.WifiMonitor("wlan0", 0)
    calls = []

    def nmcli(*args):
        calls.append(args)
        if args[-1] == "show":
            return "lo:loopback\nnetplan-wlan0-HomeWiFi:802-11-wireless\n"
        return "HomeWiFi\n"

    m._nmcli = nmcli
    assert m._ssid("") == "HomeWiFi"                          # before connecting: saved profile
    assert m._ssid("netplan-wlan0-HomeWiFi") == "HomeWiFi"
    assert len(calls) == 2                                    # cached


class Canvas:
    pwmBits = 11

    def SetImage(self, image):
        pass


class Matrix:
    width, height, brightness = 128, 64, 50

    def __init__(self):
        self.canvases = [Canvas(), Canvas()]

    def CreateFrameCanvas(self):
        return self.canvases[0]

    def SwapOnVSync(self, canvas):
        self.canvases.reverse()
        return self.canvases[0]


def test_eco_mode_switches_bit_planes_and_brightness():
    m = Matrix()
    d = Display(m, pwm_bits=11, eco=Mode(2, 70))
    img = Image.new("RGB", (128, 64))
    assert d.show(img, eco=True)
    assert (m.canvases[1].pwmBits, m.brightness) == (2, 70)   # the canvas now on screen
    assert d.show(img, eco=True) is False
    assert d.show(img) is True                                # same pixels, new mode: repush
    assert (m.canvases[1].pwmBits, m.brightness) == (11, 50)


def test_emulator_has_no_eco_mode():
    m = Matrix()
    d = Display(m, pwm_bits=None, eco=Mode(2, 70))
    d.show(Image.new("RGB", (128, 64)), eco=True)
    assert m.brightness == 50 and m.canvases[1].pwmBits == 11


class OldOptions:
    """Like the C extension: properties on the class, no instance __dict__."""
    __slots__ = ()
    limit_refresh_rate_hz = property(lambda self: 0, lambda self, v: None)
    pwm_bits = property(lambda self: 1 / 0, lambda self, v: None)    # getters must not be called


def test_refresh_cap_dropped_without_sleeping_support():
    # Without disable_busy_waiting the cap would spin the CPU instead of freeing it.
    applied = apply_options(OldOptions(), {"pwm_bits": 11, "limit_refresh_rate_hz": 50,
                                           "disable_busy_waiting": True})
    assert applied == {"pwm_bits": 11}
