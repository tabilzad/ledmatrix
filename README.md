# ledmatrix

[![tests](https://github.com/tabilzad/ledmatrix/actions/workflows/tests.yml/badge.svg)](https://github.com/tabilzad/ledmatrix/actions/workflows/tests.yml)

A 128x128 LED matrix display, 320x320 mm, built from two P2.5 HUB75 panels and a Raspberry Pi
Zero 2 W. It plays **real-time animations** and shows **live video from Resolume Arena** (or any
program that sends frames), switched over ssh with one command, and it can show **data pages**
fed by web APIs. It comes with a 3D-printable enclosure.

| | | | |
|---|---|---|---|
| ![neon animation](docs/images/anim_neon.png) | ![kaleido animation](docs/images/anim_kaleido.png) | ![fire animation](docs/images/anim_fire.png) | ![torus animation](docs/images/anim_torus.png) |

## Features

- **Ten animations** rendered live with numpy at 30-60 fps on the Pi Zero 2 W (six ported from
  [Patternflow](https://github.com/engmung/Patternflow)).
- **Live mode**: Resolume Arena's output over NDI to a small relay container, which sends compact
  JPEG frames to the Pi over Wi-Fi. Any program can drive the panel with the same simple UDP format.
- **Example data page**: Claude plan usage limits as big percentages, bars and countdowns. It
  shows how to add a page fed by a web API, and works only with credentials you provide
  ([details](docs/example-claude-usage.md)).
- **`ledmatrix` CLI**: modes, animations, brightness, screen on/off, and a full-white power test.
- **Wi-Fi status screens** in the network modes (live, usage page) while connecting at boot or
  after a drop, and an optional **power button** (tap: screen on/off; hold: clean shutdown).
- **3D-printable enclosure**: four pieces for a 256 mm bed, a diffuser behind a snap-on bezel, for
  the wall or a table. Printed, assembled and working on the hardware described here.
- Develop on a laptop: an emulator shows the panel in the browser, and the tests need no hardware.

![enclosure, exploded view](hardware/enclosure/images/enclosure_1x2_preview.png)

## Hardware

| Part | |
|---|---|
| 2x P2.5 128x64 HUB75E panels (320x160 mm, 1/32 scan) | Stacked into 128x128 |
| Raspberry Pi Zero 2 W + microSD | |
| Adafruit Triple LED Matrix Bonnet | Ports 1 and 2 |
| 5 V supply for the panels, 10-18 A | 18 A allows up to 90 % brightness |
| Optional: 16 mm button with LED ring, the printed enclosure | |

Details, wiring, power and panel settings: [docs/hardware.md](docs/hardware.md).

## Quick start

1. Wire the panels to the bonnet: port 1 to the top panel, port 2 to the bottom one, E jumper on 8
   ([hardware](docs/hardware.md#wiring)).
2. Flash Raspberry Pi OS Lite (64-bit) with Raspberry Pi Imager (host name, user, Wi-Fi, ssh key),
   and add a `ledmatrix` host alias to your `~/.ssh/config`.
3. Install:

   ```bash
   ssh ledmatrix 'sudo apt-get update && sudo apt-get install -y git && git clone https://github.com/tabilzad/ledmatrix.git ~/ledmatrix'
   ssh -t ledmatrix '~/ledmatrix/scripts/pi-setup.sh'
   ssh ledmatrix 'sudo reboot'
   ```

4. It boots into the animations. Switch modes with `ssh ledmatrix ledmatrix live` and so on
   ([usage](docs/usage.md)).

The full walkthrough, with what the setup script changes: [docs/setup.md](docs/setup.md).

## Documentation

| | |
|---|---|
| [Hardware](docs/hardware.md) | Parts, wiring, panel settings, power and brightness, refresh rate and flicker |
| [Setup](docs/setup.md) | From a blank SD card to a running display; power button; troubleshooting |
| [Usage](docs/usage.md) | Modes, the `ledmatrix` command, animations, configuration |
| [Live mode](docs/live-mode.md) | Resolume Arena over NDI, the relay, sending your own frames |
| [Relay](relay/README.md) | Running the relay container: Docker Compose, `docker run`, Unraid |
| [Example data page](docs/example-claude-usage.md) | The optional Claude usage page, and how to make your own data page |
| [Enclosure](hardware/enclosure/README.md) | Printing and assembling the case |
| [Development](docs/development.md) | Emulator, tests, how the service works, adding an animation |

## Repository layout

```
config/       panel settings (matrix.yaml) and behaviour (dashboard.yaml)
dashboard/    the service on the Pi: pages, animations, live receiver, CLI control
relay/        the live-mode relay container (NDI in, JPEG frames out)
ledwire/      the frame format the relay and the Pi share
scripts/      the ledmatrix CLI, Pi setup, deploy
systemd/      the service unit (installed by scripts/pi-setup.sh)
hardware/     the 3D-printable enclosure
patches/      patches to the LED library's Python bindings
tools/        test pattern, refresh measurements, font generator
docs/         documentation
tests/        pytest suite
```

## Credits and licences

- Code: [MIT](LICENSE).
- Hardware designs in [`hardware/`](hardware/): [CC BY 4.0](hardware/LICENSE).
- `dashboard/anim/patternflow.py`: CC BY-SA 4.0, ported from
  [Patternflow](https://github.com/engmung/Patternflow) by Seunghun LEE.
- [`patches/`](patches/README.md): GPL-2.0, as changes to
  [hzeller/rpi-rgb-led-matrix](https://github.com/hzeller/rpi-rgb-led-matrix) (GPL-2.0), the LED
  library this project is built on. `pi-setup.sh` downloads it; it isn't included here.
- Fonts in `dashboard/fonts/`: the public-domain X11 misc-fixed fonts, and digits rasterized from
  DejaVu Sans Mono (Bitstream Vera licence); see `dashboard/fonts/AUTHORS`.
- NDI® is a registered trademark of Vizrt NDI AB. The relay image includes the NDI runtime from
  the `ndi-python` wheel under the NDI SDK licence.
- The example usage page is unofficial and not affiliated with or endorsed by Anthropic; Claude is
  a trademark of Anthropic. It relies on an undocumented API that may change or stop working.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
