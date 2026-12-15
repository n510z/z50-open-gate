# Open Gate limits: what was measured, and what stands behind what

[Русская версия](open-gate-limits.ru.md)

Up: [README.md](../README.md)

Evidence classes: **[CAM]** camera / file from camera, **[UNI]** Unicorn, **[QEMU]** QEMU, **[STATIC]** firmware
bytes, **[CALC]** calculation, **[EXT]** claims by other projects' authors, **[HYP]** hypothesis. The emulator
does not prove hardware behaviour.

## 1. Limit summary table

| Stage | Limit | Class | Consequence |
|---|---|---|---|
| Sensor readout | 3780 rows (99.96 % of height); clean rows up to ≈3753, ≈3756 bright, black below | [CAM] | the full sensor height is already read in video |
| Sensor phase rows | correction limit 3439.5 < L ≤ 3451.5 window rows; 12-row pitch | [CAM] | window start 26 is mandatory; the limit register is unknown |
| Resizer T2 | width always 4000; height 2688 works | [CAM] | pipeline width cannot be changed via T2 |
| IMP / pool `0x1B` | 2 × 3984×2688×2 after the live layout (stock 2240 rows) | [CAM] | the layout can be moved live ([`live_layout.py`](../tools/live/live_layout.py)) |
| Final scaler | **width 3856 already kills recording within 0.5 s**; 3840 works | [CAM] | block not found; cause unknown; coefficients correct up to 5568 [UNI] |
| H.264 encoder | ≈**1.28–1.31 M macroblocks/s**; ≥2688 rows; 3840×2560 = 38 400 MB/frame records and decodes | [CAM] | 4K50/60 impossible; 3:2 30p is marginal (1.151 M) |
| Encoder level | 5.1 (`+0xE34 = 51`), 240 Mbps by spec | [UNI] | above 240 needs a level bump in the header |
| NR pyramid | pool-34 slot fits **661** quarter rows | [CALC] | nothing above 660/330 without enlarging the pool |
| Memory | pool `0x2D` = 782 MB entirely the input-frame ring (40–60 frames) | [CAM] | reference frames must not go into `0x8AF00000…0xB987D000` |
| Card | UHS-I only (≈70–90 MiB/s honest) | [CAM] | budget: safe bitrate = worst 1 MiB × 8 × 0.75 |
| HEVC | **absent** in EXPEED 6 (no HEVC block in the IRQ table; 0 hvc1/hev1 strings; appears only in EXPEED 7) | [STATIC] | Zf/Z6III are a different chip generation, nothing to port |
| Watchdog | disabled in the release firmware | [STATIC] | "crash" = hung task; recovery = pull the battery |

## 2. Why 3840×2560 is the ceiling, and why it is still "the full sensor"

Three independent obstacles against "pixel-to-pixel 5568×3712" [UNI+CALC]:

1. **Readout**: video mode decimates T1 = T2 = 7/5 into a 4000-column buffer — always 3976 real
   columns, each sample = 7/5 of a sensor pixel → ~71 % linear resolution at full field of view.
2. **Memory**: a 5568-wide frame needs a ≈1250 MB ring vs a 625 MB pool and a 31.2 MB reference
   frame vs 24.9 MB.
3. **Scaler output**: wider than 3840 kills recording on the camera [CAM] for an unexplained reason.

So 3840×2560 (3:2, square pixels) is the maximum of the current pipeline, and in field-of-view terms
(99 % width, 99.2–99.7 % height) it already *is* the whole sensor. The 3840×2880 (4:3) candidate is
impossible: the sensor is 3:2, height 2880 needs 4175 window rows while 3780 exist [CALC].

## 3. Candidates above 3840×2560 (Unicorn benches + calculation, B4a/B4q)

