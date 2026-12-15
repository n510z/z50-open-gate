# "LUT from zero": why Monochrome stays B/W and how that is fixed

[Русская версия](lut-from-zero.ru.md)

Up: [README.md](../README.md)

Statuses: statics — [STATIC], Unicorn — [UNI], LUTLAB v28 stand 86/86 — [UNI]; **the mode was never run on a
camera**.

## 1. The problem

The selected Picture Control affects the picture in four places, while LUTLAB 2.8 replaces only one
(the curves):

| Pipeline stage | Set by | What LUTLAB 2.8 does |
|---|---|---|
| Curves (linear 15-bit input) | `P[0x17]` → 6 tables × 205 nodes | **replaces** (and the input table is the same for every PC) |
| Colour matrix #1 (RGB→YCbCr, unit 512) | `P[0x15]` → block G, `0x20380b00…b10` | multiplies the **matrix of the selected PC** (`C × firmware`) — Monochrome already has colour zeroes there |
| Monochrome stage | `0x20380018` (0↔7) and `0x203800fc` ← byte `P[0]+0x27` | **untouched** |
| PC tables: 257 pts, 5×129, 6×65, 162/130 | `P[0x22]`, `P[0x23…27]`, `P[0x19]`, `P[0x10/11]` | **untouched** |

Result: under "Monochrome" (or any toned mono, PC class byte `+2` = 1/2) the picture stays black and
white regardless of curve or LUT matrix — the colour is removed by stages **after** the hook.

## 2. The fix — the FROM ZERO mode (v28)

"LUT from zero" means **replace the PC-dependent parameters with your own** (captured from a "clean"
profile), not multiply onto the firmware ones:

1. The user selects "Neutral" or "Flat" once and presses `SET BASE A/B` — on the next frame the hook
   saves that PC's full configuration (block G of 0xB0 bytes, 6 curves, applier bytes
   `P[0]+0x26..2b`, the 257 / 6×65 / 5×129 / 162 / 130 tables).
2. While a LUT is active, the hook substitutes **BASE instead of the selected PC** and writes 0 to
   `0x20380018` on every job. Matrix = `LUT × BASE matrix`, not the selected profile's.

Implementation in v28: a **10-byte edit of the `imp_config` entry (`0x100e19f2`) → a trampoline in
the resident block → `zero_edit`** (a copy inside the resident block). With FROM ZERO off the output
is byte-identical to stock [UNI].

| Item | Field/address | Value under FROM ZERO |
|---|---|---|
| Mono status | `0x20380018` | 0 ("Standard" = 0; no register writer found in the image) |
| Six step bytes | `P[0]+0x26…+0x2b` → `0x203800f8…10c` | from BASE |
| Colour matrix | `P[0x15]` → `0x20380b00…bbc` | G from BASE, matrix #1 = `C × BASE matrix` |
| Curves | `P[0x17]` → `0x20383900…` | our 6×205 u16 (as in 2.8) |
| Tables 257 / 129×5 / 65×6 / 162 / 130 | `P[0x22]`, `P[0x23…27]`, `P[0x19]`, `P[0x10]/[0x11]` | from BASE (or identity — `FLAT TABLES`, an experiment) |

The Sony experience (ArcaneLantern, "camera-look v2") [EXT] confirms the approach: their look also
**becomes the profile itself** (the grid is a residual against the native response), not an overlay;
and they state honestly that creative looks do not apply to log video. Our "log in file + style on
screen" route is the LCD LUT ([log-and-screen.md](log-and-screen.md)).

## 3. What this does not give, and risks (untested on camera)

- Writing 0 to `0x20380018`: no register writer found in the image — behaviour unproven.
- Replacing the six bytes clears the whole `0x203800f8…10c` register set — watch on live view;
  rollback via BASE.
- Which table carries the PC gamma/contrast is undetermined (candidate: the 257-point one, same grid
  as the NP3 curve).
- The function building P from the PC sliders is not localized — so BASE is captured from the camera,
  not computed.
- The RAM trampoline and BASE capture have only executed on the bench.

The safe first-run plan is in [lutlab-app.md](lutlab-app.md), §5.
