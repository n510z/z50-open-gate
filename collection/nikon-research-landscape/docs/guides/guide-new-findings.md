# Z50: what the external repositories taught us and what transfers to our firmware

[Русская версия](guide-new-findings.ru.md)

Date: 2026-11-13. Base image: `emulator/firmware/extracted/z50-eg-stock.bin` (C2.60, loaded at `0x10020000`).
Sources — clones in [`mv10/sources/`](../sources-mirror-index.md), project notes — [`mv10/notes/`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/notes), image checks — [`mv10/evidence/`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/evidence).
Classes: **[STATIC]** verified against the bytes of the Z50 image, **[DOC]** from an external repo/document (named),
**[HYP]** an estimate or assumption, not verified. What the project already describes is not repeated here — links only
(`emulator/docs/...`). The documents of this repo ([../landscape-map.md](../landscape-map.md)) continue this line
with the 12-03 findings.

Companion documents:
- [gamepad-8bitdo-pro2.md](gamepad-8bitdo-pro2.md) — the gamepad for the NES emulator (a detailed plan);
- [report-expeed6-hardware.md](report-expeed6-hardware.md) §10 — boot and SYSCONF against the SDK.

---

## 1. New Z50 hardware facts (found in that session)

### 1.1 The 2D graphics core: DMP SMAPH-F, OpenVG 1.1 — [STATIC]
The image contains a complete OpenVG 1.1 and EGL from **Digital Media Professionals** (the strings `SMAPH-F`,
`Digital Media Professionals Inc.`, `1.1`, the `VG_DMP_*`/`EGL_DMP_*` extensions); the interrupt names
`GEVG_GP`, `GEVG_PPF`, `GEVG_PSC` appear in the IRQ table (`0x10552eb6..`). There is no OpenGL ES (0 `gl*`
functions). This is the hardware 2D accelerator that apparently draws the camera UI.

The "name → function" tables (like `eglGetProcAddress`) are dumped:
- [`evidence/z50-openvg-egl-entry-table.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-openvg-egl-entry-table.txt) — 111 `vg*` functions, image `0x11d0e720..0x11d0ea98`
  (in memory after `.data` copy — `0xc180110c`);
- [`evidence/z50-egl-entry-table.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-egl-entry-table.txt) — 49 `egl*` functions, image `0x11d0e300..0x11d0e488`;
- script: `evidence/scripts/dump_vg_egl_table.py`.

Examples (Thumb, bit 0 = 1): `vgDrawImage 0x104e29df`, `vgLookup 0x104e2c93`, `vgLookupSingle 0x104e2cc7`,
`vgColorMatrix 0x104e2bd3`, `vgHardwareQuery 0x104e2cf3`, `vgCreateImageDataYUVsemiplanarDMP 0x104e3331`,
`eglInitialize 0x1051017d`, `eglSwapBuffers 0x10513815`.

What it gives:
- **apps and games**: hardware scaling/rotation (`vgDrawImage` with a matrix), sprites, fonts (`vgDrawGlyph`),
  fills — no CPU cost. E.g. NES 256×240 → 512×480 and the YUV conversion currently done by the CPU;
- **LUT and color**: `vgColorMatrix` (a 4×5 per-channel matrix), `vgLookup`/`vgLookupSingle` (1D 256-entry
  tables per channel), `vgConvolve`, `vgSeparableConvolve`, `vgGaussianBlur`, YUV semiplanar images
  (`vgCreateImageDataYUVsemiplanarDMP`, `vgReadPixelsYUVsemiplanarDMP`). **Not a 3D LUT**, but 1D curves +
  a matrix cover many "color" LUTs and fit playback/processing;
- **unknown**: who owns the EGL context (the camera UI), whether an app task may call OpenVG in parallel,
  which plane the output goes to. First probe — in QEMU, just `vgGetString(VG_RENDERER)`/`vgHardwareQuery`
  from an NKA with the answer written to the card; the emulator likely has no GPU model (check
  `prepare_z50.py` for GEVG addresses) — then a stub first.

