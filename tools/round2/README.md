# round2/ — the research series of 2026-12-03/04 (b1…b7)

[Русская версия](README.ru.md)

Up: [README.md](../README.md)

64 files in eight sub-folders — the research series of 2026-12-03/04: eight sub-investigations
(b1…b7) around two topics — "open gate taller than 2640 rows" (static, Unicorn, QEMU) and
"video-path colour/tone" (LUT hooks, `.cube` fitting, LUTLAB v28, the "12-bit inside" flag). The
scripts patch **the owner's own decoded stock firmware module** or read its bytes; no firmware
files are part of the repository. The series results are described in the [`docs/`](../../docs/) documents (see
the table).

## The sub-investigations

| Folder | Files | What | Results described in |
|---|---|---|---|
| [b1-sony-deep/](b1-sony-deep) | 1 | the design-JSON summary of the ArcaneLantern project (Sony open gate): counts by kind, sample sites — the methodology source | context: [docs/open-gate-recipe.md](../../docs/open-gate-recipe.md) |
| [b2-nikon-deep/](b2-nikon-deep) | 1 | transferring addresses/signatures from Z fc / Z30 / Z5 / Z7II to our EG1630 image (Z50 C2.60) | [docs/video-pipeline-cross-model.md](../../docs/video-pipeline-cross-model.md) |
| [b3-lut-static/](b3-lut-static) | 7 | static analysis of the LUT hooks: xrefs, MOVW+MOVT, literals, executing the native `FUN_100e279a` in Unicorn, the [`lutlab_v28_base.c`](b3-lut-static/src/lutlab_v28_base.c) fragment | [docs/lut-hooks.md](../../docs/lut-hooks.md), [docs/lut-from-zero.md](../../docs/lut-from-zero.md) |
| [b4a-og-unicorn/](b4a-og-unicorn) | 14 | "open gate taller than 2640" geometry on Unicorn: contract checks of the height consumers, the mode table 0x106459CC, the row selector, the final scaler 0x10127C8E, OG candidates | [docs/open-gate-limits.md](../../docs/open-gate-limits.md), [docs/mode-table-patch.md](../../docs/mode-table-patch.md), [docs/pdaf-row-limit-dossier.md](../../docs/pdaf-row-limit-dossier.md) |
| [b4q-og-qemu/](b4q-og-qemu) | 4 | open-gate runs in QEMU: a Bayer scene from a photo, geometry cards, LCD frames, the run driver | [docs/mode-table-patch.md](../../docs/mode-table-patch.md) (booting K1/K1b), [docs/open-gate-limits.md](../../docs/open-gate-limits.md) (the `og-rows-c` hang from N=12) |
| [b5-lut-fit/](b5-lut-fit) | 7 | fitting `.cube` → NKC2 curves + matrix: versions v1/v2, dense-sample evaluation, "how many nodes per LUT size", the grey baseline, the LOG screen tables | [docs/cube-fit.md](../../docs/cube-fit.md), [docs/log-and-screen.md](../../docs/log-and-screen.md); the working copy — [tools/cube-fit/](../cube-fit) |
| [b6-lutlab-v28/](b6-lutlab-v28) | 25 | LUTLAB v28 debugging on the Unicorn stand: the `imp_config` hooks, the session-3b hang, the cursor, menu-entry dumps; [`probe/`](b6-lutlab-v28/probe/) — diagnostic NKA builds and their sources | [docs/lutlab-app.md](../../docs/lutlab-app.md), [docs/lut-from-zero.md](../../docs/lut-from-zero.md) |
| [b7-bitdepth/](b7-bitdepth) | 5 | the "12-bit inside" flag `ctx+0x964`: BL calls, the template-RAM diff between flag 0/1 runs, a Unicorn run of the job builder 0x16, Z6 II landmarks | [docs/bitdepth-12bit.md](../../docs/bitdepth-12bit.md) |

The complete list with sizes, dates, first comments and imports — [FILES.tsv](FILES.tsv).
Layout: `b1`, `b2`, `b3`, `b4a`, `b4q`, `b5`, `b7` keep their scripts in `src/`; `b6` is flat, with
a `probe/` sub-folder (16 files: the builders and patchers of the diagnostic probes `probe28.nka` /
`probe_v28.nka`, their C sources `lutlab_probe28.c` / `lutlab_probe_v28.c`).

## How to run

- Interpreter: Python 3 (developed on 3.12), run `python -I -B -X utf8 <script.py>` (for `src/`
  folders — from inside them).
- pip dependencies: unicorn, capstone, numpy, Pillow (PIL).
- Workspace-only dependencies (not included): `pyramid_contract`, `z50_native`, `build_z50`,
  `verify_video_v2`, `og_geometry` (a copy exists in [tools/live/](../live)), `hasselblad` (a copy
  exists in [tools/cube-fit/](../cube-fit)), `build_nka`, `boot_health`, `session_z50`,
  `z50_input`, `record_probe`; the B4q scripts run the emulator from the z50-qemu-emulator project
  (also not included). The B4a scripts import `s125_scaler_probe` from
  [tools/sessions/](../sessions) (the import path assumes the research workspace — point it at
  your copy of the repository).
- **`USERPATH`: 30 scripts** carry hard-coded paths of the research workstation — edit the paths at
  the top of a script before running. Per sub-folder: b4a — 6, b4q — 3, b6 — 20 (13 of them in
  `probe/`), b7 — 1.
- **`FWREF`: 2 scripts** (`b4a/find_videotables.py`, `b4q/emu_watch.py`) expect a firmware
  image/module file; the firmware files themselves are not distributed — you need your own decoded
  EG C2.60.

## Honest status

Historical research scripts of the 2026-12-03/04 series: kept as the record of how each result was
obtained; not maintained. By the repository tags: B3/B5 — static and stand (`[STATIC]`, `[UNI]`);
B4a — the Unicorn stand (`[UNI]`/`[STATIC]`), the geometry candidates were later verified live
([docs/open-gate-limits.md](../../docs/open-gate-limits.md)); B4q — firmware code executed in QEMU
(`[QEMU]`), never flashed to a camera; B6 — the stand 86/86, never run on a camera (`[UNI]`);
B7 — Unicorn (`[UNI]`). The working converter is `b5/cube_fit_v2.py`; its maintained copy lives in
[tools/cube-fit/](../cube-fit).

## Provenance

- workspace: [`isledovania/2026-12-03-round2-lut-opengate`](../../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.md) (the working folders of the
  series), files dated 2026-12-03…2026-12-04 per [FILES.tsv](FILES.tsv).
