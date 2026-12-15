# B3. Firmware reverse statics on the video LUTs: mono, the CSC block, the tables, BASE, the LCD LUT, bit depth

[Русская версия](b3-lut-static-report.ru.md)

> Archival document. Original: [`Z:\proshivka\isledovania\2026-12-03-round2-lut-opengate\b3-lut-static\REPORT-RU.md`](../../../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/b3-lut-static/REPORT-RU.md), 2026-12-04.

Date: 2026-12-04. Image: `eg1630_026000.bi` C2.60, base 0x10020000 (a local copy
`<tmp>\z50-r2\work\b3\`). Methods: [STATIC] statics (decompiled code `<workspace>\firewere\firmware\auto\`,
own xref/trick scanners in `src/`), [UNI] Unicorn (native code of the image), [CALC] calculation, [HYP] hypothesis,
[CAM] camera — only from the ready mv10 docs. Scripts: `src/xref.py`, `dis.py`, `trick_scan.py`,
`movw_scan.py`, `lit_around.py`, `emu_g.py`; a fragment for the application — `src/lutlab_v28_base.c`.
Intermediate steps — `INTERIM-RU.md`.

## Task 1. Monochrome: the switches

**0x203800fc — a writer found** [STATIC]: `FUN_101111c2` (drivers/imp, 0x101111c2) writes the 6 registers
`0x203800f8 / 0x203800fc / 0x20380100 / 0x20380104 / 0x20380108 / 0x2038010c` from **six bytes
P[0]+0x26…+0x2b**, where P[0] is the byte block of the applier. The calling chain: `imp_config` 0x100e19f2 →
`imp_applier` 0x100e281a → `FUN_101111c2(param_1, P[0]+0x26)`. That is, the value at 0x203800fc is
the byte **P[0]+0x27**, and the whole six of "stage" bytes lies in P[0], which LUTLAB can
edit in its hook before the applier fires. Other bytes of P[0]: +0x3e → the bits of 0x20380120…30,
+0x3f → 0x20380040, +0x40/+0x41 → 0x2038004c/50, +0x42 → 0x20380144, +0x43 → 0x2038011c.

**0x20380018 — no writer found in the image** [STATIC]: in the whole image 0 literals of 0x20380018, 0
MOVW/MOVT, the "literal±imm8" scan (a window of 24 instructions) found no constant assembly; there is only
a reader `FUN_10110d7c` (the trick `ldr =0x203800ec; subs #0xd4`), which is called by `FUN_100e230e` —
the "IMP1 running?" function (it returns a bool). [HYP] the register is written by hardware/an external block (the
status of the enabled stages, 0↔7 on Standard↔Mono per toneprobe [CAM]) or by a task outside the EG image. For
neutralization it does not interfere: LUTLAB writes 0 itself (the experience of writing to 0x2038xxxx already exists — the loaders).

**Picture Control entries** [STATIC]: a table `0x11384c1c…` and a copy from `0x11385f5c`, an entry of 0xB0 bytes:
`+0 id u8, +1 subtype u8, +2 class u8, +3.. name (AUTO/STANDARD/NEUTRAL/VIVID/MONOCHROME/PORTRAIT/
LANDSCAPE/FLAT; DREAM…CARBON)`, `+0x17..+0x28` 18 slider bytes (0xFF = not set). Class:
0x00 = color, **0x01 = MONOCHROME**, **0x02 = toned mono** — SEPIA, BLUE, RED, PINK,
CHARCOAL, GRAPHITE, BINARY, CARBON. These are exactly the "color filters" of monochrome: eight entries of class
0x02; their hue is set by the sliders of the entry, there are no ready tables in the image — the pipeline does not let one read
the table memories over USB [CAM]. The IMP register values (which exact P[0] bytes and G fields
result for Standard/Neutral/Flat/Monochrome) — are computed in the camera when building P;
derived statically were only the matrix A of "Standard" (below) and the slider differences (MONOCHROME
has different sliders 7–9).

## Task 2. Block B and the G fields = the CSC block from the SDK

All 12 loaders of `FUN_100e279a` are deciphered [STATIC]. The resulting layout of G (0xB0 bytes → registers
`0x20380b00…0x20380bbc + unit<<18`):

| G field | Registers | Meaning |
|---|---|---|
| +0x00, 10 fields | b00…b10 | **CSC matrix #1** (RGB→YCC, Y/Cb/Cr): 12-bit signed, unit 512; m9 — 15 bits in the high half of b00 |
| +0x14, 1×s16 + 8×12 | b64…b74 | **CSC matrix #2** (block B) |
| +0x26 | b14, b18 | set/alpha selection (MDSEL/ALPSEL/ALPVAL-type): bit30/31 + a 15-bit + a 16-bit fields |
| +0x2e | b90, b8c | CSC config (2×13 bits + 2 bits + a byte) |
| +0x36 | b60, b5c | CSC config (15 bits + a byte + bit31) |
| +0x3c | b20/b24/b28, b34/b2c/b30, b1c | 3×u32 + 3×24-bit + 24-bit (channel envelopes/clips) |
| +0x54 | b38…b58 | **CSC matrix #3** (9 words, mixed packing) |
| +0x78 | b80, b84, b7c, b78, b88 | CTL: 8×4-bit + 3×4-bit + u16 + 2 bytes |
| +0x88, 1×s16 + 8×13 | b94…ba4 | **CSC matrix #4** |
| +0x9a | bac | MAXMIN (a word) |
| +0x9e | bb0…bbc | **OUTCLIP**: 4 words of CLPMAX/CLPMIN per channel |
| byte +0xae | ba8 | a CTL byte |

Cross-check with the SDK (`im_iip_param.h`): `T_IM_IIP_PARAM_CSC` = **CSCK[4]** (4 sets
of matrices) + MDSEL(2
bits) + ALPSEL/ALPVAL + MAXMIN + OUTCLIP (4 words, 15/9-bit fields) — the G layout matches
structurally one to one [STATIC]. So "block B" is not offsets but the second of the four CSC matrices.
The PC saturation/hue — in the scales of the matrix rows and ALPVAL; MDSEL (+0x26) selects the active set.

**Proof of the format** [UNI]+[CALC]: `src/emu_g.py` executes the native 0x100e279a in Unicorn on a copy
of the image with G, where matrix A = the values from the snapshot of "Standard" (doc 11 §20). Result: 48 MMIO writes,
`0x20380b00 = 000000bd, b04 = 01450ffd, b08 = 0fd50dcc, b0c = 026001f5, b10 = 0dfd000e` — **byte for
byte** as on the camera. Along the way it is proven that the firmware puts into the fields a **12-bit** additional code
(for example −564 → 0xdcc), the loader mask 0x1fff simply does not cut it.

## Task 3. The wrappers of the four tables — found, all called from imp_config

The copier of the table memories — `FUN_1011385c(handle, IMP_address, src, bytes)` [STATIC]. The wrappers:

| P-slot | Wrapper | Loader | Tables (IMP0) | Size, format |
|---|---|---|---|---|
| P[0x10] (bank 0), P[0x11] (bank 1) | `FUN_100e18dc` 0x100e18dc | 0x10112928(bank, mode, src) | 0x20382400 / 0x20382544 (mode 0/1), 0x20382688 / 0x2038278c | 0x144 = 162 u16; 0x104 = 130 u16 |
| P[0x19] | `FUN_100e26bc` 0x100e26bc | 0x10112bfe(bank, mode, src) | 0x203849f0/4a74 (mode 0), 84afc/4b80 (mode 1), 84c08/4c8c (mode 2) | 0x84 = 65 u16 (64 + 2 B of zeros) |
| P[0x22] | straight from imp_config | 0x10112b68 | 0x203842c0 | **0x204 = 257 u16 + 2 B of zeros — a 257-point curve** |
| P[0x23]…P[0x27] | straight from imp_config (ch 0…4) | 0x10112bac(ch, src) | 0x203844c8 + ch·0x108 (5 tables) | 0x104 = 129 u16 (129 signed, 1024 = 1.0 — gains) |

What is in them: a candidate for the PC gamma/contrast — the 257-point table (the same grid as the NP3 curve);
the 5×129-point ones — gains per channels/stages; the 6×64-point ones — small curves (for example, hue branches);
the 162/130-point ones — two more curves. The content is not readable over USB (the table memories read
as zeros [CAM]); at startup the driver `0x10110dea` fills 0x20380300/3e8/410/580 with defaults [STATIC].
The check "contrast or PC gamma" — only on camera: switch the PC and capture the `P[0x22]` table in the hook.

## Task 4. The ISP stage order for video

Assembled from [STATIC]+[CAM]:

1. Sensor → MIPU (demosaic) → … → the IMP input. The input of the IMP tone tables — **a linear 15-bit signal up to
   saturation** [CAM doc 11 §10]. ADL/AE operate above the tables (they do not pass through 0x100e271e [CAM]).
2. **The curves** (6×205 u16, LUT A…F) — intercepted by LUTLAB, they sit on the linear signal; this is the earliest
   tone stage of the IMP.
3. **CSC** (the G block, matrix #1 = RGB→YCC with the PC saturation/hue folded in) — by the call
   of 0x100e1c9c **right before** the curves (0x100e1ca4). LUTLAB 2.8 additionally multiplies the matrix in the
   Y/Cb/Cr coordinates after its curves — the viability of such an order is confirmed on the test stand [UNI]; on
   camera the COLOR TEST: MONO/X2 is not verified. **The matrix sits after the curves** — the basis: the matrix
   works in the YCbCr coordinates of the curves' result (the snapshot of "Standard" is consistent with the row sums
   511/1/0 = Y/1/CbCr balance [CALC]), and the G→S load order in imp_config.
4. **Monochrome** — a separate stage (0x20380018, status 7; probably the MON unit of the SDK with 6 LUT banks).
   The mono PC stays b/w under any curve [CAM] — the stage sits after the curves; it also carries the
   filters (sepia/red/…, entries of class 0x02).
5. **The PC gamma/contrast** — candidates: the 257 table (P[0x22]) and the 129-point gains (P[0x23…27]).
   The position relative to CSC is not established (see "Failed").
6. **YCC 444/422/420 decimation + packing** — the output channel R2Y (YYW): the record format DTY1SL
   (PACK8/10/12/16), CSS0SL/CSS1SL (444/422/420) [STATIC, im_r2y.h]. In the Z50 — PACK8 NV12.
7. The H.264 encoder (0x24070000, an NV12 8-bit session [CAM]).

Dependent on the PC: the curves (no! the signature at the hook input is identical for all PCs [CAM]), matrix A (yes,
it changes on Mono [CAM]), the mono stage (0↔7 [CAM]), the blocks P[0x22]/P[0x23…27]/P[0x19]/P[0x10/11]
(passed from P, the content is PC-dependent — not verified), the bytes P[0]+0x26…+0x2b (the switches).
For the LUT fitting tool: the substitution = the curves + matrix #1 + neutralization of the 4th row of this
table; the rest — as in `lutlab_v28_base.c`.

## Task 5. The BASE point

**The function found: `imp_config` 0x100e19f2** [STATIC, verified]. First bytes: `2d e9 f0 41 0d 46 04 46
4f f0 00 07` (`push.w {r4,r5,r6,r7,lr}; mov r5,r1; mov r4,r0; mov.w r7,#0`). Arguments:
`(handle, P, init, p4)`; P — 53 pointers; at the site **0x100e1c9c** the bytes `69 6d 20 46 00 f0 7d fd`
— `ldr r1,[r5,#0x54]; bl 0x100e279a` (G = P[0x15]), followed by `ldr r1,[r5,#0x5c]; bl 0x100e271e`
(S = P[0x17]). The processor wrappers: `FUN_100e25ee` (IMP0, bytes `01 46 5b 48 00 23 10 b5`) and
`FUN_100e2602` (IMP1) call `imp_config(handle, P, 0, 0)`; imp_config calls are also in
`imp_job_setup` 0x100e215c: preview (msg 0x42180801) — only IMP0 with `init=1`, recording
(0x42180802) — IMP0 `init=1` + IMP1 `init=0` **from the same P** (the confirmation of "IMP0/IMP1
tile one frame"). The live path: `FUN_100b0fbc` → `0x100bd9c8(0, P)` → `FUN_100e25ee/2602`.

(a) **"SET BASE"**: in the hook of the site 0x100e1c9c, before the substitution, save: G (0xB0 bytes via the pointer
P[0x15]), the S tables (6×206 bytes via the pointers P[0x17][k]), the bytes P[0]+0x26…+0x2b, and (optionally)
the tables P[0x22]/P[0x19]/P[0x23…27]/P[0x10/11]. This is exactly "the full configuration of the current PC".
(b) **"LUT active"**: substitute the saved data instead of the selected PC: P[0x15] → our G (or BASE),
P[0x17] → our curves, P[0]+0x26…+0x2b → BASE (or zeros), the table slots → neutral ones.
Risks: P is reassembled on every job (edit only inside the hook); the init=1 branch (P[0x33]) does
not contain G/S — neutralization is not needed there; zeroing the six bytes extinguishes the whole six of registers
0x203800f8…10c — check in live view, rollback via BASE; `0x20380018` will have to be written separately
(no writer found in the image).

## Task 6. The LCD LUT 0x2014a000

- The EG firmware **contains not a single reference** to 0x2014a000: 0 valid literals, 0 MOVW/MOVT,
  0 ±imm8 tricks; the three matches in the range — random words inside blobs [STATIC]. The block is not
  initialized — consistent with reading zeros over USB [CAM doc 15].
- The format per the SDK `im_disp.h` [STATIC]: the display gamma tables — **32 × USHORT per R/G/B**, two
  surfaces A/B, three application points: anti-gamma (the input), main gamma (the main input of processing),
  dcore gamma (the output to the panel). Access: the register **LTBLASET** {IGTAEN, IGEN, IGTSL, GTAEN, GMEN,
  GMTSL, IGTMN, GMTMN} (bits 0/1/2/8/9/10/16/24), the grid mode **LGMMD.GMMD** (0 = equal intervals,
  1 = unequal). The "33 points" from the observation = 32 nodes + the boundary.
- Where it acts: the display pipeline after YUV→RGB (dcore — at the very output to the panel) [HYP on scope]:
  the LCD and the EVF are served by the DISP block; HDMI — a separate transmitter (f_hdmi_tx14), it takes its
  gamma from its own pipeline — the common LCD LUT does not act on HDMI [HYP]. The OSD layer — before the
  dcore gamma? not established.
- The "RAMP" experiment (safe): 1) capture 0x2014a000…0x2014b000 as a baseline (already done in SAVE
  CAPTURE); 2) into surface B (GMTSL=1) write 32×u16: `i*2114` (0…65503) into the three channels — at
  the addresses 0x2014a000+64×candidate(channel); try 3–4 layouts (channels in a row / spaced by 0x40);
  3) set GMEN=1|GTAEN=0|GMTSL=1 in LTBLASET — its address on the Z50 to be found by trying the neighboring
  registers 0x20141xxx/0x20142xxx that the display driver already writes (0x20142100, 0x20144604,
  0x20144770 — candidates); 4) expectation: the picture on the LCD/in the viewfinder becomes "linear" (dark shadows)
  or unchanged (the table is not in the EVF pipeline); 5) rollback: GMTSL=0 + the baseline back. The experiment only
  in video mode, from an application task, with register restoration; the FEE2 USB whitelist does not cover the 0x2014
  block — do the status reads carefully (in 2026-04 a read of 0x2016/0x2017 crashed the USB [CAM]).

