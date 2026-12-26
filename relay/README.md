# ledmatrix relay

Receives an NDI stream (Resolume Arena's output), scales it to the panel and streams JPEG frames
to the Pi over UDP. How it fits together and how to set up Arena: [docs/live-mode.md](../docs/live-mode.md).

Run it on any always-on machine on the same network as the Resolume PC: a home server, a NAS, or
the PC itself. Streaming was tested on x86-64; the image also builds for arm64 (its NDI runtime
starts there too). It needs **host networking**: NDI connects on ports it picks itself, which
bridge networking hides.

## Docker Compose

Set your Pi's and Resolume PC's addresses in [`docker-compose.yml`](docker-compose.yml), then from
this folder:

```bash
docker compose up -d --build     # builds the image from the repo and starts it
docker compose logs -f
```

## docker run

```bash
docker build -f relay/Dockerfile -t ledmatrix-relay .          # from the repo root
docker run -d --name ledmatrix-relay --network host --restart unless-stopped \
  -e LEDMATRIX_HOST=192.168.1.50 -e NDI_EXTRA_IPS=192.168.1.20 ledmatrix-relay
```

To run it on another machine, push the image to a registry you control:
`REGISTRY=registry.example.lan relay/publish-local.sh` builds `ledmatrix-relay:latest` and
`:<git sha>` for linux/amd64 (`PLATFORM=linux/arm64` for ARM servers) and pushes both.

## Unraid

With the image in a registry Unraid can pull from: Docker > **Add Container**, with **Advanced
View** on (top right):

| Field | Value |
|---|---|
| Name | `ledmatrix-relay` |
| Repository | `registry.example.lan/ledmatrix-relay:latest` (where you pushed it) |
| Network Type | **Host** |
| WebUI | `http://[IP]:47380/` |
| Extra Parameters | `--restart=unless-stopped` (or the Autostart toggle) |

No ports or paths are needed. Add the settings below with "Add another Path, Port, Variable, Label
or Device", Config Type **Variable**. If the pull fails with "unauthorized", run
`docker login <your registry>` once in the Unraid terminal. Or use the template:
copy [`unraid/ledmatrix-relay.xml`](unraid/ledmatrix-relay.xml) to the flash drive as
`/boot/config/plugins/dockerMan/templates-user/my-ledmatrix-relay.xml` and add the container from
Docker > Add Container > Template.

## Settings (environment variables)

Required:

| Variable | Example | |
|---|---|---|
| `LEDMATRIX_HOST` | `192.168.1.50` | The Pi's address or host name |
| `NDI_EXTRA_IPS` | `192.168.1.20` | The Resolume PC(s), comma-separated. The image runs no mDNS daemon, so the relay asks these for their sources directly. Give the PC a fixed address |

Optional, with their defaults:

| Variable | Default | |
|---|---|---|
| `NDI_SOURCE` | `Arena` | Part of the NDI source name, case-insensitive (`PC-NAME (Arena - Composition)`) |
| `NDI_BANDWIDTH` | `lowest` | The sender's preview stream (640x640 from Arena) at full frame rate; `highest` = full size |
| `FIT` | `cover` | `cover` crops the middle to fill the panel, `contain` letterboxes, `stretch` distorts |
| `JPEG_QUALITY` | `95` | 50-100. Busy frames step down 5 at a time, only when over the `MAX_MBPS` budget |
| `MAX_FPS` | `60` | Frame-rate cap (1-120) |
| `MAX_MBPS` | `12` | Bandwidth cap: 12 Mbit/s was loss-free on a Pi Zero 2 W's 2.4 GHz Wi-Fi |
| `LEDMATRIX_PORT` | `47338` | Must match `live.port` in the Pi's `config/dashboard.yaml` |
| `PANEL_SIZE` | `128x128` | |
| `STATUS_PORT` | `47380` | Status page; `0` turns it off |
| `SOURCE` | `ndi` | `test`: a moving test pattern, to check the path to the Pi without Resolume |
| `LOG_LEVEL` | `INFO` | |
| `TZ` | UTC | Your time zone for log times, e.g. `Europe/Berlin` |

## Check it

- Log: `receiving NDI from PC-NAME (Arena - Composition) (192.168.1.20:5961)`, then
  `streaming to 192.168.1.50:47338`.
- `waiting for an NDI source matching 'arena'; seen: none`: Arena's NDI output is off, its
  firewall blocks it, or `NDI_EXTRA_IPS` is wrong. The relay lists every source it sees in that
  line every 30 s.
- The status page (`http://<relay host>:47380/`): a live preview of exactly what goes to the
  panel, plus source size, frame rate, KB per frame and JPEG quality. `/status` is the same as JSON;
  `/healthz` drives the container's health check.
- On the Pi, `ledmatrix` shows `live stream from <relay host>` with the frame rate.

## Without Docker

```bash
pip install -r relay/requirements.txt
PYTHONPATH=.:relay python -m ledrelay --help        # from the repo root; flags mirror the variables
```

The `ndi-python` wheel bundles the NDI runtime; on Linux it also needs `libavahi-client3`.
