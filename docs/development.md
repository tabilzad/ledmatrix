# Development

Everything except the LED library runs on a laptop: the dashboard renders to a browser window
through [RGBMatrixEmulator](https://github.com/ty-porter/RGBMatrixEmulator), and the tests need no
hardware.

## Dev loop

```bash
python -m venv .venv
.venv/bin/pip install -e ".[emulator,dev]"            # Windows: .venv\Scripts\pip

.venv/bin/python -m dashboard --emulate --page claude --fake   # live preview at http://localhost:8888, sample data
.venv/bin/python -m dashboard --emulate --page anim --anim torus     # one animation
.venv/bin/python -m dashboard --emulate --page specimen              # font specimen
.venv/bin/python -m dashboard --page claude --fake --snapshot out.png    # one frame as a PNG, x4
.venv/bin/python -m dashboard --page anim --anim fire --snapshot out.png
.venv/bin/python -m pytest
```

Run from the repo root: the emulator reads `emulator_config.json` from the working directory.
With `--page claude --fake` it also plays a scripted Wi-Fi boot (a timed-out attempt, then a
connection); the animations skip the Wi-Fi screens. Then
`scripts/deploy.sh` copies the checkout to the Pi and restarts the service.

## Layout

| Path | What |
|---|---|
| `config/matrix.yaml` | Panel and driver settings: the LED library's flags without `--led-` |
| `config/dashboard.yaml` | Behaviour: polling, colours, Wi-Fi screens, ports, animation and live settings |
| `dashboard/` | The service: main loop (`__main__.py`), matrix setup, fonts, display push, mode control |
| `dashboard/claude_*.py` | The [example data page](example-claude-usage.md): login, API client, the page |
| `dashboard/anim/` | Animations and their player (`patternflow.py` is CC BY-SA 4.0) |
| `dashboard/live.py` | Live mode: receives the relay's frames over UDP |
| `dashboard/wifi.py`, `power.py` | Wi-Fi status screens (NetworkManager), power button |
| `ledwire/` | The frame format shared by the relay and the Pi (standard library only) |
| `relay/` | The relay container: NDI in, JPEG frames out ([README](../relay/README.md)) |
| `scripts/ledmatrix` | The CLI (standard library only, runs with the system Python) |
| `scripts/pi-setup.sh`, `pi-trim.sh`, `pi-button.sh`, `claude-login.sh` | One-time setup on the Pi |
| `scripts/deploy.sh` | Copy the checkout to the Pi and restart the service |
| `scripts/matrix_flags.py` | `matrix.yaml` as `--led-*` flags for the C++ tools |
| `systemd/ledmatrix.service` | The service unit (the repo path is filled in at install) |
| `patches/` | Patches to the LED library's Python bindings ([README](../patches/README.md)) |
| `tools/testpattern/` | C++ bring-up pattern |
| `tools/refresh_sweep.sh` | Refresh rate vs. free CPU for candidate timing flags |
| `tools/make_digit_fonts.py` | Generates the big-digit BDF fonts from DejaVu Sans Mono Bold |
| `hardware/enclosure/` | The printed enclosure: PythonSCAD sources, STLs ([README](../hardware/enclosure/README.md)) |
| `tests/` | pytest suite |

## How the service works

One Python process (`python -m dashboard --hardware`, started as root by systemd):

- **Startup**: everything is imported and loaded first (fonts, animations, Pillow plugins, the
  frame receiver's socket). Creating the matrix makes the LED library start its refresh thread on
  core 3 and drop root to the `daemon` user, which can't read the home directory afterwards.
- **Main loop**: one `select()` over the CLI's UDP socket (127.0.0.1:47337), the live frames' UDP
  socket (:47338), the power button, an `nmcli monitor` pipe (NetworkManager events) and a wakeup socket for
  signals. Each pass picks what to show (button hold bar > screen off > white test > live stream
  > animation > Wi-Fi screens > the mode's page) and sleeps until the next thing is due: a
  countdown minute, a poll, the next animation frame, a datagram.
- **Frames**: pages are drawn with Pillow as pure functions of state and time, so the panel,
  emulator, snapshots and tests share them. Animations render whole numpy frames. A second thread
  pushes frames to the panel (`SetImage` + `SwapOnVSync`), and identical frames are skipped.
- **State**: CLI choices are saved in `/var/lib/ledmatrix/display.json`, owned by `daemon`; the
  example usage page keeps its token there too.

## Adding an animation

1. Subclass `Animation` (`dashboard/anim/base.py`) in `dashboard/anim/originals.py`: set `name`
   (the CLI name), `title` (one line for `ledmatrix list`) and, for ported work, `credit`.
   `frame(t)` returns a `(height, width, 3)` uint8 array for `t` seconds after the start.
2. Add the class to `ORIGINALS` at the end of the file.
3. Try it: `python -m dashboard --emulate --page anim --anim NAME`. The tests pick it up
   automatically (`tests/test_anim.py` checks every animation at 128x128 and 128x64).
4. Check its speed on the Pi with `ledmatrix anim NAME` and `ledmatrix fps on`: 60 fps leaves
   ~16 ms per frame. Compute on whole arrays, never per pixel, and compute terms that depend on
   only x or only y on one row or column and broadcast them (`base.py` has helpers).

## Patches to the LED library

`pi-setup.sh` builds the Python bindings of
[hzeller/rpi-rgb-led-matrix](https://github.com/hzeller/rpi-rgb-led-matrix) with two patches; see
[patches/README.md](../patches/README.md).

## Tests

`python -m pytest` runs the whole suite in a few seconds: pages render to images, the CLI talks to
a controller over loopback UDP, the relay streams to a receiver on loopback, and the Wi-Fi and
power-button logic run on scripted inputs. GitHub Actions runs it on every push
(`.github/workflows/tests.yml`).
