# Ready LUT files for the camera (NKC2)

[Русская версия](README.ru.md)

Up: [README.md](../README.md)
How they were made: [docs/cube-fit.md](../docs/cube-fit.md)

Copy into `A:\LUT\` on the card. All files are NKC2, 1272 bytes (3 curves × 205 nodes + a 3×3
matrix), produced by the fixed `cube_fit_v2.py` converter, verified by the parser port and on a dense
sample. The fitness list was re-checked on 2026-12-04.

| File | What it does | Status |
|---|---|---|
| `HASSEY.NKC` | a "Hasselblad-like" look: a film curve (tanh over log2) + the Nikon→X2D cross matrix; grey ≈47 % of code, plateau below −3 EV | fit for use (built, not fitted; monotonic) |
| `ARCTIC.NKC` | cold tone + saturation (33³) | fit |
| `VINTAGE.NKC` | a vintage look (33³) | fit |
| `BLEACH.NKC` | bleached, saturation −55 % (33³) | fit |
| `NOIR.NKC` | monochrome by matrix (33³) | fit |
| `SUNSET.NKC` | a brightness-weighted hue shift (33³) | fit (the monotonic out_v2 variant) |
| `CROSS.NKC` | per-channel curves (33³) | fit |
| `CONTR1D.NKC`, `FADE_1D.NKC`, `PUNCH_S_1D.NKC` | 1D: contrast / fade / punch | fit |
| `TEAL_ORANGE.NKC`, `VIVID_RED_3.NKC`, `WARM_SOFT_3.NKC`, `FADE_MATTE_.NKC` | 17³ LUTs, refitted on 17 nodes | fit — **only these versions**; the four files of the earlier, pre-fix converter output (same names) carry a sawtooth, do not put them on a camera |

sha256 of a few files for post-copy verification:

```
cdcd63f14205bb3de9ad91343cc796f647026de22870020c814631331342ce22  ARCTIC.NKC
39ec0a3e3efb729e7fe5afa09f8aafadca665ad1c36945a2054e2c6613daf8f5  HASSEY.NKC
3ed400525f10ecb5f1eb2c2539892a13e97a9b1542539e16364e91a95e3140c8  SUNSET.NKC
4992ef73ebce27ac910d35bc823b6232f91d83a06373c381680d713ba1502be9  TEAL_ORANGE.NKC
```

## How to use

- **On LUTLAB 2.8 today**: `HASSEY.NKC` and the log curves — with the "Neutral"/"Flat" PC, ADL off
  (until v28, colour looks are partially suppressed by the selected profile's matrix —
  [docs/lut-from-zero.md](../docs/lut-from-zero.md)).
- Names: the camera shows 8.3 (`VIVID~1.NKC`); LUTLAB understands long names too.
- Every LUT acts on video **and live view** (the global hook); in 2.8 colour = `LUT × matrix of the
  selected PC`, in v28 — `× the BASE matrix` under FROM ZERO.
- Monitor previews: [ARCTIC](../images/lut-arctic-colorchecker.png),
  [HASSEY](../images/lut-hasselblad-colorchecker.png) (the images are model runs, not camera frames).

## License

The curves are our generation (formulas from `make_luts.py`, `curves_14to8.py` — the generator
scripts carry GPL-3.0-or-later headers); the HASSEY cross matrix comes from public DNG data
(darktable/rawspeed `cameras.xml`); the proprietary Hasselblad HNCS curve is not public and was not
invented. The repository license is GNU GPL v3.0 or later (the [LICENSE](../LICENSE) file in the repository root); the files without a header are covered by it.
