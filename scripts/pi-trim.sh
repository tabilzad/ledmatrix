#!/usr/bin/env bash
# Optional (idempotent) trims for running the Raspberry Pi OS *desktop* image headless.
# Run ON THE PI after pi-setup.sh, then reboot. Nothing is uninstalled; every step can be undone.
#
#   boot target      graphical -> multi-user: no lightdm/labwc desktop
#                    (undo: sudo systemctl set-default graphical.target)
#   wayvnc-control, glamor-test   desktop-only helpers: disabled
#   cups             printing (.service/.socket/.path): disabled
#   bluetooth        bluetooth.service disabled. Not dtoverlay=disable-bt: that moves the full UART
#                    onto GPIO14/15, and GPIO15 is the panels' E address line.
#   cloud-init       /etc/cloud/cloud-init.disabled: the Imager's first-boot setup is done, and the
#                    Wi-Fi config lives in /etc/netplan, which stays (undo: delete that file)
#   cmdline.txt      drop "splash" (graphical boot splash); backed up to cmdline.txt.bak-trim
#
# Undo a service: sudo systemctl enable --now <unit>
set -euo pipefail
BOOT=/boot/firmware

sudo systemctl set-default multi-user.target

for unit in wayvnc-control.service glamor-test.service \
            cups.service cups.socket cups.path bluetooth.service; do
  if systemctl list-unit-files "$unit" --no-legend | grep -q .; then
    sudo systemctl disable --now "$unit" >/dev/null 2>&1 || true
    echo "disabled $unit"
  fi
done

if [[ -d /etc/cloud && ! -e /etc/cloud/cloud-init.disabled ]]; then
  if sudo grep -rqs "wifis:" /etc/netplan/; then
    sudo touch /etc/cloud/cloud-init.disabled
    echo "cloud-init disabled"
  else
    echo "no Wi-Fi config in /etc/netplan: leaving cloud-init enabled" >&2
  fi
fi

if grep -qw splash "$BOOT/cmdline.txt"; then
  sudo cp -n "$BOOT/cmdline.txt" "$BOOT/cmdline.txt.bak-trim"
  sudo sed -i -E 's/(^| )splash( |$)/\1/' "$BOOT/cmdline.txt"     # stays a single line
  echo "cmdline.txt: boot splash off"
fi

echo "Trims done. Reboot to apply: sudo reboot"
