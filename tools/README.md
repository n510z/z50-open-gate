# PC tools: the LUT converter, live USB edits, and experimental module builders

[Русская версия](README.ru.md)

Up: [README.md](../README.md)

This folder holds the PC tools of the Nikon Z50 research: the `.cube` → NKC2 converter, live USB
edits of the video path (open gate), builders of experimental EG modules, and analysis of recorded
clips. The code folders are **historical research scripts**: they are kept as the record of how each
result of the research series of 2026-11…12-06 was obtained; they are not maintained. Every builder
patches **the owner's own decoded stock firmware module** — no firmware files are part of the
repository. In each folder's `FILES.tsv`: `FWREF` — how many scripts expect a firmware image/module,
`USERPATH` — how many carry hard-coded paths of the research workstation (edit the paths at the top
of a script before running).

## Folder map

| Folder | Files | Contents | Results described in |
|---|---|---|---|
| [cube-fit/](cube-fit) | 6 | the `.cube` → NKC2 converter (working version) | [docs/cube-fit.md](../docs/cube-fit.md) |
| [live/](live/README.md) | 47 | live USB edits: the [`c2.py`](live/c2.py) cascade, the S149 layout, PDAF probes, scout scripts, [`analysis/`](live/analysis/) | [docs/open-gate-recipe.md](../docs/open-gate-recipe.md), [docs/pdaf-row-limit-dossier.md](../docs/pdaf-row-limit-dossier.md) |
| [round2/](round2/README.md) | 64 | the series of 2026-12-03/04, sub-investigations b1…b7: Unicorn/QEMU open-gate geometry, LUT fitting, LUTLAB v28 debugging, "12-bit inside" | [round2/README.md](round2/README.md) |
| [sessions/](sessions/README.md) | 231 | builders/analysers of the S13…S144 experiments (October–November 2026): `build_open_gate_sNN*`, `build_diag_sNN*`, `verify_*` | [sessions/README.md](sessions/README.md) |
| [z50_usb/](z50_usb/README.md) | 52 | USB helpers of the live tools: WPD/PTP transport, recording sessions, grid/band analysis, key map scans | [z50_usb/README.md](z50_usb/README.md) |

The original reports of this research series are collected in [`docs/archive/`](../docs/archive/) (Russian original +
English translation); at the time of publishing this file the folder is still being filled — see the
map in the root [README.md](../README.md).

## cube-fit/ — the `.cube` → NKC2 converter

Description, error tables and the "node count = LUT size" lesson:
[docs/cube-fit.md](../docs/cube-fit.md).

```
python -I -B -X utf8 cube-fit/cube_fit_v2.py INPUT.cube --out OUTDIR --stock <LUTLAB.BIN>
python -I -B -X utf8 cube-fit/cube_fit_v2.py --all DIR --out OUTDIR --stock <LUTLAB.BIN>
```

`<LUTLAB.BIN>` — the stock-curve capture from your own camera (LUTLAB 2.8 → `SAVE CAPTURE` writes
`A:\LUTLAB.BIN` to the card). It is not distributed with the repository: the capture holds Nikon's
stock curve bytes.

| File | Contents |
|---|---|
| `cube_fit_v2.py` | **the fixed converter** — use only this one |
| `cube_fit.py` | the original B5 version (its tests pass; for LUTs < 33³ it produced sawtooth curves — kept as documentation and as the library v2 imports) |
| [`test_cube_fit.py`](cube-fit/test_cube_fit.py) | 30 fitting tests |
| `curves_14to8.py` | "14 bit inside, 8 outside": codes-per-EV tables for STOCK/LOG10/LOG12/HASSEY, generates [`lut_builtin_hasselblad.h`](../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/b5-lut-fit/out/lut_builtin_hasselblad.h) |
| `screen_log_lut.py` | the inverse screen tables for LOG10/LOG12 (33 nodes for `0x2014a000` + a 256×u8 software variant) + simulation |
| [`hasselblad.py`](cube-fit/hasselblad.py) | the Nikon → Hasselblad X1D II/X2D cross matrix from public DNG data |

Dependencies: numpy (no scipy), Python 3.12. The `python -I -B` requirements: no `__pycache__`
written or read. The optional `--stock` capture file `<LUTLAB.BIN>` is made on your own camera
(see [docs/cube-fit.md](../docs/cube-fit.md)).

## live/ — live USB edits (open gate)

| File | Contents |
|---|---|
| [`live_layout.py`](live/live_layout.py) | the S149 memory layout without flashing (moves pool `0x1B`, ring 40) — the first step of the OG recipe |
| [`c2.py`](live/c2.py) | the tall geometry: `c2.py b --ref1 0xF236B000 --d0a0 2 --start 26 --ch 2640 --pyr 660`; `restore` — rollback |
| [`livecore.py`](live/livecore.py) | the USB transport (WPD camera, word read/write, physical address aliases) |
| [`profiles.py`](live/profiles.py) | pipeline profiles for [`c2.py`](live/c2.py) |
| [`og_geometry.py`](live/og_geometry.py) | the geometry candidate table computation (no camera needed) |
| [`pdaf_start.py`](live/pdaf_start.py) | the sensor window start via the S96 table (the old way; never arm the S96 table outside a record start — rule 9 of [docs/safety.md](../docs/safety.md)) |
| [`pdaf_range_probe.py`](live/pdaf_range_probe.py) | a read-only probe (the PdAf block, PixelMappingServ lists; never ran) |
| [`ring_test.py`](live/ring_test.py) | the live 40-frames-instead-of-60 ring test |