## Task 7. Bit depth: where 15 bits become 8

- The SDK `im_r2y.h` [STATIC]: reading PACK8/PACK12/PACK16 (`YYRCTL.YYRDTYP`), **writing PACK8/PACK10/PACK12/
  PACK16 (`YYW1MD.DTY1SL`)**, YCC 444/422/420 decimation (`YYW0MD.CSS0SL`, `YYW1MD.CSS1SL`),
  planar/interleaved output. That is, the output bit depth is selected in the mode register of the
  output channel (YYW) — the very point where the 15-bit IMP signal is cut down to 8.
- In the Z50 the recording session = NV12 8 bit: the frame size W×H×1.5 [CAM], SPS bit_depth_luma=0, chroma=1 [CAM
  doc 13]. I did not localize the firmware function that programs the YYW channel of the session (the block of the final
  scaler/output — a candidate 0x2407xxxx, not found in the image — doc 14 §4.1).
- The path of "10 bits into our encoder": the silicon can do it (the same die in the Z6 outputs 10-bit N-Log over HDMI),
  but in the Z50 image there is neither N-Log nor 10bit strings; it would require: DTY1SL=PACK10 + a doubled
  buffer geometry (0x24070e00/c80) + an SSP/SPS template + encoder checks. **Assessment: low chances
  without reversing the encoder; the realistic 15-bit processing point — the IMP table itself (already before packing)**.

