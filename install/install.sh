#!/bin/bash
# Installs Blueprint on the computer that runs Klipper. Safe to run again.
# Klipper or its data somewhere else? KLIPPER=~/my-klipper PRINTER_DATA=~/printer_1_data MOONRAKER_PORT=7126 install/install.sh
# It never restarts Klipper by itself and refuses to run during a print.
set -e
dir=$(cd "$(dirname "$0")/.." && pwd); k=${KLIPPER:-$HOME/klipper}; data=${PRINTER_DATA:-$HOME/printer_data}; conf=$data/config; port=${MOONRAKER_PORT:-7125}; force=; [ "$1" = "--force" ] && force=1
stop() { echo "$1"; exit 1; }
[ "$EUID" -ne 0 ] || stop "Run this without sudo."
[ -d "$k/klippy/extras" ] && [ -f "$conf/printer.cfg" ] || stop "Klipper or printer.cfg was not found in $k and $conf. If yours are elsewhere: KLIPPER=~/my-klipper PRINTER_DATA=~/printer_1_data $0"
read -r state mcu <<<"$(python3 - $port 2>/dev/null <<'P' || true
import json, sys, urllib.request
r = json.load(urllib.request.urlopen('http://127.0.0.1:' + sys.argv[1] + '/printer/objects/query?print_stats&mcu', timeout=5))['result']['status']
print(r['print_stats']['state'], r.get('mcu', {}).get('mcu_constants', {}).get('MCU', '?'))
P
)"
[ -n "$state" ] || [ -n "$force" ] || stop "Can't reach the printer to check that nothing is printing. Start Klipper and try again, or add --force."
case "$state" in printing|paused) stop "A print is running. Run this again when it has finished.";; esac
if [ -n "$mcu" ] && [ "$mcu" != "?" ] && [ "$mcu" != "stm32f103xe" ] && [ -z "$force" ]; then
    stop "This printer's mainboard uses a $mcu. Blueprint is made for the Creality 4.2.2 and 4.2.7 boards with an STM32F103. Nothing was changed."
fi
echo "1/6 System packages"
# Only what is missing, so this never pulls in waiting system updates
need=; python3 -c 'import PIL' 2>/dev/null || need="python3-pil"; command -v cc >/dev/null || need="$need gcc libc6-dev"
[ -z "$need" ] || sudo apt-get install -y -q --no-upgrade $need >/dev/null
echo "2/6 Drawing engine"; python3 -c "import sys; sys.path.insert(0,'$dir'); from blueprint.part import _load; _load()"
echo "3/6 Klipper add-on"; ln -sfn "$dir/klippy/blueprint_lcd.py" "$k/klippy/extras/blueprint_lcd.py"
grep -qx 'klippy/extras/blueprint_lcd.py' "$k/.git/info/exclude" 2>/dev/null || echo 'klippy/extras/blueprint_lcd.py' >> "$k/.git/info/exclude"
if [ ! -f "$conf/blueprint.conf" ]; then
    cp "$dir/install/blueprint.conf" "$conf/blueprint.conf"
    [ "$data" = "$HOME/printer_data" ] || printf 'klipper: %s\n' "$data/comms/klippy.sock" >> "$conf/blueprint.conf"
    [ "$port" = 7125 ] || printf 'moonraker: http://127.0.0.1:%s\n' "$port" >> "$conf/blueprint.conf"
fi
if ! grep -q '^\[blueprint_lcd\]' "$conf/printer.cfg"; then
    cp "$conf/printer.cfg" "$conf/printer-before-blueprint.cfg"
    { printf '# Screen relay, added by Blueprint\n[blueprint_lcd]\n\n'; cat "$conf/printer-before-blueprint.cfg"; } > "$conf/printer.cfg.new"
    mv "$conf/printer.cfg.new" "$conf/printer.cfg"; echo "     Backup: printer-before-blueprint.cfg"
fi
echo "4/6 Service"; sed "s|@USER@|$USER|; s|@DIR@|$dir|; s|@CONF@|$conf/blueprint.conf|" "$dir/install/blueprint.service" | sudo tee /etc/systemd/system/blueprint.service >/dev/null
a=$data/moonraker.asvc; [ ! -f "$a" ] || grep -qx blueprint "$a" || printf '\nblueprint\n' >> "$a"
sudo systemctl daemon-reload; sudo systemctl enable -q blueprint
echo "5/6 Updates"; m=$conf/moonraker.conf; url=$(git -C "$dir" remote get-url origin 2>/dev/null || true)
if [ -n "$url" ] && [ -f "$m" ] && ! grep -q '^\[update_manager blueprint\]' "$m"; then
    cp "$m" "$conf/moonraker-before-blueprint.conf"
    printf '\n# Updates for the screen, added by Blueprint\n[update_manager blueprint]\ntype: git_repo\npath: %s\norigin: %s\nprimary_branch: main\nmanaged_services: blueprint klipper\n' "$dir" "$url" >> "$m"; echo "     Backup: moonraker-before-blueprint.conf"
fi
echo "6/6 Done. Nothing was restarted."; echo
echo "What your printer offers the screen:"; (cd "$dir" && python3 -m blueprint -c "$conf/blueprint.conf" --check) || true; echo
echo "Next: flash the mainboard and the screen (README, steps 3 and 4)."
echo "Then: sudo systemctl restart moonraker klipper blueprint"
