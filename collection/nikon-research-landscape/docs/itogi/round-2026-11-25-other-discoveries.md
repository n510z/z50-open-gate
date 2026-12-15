# RESULTS OF THE ROUND 11-24/25.2026 — ALL OTHER AGENT DISCOVERIES (besides Linux-LCD)

[Русская версия](round-2026-11-25-other-discoveries.ru.md)

> Archival document. Original: [`Z:\proshivka\isledovania\2026-11-24-socionext-lcd`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/README.md) (the research results of 2026-11-24/25), 2026-11-25.

Date: 2026-11-25 (early morning). Compiled by the coordinator from the round agents' reports
(the workspace folder [`isledovania/2026-11-24-socionext-lcd`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/README.md)). Linux-LCD is split out separately:
[`2026-11-25-LINUX-Z50-ITOGI-RU.md`](../../../workspace-archive/isledovania/2026-11-25-LINUX-Z50-ITOGI-RU.md). Full primary sources: `mv10/docs/47` (ecosystem/open
gate/emulator), `docs\49` (similar processors), the agent reports in their folders.

---

## A. Open gate and video resolutions (agent A2b, completed)

The full plan: [`a2b-opengate/notes/OPEN-GATE-PLAN-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a2b-opengate/notes/OPEN-GATE-PLAN-RU.md) (85 KB, final). The verified extract:

### What is proven
- **The Z50 video ceiling has already been reached on camera [CAM]: 3840×2560 (3:2) at 23.98/25 fps** (live RAM
  edits, doc 25). The pipeline gives no more: width >3840 kills recording [CAM], the encoder ≈1.28–1.31 M
  macroblocks/s (4K50/60 = 1.62/1.94 M — unreachable), the final scaler not found. N-RAW/HEVC/ProRes RAW do
  not exist in the Z50 EG (0 hvc1/hev1/hvcC strings; only avc1/avcC in the muxer).
- **The video-mode table** `0x106459CC` (30 records of 0x1C: W, H, tb, dur, M, N, max, avg); the selector
  `0x103542DC` (input: size/fps/quality), a copy of the record `0x103543C4`, the GOP getter `0x103543E6`.
  **The selector was verified against the native code on Unicorn: 176 inputs + a full sweep of 5632, 0
  mismatches.**
- **Rows 20–23 of the table (1280×720 60p/50p) are unused in the Z50 menu** — four free records.
- Z30 C 1.20 (`0x10713154`): the contents are the same; no 3:2 records; nothing to port. No open gate on
  Z50II/Z30/Zfc (web summaries). Crop factors: 4K 30/25/24p and 1080p60 — no crop; 1080p 120p/100p — a 1.5× crop.
- **There are NO hidden rows in the Z50 frame-size menu** (page `0x11D8936C` — exactly 13 rows/13 events; the
  table `0x11E17EA0` and slots `0x3D/0x3E` are the appended S144 area) — the RdWing trick (Z6III) does not transfer.
- Capture-mode indices 0…12 give `movie_mode_index` `0x1041834C` and `movie_mode_derive` `0x103E7FEA`;
  **where the index turns into a size code — not found** (nobody to hand code 3 to).
- Candidates for the "final scaler": `post_isp_crop_read` `0x10125248`, `post_isp_buffer_select` `0x10126074`
  (names from the atlas, the code not dissected).

### A ready artifact (a file, NOT a firmware)
- **A patch of rows 20–23 → 3:2 3840×2560**: `a2b-opengate/out/og-rows-c/eg1630_026000.og-rows.bi`
  (an EG module, 31,404,090 B, SHA-256 `36d903bc…e022ac`, CRC recomputed). Changes: rows 20/22 →
  3840×2560 tb 24000/1001 and 25000/1000, M=1 N=12, 180/150 Mbps (High/Normal); the selector code
  `0x103542EC` (`cmp r4,#2`→`#3`) and the handler `0x103543A6`. Script: `src/make_og_rows.py` (the
  `--size-code` key). Self-check on Unicorn: stock sizes unchanged (44/44), the difference is exactly 8
  inputs of 5632 (`out/selfcheck/diff-stock-vs-patched.txt`).
