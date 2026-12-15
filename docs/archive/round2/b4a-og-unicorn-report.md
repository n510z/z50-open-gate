# B4a. “Open gate bigger and better”: Unicorn stands + calculation. Final report

[Русская версия](b4a-og-unicorn-report.ru.md)

> Archival document. Original: [`Z:\proshivka\isledovania\2026-12-03-round2-lut-opengate\b4a-og-unicorn\REPORT-RU.md`](../../../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/b4a-og-unicorn/REPORT-RU.md), 2026-12-03.

Tags (the tags of the original are given in Latin form): Document tags: [UNI] — execution of native firmware code on Unicorn; [STATIC] — statics/SDK; [CALC] (from [P]/[Р]) — calculation by the model (doc 25 §1.2); [CAM] — proven on the camera (from docs 25/12/09/02 and the plan); [HYP] — hypothesis; compounds: [CAM, doc 12 §12.6] — proven on the camera, doc 12 §12.6; [HYP until camera] — hypothesis until checked on the camera.
Date: 2026-12-03..04. Assistant B4a. QEMU was not run (another assistant is in charge of it), there was no camera.
Tags: [UNI] — execution of native firmware code on Unicorn; [STATIC] — statics/SDK; [CALC] — calculation by the model
of doc 25 §1.2; [CAM] — proven on the camera (from docs 25/12/09/02 and the plan); [HYP] — hypothesis.
All execution — on the stock EG module `eg1630_026000.bi` (SHA-256 `57e834fa…d30fc1`) and its copies
with patches of rows 20–23; the builds do not append bytes, they only change the 66+2 stock bytes and the CRC.

The base was reproduced (task 1): the selector at 176 and 5632 inputs — 0 discrepancies; the build of the base patch
matched the a2b reference byte-by-byte (`36d903bc…e022ac`); the stock contract — no conflicts; the “tall”
contract (T2 2688, IMP 2656, pyramid 660/330) — no conflicts; encoder 3840×2560 → 38,400 MB/frame,
level 51; the stock recording gate — 0 deviations. Logs: `out/full/`, `out/contract-*.json`,
`out/enc-geom-stock.json`, `out/recording-stock.json`.

## 1. The candidates table

Columns: SEL — the selector self-check (5632 inputs, “exactly the needed ones differ”, the stock ones untouched);
CODE — the encoder driver wrote out W/H/level (`enc_geom_lab_v2`); MB/s — macroblocks per second against
the hardware limit of 1.28–1.31 million [CAM]; WINDOW — sensor rows against 3780; CONTR — the memory contract
in Unicorn; RING — 40 slots against the pool 0x2D (0x25464000 = 625.4 million B); VERDICT.

| Candidate | MB/frame | MB/s | SEL | CODE | WINDOW | CONTR | RING | Ref | VERDICT |
|---|---|---|---|---|---|---|---|---|---|
| **K1 3840×2560 29.97p** | 38,400 | **1.151 million** | 8/4 pairs ✓ | ✓ (fps 29) | 3711 ≤ 3780 ✓ | no conflicts ✓ | 616.7 ≤ 625.4 (98.6 %) ✓ | 15.4 MB ✓ | **passes by the model** |
| K2 3840×2880 25p (4:3) | 43,200 | 1.080 million | 8/4 ✓ | ✓ | **needs 4175 > 3780** | **conflict at 2986 rows** | 693.2 > 625.4 (max 36) | 17.3 | **does not pass**: the pipeline has nowhere to take the height from |
| K3 4096×2736 25p | 43,776 | 1.094 million | 8/4 ✓ | ✓ | 3718 ✓ | ✓ | **680.0 > 625.4 (max 36)** | 17.0 ✓ | does not pass by memory; width>3840 is not proven |
| K4 4224×2816 25p | 46,464 | 1.162 million | 8/4 ✓ | ✓ | 3711 ✓ | ✓ | **721.5 > 625.4 (max 34)** | 18.0 | the same |
| K5 4800×3200 21p | 60,000 | **1.260 million** (3 % to the limit) | 6/3 ✓ | ✓ | 3711 ✓ | ✓ | **930.5 > 625.4 (max 26)** | 23.2 ✓ | does not pass by memory; 21p — a nonexistent frame-rate code [HYP] |
| K6 5376×3584 16p | 75,264 | 1.204 million | 6/3 ✓ | ✓ | 3711 ✓ | ✓ | **1166 > 625.4 (max 21)** | **29.1 > 24.9 [HYP]** | does not pass |
| K7 5568×3712 15p | 80,736 | 1.211 million | 6/3 ✓ | ✓ | 3711 ✓ | ✓ | **1250 > 625.4 (max 20)** | **31.2 > 24.9 [HYP]** | does not pass; “pixel in pixel” is impossible |
| K7 5568×3712 16p | 80,736 | **1.292 million > 1.28** | 6/3 ✓ | ✓ | — | — | — | — | does not pass by the encoder as well |
| (base 3840×2560 24p) | 38,400 | 0.921 million | ✓ | ✓ | 3711 ✓ | ✓ | 616.7 ✓ | 15.4 ✓ | the working recipe [CAM] |

