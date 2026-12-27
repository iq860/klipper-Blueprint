# Changelog
## 0.9.6 (27 December 2026)
- The release page now has two ready-made files: the printer's mainboard firmware and the files for the screen.
- Mainboard firmware: when the Pi is off or doesn't answer, "No connection" now appears on the start picture instead of in a plain blue box. You need to flash the mainboard once more to get it. The old firmware keeps working, so you can skip this.

## 0.9.5 (26 December 2026)
- Homing, warming up, height maps, screw checks, probe tests and the start of a paper test now have a Cancel button. The current move ends, the probe goes away, the nozzle lifts clear of the bed, and heaters and height map go back to how they were. The printer doesn't need a restart.
- Emergency stop is still there, as a separate button.

## 0.9.4 (26 December 2026)
- Restart now works after an emergency stop in the middle of homing. Klipper can hang there and ignore every command, so the screen restarts its service instead.

## 0.9.3 (26 December 2026)
- Works with printers set up differently: height maps of any size, round beds, three to eight screws, no probe, no bed heater, no macros.
- Temperature and filament limits come from your own printer.cfg.
- A long idle timeout from a start macro is no longer taken for filament drying.
- System > Setup, and `python3 -m blueprint --check`, list what's on and what to add for the rest.
- Printers without a probe can set the nozzle height with paper.
- The installer accepts other folders for Klipper and its data.

## 0.9.2 (26 December 2026)
- About: the QR code is drawn with plain boxes. The real screen spoiled a small corner of the picture version, so some phones may not have scanned it.

## 0.9.1 (26 December 2026)
- The height line now runs beside the whole part, touches it at both ends and has the height written above it. On wide parts it used to float next to the part.

## 0.9 (26 December 2026)
First public version.
