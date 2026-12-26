# Setup

From a blank microSD card to a running display. Wire the panels first ([hardware](hardware.md)).

## 1. Flash Raspberry Pi OS

Use [Raspberry Pi Imager](https://www.raspberrypi.com/software/) with **Raspberry Pi OS Lite
(64-bit)**. Tested on the release based on Debian 13 (trixie), Python 3.13; the desktop image works
too (see `pi-trim.sh` below). In the Imager's settings:

- host name, e.g. `ledmatrix`
- a user name and password
- your Wi-Fi network (2.4 GHz is fine)
- SSH on, with your public key

## 2. An ssh alias

These docs use `ssh ledmatrix`, and `scripts/deploy.sh` defaults to that host. Add to
`~/.ssh/config` on your computer:

```
Host ledmatrix
    HostName ledmatrix.local     # or the Pi's IP address
    User pi                      # the user you created in the Imager
```

Using a different name? Set `PI_HOST` for `scripts/deploy.sh`, e.g. `PI_HOST=mypi scripts/deploy.sh`.

## 3. Get the code onto the Pi

Either clone it on the Pi:

```bash
ssh ledmatrix 'sudo apt-get update && sudo apt-get install -y git && git clone https://github.com/tabilzad/ledmatrix.git ~/ledmatrix'
```

or copy your local checkout over ssh (rsync, or tar where rsync is missing, e.g. Git Bash):

```bash
scripts/deploy.sh --no-restart        # PI_HOST (default ledmatrix), PI_DIR (default ledmatrix)
```

## 4. Run the setup script

```bash
ssh -t ledmatrix '~/ledmatrix/scripts/pi-setup.sh'
ssh ledmatrix 'sudo reboot'           # needed the first time: boot settings changed
```

It is idempotent (safe to run again). Compiling the LED library's Python bindings takes a while
on a Zero 2 W; it runs at most 2 compile jobs, because with 4 the 512 MB of RAM ran out
(`BUILD_JOBS=1` if it still does). What it changes:

| Where | Change | Why |
|---|---|---|
| apt | `apt-get update`, then `git python3-dev cython3 cmake python3-pil python3-yaml python3-numpy` | Build and run the bindings |
| `/boot/firmware/config.txt` | `dtparam=audio=off` (backed up first) | The onboard sound driver uses the PWM block the panels' hardware pulses need |
| `/etc/modprobe.d/blacklist-rgb-matrix.conf` | blacklist `snd_bcm2835` | `audio=off` alone still loads the module, and the library exits while it's loaded |
| `/boot/firmware/cmdline.txt` | `isolcpus=3` (backed up first) | Keeps everything else off the core the refresh thread is pinned to |
| `/etc/NetworkManager/conf.d/wifi-powersave-off.conf` | Wi-Fi power save off | With it on, pings spiked to 234 ms: stutter in live mode |
| `~/rpi-rgb-led-matrix` | clones [hzeller/rpi-rgb-led-matrix](https://github.com/hzeller/rpi-rgb-led-matrix) at the commit the patches were tested with (`RGB_LIB_REF` overrides it) and applies [`patches/`](../patches/README.md) | |
| `~/ledmatrix/.venv` | a venv (with the system's Pillow, PyYAML, numpy) and the bindings | |
| `/var/lib/ledmatrix` | state directory, owned by `daemon` | Saved display settings (and the [example usage page](example-claude-usage.md)'s token, if you set it up) |
| `/etc/systemd/system/ledmatrix.service` | the service, enabled at boot | |
| `/usr/local/bin/ledmatrix` | wrapper for `scripts/ledmatrix` | The [CLI](usage.md) |

**Optional, desktop image only**: `ssh ledmatrix '~/ledmatrix/scripts/pi-trim.sh'` runs it
headless: boots to the console, disables printing, Bluetooth, VNC and cloud-init, and drops the
boot splash. Nothing is uninstalled; its header says how to undo each step. Measured afterwards:
boot in 26 s, Wi-Fi up ~12 s after power-on, ~240 MB RAM free.

## 5. Start it

```bash
ssh ledmatrix 'sudo systemctl restart ledmatrix'
ssh ledmatrix ledmatrix                       # what's showing
ssh ledmatrix 'journalctl -u ledmatrix -f'    # the log
```

It starts with the animations, which need no network, so they play straight away. See
[usage](usage.md) for the other modes, and [the example data page](example-claude-usage.md) for
an optional page fed by a web API.

In the modes that need the network (live, usage page) the panel shows Wi-Fi coming up instead:
**CONNECTING** with the network name, what NetworkManager is doing, the attempt count and why the
last attempt failed (`check password`, `not in range`, ...); then **CONNECTED** with the signal
and IP address for 6 s. If Wi-Fi drops for more than 3 s, **RECONNECTING** replaces the page until
it's back. `ssh ledmatrix ledmatrix live` is a quick way to see the Pi's address on the panel.

## Power button

One 16 mm momentary button with an LED ring, on the enclosure's top edge: **tap** = screen on/off,
**hold 5 s** = clean shutdown, **tap while off** = boot. The ring is lit while booting and while
the screen is off.

Wiring: button between GPIO3 (pin 5) and GND (pin 6); LED between GPIO26 (pin 37) and GND (pin 39),
with a resistor if the ring has none. Then:

```bash
ssh -t ledmatrix '~/ledmatrix/scripts/pi-button.sh' && ssh ledmatrix 'sudo reboot'
```

The kernel turns GPIO3 into a power key (it also wakes a halted Pi), systemd-logind does the 5 s
shutdown, and `dashboard/power.py` handles taps and draws the hold progress bar.

## Updating

```bash
ssh ledmatrix 'cd ~/ledmatrix && git pull && sudo systemctl restart ledmatrix'   # cloned on the Pi
scripts/deploy.sh                                                                 # or from your checkout
```

`deploy.sh` copies the repo except `docs/` and `hardware/`, `config/` included: keep your settings
in your checkout. Rerun
`pi-setup.sh` after updates that change `patches/`, `systemd/` or the setup itself.

## Troubleshooting

| Symptom | Check |
|---|---|
| Panel stays dark, the log says the sound module is loaded | Reboot after `pi-setup.sh`; `lsmod \| grep snd_bcm2835` should print nothing |
| Rows repeat or the picture is garbled | The bonnet's E jumper (8, or 4), then `row-addr-type` / `multiplexing` in `matrix.yaml` |
| Wrong colours | `rgb-sequence` in `matrix.yaml` (e.g. `RBG`) |
| Faint flicker in busy animations | [Refresh rate and flicker](hardware.md#refresh-rate-and-flicker) |
| Live mode stutters | Wi-Fi power save (`iw dev wlan0 get power_save` should say off); see [live mode](live-mode.md) |
| The bindings build reboots the Pi | Out of memory: `BUILD_JOBS=1 ~/ledmatrix/scripts/pi-setup.sh` |

The LED library drops root to the `daemon` user once the matrix is created, and home directories
are mode 700, so the dashboard loads every file and module **before** creating the matrix. Keep
that in mind when adding features.