Notes for the whole table: (1) the excess of “MB/frame > 36,864” (level 5.1) — a known accepted
deviation: 38,400 is already recorded and decoded [CAM], the risk is only third-party decoders/services [HYP].
(2) All candidates with width > 3976 — an interpolation of the final scaler: there are always 3976 real columns in the pipeline,
the T2 buffer = 4000 columns [CAM]; “5568×3712 pixel in pixel” is unachievable in principle —
the field of view is the same as that of the working 3840×2560 (99.2 % of the matrix height), there is no benefit except the number in the title.
(3) The number of ring slots: a depth reduction of 40 → 36 and below is checked neither on the stand nor on the camera [HYP].

## 2. What overflows and which edit is needed

**K2 (height).** The required crop is 2982 rows: T2 must produce ≥ 2982, it reads 2982×1.4 = 4175 window
rows at a maximum of 3780 [CAM]. On the stand the contract with T2/rectangle 2986 gives
`imp_output_rectangle_exceeds_input` (`out/contract-k2-2986.json`). Edits that would not save the day anyway:
`0x1136E134` 2268→2986 makes no sense — the sensor window is stricter. A workaround variant — an anisotropic
final scaler (aspect=0): the coefficients do compute (`out/scaler-width-lab.json`, steps 1.035/0.933),
but the whole pipeline was never driven this way [HYP]; I do not recommend it.

**K3–K7 (the ring, pool 0x2D).** At an output width W > 3840 the row stride of the encoder frame must grow
(3984 → ≥ W+16), and with it the ring slot. Edits per each width unit (all — code+literals in the EG):

| What | Address | Was | Will become (example: K3 4096) |
|---|---|---|---|
| Row stride of the encoder input-frame descriptor | `0x101271C4` (movw) | `0xF90` (3984) | `0x1010` (4112) |
| x offset of the frame in the row | `0x10127218` (`movs r1,#0x80`) | 128 | 0 (otherwise 128+4096 > 4112) |
| Plane height | the word `0x10127224` | `0x84220280` (2176) | to fit H (for 2736: plane 2752) |
| Ring slot (literal) | `0x10127690` | `0xEB4400` | `round_up(4112×2756×1,5,0x400)` ≈ `0x1038040` |
| The number of ring slots | the word `0x100AE42C` | 40 | 36 (K3) / 34 (K4) / 26 (K5) / 21 (K6) / 20 (K7) |
| The (stride, plane) pair in the geometry table | `+0xC8`, columns 2–3; the IMP descriptor `+0x44/+0x46` | 3984/2176 | 4112/2752 |
| Rows 20–23 | `0x10645BFC…0x10645C50` | — | W×H, tb/dur, GOP, bitrate (see `out/patch/*.diff.json`) |
| The selector | `0x103542EC`, `0x103543A6` | — | cmp r4,#3; cmp r3,#<pal>; cmp r3,#<ntsc> |

Plus an unconditional limitation: width > 3840 crashes recording within the first 0.5 s [CAM, doc 12 §12.6],
the cause not found (§3 below). Until it is found, K3–K7 must not be put on the camera.

**K6/K7 (reference frames).** A ref frame of > 24.9 MB does not fit into the area `0xF5553400` (0x17BB000) [HYP];
a second free area must be found, as `0xF236B000` was found for 2560 [CAM].

