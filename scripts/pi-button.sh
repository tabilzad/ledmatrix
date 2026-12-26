#!/usr/bin/env bash
# One-time setup for the power button + LED ring (run on the Pi after wiring them, then reboot).
#
#   button   GPIO3 (pin 5) <-> GND (pin 6)      tap: screen on/off, hold 5 s: power off,
#                                              tap while off: power on (GPIO3 wakes a halted Pi)
#   LED ring GPIO26 (pin 37) <-> GND (pin 39)   on = booting / screen off
#   (Triple Bonnet: GPIO25 is the panels' D address line; GPIO3 and GPIO26 belong to the unused port 3)
#
# Changes (all idempotent; config.txt is backed up once to config.txt.bak-button):
#   /boot/firmware/config.txt                     + dtoverlay=gpio-shutdown, dtoverlay=gpio-led
#   /etc/systemd/logind.conf.d/50-ledmatrix-button.conf   short press ignored, 5 s hold = poweroff
#   /etc/systemd/system/ledmatrix.service         reinstalled from the repo
set -euo pipefail
cd "$(dirname "$0")/.."

CFG=/boot/firmware/config.txt
OVERLAYS=(
  "dtoverlay=gpio-shutdown,gpio_pin=3,active_low=1,gpio_pull=up"
  "dtoverlay=gpio-led,gpio=26,label=standby,trigger=default-on"
)

echo "1/3 config.txt overlays"
[ -e "$CFG.bak-button" ] || sudo cp -p "$CFG" "$CFG.bak-button"
if ! grep -qF "ledmatrix power button" "$CFG"; then
  printf '\n[all]\n# ledmatrix power button + LED ring (scripts/pi-button.sh)\n' | sudo tee -a "$CFG" >/dev/null
fi
for line in "${OVERLAYS[@]}"; do
  grep -qxF "$line" "$CFG" || echo "$line" | sudo tee -a "$CFG" >/dev/null
done

echo "2/3 logind long-press = poweroff"
sudo install -d /etc/systemd/logind.conf.d
sudo tee /etc/systemd/logind.conf.d/50-ledmatrix-button.conf >/dev/null <<'EOF'
# ledmatrix: the dashboard handles taps (screen on/off); holding the button 5 s powers off.
[Login]
HandlePowerKey=ignore
HandlePowerKeyLongPress=poweroff
EOF

echo "3/3 service unit"
sed "s#@REPO@#$(pwd)#g" systemd/ledmatrix.service |
  sudo tee /etc/systemd/system/ledmatrix.service >/dev/null
# No 'systemctl daemon-reload' here: the reboot below loads the new unit anyway, and on this Pi a
# daemon-reload reruns the netplan generator, which coincided with Wi-Fi dropping off (2026-11-28).

echo "Done. Reboot to load the overlays:  sudo reboot"
echo "Afterwards: journalctl -u ledmatrix | grep 'power button'"
