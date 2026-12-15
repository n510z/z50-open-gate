# EXPEED 6 (Nikon Z50): what the chip really is and what it can do

[Русская версия](report-expeed6-hardware.ru.md)

Date: 11-13.2026. Static analysis and reading only; the camera was not flashed; files outside `mv10` untouched.

Evidence markers: **[STATIC]** — proven by firmware bytes (reproducible with the `evidence/scripts` scripts), **[CAM]** — obtained on camera in earlier project experiments, **[CALC]** — a conclusion or calculation, **[HYP]** — a hypothesis.

## 1. Verdict

**EXPEED 6 is NOT Socionext SC2000 / M10V.** Both docx files ("A study of the Socionext SC2000 processor", "Cameras and Milbeaut SC2000 repositories") are wrong on this point: they transplant GoPro GP1 and Ricoh GR III data onto Nikon.

EXPEED 6 is a separate Nikon-custom die of the same Fujitsu/Socionext Milbeaut "school" (the same IP-block names) but with a different composition:

| | SC2000 / M10V (GoPro GP1, Ricoh GR III) | EXPEED 6 (Z50, Z30, Z6 — verified) |
|---|---|---|
| Main cores | 4× Cortex-A7 | **2× Cortex-A7** [STATIC] |
| Auxiliary core | Cortex-M0 (supervisor, boot) | **ARM926EJ-S** (connectivity, Wi-Fi/BT) [STATIC] |
| OS | T-Kernel on 3 cores + Linux 4.4 on the 4th (AMP) | **only SMP T-Kernel 1.00.01** on 2 cores, no Linux [STATIC] |
| HW video codec | H.264 + HEVC | **H.264 only** (a single `H264` IRQ line, no HEVC block) [STATIC] |
| IRQ numbers | timer 91, HDMAC 124–139, USIO 140–155, PCIe 243 | timers 140–151, HDMAC 110–125, UART 154–159, PCIe 210–214 — **no match** [STATIC] |
| Peripheral addresses | 0x1B…–0x1E… (GIC 0x1D000000, UART 0x1E700000) | 0x2000_0000–0x2Cxx_xxxx, H.264 at 0x2407_0000 [STATIC/CAM] |
| Milbeaut / Socionext / M10V / SC2000 / Linux strings in firmware | present | **none** [STATIC] |

No public identification of the EXPEED 6 die (markings, teardowns, a Socionext part number) was found by web search. The conclusion is based on the firmware.

## 2. Evidence

All checks on the decrypted EG Z50 C2.60 (`zf-research/Z_50_0260/eg1630_026000.bi.payload`, SHA-256 `62c9d9ecd5db187456af72249aeef80b4f5e79e936c836f000d720a8c539efc2`, load base 0x10020000).

