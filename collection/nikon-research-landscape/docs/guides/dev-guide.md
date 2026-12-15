# Z50 (C2.60): developer reference — the entry point

[Русская версия](dev-guide.ru.md)

Date: 2026-11-14. This file maps what lives where and lists the main conclusions. Topic details are in the project's `docs/` (see [../local-mirror-map.md](../local-mirror-map.md)).

Evidence classes used in all project documents: **[CAM]** seen on camera; **[QEMU]** executed in QEMU on the real kernel; **[UNI]** executed in Unicorn; **[STATIC]** derived from firmware bytes; **[CALC]** calculation; **[HYP]** hypothesis.
Any claim without [CAM] has not been verified on the camera.

The `docs/` documents are summaries of already recorded project material. No new camera experiments were run for them.

## 1. Topic documents

| Document | About |
|---|---|
| [Hardware limits — z50-cpu-perf](https://github.com/n510z/z50-cpu-perf/blob/main/README.md) | the chip, processors, memory map, blocks, the encoder limit, "possible / impossible" verdicts |
| [Open gate — z50-open-gate](../../../../README.md) | the recording pipeline, build history, three limits, paths to higher resolution |
| [LUT — lut-hooks in z50-open-gate](../../../../docs/lut-hooks.md) | four paths to custom LUTs and the work order |
| [USB — usb-debugging in z50-firmware-re](https://github.com/n510z/z50-firmware-re/blob/main/docs/usb-debugging.md) | USB limitations, stock operations, the service channel, the debugger |
| [ARM926 — arm926-bt-lab (this repository)](arm926-bt-lab.md) | the second processor: IPCU, commands, events, custom code, gamepad state |
| 06-EXTERNAL-SOURCES (document not included) | what the M10V sources, T-Kernel, related-camera mods and Socionext documents give |
| 07-APPS-AND-FIRMWARE-DEV (document not included) | NKA apps, firmware editing, checks, traps |
| [HWPROBE and Linux — z50-linux](https://github.com/n510z/z50-linux/blob/main/README.md) | the HWPROBE hardware probe (cores, clock, RAM, caches), the firmware memory map, the Linux assessment |
| 11-LUT-LOG-PLUGINS (document not included) | LUT in video, Log, 10-bit / 4:2:2, a computed-module framework, the card-autoload architecture |

## 2. Main conclusions

| Question | Answer |
|---|---|
| What chip | Nikon custom: 2× Cortex-A7 + ARM926, H.264 only. Not SC2000/M10V |
| Encoder limit | level 5.1: 983,040 macroblocks/s, 36,864 per frame [CALC] |
| Open gate now | 3216×2160, 99.1 % × 99.96 % of the matrix, square pixels [CAM] |
| The real open-gate limit | by encoder ≈3744×2496 at 24/25p; in practice no build above 2160 rows worked: ISP buffers hold it back |
| LUT | 1D — via the stock Picture Control right now; in video — by swapping ISP tables (not done); 3D for photos — a port from the Z30 |
| USB | device only; the debugger reads RAM and registers in video mode |
| ARM926 | driven by 115 `CAM_*` commands and sockets via IPCU; custom code goes into the zero area of RAM |
| M10V sources | a reference for the kernel and block layout; cannot be built or run on the Z50 |
| Custom programs | working: a file `A:\SNAKE.NKA`, an Apps row in the video-mode menu |
| Gamepad | found, link exists, pairing does not complete; S151 awaits a camera check |

## 3. Where things live

### 3.1 Workspace folders (outside the repository collection)

| Folder | What it is | Start reading |
|---|---|---|
| `emulator` | the QEMU Z50 emulator, S40–S144 firmware builders, the USB debugger, the NKA platform up to S145 | `AGENTS.md`, [`docs/research/APPS-PLATFORM-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/research/APPS-PLATFORM-RU.md), `docs/research/S1xx-RU.md` |
| `firewere` | firmware reconstruction into sources, kernel references | `docs/AI-NAVIGATION-RU.md`, `docs/TKERNEL2-MANUAL-RU.md`, `docs/ARM926-RU.md` |
| `mv10` | the chip, external sources, Bluetooth, the NES-with-gamepad builds S146–S151 | this file |
| `zf-research`, `z50-work` | early research | [`zf-research/STAGE4-BUFFERS-HEVC-LIMITS-RU.md`](../../../workspace-archive/zf-research/STAGE4-BUFFERS-HEVC-LIMITS-RU.md) |

### 3.2 `mv10`

| Path | Contents |
|---|---|
| [`docs/`](../) | the topic reference (the table above) |
| [`REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) | chip evidence, SYSCONF, boot code, cross-check against the M10V SDK ([EN](report-expeed6-hardware.md)) |
| [`GUIDE-NEW-FINDINGS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/GUIDE-NEW-FINDINGS-RU.md) | OpenVG, LUT, the encoder limit, Linux, tricks from other repos ([EN](guide-new-findings.md)) |
| [`ARM926-BT-LAB-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/ARM926-BT-LAB-RU.md) | the ARM926 bench, Bluetooth commands and events, stack bring-up ([EN](arm926-bt-lab.md)) |
| [`GAMEPAD-8BITDO-PRO2-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/GAMEPAD-8BITDO-PRO2-RU.md) | the gamepad plan and stack dissection ([EN](gamepad-8bitdo-pro2.md)) |
| [`apps/README-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/apps/README-RU.md) | the BTSCAN v2–v7 and NES S145–S151 experiment journal |
| `apps/nes146/nes/` | NES sources; `bt/hidh926.c` — ARM926-side code, `bt/btpad.h` — the main-processor side |
| `apps/build_*.py`, `apps/test_nes15x.py` | builders and benches |
| `apps/out/nesNNN/SNAKE.NKA` | ready card files; the latest is `nes151` |
| [`evidence/`](../external-notes/evidence/) | IRQ tables, ARM926 command maps, boot listings; `camera/` — camera logs; [`scripts/`](../../scripts/) — scripts |
| `notes/` | dissections of other projects: T-Kernel, zhaoo/m10v, Pentax and Theta |
| [`socionext-docs/`](../socionext-docs/) | Socionext PDFs and three surveys |
| `sources/` | 33+ external repo clones (247 by 12-03 — see [../sources-mirror-index.md](../sources-mirror-index.md)) |
| [`tools/`](../../tools/) | small scripts: SYSCONF, xref search, IRQ comparison |

### 3.3 Where to go by task

| Task | Document |
|---|---|
| Write an app | docs/07, then [`emulator/docs/research/APPS-PLATFORM-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/research/APPS-PLATFORM-RU.md) |
| Call a kernel function | [`firewere/docs/TKERNEL2-MANUAL-RU.md`](../../../workspace-archive/firewere-docs/TKERNEL2-MANUAL-RU.md), [`TKERNEL-Z50-SVC-MAP-RU.md`](../../../workspace-archive/firewere-docs/TKERNEL-Z50-SVC-MAP-RU.md) |
| Find a firmware function by purpose | [`firewere/docs/AI-NAVIGATION-RU.md`](../../../workspace-archive/firewere-docs/AI-NAVIGATION-RU.md), the [`emulator/reports/eg-atlas`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/reports/eg-atlas) atlas |
| Edit the video pipeline | docs/02, [`emulator/docs/research/S125-RESEARCH-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/research/S125-RESEARCH-RU.md) |
| Capture values from the live camera | docs/04, [`emulator/tools/z50_usb/INSTRUCTION-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/tools/z50_usb/INSTRUCTION-RU.md) |
| Bluetooth, Wi-Fi, networking | docs/05, [`firewere/docs/ARM926-RU.md`](../../../workspace-archive/firewere-docs/ARM926-RU.md) |
| Port a mod from the Z30 or Z5 | docs/06 §3, `sources/wonder-lantern-z30/docs/` |
| Assess whether a feature is possible at all | docs/01 §8 |

## 4. Open questions

| Question | How to close it |
|---|---|
| Gamepad pairing | the S151 camera journal |
| Open gate above 2160 rows | path A of docs/02 §5 (anamorphic 3840×2160), then the encoder pool |
| Where the ISP keeps color tables; is there a 3D LUT | register tracing in QEMU during Picture Control changes |
| RAM size (2 GB — a hypothesis), GIC lines, free pool memory | HWPROBE 2; the clock (400 MHz) and core count (2) are measured, docs/08 §7 |
| Can apps call OpenVG | a probe in QEMU with a custom EGL context |
| Pinning a task to the second core | an `assprc` probe in QEMU |
| The emergency button entry into the updater | search the bootloader branch |
| The Z50 addresses of HDMAC, XDMAC, EXIU | cross-check against SDK headers |
| Networking from an app via ARM926 sockets | a service-6 probe with Wi-Fi up |

## Provenance

workspace: Z:\proshivka\ (emulator, firewere, mv10); sources mirror: Z:\proshivka\mv10\sources. Document dated 2026-11-14.