## Task 8. Unicorn

`src/emu_g.py`: the native `FUN_100e279a` is executed in Unicorn (Cortex-A7, a copy of the image, an MMIO hook on
0x20380000…0x20400000). G is assembled from the matrix of "Standard". Result: 48 MMIO writes (the whole block
0x20380b00…0x20380bbc), 5 words of matrix A matched the camera snapshot byte-for-byte [UNI]. The harness can
be extended to S (6 curves) and the P[0] bytes.

## Neutralize list — the "LUT from scratch" mode

Apply in the imp_config hook (or the sites 0x100e1c9c/0x100e1ca4) on every job:

| What | Address/field | Value | Source |
|---|---|---|---|
| Mono status | 0x20380018 (directly) | 0 | [CAM] Standard=0; no writer found [HYP] |
| The six stage bytes | P[0]+0x26…+0x2b → 0x203800f8/0fc/100/104/108/10c | 0 (or a copy of BASE) | [STATIC] FUN_101111c2 |
| The color matrix | P[0x15] → 0x20380b00…bbc | our G in full (not a multiplication) | [STATIC]+[UNI] |
| The curves | P[0x17] → 0x20383900… | our 6×205 u16 | [STATIC], already in 2.8 |
| The 257 table (PC gamma?) | P[0x22] → 0x203842c0 | identity 257 | [STATIC] loader |
| The 129 gains | P[0x23…27] → 0x203844c8… | identity 129×5 | [STATIC] loader |
| The small 64 curves | P[0x19] → 0x203849f0… | identity 65×6 | [STATIC] loader |
| The 162/130 tables | P[0x10]/P[0x11] → 0x20382400… | identity | [STATIC] loader |

