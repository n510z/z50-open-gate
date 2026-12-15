# Log curves and "developed screen — log file"

[Русская версия](log-and-screen.ru.md)

Up: [README.md](../README.md)

Statuses: log curves and their use — **[CAM] proven on camera**; "developed screen" — data and
simulation ready [CALC], no camera experiment yet (the display-LUT register address is unknown).

## 1. Log curves: what they do and do not do

The built-in LUTLAB curves are true log-OETFs in the linear 15-bit domain:
`y = (log2(x+b) − log2 b)/(log2(1+b) − log2 b)`, `b = 2^−stops`. They do **not** add dynamic range —
the sensor/ISP clip stands above the table; the effect is a redistribution of a fixed range into the
shadows.

| Curve | Grey, code of 255 | Codes per EV stop | Note |
|---|---|---|---|
| STOCK | 165 | 5 (−4.8 EV) … 52 (near grey) | bands after shadow lift in post |
| LOG8 | 179 | 31.9 | least banding |
| LOG10 | 194 | 25.5 | the main option |
| LOG12 | 204 | 21.3 | widest range; bands in 8 bit after grading |
| NLOG | 93 | ≈25.9 | the N-Log formula from a previously recorded note, not verified against Nikon's document |
| HASSEY | 118 | 104 near grey, a plateau below −3 EV (code 8) | a film-like "final look", not grading material |

| EV | 14 bit | STOCK | LOG10 | LOG12 | HASSEY |
|---|---|---|---|---|---|
| −6 | 48 | 22 | 51 | 79 | 8 |
| −4 | 192 | 41 | 94 | 119 | 8 |
| −2 | 768 | 76 | 143 | 161 | 11 |
| 0 (grey) | 3072 | 143 | **194** | **204** | **118** |
| +1 | 6144 | 194 | 219 | 225 | 221 |
| +2 | 12288 | 239 | 244 | 246 | 252 |
| +3 | 16384 | 255 | 255 | 255 | 255 |

The HASSEY curve: `y = 0.03 + 0.97·(0.5 + 0.5·tanh((log2(u) − 0.114)/1.0))`, grey ≈ 47 % of code,
shoulder up to +2.4 EV. The "Hasselblad-like" set = this curve + the Nikon→X2D cross matrix
(ΔE00 median 1.20, max 5.43; the source is public DNG matrices; the proprietary HNCS curve is not
public and was not invented): [the colorchecker image](../images/lut-hasselblad-colorchecker.png).

![The curve table](../images/lut-tones-curves.png)

## 2. How to shoot log today (camera-proven)

LUTLAB 2.8: PC = **Neutral**, **ADL off**, **M** mode, LOG10 or LOG12 — visible on the screen and in
the file. Verification protocol (a −3…+2 EV sweep in 1 EV steps; criteria: 31.9/25.5/21.3 codes per
EV ±15 %; grey ±8 codes; highlights: +1 EV ≈ 230, +2 EV ≈ 244; shadows: −4.8 EV ≈ 81).

The "impurity" of recorded log (a shadow slope of 0.04–0.07 code/EV instead of 0.10; the best model
"log over the stock curve", error 0.009–0.011) comes from uncaptured adaptive stages (ADL/AE
metering) that do not pass through the `0x100e271e` hook. M mode + ADL off minimizes it.

## 3. "Developed screen — log file"

The idea: the file is recorded with a log curve, while an inverse curve is injected into the screen
path (file code → linear light → stock LCD gamma), so the operator sees the normal look. Tone tables
cannot do this — screen and file share one table (proven on camera: the `IMP0/IMP1/SET0/SET1` targets
do not split them; only set 0 reaches the picture). The remaining point is the **LCD controller LUT
`0x2014a000`** (see [lut-hooks.md](lut-hooks.md), §6).

What is ready:

- **Tables** (33 nodes, 0..255; LOG12 and the 0..1023 scale are produced by `screen_log_lut.py`,
  which also emits `screen-log-tables.json`). LOG10:
  `0,7,10,13,15,18,21,23,26,30,33,37,41,46,51,57,63,69,76,84,93,103,114,126,139,153,169,186,202,217,231,243,255`.
  Linear interpolation of 33 nodes: error ≤ 2.25 codes (LOG10), 1.00 (LOG12).
- **Simulation** (a −7…+2.5 EV gradient and ColorChecker): without the table the file looks flat on
  screen (ΔE00 median 14.6 for LOG10, 21.7 for LOG12); with the table the operator sees **exactly the
  normal look** (ΔE00 median 0.00, max 0.40/0.64) while the file keeps the full log (grey: 194/204 in
  the file, 144 on screen vs 143 normal).

![LOG10 simulation: file / screen without table / screen with table](../images/lut-screen-log10-simulation.png)
![LOG12 simulation](../images/lut-screen-log12-simulation.png)

- **The camera experiment** (in v28 as `DISP LUT TEST: RAMP`): capture a baseline → write the ramp
  `i·2114` into surface B in all three channels → enable GMEN=1, GMTSL=1 in the LTBLASET candidates
  (`0x20142100`, `0x20144604`, `0x20144770`), one per run → expect the picture to become "linear" →
  rollback. Video mode only, from an app task, with logging.

Fallback if the LCD LUT stays dead: a software Y-LUT over the LCD banks 720×480
(`ED733000/ED8B3000`), ≈10 MB/s [CALC] — feasible for a background task.

Reference from Sony [EXT]: the video monitor-LUT on the A7M4 is **not wired up** (NULL message
handlers) — there is nothing to copy; our route has to be done by experiment.
