# Usage

## Modes

| Mode | Shows |
|---|---|
| **anim** | Real-time animations, cycling every 30 s or staying on one (the default) |
| **live** | Frames streamed by the relay, e.g. Resolume Arena's output ([live mode](live-mode.md)); a waiting screen with the Pi's address while no stream runs |
| **claude** | An example data page: Claude plan usage limits. Optional, and needs your own credentials ([example data page](example-claude-usage.md)) |

A live stream shows over any mode if `live auto` is on. The Wi-Fi screens show while connecting
in the live and usage modes; the animations need no network and keep playing.

| | | |
|---|---|---|
| ![neon](images/anim_neon.png) | ![kaleido](images/anim_kaleido.png) | ![torus](images/anim_torus.png) |
| ![spiral](images/anim_spiral.png) | ![fire](images/anim_fire.png) | ![warp](images/anim_warp.png) |

## The `ledmatrix` command

Run it on the Pi, or from your computer as `ssh ledmatrix ledmatrix ...`. It talks to the running
service over UDP on 127.0.0.1, port 47337 (`control.port` in `dashboard.yaml`), so only
processes on the Pi can use it. If you change that port, set `LEDMATRIX_PORT` to the same value
for the CLI.

**Status**

| Command | |
|---|---|
| `ledmatrix` | What's showing, screen, brightness, frame rate, stream (and usage, with the example page set up) |
| `ledmatrix list` | Modes and animations (`*` marks the current one) |

**Modes**

| Command | |
|---|---|
| `ledmatrix anim` | Animations, cycling or on one, as last set |
| `ledmatrix anim NAME` | Stay on one animation (names below) |
| `ledmatrix anim next` / `prev` | Step through them, and stay on that one |
| `ledmatrix anim cycle` | Back to cycling |
| `ledmatrix live` | Live mode |
| `ledmatrix live auto on` / `off` | Whether a running stream takes over the other modes (default on) |
| `ledmatrix claude` | The [example usage page](example-claude-usage.md) |

**Display**

| Command | |
|---|---|
| `ledmatrix brightness` | Show the brightness |
| `ledmatrix brightness 1-100` | Set it (see [power](hardware.md#power-and-brightness) for safe levels) |
| `ledmatrix on` / `off` | Screen on or off, like a tap on the power button |
| `ledmatrix fps on` / `off` | Frame-rate overlay in the top-left corner (animations, live) |

**Power test**

| Command | |
|---|---|
| `ledmatrix white` | Full white at the current brightness for 60 s, over everything, then back |
| `ledmatrix white SECONDS` | 1 to 600 s |
| `ledmatrix white off` | End it early (so do a mode command, `ledmatrix off` and the power button) |

Also accepted: `animation` or `art` for `anim`, `stream` for `live`, `usage` for `claude`,
`mode anim|live|claude`, `status`, `help`.

The mode, pinned animation, brightness, fps overlay and live auto are saved in
`/var/lib/ledmatrix/display.json` and survive restarts. Screen off and the white test don't: after
a reboot the screen is on.

## Animations

| Name | What | Frame rate on the Zero 2 W |
|---|---|---|
| `neon` | liquid plasma with warped neon ridges | 50 fps |
| `vortex` | fluid colour field stirred by three moving vortices | 31 fps |
| `tendrils` | bio-luminescent tendrils drifting through each other | 51 fps |
| `kaleido` | five-fold kaleidoscope around a twisting vortex | 51 fps |
| `contours` | topographic contour lines over a moving landscape | 46 fps |
| `spiral` | rainbow spiral with chromatic aberration | 54 fps |
| `fire` | flames rising from a flickering bed of embers | 60 fps |
| `warp` | flying through a starfield, with hyperspace jumps | 47 fps |
| `torus` | a lit, glossy 3D torus tumbling in space (depth-buffered) | 30 fps |
| `life` | Conway's Game of Life with glowing trails | 60 fps |

The first six are ported from [Patternflow](https://github.com/engmung/Patternflow) by Seunghun
LEE (patterns "a big hit", 0524, 0520, 0526, 0529 and 0629), licensed CC BY-SA 4.0; their port in
`dashboard/anim/patternflow.py` carries the same licence. The other four were written for this
display. To add your own, see [development](development.md#adding-an-animation).

How 60 fps is reached on a Zero 2 W: everything renders whole frames with numpy (a per-pixel Python
loop would take ~0.5 s a frame); the main thread renders the next frame while a second thread
pushes the previous one to the panel; and [`patches/rgbmatrix-nogil.patch`](../patches/README.md)
lets those two threads really run in parallel.

## Configuration (`config/dashboard.yaml`)

Panel and driver settings are in `config/matrix.yaml` ([hardware](hardware.md#panel-settings-configmatrixyaml)).
`dashboard.yaml` holds the behaviour; restart the service after changing it.

| Key | Default | |
|---|---|---|
| `wifi.interface` | `wlan0` | |
| `wifi.reconnect_grace_seconds` | 3 | Brief drops don't flash the reconnect screen |
| `wifi.connected_splash_seconds` | 6 | How long CONNECTED shows |
| `wifi.eco_pwm_bits` / `eco_brightness` | off | Fewer bit planes on the Wi-Fi screens, to free CPU on a single-core Pi |
| `control.port` | 47337 | The CLI's UDP port (127.0.0.1 only); the CLI reads `LEDMATRIX_PORT`, so change both |
| `animation.fps` | 60 | Target frame rate |
| `animation.cycle_seconds` | 30 | Each animation's turn when cycling |
| `animation.fade_seconds` | 0.6 | Fade between animations |
| `live.port` | 47338 | UDP port for the relay's frames, all interfaces |
| `live.timeout_seconds` | 3 | The stream counts as gone after this long without frames |
| `live.allow` | `[]` | Sender addresses or networks allowed, e.g. `[192.168.1.10]`; empty = anyone |
| `claude.*` | | The example usage page: see [its settings](example-claude-usage.md#settings) |
