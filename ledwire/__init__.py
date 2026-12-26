"""Wire format for live frames: relay (relay/ledrelay) -> Pi dashboard (dashboard/live.py).

One frame is an encoded image (JPEG, or raw RGB) split into UDP datagrams of at most
MAX_DATAGRAM bytes, each starting with a 16-byte big-endian header:

    "LM" | version u8 | codec u8 | width u16 | height u16 | frame u32 | index u16 | count u16

`frame` counts up per frame (wrapping at 2**32), `index` is the chunk's place in the frame and
`count` the number of chunks. The receiver shows a frame once all its chunks have arrived and
drops older incomplete ones. An END datagram (no payload) says the stream stopped, so the panel
can go back to what it showed before without waiting for the timeout.

Datagrams stay below the 1500-byte MTU, so IP never fragments them (one lost fragment would
lose the whole datagram). Standard library only: the Pi and the relay container both use it.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass

DEFAULT_PORT = 47338
MAGIC = b"LM"
VERSION = 1
HEADER = struct.Struct("!2sBBHHIHH")
MAX_DATAGRAM = 1400
MAX_PAYLOAD = MAX_DATAGRAM - HEADER.size
MAX_CHUNKS = 512                       # ~700 KB a frame: far above 128x128, bounds receiver memory

RAW_RGB, JPEG, END = 0, 1, 255
CODECS = {RAW_RGB: "raw", JPEG: "jpeg", END: "end"}


@dataclass(frozen=True)
class Chunk:
    codec: int
    width: int
    height: int
    frame: int
    index: int
    count: int
    payload: bytes


def split(data: bytes, codec: int, width: int, height: int, frame: int) -> list[bytes]:
    """The datagrams that carry one encoded frame."""
    count = max(1, -(-len(data) // MAX_PAYLOAD))
    if count > MAX_CHUNKS:
        raise ValueError(f"frame too large: {len(data)} bytes")
    frame &= 0xFFFFFFFF
    return [HEADER.pack(MAGIC, VERSION, codec, width, height, frame, i, count)
            + data[i * MAX_PAYLOAD:(i + 1) * MAX_PAYLOAD] for i in range(count)]


def end_of_stream(frame: int) -> bytes:
    return HEADER.pack(MAGIC, VERSION, END, 0, 0, frame & 0xFFFFFFFF, 0, 1)


def parse(datagram: bytes) -> Chunk | None:
    """The chunk in a datagram, or None if it isn't one of ours (or is malformed)."""
    if len(datagram) < HEADER.size:
        return None
    magic, version, codec, width, height, frame, index, count = HEADER.unpack_from(datagram)
    if (magic != MAGIC or version != VERSION or codec not in CODECS
            or not 0 < count <= MAX_CHUNKS or index >= count):
        return None
    return Chunk(codec, width, height, frame, index, count, datagram[HEADER.size:])


def newer(a: int, b: int) -> bool:
    """True if frame number a comes after b, across the wrap at 2**32 (RFC 1982 arithmetic)."""
    return a != b and ((a - b) & 0xFFFFFFFF) < 0x80000000
