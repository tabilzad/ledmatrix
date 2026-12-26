import json
import select
import urllib.error
import urllib.request

import pytest
from PIL import Image

import ledwire
from dashboard.live import LiveReceiver
from ledrelay import config, frames, status
from ledrelay.relay import KEEPALIVE, Relay, Stats
from ledrelay.sender import Sender
from ledrelay.sources import PatternSource


def cfg(**kw):
    kw.setdefault("host", "127.0.0.1")
    return config.Config(**kw)


# --- config ---------------------------------------------------------------------------------

def test_config_from_env_and_flags():
    c = config.parse([], {"LEDMATRIX_HOST": "192.168.1.50", "NDI_EXTRA_IPS": "192.168.1.20, 10.0.0.2",
                          "PANEL_SIZE": "128x64", "MAX_MBPS": "8", "FIT": "contain"})
    assert c.host == "192.168.1.50" and c.port == ledwire.DEFAULT_PORT
    assert c.ndi_extra_ips == ("192.168.1.20", "10.0.0.2") and c.size == (128, 64)
    assert c.max_mbps == 8 and c.fit == "contain" and c.quality == 95 and c.source == "ndi"
    c = config.parse(["--host", "pi", "--source", "test", "--max-fps", "30"], {"LEDMATRIX_HOST": "x"})
    assert c.host == "pi" and c.source == "test" and c.max_fps == 30
    assert c.frame_budget == int(12e6 / 8 / 30)


@pytest.mark.parametrize("argv,env", [
    ([], {}),                                             # no host
    ([], {"LEDMATRIX_HOST": "pi", "PANEL_SIZE": "big"}),
    ([], {"LEDMATRIX_HOST": "pi", "JPEG_QUALITY": "20"}),
    (["--fit", "zoom"], {"LEDMATRIX_HOST": "pi"}),
])
def test_config_errors(argv, env):
    with pytest.raises(SystemExit):
        config.parse(argv, env)


# --- frames ---------------------------------------------------------------------------------