1. **The IRQ name table** [STATIC] — [`evidence/irq-name-table-z50-z6-z30.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/irq-name-table-z50-z6-z30.txt). At EG offset ~0x532296 lies a table of 0x20-byte records. The composition is identical in Z50 C2.60, Z6 C3.80 and Z30 C1.20 (Z6/Z30 only add `TM` and `CD`) — all three share one die. Sources: `CA7_CPU0_*`, `CA7_CPU1_*` (only two), `A926_COM_RX/TX`, `A926_DUAL_INPUT_TIMER`, `FASP_XDMAC_0..3`, `IPCU_0..15`, `EXT_INT_0..15`, `SIF_0..7`, `PPC_0..4`, `MIPU_0..1`, `IPU`, `IIP`, `IDMAC_0..1`, `JPEG_CODEC`, `JPEG_ENC`, **`H264`**, `LCD`, `HIF`, `MIF`, `DSI`, `MVD`, `BDEC`, `MPO`, `PSPR`, `RAW`, `RAWRS`, `DAFI`, `SFLT`, `SDI_0..1`, `LLI`, `MXIC`, `GEVG_*`, `HDMI`, `HDMAC1_0..7`, `HDMAC_0..7`, `ADC`, `AUDIO_IF`, `TIMER_0..11`, `UART_0..2`, `SIO_0..10`, `I2C_0..3`, `DSP_0..2`, `SD_0`, `SD_11`, `USB`, `PCIE_*`, `TL4_0..1`, `PMU`.
2. **Core type** [STATIC] — [`evidence/z50-cp15-boot-disasm.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-cp15-boot-disasm.txt). The boot code (0x10020324) reads CBAR and takes the GIC distributor = CBAR+0x1000, CPU interface = CBAR+0x2000. That is the Cortex-A7/A15 layout, not A9/A5 (+0x100 there). The code uses the ARM Generic Timer (CNTFRQ, CNTP_CTL), absent on A5/A9. At 0x1002BCDC ACTLR sets the SMP bit and clears bits 13–14 — on a Cortex-A7 that is the L1PCTL field. Together with the `CA7_CPU0/1` names this gives a Cortex-A7. The firmware never reads MIDR, so the core revision and clock cannot be obtained statically. "Cortex-A15" in the project's QEMU models is a model choice, not the silicon.
3. **Core count** [STATIC] — only CPU0 and CPU1 in the IRQ table; in the T-Kernel SYSCONF `TSysPrNum`/`TKerPrNum` = 2 (per project docs); 745 MPIDR reads in the code ([`evidence/cp15-register-reads.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/cp15-register-reads.txt)).
4. **ARM926** [STATIC] — an ARM926EJ-S code block inside the EG (0x119EC030–0x11C32EF0, see [`firewere/docs/ARM926-RU.md`](../../../workspace-archive/firewere-docs/ARM926-RU.md)), containing the string "SOFTUNE REALOS/ARM … FUJITSU SEMICONDUCTOR LIMITED 1999". That is the Fujitsu RTOS and a direct trace of the chip's origin.
5. **No HEVC** [STATIC] — no IRQ line, no driver, not a single HEVC/H265/VPU string. For comparison, the Z8 (EXPEED 7, [`evidence/irq-name-table-z8-expeed7.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/irq-name-table-z8-expeed7.txt)) has `W521C` (a Chips&Media WAVE521C codec: HEVC+AVC), `HEVC_STL`, `PRORES`, `TENC/TDEC`, `GPU`, `XM6_*`, `YUV_COMP` in the same kind of table. The table format and many names (IPCU, EXT_INT, SIF, PPC, MIPU, IPU, MVD, MPO, RAWRS, SFLT, HDMAC, TL4) are the same: EXPEED 6 and 7 are one line of Nikon-custom chips, and H.265 appeared only in EXPEED 7.
6. **Not SC2000** [STATIC] — compared against `sources/GoPro-Research/GoPro HERO8/linux/sc2000.dts` and `sources/linux-mainline-milbeaut/milbeaut-m10v.dtsi`: different IRQ numbers, different base addresses, a different core composition. The GoPro RTOS has `H265*` tasks, `cevadsp`, ISP blocks named `SEN/SRO/B2B/B2R/R2Y/CNR/LTM/GTM`; Nikon's are named differently (`SIF/PPC/MIPU/IPU/IIP`), with no SC2000 counterparts.

Shared with Milbeaut: 16 HDMAC channels (2×8), XDMAC, IPCU, EXT_INT, PCIe, SD controllers, T-Kernel, REALOS. A relative, not the same chip: SC2000 drivers and addresses do not transfer directly.

**A generation hint** [HYP]: in the Stubby config for the older M-8M (MB86S27) the MXIC block sits at 0x2001_0000 (APB) and 0x2413_0000 (AHB). The Z50 peripherals are also in the 0x20xx_xxxx / 0x24xx_xxxx ranges and there is an `MXIC` block. Apparently the EXPEED 6 address map is inherited from the M-8M line, not M-10V, but with the cores replaced by Cortex-A7. Not verified.

## 3. Physical limits of the chip

### Video encoder
- One hardware block — H.264, registers 0x2407_0000 [CAM]. Stock profile High@5.1, 8-bit 4:2:0; ~167 Mbps achieved on camera [CAM].
- The stock Z50 maxima are 3840×2160@30 and 1920×1080@120. Both give one load: ≈249 Mpix/s (≈972,000 macroblocks/s). The H.264 level 5.1 ceiling is 983,040 MB/s and 36,864 MB per frame. The block appears to be designed exactly for level 5.1 [CALC].
- Consequences [CALC]:
  - **4K 60p — no.** It needs twice what the encoder can do; the sensor mode table has no 4K/60 mode. For 4K60 in the Z6 II/Z7 II Nikon installed two EXPEED 6 chips.
  - **Above 4K — only within 36,864 MB per frame** (≈9.4 Mpix), e.g. 4096×2304. 5K (5120×2880 = 57,600 MB) fails. Matches the S105 experience: 3840×2560 (40,960 MB) crashed the camera [CAM].
  - **Open gate 3:2 — yes, but not the whole sensor.** By encoder the ceiling is ≈3744×2496 (36,504 MB) at ≤26 fps or 3648×2432 at 25 fps — unverified. The ISP blocks earlier: the second resizer width must be 4000, the pool is 3984×2240 [CAM]. 3248×2160 already works [CAM].
- **H.265 — no in hardware.** Software HEVC on two Cortex-A7 would give a fraction of a frame per second in 4K. The Z8/Z9 HEVC driver drives a WAVE521C block absent from EXPEED 6 — nothing to port.
- **10-bit / 4:2:2 into a file** — unproven and unlikely: the record buffers are sized as W×H×1.5 [Д, [`zf-research/STAGE4-BUFFERS-HEVC-LIMITS-RU.md`](../../../workspace-archive/zf-research/STAGE4-BUFFERS-HEVC-LIMITS-RU.md)]. The Z6 (same chip) has 10-bit over HDMI; the Z50 path was not reconstructed [HYP].

