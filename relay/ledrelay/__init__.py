"""ledmatrix relay: Resolume's NDI output (or a test pattern) -> scaled JPEG frames -> the Pi.

Runs on a server (Docker image built from relay/Dockerfile), not on the Pi: receiving and
decoding NDI, scaling and JPEG encoding happen here, so the Pi only reassembles and decodes
~10 KB JPEGs. See docs/live-mode.md.
"""
__version__ = "1.0.0"