### 1.2 Bluetooth/Wi-Fi: BCM43455, the iAnywhere Blue SDK stack — [STATIC]+[DOC]
Details — [gamepad-8bitdo-pro2.md](gamepad-8bitdo-pro2.md). Briefly: a BCM43455 radio (Murata 1MW, BT 4.2,
BR/EDR + LE), HCI over UART, the stack runs on the ARM926 — the iAnywhere Blue SDK (its 2.1.1 headers were
found on GitHub, `sources/adasngle_testmywatch/btstacka/inc`), with L2CAP PSM registration, SDP, RFCOMM/SPP,
SSP, a GATT client/server, SMP. **No HID profile.** A classic HID gamepad (the 8BitDo Pro 2) can only be
connected by our own HID host over L2CAP (PSM 0x11/0x13).

The Wi-Fi block has debug modes `IPERF_SINGLE_UDP`, `IPERF_FILE_INPUT` (`0x11c21580`) — stock Wi-Fi speed
measurement; how to enable them is unknown.

### 1.3 The Z50 has no HEVC/H.265 — [STATIC]+[DOC]
- In the Z50 image: `hvc1`, `hev1`, `hvcC`, `HEVC`, `H265`, `H.265` — **0 hits**; `avc1` 1, `avcC` 3,
  `AH264Driver`, `H264EV1`, `H264DINT` — 1 each. Same for the Z30 [STATIC].
- WonderLantern (`sources/wonder-lantern-z30/docs/hevc-feasibility.md`) on the Z30 C1.20 (the same EXPEED 6)
  executed the real encoder-parameter constructor and the serializer into the `0x24070000+` registers in
  Unicorn: profile 100 (AVC High) is written to `0x24070E30`, the level is computed by the H.264 macroblock
  table; no codec selector, HEVC microcode or HEVC muxer was found [DOC].
- Conclusion: H.265 cannot be enabled by a patch. Replacing `avc1`→`hvc1` yields a falsely labeled file.
  The absence of a HEVC block in silicon is not proven, but there is no access to it either.

### 1.4 The macroblock encoder limit — an estimate [HYP] from data [DOC]
From the same research: the native level function (`0x102E9DE8` on the Z30) returns **983,040 macroblocks/s**
for level 51 (the H.264 Level 5.1 limit). The stock Z50 top modes:

| Mode | Macroblocks/frame | MB/s | Share of 983,040 |
|---|---|---|---|
| 3840×2160 @ 30 | 240×135 = 32,400 | 972,000 | 98.9 % |
| 1920×1080 @ 120 | 120×68 = 8,160 | 979,200 | 99.6 % |
| 1920×1080 @ 60 | 8,160 | 489,600 | 50 % |

Both top modes hit the same ≈1M MB/s value. Strong sign that **the encoder budget ≈ Level 5.1**, not a
coincidence [HYP]. Consequences for mods (estimates, unverified):
- 4K60, 1080p240 — out of reach (needs ~2× the budget);
- open-gate 3:2 at width 3840 (3840×2560 = 38,400 MB): 30p — 1.15M, above the limit;
  **25p — 960,000, 24p — 921,600 — within it**;
- the current open-gate experiments (`emulator/docs/OPEN-GATE-*`): 3328×2160@30 = 208×135×30 = 842,400 —
  within; 3446 by width (216 MB) × 135 × 30 = 874,800 — also. So the blocker is elsewhere (the resizer,
  IMP), not the encoder — matching the project's 3446/b492 conclusions.
- Bitrate is a separate limit (`sources/wonder-lantern-z30/docs/bitrate-slowmo-uncap.md`; not cross-checked
  on the Z50).