| Candidate | MB/frame | MB/s (limit 1.28–1.31 M) | Sensor / memory | Verdict |
|---|---|---|---|---|
| **K1 3840×2560 @29.97p** | 38 400 | **1.151 M** | window 3711 ≤ 3780; ring 98.6 % of pool; ref frame 15.4 MB; record gate passed | **fits the model; boots in QEMU**; never on camera |
| K2 3840×2880 (4:3) @25p | 43 200 | 1.080 M | needs 4175 window rows > 3780 | impossible (3:2 sensor) |
| K3 4096×2736 @25p | 43 776 | 1.094 M | ring 680 > 625 MB; width >3840 | fails |
| K4 4224×2816 @25p | 46 464 | 1.162 M | ring 721 > 625 | fails |
| K5 4800×3200 @21p | 60 000 | 1.260 M (3 % below limit) | ring 930 > 625; 21p is a non-existent fps code | fails |
| K6 5376×3584 @16p | 75 264 | 1.204 M | ring 1166; ref frame 29.1 > 24.9 MB | fails |
| K7 5568×3712 @15p/16p | 80 736 | 1.211 / **1.292 M** | ring 1250; ref frame 31.2 MB; 16p above the encoder limit | fails |
| base 3840×2560 @24p | 38 400 | 0.921 M | — | the working recipe [CAM] |

![K1 29.97p candidate card](../images/og-geometry-card-k1-2997.png)
*K1 — the only new candidate that passes the pipeline model (30p).*
![All candidates against the real sensor matrix](../images/og-geometry-card-full-matrix.png)
*Every candidate drawn on the actual 5568×3712 sensor.*

Widths >3840 would additionally need five edits: descriptor row stride `0x101271C4` (3984 → ≥W+16),
x offset `0x10127218` (128 → 0), plane height `0x10127224`, ring slot `0x10127690`, slot count
`0x100AE42C` (40 → 36/34/26/21/20) — plus a second area for reference frames. Even with them, width
>3840 kills recording [CAM] — the cause remains.

## 4. The 3840 width limit: what is known

- There is **no software "width ≤ 3840" comparison** on the recording path: out of 85 instructions
  with the `0xF00` constant (21 `cmp`), none compares the coded size [STATIC].
- The final-scaler coefficient function `0x10127C8E` computes correct isotropic coefficients for
  4096…5568 [UNI]; the job builder `0x1012A2D6` writes any width, but at aspect=1 the horizontal step
  is not recomputed — change width and height only together.
- The x = 128 offset inside a buffer row (`0x10127218`) caps width at 3856, but the 3856 test
  (128+3856 = 3984 ≤ row stride) still kills recording → the offset is not the cause [CAM].
- The final scaler as hardware is not found (unit `0x2020` is the pyramid; IMP does not scale); its
  output never executes in Unicorn or QEMU. **The camera fact "3856 kills recording" is unexplained**
  [HYP].
- Reference from Sony (WonderLantern/ArcaneLantern) [EXT]: "width multiple of 128, height multiple
  of 64; the refusal follows height, not memory" — our 3856/3968 are multiples of 128 and still die,
  so it is not alignment.

## 5. Bitrate, GOP and the card

- Stock: 4K High 144/120 Mbps; camera-proven 180/150 [CAM] and 200/168 (flashed by the third-party
  z50-HighBitrate patch, 177 real) [CAM]. Anything higher — only after a card measurement (VTEST CARD
  SPEED).
- UHS-I budget: safe bitrate = worst 1 MiB × 8 × 0.75. 200 Mbps needs worst 1 MiB ≥ 33 MB/s,
  240 → 40, 280 → 47.
- **Keep GOP 12** (as stock 24p/25p). All-intra (N=1) triples the stream — UHS-I will not survive;
  the encoder itself does not care [CAM].
- Deliver bitrate changes only as a flashed module (proven), never live — a live write to the mode
  table killed a Z5 (see [safety.md](safety.md)).

## 6. What is not found

The phase-row limit register (candidates: PdAf block `0x2006B300..B3FF` ← structure `0xC261EB6C`,
the PixelMappingServ list), the final scaler block, the cause of the >3840 crash, the mechanism of
the N=12 hang in rows 20/21.

A walkthrough of every candidate, register and camera probe for the phase-row limit — in the
dossier [pdaf-row-limit-dossier.md](pdaf-row-limit-dossier.md); the frames of the experiments (grid,
ripple, the recording band) — in the gallery [gallery-raw.md](gallery-raw.md).
