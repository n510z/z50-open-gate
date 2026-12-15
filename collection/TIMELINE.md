# Nikon Z50 project timeline: 2026-10-30 to 2026-12-16

[Русская версия](TIMELINE.ru.md)

## XZ · field notes and build

[Recording and PLAY](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.md) · [JPEG and MOV measurements](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.md) · [Menu and CAL tests](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.md)

| Build | Evidence |
|---|---|
| XM | [CAM] DSC_0071 · USB · 65.065 s · 1950 frames |
| XM Play 4 | [CAM] Five plays of DSC_0068, clean I and damaged P samples |
| XN | [CAM] Playback substitution missed the proxy |
| XP | [UNI] Standalone PLAYDBG for XM/XN, no BIN |
| XQ | [CAM] OG30 produced 1080p in 0075 and 0076 |
| XR | [CAM] OG30 from the menu, DSC_0078, 171 frames |
| XS | [UNI] Shorter wait, badge logic, original playback |
| XT | [CAM] Playback lost 672 columns in the crop |
| XU | [UNI] Full-width 3840×2160 playback window |
| XV | [UNI] Two-phase switching, early REC rejection. Six new SDR looks |
| XW | [UNI] 4096 TAG and 16×9 experiments |
| XX | [CAM] MODS layout, similar framing in 0105/0106 |
| XY | [UNI] Descriptor selection, MOD01 reduced to two profiles |
| XZ | [CAM] JPEG and MOV sweeps. [UNI] Final shared ZC3 tables, CAL VIDEO V5 |

A single chronology of every topic in the collection: the emulator and patched firmware builds, open gate
and video LUTs, the Linux port, USB/Bluetooth/Wi-Fi, the menu and applications, the H.264 codec, the CPU,
Ghidra, and the readable reconstruction of the EG module. Dates come from the session logs and the summary
documents; wherever a source did not date its own entry, that is stated explicitly. Gaps in the build
numbering are gaps in the primary sources, not lost rows: S1–S4 are undated, and the series S113–S125 and
S132–S153 are absent from the logs.

Evidence tags (the same ones used across all repositories): `[CAM]` — confirmed on the physical camera;
`[QEMU]` — executed by real firmware code in QEMU; `[UNI]` — Unicorn or a host stand; `[STATIC]` — derived
from image bytes or disassembly; `[HYP]` — hypothesis; `[PLANNED]` — planned, not done. A result in the
emulator is not a result on the camera. The K1/K1b modules, the WO-A1 variant and the EG-RECON images were
never flashed.

## October 2026