### 1.5 Linux: what mainline has and why it does not fit the Z50 — [STATIC]+[DOC]
Mainline Linux has Milbeaut M10V (SC2000) support, files in `sources/linux-mainline-milbeaut/`
[DOC] `milbeaut-m10v.dtsi` — 4× Cortex-A7, GIC `0x1D001000`, UART USIO `0x1E700010`, timer `0x1E000050`,
a 40 MHz Generic Timer, secondary-core bring-up via SRAM `0xF100` (`platsmp.c`); drivers `clk-milbeaut.c`,
`sdhci-milbeaut.c`, `milbeaut-hdmac.c/xdmac.c`, `timer-milbeaut.c`, `milbeaut_usio.c`.

The Z50 address map is different [STATIC: report §10]: the GIC comes from CBAR (0x2C00xxxx), the console UART is
`0x2C090000`, the Generic Timer is 48 MHz, the second core waits for `0xBABEBABE` in `0x04008FFC`. So:
- the stock DTS does not fit, we need our own: GIC and the arch timer use standard drivers (address and
  frequency), the second core needs a custom `smp_operations` (write the entry address + `0xBABEBABE` + `SEV`);
- console driver: the `0x2C090000` UART block is unidentified (USIO or other) — compare registers with
  `milbeaut_usio.c`;
- SD: on the Z50 the SD driver runs on the ARM926 (Fujitsu SD0/SD1, report §9.2); the controller, judging by
  the emulator's SDHCI model, is SDHCI-compatible — `sdhci-milbeaut.c` may fit [HYP];
- screen: only as our own "frame" over the known OSD plane (720×480, YUV 4:2:2) — the standard `simplefb`
  cannot do YUV, a small custom fb driver with conversion is needed [HYP];
- matrix, ISP, encoder, sound — no Linux drivers exist at all.

Conclusion: Linux on the Z50 is possible only **instead of** the camera (load the kernel from the hook
`0x11D0D600` or our own loader and not start T-Kernel), with a console, SD and a picture on screen, without
shooting. A big project with little benefit; the NKA platform ([`emulator/docs/research/APPS-PLATFORM-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/research/APPS-PLATFORM-RU.md))
already works on the camera for games and programs. The first sensible step, if attempted anyway, is to run
the bare hook code in our QEMU printing to UART `0x2C090000` and compare with the USIO registers.

### 1.6 How much CPU do apps get — [DOC]+[HYP]
- The A7 clock in the Z50 is not established (not found in the project or the image). A lower bound from the
  fact that NES S140 runs on camera: 3.73M ARM instructions per frame × 60 = **≈224M instructions/s** of one
  task at priority `0x26` next to the working camera ([`APPS-PLATFORM-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/research/APPS-PLATFORM-RU.md) §7).
- GR III (zhaoo/m10v, a Cortex-A9 by their model): software "film" processing of a full frame 6000×4000 took
  **15–42 s** per shot (`gr3-device-capture-bottleneck-2026-10-18.md`) [DOC]. For the Z50 (20 MP, A7) this is
  the order of a software 3D LUT on photos: **seconds to tens of seconds** [HYP]. For video a **CPU** 3D LUT is
  impossible: 4K30 is 249M pixels/s. But in video color is changed not by the processor but by ISP tables —
  they can be swapped, see section 7.
- **The second core.** SMP T-Kernel lets `T_CTSK.assprc` pin a task to a core
  (`sources/m10v_ca7_rtos/.../include/mptk_syscall.h`). If the NKA loader passes `assprc`, the NES emulator
  could be pinned to the less loaded core [HYP] — check in QEMU with a two-core boot probe (`td_ref_tsk`/counters).
- What is realistic for games [HYP]: NES — yes; Game Boy / Color — cheaper than NES in graphics, comparable in
  CPU; SMS/Game Gear — similar; SNES and GBA — noticeably heavier (CPU and PPU), do not promise without a
  speed test; OpenVG (1.1) output removes scaling from the CPU.

---

## 2. Tricks from other repositories that transfer to the Z50