The photo pipeline: the IMP tables are common to live view and video (the same P; IMP1 is engaged only
on recording [STATIC]); the photo "development" goes through a separate CPU module 0 (0xc180f2a4), which
is not started in live view [CAM doc 11 §8]. Whether the IMP works with the same tables on a captured
frame (photo) — not established; before photo edits — `photo_safety_probe.py` (the rule of doc 11 §6).

## The BASE hook design (summary)

Entry: a hook on the `imp_config` site **0x100e1c9c** (the first bytes of the site `69 6d 20 46 00 f0 7d fd`),
substituted: P[0x15] (G), P[0x17] (S), P[0]+0x26…+0x2b, the table slots P[0x10/11/19/22/23…27].
"SET BASE" = a copy of the same fields before the substitution; "the active LUT" = our G + our curves + neutralization
from the list above. Risks: (1) the firmware reassembles P on every job — keep the edit strictly in the hook;
(2) the init branch (init=1) does not contain G/S — do not substitute; (3) the six 0x203800f8…10c are extinguished
as a whole — a check in live view; (4) 0x20380018 is written outside the hook; (5) writing the tables from an application
task (instant application) works on camera [CAM doc 14], the other writes — no.

## Failed / not verified

- The writer of 0x20380018 (the values 0/7) — not found in the image (all kinds of references).
- The function that **builds** the content of P from the selected PC (the sliders → the matrix/curves): not
  localized; only the input (imp_config) and the slot storage are known (0xc2356b98+i·0x8f0,
  a live example 0xc2333c6c). The values of the built-in PCs (Neutral/Flat/Mono) in the registers — only
  from the camera via a G capture in the hook.
- The meaning of the CSC matrices #2/#3/#4 (which one where) — confirmed structurally, not functionally (a
  COLOR TEST on camera is needed).
- The PC contrast/gamma — which of the tables (257/129/64/162/130): not determined; candidates only.
- The address of LTBLASET/LGMMD on the Z50 (the offsets in the 0x2014 block) — not found; the RAMP experiment —
  by trial.
- Where exactly the firmware programs the YYW DTY1SL for the recording session — not localized.
- The position of the 257-point table relative to the curves/CSC — unknown.

## Files

- `src/lutlab_v28_base.c` — a C fragment for LUTLAB v28 (BASE + neutralize).
- `src/xref.py`, `dis.py`, `trick_scan.py`, `movw_scan.py`, `lit_around.py`, `emu_g.py` — the tools.
- `out/` — empty (the results are in this report and in the INTERIM-RU.md log).
- A local working copy of the image and the SDK headers: `<tmp>\z50-r2\work\b3\`.

## Provenance

- `<workspace>` — the research workspace [`Z:\proshivka`](../../../collection/README.md) (not included in the repository); `<tmp>` — the workstation temporary directory `C:\tmp`.