- **What the patch does not do and what "idea 1" in full needs** (3:2 in the build, four mandatory height-2640
  edits): `0x1136E134` (2268→2688), code `0x101245E2` (`40 F6 DC 00`→`40 F6 80 20`), `0x11369496`
  (2240→2656), pyramid rows (567→660, 284→330); tables only — 2 memory conflicts, with the four edits — 0
  (`out/contract-tall-2640-v3.json`).
- **Nothing was flashed to the camera.** Deployment: the patch is a stub for a future EG module; the full
  path — ideas 1+2+3 of the plan §6 (pipeline geometry + bitrates ≥170/140 + the menu by the S136 recipe).

## А-add. The A1 finale (ecosystem, 11-25): [`a1-github/FINAL-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a1-github/FINAL-RU.md) (27 KB)

- **Downloaded in total: 70 folders into sources (191 total), 36 Socionext PDFs (~47 MB), 25 web articles,
  an EXPEED 7 die shot.**
- **Fresh GPL environment of our silicon**: the Ricoh OSS portal — **Stubby 1.00.1 + Linux 5.15.182 for
  the GR IV** (`milbeaut_ricoh_EG1_HM`, `sc2000-ricoh.dtsi`, ipcufs) — newer than our m10v_mono (4.4.15);
  65 archives, incl. the K-3 III up to 2.20 (`sources/ricoh-imaging_oss/`, selective unpacking).
- **The display register map** advanced: 0x20147000 = **OSD1 (a free plane)**; two discriminating experiments
  (FDOEN — hardware color onto the panel bus without DMA; INTF/AXISTS reads). ATTENTION: on the 0x2014C0xx
  block the agents' opinions DIVERGE: A5 — a Synopsys MIPI DSI TX (off in LCD mode in stock), A1 — "output
  enabling", the main candidate. Verify only by reading on the live camera.
- **AMP blueprints**: goprofw `ispterm` (an RTOS shell console from Linux; "the RTOS dictates capabilities"),
  GRKit (an installer in Linux writes hooks into the live RTOS via /dev/mem; a 720x480 ARGB canvas),
  radium-wang GR4 (AMP memory, the factory menu, booting the stock kernel in QEMU).
- **Methods**: camera pairs with SHA-256 windows (Fenestra Z9-Zf — transferable to Z6II-Z50), Nikon's OpenVG
  layer is byte-identical across cameras, Zig as a Thumb compiler, SHELLCMD tables (650/957 symbols).
- **Datasheets**: MB86S27 = M-8M (2×A5 "RTOS/Linux", 4K30 H.264, 1.3 W — the EXPEED 6 profile); 3 specs of
  MB86M24/25/26 are AES-encrypted; the 2015 Milbeaut booklet is cut off in the Wayback itself. No public
  register datasheets of SC2000A/EXPEED 6/SC2006A exist (NDA); an EXPEED 6 die shot does not exist.

## Б. The emulator and the "video recorder" (agent A2a, completed)