| Trick | Source | How to apply here |
|---|---|---|
| Verify the expected word before patching and that the target is inside our module | zhaoo/m10v `scripts/build_gr3_guides_hooks.py:24-32` [DOC] | add a check to our EG builders (if missing) |
| Prologue interception: save registers and APSR, run our code, restore, return | `native/gr3/m10v_guides_hooks.S` [DOC] | a template for EG interceptions |
| Where a trampoline cannot be placed — a stub per original instruction | `gr4-gr2-port-evidence.md:43` [DOC] | for short Thumb functions |
| A call wrapper with return-address checks (not to break other callers) | `gr3-file-trace-owner-2026-10-18.md:5` [DOC] | intercepting shared functions (files, SD) |
| An object may be extended only before its creation | `border_recovery_wait_guard-20261027.md:38` [DOC] | when adding fields to camera structures |
| Code in the zero "tail" of the image, tables in zeroed ROM areas, large data from SD | the Ricoh GR IV AF mod [DOC] | same here: NKA from card, patches in the tail |
| Debug without UART: on-screen marks (OSD) as telemetry | Ricoh GR IV [DOC] | we have `z50_text.h` — print step codes |
| An SD journal: two CRC'd pages, an event ring, merging pages by number | GR III debug mode [DOC] | grow `NESLOG.TXT` into a general CRC'd journal |
| Finding a T-Kernel time function by its SVC facade and the `TTimPeriod` string | GR III [DOC] | we already found `tk_get_otm 0x10036174`; the same method for other `tk_*` |
| Safe write "only if the old value matched" | NX500 `pokeif` [DOC] | for RAM edits over USB (S70R) |
| The emergency button entry into the stock updater (GR IV: MENU/DISP + Power) | Ricoh [DOC] | unknown for the Z50 — **an open question**, find the "update mode" branch in the bootloader |
| A one-instruction forced decision in a bootloader (A6000: `r0=0` on "is there an updater?") | sony-a6000-re [DOC] | the same search for the Z50 |
| Do not trust "the frame matched" until the frame buffer is checked for non-zero data; the UI waits for input events | zve10-qemu `QEMU_FRAME_VERDICT` [DOC] | a rule for our emulator (live view, OSD) |

