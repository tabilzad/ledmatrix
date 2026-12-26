import os

import pytest

import ledwire


def test_split_and_parse_round_trip():
    data = os.urandom(ledwire.MAX_PAYLOAD * 3 + 17)
    datagrams = ledwire.split(data, ledwire.JPEG, 128, 128, 7)
    assert len(datagrams) == 4
    assert all(len(d) <= ledwire.MAX_DATAGRAM for d in datagrams)
    chunks = [ledwire.parse(d) for d in datagrams]
    assert [c.index for c in chunks] == [0, 1, 2, 3]
    assert {(c.codec, c.width, c.height, c.frame, c.count) for c in chunks} == {(1, 128, 128, 7, 4)}
    assert b"".join(c.payload for c in chunks) == data


def test_datagrams_stay_under_the_mtu():
    # 1400 + 8 (UDP) + 20 (IP) < 1500: never fragmented
    assert ledwire.MAX_DATAGRAM + 28 <= 1500
    assert len(ledwire.split(b"", ledwire.RAW_RGB, 1, 1, 0)) == 1


def test_parse_rejects_garbage():
    good = ledwire.split(b"abc", ledwire.JPEG, 128, 128, 1)[0]
    assert ledwire.parse(good) is not None
    assert ledwire.parse(b"") is None
    assert ledwire.parse(b"XX" + good[2:]) is None                       # magic
    assert ledwire.parse(good[:2] + bytes([9]) + good[3:]) is None       # version
    assert ledwire.parse(good[:3] + bytes([77]) + good[4:]) is None      # codec
    bad_index = ledwire.HEADER.pack(b"LM", 1, ledwire.JPEG, 1, 1, 1, 3, 3)
    assert ledwire.parse(bad_index) is None
    too_many = ledwire.HEADER.pack(b"LM", 1, ledwire.JPEG, 1, 1, 1, 0, ledwire.MAX_CHUNKS + 1)
    assert ledwire.parse(too_many) is None


def test_split_refuses_huge_frames():
    with pytest.raises(ValueError):
        ledwire.split(bytes(ledwire.MAX_PAYLOAD * ledwire.MAX_CHUNKS + 1), ledwire.JPEG, 1, 1, 0)


def test_end_of_stream():
    c = ledwire.parse(ledwire.end_of_stream(5))
    assert c.codec == ledwire.END and c.frame == 5 and c.payload == b""


def test_newer_wraps_around():
    assert ledwire.newer(2, 1) and not ledwire.newer(1, 2) and not ledwire.newer(3, 3)
    assert ledwire.newer(0, 0xFFFFFFFF) and ledwire.newer(5, 0xFFFFFFF0)
    assert not ledwire.newer(0xFFFFFFF0, 5)