The final report: [`a2-emulator/notes/FINAL-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a2-emulator/notes/FINAL-RU.md) (v4).

### Works (verified, including by the coordinator)
- **Capturing the real QEMU screen to MP4**: `a2-emulator/src/emu_watch.py` + `main/emu-video/emurec.py`;
  runs `out/emu/watch-lcd-default.mp4` (613 frames) and 9 parts `watch-lcd-v3-part001…009.mp4`
  (186 frames, the `--idle 20 --segment 10` mode) — all decode. One early file `watch-boot.mp4` does not
  read (the recorder stopped before closing; hence `--segment`/`--idle`/`--frag` in emurec).
- **The "photo → sensor scene" converter** `src/mkscene.py`: 5600×3728 LE16 Bayer, 4 patterns, markings;
  selftest 13/13. The scene has not been fed into the emulator yet (the model reads one file per run — needs
  a modified copy of `frame-device.h`).
- **"Virtual recorder" pieces**: the encoder config registers captured by a Unicorn bench (89 records,
  `out/enc/encoder-lab.json`); a status-register model `src/encmodel.h`+`encmodel_test.c` (45 PASS checks on
  the host, gcc -Wall -Wextra -Werror); an MP4 builder of a given geometry `src/mp4build.py` (5 scenarios,
  incl. 3840×2560@23.976 and anamorphic 3840×2160 pasp 56:65); a call scanner `src/find_calls.py` (matches
  capstone 46/46).

### Important emulator facts
- On the recordings — the stock video screen with a blinking "Err"; the REC screen does not change (as in
  S167); `frame_dma_transfers` = 0 — the captured output is NOT the video pipeline. No end-to-end
  "image → encoder → MOV on card" path exists at any level: the H.264 encoder `0x24070000` in the model is a stub.
- **`Z50_LCD_SCANOUT_TEST=1` is not needed**: frames are written without it; with the flag the firmware shows
  "Error. Turn camera off…", the frame is rotated 180°.
- **The Z50 encoder registers (captured by execution)**: `+0xE00/+0xE04` = `0x8000|W` / H (width/height),
  `+0xC80` = macroblocks per frame (32400 at 3840×2160), `+0xE30/+0xE34` = 100 / 41 or 51 (High profile,
  level), `+0xE10` = GOP (low 12 bits), `+0xC84` — depends on size/rate, NOT bitrate. Not set: bitrate, the
  input YUV buffer, the start/stop protocol (the driver has 8 status-read sites).

### The key find: a ready encoder model of the same EXPEED 6
`mv10/sources/abaeyens_qemu-expeed/qemu/expeed6_h264.c` (Arne Baeyens, GPL-2.0+, a Nikon Z 6II
emulator, fw 1.70, live view/menu/playback/photo) — an H.264 encoder model at the same address
`0x24070000`: STATUS `0xC28`, ACK `0xC30`, IRQ_EN `0xC24`, ENABLE `0x454` (1 = start, 2 = stop), CMD `0xC00`
(`0x2000`), GIC IRQ 110; while encoding it reads banks `0x470/0x474` (or `0x490`), sizes `0x494/0x49C`,
a ring `0x4B0/0x4B4` + sizes `0x4C4/0x4C8`, GOP = `0xE10 & 0xFFF`; the bitstream is built from I_PCM
macroblocks (IDR) and skipped P-frames. **The protocol match with the Z50 is not verified** (our driver
reads the status in `0x240704F0/0x4F4`). The z7/z7ii/z62-qemu have no encoder model. RdWing (Z8/Z6III): a
Wave5-compatible VPU at `0x16010000`, host x264/x265 encoding, the firmware itself writes the file to the
card — the same "level 3". **How to adopt:** use it as the model for the Z50 virtual recorder; first compare
our driver's 8 status-read sites with the model's registers. **Two owner decisions needed:** permission to
edit the emulator model (or work on a copy in isledovania + a patch for manual application) and the
priority: the fast level "resizer frames + a host ISP stub" (checking open-gate geometry right now) versus
the full level 3.

## В. The Socionext/Milbeaut ecosystem on GitHub (agent A1; interim data — see the finale in А-add above)

Interim report: [`a1-github/INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a1-github/INTERIM-RU.md) (91 KB, as of 18:37).

### Downloaded (186 folders in `mv10/sources` at that point, +69 in the round)
- **Nikon EXPEED 6**: `WonderLantern_z7-qemu` (a 0x20140000–0x2014C000 model with the same block layout as
  the Z50 — the family shares the display IP), `tylermcm_WonderLanternZ7` (Z7 firmware extensions: event
  traces, clean display), `youyli03_z5mod` (a Z5 patcher), QEMU z7ii/z62, `missingno7_nevtoraw`,
  `simeonpilgrim_nikon-firmware-tools`.
- **GoPro GP1 = SC2000A (the same silicon)**: `hypoxic_gopro-HERO7` (the Linux-side DTB without display
  nodes — the RTOS owns them; the T-Kernel task list `rtos_tasks`), `ADCDS_gopro-root` (root via a service
  command), `hypoxic_m16c-interface` (an M16C UART programmer).