### Sensor and ISP
- Full frame 5600×3728; 4K is taken from 5600×3174, 1080p from 5600×1058 [CAM]. The sensor model and interface are unconfirmed ("IMX321" from the documents has no backing).
- Chain: sensor → T1 (horizontal resizer) → T2 → buffer 0x82800000 → IMP0 (screen) / IMP1 (encoder) → H.264 [CAM].

### GoPro-style stabilization
- The chip has geometry blocks (`GEVG_*`, `IIP`) and a stock electronic VR in video — a crop with compensation, not HyperSmooth.
- GoPro's stabilization relies on a body gyro, 4 cores and a DSP. No gyro driver found in the Z50 firmware. A realistic path — logging motion for Gyroflow, if a data source is found [HYP].

### Linux and custom programs
- **Custom code — yes, already works:** hooks appended to the EG execute on camera [CAM].
- **Linux — pointless.** The cores could run it (MMU, GIC, Generic Timer), but there is no loader and not a single driver (sensor, ISP, encoder, screen). GoPro/Ricoh got Linux from their vendors, and even there the camera is not run by Linux — the RTOS does that.

## 4. Cameras on the same chip and what to take from them
The same die (verified across firmwares): **Nikon Z50, Z30, Z6**. Per Nikon, EXPEED 6 is also in the Z7, Z5, Zfc, D780, D6, Z6 II/Z7 II (two chips) — those firmwares were not verified here.

Real donors are mods for the Z30, Z5, Z6, Z7 — not GoPro or Ricoh. The logic transfers with address recomputation; nothing of it was verified on the Z50.

| Source (locally in [`emulator/upstream`](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/upstream-repos.md) or `zf-research`) | What it has | Z50 transfer |
|---|---|---|
| `wonder-lantern-z30` (Z30 C1.20) | `bitrate-slowmo-uncap`: bitrate profiles to 400 Mbps, slow-mo 3→25 min, FAT32 file splitting | Yes — table edits; in code the table is 1080p-only |
| `wonder-lantern-z30` | `module-host`: an SD module loader + a 2-core cache | Yes |
| `wonder-lantern-z30` | `photo-zebra`, `liveview-dual` (histogram + horizon) | Likely; properties need matching |
| `wonder-lantern-z30` | `aspect-profiles` (6-aspect masks), `video-rot`, `mtp-fast`, `wifi-5ghz`, `m900` (900 s shutter) | Likely; masks depend on the screen path |
| `z5mod` (Z5 C1.50) | An SD code loader via MY MENU, shutter sound replacement, RAM logging | Yes, as a sample |
| `z30-qemu`, `z6-qemu`, `z7-qemu` | Emulators | A memory-map reference (models, not silicon) |
| `NikonFirmwarePatch` (Z8, EXPEED 7) | ProRes, H.265 bitrate levels, N-RAW open gate | **No** — needs EXPEED 7 blocks |
| `NikonFirmwarePatch` | Log curves (N-Log, S-Log3, Log3G10) | The idea transfers, the code does not |
| GoPro / Ricoh / Stubby | Linux loaders/utilities for the camera | **No** — another chip, no Linux |

Project-note ideas: ALL-I via GOP = 1 on the same H.264 block; a USB debugger modeled on fpSup; a motion logger for Gyroflow.

Repos mentioned in project documents but not downloaded, same chip: `nightglasses/z7ii-qemu`, `new-Beginner/z62-qemu`, `xtd1145/z6ii-fw-lab`, `ha1vk/wonder-lantern-z50-firmware` (a shutter sound for Z50 C2.60), `tokim25/nikon-z30-research` (a Z30 boot-loop report — a warning).

## 5. What the downloaded SC2000 code gives

Useful:
- **Register layouts of the shared IP blocks** from Linux drivers — usable to identify blocks in the Z50 firmware (the mapping has not been done yet):
  - HDMAC: global DMACR +0x00; a channel = 0x10×(n+1); DMACA +0, DMACB +4, DMACSA +8, DMACDA +0xC.
  - XDMAC: XDACS +0x00; a channel = n×0x30; XDTBC +0x10, XDSSA +0x14, XDDSA +0x18, XDSAC +0x1C, XDDAC +0x20, XDDCC +0x24, XDDES +0x28, XDDPC +0x2C, XDDSD +0x30.
  - Timer: TMCSR +0, TMR +4, TMRLR1 +8, TMRLR2 +0xC; a channel step of 0x10.
  - USIO (UART): SMR 0, SCR 1, ESCR 2, SSR 3, DR 4, BGR 6, FCR 12, FBYTE 14; a port step of 0x10.