| Date | What was done | Result | Topic | Status | Document |
|---|---|---|---|---|---|
| before Oct 30 | Builds S1–S4 (the era before the first dated log) | undated in the logs — a gap | emulator | `[STATIC]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| Oct 30 | S5–S13: quality menu and long recording | first builds proven on the camera (hardware check of S11/S13) | firmware | `[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| Oct 31 | S14–S19: first open gate attempts | S16 rejected (photo-LV regression); the open mode not yet reached | open gate | `[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| Oct 31 | S20–S32: logging builds on the camera | S23 — capture error, "do not release"; S21-diag hangs; the safety rules were extended | firmware | `[CAM]` | [SAFETY](https://github.com/n510z/z50-qemu-emulator/blob/main/SAFETY.md) |
| Oct 31 | S33–S48-diag: sensor chain and sensor window | sensor register map, output window; the base for frame height | open gate | `[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| Oct 31 | Emulator kits v2/v4/v5/v6, SDES model | v2 rejected, v4 not accepted, v5 transferred (114 tests, 0 skipped), SDES — opt-in | emulator | `[QEMU]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |

## November 2026

| Date | What was done | Result | Topic | Status | Document |
|---|---|---|---|---|---|
| Nov 01 | S49–S61: window, filters, multiplexer | full frame height achieved | open gate | `[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| Nov 01 | EG atlas + Ghidra runs (fast/full), server run | 47,052 functions processed, 47,007 decompiled successfully; mmio_flow; matches with Z30/Z6/Z7 | Ghidra | `[STATIC]` | [how-it-was-found](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/docs/how-it-was-found.md) |
| Nov 01 | Kits v7/v8/v9 | v7 rejected (does not build); v8 — 133 tests, discrepancies documented; v9 distributed | emulator | `[QEMU]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| Nov 01–02 | S62–S68: horizontal width attempts | width resisted (the limit was only understood in December) | open gate | `[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| Nov 02 | S69–S77: USB debugger, IMP rejection; TZ v10 execution | USB debugging instead of re-flashing; 89+ builds restored; QEMU 10.2.4; a backup incident led to git | USB/emulator | `[QEMU]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| Nov 03 | S78–S86: isolation of the 0x2000 failure; v11 transfer | failure cause localised; v11 — 261 tests; draft S79 rejected | open gate | `[QEMU]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| Nov 04 | S87–S97: root causes and the first real 3:2 file | the first valid 3:2 clip from the camera; open gate status recorded | open gate | `[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| Nov 04–05 | S98–S108: residual ripple, screen, live sizes | build S108 becomes the working base (later: a 24-minute acceptance run, 0 PTP errors) | open gate | `[CAM]` | [open-gate-recipe](../docs/open-gate-recipe.md) |
| Nov 05–07 | S109–S112: input-block models T9/T10, IRQ of block 0x2016, period law | P7 (4K fps is not set by sensor settings) closed; test suite 584; P0 acceptance of S108 on the camera | emulator | `[QEMU]`+`[UNI]`+`[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| Nov 06 | The EG module reconstruction project starts: "proof of working sources" and the gaps review | a readable C tree from verified contracts is started; a byte-exact rebuild of the stock module declared impossible | reconstruction | `[STATIC]` | [proof-of-working](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/proof-of-working.md) |
| Nov 06–12 | Reconstruction series for the EG module: camera build specs and session scenarios, resizer table map, task/IRQ atlas, T-Kernel svc map, T-Kernel 2.0 reference, keymap (experiment E-01), the program loader and Snake | curated C sources and a code map; the EG-RECON and EG-RECON-V2 images — built only from the sources: self-tests 19/19 and kernel OS tests 13/13 in QEMU, Unicorn diffs 2692/2692; nothing was flashed onto a camera | reconstruction | `[QEMU]`+`[UNI]` | [reconstruction-status](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/reconstruction-status.md) |
| early November (date not stated in the source) | zf-research: donors of 10-bit video / H.265 (Z6/Z8/Z9) | conclusion: no ready HEVC donor for the Z50; usable pieces listed | video | `[STATIC]` | [ZF-DONORS-REPORT](https://github.com/n510z/z50-firmware-re/blob/main/docs/references/ZF-DONORS-REPORT.md) |
| Nov 07 | External sources (firewere summary) | other projects' T-Kernel/Milbeaut experience systematised | landscape | `[STATIC]` | [tkernel-os](https://github.com/n510z/z50-firmware-re/blob/main/docs/tkernel-os.md) |
| Nov 08 | (series S113–S125) | undated in the logs — a gap; the filter and grid sweeps survive in workspace logs | open gate | `[STATIC]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| Nov 09–10 | S126–S131: the pyramid law and the full sensor | S126: the grid defeated (noise level 0.016%); S128: full sensor 3216×2160 records, but with bands; S131: the T1 law confirmed, no bands, square pixel measured; S130 rejected ("do not flash") | open gate | `[CAM]` | [open-gate-limits](../docs/open-gate-limits.md) |
| Nov 11–15 | (series S132–S153) | absent from the logs — a gap; meanwhile on the camera: encoder tests enctest1/enctest2 (Nov 14–15), the USB remote control and live USB output (live, ring40, s149 — Nov 15) | codec/USB | `[CAM]` | [encoder-limits](../docs/encoder-limits.md) |
| Nov 16 | Menu and application frames from the live camera | the 21-screenshot atlas for the menu map | menu | `[CAM]` | [gallery](https://github.com/n510z/z50-apps-menu/blob/main/docs/gallery.md) |
| Nov 16 | S154–S154d: display gate, LCD scan-out, input, power automaton | stock boot never sets up the LCD; input paths proven; LCD scan-out in QEMU still locked | emulator | `[QEMU]`+`[UNI]`+`[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| ~Nov 16–17 | Series S155–S167: display, power, NOR, MCU | S161 — LCD readable (first emulator screenshot); S165 — co-simulation with the power controller; S166 — PDAF probe. Only partly reflected in the collection (S157, S162, S164–S166 are a gap) | emulator | `[QEMU]` | [firmware-and-builds](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/firmware-and-builds.md) |
| Nov 17–18 | SAPP resume series r1…r13 on the brick path | resume-r12 hands control to the repaired firmware for the first time; the Playback+MENU+OK combination confirmed on a healthy camera | SAPP | `[CAM]` | [rescue-guide](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.md) |
| Nov 20–21 | Linux port starts: SAPP loader → kernel | r1–r2: the kernel is silent → the DDR label service; r3 (Nov 21): Linux 6.1.176 reaches `/init` (1 GiB RAM, arch timer 48 MHz) | Linux | `[CAM]` | [boot-on-camera](https://github.com/n510z/z50-linux/blob/main/docs/boot-on-camera.md) |
| Nov 22–23 | r40–r48: USB console, backlight, panel words, SMP | EXIU EISRCSEL fix; 169 panel words accepted; direct Image (−8 s); the run43 timing; USB series R27–R45 and code43 (docs 35–45) | USB/Linux | `[CAM]` | [boot-on-camera](https://github.com/n510z/z50-linux/blob/main/docs/boot-on-camera.md) |
| Nov 24 | Socionext-LCD series (a1–a7): regmap, fb driver, LCD power | display register map; conclusion: direct RGB565 gives wrong colours — the stock YUV mode plus software conversion is required | LCD/Linux | `[STATIC]` | [drivers](https://github.com/n510z/z50-linux/blob/main/docs/drivers.md) |
| Nov 25–29 | r49–r75: picture on the LCD | YYUV 720×480 on the built-in LCD; 2 GiB DDR; journal; buttons via the EX MCU | Linux/LCD | `[CAM]` | [boot-on-camera](https://github.com/n510z/z50-linux/blob/main/docs/boot-on-camera.md) |
| Nov 28–29 | r72–r75f: code43, USB role switching, reading the MCU configuration | causes of code43 found; the MCU configuration is readable from Linux | USB | `[CAM]` | [boot-on-camera](https://github.com/n510z/z50-linux/blob/main/docs/boot-on-camera.md) |
| Nov 30 | r77–r84: Bluetooth BCM43455 straight from the A7 (ARM926 held in reset) | patchram, HCI-UART, the 8BitDo Pro 2 gamepad via HID; **incident**: a write to RAM_PD `0x04281058/5C` hung the camera, recovered by the "buttons before battery" rule | BT/safety | `[CAM]` | [forbidden-operations](https://github.com/n510z/z50-sapp/blob/main/docs/forbidden-operations.md) |

## December 2026

| Date | What was done | Result | Topic | Status | Document |
|---|---|---|---|---|---|
| Dec 01–04 | r85–r92: Wi-Fi over SDIO BCM43455 | CMD/DAT delays, 1.8 V signalling, armel tools; DNS+HTTP working on the camera (r92) | Wi-Fi/Linux | `[CAM]` | [drivers](https://github.com/n510z/z50-linux/blob/main/docs/drivers.md) |
| Dec 03 | Landscape series of 2026-12-03: GitHub search "nikon" (top 200), ArcaneLantern, Sony | the scene map; what is portable to the Z50 and what is not; mirror snapshot — 247 entries | landscape | `[STATIC]` | [landscape-map](nikon-research-landscape/docs/landscape-map.md) |
| Dec 03–04 | LUT/open gate series of 2026-12-03/04 (b1–b7): module boot tests, LUT statics, LUTLAB v28 | only OG 30p passes the boot test; N=12 in rows 20/21 hangs the module (caught by the emulator); LUTLAB v28 — stand 86/86, never run on the camera; the 12-bit flag `ctx+0x964` (Unicorn) | LUT/open gate | `[UNI]`+`[QEMU]` | [lutlab-app](../docs/lutlab-app.md) |
| Dec 04 | "Menu from the card" series of 2026-12-04 (M1–M4): menu statics, apps-row glitch, menus in QEMU, ext loader | the "labels before the page opens" rule; WO-A1 — a fix candidate for the early label, **never flashed** | menu | `[STATIC]`+`[UNI]` | [wo-a1-early-label](https://github.com/n510z/z50-apps-menu/blob/main/docs/wo-a1-early-label.md) |
| Dec 04 | "Sources for the full emulator pipeline" series of 2026-12-04 (E1–E4): inventory of the 247 mirror folders, EXPEED6, Nikon-QEMU, Sony Milbeaut | which parts of sensor→ISP→encoder are covered by what; no complete ready example exists | emulator | `[STATIC]` | [sources-audit](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/sources-audit.md) |
| Dec 04 | CPU/VFP/clock series of 2026-12-04 (F, G): FPU/NEON, clock trees, overclocking | FPU/NEON not implemented; no overclock path; L1-prefetch already active under Linux | CPU | `[STATIC]`+`[CAM]` | [fpu-neon-absence](https://github.com/n510z/z50-cpu-perf/blob/main/docs/fpu-neon-absence.md) |
| Dec 04 | Linux-plan (L1–L2) and performance (OC/HW/UI/PB) series of 2026-12-04 | the 25 s boot is limited by the SD card (12.5 MHz); UI speed-up candidates ready | Linux/CPU | `[STATIC]` | [sd-card-bottleneck](https://github.com/n510z/z50-cpu-perf/blob/main/docs/sd-card-bottleneck.md) |
| Dec 04 | "Video in Linux" series of 2026-12-04 (D1–D4): decoder, vendor Linux, Sony analogues, userspace | the hardware H.264 decoder `0x24070000` described; no ready vendor driver exists; YouTube only via a client, not in a browser | H.264 | `[STATIC]` | [decoder-protocol](https://github.com/n510z/z50-h264-codec/blob/main/docs/decoder-protocol.md) |
| Dec 04–05 | r93–r102: X desktop (WebKit, HID, VLC) | the desktop verified in QEMU; internet and local video — on the camera (r100/r101); the NV16 scan (r102) | Linux | `[QEMU]`+`[CAM]` | [status](https://github.com/n510z/z50-linux/blob/main/docs/status.md) |
| Dec 05 | Assembling the repository collection | 9 repositories assembled; the audit found broken links, untranslated documents, stray binaries | publishing | `[STATIC]` | [PUBLISHING](PUBLISHING.md) |
| Dec 06 | Central normalisation: RU/EN pairs, unified status tags, z50-ghidra added, TIMELINE and the coverage report created | the collection brought to a single standard; K1/K1b and WO-A1 remain unflashed | publishing | `[STATIC]` | [README](README.md) |
| Dec 06 | Collection completed to its full set: 11 repositories — code folders, evidence tables, the archive layer (verbatim Russian research reports with full English translations), the new z50-firmware-reconstruction repository | the overview README, TIMELINE and PUBLISHING brought to the actual state of the collection | publishing | `[STATIC]` | [README](README.md) |
| Dec 06 | H.264 decoder under Linux: DMA reservation, power, clocks, reset, the first frame; research rounds of 2026-12-06 (Linux audit, GEVG and accelerators; DSP and project status) | the first hardware-decoded 3840×2160 frame under Linux (19:22, a sysfs test); the GEVG protocol deciphered, never run on the camera; DSP (in the emulator): the firmware enables its interrupt lines and never touches the block itself | H.264/Linux | `[CAM]`+`[QEMU]`+`[STATIC]` | [h264-decoder-on-camera](https://github.com/n510z/z50-linux/blob/main/docs/h264-decoder-on-camera.md), [theories](https://github.com/n510z/z50-linux/blob/main/docs/theories.md) |
| Dec 06–07 | r103-ui: desktop speed-up — pauses in the polling loops, damage rectangles, mounting before verification, the media layer as one file, Settings pre-launched, background page-cache warming | stand series 2 in QEMU: the desktop is ready 6–7 s earlier, clicks are twice as fast, Settings by tap in 0.24 s (build kit-5); the final build kit-7 has no runs; not accepted on the camera as a kit | Linux | `[QEMU]` | [ui-kit-r103](https://github.com/n510z/z50-linux/blob/main/docs/ui-kit-r103.md) |
| Dec 07 | Decoder: frame sequence, slot saving, drain; the eight-frame test; SD-card clock | eight 3840×2160 frames in the right order, control pixels matching the software reference; ≈2.1 fps against 29.97 of the stock firmware, 99.7 % of the time spent before the frame-ready signal; the SD clock patch is ready, the camera run of 02:41 disputes its premises | H.264/Linux | `[CAM]` | [h264-decoder-on-camera](https://github.com/n510z/z50-linux/blob/main/docs/h264-decoder-on-camera.md), [sd-card-speed](https://github.com/n510z/z50-linux/blob/main/docs/sd-card-speed.md) |
| Dec 07 | Update of the z50-linux repository: r103-ui sources, the decoder driver, tools, camera logs; four new documents (theories, decoder on the camera, SD-card speed, the r103-ui kit) | the repository brought to the state of 2026-12-07 | publishing | `[STATIC]` | [README](https://github.com/n510z/z50-linux/blob/main/README.md) |

## Open questions archived on December 7

These statuses apply to early versions. [The player later used GEVG](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.md). See [section 4](GAPS-AUDIT.md) for current issues.

- K1/K1b (29.97p / 23.976p) — boot in QEMU only, never flashed to the camera; WO-A1 — a candidate, not flashed. `[PLANNED]`
- The EG-RECON/EG-RECON-V2 images were executed in QEMU and Unicorn only; nothing from the reconstruction repository was ever verified on the camera; the Snake app never ran in QEMU or on the camera. `[HYP]`/`[PLANNED]`
- 4K playback on the camera is broken by the width edits of the S60 era (P4); recording is unaffected. `[PLANNED]`
- HDMI has never been tested. `[PLANNED]`
- 100% sensor width/height is bounded by the T2/T1 laws; the anisotropic final scaler needs write-route tracing. `[HYP]`/`[PLANNED]`
- The build series S113–S125 and S132–S153 are absent from the logs; sessions S157/S162/S164–S166 are documented only by raw logs. `[STATIC]`
- Sustaining full 4K 29.97 fps presentation from SD remains open. [Measurements and logs](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.md)
- The linux-r103-ui kit is built but was not accepted on the camera as a kit; its gains are QEMU numbers and estimates. `[QEMU]`/`[HYP]`
- SD-card clock: the patch is ready, its premises are disputed by the camera run of Dec 07 at 02:41; five console commands without a rebuild are needed ("Step 0"). `[HYP]`/`[PLANNED]`
- GEVG (the 2D accelerator): the protocol is deciphered, the power-enable register is not found, never run on the camera. `[STATIC]`/`[PLANNED]`
- On the Linux line 21 owner decisions await an answer: accepting r103 on the camera, the kernel rebuild, the card clock, GEVG power, HDMI. `[PLANNED]`

## Provenance

- workspace: [`Z:\proshivka\emulator\AGENTS.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/AGENTS.md) — the emulator session journal (S-series, dates).
- workspace: [`Z:\proshivka\линукс\README.md`](workspace-archive/linux-r1-r102/README.md) and [`линукс/out/camera-runs`](workspace-archive/linux-r1-r102/out/camera-runs/) — the r1–r102 history and the decoder logs of Dec 06–07.
- workspace: [`linux2`](https://github.com/n510z/z50-linux/tree/main/research-2026-12/linux2-r103) — sources and documents of the r103-ui kit, the QEMU stand (Dec 06–07).
- workspace: [`isledovania`](workspace-archive/isledovania/README.md) — the series summary documents of Nov 24–25, Dec 03, Dec 04.
- workspace: [EG reconstruction](https://github.com/n510z/z50-firmware-reconstruction/blob/main/README.md) — the EG module reconstruction project (series of 2026-11-06…11-12).
- workspace: [`mv10/docs`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs) — dossiers on LCD, USB, ARM926, SAPP, the encoder.
- workspace: [`zf-research`](workspace-archive/zf-research/), [`firewere/docs`](workspace-archive/firewere-docs/), [`z50-work`](workspace-archive/z50-work/) — related research.

## December 2026, continued (Dec 07–16, added in github2)

| Date | What was done | Result | Topic | Status |
|---|---|---|---|---|
| Dec 09–10 | linux3 01–03 (Linux speed-up, 4K playback, SoC map); Open Gate 100 % / 4K-5K plan | plans, hardware block map | Linux/open gate | `[STATIC]` |
| Dec 10 | S168–S170: toolchain and QEMU rebuilt; interactive MENU; valid MOV 1080p/4K/OG 3216×2160 recorded by the real firmware; MIPU Real-LUT model | the emulator records MOV | emulator | `[QEMU]` |
| Dec 11–12 | linux3 04–10: stock IIP playback, desktop speed and clocks, v3d boot recovery | IIP player, v3d | Linux | `[CAM]`+`[STATIC]` |
| Dec 12 | S174–S191: virtual lens, FTZ, Live View, recording to a virtual SD, 4K25 and Open Gate in QEMU | LV and recording in the emulator | emulator | `[QEMU]` |
| Dec 13 | linux3 11–23 (v4 line): boot CRC, SD boot, MOV desktop, touch, network, 4K banks, early LCD, first retro emulators | boot ~1 min instead of ~4 | Linux | `[CAM]` |
| Dec 13 | S193–S213: OG 3840×2560 25p, Guard, 4176×2784 in QEMU, bitrate control **on the camera** (S210) | 4176×2784 25p records in QEMU | emulator/open gate | `[QEMU]`+`[CAM]` |
| Dec 14 | linux3 24–29: retro controls, SNES, power-off via EX-MCU, SNES audio over USB, pad on A7, LCH | Mario on the camera | Linux | `[CAM]` |
| Dec 14 | S214–S224: 4176×2784 hangs/repeats, UHD 40p, two stock 4K30 measurements **on the camera** (S219) | bottleneck forecast | emulator/open gate | `[QEMU]`+`[CAM]` |
| Dec 14 | Retro24, 4K from SD | 404 of 501 frames in 22.795 s, 17.7 fps | Linux | `[CAM]` · [Measurements and logs](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.md) |
| Dec 15 | **Linux sound**: WM8962 via SIO6, PLL3, HDMAC1 researched; music and SNES audio through the speaker with temporary pcm33 in RAM; v32 on the card | first physical sound from Linux | Linux | `[CAM]` |
| Dec 15 | Stage A/B/B2 updates 33A, 33B (DMA kernel), 33B.2 (volume wheel) | built, QEMU-tested | Linux | `[QEMU]` |
| Dec 15 | S225–S232: 4096×2560 25p recorded on the camera (DSC_0048–0052, up to 198 frames), IIP backlog from ~4.2 s | short 4096×2560 takes | open gate | `[CAM]` |
| Dec 15 | Firmware WO→WS: SD menu, apps, LUT monitor, H32; **WS: Infrared Vibes changed colour in four 4K25 MOVs** | LUT in recording | SD mods | `[CAM]` |
| Dec 15 | WT–WZ, XA–XE: RAM cold cell, LUT colour path (WW), IR defects (WY), OG30 ring theory (not confirmed) | diagnostics | SD mods | `[CAM]`+`[UNI]` |
| Dec 15 | S238 on WV: 4096×2304 25p — 10 s clean, 26.5 s to the guard stop; [DSC_0059](../docs/dec2026/32-Z50-OG30-HISTORY-RU.md) has 948 indexed frames without full decode | [WV, 663 frames decoded](../docs/dec2026/30-Z50-S238-WV-4096-RU.md) | open gate | `[CAM]` |
| Dec 16 | XF confirmed bad by the owner (OG30 cancel, Play band); XG–XM: OG30 transition, PLAY DEBUG, USB monitor | XM released at 02:03, later tested via USB in DSC_0071 | SD mods | `[CAM]`+`[QEMU]`+`[UNI]` |
| Dec 16 | SEGA → SEGA2 → **RETRO3** (PicoDrive, FCEUmm, Snes9x, pcm31 audio) | [Throughput and drops per run](https://github.com/n510z/z50-linux/blob/main/research-2026-12/sega-builds-logs/retro3-recheck-20261216/README.md). No camera validation of RETRO3 | Linux | `[QEMU]` |
| Dec 16 | github2 assembled: old + new, nine-file base for 33B.2 + RETRO3, firmware and emulator releases | gaps audit | publishing | `[STATIC]` |
| Dec 16 | YA, early Picture Control entry | After simulated ISP recovery, XZ stayed in WAIT and YA reached READY in four ticks | SD mods | `[UNI]` · [Comparison](https://github.com/n510z/z50-sd-mods/blob/main/experiments/ya-isp/README.md) |

Open questions as of Dec 16 — [GAPS-AUDIT.md](GAPS-AUDIT.md), section 4.