- **Pentax/Ricoh (Milbeaut+Linux+RTOS)**: `ahonn_GRKit` (native code from SD without firmware edits, live
  preview/overlays — a sample of drawing on screen; a tree without checkout), `Nielk74_ricoh-gr3-doom`,
  `radium-wang_ricoh-gr4-firmware-analysis…`, `yunhyok_pentax-k3iii…` ("verified Socionext UART source"),
  GR IV mods: XPanUnlock (a readout-window change — a relative of open gate), hlg-mod, GRKit-LUTSmith.
- **Content dissection (after the resumption)**: notes `notes/snip-D1/D2D3/E1.md`, [`web/ricoh_oss.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a1-github/web/ricoh_oss.md)
  (the Ricoh GPL portal — GR IIIx/GR IV/K-3 III kernel versions), **the full display register map**
  [`LCD-JDS DISP-REGMAP-FOR-Z50-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a1-github/LCD-JDS%20DISP-REGMAP-FOR-Z50-RU.md) (see the Linux results §4), [`notes/regmap-sec8.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a1-github/notes/regmap-sec8.md) (a revision per
  z7-qemu: EXPEED 6 = M-10V; +0x100 on OUT = the IFS mode).
- **Datasheets (35 PDFs in `a1-github/datasheets/`, with a [`DATASHEETS-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a1-github/datasheets/DATASHEETS-RU.md))**: Socionext_Milbeaut_Final_2015,
  M6M2/M7M flyers, 360_OmniView(+AppNote), MB86M24/25/26 (+Product/Low-delay Spec), FS_SC2M50_AD04-00117,
  SC2002-M11S-Factsheet, MB86M30 factsheet ×2, MB86M31 flyer, LSI-Line-up 2020, PlatformSoC_Catalog,
  a 2017 booklet, AD04-00078/85/86/87/129, SC1501A/SC1502A (8K demodulators), GP1/MB86S27/SC2M50
  press releases, 2018-2019, Leica×Socionext. One is cut (Milbeaut_Final — 1 MB, to be re-fetched).
  **There are no M10V register data in them** (marketing briefs/factsheets) — "datasheets" are replaced by
  GPL sources.
- Incomplete clones: `Fly-beep-256_z62_qemu`, `He0xD4C0_Nikon_Z5_2-firmware-research`; tree-only:
  GRKit, OpenGoPro, PHDK, nikon-firmware-tools; the RdWing/Fenestra branches not cloned.

## Г. Documents and articles (agent A6, COMPLETED; the final report
[`a6-docs/web-hunt/DOC-HUNT-REPORT-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a6-docs/web-hunt/DOC-HUNT-REPORT-RU.md), 26.6 KB, the step journal
[`notes/DOC-HUNT-REPORT-journal-appendix.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a6-docs/web-hunt/notes/DOC-HUNT-REPORT-journal-appendix.md); 38 PDFs + 38 texts total, 18 extracts, 89 API dumps)

### Found and downloaded (36 PDFs in `a6-docs/web-hunt/pdf/`, texts in `pdf/txt/`)
- **THE MAIN THING: Fujitsu FSTJ vol.49-1 (Jan. 2013), the special issue "Image Processing LSIs"** — 12
  articles from the Wayback cache (the live fujitsu.com = 429). Russian digest:
  [`notes/fujitsu-FSTJ-49-1-Milbeaut-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a6-docs/web-hunt/notes/fujitsu-FSTJ-49-1-Milbeaut-RU.md). Paper02 "Milbeaut ISP for Digital Cameras" (Kentaro Endo) —
  **the very "ResearchGate 290606607"**: the MB91696AM (M-6): 65 nm, **two ARMs** (a main CPU + a
  coprocessor — a direct explanation of our AMP scheme), 288 MHz, 216 Mpix/s, the first Milbeaut with
  H.264 1080p30, DDR2/DDR3, USB2.0+HDMI+SD, FBGA-385. The block diagram is the nearest public ancestor of
  the M10V scheme. No DOI, hence Crossref/OpenAlex do not know it.
  **IEEE 7783755 is a DIFFERENT article** (MICRO 2016, DOI 10.1109/MICRO.2016.7783755; no open copy).
- The full FSTJ archive in the Wayback: 931 PDFs, volumes 33–56
  (`api/cdx_wwwfujitsu_fstj_archives.json`); no other image-LSI special issues after the Socionext spin-off (2014).
- Earlier by the coordinator: the SC2000 (M10V) PR and product brief, ITEJ 70(1) 2016 (the Socionext BU,
  Japanese), OSS NA 2020 (ISP drivers), Stanford cs231m, an NXP FTF ADAS talk, the Milbeaut Facebook page
  from KAGA FEI Europe.
- e-con Systems: pages saved ([`pages/econ-socionext-cameras.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a6-docs/web-hunt/pages/econ-socionext-cameras.md)), the RDK with CX3+Milbeaut is absent from
  the archive — low value. docs.amd.com: runs on Fluid Topics (`api/amd_khub_maps.json`, 17 MB — a
  documentation map; searching "m10v" gives nothing specific). KAGA FEI Europe: no Socionext techniques
  ("No products found"). ResearchGate/IEEE/manuals.plus — 403; BCM2835 — 404/503; linux-sunxi (A20/V3s) — 521.