- The IDA-loader approach and the `MILBEAUT` container parsing — as methodology.
- Knowledge of IPCU (unit/channel numbers, a pointer table in shared memory) — to recognize A7↔ARM926 mailboxes.

Useless for the Z50:
- `memdump`, `gp1dropper`, `gp1info` — they work via /dev/mem in on-camera Linux.
- `SD.DAT` and `RS_MILBCM0*.bin` — emergency loading via a Cortex-M0 the EXPEED 6 lacks.
- DDR init, SRAM and GIC addresses from Stubby — SC2000-specific.

## 6. What lives in `mv10`

| Path | What it is |
|---|---|
| [`evidence/irq-name-table-z50-z6-z30.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/irq-name-table-z50-z6-z30.txt) | The IRQ name tables of the three cameras |
| [`evidence/irq-name-table-z8-expeed7.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/irq-name-table-z8-expeed7.txt) | The same for the Z8 (EXPEED 7) |
| [`evidence/z50-cp15-boot-disasm.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-cp15-boot-disasm.txt), [`evidence/cp15-register-reads.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/cp15-register-reads.txt) | Boot code and system-register reads |
| `evidence/scripts/` | Reproduction scripts |
| `sources/stubby-1.60.1` | The Socionext bootloader for SC2000/GP1/M8M |
| `sources/GoPro-Research` | GP1 research (DTS, RTOS logs, utilities) |
| `sources/linux-mainline-milbeaut` | M10V Linux drivers (HDMAC, XDMAC, timer, USIO, SDHCI) |
| `sources/fpsup` | Sigma fp, 1.3 GB; at check time only `.git` existed, the clone may be incomplete; the Sigma fp chip was not verified |

The Ricoh sources (a Linux 4.4 kernel for the GR III) were not downloaded: SC2000+Linux code, inapplicable to EXPEED 6.

## 7. What remains open
- Core clock, RAM size, Cortex-A7 revision — not determinable statically; needs on-camera measurement.
- The encoder ceiling (level 5.1) — a calculation; testable by recording 4096×2304 or 3648×2432@25.
- The purpose of `DSP_0..2` and the `GEVG_*` blocks — not dissected.
- The HDMAC/XDMAC/timer register mapping onto the Z50 blocks — not done.
- The address-map kinship with M-8M — a hypothesis.

## 8. Which chip this is and where to look for help (an addendum, 11-13.2026)

### The chip name
- No part number or code name exists in the firmware or public sources. No public Milbeaut is described as "2× Cortex-A7 + ARM926" — a custom die.
- The closest public chip by codec is the **M-8M (MB86S27, 2015)**: its own H.264 with a 4K30 / 1080p120 ceiling, like the Z50. But it has 2× Cortex-A5.
- Two Cortex-A7 cores at Socionext were in the **MB86S73** (a shared platform, not a camera one; per a search snippet, the page did not open). In the GoPro DTS the DMA block is named `socionext,mb86s7x_hdmac` — the HDMAC came from the MB86S7x line.
- The working hypothesis [HYP]: EXPEED 6 = the image processing and address map of the M-8M generation + Cortex-A7 cores + an ARM926 for connectivity.
- `TL4_0..1` in the IRQ table — probably a CEVA TeakLite-4 audio DSP (a guess by name).

### Cameras on the same chip
- Verified across firmwares: Z50, Z30, Z6.
- Per Nikon: Zfc, Z5, Z7, D780, D6, Z6 II and Z7 II (two chips).
- No non-Nikon camera found on this die. A search for unique strings (`CA7_CPU0_COM_RX`, `FASP_XDMAC`, `A926_DUAL_INPUT_TIMER`) gave no hits; some strings were not searched separately.
- Other vendors use other chips: Leica M240 (a Fujitsu FR + REALOS), Fujifilm (its own RTOS), Sigma fp and Panasonic — CPU/RTOS not established.

### GitHub projects for EXPEED 6 cameras (verified in a sub-investigation, pages opened)

| Project | Camera / firmware | What it gives Z50 video work |
|---|---|---|
| `WonderLantern/wonder-lantern-z30` | Z30 C1.20, patch sources | Bitrate, slow-mo, aspect masks, zebra — the closest donor |
| `summershrimp/NikonUnlock` | Z6/Z7 C3.80, Z6 II/Z7 II C1.70, Python | HDMI RAW unlock — the only HDMI-pipeline project on this chip |
| `WonderLantern/wonder-lantern-z5` | Z5 C1.50 | Histogram, zebras, grids, an SD module loader |
| `youyli03/z5mod` | Z5 C1.50, an SDK in C | An SD module loader (local) |
| `ha1vk/wonder-lantern-z50-firmware` | **Z50 C2.60** | A shutter sound only; the only project specifically for the Z50 |
| `WonderLantern/z6-qemu`, `z7-qemu`, `z30-qemu` | Z6/Z7 C3.80, Z30 C1.20 | A RAW → ISP → screen pipeline model; no encoder |
| `new-Beginner/z62-qemu`, `Fly-beep-256/z62_qemu`, `nightglasses/z7ii-qemu` | Z6 II / Z7 II C1.70 | Emulators; no video features |
| `xtd1145/z6ii-fw-lab` | Z6 II C1.70 | 29 patch packages, no video |
| `WonderLantern/WonderLantern-z6`, `tylermcm/WonderLanternZ7` | Z6, Z7 C3.80 | Shutter sound, grids; binaries or overlays only |
| `WonderLantern/nikon-fw-key-tool` | Z5, Z6, Z6II, Z7, Z7II, Z30, Z50, Zfc | Firmware decryption (local) |

