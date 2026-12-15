# z50_usb/ — USB helpers of the Z50 live tools

[Русская версия](README.ru.md)

Up: [README.md](../README.md)

52 files — the host side of the Nikon Z50 debug USB channel used by the live tools of
[live/](../live/README.md) and the sessions of the S series ([sessions/](../sessions/README.md)):
the WPD/PTP transport (`z50_ptp.py`), recording sessions over USB, read-only register and task
dumps via the S70R debugger, grid/band analysis of recorded clips, key map scans through the ExMCU
log. Everything works only with a camera running the debug USB firmware (S148-USBW / S70R);
**on stock firmware the transport does not come up**. The results obtained with these scripts:
[docs/open-gate-recipe.md](../../docs/open-gate-recipe.md),
[docs/encoder-limits.md](../../docs/encoder-limits.md) (the live encoder session),
[docs/pdaf-row-limit-dossier.md](../../docs/pdaf-row-limit-dossier.md) (camera probes),
[docs/gallery-raw.md](../../docs/gallery-raw.md) (grid/comb, PDAF ripple).

## File table (by name group)

| Group | Count | What | Examples |
|---|---|---|---|
| transport and recording | 6 | the Windows WPD/PTP transport, the USB probe, clip recording over USB, object download, bounded video measurement | [`z50_ptp.py`](z50_ptp.py), [`z50_probe.py`](z50_probe.py), [`z50_record_capture.py`](z50_record_capture.py), [`z50_sequence_capture.py`](z50_sequence_capture.py), [`z50_fetch_object.py`](z50_fetch_object.py), [`z50_record_test.py`](z50_record_test.py) |
| live parameters and measurements (S84–S108, S101) | 11 | USB parameters of the video path, the resizer filter override, clip series per sensor/filter/bitrate/frame-variant setting, the display rectangle, preview T2 | [`z50_params.py`](z50_params.py), [`z50_filter_sweep.py`](z50_filter_sweep.py), [`z50_sensor_sweep.py`](z50_sensor_sweep.py), [`z50_grid_sweep.py`](z50_grid_sweep.py), [`z50_rect_probe.py`](z50_rect_probe.py), [`z50_preview_compare.py`](z50_preview_compare.py) |
| register and task dumps | 11 | read-only IMP0/IMP1 dumps, the MMIO scan, the live encoder session, T-Kernel task snapshots, the P4 journal, NKA loader state/watch, the P0 monitor, post-hang recovery | [`z50_imp_wide.py`](z50_imp_wide.py), [`z50_encoder_capture.py`](z50_encoder_capture.py), [`z50_task_snapshot.py`](z50_task_snapshot.py), [`z50_nka_watch.py`](z50_nka_watch.py), [`z50_p0_monitor.py`](z50_p0_monitor.py) |
| sessions S117/S122 | 2 | the S117 hang probe (state during the freeze), the full S122 session (recording + grid measurement) | [`z117_hang_probe.py`](z117_hang_probe.py), [`z122_session.py`](z122_session.py) |
| timelines S132–S143 | 10 | read-only LCD/audio/task timelines around record start/stop and playback, the S143 clip still, app mode unlock | [`s139_stop_timeline.py`](s139_stop_timeline.py), [`s141_audio_state.py`](s141_audio_state.py), [`s143_still.py`](s143_still.py), [`s141_unlock.py`](s141_unlock.py) |
| key map (ExMCU) | 4 | a wide RAM scan for button states and decoding of family-2 frames from the log | [`keymap_scan.py`](keymap_scan.py), [`rx_decode.py`](rx_decode.py), [`rx_wait.py`](rx_wait.py), [`rx_body.py`](rx_body.py) |
| clip analysis and the stand | 8 | anatomy of the 27.9-row grid, the vertical profile, the LV garbage band, 2D FFT, example pictures, snapshot comparison, EmuCamera (a transport for the stand) | [`grid_anatomy.py`](grid_anatomy.py), [`fft2d.py`](fft2d.py), [`lv_band.py`](lv_band.py), [`emu_camera.py`](emu_camera.py), [`compare_record_capture.py`](compare_record_capture.py) |

The complete list with sizes, dates, first comments and imports — [FILES.tsv](FILES.tsv).

## How to run

- Interpreter: Python 3 (developed on 3.12), run `python -I -B -X utf8 <script.py>`.
- pip dependencies: `comtypes` (the WPD transport, Windows only), numpy, Pillow, av.
- Workspace-only dependencies (not included): `z50_debug` (the client of the S70R read-only
  debugger — the debugger itself is built by [`../sessions/build_usb_debug_s70r.py`](../sessions/build_usb_debug_s70r.py)),
  `z50_firmware_identity`; `z50_preview_compare.py` and `z50_rect_probe.py` import
  `build_open_gate_s106` from [`../sessions/`](../sessions/). `emu_camera.py` — a transport for the emulator
  stand's `DebugClient`.
- **`USERPATH`: 1 script** (`z122_session.py`) carries hard-coded paths of the research
  workstation — edit the paths at the top before running.
- **`FWREF`: 7 scripts** reference a firmware image/module (`z50_params.py`, `z50_filter_override.py`,
  `z50_filter_sweep.py`, `z50_grid_sweep.py`, `z50_s101_sweep.py`, `z50_sensor_sweep.py`,
  `z50_variant_test.py`); the firmware files themselves are not distributed.
- The camera needs the debug USB firmware (S148-USBW / S70R); everything is read-only except the
  explicit record/parameter commands. Safety rules — [docs/safety.md](../../docs/safety.md).

## Honest status

Historical research scripts of the S series (November 2026): kept as the record of how the camera
results were obtained (grid/comb, encoder limits, PDAF probes, the key map); not maintained.
`s137_timeline.py` has no first comment in `FILES.tsv`; by its name — a read-only LCD timeline for
S137 (not verified). The evidence tags of the described results are `[CAM]`.

## Provenance

- workspace: [`emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) (the emulator tools folder), files dated 2026-11-05…2026-11-14
  per [FILES.tsv](FILES.tsv).
