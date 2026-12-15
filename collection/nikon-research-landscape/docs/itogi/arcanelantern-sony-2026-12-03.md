# RESULTS 2026-12-03: ArcaneLantern + the Sony ecosystem — what they have, what we lack, what transfers to the Z50

[Русская версия](arcanelantern-sony-2026-12-03.ru.md)

> Archival document. Original: [`Z:\proshivka\isledovania\2026-12-03-github-round`](../../../workspace-archive/isledovania/2026-12-03-github-round/README.md) (the A1/A2 reports), 2026-12-03.

Date: 2026-12-03. Compiled by the coordinator from the final reports of agents A1 and A2
([`isledovania/2026-12-03-github-round/a1-arcanelantern/REPORT-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a1-arcanelantern/REPORT-RU.md) — 43 KB, a dissection of all 18 repos of the
ArcaneLantern org; `…/a2-sony/REPORT-RU.md` — 29 KB, the Sony/Sigma/Fujifilm ecosystem + the Sony SoC map).
English copies: [../github-round-2026-12-03/](../github-round-2026-12-03/README.md).
Task from the owner: figure out whose processor/camera is closest to our Z50, what they have implemented
(open gate bigger/better than our 3840×2560@25p), and what can be transferred.

Markers: **[CAM]** verified on camera by us, **[STATIC]** statics of our EG C2.60 firmware, **[EXT-CAM]** verified by another
team on their cameras (their README/issues), **[HYP]** hypothesis/coordinator's calculation.

---

## 0. Our frame of reference (briefly, details in the 2026-11-25-*-ITOGI docs)

| Topic | Our status |
|---|---|
| Linux | r48 via the SAPP loader, SMP 2×Cortex-A7, a USB console peek/poke [CAM] |
| LCD | backlight + panel SPI words OK; NO image: `DCORE.INTF` 0x20145214 = 0; the main candidate — a powered-down power island 3 (0x04287000) [CAM] |
| Open gate | the ceiling **3840×2560 (3:2) @23.976/25p** via live RAM edits [CAM]; width >3840 kills recording [CAM]; the encoder ≈1.28–1.31 M macroblocks/s; no HEVC/N-RAW strings in eg1630 [STATIC]; the og-rows patch stub (rows 20–23 of table 0x106459CC, 180/150 Mbps) — never flashed |
| Emulator | the QEMU Z50 + LCD capture to MP4; the abaeyens encoder model (Z6II, the same 0x24070000) |
| SoC | EXPEED 6 = Socionext Milbeaut M-10V/SC2000A-class, 2×ARM Cortex-A7 |

## 1. ArcaneLantern — who they are and the essence

**A GitHub org, created 2026-11-18, 18 public repos, extremely active** (pushes on the day of the study;
167★ on the base kit; coverage by SonyAlphaRumors/YouTube; a Discord community of testers).
One topic: **open gate on Sony (BIONZ X/XR) via temporary RAM patches over the USB service protocol**
(the lineage: ma1co/Sony-PMCA-RE → DavidBuchanan314/fwtool → Erlla a7m4-custom-firmware → them).

**Their SoC is Sony BIONZ X/XR (ARM64, Linux inside), no Milbeaut** → direct code portability is zero.
But the portability of the METHODOLOGY is very high: their 5-step open-gate patch anatomy maps onto our
stack 1:1.

### 1.1 What WORKS on their cameras [EXT-CAM] — and what we lack

| Mode/feature | Them | Us on the Z50 |
|---|---|---|
| 3840×2560 (3:2) @23.98/25p | the base mode on 8+ cameras (A7 IV, A7S III, FX3, FX2, FX30, ZV-E1, FX6, A6700) | **we have it** [CAM] — an independent validation of our approach |
| 5760×3840 (5.7K) @24/25p, ~300 Mbps, I/P-only GOP | recorded on the A7 IV; FX2/FX30 kits | no; width >3840 kills our recording [CAM] |
| PAL-only up to **6528×4288 (28 MP)** @25p | FX2 (recorded 11-28) | no |
| **6912×2880 (2.4:1)** — the whole sensor by width, 1.6× vertical squeeze | A7 IV (anamorphic-native) | no (bumps into our 3840 width limit) |
| HEVC instead of AVC: **2 instructions** (`mov w0,#2→#7` in mpr_SetMovieRecParam) | FX2/A7 IV (hevc25, S-I HEVC ~325 Mbps I-only) | see §4.1 — we see "no" signs, but the check is cheap |
| All-Intra (S-I) at open-gate sizes | yes | no |
| NR + high-ISO limiter off — **one flag word** (SHD/CAMNR/YAP/LIM28) | yes (nrsoff/lim28off) | not searched |
| Menu items in RAM (9 de-squeeze variants, item renaming) | yes | no hidden menu rows for us [STATIC]; adding untried |
| Burst speedup (100→80 ms, 12.49 fps Hi+) | ZV-E1 (burst80) | not searched |
| Card speed check off (V90/V60) | FX30 (cardspeed_apply) | not searched — our bitrate limit may be linked |
| 30p open gate | A9 III (rate30; elsewhere sensor physics forbids it) | untried (the encoder math allows it, see §4.3) |

### 1.2 Their 5 steps ↔ our Z50 map (the main value)

| Their step | What they do on Sony | Our Z50 counterpart |
|---|---|---|
| 1. Raw write buffer | 4 words of the memory manager: the write buffer 27.8→33 MB (3958→4688 rows); the "largest_rows_that_fit" method | the EXPEED memory manager; capture buffers; island 3 = 0x04287000 |
| 2. Sensor tables | 11 sensor-table cells + 2 image-mode records (NTSC 0x8c0 / **PAL 0x880**) + a stored mode record: a 7008×4672 window | the video-mode table 0x106459CC (rows 20–23 pre-wired), sensor registers |
| 3. Output size | 1 word 3840×2160→3840×2560; for 5.7K — 2 scaler units + a 0x43f buffer of 30.8 MB | DCORE/MAIN JDS DISP 0x20140000, resize units; candidates post_isp_crop_read 0x10125248 / post_isp_buffer_select 0x10126074 |
| 4. Encoder | 101+6 sites: g_videoParamComb (heights in codec-mode rows), buffer tables, descriptors, bitrate 100→300M, MP4 headers | the H.264 0x24070000 (regs +0xE00/E04=W/H, +0xC80=MB/frame, +0xE10=GOP); eg1630 bitrate tables |
| 5. Screen | 18 words: LCD 16:9→3:2 "fit word", AF frame coordinates, de-squeeze shapes; EVF separately | JDS DISP OSD0/OSD1; panel SPI words already accepted; **fit word/frame tables — a candidate not yet configured while INTF=0** |

Constraint lessons we must respect [EXT-CAM]: a full-frame Sony sensor reads the full-frame window in ~26 ms
(50p/60p open gate are impossible in principle, 30p is a separate case); the scaler unit width is a multiple
of 32; sensor windows: start row ≡ 2 (mod 4), PDAF-block parity, margin; "5.7K not playing in-camera is
normal"; on some cameras the direct approach is a dead end (A1 II → the 3x3 method). Changing fps/format
while a patch is applied = a restart (the patch drops off — by design).

### 1.3 Their quality infrastructure — transfers in full

1. Patches as data: `designs/*.json` = a list of sites {address, stock bytes, new bytes, code?, note} + versioning.
2. Guards: write only at a 100% stock-byte match, read-back, auto-undo.
3. A read-only VERDICT READY/NOT READY with firmware identification by SHA-256 (protection against a foreign kit).
4. **Unicorn emulation of subsystems** (selector, drvparam calculator, size table, mp4 meta, lcd) — our
   Cortex-A7 is supported too; our test_selector_unicorn.py/encoder-lab are the same class.
5. A camera simulator: the whole patch plan is exercised "over the wires" before the hardware.
6. **fx2read.c — a dump-tool template**: dump categories (identity, the sensor register shadow, resize pages,
   the memory-manager workspace, the panel: type/fit word/frame tables, /log) → transfers to our Linux r48 as
   plain scripts.
7. Crash forensics: kprint CAM_VD_SEQUENCE, data abort pc/lr/DFAR; crash signatures repeat across cameras
   of one generation.
8. **port_addr.py**: porting addresses between firmwares (MOVW/MOVT pairs → voting on code matches) — a ready
   tool for diffing Z50 2.60 ↔ Zfc ↔ Z30 (their same-generation camera tables differed by a constant shift
   of +0xf90).
9. **The lost-camera incident** (a persistent flash loader without emulation → boot-loop): the outcome was a
   hard AGENTS.md (mkdosfs/pformat/loader_writer/ld.so.preload/remount/insmod etc. forbidden, self-deletion
   after 2 cold boots, steps only on pinned SHA-256). Our card-loading SAPP is safer by construction, but the
   forbidden categories go into our policy as is.

## 2. The Sony ecosystem around it (agent A2)

### 2.1 The owner's thesis "the processor is the same Fujitsu/Socionext everywhere" — CONFIRMED with caveats

- Sony really used the **Milbeaut MB8AC102 "Gaia"** (2×ARM926EJ) in 2009 camcorders (the canonical SoC table
  from ma1co/OpenMemories-Docs hardware.rst) — a direct relative of our lineage.
- The ZV-E10 GPL kernel (already in `sources/sony-zve10-gpl-2.02`, Linux 3.0.27): the platform code
  `mach-cxd900x0` carries "FUJITSU SEMICONDUCTOR 2011-2012 / SOCIONEXT 2015" copyrights, next to
  mach-ne1/NaviEngine — **the Sony BSP is a Fujitsu/Socionext derivative**. The alpha boot MCU "Darwin" is
  the Fujitsu MB9AF004 (Cortex-M3).
- The caveat: modern BIONZ XR (CXD90057 "Mira": a7S III/FX3/ZV-E1/a7 IV) = 4×Cortex-A35 **ARM64**,
  Linux 4.9, eMMC AES-XTS — binary-incompatible with the Z50. The closest Sony generation to us is
  **CXD90045 "Astra"** (a6400/ZV-E10/a7 III: ARMv7 32-bit Linux) — its mechanics transfer conceptually 1:1.
- Confirmation of the "two-world" architecture: Sony = Linux + a µITRON RTOS on the same cores — like the
  Pentax K-3 III (Linux + T-Kernel, our m10v_mono) and like our Z50.

### 2.2 The main Sony-scene projects (full tables in the A2 report)

| Class | Project | Essence |
|---|---|---|
| Custom firmware with rebuild + **re-signing** | Erlla/sony-a7m4-custom-firmware (325★), Hearts-Ace/sony-a7r5 (116★) | installed by the stock updater from SD; filters/LUTs/sounds/waveform; a cross-body porting methodology; fastboot+RP2040 recovery |
| Open gate in a rebuilt firmware | leogenot/…-open-gate | a Media>Open Gate menu item; 4K/5.7K 3:2; **the menu says "100M", ~300 Mbps real**; I/P-only GOP |
| RAM-only open gate | jeromykovatana/opengate-studio; matheusbgodoi/a6700-open-suite; RebornTGW/Sony-Open-Gate-Lab | volatile patches in /tmp (the camera = Linux); COW MAP_PRIVATE; a 4-layer read-only backup; a static map of the 3840×2560 sensor+encoder tables |
| RE/rescue | DavidBuchanan314/ILCE-7M4-RE (112★) | BootROM serial boot, an RP2040 fastboot payload, **AES-XTS eMMC without signatures, keys published** |
| Mods without flashing | ivica00/bionz-x-research (ours) | Mod Loader v2: a 7th "Mods" tab in the native menu; LogC3 curves; MenuTouchFull |
| Knowledge base | ma1co/OpenMemories-Docs, Sony-PMCA-RE | the SoC table, the USB backup/service protocol — the foundation of the scene |
| One-byte unlocks | dino2048 ZV-E10 5 GHz Wi-Fi: **1 byte in CautionConfig.so + 3 backup properties** | the "hidden native option = a flag in the config" ideology |

### 2.3 Sigma / Fujifilm (Milbeaut neighbors) — new

- **gueipul/sigma-fp-l-opengate-cinemod** ("TIPSYTIGER"): **open gate on a Milbeaut camera** (Sigma fp L =
  TruePhoto/Milbeaut) — 1:1/4:3/6:5 aspects + 48/50p + a correct display aspect. Methodological parallel #1
  for us among the "silicon neighbors".
- jhihhe/Jhih-FilmLab — 82 color recipes on the Sigma fp (fpSup).
- **fujihack/fujihack** (483★): USB read/write/exec on Fujifilm, RTOS API headers, POSIX/graphics layers over
  the RTOS, a video-recording-limit mod, button remap — RTOS-hook techniques for Nikon's RTOS world.

## 3. What was downloaded into `mv10/sources` in this round

- **ArcaneLantern** (the `download_a1_arcanelantern.sh` script): priority 1 — fx2, a7iv, a6700, fx30;
  priority 2 — zve1, a7iii, a7siii, a1ii; a bonus a7s (a 2-byte patch). Names: `arcanelantern_<repo>`.
- **Sony/Sigma/Fuji** (the `download_a2_sony.sh` script, 24 repos): priority A — Erlla a7m4-custom-firmware,
  Hearts-Ace a7r5, Buchanan ILCE-7M4-RE + Sony-ILCE-7M4-Linux (the BIONZ XR GPL kernel), opengate-studio,
  leogenot open-gate, a6700-open-suite, Sony-Open-Gate-Lab, ma1co OpenMemories-Docs/Sony-PMCA-RE,
  pmca-re-reloaded; priority B — t2r05 fx30-senser-map, Lincan19540, CXD90057-CST, swd-recovery,
  nex7-research, a6000-Mods, A7R3A-Expanded-Menu, A7R3-cRAW-Research, a7m4-lut, a7cii-open-gate-test;
  priority C — sigma-fp-l-opengate-cinemod, Jhih-FilmLab, fujihack.
- Optional (not downloaded): 14 repos from §6 of the A2 report (QEMU wrappers, PPLUT notes etc.) — on demand.

## 4. WHAT TRANSFERS TO THE Z50 — the coordinator's synthesis (prioritized)

### 4.1 The HEVC trick: cheap to check, but lower the expectations
Their trick is a codec selector in VideoParamComb (`mov w0,#2→#7`). For the Z50: (a) our static grep found
**0 hvc1/hev1/hvcC strings in eg1630** [STATIC]; (b) the muxer only understands avc1/avcC [STATIC]; (c) **a correction to
the A1 report**: the Zf/Z6III are EXPEED **7**, not 6, i.e. all "Nikon relatives with HEVC" are on another chip
generation; no EXPEED 6 Nikon camera (Z5/Z6/Z6II/Z7/Z7II/Z30/Zfc/Z50) writes HEVC. Per the M-8M/M10V-class
datasheets the encoder is H.264 4K30. Conclusion: the odds are low, but searching for a "codec selector" near
0x24070000 and codec-mode tables modeled on their g_videoParamComb is a cheap static step.

### 4.2 Bitrate and GOP — the lever closest to application [S→experience]
The Sony precedent: the real bitrate lives in tables and is **not tied to the menu label** ("100M" = 300M in
fact); 5.7K required I/P-only. For us: rows 20–23 are already patchable (og-rows, 180/150 Mbps) — raise them
to 220–280 and check for blocking; separately find the bitrate table for the stock modes (a BM3/record-mode
analogue) and the card-speed check switch (their cardspeed_apply: the V90 gate goes off with a patch — Nikon
cards usually do not gate 144M, but 250M+ may).

### 4.3 Geometry: three real candidates above 3840×2560@25p [H — calculations from our own numbers]
Our encoder does 1.28–1.31 M MB/s; 3840×2560@25p = 0.96 M MB/s — a ~30% margin. Test on camera:
1. **3840×2560 @29.97p** = 1.152 M MB/s — within the encoder budget; the width was the limit, not the
   height/rate. (Sony's 30p open gate required a separate rate30 step — a real precedent.)
2. **3840×2880 (4:3) @25p** = 1.08 M MB/s — the 5568×3712 sensor gives a 4:3 window; the 3:2 target of
   "idea 1" was 3840×2640 (the height edits are already mapped: 0x1136E134, 0x101245E2, 0x11369496, the
   pyramid) — 2880 goes the same way.
3. **Vertical squeeze** (their 6.9K trick) — for us it hits the 3840 width limit [CAM], i.e. a 3840×1920-class
   anamorph is possible but not the full sensor width (5568) — a lower priority.
Before the experiments: compute "largest_rows_that_fit" by their method — find the EXPEED memory manager in
eg1630 (unit tables, parent pools) and make sure the buffers do not overflow before the encoder.

### 4.4 PAL/50Hz tables [S→a static step]
On Sony the biggest modes live ONLY in the 50Hz/PAL table (mode 0x880 vs 0x8c0 NTSC). Our ceiling was found
at 25p — compare rows 20–23 (0x106459CC) and their PAL/NTSC neighbors: the allowed fields may differ.

### 4.5 NR/limiter flags and quality [S→search]
Their single word turns off spatial+temporal NR and the high-ISO limiter. Search eg1630 for a processing-flags
word (SHD/CAMNR analogues) — we also have an advantage: the "stock vs Linux" comparison is already worked out
via the lcdsnap method.

### 4.6 Display/LCD: their step S16 — a hint for INTF=0 (task for a check on the camera #1)
Their screen stage = 18 words, including the panel "fit word" and frame tables. Our panel accepts 169 words,
but DCORE does not compute. Their dump categories (panel: type, fit word, frame tables) are a concrete
checklist of which registers to still capture on the live camera around 0x2014xxxx. The B/A/C/D experiments
from the Linux results remain the first thing to do.

### 4.7 Firmware diffs Z50↔Zfc↔Z30 (port_addr.py) [S→a static step]
The same EXPEED 6, firmwares download freely; their experience — same-generation camera tables differ by a
constant shift. Diffing the 0x106459CC analogues across the three bodies may yield ready mode rows (e.g. the
Z30's 1280×720×60p — rows 20–23 — are "empty", and a neighbor may have something enabled).

### 4.8 Speedup [HYP]
A burst80 analogue: burst timings in eg1630; plus measure the full readout time of 5568×3712 (Sony's
full-height ~26 ms → a 36.7 fps ceiling) — that gives an honest open-gate fps ceiling for the Z50.

### 4.9 Infrastructure [methodology]
fx2read dump categories → our r48 scripts; guards + SHA-256 identification; Unicorn emulation of subsystems
(already doing it); the AGENTS.md forbidden categories in the policy for any persistent component.

### 4.10 What NOT to transfer
Sony PTP/SDIO opcodes (we have direct Linux), the PMCA store, ARM64 BIONZ XR artifacts, attempts at >25p over
the full window without a readout audit (Sony: 50p+ crashes the camera).

---

## 5. The "closest to the Z50" ranking (across both agents)

| Place | Object | Closeness |
|---|---|---|
| 1 | **arcanelantern fx2-kit** | not silicon but the task: the same starting ceiling 3840×2560@25p + PAL tables + beyond-5.7K + the fullest pipeline and PORT_NOTES |
| 2 | **arcanelantern a6700-kit** | APS-C 6192×4128 ≈ our sensor 5568×3712; the window rules (start row mod 4, PDAF parity) apply to our phase AF |
| 3 | **gueipul sigma-fp-l-opengate-cinemod** | open gate on a Milbeaut camera — the closest-by-silicon precedent |
| 4 | leogenot a7m4 open-gate | bitrate tables vs menu labels, I/P-only |
| 5 | jeromykovatana opengate-studio | RAM-only discipline, 3:2 MP4 headers, the rtmd gyro |
| 6 | a7iii-kit (old BIONZ X) | frontend-register bisection — methodologically our peek/poke world |
| 7 | Ma1tch/ma1co PMCA + OpenMemories-Docs | the SoC/protocol knowledge base |

## 6. Next steps (the coordinator's recommendation)

1. **Statics (cheap, immediate):** (a) a diff of the 0x106459CC analogues Z50↔Zfc↔Z30 by the port_addr
   method; (b) a PAL/NTSC comparison of rows 20–23; (c) the bitrate table + card-speed gate search;
   (d) NR/limiter flags; (e) a codec selector near 0x24070000 (HEVC — with low expectations, §4.1).
2. **Camera (when it connects):** first the B/A/C/D LCD experiments (INTF≠0 is the criterion), then the
   open-gate experiments of §4.3 (30p and 4:3 2880) over the replay pattern, a bitrate ladder 180→280.
3. **Linux:** port the fx2read categories into r48 dump scripts (identity/SHA-256, the sensor shadow, the
   panel fit word/frame tables, the memory-manager workspace).
4. **Policy:** include the AGENTS.md forbidden categories (ArcaneLantern) in the rules for any persistent
   Z50 component.
5. Optionally fetch: ArcaneLantern priority 3 (a9iii 30p, zve10ii menu renaming, fx6, a7rv 61MP binning) and
   the optional A2 list — as needed.

Primary sources: [`a1-arcanelantern/REPORT-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a1-arcanelantern/REPORT-RU.md) (the 18-repo table, the technical dissection, the 12-idea
checklist), [`a2-sony/REPORT-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a2-sony/REPORT-RU.md) (the Sony SoC map, 30+ projects, portability), the INTERIM files next to
them. English copies: [../github-round-2026-12-03/](../github-round-2026-12-03/README.md).
