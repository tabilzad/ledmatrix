import io
import random
import select
import socket

import pytest
from PIL import Image

import ledwire
from dashboard.anim import Player
from dashboard.control import Controller, Settings
from dashboard.live import MAX_PIXELS, LiveReceiver, render_waiting

SIZE = (128, 128)


def jpeg(color, size=SIZE, quality=95):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "JPEG", quality=quality, subsampling=0)
    return buf.getvalue()


@pytest.fixture
def rx():
    r = LiveReceiver(port=0, host="127.0.0.1", timeout=3.0, size=SIZE)
    yield r
    r.close()


@pytest.fixture
def tx():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    yield s
    s.close()


def send(sock, rx, datagrams):
    for d in datagrams:
        sock.sendto(d, ("127.0.0.1", rx.port))


def pump(rx, now):
    """Wait for the datagrams to arrive on loopback, then let the receiver read them."""
    got = False
    while select.select([rx.fileno()], [], [], 0.2)[0]:
        got = rx.on_readable(now) or got
    return got


def frame(data, n, codec=ledwire.JPEG, size=SIZE):
    return ledwire.split(data, codec, size[0], size[1], n)


def colour(rx):
    return rx.frame.getpixel((64, 64))


def close_to(a, b, tol=6):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def test_frame_arrives_and_decodes(rx, tx):
    send(tx, rx, frame(jpeg((255, 0, 0)), 1))
    assert pump(rx, 10.0)
    assert rx.frame.size == SIZE and close_to(colour(rx), (255, 0, 0))
    assert rx.active(10.0) and rx.codec == "jpeg" and rx.source.startswith("127.0.0.1:")
    st = rx.stats(10.0)
    assert st["active"] and st["frames"] == 1


def test_chunks_out_of_order(rx, tx):
    noisy = Image.effect_noise(SIZE, 80).convert("RGB")        # big enough for several chunks
    buf = io.BytesIO()
    noisy.save(buf, "JPEG", quality=95, subsampling=0)
    datagrams = frame(buf.getvalue(), 1)
    assert len(datagrams) > 3
    random.Random(1).shuffle(datagrams)
    send(tx, rx, datagrams)
    assert pump(rx, 1.0) and rx.frame_id == 1


def test_lost_chunk_drops_only_that_frame(rx, tx):
    noisy = Image.effect_noise(SIZE, 80).convert("RGB")
    buf = io.BytesIO()
    noisy.save(buf, "JPEG", quality=95, subsampling=0)
    send(tx, rx, frame(buf.getvalue(), 1)[1:])                 # chunk 0 lost
    assert not pump(rx, 1.0) and rx.frame is None
    send(tx, rx, frame(jpeg((0, 255, 0)), 2))
    assert pump(rx, 1.1) and close_to(colour(rx), (0, 255, 0))
    assert rx.stats(1.1)["incomplete_pct"] == 50.0             # 1 of the 2 frames was incomplete


def test_older_frames_are_ignored_but_a_new_sender_is_not(rx, tx):
    send(tx, rx, frame(jpeg((0, 0, 255)), 100))
    pump(rx, 1.0)
    send(tx, rx, frame(jpeg((255, 0, 0)), 99))                 # late arrival
    assert not pump(rx, 1.1) and close_to(colour(rx), (0, 0, 255))
    other = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)   # e.g. a restarted relay
    try:
        send(other, rx, frame(jpeg((0, 255, 0)), 5))
        assert pump(rx, 1.2) and close_to(colour(rx), (0, 255, 0))
    finally:
        other.close()


def test_frame_numbers_wrap(rx, tx):
    send(tx, rx, frame(jpeg((255, 0, 0)), 0xFFFFFFFF))
    pump(rx, 1.0)
    send(tx, rx, frame(jpeg((0, 255, 0)), 0))
    assert pump(rx, 1.1) and close_to(colour(rx), (0, 255, 0))


def test_end_of_stream_and_timeout(rx, tx):
    send(tx, rx, frame(jpeg((255, 0, 0)), 1))
    pump(rx, 1.0)
    assert rx.until_inactive(1.0) == pytest.approx(3.0)
    assert not rx.active(4.1) and rx.until_inactive(4.1) == float("inf")
    send(tx, rx, frame(jpeg((255, 0, 0)), 2))
    pump(rx, 5.0)
    assert rx.active(5.0)
    send(tx, rx, [ledwire.end_of_stream(2)])
    pump(rx, 5.1)
    assert rx.ended and not rx.active(5.1)
    send(tx, rx, frame(jpeg((0, 0, 255)), 1))                  # sent before the END: ignored
    assert not pump(rx, 5.2) and not rx.active(5.2)
    send(tx, rx, frame(jpeg((0, 0, 255)), 3))                  # newer: the stream is back
    assert pump(rx, 5.3) and rx.active(5.3) and not rx.ended


def test_frames_in_flight_after_the_end_are_ignored(rx, tx):
    send(tx, rx, frame(jpeg((255, 0, 0)), 10))
    pump(rx, 1.0)
    # frame 11 completes, then END(11), all in one batch; then a straggler of frame 11
    send(tx, rx, frame(jpeg((0, 255, 0)), 11) + [ledwire.end_of_stream(11)])
    pump(rx, 1.1)
    assert rx.ended and not rx.active(1.1)
    send(tx, rx, frame(jpeg((0, 255, 0)), 11))
    assert not pump(rx, 1.2) and not rx.active(1.2)
    send(tx, rx, frame(jpeg((0, 0, 255)), 12))                 # the source came back
    assert pump(rx, 1.3) and rx.active(1.3)


