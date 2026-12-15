# A1 — FINAL REPORT: the ArcaneLantern GitHub organization

[Русская версия](a1-arcanelantern-REPORT.ru.md)

> Archival document. Original: [`Z:\proshivka\isledovania\2026-12-03-github-round\a1-arcanelantern\REPORT-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a1-arcanelantern/REPORT-RU.md), 2026-12-03.

**Date:** 2026-12-03 | **Sub-investigation:** A1 of the GitHub scan series of 2026-12-03 | **Goal:** portability of the ArcaneLantern work to the Nikon Z50 (EXPEED 6 / Milbeaut M-10V)

---

## 1. Summary (TL;DR)

**ArcaneLantern is a GitHub ORGANIZATION** (created 2026-11-18, 18 public repos, all pushes up to the day of the study). It is the world's most active camera-modding project on the topic of **open gate**: they taught Sony cameras (A7 IV, A7S III, FX3, FX2, FX30, ZV-E1, A6700 etc.; SoC BIONZ XR, NOT Milbeaut) to record **the whole 3:2 sensor in video** via temporary RAM patches over USB.

**What they have working on cameras that we lack on the Z50:**
1. 3840×2560@25p PAL — **we have it too** (our ceiling); for them it is the base mode on 8+ cameras.
2. **5760×3840 (5.7K) @24p/25p, 300 Mbps** — recorded on the A7 IV, the FX30 kit is ready, PAL-only up to **6528×4288 (28 MP)** on the FX2.
3. **6912×2880 (2.4:1)** — the whole sensor by width with a 1.6× vertical squeeze (anamorphic-native mode).
4. **HEVC instead of AVC at 25p PAL** — a patch of TWO instructions in `mpr_SetMovieRecParam` (`mov w0,#2 → mov w0,#7`).
5. XAVC S-I (All-Intra) at open-gate sizes; **S-I recorded as I-only HEVC (~325 Mbps)**.
6. **Noise reduction and the high-ISO limiter off** (one word: the SHD/CAMNR/YAP/LIM28 flags).
7. **Adding menu items in RAM** (De-Squeeze Display, 9 variants, custom keys) and renaming items.
8. **Burst speedup** (100→80 ms interval, 12.49 fps Hi+) and the card-speed check off (V90).
9. Infrastructure: Unicorn patch emulation, a camera simulator, read-only checks, dump tools, an Android APK, a GUI, a Raspberry Pi dongle.

**Direct code portability: ZERO** (BIONZ XR ≠ EXPEED 6; another delivery vector: theirs is the USB service protocol + libJit.so, ours is the SAPP card loader — ours is even stronger: full Linux with a console).
**Methodology portability: VERY HIGH** — their 5-step patch structure (raw write buffer → sensor tables → output size → encoder → screen) maps 1:1 onto our stack (power island 3 = 0x04287000 → the 0x106459CC mode table → DCORE → H.264 0x24070000 → JDS DISP). Their crash forensics, buffer math, bisection, emulation, and safety rules all apply directly.

**Closest to the Z50 by sensor: A6700 / ZV-E10 II / FX30** (APS-C, sensor 6192×4128; ours is 5568×3712). **Closest by task archetype: A7 IV** (the same first 3840×2560 ceiling they have already pushed to 5.7K/6.9K).

---

## 2. Who ArcaneLantern is

- The GitHub organization `ArcaneLantern` (id 358149642), profile: https://github.com/ArcaneLantern
- Goal (from the profile and the media): "extend Sony Alpha and FX cameras starting with the A7IV, where full-frame open gate has been proven and is working", plus lifting the 15 fps third-party-lens limit.
- Coverage: SonyAlphaRumors, YouTube ("hacking the A7IV to shoot 5.7K Open Gate", "AI-assisted firmware hacking").
- Community: Discord (server id 1572476739429597224), Ko-Fi donations; "could also use donated camera time testing patches for cameras I do not currently possess".
- Work model: a base kit on the A7 IV (the author's camera) → ports to other cameras by contributors → every port is verified against the camera's own firmware (SHA-256 of the update files) and emulation → testers verify on hardware (issues = the lab journal).
- Lineage (dependencies, cited by themselves):
  - `Erlla/sony-a7m4-custom-firmware` — proved running native code on the A7 IV via the USB service protocol;
  - `ma1co/Sony-PMCA-RE` — switching Mass Storage → Service Mode (vendored by them in third_party, MIT);
  - `DavidBuchanan314/fwtool.py` (a fork of ma1co/fwtool.py) — unpacking Sony firmware;
  - `leogenot/sony-a7iv-feature-research` — the documented service routine of the A7 IV (docs/OPEN_GATE.md).

---

## 3. Complete repository list (18)

| # | Repo | Camera (fw) | SoC | Language | ★ | Size | Last push | Open gate status |
|---|---|---|---|---|---|---|---|---|
| 1 | `.github` | org profile | — | — | 5 | 92KB | 2026-11-26 | — |
| 2 | `a7iv-open-gate-test` | Sony A7 IV (6.02) | BIONZ XR | Python | **167** | 40MB | 2026-12-03 | **WORKING**: 4K OG, 5.7K@300Mbps, 6.9K, S-I, S-I-HEVC, HEVC25 |
| 3 | `a7siii-open-gate-test` | A7S III (5.01) | BIONZ XR | C | 51 | 53MB | 2026-12-03 | WORKING (1 tester): 3840×2560; 4224×2816 pixel-perfect |
| 4 | `a7cii-open-gate-test` | A7C II (2.01) | BIONZ XR | C | 74 | 21MB | 2026-12-03 | Port of a7iv; De-squeeze menu confirmed |
| 5 | `zve1-open-gate-test` | ZV-E1 (2.02) | BIONZ XR | C | 72 | 21MB | 2026-12-03 | WORKING: 4K OG, 4224×2816 (PAL 25p), hevc25, burst80 |
| 6 | `fx3-open-gate-test` | FX3/FX3A (7.02/2.02) | BIONZ XR | C | 86 | 24MB | 2026-12-03 | WORKING (2 testers): 4K OG; 4224×2816 |
| 7 | `fx2-open-gate-test` | FX2 (1.01) | BIONZ XR | C | 9 | 26MB | 2026-12-02 | **WORKING**: 3840×2560 NTSC+PAL; PAL>5.7K up to **6528×4288**; HEVC25; De-squeeze menu |
| 8 | `a7iii-open-gate-test` | A7 III (4.04) | BIONZ X (old) | Python | 93 | 1.1MB | 2026-12-02 | In development: tests 20/21 with live picture (frontend registers) |
| 9 | `fx30-open-gate-test` | FX30 (6.01) | BIONZ XR | C | 55 | 21MB | 2026-12-03 | WORKING: 4K OG (NTSC/PAL); 5.7K state ready |
| 10 | `fx6-open-gate-test` | FX6 (6.02) | BIONZ XR | Python | 9 | 35MB | 2026-12-02 | WORKING (2 testers): 3840×2560 XAVC-I/L |
| 11 | `a7c-open-gate-test` | A7C (2.03) | BIONZ X | Python | 31 | 113KB | 2026-12-03 | Kit 1: read-only check only |
| 12 | `a1ii-open-gate-test` | A1 II (4.00) | BIONZ XR | C | 2 | 20MB | 2026-12-02 | UNTESTED; the direct approach does NOT work → the new "3x3" method |
| 13 | `a6700-open-gate-test` | A6700 (2.00) | BIONZ XR | C | 68 | 36MB | 2026-12-03 | Contrib port WORKING (on its port author's camera); 4K OG + 5.76K; T5 exact 3:2 |
| 14 | `a1-open-gate-test` | A1 (4.00) | BIONZ XR | C | 5 | 19MB | 2026-12-02 | UNTESTED (target 3840×2560) |
| 15 | `a7rv-open-gate-test` | A7R V (4.00) | BIONZ XR | Python | 6 | 17MB | 2026-12-02 | UNTESTED (61MP, 2x2-binned 4752×3168) |
| 16 | `a9iii-open-gate-test` | A9 III (4.00) | BIONZ XR | Python | 1 | 17MB | 2026-12-02 | UNTESTED; +30p variant; global shutter |
| 17 | `zve10ii-open-gate-test` | ZV-E10 II (1.02) | BIONZ XR | Python | 9 | 17MB | 2026-12-03 | UNTESTED; APS-C; target 4K OG + 5760×3840 |
| 18 | `a7s-open-gate-test` | A7S I (3.20) | BIONZ X (2014!) | Python | 2 | 45KB | 2026-11-30 | WORKING: 3:2 live view and recording — a patch of **2 code bytes** |

SoC conclusions: ALL Sony units are BIONZ X / BIONZ XR (Sony's own, ARM64, Linux inside: `/proc`, the `/tmp_wbshd` RAM disk, the `liro` kernel module, kprint). **They have NO Milbeaut/Socionext.** The closest architectural parallel is not the SoC but the *structure of the video pipeline* (a coprocessor of sensor tables + a main processor with buffer/codec tables + a camera application with menus), which EXPEED 6 organizes similarly (we already see this in our own findings: the 0x106459CC mode table, DCORE, the H.264 block).

---

## 4. Technology breakdown (what exactly they have implemented)

### 4.1 Delivery vector (ours is DIFFERENT and stronger)
Theirs: USB Mass Storage → PMCA-RE service login → writing `/tmp/jiritsu/libJit.so` into the service partition → the camera immediately loads the .so → the constructor executes the patch (memory only) → the .so is deleted. Everything dies when the battery is disconnected.
Ours: the SAPP card loader boots a full-fledged Linux r48 with a USB CDC ACM console (peek/poke). This is stricter and more powerful: we have a shell; their fx2read.c (freestanding, no libc, direct syscalls) is essentially a poor man's shell. Their dump infrastructure ports to our Linux as ordinary scripts/programs.

### 4.2 Anatomy of the open-gate patch (their 5 steps ↔ our map on the Z50)

| Their step (fx2/a7iv) | What they change | Our counterpart on the Z50 | Comment |
|---|---|---|---|
| 1. Raw write buffer (L13, `dmmwb4688_v1`) | 4 memory-manager words: the RAW write buffer 27,864,320 → 33,003,520 B (3958→4688 rows) | Sensor capture buffers; our "power island 3" 0x04287000, the EXPEED memory manager | Their `largest_rows_that_fit: 5213` in the 73.4MB parent buffer — a METHOD for computing our ceiling |
| 2. Sensor (L5/P5/H5/K5, `ogsq`, `ogh2560`) | 11 sensor-table cells + 2 image-mode records (0x8c0 NTSC / 0x880 PAL) + 31 bytes of the stored mode record: a 7008×4672 sensor window, full height | The 0x106459CC video-mode table (rows 20–23 are pre-wired!), sensor registers | They have per-mode tables: geometry 16×12B, crop 25×20B, stream windows 25×38B, LC 25×14B, readout 25×20B, column map 25×18B — Nikon surely has a similar structure around 0x106459CC |
| 3. Output size (L16) | 1 word: 3840×2160 → 3840×2560; for 5.7K: 4 scaler units + a buffer request with id 0x43f of size 30.8MB | DCORE/MAIN (JDS DISP 0x20140000), EXPEED resize units | The FX2 lesson: on the FX2 the first scaler pulls the size itself — L16 failed because of a mismatch "first scaler vs second" (4336×2438 vs 4336×2560). Diagnosed and fixed by the new step H5 |
| 4. Encoder (L19/K19, `ogfile2560`) | 101+6 sites: g_videoParamComb (codec-mode rows: height 2160→2560), the av-cam.bin buffer unit-type tables (threshold 8,847,360 px), mode descriptors; for 5.7K: 2 encoder cores, 300 Mbps, I/P only, MP4 headers (tkhd/stsd/PROF) | The H.264 encoder 0x24070000, eg1630 bitrate tables, the MP4 writer | The A9 III lesson: check the bytes that the firmware changes at runtime (0x13ac000), otherwise READY does not add up |
| 5. Screen (S16) | 18 words: LCD 16:9→3:2 (fit word), focus/tracking frame coordinates, De-Squeeze shapes | JDS DISP OSD0/OSD1, the SPI panel (backlight and SPI already work for us) | Their panel is "rear type 3 (3:2), EVF type 2 (4:3)"; step E16 switches the EVF to 3:2 as well |

### 4.3 What WORKS on cameras for them (proven by testers)
- **3840×2560 (3:2) @ 23.976p NTSC and 25p PAL** — on A7 IV, A7S III, FX3, FX2, FX30, ZV-E1, FX6 (XAVC-I/L), A6700 (contrib). The Z50 already works at the same size for us. This is an independent validation of our approach.
- **5760×3840 @24p, 300 Mbps, I/P-only** — A7 IV (recorded), FX2 (tested in emulation via steps K5/K16/K19), ZV-E10 II/FX30 (kits ready). Required: a 0x43f output buffer of 30.8MB in the memory manager, 2 encoder cores, MP4 headers.
- **PAL-only open gate beyond 5.7K on the FX2** (a contributor, PR #18, recorded 2026-11-28): 5760×4224, 6144×3968, 6144×4096, 6528×4224, **6528×4288** — XAVC S 4K 25p; from 6144×4096 recording is 100M 4:2:0 8-bit. WHY PAL-only: 25p (mode 0x880) has its own 50Hz settings table, and the 25p encoder accepts more rows. **This may be a direct hint for our ceiling: our 3840×2560@25p also works via the PAL mode — possibly the 25p rows of the 0x106459CC table have wider tolerances.**
- **6.9K 6912×2880 (2.4:1)** — recorded on the A7 IV: the whole sensor by width (7008 columns → 6912), a 1.6× vertical squeeze (4672→2880 rows) for 1.6x anamorphic. I.e. "read everything, squeeze vertically" — a trick against the encoder row limit.
- **HEVC at 25p PAL** (`hevc25_v1`, PR #19, recorded on a PAL FX2): 2 ARM64 instructions in appFw.so `mpr_SetMovieRecParam`: VideoParamComb XAVC S 4K 4:2:2 10-bit: `mov w0,#2` → `mov w0,#7` (AVC→HEVC). Separately: **XAVC S-I as I-only HEVC ~325 Mbps** (every frame is an IDR) — recorded on the A7 IV.
- **NR/LIM28 off** (`nrsoff`, `nrslim28off`, `lim28off`): one 32-bit word of SHD/CAMNR/YAP/LIM28 flags — temporal+spatial NR off + the high-ISO limiter off. "ISO 12800: ~1.45x more noise in the shadows, but no detail smearing".
- **De-squeeze menu** (`dsqmenu_v7`, steps U37/U38): 9 items (3:2, 2:1, 2.25:1, 2.39:1, 2.55:1, 1.33V–1.7V) in the Display Option menu, movie+stills, custom keys; the menu tables are patched (texts/values/events/row count/custom-key list/two startup maps) + a small code block with 245 cases. On the ZV-E10 II — **renaming an invisible item** "Viewfinder Magnifi." to "De-Squeeze Display" (reuse).
- **3:2 viewfinder** (E16, PR #23) — recorded on a PAL FX2.
- **Speedups and unlocks (ZV-E1 contrib)**: `burst80_apply` — RAW Hi+ interval 100→80 ms (12.49 fps); `cardspeed_apply` (FX30) — the card-speed check off (V90 for S-I / V60 for 200M) — e.g. for NVMe in a CFexpress Type A adapter.
- **A7S I (2014, BIONZ X): a patch of 2 code bytes** — every Movie recording requests a 3:2 window instead of 16:9. The reference "minimal path".

### 4.4 Their limitations (important for our expectations)
- 50p/60p/100p/120p open gate is IMPOSSIBLE on full-frame Sony: a full sensor read is ~26 ms/frame (the stock fastest full-height mode is 36.7 fps). I.e. 30p is the limit, and only as a separate step (A9 III `rate30`).
- 5.7K does not play back in-camera (recording is fine, playback is not; retrying playback on the FX3 hangs the camera).
- Scaler limits: the unit width is a multiple of 32 (4240 → 4224 max on A7S III/FX3/ZV-E1); a 2-unit scheme with a seam.
- Sensor window rules: start row ≡ 2 (mod 4), an even number of PDAF blocks, the margin rule; violations → block/artifacts.
- A1 II: "make the camera's own 4K sensor mode read the full sensor height — that cannot work" — on some cameras the direct approach is a dead end, a workaround is needed (their "3x3").
- Changing fps/format WHILE a patch is applied → a controlled camera restart (the patch drops off — by design).
- **The lost-camera incident (2026-11-28)**: a persistent startup loader to flash without emulation → boot-loop → the camera unavailable. The outcome is a hard AGENTS.md: forbidden lists of flash tools (`mkdosfs`, `pformat.elf`, `ud_fsys_format.elf`, `loader_writer.sh`, `dmode`, `preload`, `Backup.bin`, `ld.so.preload` rewrite, remount, insmod/reboot, sshd), mandatory self-deletion (2 cold boots without the card), steps pinned by SHA-256 only. **A direct checklist for our SAPP loader (we are in a better position: we boot from the card and do not touch flash — but their categories of prohibitions should be built into our policy).**

### 4.5 Quality infrastructure (the whole methodology is transferable)
1. **Designs as data**: `designs/*.json` — every patch = a list of sites {binary, ram_address/file_off, old/new hex, code: bool, note} + a summary (numbers, thresholds, "largest_rows_that_fit"). Patches are versioned (`_v1`→`_v3`).
2. **Guards**: every site stores the stock bytes; write only on a 100% match; read-back; auto-undo.
3. **Read-only check** before any step: a VERDICT READY/NOT READY + camera/firmware identification by the SHA-256 of three libraries from /proc/self/maps; cameras of different families give each other NOT READY ("kits cannot be mixed up").
4. **Unicorn emulation**: firmware subsystems run on their own code (emu_record_selector, emu_drvparam — a stored-record calculator, emu_size_table, emu_mp4_meta, emu_lcd); "Run alone in emulation, the set-up gives byte for byte the values the tester's camera saved".
5. **A camera simulator** (model FX2 / simulated camera): the whole patch plan is run "over the wires" before the camera; the packets match byte-for-byte.
6. **Dump forensics**: the memory map, logs (`/log`, kprint), the sensor register shadow (column 5 = 127/129 rows), stored records, resize pages (7008×4672, 4336×2438), the memory-manager workspace (54 pages from 0x21a5000, unit objects with the keys 0x57f/0x6fa/0x43f/0x2d9), the panel (type, fit word, frame tables, de-squeeze words), the snapshot area (0x09A21E00, 48MB, SOLID_SSHOT — survives a restart).
7. **Crash analysis**: the kprint task CAM_VD_SEQUENCE, data abort pc/lr/DFAR, an intentional abort on an 11-frame timeout "FW: S-Ele Refresh ng force exception"; crash-signature recognition across cameras (the same signature on A7 IV F662/F667 and ZV-E1).
8. **Step bisection**: tests 1–7 (band → squeeze → +output size → +encoder → real rows → +REC → fallback F16); on the FX6 the same ladder independently pointed at L16.
9. **Address porting** (`port_addr.py`): MOVW/MOVT pairs → voting by code matches (match_seed.vote) → diff alignment of the disassembly (diff_consts.listing) → a twin address in another build. Every port is verified by 20–60 emu checks.
10. **Cross-camera invariants**: "The FX2 has the A7 IV's sensor: same video modes, same sensor tables and register matrix, same stored records from the FX2's own calculator"; the tables of different cameras of one generation differ by a constant shift (A6700 av-cam.bin = FX30 + 0xf90 per table).

---

## 5. Comparative analysis: what is closest to the Z50 and what is portable

### 5.1 Ranking by closeness to our task
SoC kinship: **zero for all of them** (BIONZ ≠ Milbeaut). I rank by *architectural and task closeness*:

| Place | Kit | Why it is close to the Z50 |
|---|---|---|
| 1 | **a6700** (+ zve10ii, fx30) | An APS-C sensor 6192×4128 (a relative of our 5568×3712); their stock 4K = a 5952×3348 window with a 165/191 squeeze — our numbers will be of the same order; the PDAF window rules apply to our sensor with phase AF |
| 2 | **fx2** | The fullest porting pipeline + PAL tables (our ceiling was found at 25p PAL!) + PAL beyond-5.7K + HEVC25 + the De-squeeze menu + 46KB PORT_NOTES + safety rules |
| 3 | **a7iv** | The base kit; the same starting 3840×2560 ceiling as ours; all the advanced modes (5.7K/6.9K/S-I/HEVC25) come from here |
| 4 | **a7iii** | The old generation = brute-force work through frontend registers (link generator windows, per-frame strides) — methodologically the closest to our raw peek/poke over DCORE |
| 5 | **a1ii** | The lesson "the direct approach does not work on all cameras" + the alternative 3x3 method — an insurance in case our power-island-3 path hits a wall |
| 6 | **zve1** | The speedup (burst80), hevc25, 4224×2816 pixel-perfect, PAL mode 0x820 |
| 7 | **a7siii/fx3** | The multiple-of-32 scaler limits; N16 output planes; "playback must not be retried" |
| 8 | **a9iii** | 30p open gate; the lesson about runtime bytes in checks |
| 9 | **a7s** | The minimal patch (2 bytes) — an inspiration for a "cheap" 3:2 on the Z50 |

### 5.2 Concrete transferable ideas for the Z50

**(A) Open gate BIGGER/HIGHER-QUALITY than our 3840×2560@25p:**
1. **Computing the ceiling through buffers, like theirs**: their `dmmwb4688` + `largest_rows_that_fit` — the method: find the EXPEED memory manager in eg1630 (unit/key tables, parent pools), compute the "largest_rows_that_fit" for our frame. Their buffers grew by 18% (27.8→33MB) with one word — for us it is probably also one word in a pool table.
2. **The PAL path**: their biggest modes (up to 6528×4288) work ONLY at 25p PAL through a separate 50Hz table. Our ceiling was found at 25p — research rows 20–23 of the 0x106459CC table and their 50Hz equivalents: possibly the 25p rows allow more rows/width than 24p.
3. **Vertical squeeze against the encoder limit** (their 6.9K 6912×2880): read the Z50 sensor fully (5568×3712), give the encoder vertically squeezed rows (e.g. 5568×2880 ≈ 2:1 → an anamorphic file, stretched in post) — bypasses the row limit, gives maximum width. Our encoder is 1.28–1.31M MB/s: 5568×2880@16.6px → 5568/16=348, 2880/16=180 → 62,640 MB/frame × 25p = 1.57M MB/s — above the limit; ×21p = 1.32M — at the edge of the possible; the 5376×2880@25p variant = 1.318M — within the limit. The numbers must be measured, but the direction is workable.
4. **I/P-only + raising the bitrate** (their 100M→300M at 5.7K; "100Mbps caused too much blocking"): for us, check whether eg1630 has a bitrate table for our mode and whether it can be raised (their path: editing a g_videoParamComb analogue + a quality descriptor).
5. **Multiplicities**: their scaler requires a multiple of 32 per unit — check our DCORE/H.264 requirements (our 3840×2560 = 240×160 MB — a multiple; wider — watch the multiplicities).
6. **The 3x3 method / workarounds** (A1 II kit v4) — if the direct "power island 3" path hits a wall, there is a breakdown of alternatives there.

**(B) Quality/bitrate:**
7. **Searching for NR/limiter flags in eg1630**: for Sony, 1 flag word (SHD/CAMNR/YAP/LIM28) switches off spatial NR + the high-ISO limiter. In eg1630, look for a similar processing-settings structure (besides the temporary one — on our Linux one could also patch files on the card statically... but carefully).
8. **cardspeed_apply** (FX30): if Nikon has a card-speed check (our bitrate limit may be connected to it) — find and switch it off.

**(C) The HEVC trick (the main "carrot"):**
9. Their patch is `mov w0,#2 → mov w0,#7` in `mpr_SetMovieRecParam` (VideoParamComb: AVC=2 → HEVC=7). The key question for us: **is there a HEVC path in eg1630_026000.bi?** Arguments "for": EXPEED 6 is one family with the Zf/Z6III; the Z6III records 5.1K/6K N-RAW and HEVC; hence the HEVC encoder (or at least the codec tables) is physically present on the die/in the firmware of the family. Plan: grep the eg1630 strings/tables for HEVC/h265/hvс; look for a "VideoParamComb" analogue (a table of codec-mode rows with height/profile fields — their format is visible in ogfile2560_hs_s_v1.json); look for a codec switch near our H.264 0x24070000. If there is no HEVC in eg1630 — NIKON has no HEVC on EXPEED 6 of the Z50 class at all (does the Zf record HEVC? — check the specs; if yes, the odds are high).

**(D) Speedups:**
10. Their burst80 (the burst interval as one RAM word): in eg1630 look for burst-shooting timings — we have full access via Linux, this is easier for us than for them.
11. Their experience with "full-height read-out ~26ms/frame" (36.7 fps max): we must measure the physical read limit of 5568×3712 — this will give an honest fps ceiling for any Z50 open gate.

**(E) Linux/display:**
12. **fx2read.c as a template for a Z50 dump tool**: our Linux is already booted — their dump categories are portable as ordinary programs: /proc/self/maps + SHA-256 of the mappings (firmware identification), /sys/module/*/parameters, /proc/driver/*, memory pages (coprocessor→for us: DCORE 0x20140000+, H.264 0x24070000, the island 0x04287000), the sensor register shadow, the memory-manager workspace, "the panel: type, fit word, frame tables, de-squeeze words" — we have the SPI panel words and DCORE.INTF 0x20145214=0 — their "fit word/frame tables" category directly shows WHAT to look for next on our side.
13. **The screen step S16 → our JDS DISP**: their 18 words of the screen step (fit word + focus-frame coordinates + de-squeeze shapes) — a checklist of OSD0/OSD1 registers for displaying a picture on the Z50 LCD.
14. **Menu de-squeeze/overlays**: we have "no hidden menu rows", but their technique of ADDING items (menu tables + a code block) and renaming items is applicable both in RAM and (for us, with Linux) potentially in overlays.
15. **port_addr.py**: porting addresses between eg16xx firmwares (Z50 2.60 ↔ Zfc ↔ Z30 ↔ other 2.x versions) via MOVW/MOVT + code voting. The Nikon Zfc/Z30 firmwares (the same EXPEED 6, freely downloadable) may contain enabled modes that the Z50 lacks — diffing their 0x106459CC-analogue tables may immediately yield the missing rows.

**(F) Safety:**
16. Their AGENTS.md is a ready-made policy for persistent components: categories of forbidden flash operations, self-deletion, SHA-256-pinned steps. Our SAPP/Linux boots from the card — but when going beyond "pure RAM", take these rules as they are.

### 5.3 What they LACK and what we have (our advantages)
- A full-fledged Linux on the camera with a shell (theirs — a limited service session through a .so constructor, every byte over the USB protocol).
- A free choice of kernel version/modification; peek/poke without the "unplug-replug" cycle; logs not through a RAM disk.
- We are not limited to "memory only": for us persistence via the card is in principle available (we deliberately avoid flash for their own reasons).
- They have NO Milbeaut experience; their IP blocks (Sony image processor) do not match JDS DISP/DWC DSI — a direct register reuse is impossible, only by categories ("fit word", "frame tables", "scaler units", "memory manager keys").

---

## 6. DOWNLOAD LIST

Priority 1 — must download:

| URL (git clone) | Folder | Reason |
|---|---|---|
| `https://github.com/ArcaneLantern/fx2-open-gate-test.git` | `arcanelantern_fx2-open-gate-test` | The fullest pipeline: PAL 3840×2560@25p + beyond-5.7K up to 6528×4288 (PAL-only, via the 50Hz table!), HEVC25 (2 instructions), the De-squeeze menu, 46KB PORT_NOTES (crash forensics, the memory manager, buffers), Unicorn emulation, fx2read.c — a dump-tool template for our Linux, AGENTS.md — a loader safety policy |
| `https://github.com/ArcaneLantern/a7iv-open-gate-test.git` | `arcanelantern_a7iv-open-gate-test` | The project base (167★): the designs/*.json library (g_videoParamComb, unit-type buffers, mode descriptors — table formats for searching analogues in eg1630), 5.7K/6.9K (the vertical squeeze against the encoder limit), S-I/SI-HEVC ~325Mbps, hevc25_v1.json, nrsoff/lim28off, an Android APK |
| `https://github.com/ArcaneLantern/a6700-open-gate-test.git` | `arcanelantern_a6700-open-gate-test` | APS-C 26MP (a relative of the Z50 sensor 5568×3712): a contrib port, sensor window rules (start row 2 mod 4, PDAF-block parity, margin), the T5 exact 3:2 window, 6016×3980 buffer math |
| `https://github.com/ArcaneLantern/fx30-open-gate-test.git` | `arcanelantern_fx30-open-gate-test` | APS-C video: the 5.7K state, cardspeed_apply (the V90 check off — our bitrate limit may have the same switch), the v1→v2 lesson "What v1 got wrong", a 396-line README |

Priority 2 — desirable to download:

| URL (git clone) | Folder | Reason |
|---|---|---|
| `https://github.com/ArcaneLantern/zve1-open-gate-test.git` | `arcanelantern_zve1-open-gate-test` | hevc25 (4:2:0 8bit→HEVC 4:2:0 10bit), burst80 (the RAW burst speedup 100→80ms), 4224×2816 pixel-perfect, PAL mode 0x820 |
| `https://github.com/ArcaneLantern/a7iii-open-gate-test.git` | `arcanelantern_a7iii-open-gate-test` | The old generation: frontend-register bisection (link generator windows, per-frame strides) — the methodology closest to our raw peek/poke; the stock 1.2x crop mode (drive 0x13) as a ready fallback mode |
| `https://github.com/ArcaneLantern/a7siii-open-gate-test.git` | `arcanelantern_a7siii-open-gate-test` | The multiple-of-32 scaler-unit limit (4240→4224), N16 output planes, 4224×2816 pixel-perfect, "do not retry playback" |
| `https://github.com/ArcaneLantern/a1ii-open-gate-test.git` | `arcanelantern_a1ii-open-gate-test` | The lesson "the stock 4K sensor mode cannot read the full sensor" + the alternative 3x3 method — an insurance for our power-island-3 path |

Priority 3 — optional (small ones):

| URL (git clone) | Folder | Reason |
|---|---|---|
| `https://github.com/ArcaneLantern/a9iii-open-gate-test.git` | `arcanelantern_a9iii-open-gate-test` | 30p open gate (rate30); the lesson about runtime-modifiable bytes in checks (0x13ac000) |
| `https://github.com/ArcaneLantern/zve10ii-open-gate-test.git` | `arcanelantern_zve10ii-open-gate-test` | APS-C; the technique of renaming an invisible menu item (Viewfinder Magnifi.→De-Squeeze Display) |
| `https://github.com/ArcaneLantern/a7s-open-gate-test.git` | `arcanelantern_a7s-open-gate-test` | A patch of 2 code bytes → 3:2 live view and recording (the minimal-path reference, 45KB) |
| `https://github.com/ArcaneLantern/fx6-open-gate-test.git` | `arcanelantern_fx6-open-gate-test` | XAVC-I/L; a memory step from a tester; the L16 bisection |
| `https://github.com/ArcaneLantern/a7rv-open-gate-test.git` | `arcanelantern_a7rv-open-gate-test` | 61MP 2x2-binned (4752×3168), first scaler 4336×2560 |
| `https://github.com/ArcaneLantern/a1-open-gate-test.git` | `arcanelantern_a1-open-gate-test` | Duplicates a1ii conceptually; UNTESTED; take only together with a1ii |
| `https://github.com/ArcaneLantern/a7c-open-gate-test.git` | `arcanelantern_a7c-open-gate-test` | Only read-only kit 1 (the questions-first methodology); low priority |

Do NOT download: `.github` (an empty profile); shape duplicates are already covered above.

Note: the total size of priority 1 ≈ 123MB, priorities 1+2 ≈ 220MB, everything ≈ 380MB.

---

## 7. Direct consequences for our project (the idea checklist)

1. **Check for HEVC in eg1630**: grep the eg1630_026000.bi binary for HEVC/h265/profile strings and g_videoParamComb-analogue tables. The Z6III (EXPEED 6) has HEVC → there is a chance the encoder can do it and the Z50 firmware just does not enable it.
2. **Research the 50Hz/PAL tables**: our 3840×2560 ceiling was found at 25p; for Sony the biggest modes live in the PAL table. Compare rows 20–23 (0x106459CC) with their 50Hz equivalents.
3. **Find the EXPEED memory manager and compute largest_rows_that_fit** for an open-gate frame (their method: workspace, unit keys, parent pools).
4. **Vertical squeeze** as a bypass of the encoder limit (their 6.9K trick) — a candidate for a "wider open gate" for us.
5. **The fx2read dump categories** → scripts for our Linux r48: identity (SHA-256 over /proc/self/maps), the sensor register shadow, resize pages, the manager workspace, the panel (fit word, frame tables), /log.
6. **DCORE.INTF 0x20145214=0**: their screen step S16 (18 words: fit word + frame tables + focus frames) — a hint about which fields to look for around DCORE/OSD.
7. **Bitrate**: look for the bitrate/quality table and the card-speed-check switch (their cardspeed/300M path).
8. **NR/LIM28 flags**: find our own processing flag word (for Sony, 1 word switches off temporal+spatial NR and the limiter).
9. **Unicorn emulation**: eg1630 is Cortex-A7 ARMv7 — Unicorn supports it; the emu_*.py builders are ready templates.
10. **port_addr.py**: porting findings between the Z50 2.60 ↔ Zfc ↔ Z30 firmwares (the same EXPEED 6, firmwares freely available) — their table shift between cameras of one generation was a constant (+0xf90).
11. **The AGENTS.md rules** — include them in our SAPP-loader risk policy (prohibition categories + self-deletion + pinned SHA-256).
12. **Sensor physics**: measure the full-read time of 5568×3712 (for Sony full-height ~26ms → a 36.7fps max) — this will give an honest fps ceiling for a Z50 open gate.

---

## 8. Research method and reliability

- Repo list: GitHub REST API `orgs/ArcaneLantern/repos?per_page=100` (2 requests, the limit not exhausted).
- READMEs: all 18 via raw.githubusercontent.com/HEAD (no limits).
- Deep dive: shallow clones of 4 key kits (fx2, a7iv, a6700, zve1) into a local folder `~/al_clones` (outside the source tree); PORT_NOTES.md, designs/*.json, fx2read.c, build_og_fx2.py, port_addr.py, AGENTS.md and the tools/ structure were studied.
- Context: web search (SonyAlphaRumors, YouTube, dependent repos).
- Study files: `INTERIM-RU.md` (interim) and `REPORT-RU.md` (this document); the paths are in the "Provenance" section.
- The clones in `~/al_clones` are a temporary copy on a local (not network) disk; they can be deleted after use.

## 9. Sources

- https://github.com/ArcaneLantern (the organization, 18 repos)
- https://github.com/ArcaneLantern/a7iv-open-gate-test — the base kit
- https://github.com/ArcaneLantern/fx2-open-gate-test — PAL/beyond-5.7K/HEVC25/PORT_NOTES
- https://github.com/ArcaneLantern/fx3-open-gate-test — the FX3 port
- https://github.com/Erlla/sony-a7m4-custom-firmware — the originator of the vector (native code via USB service)
- https://github.com/leogenot/sony-a7iv-feature-research — docs/OPEN_GATE.md
- https://github.com/ma1co/Sony-PMCA-RE — service mode
- https://github.com/DavidBuchanan314/fwtool.py — firmware unpacking
- SonyAlphaRumors (project coverage), YouTube (the 5.7K open gate demo)

---

## Provenance

- workspace: [`isledovania/2026-12-03-github-round/a1-arcanelantern/INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a1-arcanelantern/INTERIM-RU.md) (the interim report)
- workspace: [`isledovania/2026-12-03-github-round/a1-arcanelantern/REPORT-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a1-arcanelantern/REPORT-RU.md) (this document), 2026-12-03