From the Pentax K-1 II and Ricoh Theta S ([`notes/pentax-k1ii-and-theta.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/notes/pentax-k1ii-and-theta.md)): their OS is **SOFTUNE
REALOS/ARM** (Fujitsu) — the same as in the Z50 ARM926 block. Useful for ARM926 work: task tables (`SYS_tskt`,
`Task Name/ID/Priority`), the `Shell>`/`serial_rea_dat` console, the `DEBUG MODE <EN>` debug menu [DOC].

## 3. T-Kernel development without the camera

- **rtk_kernel** (`sources/jr4qpv_rtk_kernel`): T-Kernel 2.02 + T2EX for Raspberry Pi Zero/1/2 (the Pi 2 is
  a Cortex-A7, one core in that port) and RZ/T1; a monitor (T-Monitor), gcc builds, examples [DOC]. A live
  board for debugging app and driver logic on the same core (A7), with a debugger.
- **Differences from the Z50**: the camera runs SMP T-Kernel 1.00.01 (two A7) where `T_CTSK` has extra
  fields `domid`, `assprc`, `oname[8]` (`mptk_syscall.h`); T-Kernel 2.0 does not. Code with basic `tk_*`
  transfers, syscall numbers do not (the Z50 uses its own numbers, e.g. `tk_sus_tsk 0x80180100`).
- **A T-Kernel-style driver**: the Z50 has a device manager (`TMaxRegDev 32`, `TMaxOpnDev 64`, `TMaxReqDev 64`
  in SYSCONF, report §10.1). A driver registers via `tk_def_dev` (a `T_DDEV`:
  open/close/exec/wait/abort/event), apps open it via `tk_opn_dev`. E.g. a "gpad" gamepad driver keeping
  button state, NES reading `tk_srea_dev`. The `tk_def_dev` call number in the Z50 is not found yet — by the
  same numbering rule, verified in QEMU like `tk_sus_tsk`.
- **TRON sources** for reference: `sources/tron-forum_tkernel_2`, `tron-forum_t2ex`,
  `tron-forum_mtkernel_3`, the SDK `sources/m10v_ca7_rtos` (the same SMP T-Kernel CA7MPCore port). The API
  reference — in [`notes/tkernel-api-from-sources.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/notes/tkernel-api-from-sources.md).

## 4. Emulator: what to add per these results

1. A support-free start (report §10.3): the second-core mailbox `0xBABEBABE`@`0x04008FFC`, DMA zeroing of
   `.bss` in `0x20070000` (bit 1 "done"), the Generic Timer 48 MHz/PPI 29, the GIC from CBAR.
2. **The OpenVG GPU (GEVG)**: at least a register/interrupt stub for `GEVG_GP/PPF/PSC` so the camera UI does
   not wait forever; then function-level interception of `vg*` via the [`z50-openvg-egl-entry-table.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-openvg-egl-entry-table.txt)
   table with PC-side rendering (simpler than modeling registers).
3. **The ARM926**: executing the `0xC1000000` block (ARMv5TE) + an IPCU model (`A926_COM_RX/TX`) + an
   HCI-UART model (a script or a bridge to a PC USB adapter). Without it SnapBridge, BT and possibly the
   ARM926 SD layer do not work in the emulator. Plan — [gamepad-8bitdo-pro2.md](gamepad-8bitdo-pro2.md) §3 step 2.
4. A PC profiler by timer (the SDK FIQ idea, report §10.4) — a map of "where the camera spends time".
5. The zve10-qemu rule: every "frame/screen present" check verifies non-zero buffer pixels.

## 5. The "want → have → missing → next step" summary

| Goal | Have | Missing | Next step |
|---|---|---|---|
| Custom programs and games | the NKA platform, NES on camera (S140) | file picker, GPU, the second core | an OpenVG probe in QEMU; an `assprc` probe |
| 8BitDo Pro 2 gamepad | a BR/EDR radio, L2CAP, SSP in the ARM926; Blue SDK constants | an HID host, the ARM926→A7 bridge, ARM926/HCI models in the emulator | [gamepad-8bitdo-pro2.md](gamepad-8bitdo-pro2.md) steps 0–1 |
| Custom video LUTs (live, recording) | the camera itself recomputes ISP tone tables/matrices on Picture Control and D-Lighting changes (§7); the tone table `0x2006b100..0x2006b200` | the writer and table format; whether a 3D LUT exists | §7.3: record in QEMU which registers a style change rewrites |
| Custom LUTs without firmware edits | a custom Picture Control NP3: a 257×BE16 curve ([`emulator-README-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/emulator-README-RU.md)) | — | build an NP3 from a 1D curve of our LUT |
| A 3D LUT on photos after capture | a path via "Retouch" found on the Z30 (WonderLantern, 7 stages, `lut-postprocess-research.md`) | porting Z30 C1.20 addresses → Z50 C2.60; CPU speed (estimate — seconds and more) | match functions via the project's `tools/analyze_match.py` |
| A hardware 1D-LUT/matrix on photos | `vgLookup`, `vgColorMatrix` in OpenVG | GPU access from an app | after the OpenVG probe |
| H.265 | — | no HEVC in the firmware | do not attempt |
| 4K60 / 1080p240 | — | outside the ≈Level 5.1 encoder budget (estimate) | do not attempt |
| Open-gate 3:2 | project research | — | for 3840×2560 use 24/25p (an estimate by the MB budget) |
| Linux | mainline M10V (a different address map) | DTS, UART, SMP, fb for the Z50; no camera drivers | only as a "bare hook code in QEMU" experiment |
| Brick protection | the stock image, `photo_safety_probe.py` | no hardware/button entry into the updater found for the Z50 | search the "update mode" branch in the bootloader |

## 7. LUT in video: how the camera changes the picture on the fly (2026-11-13)

Question: if a software LUT for video is impossible, how do Active D-Lighting, Picture Control and creative
Picture Controls (Dream, Denim, Bleach…) work in video mode? Answer — as in any camera: **the processor does
not touch pixels; once (per setting/scene change) it computes tables and matrices and writes them to the
ISP; the ISP then applies them to every frame in hardware.**

