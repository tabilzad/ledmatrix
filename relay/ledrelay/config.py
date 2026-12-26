"""Settings from environment variables (how Docker / Unraid set them), overridable by flags."""
from __future__ import annotations

import argparse
import os
from dataclasses import dataclass

import ledwire

FITS = ("cover", "contain", "stretch")
SOURCES = ("ndi", "test")
BANDWIDTHS = ("lowest", "highest")


@dataclass(frozen=True)
class Config:
    host: str                             # the Pi
    port: int = ledwire.DEFAULT_PORT
    source: str = "ndi"
    ndi_source: str = "Arena"             # part of the NDI source name, case-insensitive
    ndi_extra_ips: tuple[str, ...] = ()   # ask these machines for sources directly (no mDNS)
    ndi_bandwidth: str = "lowest"         # lowest: the sender's preview stream, plenty for 128 px
    size: tuple[int, int] = (128, 128)
    fit: str = "cover"
    max_fps: float = 60.0
    quality: int = 95
    max_mbps: float = 12.0
    status_port: int = 47380
    log_level: str = "INFO"

    @property
    def frame_budget(self) -> int:
        """Most bytes one frame may take to stay within max_mbps at max_fps."""
        return int(self.max_mbps * 1e6 / 8 / self.max_fps)


def _size(text: str) -> tuple[int, int]:
    try:
        w, h = (int(v) for v in text.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"size must look like 128x128, not {text!r}") from None
    if not (1 <= w <= 1024 and 1 <= h <= 1024):
        raise argparse.ArgumentTypeError("size must be between 1x1 and 1024x1024")
    return w, h


def _ips(text: str) -> tuple[str, ...]:
    return tuple(p.strip() for p in text.replace(";", ",").split(",") if p.strip())


def parse(argv: list[str] | None = None, env: dict | None = None) -> Config:
    env = os.environ if env is None else env
    d = Config.__dataclass_fields__
    ap = argparse.ArgumentParser(
        prog="ledrelay", description="Stream Resolume's NDI output to the LED matrix Pi.",
        epilog="Every flag also reads the environment variable in brackets.")
    ap.add_argument("--host", default=env.get("LEDMATRIX_HOST"),
                    help="the Pi's address [LEDMATRIX_HOST] (required)")
    ap.add_argument("--port", type=int, default=env.get("LEDMATRIX_PORT", str(d["port"].default)),
                    help="the Pi's live.port [LEDMATRIX_PORT] (default %(default)s)")
    ap.add_argument("--source", choices=SOURCES, default=env.get("SOURCE", "ndi"),
                    help="ndi, or a moving test pattern [SOURCE] (default %(default)s)")
    ap.add_argument("--ndi-source", default=env.get("NDI_SOURCE", d["ndi_source"].default),
                    help="part of the NDI source name [NDI_SOURCE] (default %(default)s)")
    ap.add_argument("--ndi-extra-ips", type=_ips, default=env.get("NDI_EXTRA_IPS", ""),
                    help="comma-separated IPs of machines sending NDI, asked directly "
                         "instead of relying on mDNS discovery [NDI_EXTRA_IPS]")
    ap.add_argument("--ndi-bandwidth", choices=BANDWIDTHS,
                    default=env.get("NDI_BANDWIDTH", d["ndi_bandwidth"].default),
                    help="lowest = the sender's preview stream [NDI_BANDWIDTH] (default %(default)s)")
    ap.add_argument("--size", type=_size, default=env.get("PANEL_SIZE", "128x128"),
                    help="panel size [PANEL_SIZE] (default 128x128)")
    ap.add_argument("--fit", choices=FITS, default=env.get("FIT", d["fit"].default),
                    help="cover: crop to fill, contain: letterbox, stretch [FIT] (default %(default)s)")
    ap.add_argument("--max-fps", type=float, default=env.get("MAX_FPS", str(d["max_fps"].default)),
                    help="frame-rate cap [MAX_FPS] (default %(default)s)")
    ap.add_argument("--quality", type=int, default=env.get("JPEG_QUALITY", str(d["quality"].default)),
                    help="JPEG quality 50-100 [JPEG_QUALITY] (default %(default)s)")
    ap.add_argument("--max-mbps", type=float, default=env.get("MAX_MBPS", str(d["max_mbps"].default)),
                    help="bandwidth cap; busier frames get a lower JPEG quality [MAX_MBPS] "
                         "(default %(default)s)")
    ap.add_argument("--status-port", type=int,
                    default=env.get("STATUS_PORT", str(d["status_port"].default)),
                    help="status page and /healthz, 0 = off [STATUS_PORT] (default %(default)s)")
    ap.add_argument("--log-level", type=str.upper, default=env.get("LOG_LEVEL", "INFO"),
                    choices=("DEBUG", "INFO", "WARNING", "ERROR"), help="[LOG_LEVEL]")
    a = ap.parse_args(argv)
    if not a.host:
        ap.error("set the Pi's address: LEDMATRIX_HOST=192.168.x.y (or --host)")
    if not 50 <= a.quality <= 100:
        ap.error("JPEG quality must be 50-100")
    if not 1 <= a.max_fps <= 120 or a.max_mbps <= 0:
        ap.error("MAX_FPS must be 1-120 and MAX_MBPS above 0")
    return Config(host=a.host, port=a.port, source=a.source, ndi_source=a.ndi_source,
                  ndi_extra_ips=a.ndi_extra_ips, ndi_bandwidth=a.ndi_bandwidth, size=a.size,
                  fit=a.fit, max_fps=a.max_fps, quality=a.quality, max_mbps=a.max_mbps,
                  status_port=a.status_port, log_level=a.log_level)