def halves(size, left, right, mode="RGB"):
    img = Image.new(mode, size, left)
    img.paste(Image.new(mode, (size[0] // 2, size[1]), right), (size[0] // 2, 0))
    return img


def test_fit_cover_crops_the_middle():
    src = Image.new("RGB", (400, 200), (255, 0, 0))
    src.paste(Image.new("RGB", (200, 200), (0, 255, 0)), (100, 0))     # green middle square
    out = frames.fit(src, (128, 128), "cover")
    assert out.size == (128, 128) and out.mode == "RGB"
    assert out.getpixel((2, 64)) == (0, 255, 0) and out.getpixel((125, 64)) == (0, 255, 0)


def test_fit_contain_letterboxes():
    out = frames.fit(Image.new("RGB", (400, 200), (255, 255, 255)), (128, 128), "contain")
    assert out.getpixel((64, 5)) == (0, 0, 0) and out.getpixel((64, 64)) == (255, 255, 255)
    assert out.getpixel((64, 122)) == (0, 0, 0)


def test_fit_stretch_and_upscale():
    out = frames.fit(halves((400, 100), (255, 0, 0), (0, 0, 255)), (128, 128), "stretch")
    assert out.getpixel((10, 10)) == (255, 0, 0) and out.getpixel((120, 120)) == (0, 0, 255)
    assert frames.fit(Image.new("RGB", (32, 32), (9, 9, 9)), (128, 128)).getpixel((5, 5)) == (9, 9, 9)


def test_fit_transparent_shows_black():
    src = halves((256, 256), (255, 0, 0, 255), (255, 0, 0, 0), mode="RGBA")
    out = frames.fit(src, (128, 128), "cover")
    assert out.mode == "RGB" and out.getpixel((10, 64)) == (255, 0, 0)
    assert out.getpixel((120, 64)) == (0, 0, 0)


def test_fit_rejects_unknown_mode():
    with pytest.raises(ValueError):
        frames.fit(Image.new("RGB", (10, 10)), (8, 8), "zoom")


def test_encode_lowers_quality_only_over_budget():
    noisy = Image.effect_noise((128, 128), 90).convert("RGB")
    data, q = frames.encode_jpeg(noisy, 95, 1 << 20)
    assert q == 95 and data[:2] == b"\xff\xd8"
    small, q2 = frames.encode_jpeg(noisy, 95, len(data) // 2)
    assert q2 < 95 and len(small) < len(data)
    _, q3 = frames.encode_jpeg(noisy, 95, 10)
    assert q3 == frames.MIN_QUALITY


# --- relay loop -----------------------------------------------------------------------------

class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class FakeSource:
    name = "fake"
    frame_size = (256, 256)

    def __init__(self, clock):
        self.clock, self.next, self.connected = clock, None, True

    def read(self, timeout):
        img, self.next = self.next, None
        return img


class FakeSender:
    def __init__(self):
        self.sent, self.ends = [], 0

    def send(self, data, codec, size):
        self.sent.append((data, codec, size))

    def end(self):
        self.ends += 1


@pytest.fixture
def loop():
    clock = Clock()
    src, snd = FakeSource(clock), FakeSender()
    return Relay(cfg(max_fps=50), src, snd, clock=clock), src, snd, clock


def test_relay_sends_caps_dedupes_and_keeps_alive(loop):
    relay, src, snd, clock = loop
    red, blue = Image.new("RGB", (256, 256), "red"), Image.new("RGB", (256, 256), "blue")
    src.next = red
    relay.step()
    assert len(snd.sent) == 1 and snd.sent[0][1] == ledwire.JPEG and snd.sent[0][2] == (128, 128)
    clock.t += 0.001                                    # early (jitter): one frame of slack
    src.next = blue
    relay.step()
    assert len(snd.sent) == 2
    clock.t += 0.001                                    # still faster than 50 fps: skipped
    src.next = red
    relay.step()
    assert len(snd.sent) == 2
    clock.t += 0.02
    src.next = blue                                     # same picture as last sent: skipped
    relay.step()
    assert len(snd.sent) == 2
    clock.t += 0.02
    src.next = red
    relay.step()
    assert len(snd.sent) == 3
    clock.t += KEEPALIVE + 0.01                         # nothing new for a second: resend
    relay.step()
    assert len(snd.sent) == 4 and snd.sent[3][0] == snd.sent[2][0]
    assert relay.stats.snapshot()["streaming"] is True


def test_relay_caps_a_fast_source_at_max_fps(loop):
    relay, src, snd, clock = loop                       # max_fps 50
    for k in range(200):                                # 2 s of a 100 fps source, all different
        clock.t += 0.01
        src.next = Image.new("RGB", (64, 64), (k, 0, 0))
        relay.step()
    assert 100 <= len(snd.sent) <= 108                 # 50 fps (+5 % slack) for 2 s


def test_relay_passes_a_jittery_source_at_max_fps_whole(loop):
    relay, src, snd, clock = loop                       # max_fps 50 = 20 ms
    import random
    rnd = random.Random(2)
    for k in range(500):                                # 10 s at 50 fps, +-4 ms jitter
        clock.t = 100.0 + k * 0.02 + rnd.uniform(-0.004, 0.004)
        src.next = Image.new("RGB", (64, 64), (k % 256, k // 256, 0))
        relay.step()
    assert len(snd.sent) >= 495


def test_relay_ends_the_stream_when_the_source_goes(loop):
    relay, src, snd, clock = loop
    src.next = Image.new("RGB", (64, 64), "red")
    relay.step()
    src.connected = False
    clock.t += 0.5
    relay.step()
    assert snd.ends == 1 and not relay.streaming
    relay.step()
    assert snd.ends == 1                                # once
    relay.close()
    assert snd.ends == 1


def test_relay_close_ends_a_running_stream(loop):
    relay, src, snd, clock = loop
    src.next = Image.new("RGB", (64, 64), "red")
    relay.step()
    relay.close()
    assert snd.ends == 1


def test_pattern_source_paces_itself():
    clock = Clock()
    slept = []

    def sleep(s):
        slept.append(s)
        clock.t += s

    src = PatternSource(fps=50, clock=clock, sleep=sleep)
    a = src.read(0.5)
    b = src.read(0.5)
    assert a.size == (320, 240) and a.tobytes() != b.tobytes()
    assert slept and slept[-1] == pytest.approx(0.02)


# --- relay -> Pi, for real over loopback ----------------------------------------------------

def test_relay_to_pi_end_to_end():
    rx = LiveReceiver(port=0, host="127.0.0.1", size=(128, 128))
    sender = Sender("127.0.0.1", rx.port)
    try:
        c = cfg(port=rx.port)
        clock = Clock()
        src = FakeSource(clock)
        relay = Relay(c, src, sender, clock=clock)
        src.next = halves((640, 640), (255, 0, 0), (0, 0, 255))
        relay.step()
        got = False
        while select.select([rx.fileno()], [], [], 0.5)[0]:
            got = rx.on_readable(1.0) or got
        assert got and rx.codec == "jpeg"
        left, right = rx.frame.getpixel((10, 64)), rx.frame.getpixel((118, 64))
        assert left[0] > 240 and left[2] < 15 and right[2] > 240 and right[0] < 15
        relay.close()                                   # END reaches the Pi
        while select.select([rx.fileno()], [], [], 0.5)[0]:
            rx.on_readable(1.1)
        assert rx.ended and not rx.active(1.1)
    finally:
        sender.close()
        rx.close()


# --- status page ----------------------------------------------------------------------------

def test_status_page():
    clock = Clock()
    stats = Stats(cfg(), clock)
    server = status.serve(stats, 0)
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        assert b"ledmatrix relay" in urllib.request.urlopen(base + "/").read()
        st = json.loads(urllib.request.urlopen(base + "/status").read())
        assert st["target"] == "127.0.0.1:47338" and st["streaming"] is False
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(base + "/frame.jpg")
        stats.sent(clock.t, 3, 95, b"\xff\xd8\xff")
        assert urllib.request.urlopen(base + "/frame.jpg").read() == b"\xff\xd8\xff"
        assert urllib.request.urlopen(base + "/healthz").status == 200
        clock.t += status.STALL_SECONDS + 1             # loop stuck: unhealthy
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(base + "/healthz")
        assert e.value.code == 503
    finally:
        server.shutdown()
