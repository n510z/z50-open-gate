# sessions/ — experimental EG module builders of the S series (October–November 2026)

[Русская версия](README.ru.md)

Up: [README.md](../README.md)

231 files — the working scripts of the S13…S144 experiment series on the Z50 open gate and video
path (October–November 2026). Every `build_open_gate_sNN*.py` builds its own experimental EG module
by patching **the owner's own decoded stock firmware module** (no firmware files are part of the
repository): the sensor window, T1/T2 resizers, IMP windows, the H.264 encoder, the frame-size menu,
the NKA loader. The diagnostic builds `build_diag_sNN*.py` add SD-card loggers; `verify_*` check the
build logic in Unicorn and natively; the labs (`video_profiles_lab.py`, `z50_native.py`,
`z50_keycodec.py`) are offline analysis. Series results:
[docs/open-gate-limits.md](../../docs/open-gate-limits.md) (pipeline limits, the K1…K7 candidates),
[docs/mode-table-patch.md](../../docs/mode-table-patch.md) (the video mode table, the K1/K1b
modules), [docs/open-gate-recipe.md](../../docs/open-gate-recipe.md) (the live recipe),
[docs/encoder-limits.md](../../docs/encoder-limits.md) (the encoder),
[docs/pdaf-row-limit-dossier.md](../../docs/pdaf-row-limit-dossier.md) (the PDAF row limit),
[docs/gallery-raw.md](../../docs/gallery-raw.md) (the raw-frame gallery by experiment).

## File table (by name group)

| Group | Count | What | Examples |
|---|---|---|---|
| `build_open_gate_sNN*.py` | 97 | the experimental module builder of session SNN: edits of the decoded stock EG (sensor window, resizers, IMP, encoder, menu, NKA loader) | [`build_open_gate_s97.py`](build_open_gate_s97.py) (sensor window from row 26), [`build_open_gate_s107.py`](build_open_gate_s107.py) (baked OG preview), [`build_open_gate_s144.py`](build_open_gate_s144.py) |
| `build_diag_sNN*.py` | 25 | diagnostic builds: record/pool/sensor/register state loggers to the SD card | [`build_diag_s20.py`](build_diag_s20.py), [`build_diag_s47.py`](build_diag_s47.py) (sensor serial journal), [`build_diag_s56.py`](build_diag_s56.py) (encoder register dump) |
| `read_diag_sNN*.py` | 12 | decoders of the diagnostic builds' card journals | [`read_diag_s28.py`](read_diag_s28.py) (pool time series), [`read_diag_s48.py`](read_diag_s48.py) |
| `build_usb_debug_sNN*.py` | 2 | USB debuggers: S69-dbg (PTP service reads) and S70R (the read-only debugger behind the live transport) | [`build_usb_debug_s70r.py`](build_usb_debug_s70r.py) |
| `build_video_vN.py` | 5 | early video builds v3…v8: 4K/FHD bitrates, the "Movie quality" menu | [`build_video_v5.py`](build_video_v5.py) |
| `verify_*.py` | 14 | build checks: Unicorn execution, native regressions, menu/label verification | [`verify_video_v5.py`](verify_video_v5.py), [`verify_z50.py`](verify_z50.py), [`verify_open_gate.py`](verify_open_gate.py) |
| `s125_*.py` | 6 | session S125: baseline recording, scaler/display probes, grid measurement | [`s125_scaler_probe.py`](s125_scaler_probe.py), [`s125_grid_measure.py`](s125_grid_measure.py) |
| `read_*.py` (live-session journals) | 5 | decoders of the S77/S82/S90–S92 RAM journals and capture reports | [`read_s82_log.py`](read_s82_log.py), [`read_frame_journal.py`](read_frame_journal.py) |
| `analyze_*`, `audit_*`, `compare_*` | 8 | offline capture analysis and register snapshot comparison | [`analyze_movie_frames.py`](analyze_movie_frames.py), [`compare_imp_blocks.py`](compare_imp_blocks.py) |
| static EG analysis | 24 | image atlas/queries, resizer and service table dumps, constant search, SVD, Z6/Z7 homologs, header search | [`eg_atlas.py`](eg_atlas.py), [`eg_query.py`](eg_query.py), [`dump_t1_records.py`](dump_t1_records.py), [`make_z50_svd.py`](make_z50_svd.py), [`find_homologs_z7.py`](find_homologs_z7.py) |
| NKA/NOR/HID builds | 3 | [`build_nka.py`](build_nka.py) (NKA1 applications, arm-none-eabi-gcc), [`build_hidh926.py`](build_hidh926.py), [`build_nor_partitions.py`](build_nor_partitions.py) (NOR for QEMU) | [`build_nka.py`](build_nka.py) |
| build infrastructure | 3 | the S14 bisect, the bake-completeness contract, provenance recording | [`build_s14_split.py`](build_s14_split.py), [`check_bake_coverage.py`](check_bake_coverage.py), [`collect_evidence.py`](collect_evidence.py) |
| other utilities | 27 | frame rate from the S47/S48 journals, grid fitting, FOV, clip desqueeze, release packing, `h264_sps`, the resizer filter model, extract_z6/z7 (reference), Unicorn header probes, the Ghidra server PowerShell scripts, `z50_keycodec`/`z50_msgscan`/`z50_native`, `video_profiles_lab` | [`fps_timing_analysis.py`](fps_timing_analysis.py), [`grid_precise_fit.py`](grid_precise_fit.py), [`pack_release.py`](pack_release.py), [`resizer_filter_model.py`](resizer_filter_model.py) |

