# Release files of the collection (state 2026-12-16)

> Archive notes. Unpublished build artifacts are identified by filename.

[Русская версия](README.ru.md)

**[Build YA locally using your own Nikon C2.60 package](https://github.com/n510z/z50-sd-mods/blob/main/YA.md)**

YA · [Build from one repository](https://github.com/n510z/z50-sd-mods/blob/main/YA.md). Experimental build tested in Unicorn. `latest` produces XZ.

**[Linux with desktop, 11 files](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2)**

This directory holds release assets. [Build XZ](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.md) · [Build Linux](https://github.com/n510z/z50-linux/blob/main/README.md) · [SAPP](https://github.com/n510z/z50-sapp/blob/main/README.md).

`[CAM]` [SNES with sound](https://github.com/n510z/z50-linux/blob/main/research-2026-12/linux3/docs/31-HANDOFF-Z50-LINUX-AUDIO-CPU-RU.md) ran on v32 with the temporary pcm33 process in RAM. The first v32 audio run exited with `status=4`. The 33B.2 + RETRO3 card includes NES, SNES and Sega. The RETRO3 test in QEMU used a PCM sink and cannot verify the camera speaker.

> ⚠️ `EG1630*.BIN` images are modified Nikon Z50 C2.60 firmware (they contain Nikon code): for camera owners
> only, at their own risk. The stock Nikon firmware (`Z_50_0260.bin`) is not included — download it from
> Nikon. Game ROMs are not included, except our own test ROM `SCROLL.NES`.

| Folder | Content |
|---|---|
| [33B.2 + RETRO3](https://github.com/n510z/z50-linux/blob/main/README.md) | 33B.2 + RETRO3. The original ZIP has nine files. A clean card also needs DESK3D.SFS and MEDIA3D.SFS. From github2 run [Linux 33B.2 + RETRO3](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2). [SFS](linux/desktop-layers-33B2) |
| linux/base-v32-full-20261215-162602/ | full v32 release (the base of the update chain) |
| linux/updates/ | original incremental packages in order: 33A, 33B (DMA kernel), 33B.2, SEGA, SEGA2, RETRO3, with rollbacks |
| linux/sources/ | SEGA, SEGA2, RETRO3 source archives |
| linux/build-kit-stageB2/ | build kit for [`z50-linux/src-linux4-stageB2`](https://github.com/n510z/z50-linux/tree/main/src-linux4-stageB2) (compiler, Go, package sources, Windows QEMU, embedded Python) |
| [YA](firmware/EG1630YA-candidate/README.md) | Early Picture Control and full MODS kit, Unicorn-tested candidate |
| [XZ](firmware/EG1630XZ/README.md) | Base release. 17 LUTs and two recording modes. [UNI] ZC3 and V5 |
| [XM](firmware/EG1630XM-latest) | Historical folder name. [CAM] USB · DSC_0071 |
| firmware/EG1630XL, XJ, XH-R2, XF, XA, WZ, WW | earlier builds with their card/update ZIPs and READMEs (XF had OG30 cancellation and a PLAY band) |
| firmware/base-WO-WI-for-emulator/ | WO and WI (November) USB-debugger bases used by the emulator |
| luts-and-sd-addons/ | all add-on card files, `.cube` sources, H32/D4P tables, converters |
| emulator-windows/ | Z50 QEMU 10.2.4 build of 2026-12-15 with DLLs, Python code and `run-live-camera.ps1` — see its README-RU.md |
