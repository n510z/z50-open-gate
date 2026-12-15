# Raw Frame Gallery: Video-Pipeline Artifacts by Experiment

[Русская версия](gallery-raw.ru.md)

Frames extracted from the clips of the test builds (series S9x…S137, November 2026) and
diagnostic pictures derived from those frames. The S9x/S1xx builds are project firmware; they are
not part of the tree — their content, verification and history are described in
[z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md). Every caption below states only
what is really visible in the frame and which experiment it belongs to; the conclusions of each
experiment live in the documents linked by its group.

Tags: **[CAM]** — frame or file from the camera; **[CALC]** — diagnostic processing of a camera
frame (contrast stretch, ×30 modulation boost, row brightness profile). The full tag legend is in
the [README.md](../README.md).

> ⚠️ The width/filter edit series (S115…S122) hung the camera dead; the cure is pulling the
> battery. Safety rules: [docs/safety.md](safety.md).

## Contents

| Group | Frames | Document with the conclusions |
|---|---|---|
| [Encoder: the size ladder (ENCTEST)](#1-encoder-the-size-ladder-enctest) | 7 | [encoder-limits.md](encoder-limits.md) |
| [Comb and grid: S115 → S122 → T1=4000](#2-comb-and-grid-s115--s122--t14000) | 9 | [TZ-S121 in z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/archive/docs/TZ-S121.md) |
| [PDAF ripple 7.14 rows (S125)](#3-pdaf-ripple-714-rows-s125) | 4 | [pdaf-row-limit-dossier.md](pdaf-row-limit-dossier.md) |
| [Full sensor: S128 → S131](#4-full-sensor-s128--s131) | 5 | [emulator history, S126…S131](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |
| [Preview and the LCD during recording](#5-preview-and-the-lcd-during-recording) | 7 | [TZ-S121](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/archive/docs/TZ-S121.md) |
| [S97 / S98 / 1080p comparison](#6-s97--s98--1080p-comparison) | 1 | [emulator history, S97/S98](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) |

---

## 1. Encoder: the size ladder (ENCTEST)

An app fed its own frame to the H.264 encoder bypassing the pipeline and ran the size ladder
(ENCTEST-1, clips DSC_0205…0216) and the speed-limit measurement (ENCTEST-2, clips
DSC_0223…0233). Conclusions — in [encoder-limits.md](encoder-limits.md): the encoder accepts
≥2688 rows; the speed limit is ≈1.28–1.31 M macroblocks/s. The green/magenta strip at the bottom
of the frames is the UV plane the encoder read as luma past the frame edge; the orange colour
shift and the grey bands are frames of the limit runs.

![ENCTEST-1 test-clip frame with stock colour.](../images/raw/enctest1-DSC0205.png)
*ENCTEST-1, DSC_0205: an ordinary scene, stock colour — the base frame of the size-ladder series [CAM].*

![ENCTEST-1 frame with a white band on the right and a UV strip below.](../images/raw/enctest1-DSC0210.png)
*ENCTEST-1, DSC_0210: on the right — the white band of unwritten buffer columns, at the bottom —
a narrow UV plane [CAM].*

![High-size ENCTEST-1 frame with the UV plane below.](../images/raw/enctest1-DSC0216.png)
*ENCTEST-1, DSC_0216: a tall frame of the 2688-row series; at the bottom — the UV plane the
encoder read as luma [CAM].*

![ENCTEST-2 frame with an orange colour shift.](../images/raw/enctest2-DSC0223.jpg)
*ENCTEST-2, DSC_0223: a strong colour shift of the whole frame (orange cast) [CAM].*

![ENCTEST-2 frame with the orange shift and the UV plane.](../images/encoder-enctest-2688-rows.jpg)
*ENCTEST-2, DSC_0224: the same colour shift; at the bottom — the green UV plane [CAM].*

![ENCTEST-2 limit-mode frame with a grey band on the right.](../images/raw/enctest2-DSC0232.jpg)
*ENCTEST-2, DSC_0232: a limit run — a grey band of unwritten columns on the right, the UV plane
at the bottom heavily noised [CAM].*

![Second limit-mode ENCTEST-2 frame.](../images/raw/enctest2-DSC0233.jpg)
*ENCTEST-2, DSC_0233: the same — the grey band on the right and garbage in the UV plane [CAM].*

## 2. Comb and grid: S115 → S122 → T1=4000

Background: when the T1 resizer was narrowed to 3446 columns, two grids appeared on the frame —
the internal aliasing of the 13/8 step (period 27.9 rows) and the beating of the second
resampling T1(3446)→IMP1 (the 13–16 px comb, measured on S115). At T1=4000 both grids and the
right band disappeared. The mechanics and numbers — in
[TZ-S121](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/archive/docs/TZ-S121.md) (§3.2–3.3) and in the
[emulator history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md).

![Frame 0 of the S115 build clip, B/W scene.](../images/raw/s115-camera-frame0.png)
*S115, frame 0: the scene in black-and-white; it is the S115 series where the 13–16 px vertical
comb was measured [CAM].*

![Frame 5 of the S118 series: three-band wall](../images/raw/s118-live-fix-frame5.png)
*S118, frame 5: the three-band test wall; on the right — a darkening of the frame edge. The
T2 ≠ 4000 variants of this series hung the recording dead [CAM].*

![Right edge of an S118 frame, crop: magenta noise](../images/raw/s118-rect3228-right-edge.png)
*S118, right edge, 1:1 crop: the unwritten buffer columns — magenta noise (the "right band") [CAM].*

![1:1 wall crop, S122 build](../images/raw/s122-grid-crop-1to1.png)
*S122, 1:1 crop of the wall: the grid of period ≈27.9 rows is almost invisible to the eye
(0.9–2.0 % of luma) [CAM].*

![The same crop in greyscale](../images/raw/s122-grid-crop-1to1-gray.png)
*S122, the same crop without colour: the row structure reads slightly better [CAM].*

![S122 row brightness profile: a 27.9-row sinusoid](../images/raw/s122-grid-profile.png)
*S122, brightness profile of rows 400–1000 (the 20–40-row band): a sinusoid of period ≈27.9
rows, amplitude ±1 % [CALC].*

![Half of an S122 frame with stretched contrast](../images/raw/s122-grid-visible-half.png)
*S122, half of the frame with contrast stretched: the 27.9-row grid is visible as horizontal
stripes [CALC].*

![S122 live view during recording: the right band](../images/raw/s122-lv-during-record-band.jpg)
*S122 series, live view during recording: the right ~14 % of the screen width is the magenta
band of unwritten columns; it never reached the file (described in TZ-S121, §3.2) [CAM].*

![Live view during recording at T1=4000: no band](../images/raw/t1-4000-lv-during-record-no-band.jpg)
*Grid sweep on S108, T1=4000: during recording the picture fills the whole screen width — no
right band [CAM].*

## 3. PDAF ripple 7.14 rows (S125)

The S125 series studied the residual ripple of period 7.14 rows (12 sensor rows — the PDAF phase
row step); the `0x2006b370` register group as the cause of the ripple was rejected —
[pdaf-row-limit-dossier.md](pdaf-row-limit-dossier.md), §2. The context of the phase-row limit —
[open-gate-limits.md](open-gate-limits.md), §1.

![1:1 crop of fine fabric from frame DSC_0138](../images/raw/s125-DSC0138-crop1to1.png)
*S125, DSC_0138, 1:1 crop: fine fabric used to measure the ripple [CAM].*

![DSC_0138 diagnostics: the 20–40-row band, ×30 boost](../images/og-pdaf-band-x30.png)
*S125, DSC_0138, diagnostics (analysis only): the 20–40-row band with ×30 modulation boost —
the ripple shows as regular horizontal stripes [CALC].*

![DSC_0139 diagnostics: the same ×30 boost](../images/raw/s125-DSC0139-grid-band-x30.png)
*S125, DSC_0139, the same ×30 boost: the ripple is much weaker than in DSC_0138 [CALC].*

![Full frame DSC_0139](../images/raw/s125-DSC0139-preview.jpg)
*S125, DSC_0139: the full frame of the test surface [CAM].*

## 4. Full sensor: S128 → S131

The S128/S131 builds — an attempt to read the full sensor (the 3780-row window) with honest 3:2;
described in the [emulator history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) (S126…S131). S128
recorded, but with vertical stripes (two cycles of the 10-slot T1 table, period ≈23 file
columns); S131 (T1 5/3 stored as two cycles) is clean. Per the S131 session log, clip DSC_0160
is the control one, DSC_0161 is 4K30 3216×2160.

![Full frame DSC_0155, S128 build: vertical stripes](../images/raw/s128-0155-full.png)
*S128, DSC_0155: the white sheet of the test scene; vertical stripes across the whole width [CAM].*

![Full frame DSC_0156, S128 build](../images/raw/s128-0156-full.png)
*S128, DSC_0156: the same vertical stripes of period ≈23 columns [CAM].*

![Centre of frame DSC_0156, enlarged](../images/raw/s128-0156-centre.png)
*S128, centre of frame DSC_0156: the stripes are at their most visible [CAM].*

![Frame DSC_0160, S131 build: clean](../images/raw/s131-DSC0160-full-sensor.png)
*S131, DSC_0160: a flat wall without stripes [CAM].*

![Frame DSC_0161, S131 build: clean](../images/og-full-sensor-frame-s131.png)
*S131, DSC_0161 (4K30 3216×2160): no stripes; per the session measurement the column peaks are
0.03–0.05 % against 3.4–3.6 % for S128 [CAM].*

## 5. Preview and the LCD during recording

The stock 4K preview reads only the top ~3176 of 3728 rows and draws the picture shifted; the
PREVIEW COMPARE / PREVIEW STRICT experiments (builds S106–S108) found a 9/2 filter with which
the preview matches the recorded frame. The right band on the LCD appears only during recording
(it is drawn by the screen branch of IMP0, which reads the unwritten columns). Mechanics —
[TZ-S121](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/archive/docs/TZ-S121.md) §3.2. The logs of the S132 and
S137 series did not make it into the collection — their captions rest on the frame contents
only.

![Stock preview: the frame is shifted and stretched](../images/raw/s9x-preview-strict-stock.jpg)
*PREVIEW STRICT, stock preview: the picture is shifted down and stretched (scale 1.15, shift
+94 px) relative to the recorded frame [CAM].*

![Preview with the 9/2 filter: matches the recording](../images/raw/s9x-preview-strict-box9.jpg)
*PREVIEW STRICT, the 9/2 filter (9 taps): scale 0.97, no shift — matches the recorded frame [CAM].*

![The reference recorded frame of the preview-vs-record comparison](../images/raw/s9x-preview-compare-record.jpg)
*PREVIEW COMPARE (S106–S108): the recorded frame the preview variants were compared against [CAM].*

![S132-series live view with a white band on the right](../images/raw/s132-lv-1s.jpg)
*S132 series, live view (1st second): on the right — the white band of unwritten columns on the
LCD. The series log did not make it into the collection [CAM].*

![LCD before recording: no band.](../images/raw/s137-lv-before.jpg)
*S137 series, before the recording starts: no right band [CAM].*

![LCD during recording: the band is there.](../images/raw/s137-lv-record.jpg)
*S137 series, during recording: the white band of unwritten columns appeared on the right [CAM].*

![LCD after recording: no band again.](../images/raw/s137-lv-after.jpg)
*S137 series, after the recording stops: the band is gone [CAM].*

## 6. S97 / S98 / 1080p comparison

Clips S97 (3280×2160, 13/8 filter, right band), S98 (3840×2160, full width, window 26) and 1080p
on the same S98 firmware, one scene; described in the
[emulator history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) (S97/S98, 2026-11-04).

![S97, S98 and 1080p compared under three kinds of processing](../images/raw/s98-compare-s97-s98-1080p.png)
*Columns: as-is ×2, contrast ×10, row-only profile ×40. Top to bottom: S97 (3280×2160, 13/8,
right band), S98 (3840×2160, window 26), 1080p of the same S98 firmware; in the bottom row
profile the stripes are almost gone [CAM].*

## Related documents

- [encoder-limits.md](encoder-limits.md) — the encoder and the ENCTEST ladder (group 1);
- [pdaf-row-limit-dossier.md](pdaf-row-limit-dossier.md) — the PDAF row-limit dossier (group 3);
- [open-gate-limits.md](open-gate-limits.md) — the summary table of pipeline limits;
- [open-gate-recipe.md](open-gate-recipe.md) — the working Open Gate recipe;
- [safety.md](safety.md) — safety rules for reproducing any of this;
- the [emulator history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.md) and
  [TZ-S121](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/archive/docs/TZ-S121.md) — the context of builds S9x–S131.

## Provenance

The frames were extracted from the clips of the test sessions; the source pictures come from the
working folders `workspace: Z:\proshivka\git\images\open-gate\` and
`workspace: Z:\proshivka\git\images\encoder\` (2026-11). The series numbering (S9x, S115…S137)
is the project's test-build numbering; the logs of series S113–S125 and S132–S153 did not
survive into the collection, so the captions of those groups rest on the file names, the frame
contents and the neighbouring documented sessions. The clips and logs are not part of the
repository.