## 3. The width limit: what the stand showed and what remains unknown

Shown [UNI]:
- The coefficient function 0x10127C8E computes correct isotropic coefficients for the receivers
  4096×2736, 4224×2816, 4800×3200, 5376×3584, 5568×3712 from a 3976-column source: the start is within
  bounds, the steps < 1 (upscale), the last row/column do not leave the field, the extent (14 bits, ≤ 16383)
  holds it. **There is no limit of 3840 (or 4000) in the function itself.** The failure controls of doc 12 §12.4
  were reproduced: 3968×2560 (“width only”) — start overflow; 3968×2656 — normal.
- The job builder 0x1012A2D6 writes any value into the width word (0x8700F00 → 0x870012C0 for 4800),
  but at aspect=1 the horizontal step is not recomputed for the new width — one more confirmation of
  the law “change width and height only together, preserving the source proportion”.
- SDK [STATIC]: no declared limit. The API `fj_encoder.h` contains sizes up to 6244×4168; Ribery-H.264
  (`fj/movie/h264`, another codec, not applicable to the Z50 — doc 09 §2) up to 4096×2304; in the registers the size
  fields are 14–16 bits (up to 16383). Neither 3840 nor 4000 is in the headers.

What remains unknown: where recording actually breaks. The final scaler as hardware was not found
(doc 12 §12.8: IMP does not scale, unit 0x2020 — the pyramid), its output port and the writing of a row into
the ring (stride 3984, x offset=128) are executed neither in Unicorn nor in QEMU. The camera fact “3856 crashes
recording in 0.5 s” remains unexplained; the candidates are the DMA port of the final scaler or the builder of its
command list. The answer to the task question: **the hardware limit of 3840/4000 columns is neither confirmed nor
refuted; it is absent from the coefficient function and from the SDK.**

## 4. Quality: which GOP and bitrate to set

The stand (`out/quality/`): GOP 1/3/6 (M=1) and the bitrates 200/168, 240/200, 280/234 are written into rows 20–23
and returned by the selector and the GOP getter 0x103543E6 exactly as written [UNI]. The encoder does not care about
the GOP — the limit is only by macroblocks per second [CAM].

- GOP: keep **12 (as the stock 24p/25p)**. N=1 (all-intra) triples the stream at the same quality —
  the card will not survive it; N=15 — a convention only for 29.97/30p (doc “N=15 for all 29.97/30p rows”, §5).
- Bitrate: **180/150 — proven on the camera [CAM]**; **200/168 — gives 177 real [CAM]** (the efficiency
  ≈ 88.5 %), this is a reasonable maximum by the card budget. The UHS-I budget formula (doc 09 §5): the safe
  bitrate = the worst 1 MiB speed × 8 × 0.75, i.e. the card must hold a worst 1 MiB ≥
  requested/6 MB/s: 200 Mbit/s → 33 MB/s, 240 → 40 MB/s, 280 → 47 MB/s. 240/200 and 280/234 —
  only with a card of worst speed ≥ 40/47 MB/s, they were not checked on the camera [HYP].
- Recommendation: 24p/25p 3840×2560, GOP 12, **200/168 High / 100/84 Normal**; raise only after
  a CARD SPEED measurement of the worst 1 MiB on the concrete card (the VTEST methodology, doc 09 §5).

## 5. The patch module of the passing candidate and the edit sequence for the camera

Only **K1** passes by the model. Ready modules in `out/patch/`:
- `eg1630_026000.og-rows.bi` — the base: rows 20–23 = 3840×2560 23.976p and 25p, 180/150 (the a2b extract,
  reproduced byte-by-byte);
- `k1-3840x2560-2997.bi` (+`.diff.json`/`.diff.txt`) — K1: rows 20/21 = 24p, **rows 22/23 =
  3840×2560 29.97p** (tb 30000/1001, N=12 — by the Nikon convention 15 is better, see §4), the selector: (3,2) → 22/23,
  (3,4) → 20/21; High 180/150, Normal 90/75; the SHA-256 in diff.json.

