<h1 align="center">Blueprint for Klipper</h1>
<p align="center"><b>Your Ender 3 V2's own screen, back to life. On its original cable.</b><br>And it draws your part as it prints.</p>
<p align="center">
<img src="docs/images/building.gif" width="265" alt="A part building up layer by layer on the screen">
<img src="docs/images/interface.gif" width="265" alt="A walk through the menus: files, live tuning, filament, bed levelling, height map and sleep">
<img src="docs/images/start.png" width="265" alt="The start-up screen">
</p>

When you move an Ender 3 V2 to Klipper, its 4.3" colour screen goes dark. Blueprint turns it into a full Klipper interface: no rewiring, no extra board, no Pi pins. The screen stays plugged into the mainboard, exactly where Creality put it.

![Photos of the real screen during a print, asleep, and at the menu](docs/images/real.jpg)

> **Beta.** This runs on one real printer so far: an Ender 3 V2 with a 4.2.2 board (STM32F103), a DWIN screen, a BLTouch-style probe and a Raspberry Pi 3B. If you try it, stay near the printer at first, and please [tell me how it went](https://github.com/iq860/klipper-blueprint/issues).

## What you get
- **The part, building up.** Drawn from your G-code, in the order it is printed, with the outline of what is still to come. Tall, wide and flat parts each get their own layout. Any slicer.
- **Live tuning:** speed, flow, fan, temperatures, nozzle height, pressure advance, retraction.
- **Filament:** load, unload, push, dry it on the bed with a countdown.
- **Bed levelling you can read:** which screw, which way, how many minutes of a turn. Height map in 3D, paper test, probe test.
- **Sleep mode** for long prints: dimmed numbers only. When the printer is idle the backlight goes off completely.
- **Plain words when something fails,** and it reconnects by itself after you switch the printer off and on.
- **Updates** in Mainsail or Fluidd's normal list, or from the screen itself.

| | |
|---|---|
| ![](docs/images/print.png) | ![](docs/images/control.png) |
| ![](docs/images/level.png) | ![](docs/images/system.png) |

## Will it work on mine?
| You need | Details |
|---|---|
| **Printer** | Ender 3 V2 with its stock colour screen and knob |
| **Mainboard** | Creality **4.2.2** (tested) or **4.2.7** (same connector, not tested), with an **STM32F103** chip. Boards with a GD32 or STM32F401 are not supported |
| **Screen** | The **DWIN** version. Open the back and read the label: it starts with `DWIN`, `DMT` or `DWT`, or shows T5UIC1. **DACAI, TJC and SYNWIT screens use other files. Don't flash this on them** |
| **Klipper** | Already working, with Moonraker, on a Raspberry Pi 3B or better |
| **A microSD card** | 8 GB or smaller works best |

A probe, screw positions and macros are optional. Pages you can't use are left out.

## Look before you touch anything
This shows your real printer on a pretend screen in your browser. It only reads, and changes nothing:

    git clone https://github.com/iq860/klipper-blueprint && cd klipper-blueprint
    pip3 install pillow
    python3 -m blueprint --preview YOUR-PRINTER-IP

Open http://127.0.0.1:8272. Arrow keys turn the knob, Enter presses, Esc goes back. Needs Python 3.9 and a C compiler (Mac: `xcode-select --install`).

## Install
**Never during a print.** Allow about half an hour.

### 1. Check your screen
See the table above. This is the one thing that can't be undone from the keyboard.

### 2. Install on the Pi

    cd ~ && git clone https://github.com/iq860/klipper-blueprint
    ~/klipper-blueprint/install/install.sh

It backs up `printer.cfg` and `moonraker.conf` before adding a few lines, and restarts nothing.

### 3. Flash the mainboard, once
The mainboard needs normal Klipper firmware plus a small relay for the screen. Build it from **your** Klipper version:

    ~/klipper-blueprint/firmware/build.sh ~/klipper

This assumes the usual 4.2.2 settings: STM32F103, 28 KiB bootloader, USART1, 250000 baud. If yours differ, change `firmware/klipper.config` first. No compiler on the Pi? `firmware/blueprint-lcd-v1.bin` is ready made for Klipper v0.14.0-17-g9ef7a5b0.

1. Copy the `.bin` to an empty FAT32 card, under a **name the board hasn't seen before**.
2. Printer off, card in the **printer's** slot, printer on, wait 30 seconds.
3. Run `sudo systemctl restart moonraker klipper`, then `FIRMWARE_RESTART` in Mainsail.

> **Good to know:** the Pi's USB cable keeps the board powered even with the printer switched off, so it may not restart by itself. `FIRMWARE_RESTART` makes it read the card.

### 4. Flash the screen, once
1. Format the card as FAT32 with 4 KB clusters (partition of 8 GB or less) and copy the folder `screen-pack/DWIN_SET` onto it.
2. Printer off, **unplug it from the wall and unplug the Pi's USB cable**.
3. Open the screen, put the card in the slot on **its** board, connect the cable.
4. Power on. The screen turns blue, then orange when it is finished. Power off, card out.
5. Reconnect everything and run `sudo systemctl restart blueprint`.

That was the last time you need to open it. Even the start picture is updated over the cable.

## Using it
**Turn** to move, **press** to choose, **hold** to go back. When you change a value, press keeps it and hold undoes it. Asleep, the first touch only wakes the screen.

Settings are in `blueprint.conf`, next to `printer.cfg`. Set `load_mm` to your filament path before using Load: about 450 for the stock tube, much less for direct drive. For drying, a purge line and a pre-warmed screw check, include [`install/blueprint-macros.cfg`](install/blueprint-macros.cfg).

## If something goes wrong
| You see | Do |
|---|---|
| "Waiting for the Pi" for more than 2 minutes | `systemctl status blueprint`, and check that Klipper says ready |
| Klipper log: "no screen relay" | Step 3 hasn't worked yet. Printing works as normal |
| Strange symbols or missing large numbers | Step 4 hasn't worked yet. Until then set `custom_font: False` |
| The knob goes the wrong way | System > Screen > Knob |
| "Timer too close" | Please open an issue with your `klippy.log`. Check the Pi's power supply too |

**Remove it:** run `install/uninstall.sh`, then flash your own Klipper firmware again. Creality's screen files are in [Marlin's configurations](https://github.com/MarlinFirmware/Configurations).

## How it works

    screen <-- original cable --> mainboard <-- USB --> Raspberry Pi
                                  (relay)               Klipper add-on <-> Blueprint

- **The relay** (`firmware/blueprint_lcd.c`) passes bytes to the screen and knob turns back. It knows nothing about pictures, so the interface can change without flashing.
- **The add-on** (`klippy/blueprint_lcd.py`) sends at background priority, so heaters, motors and probe always go first. It leaves most of the link free while printing.
- **The program** (`blueprint/`) runs on its own. If it stops, your print doesn't. Only what changed is sent: a temperature is 25 bytes, a layer is typically 3 to 10 KB.
- **The part view** (`native/partview.c`) reads the G-code once and paints it line by line.

## Developing
    python3 tests/make_gcode.py     # small test parts
    python3 tests/tour.py           # walks every page with the knob, compares every update with a full redraw
    python3 tests/bare.py           # printers without a probe, height map or macros
    tests/firmware.sh               # the relay on a pretend board

The program draws on a virtual screen that reads the exact bytes the real one gets. Ideas and pull requests are welcome, most of all for DACAI and TJC screens and other boards.

## Thanks
Standing on the work of [klipper-dwin-ui](https://github.com/andersevenrud/klipper-dwin-ui) (font and icon file layout), Petrel (hardware notes on the T5UIC1), [E4ST2W3ST and jpcurti](https://github.com/jpcurti/ender3-v3-se-klipper-with-display) (who proved a screen can work through the mainboard), Marlin (the command set), Klipper and Moonraker. Font: IBM Plex Mono, SIL Open Font License.

Developed by [iQ860](https://github.com/iq860). [GPLv3](LICENSE). Not affiliated with Creality, Klipper or DWIN. You use it at your own risk.
