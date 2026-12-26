# Hardware

A 128x128 pixel, 320x320 mm screen: two P2.5 128x64 HUB75 panels stacked vertically, driven by a
Raspberry Pi Zero 2 W through an Adafruit Triple LED Matrix Bonnet. The printed enclosure is in
[`hardware/enclosure/`](../hardware/enclosure/README.md).

## Parts

| Part | Notes |
|---|---|
| 2x P2.5 128x64 HUB75E panels, 320x160 mm, 1/32 scan | Tested with panels marked `JPY128-64P2.5` (GM6124AP column drivers, sold as an FM6126A clone). Other 128x64 panels work with different `matrix.yaml` settings (below) |
| Raspberry Pi Zero 2 W with a 2x20 header (or a Zero 2 WH) | Its four cores matter: the panel refresh gets one to itself. A single-core Pi Zero W can drive one panel, but only just |
| microSD card, 8 GB or more | |
| Adafruit Triple LED Matrix Bonnet | Ports 1 and 2 used. OE is on GPIO18, so hardware PWM pulses work without a solder mod |
| 5 V supply for the panels | **18 A (90 W)** gives headroom for any brightness up to 90 %; 10 A (Adafruit's minimum for the bonnet) works with brightness capped (see [Power](#power-and-brightness)) |
| 5 V supply for the Pi | Separate micro-USB, or 5 V + GND from the panel supply to the bonnet's power pins |
| 2 HUB75 16-pin ribbon cables | Lengths for the enclosure layout: >= 250 mm (port 1 -> top panel) and >= 150 mm (port 2 -> bottom panel) |
| Optional: 16 mm momentary button with an LED ring | Screen on/off and clean shutdown ([setup](setup.md#power-button)) |
| Optional: the printed enclosure | Screws, inserts and diffuser sheet are listed in [its README](../hardware/enclosure/README.md#what-you-need) |

## Wiring

- **Bonnet port 1 -> top panel, port 2 -> bottom panel**, each into the panel's data input (`JIN`;
  the arrows on the back point away from it). The library stacks the two parallel chains into one
  128x128 canvas.
- **Address E jumper on the bonnet: pin 8** (standard HUB75E). If rows repeat or the picture is
  garbled, try 4.
- **Port 3 stays empty**: its GPIOs carry the power button (GPIO3, pin 5) and its LED ring (GPIO26,
  pin 37). Don't use GPIO25 for anything: it's the panels' D address line on this bonnet.
- **Panel power**: each panel's power lead straight to the supply's terminals. Above 10 A, don't go
  through a barrel jack: bring the supply's own 16-18 AWG leads to a terminal block.
- Don't enable the serial console (`enable_uart=1`): GPIO15 is the panels' E address line.

## Panel settings (`config/matrix.yaml`)

`config/matrix.yaml` is the single source of truth for the LED library's options. Its keys are
[rpi-rgb-led-matrix](https://github.com/hzeller/rpi-rgb-led-matrix) command-line flags without the
`--led-` prefix, so the Python dashboard and the C++ tools (`scripts/matrix_flags.py`) share them.

| Setting | Value | Why |
|---|---|---|
| `rows` / `cols` / `chain` / `parallel` | 64 / 128 / 1 / 2 | One 128x64 panel per bonnet port, stacked |
| `gpio-mapping` | `regular` | Adafruit's instruction for the Triple Bonnet |
| `panel-type` | `FM6126A` | The GM6124AP drivers need the FM6126A init sequence |
| `row-addr-type` / `multiplexing` | 0 / 0 | Direct ABCDE addressing |
| `slowdown-gpio` | 2 | Clean picture at ~99 Hz; 1 is faster, check the picture (see below) |
| `pwm-bits` / `pwm-lsb-nanoseconds` | 11 / 130 | Full colour depth |
| `limit-refresh` | 0 | No cap (see [Refresh rate and flicker](#refresh-rate-and-flicker)) |
| `brightness` | 50 | The default until set with `ledmatrix brightness` |

**Other panels**: 128x64 panels with other driver chips may need a different `panel-type` (empty
for plain shift registers), `row-addr-type` or `multiplexing`; try them with the test pattern
below. The screens are laid out for a 128x128 canvas, so a different total size needs layout work
in `dashboard/claude_page.py` and the Wi-Fi and live screens (the animations take the canvas
size as a parameter).

## Bring-up: the test pattern

`tools/testpattern` draws a border across both panels, the corners, `TOP` / `128x128` text and
colour ramps on each panel, using `matrix.yaml`. Stop the service first; the library needs the
panels to itself.

```bash
ssh ledmatrix 'make -C ~/rpi-rgb-led-matrix/lib -j2'          # once: the static library
ssh ledmatrix 'sudo systemctl stop ledmatrix'
ssh ledmatrix 'cd ~/ledmatrix/tools/testpattern && make && sudo ./testpattern $(../../scripts/matrix_flags.py) --led-show-refresh'
ssh ledmatrix 'sudo systemctl start ledmatrix'
```

`tools/refresh_sweep.sh` measures refresh rate and free CPU for a list of candidate timing flags
(run it on the Pi, detached: see its header).

## Power and brightness

Brightness isn't linear in power. The library maps the brightness setting to CIE lightness, so full
white at 50 % drives the LEDs at ~18 % of full power. Spec sheets for 320x160 mm P2.5 128x64 panels
give 30-41 W each at full white, so for two panels plan for up to 16 A at 100 %:

| Brightness | Share of full LED drive | Worst case, full white, two panels | Share of an 18 A supply |
|---|---|---|---|
| 50 % | 18 % | 2.9 A | 16 % |
| 70 % | 41 % | 6.5 A | 36 % |
| 80 % | 57 % | 9.1 A | 50 % |
| 90 % | 76 % | 12.2 A | 68 % |
| 100 % | 100 % | 16 A | 89 % |

These are upper bounds: real content averages far below full white, and the panels are lit only
part of each refresh (~85 % at the default settings, less with `limit-refresh`). With an 18 A
supply, 80 % is comfortable and 90 % stays under the usual 80 % continuous-load rule; avoid 100 %
unless you have measured it. With a 10 A supply, stay at or below ~75 %.

**Measure your own**: `ledmatrix white` shows full white at the current brightness, over
everything, and goes back by itself after 60 s (`ledmatrix white 300` for longer, `ledmatrix white
off` to stop). Measure the panels' idle draw with the screen off (`ledmatrix off`), then full white
at a safe brightness; full power is about `idle + (white - idle) / share`, with the share from the
table (also shown by `ledmatrix` during the test). Measure with the refresh settings you'll keep.

Heat: at full white for a long time the panels reach ~45-50 °C (print the enclosure in PETG). The
Pi reached 60 °C under sustained animation without throttling.

## Refresh rate and flicker

The library refreshes the panels from a thread pinned to core 3, which `pi-setup.sh` keeps free of
other work (`isolcpus=3`). With 11 bit planes that gives ~99 Hz. But heavy animations slow the
refresh anyway: rendering them saturates memory bandwidth shared by all cores. The panel's
brightness follows its refresh rate (each refresh lights every pixel for a fixed time), so a
refresh rate that drops while frames render shows as faint flicker in bright areas.

Measured on the Zero 2 W (refresh rate per refresh, 25 s each):

| Showing | Settings | Median | Slowest 1 % |
|---|---|---|---|
| Usage page (light load) | defaults | 99.4 Hz | 97.8 Hz |
| `vortex` / `torus` / `neon` animations | defaults | 70-72 Hz | 61-65 Hz |
| `neon`, capped at 30 fps | defaults | swings between ~100 and ~76 Hz | |
| `vortex` | `pwm-bits: 9` | 80.6 Hz | 73.6 Hz |
| `vortex` | `pwm-bits: 8` | 85.4 Hz | 77.6 Hz |
| `vortex` | `slowdown-gpio: 1` | 80.5 Hz | 73.1 Hz |
| `vortex` / `torus` | `pwm-bits: 8` + `slowdown-gpio: 1` | 94 Hz | 84-85 Hz |
| `vortex` | `limit-refresh: 60` | 60.0 Hz | 60.0 Hz |

If you see flicker in the animations, cap the refresh rate below its slowest so that every refresh
takes the same time (`limit-refresh`, in Hz):

- `limit-refresh: 60`: steady with the default settings, but dimmer, and 60 Hz itself can shimmer
  in peripheral vision.
- `pwm-bits: 8`, `slowdown-gpio: 1`, `limit-refresh: 80`: steady at 80 Hz. Costs the three dimmest
  levels of each colour (faint glows get coarser), and `slowdown-gpio: 1` needs a check by eye
  (sparkles, ghosting or wrong pixels mean the panels can't keep up). If it isn't clean, use
  `pwm-bits: 8` with `slowdown-gpio: 2` and `limit-refresh: 75`.

Fewer PWM bits help because the library drops the shortest bit planes, and each plane costs a full
clock-out of a row, which is what slows down under memory load. Interrupts landing on core 3
(Wi-Fi, DMA) are not the cause: the usage page holds a steady 99 Hz with the same interrupts.

Change the settings in `config/matrix.yaml` on the Pi and restart the service
(`sudo systemctl restart ledmatrix`). `scripts/deploy.sh` copies the repo's `matrix.yaml` over
the Pi's, so put settings you keep in the repo.
