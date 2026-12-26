# ledmatrix relay: Resolume's NDI output -> 128x128 JPEG frames -> the Pi (docs/live-mode.md).
# Build from the repo root (it needs ledwire/ too):
#   docker build -f relay/Dockerfile -t ledmatrix-relay .     (or relay/publish-local.sh)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HOME=/tmp

# libndi links Avahi's client library (mDNS discovery through the host's avahi-daemon, reached
# by mounting /var/run/dbus); with NDI_EXTRA_IPS it finds Resolume without it.
RUN apt-get update \
 && apt-get install -y --no-install-recommends libavahi-client3 \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY relay/requirements.txt .
# The ndi-python wheel ships libndi three times (27 MB each); keep one and symlink the others.
RUN pip install -r requirements.txt \
 && cd "$(python -c 'import NDIlib, os; print(os.path.dirname(NDIlib.__file__))')" \
 && ln -sf libndi.so.6.3.2 libndi.so.6 && ln -sf libndi.so.6 libndi.so \
 && python -c "import NDIlib, numpy, PIL; assert NDIlib.initialize(), 'NDI runtime failed'; print('NDI ok')"

COPY ledwire/ ledwire/
COPY relay/ledrelay/ ledrelay/

# NDI needs no root and nothing on disk; nobody/nogroup keeps it that way.
USER nobody

# Default ports: 47380 status page (Unraid's WebUI button); NDI uses 5960+ (TCP/UDP) and mDNS.
EXPOSE 47380
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os, sys, urllib.request; p = os.environ.get('STATUS_PORT', '47380'); sys.exit(0 if p == '0' else 0 if urllib.request.urlopen(f'http://127.0.0.1:{p}/healthz', timeout=4).status == 200 else 1)"

ENTRYPOINT ["python", "-m", "ledrelay"]