The complete list with sizes, dates, first comments and imports — [FILES.tsv](FILES.tsv).

## How to run

- Interpreter: Python 3 (developed on 3.12), run `python -I -B -X utf8 <script.py>`.
- pip dependencies (the imports column of `FILES.tsv`): numpy, capstone, unicorn, keystone,
  Pillow (PIL), av (PyAV), scipy, comtypes.
- Workspace-only dependencies (not included): `build_z50`, `build_safe`, `build_video_v2`,
  `build_video_v7`, `z30_extensions`, `recording_lab`, `readout_geometry_lab`, `capture_packet_lab`,
  `isp_selection_lab`, `decrypt_firmware`, `z50_addresses`, `z50_firmware_identity`, `z50_debug`.
  Some scripts import modules from the neighbouring [`../z50_usb/`](../z50_usb/) folder: `z122_session`,
  `z50_params`, `z50_ptp`. Most builders expect your own extracted EG C2.60 image (or Z6/Z7 C3.80
  for reference).
- **`USERPATH`: 6 scripts** carry hard-coded paths of the research workstation — edit the paths at
  the top of the script before running: `build_nor_partitions.py`, `build_open_gate_s120.py`,
  `build_open_gate_s122.py`, `build_open_gate_s123.py`, `build_open_gate_s124.py`, `z50_msgscan.py`.
- **`FWREF`: 124 scripts** reference a firmware image/module; the firmware files themselves are not
  distributed. To reproduce anything you need your own decoded C2.60 image (see the z50-firmware-re
  repository).

## Honest status

Historical research scripts: kept as the record of how each result of the S series was obtained;
not maintained. The camera-verified sessions (`S54`, `S70R`, `S97`, `S119`, `S122`, `S144` and
others) and the stand results (K1/K1b in QEMU) are fixed in the [`docs/`](../../docs/) documents with the
`[CAM]` / `[QEMU]` / `[UNI]` / `[STATIC]` tags. `build_diag_s26.py` is intentionally left broken
("HISTORICAL BROKEN", see its header). `pack_project_backup.py` got the `BAK` flag for its name —
it is an archive packer, not junk. These scripts never write the camera's flash: every builder makes
a new module from the owner's decoded stock module; flashing that module is a separate risky step
(see [docs/safety.md](../../docs/safety.md)).

## Provenance

- workspace: [`emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) (the emulator tools folder), files dated 2026-11-05…2026-11-18
  per [FILES.tsv](FILES.tsv).
