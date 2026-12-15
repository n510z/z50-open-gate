# LUTLAB: the on-camera LUT app (2.8 — working, v28 — fixed)

[Русская версия](lutlab-app.ru.md)

Up: [README.md](../README.md)
Sources: [apps/lutlab/](../apps/lutlab/README.md)

An NKA app started from the card (`A:\SNAKE.NKA`) in video mode. It installs the `0x100e271e`
(curves) and `0x100e279a` (colour) hooks, reads LUTs from the card, applies them to live view and to
the file. Classes: [CAM] camera, [UNI] Unicorn stand.

## 1. What already works on camera (LUTLAB 2.8) [CAM]

- LUTs live on the card in `A:\LUT\*`: `.cube` 1D/3D is parsed on camera (long names and 8.3),
  `.NKC/.NKC2` is the native format; `.cube` → `.NKC` conversion happens next to the file.
- The hook acts **globally**: the curve is visible on the LCD and in the file; preview on live view
  (`DELETE` — next LUT, hold — previous; hold `OK` for 0.7 s — picture without LUT); the
  "LUT: name" label over live view.
- Built-in curves: `LOG8/LOG10/LOG12/NLOG`, `FLAT/PUNCH/FADE/CINE/WARM/COOL/TEALORNG/MATRIX/
  GOLDEN/GAMMA22/LINEAR/NEGATIVE` (16); a menu sample — two rows of 24 swatches "ORG / LUT".
- Colour: `COLOR FROM LUT: ON/OFF`, `COLOR TEST: MONO/X2` (matrix); `MATRIX` carries a 0.8 saturation
  matrix.
- `SAVE CAPTURE`: the hook block into `A:\LUTLAB.BIN`, the current PC curve into `A:\LUT\CAPTURE.NKC`,
  the log `A:\LUTLAB.TXT` (last 8 KB kept).
- Settings in `A:\LUT\LUTLAB.CFG`: the last mode is restored on the next start.
- The 2.0→2.8 history and the causes of the 2.4–2.7 hangs in `ADD LUTS TO PIC.CONTROL` (writing
  curves into slots C-1…C-9) are in the development log, §13–19 (see "Provenance" at the end of this
  document); slot writing is unchanged in 2.8.

## 2. Honest limits