What nobody has on EXPEED 6: open gate, sensor readout modes, ISP/resizer registers, H.264 parameters (GOP, ALL-I), 10-bit, a gyro, a USB debugger. On open gate the project (in `emulator`) went further than all public work.

No mods found for Zfc and D780. D6 was not searched.

### Open sources
- **T-Kernel**: the official download at the TRON Forum site (t-engine.org, registration required). SMP T-Kernel sources were published there in 2009; no source confirms the "1.00.01" version string. The best candidate for kernel sources matching the camera.
- **Shared-block drivers** (HDMAC, XDMAC, timer, USIO, SDHCI) from Linux already live in `sources/linux-mainline-milbeaut`.
- Ricoh/GoPro GPL archives — SC2000+Linux code; no public IPCU drivers were found by the sub-investigation; the Ricoh archive contents were not verified.

---

## 9. Matching the `killsmm/m10v_mono` SDK (M10V / SC2000) against the Z50 firmware — 2026-11-13

Source: `sources/m10v_ca7_rtos/` (a `ca7_rtos` subtree dump, 2204 files, 70 MB) and
`sources/m10v_mono/` (only `.git` and part of the files: a full checkout in Windows is impossible due to an
`aux.c` in `linux-4.4.15`). The Z50 image: `emulator/firmware/extracted/z50-eg-stock.bin`.
The comparison script: `evidence/scripts/m10v_vs_z50_tokens.py`, the result:
[`evidence/m10v-sdk-vs-z50-common-identifiers.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/m10v-sdk-vs-z50-common-identifiers.txt).

### 9.1 What this repository is
A factory Socionext SDK for the SC2000 ("Copyright 2015 Socionext Inc.", the file
`board/hw_resource/list/SC2000_SDK_HW_Resource_TKernel.xlsm`), adapted for a specific device. Three parts:
`ca7_rtos` (an SMP T-Kernel firmware for the Cortex-A7), `linux-bsp` (Linux 4.4.15, stubby, Yocto) and
`app` (an HDMI UI on Qt, a media server, a web app). The device name and sensor are not stated in the repo.
The same author also has `m10v_multimedia_server`, `m10v_qt_host_controller`, `host_camera_controller`,
`control_usb_cams`, `repo_xmls` — PC and Linux-side programs (network camera control, receiving video from
the RTOS); unrelated to the Z50 firmware. His other repos are not about cameras. (The repo list was compiled
in a sub-investigation (the Haiku model) from GitHub pages; no files inside were opened.)

### 9.2 What matched the Z50 (verified against the image)

| What | SDK | Z50 | Conclusion |
|---|---|---|---|
| Kernel | `etc/sysdepend/std_smp_ca7mpcore`, headers `include/mptk_*.h` — SMP T-Kernel for the Cortex-A7 MPCore | the string `SMP T-Kernel Version 1.00.01` | the same kernel and port |
| SYSCONF table | `config/kernel_cfg.cfg`: TSysPrNum, TKerPrNum, TMaxTskId … TEV_GDI, TEV_FFLock, TRealMemEnd, TSmpcallIpiIrq, TSmpcallIpiLevel, TAbtStkSz … TInitTskPri | the same keys in the same order at `0x10552080`, right before the IRQ name table | the config format is identical; values are its own (in the Z50: 512, 768, 256, `0xFFFFFFFF`, TInitTskPri 250) |
| `T_CTSK` | `mptk_syscall.h`: exinf, tskatr, task, itskpri, stksz, sstksz, stkptr, uatb, lsid, resid, domid, assprc, oname[8] | `smp_ctsk` in [`firewere/docs/TKERNEL2-MANUAL-RU.md`](../../../workspace-archive/firewere-docs/TKERNEL2-MANUAL-RU.md), 0x38 bytes | a field-for-field match |
| SD driver | `fj/file_mng/media_driver/include/sd0_driver_info.h`, `sd1_driver_info.h`: SD0_Card_Init, SD0_Send_Command00/06/11, SD0_Send_ACommand41, SD0_Err_Recovery, SD0_Mount_Retry etc. | the same names as strings at `0x11af5184`–`0x11af53xx` (inside the ARM926 block, next to the SOFTUNE REALOS/ARM string) | the Z50 runs the same Fujitsu/Socionext SD driver, on the ARM926 side |
| FotoNation | `hostfw/ip/ahip`, `DocCommon` | the string "Copyright (c) 2011-2028, FotoNation", built Dec 7 2018 | the same face-detection vendor; version/API not compared |

### 9.3 What did not match
- **Image-block addresses.** In the SDK (`MILB_Header/CheckHeaderLib/Project/CheckHeaderLib.scat`) blocks
  start at `0x28000000`: MXIC0 `0x28000000`, PRO `0x28008000`, IMG `0x28800000`, SDRAMC `0x28820000`,
  IIP `0x28880000`, RAW `0x288A0000`, DISP `0x28900000`, JPG7 `0x298C0000`; peripherals — EXIU `0x1C26F000`,
  IPCU `0x1C251000`, GIC `0x1D001000`, USIO `0x1E700000`. In the Z50 — `0x2006xxxx`, `0x2016xxxx`,
  `0x2038xxxx`, `0x2407xxxx`, GIC `0x2C000000`. Searching eight Z50 addresses across the whole repo gave no
  camera-code hits.
- **`0x20060000`** appears only in `linux-bsp/stubby/src/m8m-regs.h` as the SDI2 memory controller of the
  M-8M chip — a different block, not the Z50 capture.
- **Function names.** The Z50 image is nearly string-less: of 194K SDK identifiers only 295 matched, and
  besides the §9.2 items those are common words. No `Im_*`, `Dd_*`, `FJ_*`, `RB_*`, "Ribery", "MILB" names
  exist in the Z50, so functions cannot be auto-renamed from the SDK.
- **Codec.** In the SDK H.264 is a separate "Ribery" core (`fj/movie/h264/rb`), H.265 is Chips&Media WAVE
  (`fj/movie/h265/WAVE`). The Z50 H.264 block registers (`0x24070c80`, `0x24070e00`) were not compared with
  them; no match established.

### 9.4 What from the SDK will actually help
1. **An English kernel reference with the support-code sources**: `include/mptk_syscall.h` (all structures
   and SMP T-Kernel prototypes), `mptk_dbgspt.h` (the `td_*` debug calls), `target/if_tkernel/` (boot.S,
   vector.S, icrt0.S, excep_ints.c, tkdev_timer.c, porting.c, gnu.lnk) — the boot code and IRQ handlers of
   the same port. Usable to cross-check the Z50 boot code (`0x10020324`) and the types in
   `firewere/firmware/include/tk`.
2. **`config/kernel_cfg.cfg` + `cnvcfg.pl`** — decoding the Z50 SYSCONF table at `0x10552080`: the meaning
   of each limit (task/semaphore counts, stack sizes).
3. **The SD driver**: `sd0_driver_info.h`, `sdio0_reg_def.h`, `mwsdio0.h` — the structure of the debug
   counters and registers for dissecting the SD code in the ARM926 block.
4. **The image-driver layout** (`MILB_API/Project/ImageMacro/src/im_*.c`, `MILB_Header/include/Image/*.h`):
   a different block generation, but the same working style (reset, clock enable, table writes, start,
   IRQ wait). A useful example when dissecting the Z50 register writers; a direct struct overlay unverified.
5. **HDMAC / XDMAC / IPCU / EXIU** (`MILB_Header/include/Arm/_xdmac.h`, `_ipcu.h`, `_exiu.h`,
   `Peri/_hdmac.h`) — register structures of blocks the Z50 has by IRQ name. Their Z50 addresses are not
   found yet, so no cross-check yet.

### 9.5 The Linux conclusion
Linux in this SDK is a second OS next to T-Kernel on a quad-core M10V (`TSysPrNum 4`, `TKerPrNum 2`: two
cores for the RTOS, two for Linux). The Z50 has only two A7 cores and both run T-Kernel; there is no Linux
hardware description and no sensor/encoder drivers for Linux. Booting Linux on the Z50 from this repo does
not work.

---

## 10. Cross-checking the Z50 boot code and SYSCONF against the SDK port — 2026-11-13

Image: `emulator/firmware/extracted/z50-eg-stock.bin`, loaded at `0x10020000`.
SDK: `sources/m10v_ca7_rtos/config/kernel_cfg.cfg`, `target/if_tkernel/{boot.S,icrt0.S,vector.S,tkdev_timer.c,porting.h,gnu.lnk}`.
Disassembler: capstone (ARM/Thumb); full listings — [`evidence/z50-boot-sequence.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-boot-sequence.txt).

### 10.1 The SYSCONF table (Z50 `0x10552080` vs the SDK `kernel_cfg.cfg`)

The Z50 table is text in the same format as `kernel_cfg.cfg` (key, tab, value, a trailing zero). So Nikon
built the kernel with the same `cnvcfg.pl` generator and the same key order.

| Key | Z50 | SDK | Meaning |
|---|---|---|---|
| TSysPrNum / TKerPrNum | **2 / 2** | 4 / 2 | cores in the system / under the T-Kernel. In the Z50 both A7s run T-Kernel, no free core for Linux |
| TMaxTskId | **512** | 300 | max tasks |
| TMaxSemId | **768** | 300 | semaphores |
| TMaxFlgId | **512** | 500 | event flags |
| TMaxMbxId | **256** | 50 | mailboxes |
| TMaxMtxId | **768** | 200 | mutexes |
| TMaxMbfId | **20** | 100 | message buffers |
| TMaxPorId | 50 | 50 | rendezvous |
| TMaxMpfId | **20** | 50 | fixed-block pools |
| TMaxMplId | 20 | 20 | variable-block pools |
| TMaxDomId | 100 | 100 | domains |
| TMaxCycId | **64** | 80 | cyclic handlers |
| TMaxAlmId | **128** | 40 | alarms |
| TMaxResId / TMaxSsyId / TMaxSsyPri | 60 / 50 / 16 | 60 / 50 / 16 | resource groups, subsystems |
| TSysStkSz | **2048** | 16384 | default task system stack, bytes |
| TSVCLimit / TOAPLimit | 3 / 0 | 3 / 0 | protection levels |
| TTimPeriod | 1 | 1 | system timer tick, ms |
| TMaxRegDev / TMaxOpnDev / TMaxReqDev | 32 / 64 / 64 | 32 / 64 / 64 | device-manager limits |
| TDEvtMbfSz | 1024 64 | 1024 64 | the device event buffer |
| TEV_MsgEvt / MsgBrk / GDI / FFLock | 1 / 2 / 3 / 4 | 1 / 2 / 3 / 4 | task event numbers |
| TRealMemEnd | **0xFFFFFFFF** | 0xDFFFFFFF | the top of logical memory |
| TSmpcallIpiIrq / Level | 1 / 0 | 1 / 0 | SGI 1 — the inter-core call |
| TAbtStkSz / TUndStkSz / TIrqStkSz / TFiqStkSz | 64 / 64 / 512 / 128 | the same | exception-mode stacks |
| TMaxExcpHdr | 10 | 10 | exception handlers |
| TInitTskPri | 250 | 250 | the initial task priority |

What follows for mods:
- Free object slots exist, but how many of the 512 tasks and 768 semaphores are already taken cannot be seen
  from the table. Only visible at runtime: `td_lst_tsk` / `td_ref_tsk` in the emulator.
- The default task system stack is only 2 KB. Create your task with an explicit `stksz`, at least 4–8 KB.
- The SGI 1 inter-core IRQ is taken by the kernel; use other SGIs for yours.

### 10.2 Boot code: what matched

| Step | SDK (`boot.S`, `icrt0.S`) | Z50 | Match |
|---|---|---|---|
| Reset vector | `vector_base: b _Reset_Handler` | `0x10020000: b 0x1002bc88` | the same technique |
| MMU/caches off | clearing M, C, I, Z in SCTLR | `0x1002bcc4`: clearing bits 0, 2, 12 (M, C, I) | yes |
| SMP coherence on | `orr ACTLR_SMP` | `0x1002bcdc`: `ACTLR \|= 0x40`, clearing bits 13–14 | yes |
| Page table | `TTBR0 = MMU_PageTable` | `TTBR0 = 0x10030000` | yes, its own table in the image |
| Domain rights | `DACR = 0x55555555` ("All Client") | `DACR = 0x55555555` | verbatim |
| MMU on | setting M, I, C, Z | setting M, C, I; bit A cleared | almost, Z (the branch predictor) not set here |
| Own vector table | `VBAR` | `VBAR = 0x10034140` | yes |
| Core split | `MRC p15,0,r5,c0,c0,5; and r5,#3` | `and r0,#0xf` | yes |
| Per-core stacks | 0x4000 per mode and core | `sp = base − cpuid × 0x4000` for UND, ABT, FIQ, IRQ, SYS, SVC | the same 16 KB step |

Conclusion: the Z50 boot code follows the same SMP T-Kernel CA7MPCore port template as the SDK.

### 10.3 Boot code: what is Nikon's own

1. **The second core waits for a "mailbox".** For `cpuid ≠ 0` the code at `0x1002bf90` spins in `WFE` until
   `0xBABEBABE` appears in `0x04008FFC` (boot SRAM). Then it zeroes the word and jumps to `0x100200ac`.
   In the SDK the second core goes straight to `pre_start_kernel`. The emulator must honor this: core 1
   starts only after `0xBABEBABE` is written to `0x04008FFC`.
2. **A temporary stack in SRAM.** Before DRAM init core 0 uses the stack `0x04008F00`.
3. **Registers written before anything else** (purpose unknown):
   - `0x04264000`: value `0x21`, at `+0x20` writes `0x153B0803`;
   - `0x20016020..0x2001603C`: `0x40000000, 0x80000000, 0x40000000, 0xC0000000, 0x80000000, 0, 0x30000, 0x80000000`;
   - `0x20016D50..0x20016D5C`: `0x40000000, 0x80000000, 0x40000000, 0xC0000000`;
   - `0x20016000 ← 1` and `0x20016D40 ← 1`.
   Looks like base–size pairs of bus-address windows or a memory controller. An assumption, unchecked
   against the SDK.
4. **A hook before the kernel starts (verified).** The code `0x1002be48..0x1002be54` loads the word at
   `0x11D0D600` and, if non-zero, calls it (`blxne r0`). The word sits in the image itself, 0x14 bytes before
   `.data` (`0x11D0D614`), and is `0x00000000` in stock; neighboring words `0x11D0D604..0x11D0D610` are zero
   too. Writing our code address there runs it on core 0 before `.data`/`.bss` setup and before T-Kernel
   starts: MMU and caches are already on, the stack is the temporary SRAM one (`0x04008F00`). This is the
   earliest launch point. Limitations:
   - no OS kernel yet, `tk_*` syscalls unavailable;
   - `.bss` not zeroed;
   - return via `bx lr`.
   Good for installing RAM interceptions before the OS starts, but only after the update-file signing
   question is resolved (see section 7). Test in the emulator first.
5. **`.bss` zeroing is done by a hardware block `0x20070000`.** Looks like DMA fill:
   - function `0x1002c228` receives address `0xC1901A00` and size `0x0108FB6C`, rounded to 16 KB blocks;
   - `0x1002c294` waits for bit 1 ("done") or bit 4 ("error") in `+8`;
   - on error the camera stops in the eternal loop `0x100202b4`.
   The emulator needs a model of this block or a stub that sets bit 1 immediately.
6. **The image memory map** (from the constant pool `0x1002c000..0x1002c02c`):

   | Section | From (in the image) | To | Size |
   |---|---|---|---|
   | `.data` | `0x11D0D614` | `0xC1800000` | `0x101A00` |
   | `.bss` | — | `0xC1901A00` | `0x108FB6C` (via DMA) |
   | a second data section | `0x11E0F040` | `0xC29E0000` | `0xE4C` |
   | a third section | `0x11E0FEC0` | `0xC29E0E80` | `0` |
   | mode stacks | — | `0xC29B8000..0xC29E0000` | 16 KB per core |

   In the SDK (`gnu.lnk`) code is at `0x40008000`, data at `0x40108000`. Nikon's layout is its own.
7. **The kernel timer is the ARM Generic Timer, not the chip's TMR32:**
   - `CNTFRQ = 48,000,000` (the constant `0x2DC6C00` at `0x10020170`);
   - `CNTP_TVAL = 0xBB80 = 48000` ticks, i.e. 1 ms, matching `TTimPeriod 1`;
   - a PPI 29 interrupt (`mov r1,#0x1d` at `0x10020344`).
   In the SDK the tick comes from the TMR32 at `0x1E0000D0` (IRQ 131). The SDK timer driver does not fit
   the Z50.
8. **GIC.** Function `0x100202f4` takes the base from `CBAR` (`mrc p15,4,r1,c15,c0,0`). The distributor is at
   `+0x1000`, the CPU interface at `+0x2000`, 256 lines (`movw r1,#0x100`). In the SDK the address is a
   constant (`GIC_DIST_BASE 0x1D001000`). The same init code, but Nikon takes the address from the CPU.
9. **Console** — UART `0x2C090000` (the constant in the pool `0x10020370`). In the SDK output goes via
   `putc.S` to USIO `0x1E700000`.
10. **Kernel entry** — Thumb code `0x10248c4c`: `blx 0x1002d780` → `bl 0x10053040` → `blx 0x100200ac` (the
    shared core-start loop). The mapping onto the SDK `pre_start_kernel`/`start_kernel` is unverified.

### 10.4 The SDK FIQ handler — a useful idea

In the SDK `vector.S` the FIQ slot is a profiler:
- on the timer IRQ the interrupted instruction address (`lr − 4`) is written to a ring buffer in SDRAM,
  a separate buffer per core;
- IRQ 15 (SGI) is used for L1 cache flushing.

In the Z50 the FIQ vector (`0x1003415c`) is an empty eternal loop, so FIQ is unused. For debugging mods in
the emulator the same can be done: periodically save PC. That yields a map of "where the camera spends time"
without touching T-Kernel.