def test_quiet_stream_accepts_a_restart_from_the_same_sender(rx, tx):
    send(tx, rx, frame(jpeg((255, 0, 0)), 50))
    pump(rx, 1.0)
    send(tx, rx, frame(jpeg((0, 255, 0)), 3))
    assert pump(rx, 10.0) and close_to(colour(rx), (0, 255, 0))


def test_allowlist(tx):
    r = LiveReceiver(port=0, host="127.0.0.1", allow=["10.0.0.0/8"], size=SIZE)
    try:
        send(tx, r, frame(jpeg((255, 0, 0)), 1))
        assert not pump(r, 1.0) and r.frame is None and r.rejected == 1
    finally:
        r.close()
    r = LiveReceiver(port=0, host="127.0.0.1", allow=["127.0.0.1"], size=SIZE)
    try:
        send(tx, r, frame(jpeg((255, 0, 0)), 1))
        assert pump(r, 1.0)
    finally:
        r.close()


def test_garbage_and_bad_frames_are_rejected(rx, tx):
    send(tx, rx, [b"hello", b"LM" + bytes(40)])
    send(tx, rx, frame(b"not a jpeg at all", 1))
    assert not pump(rx, 1.0) and rx.frame is None and rx.rejected == 3
    big = jpeg((10, 10, 10), size=(1100, 1000), quality=50)    # > MAX_PIXELS: refused
    assert 1100 * 1000 > MAX_PIXELS
    send(tx, rx, frame(big, 2))
    assert not pump(rx, 1.1) and rx.frame is None
    send(tx, rx, frame(b"\x00" * 10, 3, codec=ledwire.RAW_RGB))  # raw, wrong length
    assert not pump(rx, 1.2) and rx.frame is None


def test_other_sizes_and_raw_frames(rx, tx):
    send(tx, rx, frame(jpeg((255, 255, 0), size=(64, 64)), 1, size=(64, 64)))
    assert pump(rx, 1.0) and rx.frame.size == SIZE
    raw = Image.new("RGB", SIZE, (0, 255, 255)).tobytes()
    send(tx, rx, frame(raw, 2, codec=ledwire.RAW_RGB))
    assert pump(rx, 1.1) and colour(rx) == (0, 255, 255) and rx.codec == "raw"


def test_waiting_screen():
    img = render_waiting(SIZE, 47338, "192.168.1.50", "192.168.1.10:5000", ended=True)
    assert img.size == SIZE and img.getbbox() is not None
    assert render_waiting(SIZE, 47338, None, None, ended=False).size == SIZE


# --- controller ----------------------------------------------------------------------------

class FakeLive:
    port = 47338
    source = "192.168.1.10:40000"

    def __init__(self):
        self.on = False

    def active(self, now):
        return self.on

    def stats(self, now):
        return {"active": self.on, "port": self.port, "source": self.source}


class FakeDisplay:
    class normal:
        brightness = 50

    def set_brightness(self, value):
        self.normal.brightness = value


@pytest.fixture
def ctl(tmp_path):
    return Controller(Settings(), Player((64, 32)), FakeDisplay(), tmp_path / "display.json",
                      live=FakeLive())


def test_streaming_takes_over_unless_auto_is_off(ctl):
    assert not ctl.streaming(0)                     # nothing streaming
    ctl.live.on = True
    assert ctl.streaming(0)                         # anim mode, auto on: takes over
    assert ctl.status()["showing"] == "live" and ctl.status()["mode"] == "anim"
    assert ctl.handle({"cmd": "live_auto", "arg": "off"})["ok"]
    assert not ctl.streaming(0) and ctl.status()["showing"] == "anim"
    ctl.handle({"cmd": "live", "arg": None})
    assert ctl.settings.mode == "live" and ctl.streaming(0)   # live mode shows it regardless
    ctl.screen_on = False
    assert not ctl.streaming(0)


def test_live_commands_persist(ctl, tmp_path):
    r = ctl.handle({"cmd": "live", "arg": None})
    assert r["ok"] and r["status"]["mode"] == "live" and r["status"]["live"]["port"] == 47338
    ctl.handle({"cmd": "live_auto", "arg": "off"})
    saved = Settings.load(tmp_path / "display.json", [])
    assert saved.mode == "live" and saved.live_auto is False
    assert not ctl.handle({"cmd": "live_auto", "arg": "maybe"})["ok"]
    assert not ctl.handle({"cmd": "live", "arg": "now"})["ok"]
    assert ctl.handle({"cmd": "mode", "arg": "live"})["ok"]


def test_live_unavailable(tmp_path):
    c = Controller(Settings(), Player((64, 32)), FakeDisplay(), tmp_path / "d.json", live=None)
    r = c.handle({"cmd": "live", "arg": None})
    assert not r["ok"] and "unavailable" in r["error"]
    assert not c.streaming(0) and "live" not in c.status()


def test_live_auto_defaults_on(tmp_path):
    p = tmp_path / "display.json"
    p.write_text('{"mode": "anim"}')
    assert Settings.load(p, []).live_auto is True
