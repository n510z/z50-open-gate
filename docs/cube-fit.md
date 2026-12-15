# cube_fit_v2: the PC-side `.cube` → NKC2 converter and the "node count = LUT size" lesson

[Русская версия](cube-fit.ru.md)

Up: [README.md](../README.md)
Tool: [tools/cube-fit/](../tools/README.md) · Ready files: [lut/](../lut/README.md)

There is no hardware 3D-LUT in the pipeline, so any `.cube` is approximated by the model
`LUT(r,g,b) ≈ M·(f_R(r), f_G(g), f_B(b))`: three per-channel curves + a 3×3 matrix (row sums = 1).
The tool fits curves and matrix **iteratively** (exact least squares for the matrix ↔ a joint fit of
the three curves), measures the error in ΔE00 (CIEDE2000 verified against the 34 Sharma reference
pairs, deviation 4.9·10⁻⁵) and emits a camera-ready NKC2:

```
python -I -B -X utf8 tools/cube-fit/cube_fit_v2.py INPUT.cube --out OUTDIR --stock <LUTLAB.BIN>
python -I -B -X utf8 tools/cube-fit/cube_fit_v2.py --all DIR --out OUTDIR --stock <LUTLAB.BIN>
# output: OUTDIR/NAME.NKC (1272 B), NAME-report.json, NAME-colorchecker.png, NAME-gradient.png
```

Curves enter the camera as `f(stock(x))·29271` on the 205-node grid; the matrix as `C = K·M·K⁻¹`
(BT.709). `--stock` is the camera's stock-curve capture: run LUTLAB 2.8 on your own camera and use
`SAVE CAPTURE` — it writes `A:\LUTLAB.BIN` to the card; that file is the argument. It is not
distributed with the repository (the capture contains Nikon's stock curve bytes); the capture used in
this research had SHA-256 `1511f3d6dde7d8f82865bba8cd3918abc1b915602a1aea11dfd6a5f26f5a53db`.

## 1. The lesson: curve nodes must coincide with LUT nodes

The original `cube_fit.py` (sub-investigation B5) always built curves on 33 nodes and measured the error only at
the LUT lattice nodes. For a 17³ LUT the lattice nodes coincide only with the even curve nodes — the
odd ones are unconstrained, and in all four 17³ LUTs the fit "wandered" there: the curves went
"sawtooth" (TEAL_ORANGE — a drop of −765 out of 32767 between adjacent camera-table nodes, ≈6 codes
out of 255), and the error **between** nodes was 4–19× worse than reported (median) and 2–6× worse
(max). On smooth gradients (sky, skin) the sawtooth would produce ripple and banding.

`cube_fit_v2.py` (the reworked version of the 2026-12-03 research series): **the curve node count = the LUT size** (size/2+1 for even
sizes), the error is also evaluated on a dense sample inside the cube (random points + midpoints
between nodes; ground truth — trilinear LUT sampling, as in a video editor), and a non-monotonic
result is never emitted (curves are projected onto monotonic ones, PAVA; `--free` overrides). The
experiments that established this: `exp_points_eval.py`, `exp_dense_eval.py` (not included in the
repository).

**Rule going forward:** any curve/LUT fitter must evaluate the error at points between the training
nodes.

## 2. The numbers: the old camera method vs the converter

Median ΔE00 vs the "grey axis on camera" (the old LUTLAB method: a curve from the grey axis only):

| LUT | size | old camera method | `cube_fit.py` at nodes | same, **between nodes** | `cube_fit_v2.py` between nodes |
|---|---|---|---|---|---|
| teal_orange | 17³ | 34.1 | 0.27 / 1.25 / 2.88 | **3.40 / 9.16 / 18.49** | 0.25 / 1.02 / 3.04 |
| vivid_red | 17³ | 33.4 | 0.44 / 2.00 / 4.21 | **1.68 / 3.69 / 8.23** | 0.38 / 1.26 / 3.87 |
| warm_soft | 17³ | 31.7 | 0.13 / 0.76 / 1.56 | **1.77 / 3.90 / 7.57** | 0.12 / 0.38 / 1.44 |
| fade_matte | 17³ | 26.2 | 0.07 / 0.28 / 1.26 | **1.32 / 2.70 / 5.88** | 0.06 / 0.21 / 1.22 |
| ARCTIC | 33³ | 30.5 | 0.08/0.42/1.45 | 0.08/0.31/1.28 | 0.08/0.30/1.19 (same bytes) |
| BLEACH | 33³ | 29.6 | 1.05/3.01/5.54 | 0.97/2.49/5.07 | 0.98/2.42/5.07 |
| NOIR (mono) | 33³ | 20.9 | 0.36/1.48/4.24 | 0.36/1.48/4.24 | 0.36/1.52/4.24 |
| SUNSET | 33³ | 34.5 | 0.42/1.29/8.24 | 0.42/1.25/8.01 | monotonic: 0.47/1.37/6.80 |
| CROSS | 33³ | 31.1 | 0.00 | 0.00 | same bytes |
| CONTR1D, fade_1d, punch_s_1d | 1D | ≈0 | 0.00 | 0.00 | same bytes |

(median / p95 / max; the full ARCTIC…VINTAGE 33³ list is in the B5 report of the research series.)

The improvement over the old camera method is **1.5–2 orders of magnitude** (ΔE00 21–35 → 0.06–1.0
on the dense sample).

![14→8 curves: STOCK, LOG10, LOG12, HASSEY](../images/lut-tones-curves.png)
*Curves from `curves_14to8.py`: 8-bit code distribution across exposure stops.*
![Gradient −8…+3 EV](../images/lut-tones-gradient.png)
*Banding on a smooth gradient for the same curves.*
![TEAL_ORANGE through the fixed converter](../images/lut-teal-orange-gradient.png)
*A 17³ LUT run through `cube_fit_v2.py`: the sawtooth is gone.*

## 3. What transfers and what does not

Transferred by the "3 curves + matrix" model: fade_matte, warm_soft, ARCTIC, VINTAGE — everything
(tone + saturation); teal_orange — tone, saturation, hue rotation; vivid_red — the global shift, a
particular red edit partially; BLEACH — saturation −55 % (but the "saturation first, contrast second"
order is not transferable); SUNSET — a brightness-weighted hue shift (tails up to 8.2); NOIR —
monochrome by matrix (tone inside the mono remains a residual).

Fundamentally not transferable (no 3D table in the processor): brightness-dependent edits; the
"saturation first, contrast second" order; editing a single hue. Full 3D — only in post through
inverse LUTs.

![ARCTIC: ColorChecker through the fitted model](../images/lut-arctic-colorchecker.png)
*The ARCTIC run (33³): top — the LUT, bottom — the "curves + matrix" model.*

## 4. Tests

`test_cube_fit.py` — **30/30** (re-verified 2026-12-04): identity → ΔE00 1.7·10⁻¹⁰;
pure saturation → the matrix exactly; the grey axis → the curves exactly; a full NKC2 round trip
through the `nkc_load` parser port byte-for-byte. Real LUTs — 13: 6 from `1dlut-z30-filters`
(4 three-dimensional 17³ + 2 one-dimensional) and 7 of ours (6 three-dimensional 33³ + 1
one-dimensional).

## Provenance

Workspace: [`b5-lut-fit`](../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/b5-lut-fit/REPORT-RU.md) of the research series of 2026-12-03/04 (`Z:\proshivka\isledovania\
2026-12-03-round2-lut-opengate\b5-lut-fit\`), which holds the experiment scripts, the fitted NKC
outputs and the camera captures. The ready `.NKC` copies live in [lut/](../lut/README.md).
