# Nikon Z50 Firmware Research — Repository Collection

[Русская версия](README.ru.md)

**[Watch on YouTube in Russian — Nikon Z50 in action — Open Gate, LUTs, apps and Linux](https://youtu.be/uACvmyoeXV8)**

> **[Support the project](https://donatr.ee/zondst/)** · Development took nearly two months. Your support helps me continue researching the Nikon Z50, test new features on the camera and release updates.

**Get started** · [Open Gate](../GUIDE.md) · [LUTs and apps](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.md) · [Linux from SD](https://github.com/n510z/z50-linux/blob/main/GUIDE.md)

## YA firmware · one repository

**[Build YA locally using your own Nikon C2.60 package](https://github.com/n510z/z50-sd-mods/blob/main/YA.md)**

All build inputs except your official Nikon Z 50 C2.60 package are in `z50-sd-mods`. Use Windows with Python 3.12. Place `Z_50_0260.bin` next to [BUILD-YA.cmd](https://github.com/n510z/z50-sd-mods/blob/main/BUILD-YA.cmd) and double-click the script. [Step-by-step instructions](https://github.com/n510z/z50-sd-mods/blob/main/YA.md).

`out-YA/YA-card.zip` contains `EG1630YA.BIN`, 98 MODS files and an empty LOGS folder. Extract its contents to the root of a prepared SD card. Keep just one `EG1630*.BIN` there. The `latest` command is pinned to XZ.

**Experimental build.** YA retries LUT application on early Picture Control entry. [Unicorn tests](https://github.com/n510z/z50-sd-mods/blob/main/experiments/ya-isp/README.md).

> **The project author tested YA on a physical Nikon Z50.** This firmware is still experimental. An update can fail and leave the camera unable to start. If that happens, read the [Z50 SAPP recovery guide](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.md) before attempting recovery. Recovery is not guaranteed.

**[Linux with desktop, 11 files](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2)**

## Building SAPP, Linux and firmware

Run paths starting with [`z50-linux/`](https://github.com/n510z/z50-linux) or [`z50-sd-mods/`](https://github.com/n510z/z50-sd-mods) from `github2`. Open `z50-sd-mods` itself for YA. Use separate output directories.

| Goal | Command or instructions | Scope |
|---|---|---|
| Build your own SAPP application | [ARM example and PC test](https://github.com/n510z/z50-sapp/blob/main/README.md) | The 28-byte teaching example sets R0 to 42 in Unicorn. Keep it on the PC. See [NKA apps](https://github.com/n510z/z50-apps-menu/blob/main/docs/apps-platform.md) for the XZ menu. |
| Prepare Linux 33B.2 + RETRO3 for a blank card | [Linux 33B.2 + RETRO3](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2) | 11 files including desktop and media layers. The original ZIP labelled FULL contains only 9 files. |
| Rebuild RETRO3 on 33B.2 | [Clean checkout instructions](https://github.com/n510z/z50-linux/blob/main/README.md) | Menu, FCEUmm and PicoDrive. Validates 11 files. |
| YA firmware and all MODS files | [Build from one repository](https://github.com/n510z/z50-sd-mods/blob/main/YA.md) | `BUILD-YA.cmd` → `out-YA/YA-card.zip`. [UNI] Early Picture Control entry |
| Build XZ with menus, LUTs and Open Gate | Commands below or [full instructions](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.md) | Patch-based image and card kit. [Source build comparisons](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/REBUILD-REPORT.md). |

[Evidence and reproduction notes](EVIDENCE.md) · [Numerical and log checks](tools/check_evidence.py)

## XZ · field notes and build

**XZ · 16 December 2026**. Two Open Gate recording modes and 17 shared LUTs. [CAM] Earlier XZ JPEG and MOV series. [UNI] Final ZC3 tables and CAL VIDEO V5.

[XZ download](releases/firmware/EG1630XZ/README.md) · [Recording and PLAY](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.md) · [JPEG and MOV measurements](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.md) · [Menu and CAL tests](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.md)

From the github2 root with Python 3.12 and the official C2.60 package at the indicated path. Use a separate output folder.

```powershell
py -3.12 -B z50-sd-mods\tools\z50fw\z50fw.py latest --package ..\z50-work\Z_50_0260.bin -o C:\tmp\Z50-XZ
py -3.12 -B z50-sd-mods\tools\z50fw\check_xz.py C:\tmp\Z50-XZ\XZ-card.zip
```

Reverse engineering, a Linux port, emulation and open-gate research for the **Nikon Z50** (EXPEED 6 = Socionext Milbeaut M-10V, two Cortex-A7 cores, stock firmware C 2.60 based on T-Kernel). The collection covers 12 topics in 10 repositories. Ghidra indexes live in z50-firmware-re. The overview and research catalogue live in z50-open-gate.

> ⚠️ **Safety.** Flashing modified modules and writing to the memory of a running camera can render the camera inoperable. Some operations have already killed cameras: a live write to the video-mode table killed a Z5 (another project), a write to the power registers hung our own Z50. Before any experiment read [z50-qemu-emulator/SAFETY.md](https://github.com/n510z/z50-qemu-emulator/blob/main/SAFETY.md) and the [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.md) repository.


## github2 update · 2026-12-16

The collection covers work through December 16. [Findings and open questions](GAPS-AUDIT.md) · [Timeline](TIMELINE.md) · [Release kits](releases/README.md) · [Project snapshots](project-state-2026-12-16) · [Archive](workspace-archive).

`[CAM]` The WV USB test [decoded 663 frames](../docs/dec2026/30-Z50-S238-WV-4096-RU.md) at 4096×2304 25p before the guard stopped recording at 26.52 s. The [948 frames in 37.92 s](../docs/dec2026/32-Z50-OG30-HISTORY-RU.md) for DSC_0059 come from the MOV index without a full decode. XZ omits the 4096 options.

`[CAM]` [SNES with sound](https://github.com/n510z/z50-linux/blob/main/research-2026-12/linux3/docs/31-HANDOFF-Z50-LINUX-AUDIO-CPU-RU.md) ran on v32 with the temporary pcm33 process in RAM. The first v32 audio run exited with `status=4`. The 33B.2 + RETRO3 card includes NES, SNES and Sega. The RETRO3 test in QEMU used a PCM sink and cannot verify the camera speaker.

## Repositories

| Repository | Topic | Contents and status |
|---|---|---|
| [z50-open-gate](../README.md) | **Open Gate and video LUT** | LUTLAB bench, early K1/K1b modules and USB experiments. The [XZ menu](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.md) offers 3840×2560 25p and 3216×2160 30p. [Recording and PLAY history](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.md). |
| [z50-sd-mods](https://github.com/n510z/z50-sd-mods/blob/main/README.md) | SD add-ons and LUTs | **[YA](https://github.com/n510z/z50-sd-mods/blob/main/YA.md)** · early ISP retry. **XZ · 16 December 2026**. Two Open Gate recording modes and 17 shared LUTs. [CAM] Earlier XZ JPEG and MOV series. [UNI] Final ZC3 tables and CAL VIDEO V5. |
| [z50-linux](https://github.com/n510z/z50-linux/blob/main/README.md) | **Linux port** | SD boot, LCD, USB console, Wi-Fi, keys, hardware video and WM8962 audio. [Measurements and logs](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.md) · [33B.2 + RETRO3, desktop and 11 files](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2) |
| [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator/blob/main/README.md) | **Camera emulator** | The November S167 model had menu and recording limitations. The December branch supports MENU, Live View and MOV recording in QEMU. [S239](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s239-evidence/wv-og30-long/verified.json) contains 372 frames at 3216×2160 on a virtual card. This tests the model. |
| [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.md) | **Brick rescue** | Card boot verified on a working Z50. Recovery of a bricked Z50 remains untested. The README includes an educational SAPP build for a PC. |
| [z50-firmware-re](https://github.com/n510z/z50-firmware-re/blob/main/README.md) | **Firmware reverse engineering** | EXPEED 6 container format, XOR masks T1/T2/T3, CRC16 module acceptance, rebuild pipeline, USB debugging (FEE0–FEE7), the T-Kernel OS; evidence tables and live session logs. Confirmed on the camera: bare-module acceptance, the service PTP channel, launching NKA apps; the new Zf/Z5II/Z50II/Z6III/ZR packaging is not decoded |
| [z50-firmware-reconstruction](https://github.com/n510z/z50-firmware-reconstruction/blob/main/README.md) | **EG module reconstruction** | EG contracts reconstructed in C. EG-RECON and EG-RECON-V2 underwent QEMU and Unicorn tests. No byte-identical stock EG rebuild or camera validation is claimed. |
| [z50-ghidra](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/README.md) | **Ghidra** | The [EG index](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/index/README.md) contains 51,615 unique addresses. The [server run](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/docs/server-run.md) decompiled 47,007 of 47,052 functions successfully. The datasets differ. |
| [z50-apps-menu](https://github.com/n510z/z50-apps-menu/blob/main/README.md) | **Menu and apps** | Menu labels and NKA launches from SD were tested on the camera. The [gallery](https://github.com/n510z/z50-apps-menu/blob/main/docs/gallery.md) has 54 illustrations. WO-A1 was bench-tested. |
| [z50-h264-codec](https://github.com/n510z/z50-h264-codec/blob/main/README.md) | **H.264 codec** | Protocol of the hardware encoder and decoder at `0x24070000`: registers, interrupts, NV12M output, path to the display, a QEMU encoder model. The protocols were derived from statics and confirmed by measurements on the live camera (a real 4K30 recording). The 2.1 fps figure comes from the early hardware test on December 6–7. After clock setup, submission-to-ready times in two eight-frame tests correspond to 42.1 fps without display. [Measurements and logs](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.md) |
| [z50-cpu-perf](https://github.com/n510z/z50-cpu-perf/blob/main/README.md) | **CPU and performance** | Cortex-A7, FPU/NEON tests, clocks, SD and UI performance. [Player measurements](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.md) include card reads. |
| [nikon-research-landscape](nikon-research-landscape/README.md) | **Survey of external projects** | Map of the Nikon and Sony firmware-hacking scene, index of the sources mirror — 247 entries (snapshot of 2026-12-03), scan methodology and the SEO-fake filter |

Root files: [TIMELINE.md](TIMELINE.md) — the chronology of the whole project across all topics; [PUBLISHING.md](PUBLISHING.md) — how to publish the collection on GitHub.

## How to read the statuses

Tags in the summaries describe test conditions.

| Tag | Meaning |
|---|---|
| `[CAM]` | confirmed on the physical camera (log, files, photos) |
| `[QEMU]` | QEMU run with modelled devices, including Linux and firmware tests |
| `[UNI]` | executed in Unicorn or on a host stand with stub services |
| `[STATIC]` | derived from image bytes, disassembly or decompiled code — never executed |
| `[HYP]` | hypothesis, unverified |
| `[PLANNED]` | planned, not done |

An emulator result is not a camera result. The firmware modules K1/K1b, the WO-A1 image and the research images EG-RECON/EG-RECON-V2 were executed on stands only (QEMU/Unicorn) and were never flashed onto a camera.

## Main results

- Open Gate 3840×2560 3:2 @ 23.976/25p on a stock Z50 — by live RAM edits over USB.
- A Linux kernel boots on the camera from the card: LCD, USB console, Wi-Fi, gamepad, keys.
- Under Linux on the camera, z50play4k presented 117 frames from a 4K MOV in 5.488 s (21.3 fps) in a short test and 404 in 22.795 s (17.7 fps) in a full pass of the same file. [Measurements and logs](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.md)
- The X desktop on the camera and the researched ways to speed it up: five causes of slowness, the map of SoC accelerators (GEVG, display controller, decoder), 28 boot levers.
- Study of the stock menu engine and launching apps (`*.NKA`) from the SD card.
- A pipeline for unpacking and rebuilding the EXPEED 6 container; decompiling the firmware with Ghidra with a function index.
- A readable reconstruction of the EG module in C from verified contracts; the EG-RECON images are built from the sources and pass self-tests in QEMU (never flashed).

## Conventions

- Main guides use `name.ru.md` and `name.md`. Some logs and archival reports are available in one language.
- Building requires your own Nikon C2.60 package. Modified images in `releases/firmware` contain Nikon code.
- External projects we relied on are credited in each repository and in [nikon-research-landscape](nikon-research-landscape/README.md).
- Check LICENSE or COPYING in the relevant project and the terms for third-party components and images separately.

## Provenance

workspace: `Z:\proshivka\` (research workspace, October–December 2026).

## Guides

Where to start and which guide covers what — **[DOCS-MAP.md](DOCS-MAP.md)**: installing firmware and LUTs, building firmware
(`z50fw.py`), Open Gate, Linux, the emulator; per-repository document catalogues by topic (Russian and English).

Continuing the work (new builds, where research goes, checks) — [AGENT-HANDOFF.md](AGENT-HANDOFF.md).
