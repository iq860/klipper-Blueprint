#!/bin/bash
# Removes Blueprint. To take the relay off the mainboard too, flash your own Klipper firmware again.
sudo systemctl disable -q --now blueprint 2>/dev/null; sudo rm -f /etc/systemd/system/blueprint.service; sudo systemctl daemon-reload
rm -f "$HOME/klipper/klippy/extras/blueprint_lcd.py"
c=$HOME/printer_data/config; sed -i '/^# Screen relay, added by Blueprint$/d; /^\[blueprint_lcd\]$/d' "$c/printer.cfg"
[ ! -f "$c/moonraker.conf" ] || sed -i '/^# Updates for the screen, added by Blueprint$/d; /^\[update_manager blueprint\]$/,/^managed_services: blueprint klipper$/d' "$c/moonraker.conf"
[ ! -f "$HOME/printer_data/moonraker.asvc" ] || sed -i '/^blueprint$/d' "$HOME/printer_data/moonraker.asvc"
echo "Removed. Restart with: sudo systemctl restart moonraker klipper"
