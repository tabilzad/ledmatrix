# Patches to rpi-rgb-led-matrix

`scripts/pi-setup.sh` clones [hzeller/rpi-rgb-led-matrix](https://github.com/hzeller/rpi-rgb-led-matrix)
to `~/rpi-rgb-led-matrix` at commit `fed7fad` (2026-12-23, the one these patches were tested
against; `RGB_LIB_REF=master` tries the latest), applies these two patches to its Python bindings
(skipping any already applied) and builds the bindings into the repo's venv.

| Patch | What it does | Why |
|---|---|---|
| `rgbmatrix-busy-waiting.patch` | Exposes the C++ option `disable_busy_waiting` as `RGBMatrixOptions.disable_busy_waiting` | With `limit-refresh`, the refresh thread can then sleep out the rest of each frame instead of spinning: eco mode for a single-core Pi |
| `rgbmatrix-nogil.patch` | `SetImage` and `SwapOnVSync` release Python's GIL, and `SetImage` fills the framebuffer row by row | The dashboard pushes frames from a second thread while the main thread renders the next animation frame; without the GIL released, the two can't overlap. `SetImage` went from 9.7 to 5.4 ms for 128x128 |

The dashboard also runs on unpatched bindings: without the nogil patch, pushing a frame and
rendering the next one take turns (slower animations); without the busy-waiting patch,
`limit-refresh` in `matrix.yaml` is ignored (`dashboard/matrix.py` logs a warning).

## Licence

These patches modify rpi-rgb-led-matrix, which is licensed under the GNU General Public License
v2.0, and are distributed under the same licence (GPL-2.0), not under the MIT licence of the rest
of this repository.
