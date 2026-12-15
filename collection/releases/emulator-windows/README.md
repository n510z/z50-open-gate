# Nikon Z50 emulator for Windows x64 (build of 2026-12-15)

> Archive notes. Unpublished build artifacts are identified by filename.

[Русская версия](README-RU.md)

QEMU 10.2.4 with the Z50 model (EXPEED 6 / Milbeaut M-10V), built with MSYS2 mingw64 gcc. Boots real Z50
C2.60 firmware (stock or our modified images), shows the live LCD, takes key presses and writes MOV files to a
virtual SD card.

- `emulator\.build\build\qemu-system-arm.exe` + 8 DLLs (checked against the import table); SHA-256 in `QEMU-SHA256.txt`.
- `emulator\*.py` — all Python code (`live_camera.py`, `boot_z50.py`, `create_sd.py`, labs and tests); [`emulator\qemu\`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/emulator/qemu), [`emulator\models\`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/emulator/models) — Z50 device sources and the overlay generator `prepare_z50.py`.
- Needs Python 3.12 x64 with `numpy`, `Pillow` (and `av` or `ffmpeg` to feed real video).
- Firmware: any `EG1630*.BIN` from [../firmware/](../firmware) or a stock EG extracted from the official `Z_50_0260.bin` (not included).

```powershell
.\run-live-camera.ps1 -Firmware ..\firmware\base-WO-WI-for-emulator\EG1630WO.BIN
.\run-live-camera.ps1 -Firmware ..\firmware\EG1630XM-latest\EG1630XM.BIN -LiveView
```

An emulator result is not a camera result: sensor, ISP pixels, audio and timing are models. License of the
emulator code: GNU GPL v2.0 or later ([`emulator\COPYING`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/COPYING)).