- The stock Picture Control list has only **9 slots C-1…C-9**, each carrying **only a curve**
  (257×u16 in NP3); "unlimited colour LUTs" exist only on the LUTLAB page from `A:\LUT\` (the
  `FILES_MAX 96` limit is just a constant).
- Screen and file cannot be split by curves (one IMP unit, one table set) — only via the LCD LUT
  ([log-and-screen.md](log-and-screen.md)).
- "Three modes look the same" after `ADD LUTS`: the live hook overrides all PCs (the table signature
  is constant), plus on the Z30 card NP3 import drops the curve — v28 fixes this by disarming the
  hook and readback.
- Key polling: background buttons do not reach the app while the camera UI is alive — they are read
  from the raw store `0xC25565E8` inside a task.

## 3. What is new in v28 (stand 86 PASS / 0 FAIL; NEVER run on camera)

| Mechanism | How | Proven |
|---|---|---|
| **FROM ZERO** | a 10-byte trampoline at the `imp_config` entry + `zero_edit` ([lut-from-zero.md](lut-from-zero.md)) | [UNI]: with it off the output equals stock; BASE capture/substitution; mono-write counter |
| HASSEY | the 17th built-in curve (205 values) + the Nikon→X2D matrix | [UNI] |
| ADD LUTS fixes | disarm the hook on install; readback "CURVE REJECTED"; the `01 01` slider A/B probe; the honest "BY PIC.CTRL NOT WORKING (SIG CONSTANT)" label; cleanup of old PICCON via the `NCPX` stub | (1)–(4) stand; (5) — native scanner behaviour, not covered by the stand |
| PC BIND | OFF/SLOTS — a stub; no direct `PC_SET`/`PC_SET_CURVE` calls in the image — **the "profile → LUT" binding does not work yet** | data only |
| VIEW / DISP LUT TEST | `BOTH/FILE`; `RAMP/LOG10` — temporary writes into `0x2014a000` cycling LTBLASET candidates | not verified |
| FILES 512 | `FILES_MAX` 96→512, u16 index, "FILES: n" header | stand, including file #270 of 300 |

v28 menu (new items): `FROM ZERO`, `SET BASE A/B`, `BASE USE`, `FLAT TABLES`, `HASSEY` (in the curve
list), `PC BIND`, `VIEW`, `DISP LUT TEST` (OFF/RAMP/LOG10, "NOT VERIFIED ON THE CAMERA").

![ColorChecker through the HASSEY kit](../images/lut-hasselblad-colorchecker.png)
*ColorChecker through the HASSEY kit — the 17th built-in v28 curve + the Nikon→X2D cross matrix:
top — the native Nikon RGB, bottom — the tone and the matrix [CALC].*

Three defects found while debugging (all fixed only in v28; 2.8 untouched):

1. **The file index was truncated to 8 bits** — files numbered ≥256 would point at the wrong entry
   (in 2.8 `FILES_MAX 96` with an 8-bit index).
2. **`CAPTURE.NKC` shows up in the LUT menu** after SAVE CAPTURE (`hidden()` misses it) — cosmetic,
   present in 2.8 too.
3. **The `hex_line` stack overflow**: the ADD LUTS log writes 101 bytes into `char b[96]`; in v28 it
   zeroed a saved register of `install_run`, so slot C-1 was filled from a wrong buffer. Present in
   the working 2.8 as well (function since 2.6) — a candidate for the "delayed hang after loading
   slots" glitch (unproven). Buffer enlarged to 120.

Build: `python -B apps/lutlab/build_lutlab2_v28.py` → `SNAKE.NKA` 45 612 B, sha256
`ea6d5bf6…939b397`, 675 relocations. Stand: `python -I -B apps/lutlab/test_lutlab2_v28.py`
(86 checks; the 2.8 baseline — 55/55, re-run as a consolidated check). What the stand cannot prove: the
write to `0x20380018`, the display LUT/LTBLASET, PC BIND (a stub).

## 4. The 2.8 menu map (full)

`TARGET` was removed (screen and file are inseparable — proven on camera), but still exists in 2.8:
`ALL/IMP0/IMP1/SET0/SET1`. Main items: `LIVE APPLY ON/OFF`, `OFF: STOCK CURVE`, built-in curves,
`A:\LUT\` files, `CONVERT ALL .CUBE`, `COLOR FROM LUT`, `COLOR TEST`, `PREVIEW ON LIVE VIEW`,
`MODE: ALL PICTURE CONTROLS / BY PICTURE CONTROL` (signature binding is dead — the signature is
constant), `SAVE CAPTURE`, `REMOVE HOOK`, `ADD LUTS TO PIC.CONTROL`.

## 5. The safe first-run plan for v28 on camera

All via RAM and the card; rollback — `FROM ZERO OFF`, `REMOVE HOOK`, power off:

1. `LOG10 + LIVE` on "Neutral" → log;
2. `SET BASE A` (Neutral) → frame; "Flat" → `SET BASE B` → frame;
3. HASSEY → `FROM ZERO ON` → 10 s of video → log (expect `MONO WRITES > 0`, the base in `G0`);
4. `DISP LUT TEST: RAMP` — only in video mode, only with the log.

Risks the stand cannot remove: the write of 0 to `0x20380018`; the `0x203800f8…10c` set (rollback —
BASE); the LTBLASET candidates; the RAM trampoline. Read [safety.md](safety.md) before the first run.

## 6. Hook debugging: three lessons (useful for any next hook here)

1. A call from a function copy in the resident block must use an address computed from the block
   pointer — otherwise it lands in the "dead prefix".
2. A transition to an even address means ARM mode — resume only at `0x100e19ff` (Thumb).
3. The `imp_config` epilogue reads a 24-byte frame (r4–r8 + the return slot).

The stand-debugging method that worked: per-session dumps of the app's entry list + config lines +
per-press key traces, plus a control run of 2.8 under the same harness — separates stand artefacts
from regressions. Nearly every failure was a test-model defect, not an app defect.

## Provenance

Workspace: the LUTLAB development log (the workspace working notes, document 11; not included in the
repository) and the sources in [apps/lutlab/](../apps/lutlab/README.md).
