import os
import struct
from pathlib import Path

import pytest

from dashboard import claude_page, power
from dashboard.__main__ import Poller


def keys_bitmap(*codes):
    """Format a KEY= bitmap the way /proc/bus/input/devices does for this platform's long size."""
    bits = struct.calcsize("l") * 8
    words = [0] * (max(codes) // bits + 1)
    for c in codes:
        words[c // bits] |= 1 << (c % bits)
    return " ".join(f"{w:x}" for w in reversed(words))


DEVICES = f"""I: Bus=0019 Vendor=0000 Product=0000 Version=0000
N: Name="vc4-hdmi"
P: Phys=vc4-hdmi/input0
H: Handlers=kbd event0
B: EV=100017
B: KEY={keys_bitmap(power.KEY_POWER, 28, 103)}

I: Bus=0019 Vendor=0001 Product=0001 Version=0100
N: Name="shutdown_button"
P: Phys=gpio-keys/input0
H: Handlers=kbd event2
B: PROP=0
B: EV=3
B: KEY={keys_bitmap(power.KEY_POWER)}
"""


def test_finds_gpio_power_button_not_hdmi_cec():
    assert power.find_power_button(DEVICES) == "/dev/input/event2"


def test_no_button_without_gpio_keys():
    assert power.find_power_button(DEVICES.split("\n\n")[0]) is None


def test_has_key_bits():
    assert power._has_key(keys_bitmap(116), 116)
    assert not power._has_key(keys_bitmap(115), 116)
    assert not power._has_key("", 116)


def test_tap_toggles_hold_does_not():
    g = power.Gesture()
    g.press(10.0)
    assert g.hold_progress(10.3) is None          # still a potential tap: no overlay
    assert g.release(10.3) is True
    g.press(20.0)
    assert g.hold_progress(21.0) == pytest.approx(1.0 / power.LONG_PRESS)
    assert g.hold_progress(30.0) == 1.0
    assert g.release(22.0) is False               # cancelled hold: no toggle
    assert g.hold_progress(23.0) is None
    assert g.release(24.0) is False               # stray release


def test_reads_key_power_events_only():
    r, w = os.pipe()
    ev = lambda t, c, v: power.EVENT.pack(0, 0, t, c, v)
    os.write(w, ev(power.EV_KEY, power.KEY_POWER, 1) + ev(0, 0, 0) +          # press + SYN
             ev(power.EV_KEY, power.KEY_POWER, 2) +                            # autorepeat
             ev(power.EV_KEY, 30, 1) + ev(power.EV_KEY, power.KEY_POWER, 0))   # other key, release
    events = power.PowerButton(r).read()
    assert [p for p, _ in events] == [True, False]
    os.close(r), os.close(w)


def test_standby_led_writes_only_on_change(tmp_path):
    path = tmp_path / "brightness"
    path.write_text("1")
    led = power.StandbyLed.open(path)
    led.set(False)
    assert path.read_text() == "0"
    led.set(True)
    led.set(True)
    assert path.read_text() == "1"
    os.close(led.fd)
    power.StandbyLed.open(tmp_path / "missing").set(True)   # no LED: silently nothing


def test_hold_screen_bar_fills_and_counts_down():
    half, full = power.render_hold(0.5), power.render_hold(1.0)
    y = power.HOLD_BAR_Y + 2
    assert half.getpixel((50, y)) == power.WARM             # filled part of the bar
    assert half.getpixel((110, y)) == power.TRACK           # empty part
    assert half.tobytes() != full.tobytes()                 # final 'switching off' screen
    digit = lambda img: img.crop((0, 0, 128, 46)).tobytes()  # big seconds digit, top of screen
    assert digit(power.render_hold(0.2)) != digit(power.render_hold(0.5))   # 4 s left vs 3 s
    assert digit(power.render_hold(0.5)) == digit(power.render_hold(0.55))  # same second


class Fails:
    token_path = Path(__file__)     # exists, as after a login

    def fetch(self):
        raise OSError("network down")


def test_quick_retries_until_first_data():
    state = claude_page.PageState()
    p = Poller(Fails(), 300)
    p.poll(state, 0)
    assert p.next_at == 15
    p.poll(state, 15)
    assert p.next_at == 15 + 30