### 7.1 What was found in the Z50 — [STATIC]
- A `PictureControlService.c` (`0x101e6ddc`, 56 functions in `0x101e605e..0x101e77ac`, per the atlas
  [`emulator/reports/eg-atlas`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/reports/eg-atlas)) and `SettingDataService_PictureControl.c`; creative style names (`DREAM`,
  `BLEACH`, `MELANCHOLIC`, `DENIM`, `CHARCOAL`, `GRAPHITE` at `0x103439e8..`, `Camera Dream` etc. at
  `0x119eb5d8..`), the `Creative Picture Control` string (function `0x1047de30`), `D-LIGHTING`, `CLARITY`.
- The service references **style records** at `0x11384c1c..0x1138747c`: records of 0xB0 bytes (`AUTO`,
  `STANDARD` …) and 0x160/0x210/0x1E0 bytes (creative). Inside — **parameters, not ready tables**: name,
  sliders (0x80 — the middle), flags, short value rows (`7e 7e 7e 7f 7f 7f 80 80 80 81 81 81 82 82 82` —
  looks like effect-level steps). So curves and matrices are computed in-camera.
- The capture pipeline has a tone table **`0x2006b100..0x2006b200`** (and a "smooth tone table" at
  `0x2006b1cc`, [`emulator/docs/AGENTS.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/AGENTS.md)), with `0x2006b300..0x2006bdff` blocks written by functions
  `0x100e3cd2..0x100e3d48`, `0x100e42ce..0x100e430c`, `0x10114ea8` (per `mmio_flow.jsonl`).
- The project map marks the `0x2404xxxx` block as "pixel-engine tone tables"
  ([`Z50-RECONSTRUCTION-BLUEPRINT-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/research/Z50-RECONSTRUCTION-BLUEPRINT-RU.md) §3.4).

### 7.2 What the ISP of this generation can do — [DOC] the Socionext SDK
`sources/m10v_ca7_rtos/target/cpu_tkernel/basefw/MILB_API/include/im_iip.h` (the IIP block, SC2000):
- **LUT**: 1D, 6 LUTRAM banks (A–F) of **1024** entries, per-channel depth (`lut_pix_depth[4]`), loaded via
  `Im_IIP_Ctrl_LUT`;
- **CSC**: 4 color-conversion blocks (3×3 matrices + offsets), `IM_IIP_Utility_CSC`;
- elsewhere in the SDK: gamma tables (`gGamma_Tbl`, `T_FJ_IQ_GAMMA_TBL`), a hue table for color NR
  (`T_IM_CNR_HUE_SPEC_TABLE`), display gamma.

**No 3D LUT in this SDK.** In the Z50 (EXPEED 6) the blocks are different (IMP `0x20380000`/`0x203c0000`),
and whether a 3D LUT exists there is unknown; Nikon's creative styles may be composed of per-channel 1D
curves + matrices + hue corrections — which would explain why they work in video.

### 7.3 What follows for custom video LUTs

