# B7. The bit depth of the Z50 path in the footsteps of the Z6 II: “12 bits inside, 8 bits to the card”

[Русская версия](b7-bitdepth-report.ru.md)

> Archival document. Original: [`Z:\proshivka\isledovania\2026-12-03-round2-lut-opengate\b7-bitdepth\REPORT-RU.md`](../../../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/b7-bitdepth/REPORT-RU.md), 2026-12-04.

Tags (the tags of the original are given in Latin form): Document methods: [STATIC] — statics (the decompiled code); [UNI] — Unicorn execution of native code; [HYP] — hypothesis; [EXT] — a third-party statement (by the Z6ModKit authors); [CAM] — proven on the camera; [STATIC]+[UNI] — confirmed both by statics and by execution.
Date: 2026-12-04. The image `eg1630_026000.bi` C2.60, base 0x10020000,
SHA-256 `57e834fac8f921c18c99abe0b1469edbaca71cb1957794bb9f138bd223d30fc1`.
Methods: [STATIC] statics (the decompiled code `<workspace>\firewere\firmware\auto\`, own scanners
`src/scan_lit.py`, `src/tools.py`, `src/blscan.py`), [UNI] Unicorn of native code
(`src/emu_builder.py`, `src/diff_runs.py`; logs in `out/`), [HYP] hypothesis, [EXT] a third-party statement.
The comparison source — RESEARCH.md of Z6ModKit (Z6 II C1.62/C1.70). The Z6ModKit scripts were not
run. Intermediate steps — `INTERIM-RU.md`.

## 1. The Z6 II → Z50 landmarks

| Z6 II landmark (C1.70) | Z50 C2.60 | Note |
|---|---|---|
| Job dispatcher `102BB45C` | **`FUN_1012c058`** — a switch by id 0..0x1A, buffers 0xC2353xxx with a step of 0x1E0, the message **0x42183009** in ctx+0x938, status 0xC23530B0+id*0x1E0 | the same machine |
| Job builder `102B9EA2` (28 records) | the gen/0x1012 builders, e.g. **`FUN_10128e40`** (job 0x16), `FUN_1012ed90`, …; the port queue from the IIP templates | the 28-record node table of the Z6 II was not found in the Z50; the Z50 has command templates of 0xA0 bytes each (ROM 0x11DC0800+ → RAM 0xC1800000+, scatter `0x11D0D614/0xC1800000/0x101A00`) |
| “Select maximum and midpoint” `102BA1D8` | built into the builders: the **ctx+0x964** branch → (255,128) against (4095,2048) | [STATIC]+[UNI] |
| The +68 record `102BA39A` | the same there: `(nibble&0xF)<<4` into the +0x68 words of the three output records | [STATIC]+[UNI] |
| The `job+7CC` flag | **ctx+0x964**; the second, curve flag ctx+0x968; the wide flag ctx+0x960 | the writer — `FUN_100ac450` (services/capture), the write 0x100AC594 |
| Port parser `103B6308` / allocator `1038B584` | the port post **`FUN_1018c9a0`** (the queue banks 0x20102600/0x20102640); the channel assignment was not traced | partially |
| The type-0A driver `103C03BE`/`103C05FC` | **`FUN_1018d452`** + the feeding **`FUN_1018d690`** (bank+0x10 = the command records, bank+0x14 = 1→0) | the same mailbox offsets |
| The terminal channel writer `103C014A` | **`FUN_1018d1de`** — 13 words, `0x2010002c` = the channel | the register 0x2010002c coincides |
| The banks `0x201009D0/9F0/BB0` | the table `0x1062A908+channel*8`: 0x35→**0x201009C0**, 0x36→**0x201009E0**, 0x37→**0x20100BA0** (42 bank/handler pairs, 0x1062AA18..) | the channels and banks coincide |
| `IIP` + interrupt 0x66 | the “IIP” string in 0x10552B56; the binding to IRQ 0x66 was not traced | partially |
| The depth callback `1033A852`, the properties 126D/126E/12A4/16A5/1688/16BF | **not found** — neither literals nor MOVW | the depth/N-Log selector layer is absent in the Z50 |
| The 6048/5760 surfaces (source/HDMI) | **not found**; the card stride 3984×2 is present in the templates (0x11DC0BC4 and others), also 1920×2/1024×2 | |

## 2. The 12-bit branch — it exists, it is alive, it is reachable [STATIC]+[UNI]

- **The flag — ctx+0x964.** The writer `FUN_100ac450`: the flag = 1 for the operation code `[req+0xD]` from
  {7, 9, 0xB, 0xD, 0x11, 0x13, 0x14, 0x15, 0x16, 0x17}; the curve flag +0x968 = 1 for
  {0x12, 0x13, 0x17, 0x26}; otherwise 0. The stock 4K recording of the Z50 must fall into the
  flag-0 set (the Z50 has no 10-bit menu) [HYP] — a check on the camera, stage A.
- The branching in `FUN_10128e40`: flag 0 → max 255 (4 values in +0x44..+0x50 of the record
  0xC18BA020 — the same offsets as the nodes 3/4 of the Z6 II), midpoint 128 (0xC18BA0DC), nibble 0,
  the surface bytes 0x18; flag 1 → 4095 / 2048 / **4 in bits 7–4 of the +0x68 words of the three
  output records** (0xC18BA440/580/620), the bytes 0x10. This is exactly the
  “4-bit compression” structure of the Z6 II [EXT] — in the Z50 it is confirmed by statics and by execution.
- In the Z50 **all three** output records get the nibble 4 (in the Z6 II the card ones 4, HDMI 0).
- The branch executes at every job build → it is reachable by a RAM edit
  (write 1 into the live ctx+0x964) or by switching the mode into a code of the flag-1 set.
  The code is not dead and not absent.

## 3. Unicorn [UNI]

The native `FUN_10128e40` was executed in Unicorn on a copy of the image with scatter initialization of
the RAM and a synthetic context. Both runs (flag 0 and 1) completed. The full diff of
the areas C18B9000..C18BB000 and 0xC2350000..0xC2358000 (`out/diff_flag_0_1.txt`):

| Field | flag 0 | flag 1 |
|---|---|---|
| clip-max, 14 fields (0xC18BA064/68/6C/70, 0F0, 178/180, 25C, 2FC, 39C, 430/438, 4D0, 570, 610) | 0xFF | 0xFFF |
| the midpoint 0xC18BA0DC | 0x80 | 0x800 |
| the nibble +68[7:4] (0xC18BA440/580/620) | 0 | 4 |
| the bytes 0xC18BA0A5/1C8/1D4/1E0 | 0x18 | 0x10 |

The surface strides ( FUN_10128e1c with the fixed 0x880=2176 and the width from the context),
the formats and the records of the job queue the flag does **not change**.

## 4. Consequences for our path

Our LUT stands on the 15-bit linear input of the IMP tone tables (b3). The precision degrades further like this:
1) the intermediate clips of the IIP job: at flag 0 they are 255/128 — i.e. the path is cut down
to 8 bits **before** the final packing; 2) the final NV12 packing (YYW DTY1SL=PACK8) at
the encoder input.

The answer to the key question: **the flag changes only the clips, the midpoint, the nibble and the bytes 24↔16 —
the formats, the strides and the NV12 packing it does not change.** Those will have to be changed separately (and do not
need changing, if the goal is “12 bits inside, 8 bits to the card”): the card surface stays
with the stride 3984, the encoder input — NV12 8 bits. Honest caveats: (a) the byte 24↔16 in
the surface descriptors — its purpose is unknown (in the Z6 II the analogue did not change [EXT]);
(b) the nibble 4 is at all three outputs of the Z50, not only the card ones as in the Z6 II; (c) the meaning
of the nibble in hardware (shift/rounding/dither) is not proven even on the Z6 II [EXT].

To change together with the flag (if the experiment goes ahead): nothing mandatory. The list “if we want
a really 12-bit output” — a separate large work (strides/buffers/SPS), it is not needed here.

## 5. The Z50 HDMI

Against 10 bits over HDMI: the depth-selector layer of the Z6 II (the properties 126D/126E/12A4) is absent in the Z50;
there is no separate “wide” HDMI output with a depth attribute in the found
builders — all three output records are driven identically; the mode table —
only ≤1080p. For: the silicon can do it (the SDK f_hdmi_tx14/im_hdmi: YCC422-10bit, RGB444-10bit [STATIC];
the Z6 II, the same chip, outputs 10-bit N-Log [EXT]). Verdict: in the stock the Z50 HDMI is 8-bit; an edit
of the HDMI depth is a track separate from the flag; no traces of enabling it in the Z50 EG were found.

## 6. Verdict

“12 bits inside, 8 bits to the card” on the Z50 **looks achievable with a single edit of the
ctx+0x964 field in RAM** (the analogue of `job+7CC` of the Z6 II): the whole harness — the dispatcher, the builders with
the branch (255/128 ↔ 4095/2048), the nibble 4 on the last ports, the immutability of the formats/strides —
is in place and proven by statics and by execution [STATIC]+[UNI]. What remains before the camera — make sure
which job builds the stock 4K recording (see the plan, stage A), and measure the effect.

## 7. The honest list of the unknown

- Which of the 27 jobs builds the stock 4K recording of the Z50 (13 builders read the flag;
  for 0x16 the correspondence to recording is not established).
- The purpose of the byte 0x18/0x10 in the surface descriptors.
- Which of the three records (0xC18BA478/518/5B8) the card, HDMI and display outputs go to.
- The mechanism of the nibble +68[7:4] in the IIP hardware (shift? rounding? dither?).
- Who calls FUN_100ac450 and how the operation code [req+0xD] is formed (the code map of the Z50).
- The binding of the “IIP” string and IRQ 0x66 on the Z50; the name of the writer of the recording alarm.
- Whether the shadow gain survives after H.264 (the banding — only by measurement).

## 8. The plan of the camera experiment (a safe order)

All edits — in RAM only, the rollback by powering the camera off; the working recording already reads
0xC18B5000..0xC18B8000 over USB (doc 12 §12.8), so the reading route is proven [CAM].

1. **Stage A — reading only.** During the stock 4K recording, read over USB:
   (a) the live ctx address (the pointer from the queue 0xC2353xxx / the slot 0xC23530B0+id*0x1E0);
   (b) the job id and the message in ctx+0x938/0x93C (we expect 0x42183009);
   (c) ctx+0x960/0x964/0x968 — we expect 1/0/0; (d) the words 0xC18BA064 and 0xC18BA0DC —
   we expect 255 and 128; 0xC18BA440 — 0; 0xC18BA0A5 — 0x18. Shoot a base clip
   with a log curve and a gradient.
2. **Stage B — the edit.** In the same live ctx write 1 into +0x964 (4 bytes), nothing
   else touched; immediately a short (5–10 s) recording; power the camera off/on
   (the rollback). Expectation: the file stays 8-bit 4:2:0 (the SPS does not change), the clips in the templates —
   4095/2048, the nibbles — 4; the banding in the deep shadows of the log curve is less.
3. **Stage C — the analysis, if there is no effect.** Read which job was actually built
   (the id from stage A) and whether it reads the flag; if necessary repeat the edit at the moment
   before dispatching (between the ctx build and the sending of 0x42183009) or sweep
   the related flag-reading builders (0x12/0x13/0x15/0x17/0x18/0x19).
4. Measurement: the scene “a gradient at -5..-7 EV + a log curve”, a comparison of histograms/waveforms
   before and after; the verdict by the banding.

## Files

- `src/scan_lit.py`, `src/tools.py`, `src/blscan.py` — the static scanners.
- `src/emu_builder.py`, `src/diff_runs.py` — the Unicorn runs.
- `out/emu_builder_runs.txt`, `out/diff_flag_0_1.txt` — the logs [UNI].
- `INTERIM-RU.md` — the step-by-step log.
- Local copies: `<tmp>\z50-r2\work\b7\` (the image + `sdk/`: im_iip*.h, im_r2y.h,
  im_disp.h, f_hdmi_tx14.c).

## Provenance

- `<workspace>` — the research workspace [`Z:\proshivka`](../../../collection/README.md) (not included in the repository); `<tmp>` — the workstation temporary directory `C:\tmp`.
