#!/usr/bin/env bash
# One-time (idempotent) Pi setup. Run ON THE PI from the deployed repo: ~/ledmatrix/scripts/pi-setup.sh
#
# System changes it makes:
#   - apt: python3-dev cython3 cmake python3-pil python3-yaml python3-numpy (bindings build + runtime)
#   - /boot/firmware/config.txt: dtparam=audio=off. The onboard sound driver (snd_bcm2835) uses
#     the PWM block that the panel's hardware pulses need; the library refuses to start with it.
#   - /boot/firmware/cmdline.txt: isolcpus=3. The library pins its refresh thread to core 3;
#     this keeps everything else off that core (steady refresh, no flicker).
#     Both files are backed up to *.bak-ledmatrix first; changes take effect after a reboot.
#   - /etc/modprobe.d/blacklist-rgb-matrix.conf: blacklist snd_bcm2835. audio=off removes the sound
#     card but the module still loads, and the library exits while it is loaded (Adafruit's fix).
#   - /var/lib/ledmatrix (daemon:daemon, 700): saved display settings (and the example usage
#     page's token, if you log in)
#   - /etc/systemd/system/ledmatrix.service (from systemd/, with this repo's path), enabled at boot
#   - /usr/local/bin/ledmatrix: two-line wrapper running scripts/ledmatrix (the mode-switch CLI)
#   - /etc/NetworkManager/conf.d/wifi-powersave-off.conf: no Wi-Fi power save. With it on, the
#     radio dozes between beacons: pings spiked to 234 ms, which shows as stutter in live mode.
# User-level: ~/ledmatrix/.venv (system site-packages for Pillow/PyYAML/numpy) with the rgbmatrix bindings,
# built with patches/rgbmatrix-*.patch: busy-waiting (exposes disable_busy_waiting, for eco mode) and
# nogil (SetImage/SwapOnVSync release the GIL, so animations render while a frame is pushed).
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
LIB="${RGB_LIB:-$HOME/rpi-rgb-led-matrix}"
# The library commit the patches were tested against; RGB_LIB_REF=master to try the latest.
LIB_REF="${RGB_LIB_REF:-fed7fad18e333d4914f9e68d7e1fe88cf55397da}"
BOOT=/boot/firmware
REBOOT=0

sudo apt-get update
sudo apt-get install -y git python3-dev cython3 cmake python3-pil python3-yaml python3-numpy

# --- boot config (Pi Zero 2 W + Triple Bonnet, hardware pulses) ---
if ! grep -q '^dtparam=audio=off' "$BOOT/config.txt"; then
  sudo cp -n "$BOOT/config.txt" "$BOOT/config.txt.bak-ledmatrix"
  if grep -q '^dtparam=audio=on' "$BOOT/config.txt"; then
    sudo sed -i 's/^dtparam=audio=on/dtparam=audio=off/' "$BOOT/config.txt"
  else
    echo 'dtparam=audio=off' | sudo tee -a "$BOOT/config.txt" >/dev/null
  fi
  echo "config.txt: onboard audio off"; REBOOT=1
fi
if ! grep -qw 'isolcpus=3' "$BOOT/cmdline.txt"; then
  sudo cp -n "$BOOT/cmdline.txt" "$BOOT/cmdline.txt.bak-ledmatrix"
  sudo sed -i '1 s/$/ isolcpus=3/' "$BOOT/cmdline.txt"     # must stay a single line
  echo "cmdline.txt: isolcpus=3"; REBOOT=1
fi
BLACKLIST=/etc/modprobe.d/blacklist-rgb-matrix.conf
if [[ ! -f "$BLACKLIST" ]]; then
  echo "blacklist snd_bcm2835" | sudo tee "$BLACKLIST" >/dev/null
  echo "modprobe.d: snd_bcm2835 blacklisted"; REBOOT=1
fi
POWERSAVE=/etc/NetworkManager/conf.d/wifi-powersave-off.conf
if [[ ! -f "$POWERSAVE" ]]; then
  printf '# ledmatrix: no Wi-Fi power save (100+ ms latency spikes in the live stream)\n[connection]\nwifi.powersave = 2\n' |
    sudo tee "$POWERSAVE" >/dev/null
  sudo nmcli general reload conf
  echo "NetworkManager: Wi-Fi power save off (from the next connection or reboot)"
fi
if grep -q '^enable_uart=1' "$BOOT/config.txt"; then
  echo "WARNING: enable_uart=1 in config.txt: GPIO15 (RxD) is the panels' E address line" >&2
fi

if [[ ! -d "$LIB" ]]; then
  git clone https://github.com/hzeller/rpi-rgb-led-matrix.git "$LIB"
  git -C "$LIB" checkout -q "$LIB_REF"     # only on a fresh clone: an existing checkout is kept
fi

for PATCH in "$REPO"/patches/rgbmatrix-*.patch; do       # busy-waiting, then nogil
  if ! git -C "$LIB" apply --reverse --check "$PATCH" 2>/dev/null; then
    git -C "$LIB" apply "$PATCH"
  fi
done

cd "$REPO"
[[ -x .venv/bin/python ]] || python3 -m venv --system-site-packages .venv
if ! .venv/bin/python -c "import rgbmatrix, rgbmatrix.core as c
rgbmatrix.RGBMatrixOptions().disable_busy_waiting; c.NOGIL_SWAP" 2>/dev/null; then   # built with both patches
  .venv/bin/pip install scikit-build-core
  # No build isolation: reuse the apt Cython instead of compiling one (very slow on a Zero).
  # Two compile jobs at most: with one per core the 512 MB Zero 2 W rebooted mid-build (2026-12-23).
  CMAKE_BUILD_PARALLEL_LEVEL="${BUILD_JOBS:-2}" .venv/bin/pip install -v --no-build-isolation "$LIB"
fi
.venv/bin/python -c "from rgbmatrix import RGBMatrix; print('rgbmatrix bindings OK')"

sudo install -d -o daemon -g daemon -m 700 /var/lib/ledmatrix
sed "s#@REPO@#$REPO#g" systemd/ledmatrix.service |
  sudo tee /etc/systemd/system/ledmatrix.service >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable ledmatrix.service
# A wrapper, not a symlink: it works whatever the deployed file's mode bits are.
printf '#!/bin/sh\nexec python3 %s/scripts/ledmatrix "$@"\n' "$REPO" |
  sudo tee /usr/local/bin/ledmatrix >/dev/null
sudo chmod 755 /usr/local/bin/ledmatrix
echo "Setup done. Start it with: sudo systemctl restart ledmatrix"
if (( REBOOT )); then
  echo "Boot config changed: reboot before running the panel (sudo reboot)."
fi
