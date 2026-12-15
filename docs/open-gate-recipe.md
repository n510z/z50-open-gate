# Open Gate 3840×2560 recipe: live RAM edits over USB

[Русская версия](open-gate-recipe.ru.md)

Up: [README.md](../README.md)

Status: **[CAM] proven on camera** (clips DSC_0282/0283, 2026-11-20, 24p and 25p; noise/band measured
on the card files). No step writes to the camera flash; every edit is lost at power-off.

## 1. The full command

```
python -B tools/live/live_layout.py                 # S149 memory layout (moves the IMP buffer)
# select Open Gate over USB: OGT1 into REQ 0xD0395EC0, then D0A0 7 -> 1
python -B tools/live/c2.py b --ref1 0xF236B000 --d0a0 2 --start 26 --ch 2640 --pyr 660   # 24p
python -B tools/live/c2.py b --ref1 0xF236B000 --d0a0 1 --start 26 --ch 2640 --pyr 660   # 25p
```

The scripts in `tools/live/` are provided as-is; they depend on firmware images that are not part of
this repository (see [tools/README.md](../tools/README.md)). `--d0a0 2` = 24p, `--d0a0 1` = 25p.

Result: a 3840×2560 (3:2) clip, record start/stop code `0x2001`, live preview survives the stop,
the file decodes without errors (ffprobe/PyAV: 3840×2560, 0 errors, no duplicated frames).

## 2. Pipeline geometry

| Stage | Value in OG |
|---|---|
| Sensor | 5568×3712 active, 3780-row readout window starting at row 26 (sensor rows 35…3752) |
| T1, horizontal | 7/5 decimation → 4000-column vertical resizer buffer (3976 real columns) |
| T2, vertical | 7/5 → 4000×2688 buffer |
| IMP0/IMP1 | no scaling: input 4000×2688, output 3980×2656 at offset (10, 14), pool `0x1B` |
| ISP crop | 3976×2652, of which 2640 rows are used (`--ch 2640`) |
| Final scaler | isotropic 3976→3840 → 3840×2560 |
| H.264 encoder | 3840×2560; reference frames: frame 0 stock, frame 1 → `0xF236B000` |
| Noise-reduction pyramid | quarter 1000×660, eighth 500×330 (`--pyr 660`) |
| Input frame ring | 40 × `0xEB4400` (3984×2580×1.5) |

Field of view: sensor rows ≈35…3752 of the 3780-row window — **99.2–99.7 % of the height** and
~99 % of the width, square pixels. In terms of field of view this *is* the "100 % sensor".

![Working 3840×2560 @23.976 geometry](../images/og-geometry-card-23976.png)
*B4q card for the working recipe. Dashed — readable window rows 0…3780, solid — the 5568×3712 sensor.*

**This is not pixel-to-pixel.** Video readout decimates T1 = T2 = 7/5: every sample corresponds to
7/5 of a sensor pixel, and there are always 3976 real columns (~71 % of the sensor's linear
resolution). Anything wider than 3840 in the current pipeline is final-scaler upscaling and adds
nothing (see [open-gate-limits.md](open-gate-limits.md)).

![Full-sensor frame (flashed build S131)](../images/og-full-sensor-frame-s131.png)
*A frame from the S131 build with baked-in open gate: full sensor field, no band.*

## 3. The PDAF band and its fix

The last two phase-detect rows of the AF sensor (12-row pitch) fall outside the ISP correction range
when the window starts at row 2, producing a band in file rows 2364–2367 and 2372–2375:

![Band, ×30 amplified](../images/og-pdaf-band-x30.png)
*The uncorrected phase-row band at ×30 amplification (older build, same pair of rows).*

The correction limit was measured: 3439.5 < L ≤ 3451.5 window rows. The fix is to move the window to
start 26: both phase rows land inside the correctable area. The `--ch 2640` key (not offY) gives a
clean bottom: tested 2026-11-20 — offY 4/3/1 does not affect the frame bottom, the crop height does.

| Clip (Nov 20) | Command | Band | Bottom |
|---|---|---|---|
| DSC_0277 | `--start 26 --offy 4` | none | 2 black + 2 bright rows |
| DSC_0280 | `--start 26 --ch 2584 --h 2496` | none | clean, but **~96 magenta rows on top** — height 2496 breaks chroma |
| **DSC_0282** | **`--start 26 --ch 2640`** | **none (Y RMS 0.26)** | **clean** |
| DSC_0283 | `--d0a0 1 --start 26 --ch 2640` (25p) | none (0.27) | clean |

## 4. Bottom-of-frame noise and the pyramid

Cause: the pyramid size table `0x11369084` declares quarter 1000×567 and eighth 500×284 = 2268
resizer rows for 4K, while the tall frame uses ~2644. The bottom ~14 % of the frame had no noise
reduction. Limit: the pyramid is written by channel ch2 into pool 34 (4 slots of `0x351A00`) — at
most **661 quarter rows** (4512 B/row + 752 B eighth → 661/330). 660/330 was chosen: the neighbouring
slot is untouched; the last ~12 frame rows remain without NR.

The `--pyr 660` edit: a copy of the table in RAM `0xD038E800` (1000×660, 500×330), both builder
literals (`0x10125C4C`, `0x10126068`) redirected for the duration of recording. Measurement (median
temporal luma noise, 40-row bands): rows 2200–2519 — 1.90–2.01 → **1.53–1.61**.

## 5. What is edited, and why this is safer than flashing

All edits are RAM and table copies; rollback before record stop is automatic (`c2.py restore` forces
it). The encoder reference frame must **not** be placed inside the image area
`0x8AF00000…0xB987D000` (tested: recording dies) — use the freed stock pool-`0x1B` area
(`0xF236B000`) or the heap. After power-off everything disappears by itself.

The resizer stalls if the S96 sensor edit table is armed **outside** a record start (it matches any
register-0 frame). Rule: arm right before `920A`, disarm before `920B` — `c2.py` does exactly that.

## 6. Known residual defects

| Defect | Status |
|---|---|
| Last ~12 rows without noise reduction | pyramid slot limit of 661 rows |
| Weak colour "ghosts" on top (chroma rows ~25–37 and 82–86), ±1.5–2 | unfixed; source not found |
| Recipe does not survive power-off | live edits; baking in — see [mode-table-patch.md](mode-table-patch.md) |
| Width >3840 | kills recording (see [open-gate-limits.md](open-gate-limits.md)) |

## 7. Provenance

Full history: the project working notes of 02/12/25 and the B4a/B4q sub-investigation reports of the
research series of 2026-12-03/04 (workspace, not included). Geometry tool:
`tools/live/og_geometry.py` (computes the candidate table without a camera).