The full table of all 47 files (including `analysis/` — seam mapping, PDAF-stripe removal, noise)
is in [live/README.md](live/README.md).

**Honest warning:** the scripts are provided as-is and serve as method documentation. They carry
workspace-only dependencies (not included): `build_s149.py` (builds S149 from a stock image;
`live_layout.py` imports it), the USB transport modules `z50_ptp` and `encprobe` (point the
`Z50_EMU_TOOLS` environment variable at the emulator tools folder that contains them), and an
extracted stock EG image (`Z50_EG_STOCK` / `Z50_EG_S144` environment variables). To make them work
you need: (1) your own extracted C2.60 image (see z50-firmware-re), (2) the S149 builder,
(3) a camera running the debug USB firmware (S148-USBW / S70R) — **the USB transport does
not work on stock firmware**. Live edits — only per [docs/safety.md](../docs/safety.md).

Usage order — [docs/open-gate-recipe.md](../docs/open-gate-recipe.md).

## sessions/ — experimental module builders (October–November 2026)

231 files: the builders `build_open_gate_sNN*.py` (97) and `build_diag_sNN*.py` (25), USB debuggers,
journal decoders, `verify_*` checks and analysis labs. Each session SNN is its own experimental
EG module on top of the decoded stock module; the series results are in
[docs/open-gate-limits.md](../docs/open-gate-limits.md) and
[docs/mode-table-patch.md](../docs/mode-table-patch.md). File and run tables —
[sessions/README.md](sessions/README.md).

## z50_usb/ — USB helpers of the live tools

52 files: the WPD/PTP transport (`z50_ptp.py`), recording sessions and register dumps, grid/band
analysis of recorded clips, key map scans. Used by the [`live/`](live/) scripts; the table is in
[z50_usb/README.md](z50_usb/README.md).

## round2/ — the research series of 2026-12-03/04 (b1…b7)

64 files in eight sub-folders: b1/b2 — the Sony design-JSON summary and address transfer from other
Nikon models; b3 — static analysis of the LUT hooks; b4a/b4q — "open gate taller than 2640"
geometry on Unicorn and in QEMU; b5 — `.cube` → NKC2 fitting; b6 — LUTLAB v28 stand debugging;
b7 — the "12-bit inside" flag. Results in [docs/open-gate-limits.md](../docs/open-gate-limits.md),
[docs/mode-table-patch.md](../docs/mode-table-patch.md),
[docs/lutlab-app.md](../docs/lutlab-app.md), [docs/bitdepth-12bit.md](../docs/bitdepth-12bit.md)
and other documents; the sub-investigation map is [round2/README.md](round2/README.md).

## Status, dependencies and paths (summary)

| Folder | Files | `USERPATH` | `FWREF` |
|---|---|---|---|
| sessions/ | 231 | 6 | 124 |
| z50_usb/ | 52 | 1 | 7 |
| live/ | 47 | 4 | 4 |
| round2/ | 64 | 30 | 2 |

- `FWREF` — the script references a firmware image/module (the decoded stock EG C2.60). **No
  firmware files are part of the repository**; to reproduce anything you need your own extracted
  C2.60 image (see z50-firmware-re).
- `USERPATH` — the script still carries hard-coded paths of the research workstation; edit the
  paths at the top of the script before running (full lists — in each folder's README).
- Many scripts import modules that stayed behind in the research workspace and are not part of the
  repository (workspace-only dependency, not included): `build_z50`, `build_safe`, `build_s149`,
  `build_nka`, `z50_debug`, `z50_params`, `z50_ptp`, `encprobe`, `recording_lab`,
  `readout_geometry_lab`, `decrypt_firmware`, `z50_addresses`, `z50_native`, `og_geometry`,
  `hasselblad` and others. pip packages found: numpy, capstone, unicorn, keystone, Pillow, av,
  scipy, comtypes.
- Honest status: historical research scripts, kept as the record of how each result was obtained;
  not maintained. What was proven on the camera / in QEMU / on the stand only is fixed in the
  [`docs/`](../docs/) documents (the `[CAM]` / `[QEMU]` / `[UNI]` / `[STATIC]` tags).

## Misc

- License: the scripts that carry an `SPDX-License-Identifier` header are GPL-3.0-or-later or
  GPL-2.0-or-later (five files, see the first lines of the files); the rest have no license header
  and are covered by the repository license — GNU GPL v3.0 or later (the [LICENSE](../LICENSE) file in the repository root).
- Cyrillic output: `python -I` ignores `PYTHONIOENCODING` — scripts printing Cyrillic call
  `sys.stdout.reconfigure(encoding='utf-8')` themselves.

## Provenance

Workspace (not part of the repository):

- [`Z:\proshivka\emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) — the emulator tools folder of the S-series experiments
  (sessions: 2026-11-05…11-18; z50_usb: 2026-11-05…11-14; live: 2026-11-15…12-06): the USB
  transport modules, the `build_z50` / `build_s149` / `build_nka` builders and the extracted
  firmware images the scripts were developed against;
- [`Z:\proshivka\isledovania\2026-12-03-round2-lut-opengate\`](../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.md) — the working folders of the series of
  2026-12-03/04 (round2: 2026-12-03…12-04).