**A6 final results (11-25):**
- **IEEE 7783755 is NOT Milbeaut**: it is MICRO-49 (Vasilyev/Horowitz, DOI 10.1109/MICRO.2016.7783755, a
  spatially programmable ISP). An open analogue downloaded: the Vasilyev 2019 dissertation, 132 pp., CC BY-NC
  (`pdf/stanford-2019-vasilyev-phd-thesis-spatially-programmable-ISP.pdf`) — a textbook of ISP architecture
  (CGRA vs SIMD).
- **The FIND journal (volumes 18–24) is entirely in the Wayback** (4202 PDFs in the domain): 17 selected
  articles + annotations downloaded
  ([`notes/fujitsu-FIND-19-24-annotations-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a6-docs/web-hunt/notes/fujitsu-FIND-19-24-annotations-RU.md)) — the FR70/FR80/Millennia lineage and two LVDS/subLVDS
  textbooks (24-1e-1, 23-2e-1) — a dictionary of M10V sensor inputs.
- From FSTJ 49-1 additionally: paper03 = **Milbeaut Mobile MBG046** (MIPI CSI-2 → YUV to the host); paper08 =
  the **MB86S62** platform (Cortex-A8, a Linux/Android BSP, an ISP/display HAL, RGB + MIPI DSI — a direct
  ancestor of our "Linux + display" scheme); paper18 = power domains / Multi-Vdd / power gating (the
  conceptual apparatus of CHIPTOP/EXSTOP).
- **A correction**: the MB91696 is a full camera SoC (not "MCU-class").
- **Infineon CX3**: the datasheet downloaded (52 pp.: D-PHY electricals, a CSI-2 Rx of 4×1 Gbps, USB3 PIPE)
  — a reference for "frames over USB"; the FX3 SDK sits behind a free myInfineon login (not bypassed; the
  composition is documented in pages/).
- **docs.amd.com**: the `/api/khub/maps` catalog is open (3281 docs), IDs verified: UG1085 (DWC3!), PG285
  Gamma LUT, PG286 Demosaic, PG231 VPS, PG278 Frame Buffer, PG016 VTC, PG243 Mixer, PG232/260/202/435/436
  MIPI, PG432 ISP (`api/md_docs_selected_ids.tsv`) — a ready textbook for our LUT/open-gate/display work.
- KAGA FEI Europe: the 2026 linecard (WP REST); Socionext technical documentation is NDA-only.
- The method that opened everything: CDX Wayback by the HOST PREFIX (the hint — `subject: edevice.fujitsu.com`
  in the metadata of a PDF we already had); `matchType=domain` with an `original:` filter systematically
  yields 0.
- Gaps: 630 `edevice` datasheets are named by document numbers with no number→product map (Milbeaut may be
  hiding); FSTJ 49-1 lacks paper07/10/11/14/19; ovt.com/manuals.plus/community.infineon were not finished.

### The documents conclusion
No public register specification of M10V/SC2000A exists. The working substitute is a hierarchy:
(1) GPL sources of the same IP (m10v_mono, the GP2 kernel, the m10v_ca7_rtos SDK) → (2) the A1 register map
(LCD-JDS DISP-REGMAP) → (3) similar processors (docs/49). Marketing PDFs are context only.

## Д. Similar processors as a "block dictionary" (the coordinator, on the owner's idea)

The full report: [`mv10/docs/49-SIMILAR-SOC-OPEN-DOCS-ANALOGS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/49-SIMILAR-SOC-OPEN-DOCS-ANALOGS-RU.md). The essence:

- **Official Socionext drivers are already on disk** (`sources/hypoxic_GP2-linux-4.19.124`):
  GPIO = PDR (+ a mask in the upper 16 bits)/DDR +0x100/EPCR +0x200/PUDER +0x300/PUDCR +0x400 — exactly Z50;
  CLKSTOP: **1 = clock stopped** (CLK_GATE_SET_TO_DISABLE); EXIU 0x2B000000: `+0x00` EIMASK (1 = masked),
  **`+0x04` EISRCSEL** (input source selection; our USB fix = a source selection for input 3);
  resets: across Milbeaut generations the polarity is opposite — the Z50 behaves per M10V.
- Downloaded: the **ARM Cortex-A7 TRM r0p3** (ACTLR: L1PCTL[14:13], SMP[6], no L2 bit; Z50 ACTLR=0x6040),
  the **Allwinner R40 UM** (4×Cortex-A7: the PLL_LOCK_CTRL handshake = our "strobe" 0x04281030; TCON; gates),
  the **TI AM335x TRM** (MODULEMODE/IDLEST = our 0x04287000; LCDC).
- 14 mainline kernel files as samples (`sources/linux-mainline-analogs-8d7fe988/`, commit 8d7fe988):
  exynos fimd (windows+shadows), rockchip/imx PLL (HIWORD_UPDATE — upper 16 bits = mask, like ours),
  ti interface/clkctrl, pwm-bcm2835 (PWM enabled but without a clock it does not run = our backlight),
  sunxi clk, dw-mipi-dsi (offsets = 0x2014C000). pinctrl-bcm2835 is absent from mainline (a note in the folder).

## Е. Round methods/tools worth reusing

- **Poll-with-the-pipeline on stock** (lcdsnap): polls registers and logs changes with timestamps — exactly
  how the "strobe" and the island switching were found. Extend: add `0x20146880` (GRALP) and `0x0426a000`.
- **The A–D discriminating scheme** (one variable per step + a common test T) — a template for any future
  "I don't know what's missing" problem on the console.
- **Unicorn verification of getters** (the video-mode selector, the encoder) — no longer trust static tables
  without execution; test_selector_unicorn.py and encoder-lab are the samples.
- **The emurec.py v3 recorder** (`main/emu-video/`): a frame on file-content change (mtime gave
  repeats/skips), `--idle`/`--segment`/`--frag`, overwrites nothing; keep `Z50_FRAME_DIR` on a local disk.
- Patch large MD files with a script (`main/patch_doc4x_v*.py`), not a heredoc in Bash (it breaks).
- Round discipline rules: agents write an INTERIM file after every step (the model limit breaks context);
  no recursive find/grep over the network `Z:` under 7 agents (the drive freezes); pass agents only what the
  coordinator has verified.

## Ж. Agent status at compile time

- **Completed with final reports:** A2b (open gate), A2a (emulator), A3 (LCD power).
- **A6 (documents) finished 11-25 with a final report** (see §Г).
- **Also finished 11-25 with final reports:** A5 (display: [`a5-lcd-controller/INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a5-lcd-controller/INTERIM-RU.md) §0–19 — a PWM
  driver of channels per the stock code (a ROM table at 0x11D133D4), a 22-pin pixel-bus table, an HDMI
  enabling plan (domains 0x04281038 b17 / 0x04281040 b13 parked — hence the hanging reads), a "frames over
  USB" plan (F_ECM+CONFIGFS to r48), the QEMU test closed statically: the model does not read INTF/the strobe
  and cannot tell the cause apart in principle), A1 (the ecosystem, see А-add), A6 (documents, see §Г);
  earlier — A2b, A2a, A3.
- **Running:** A4 (LINUXAPP: a Unicorn test of kit-r1, HANDOFF-STEPS, the AMP OPTION).
