"""python -m ledrelay  (the container's command). Settings: python -m ledrelay --help."""
from __future__ import annotations

import logging
import signal
import sys
import threading

from . import __version__, config, sources, status
from .relay import Relay, Stats
from .sender import Sender

log = logging.getLogger("ledrelay")


def main(argv: list[str] | None = None) -> int:
    cfg = config.parse(argv)
    logging.basicConfig(level=cfg.log_level, stream=sys.stdout,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    log.info("ledmatrix relay %s: %s -> %s:%d as %dx%d JPEG (quality %d, up to %g fps, %g Mbit/s)",
             __version__, cfg.source if cfg.source == "test" else f"NDI '{cfg.ndi_source}'",
             cfg.host, cfg.port, *cfg.size, cfg.quality, cfg.max_fps, cfg.max_mbps)
    stop = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())

    try:
        source = sources.open_source(cfg)
    except (ImportError, RuntimeError, OSError) as e:
        log.error("cannot open the %s source: %s", cfg.source, e)
        return 1
    stats = Stats(cfg)
    server = status.serve(stats, cfg.status_port) if cfg.status_port else None
    sender = Sender(cfg.host, cfg.port)
    relay = Relay(cfg, source, sender, stats)
    try:
        relay.run(stop)
    finally:
        relay.close()                  # END to the Pi, so the panel goes back right away
        source.close()
        sender.close()
        if server:
            server.shutdown()
        log.info("stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
