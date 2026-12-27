<p align="center"><img src="docs/images/cover.png" alt="Blueprint for Klipper: your Ender 3 V2's original screen, back at work"></p>
<p align="center"><b>Use your Ender 3 V2's original screen with Klipper, on its original cable.</b><br>It draws your part as it prints.</p>
<p align="center">
<img src="docs/images/building.gif" width="265" alt="A part building up layer by layer on the screen">
<img src="docs/images/interface.gif" width="265" alt="A walk through the menus: files, live tuning, filament, bed levelling, height map and sleep">
<img src="docs/images/start.png" width="265" alt="The start-up screen">
</p>

When you move an Ender 3 V2 to Klipper, its 4.3" colour screen stops working. I wanted mine back, and I wanted it to look good. Blueprint turns it into a full Klipper interface drawn like an engineering blueprint: navy paper, fine white lines, and your part building up in yellow as it prints. The screen stays plugged into the mainboard where Creality put it. You don't need to rewire anything, add a board or use any of the Pi's pins.

<p align="center"><img src="docs/images/real.jpg" width="380" alt="Two photos of the real screen on my Ender 3 V2: the file list and the height map"><br><sub>The real screen on my printer</sub></p>

> **Beta.** So far this has only run on my own printer: an Ender 3 V2 with a 4.2.2 board (STM32F103), a DWIN screen, a BLTouch-style probe and a Raspberry Pi 3B. If you try it, stay near the printer at first and [tell me how it went](https://github.com/iq860/klipper-blueprint/issues).

## What you get
- While it prints, the screen draws the part from your G-code in the order it's printed, with an outline of what's still to come. It works with any slicer, and tall, wide and flat parts each have their own layout.
- You can change speed, flow, fan, temperatures, nozzle height, pressure advance and retraction during a print.
- Load, unload or push filament, or dry it on the bed with a countdown.
- The screw check tells you which screw to turn, which way, and how far in minutes on a clock face. There's also a 3D height map, a paper test and a probe test.
- Started one by mistake? Cancel ends homing, warming up or probing after the current move, lifts the nozzle and puts the heaters back. No emergency stop, no restart.
- On long prints it can sleep and show only a few dimmed numbers. When the printer is idle, the backlight goes off completely.
- Errors are explained in plain words, and it reconnects by itself after you switch the printer off and on.
- Updates show up in Mainsail or Fluidd with everything else, or you can install them from the screen.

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

### If your printer isn't set up like mine
Blueprint reads your `printer.cfg` and adjusts to it:
- Height maps can have any number of points, on square or round beds, and the screw check works with three to eight screws.
- Temperature limits come from your own `max_temp` settings.
- You don't need a probe, screw positions, firmware retraction or my macros. The screen leaves out what you don't have. Without a probe, you can still set the nozzle height with paper and your Z endstop.
- If one of your macros has the same name as one of mine, yours still runs the way you wrote it.

You need Klipper's `[virtual_sdcard]` and `[pause_resume]`, which `mainsail.cfg` and `fluidd.cfg` already include. **System > Setup** on the screen lists what's working and tells you what to add for the rest. To see that list before you install, download the project as shown in the next section and run:

    python3 -m blueprint --check YOUR-PRINTER-IP

I tested these setups on simulated printers. The only real one I've tried is mine, so if something doesn't fit yours, [open an issue](https://github.com/iq860/klipper-blueprint/issues) and include that list.

## Try it in your browser first
This connects to your printer and shows the interface in your browser. It only reads from the printer and changes nothing on it:

    git clone https://github.com/iq860/klipper-blueprint && cd klipper-blueprint
    pip3 install pillow
    python3 -m blueprint --preview YOUR-PRINTER-IP

Open http://127.0.0.1:8272. Arrow keys turn the knob, Enter presses, Esc goes back. Needs Python 3.9 and a C compiler (Mac: `xcode-select --install`).

## Install
**Never during a print.** Allow about half an hour.

### 1. Check your screen
Open the back and compare the label with the table above. Do this first: the files are only for DWIN screens, and flashing them onto another make is the one mistake you can't undo from the Pi.

### 2. Install on the Pi

    cd ~ && git clone https://github.com/iq860/klipper-blueprint
    ~/klipper-blueprint/install/install.sh

The script backs up `printer.cfg` and `moonraker.conf`, then adds a few lines to each. It doesn't restart anything. If Klipper or its data isn't in the usual folder, run it like this: `KLIPPER=~/my-klipper PRINTER_DATA=~/printer_1_data ~/klipper-blueprint/install/install.sh`

### 3. Flash the mainboard, once
The mainboard needs normal Klipper firmware plus a small relay for the screen. Get it one of two ways:

- **Ready-made:** download `1_PRINTER_mainboard` from the [latest release](https://github.com/iq860/klipper-blueprint/releases/latest). It's built for a 4.2.2 board and Klipper v0.14.0-17-g9ef7a5b0.
- **Built on the Pi from your own Klipper version**, which is the better choice if yours is different:

  ```
  ~/klipper-blueprint/firmware/build.sh ~/klipper
  ```

  It saves the result as `firmware/blueprint-lcd-v1.bin`.

Both use the usual 4.2.2 settings: STM32F103, 28 KiB bootloader, USART1, 250000 baud. If yours differ, change `firmware/klipper.config` and build your own.

1. Copy the `.bin` to an empty FAT32 card, under a **name the board hasn't seen before**.
2. Printer off, card in the **printer's** slot, printer on, wait 30 seconds.
3. Run `sudo systemctl restart moonraker klipper`, then `FIRMWARE_RESTART` in Mainsail.

> The Pi's USB cable keeps the board powered even with the printer switched off, so it may not restart by itself. `FIRMWARE_RESTART` makes it read the card.

### 4. Flash the screen, once
1. Format the card as FAT32 with 4 KB clusters (partition of 8 GB or less) and copy the `DWIN_SET` folder onto it. It's in `2_SCREEN_files` from the [latest release](https://github.com/iq860/klipper-blueprint/releases/latest), and in this project under `screen-pack`.
2. Printer off, **unplug it from the wall and unplug the Pi's USB cable**.
3. Open the screen, put the card in the slot on **its** board, connect the cable.
4. Power on. The screen turns blue, then orange when it is finished. Power off, card out.
5. Reconnect everything and run `sudo systemctl restart blueprint`.

You shouldn't need to open the screen again. Later updates go over the cable, including the start picture.

## Using it
**Turn** to move, **press** to choose, **hold** to go back. When you change a value, press to keep it or hold to undo it. If the screen is asleep, the first touch only wakes it.

Settings are in `blueprint.conf`, next to `printer.cfg`. Set `load_mm` to your filament path before using Load: about 450 for the stock tube, much less for direct drive. For drying, a purge line and a pre-warmed screw check, include [`install/blueprint-macros.cfg`](install/blueprint-macros.cfg).

## If something goes wrong
| You see | Do |
|---|---|
| "Waiting for the Pi" for more than 2 minutes | `systemctl status blueprint`, and check that Klipper says ready |
| Klipper log: "no screen relay" | Step 3 hasn't worked yet. Printing works as normal |
| Strange symbols or missing large numbers | Step 4 hasn't worked yet. Until then set `custom_font: False` |
| Cancelling takes a while | Cancel waits for the current move to end. Homing from high up can take a while. Emergency stop is always there if you can't wait |
| Klipper ignores Restart in Mainsail after an emergency stop | Press Restart on the screen, or restart the Klipper service from Mainsail's power menu |
| The knob goes the wrong way | System > Screen > Knob |
| "Timer too close" | Please open an issue with your `klippy.log`. Check the Pi's power supply too |

**Remove it:** run `install/uninstall.sh`, then flash your own Klipper firmware again. Creality's screen files are in [Marlin's configurations](https://github.com/MarlinFirmware/Configurations).

## How it works

<p align="center"><img src="docs/images/how-it-works.png" alt="The screen and its knob connect through the original cable to the mainboard, where the relay passes everything on. A USB cable connects the mainboard to the Raspberry Pi, where Klipper, with the add-on, talks to Blueprint. Drawings go to the screen, knob turns come back."></p>

- **The relay** (`firmware/blueprint_lcd.c`) passes bytes to the screen and knob turns back. It doesn't know what's being drawn, so I can change the interface without you flashing the board again.
- **The add-on** (`klippy/blueprint_lcd.py`) sends at background priority, so heaters, motors and probe always go first. It leaves most of the link free while printing.
- **The program** (`blueprint/`) is separate from Klipper, so if it stops, your print carries on. It sends only what changed: 25 bytes for a temperature, typically 3 to 10 KB for a layer.
- **The part view** (`native/partview.c`) reads the G-code once and paints it line by line.

## Similar projects
- [klipper-dwin-ui](https://github.com/andersevenrud/klipper-dwin-ui) and [Petrel](https://github.com/sezgynus/Petrel) also bring this screen to Klipper. They wire it to the Pi or a small extra board, so you don't have to flash the mainboard for the screen. Petrel has started to support DACAI screens too, so try it if you have one.
- Choose Blueprint if you want to leave the screen on its original cable and watch your part being drawn.

## Developing
    python3 tests/make_gcode.py     # small test parts
    python3 tests/tour.py           # walks every page with the knob, compares every update with a full redraw
    python3 tests/bare.py           # other people's printers: no probe, other maps, screws, limits and macros
    tests/firmware.sh               # the relay on a pretend board

The program draws on a virtual screen that reads the exact bytes the real one gets. Pull requests are welcome. Support for DACAI and TJC screens or other boards would help most.

## Thanks
This builds on [klipper-dwin-ui](https://github.com/andersevenrud/klipper-dwin-ui) (font and icon file layout), [Petrel](https://github.com/sezgynus/Petrel) (hardware notes on the T5UIC1), [E4ST2W3ST and jpcurti](https://github.com/jpcurti/ender3-v3-se-klipper-with-display) (who proved a screen can work through the mainboard), Marlin (the command set), Klipper and Moonraker. Font: IBM Plex Mono, SIL Open Font License.

## Support
Blueprint is free. If it's useful to you, you can support it with [PayPal](https://paypal.me/hossamr88). A star on GitHub or a report from your printer helps just as much.

<p align="center"><img src="docs/images/icon.png" width="112" alt="The Blueprint icon: a letter B being printed"><br>Developed by <a href="https://github.com/iq860">iQ860</a> · <a href="LICENSE">GPLv3</a><br><sub>Not affiliated with Creality, Klipper or DWIN. You use it at your own risk.</sub></p>