| Path | What it gives | Complexity |
|---|---|---|
| A custom Picture Control (NP3, a 257-point curve, [`emulator-README-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/emulator-README-RU.md)) | our tone curve in photo and video, stock, no firmware edits | low; a luma curve + sliders |
| Swapping the **computed** tables: intercept the function writing the tone table/LUTRAM and CSC after a setting change, substitute our arrays | per-channel curves (R, G, B separately) + a color matrix in real time, 4K30 with no CPU load | medium: find the writer and the format |
| Approximating a .cube 3D LUT as "per-channel 1D curves + a 3×3 matrix + 1D curves" (tuned on PC) | most "film"/Log-to-Rec709 LUTs transfer well; strong cross-channel shifts — no | medium (PC tuning) |
| A true 3D LUT in the ISP | exact .cube application | unknown if the block exists |

Verification plan (everything in the emulator first):
1. In QEMU with an MMIO observer (`Z50_CAPTURE_OBSERVE=1`, `mmio_evidence.py`) change Picture Control
   (Standard → Monochrome → Dream) and D-Lighting and record **which register ranges get rewritten and by
   which functions**. Expect `0x2006b100..` and IMP blocks. This directly shows where "video LUT" lives.
2. Compare the recorded arrays with the NP3 curve formula — find the format (depth, entry count: 257, 1024?).
3. Find the writer function, intercept: "if our LUT is on — write our array". First probe — an inversion or a
   monochrome by our curve, visible in live view.
4. Separately find the CSC matrix writes (9 coefficients in a row).
5. Camera — only after the photo probe (`photo_safety_probe.py`), since the same tables are likely shared
   with photo.

Why D-Lighting works on the fly: Active D-Lighting changes the tone curve by scene statistics (a histogram
from the `0x2006a25c..` stats block), i.e. the same tone table is rewritten periodically. So the writer
interception must account for the camera rewriting the table itself — set our LUT **at write time** (inside
the interception), not once.

## 8. OpenVG: who uses it — [STATIC]
Per the atlas (`emulator/reports/eg-atlas/57e834fac8f9.sqlite`, the `calls` table):
- EGL is initialized by one module: `0x104bb7a4` (`eglBindAPI` → `eglGetDisplay` → `eglInitialize` →
  `eglGetConfigs`), `0x104bb862` (`eglChooseConfig`, 2× `eglCreateContext`,
  **`eglCreateWindowSurfacePointerDMPX`** — a surface directly on given memory), `0x104bbba0`
  (`eglMakeCurrent` + `eglSwapBuffers` — the UI frame output). EGL global states: `0xc1d3472c`, `0xc1d34eac`,
  `0xc1800c7c`.
- Drawing happens in `0x1045c…0x1045f…` (`vgDrawPath`, `vgClear`, `vgDrawImage`, `vgTranslate`/`vgRotate`,
  `vgSetPaint`) and `0x10508be4`.
- **`vgLookup`, `vgColorMatrix`, `vgCreateImage`, `vgImageSubData`, `vgHardwareQuery` are not called by the
  firmware** (0 direct calls): the library is complete but the camera does not use it. Whether they work on
  this die — to be tested.
- **The emulator**: `prepare_z50.py` connects `nikon-z30-gpu.h` from `upstream/z30-qemu` — a software
  execution of the SMAPH-F command stream (contours, fills, YUV422, ported by WonderLantern from Z7 C3.80).
  So the first OpenVG-from-NKA experiments can run in our QEMU; `vgLookup`/`vgColorMatrix` are likely
  unsupported there (the model covers the "observed subset").

An NKA probe (QEMU, then camera):
1. Do not touch the UI context. Create our own: `eglGetDisplay`/`eglInitialize` (returning the already
   initialized display), `eglChooseConfig`, `eglCreateContext`,
   `eglCreatePbufferSurfacePointerDMPX` on our own malloc buffer, `eglMakeCurrent` in our task (in EGL the
   current context is per-thread).
2. Draw `vgClear` + a rectangle, `vgFinish`, `cache_inval`, write the buffer to the card.
3. If it works — `vgDrawImage` with our 256×240 image at scale 2 (an NES frame), then `vgLookup` on a test image.
4. Risk: the GPU is shared with the camera UI; run with UI tasks suspended (`ui_suspend`).

## 9. When the camera comes in over USB
Static analysis needs none. Useful (read-only, via the project USB debugger, S70R/FEE2):
- RAM `0xC1000000..` — confirm the ARM926 block matches the image, find its heap and tasks;
- **`0xC13BB790..0xC13BB7AC`** — the table of registered L2CAP PSMs (7 pointers): how many slots are free
  for HID; each pointer `+4` is the PSM number;
- (if within the debugger window: the S70R whitelist is RAM `0x80000000..0xd1000000`, so yes);
- the OpenVG table at `0xc180110c` and the EGL context state — who owns the GPU;
- the word changing when a phone connects via SnapBridge — for finding the IPCU BT queues.