The exact sequence on the camera (everything is RAM, the flash is not written; the recipe of the working 3840×2560 [CAM]):
1. `live_layout.py` (the pool layout), Open Gate over USB (`OGT1` in `0xD0395EC0`, D0A0 7 → 1).
2. Flash/load the rows-20–23 module (or bring in the same 68 bytes as live edits into the RAM copy
   `0xCC400000+…`, as VTEST does) — otherwise the file header and the GOP will be taken from row 4/5.
3. `c2.py b --ref1 0xF236B000 --d0a0 2 --start 26 --ch 2640 --pyr 660 --seconds 10` (24p: input
   (3,4); 29.97p: switch D0A0 into the 30p mode — input (3,2), rows 22/23).
4. Checks: start/stop `0x2001`; the preview is alive after the stop; the file — ffprobe: 3840×2560, the frame rate
   per the row, 0 decoding errors. For 29.97p separately: **check the 3 min limit** (§6) and
   the encoder load of 1.151 million MB/s against the limit of 1.28–1.31 million [HYP until camera].

## 6. Found along the way: the 3-minute recording-time limit for size code 3 [UNI]

The native function `recordable_time_ms` (`0x1026EE8E`, the name from the atlas) for the triple with size code 3 returns
**180,000 ms** (3:00) at any quality; for the stock 4K it is 1,799,000 (29:59) (`out/rec-k*.json`). The value
coincides with the short-clip/special branch in its fixtures. If the camera enforces this limit, the recordings of rows 20–23
will be cut off at 3 minutes. A workaround without a code edit: do not introduce a new size code, but renumber
the rows in `mode_row_copy` at `OGT1` (the path “2/3 → 22/23, 4/5 → 20/21” from the plan §10.2a) — the size code
stays 0, the 29:59 limit is preserved. It was not checked on the camera [HYP].

## 7. What the emulator cannot prove (honestly)

1. **Frame acceptance by the encoder.** `encoder_geometry_lab` executes the parameter constructor and serializer;
   the hardware limit of 1.28–1.31 million MB/s was taken from the camera [CAM]. 29.97p (1.151 million) and 21p K5 (1.260 million)
   pass by the calculation but are not proven.
2. **Width > 3840.** The coefficients and the SDK give no limit, but the final scaler itself and its writing into
   the ring are executed nowhere; the camera failure of 3856 remains unexplained. K3–K7 run into this
   first of all.
3. **A ring of < 40 slots.** The depth reduction (36/34/26/21/20) was executed nowhere; the side
   effects (judder, failures on fast scenes) are unknown.
4. **The pyramid at other heights.** 660/330 were camera-checked only for 2560 [CAM]; for other
   crops no recalculation was done.
5. **Recording as such.** `recording_lab` is the start gate, the time calculation and the encoder parameters on
   native code; there is no movie, no multiplexer, no card and no H.264 stream. “gate_passed” ≠ a movie.
6. **Picture quality.** The upscale 3976 → 4096…5568 adds nothing to the resolution [CALC]; the PDAF
   band, the doubles at the top and the “pyramid” 12 rows at the bottom are the camera's subject, not the stand's.
7. **The menu and the source of size code 3.** Who issues the triple (3, frame rate, quality) — not found
   (plan §8.2); until it is found, rows 20–23 are unreachable without renumbering in `mode_row_copy`.
8. **The 3 min limit** — measured on native code, but whether the camera enforces it during recording is unknown.

## 8. Files

- `src/`: `og_calc.py`, `og_rows_v2.py`, `enc_geom_lab_v2.py`, `contract_tall_v2.py`, `rec_lab_v2.py`,
  `scaler_width_lab.py`, `job_builder_width.py`, `selector_diff.py`, `dump_rows.py` + copies of the originals.
- `out/`: `og-calc-k1-k7.json`, `full/` (5632-input sweeps, 10 images), `contract-k*.json`,
  `enc-geom-*.json`, `rec-*.json`, `scaler-width-lab.json`, `job-builder-width.json`,
  `quality/` (6 GOP/bitrate variants), `rows-stock.json`, `patch/` (2 modules + diff).
- Working large files: `<tmp>\z50-r2\work\b4a\` (candidate images, SDK copies).

## Provenance

- `<workspace>` — the research workspace [`Z:\proshivka`](../../../collection/README.md) (not included in the repository); `<tmp>` — the workstation temporary directory `C:\tmp`.
