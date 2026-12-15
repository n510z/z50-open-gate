# live/ — live tools of the USB channel (open gate, PDAF, scouts)

[Русская версия](README.ru.md)

Up: [README.md](../README.md)

47 files (31 at the folder top level + 16 in [`analysis/`](analysis/)) — the live tools of the Z50 debug USB
channel that produced the working Open Gate recipe and the PDAF-row dossier: the `c2.py` pipeline
edit cascade on top of the S149 memory layout, the `livecore.py` transport, pipeline profiles,
read-only RAM scout scripts (pools, regions, ISP blocks), and [`analysis/`](analysis/) — clip post-processing
(the PDAF-row seam, noise, vertical registration). They work only with a camera running the debug
USB firmware (S148-USBW / S70R); **on stock firmware the transport does not come up**. The camera's
flash is never written.

Results: [docs/open-gate-recipe.md](../../docs/open-gate-recipe.md) (the live recipe —
`live_layout.py`, `c2.py`), [docs/open-gate-limits.md](../../docs/open-gate-limits.md) (the
pipeline limits, `ring_test.py`, `og_geometry.py`),
[docs/pdaf-row-limit-dossier.md](../../docs/pdaf-row-limit-dossier.md) (`pdaf_*`,
`analysis/seam*`, `pdaf_rowfix.py`), [docs/gallery-raw.md](../../docs/gallery-raw.md)
(frames by experiment), [docs/safety.md](../../docs/safety.md) (the rules).

Note: the exact duplicate `analysis/scaler_cases.py` was removed while preparing the repository —
the file lives in [tools/round2/b4a-og-unicorn/src/](../round2/b4a-og-unicorn/src) (imported by
`scaler_width_lab.py`).

## Files at the folder top level (31)

| File | What |
|---|---|
| [`livecore.py`](livecore.py) | the Z50 LIVE transport: WPD camera, word read/write, physical address aliases, measurements |
| [`live_layout.py`](live_layout.py) | the S149 memory layout without flashing (moves pool `0x1B` = 2×3984×2688×2, ring 40) — the first step of the OG recipe |
| [`c2.py`](c2.py) | the C2 cascade on top of S149: the tall geometry `c2.py b --ref1 0xF236B000 --d0a0 2 --start 26 --ch 2640 --pyr 660`; `restore` — rollback |
| [`profiles.py`](profiles.py) | cascade profiles built from the real image bytes (S144 + stock C2.60), checked before use |
| [`og_geometry.py`](og_geometry.py) | the offline geometry calculator for tall OG recipes (no camera) |
| [`z50_live.py`](z50_live.py) | the early "Z50 LIVE" variant (S148-USBW on S144): edit and measure the ISP/IMP/encoder over USB |
| [`ring_test.py`](ring_test.py) | the live test: the encoder input ring from pool `0x2D` (N = the builder immediate) |
| [`s149_check.py`](s149_check.py) | the camera check of S149-MEM, read-only except one plain take |
| [`pdaf_start.py`](pdaf_start.py) | the live test of the PDAF-row law: move the OG sensor window start and record a plain take |
| [`pdaf_range_probe.py`](pdaf_range_probe.py) | a read-only probe: where the vertical range of the PDAF-row correction comes from |
| [`pdaf_fields.py`](pdaf_fields.py) | bounded inputs for the S101/S144 PdAf structure-copy hook |
| [`pdaf_register_audit.py`](pdaf_register_audit.py) | offline decode of saved B300 snapshots; never contacts the camera |
| [`scout_alias.py`](scout_alias.py) | read-only: the writable RAM alias of the appended stub page 0x11e13xxx |
| [`scout_c2.py`](scout_c2.py) / [`scout_c2b.py`](scout_c2b.py) | read-only scouting for the c2 cascade: encoder context, IMP0/IMP1 blocks, unit 0x2020, resizer channel 2 |
| [`scout_clk.py`](scout_clk.py) | read-only: does the Z50 TOP block have an M10V-like CLKSEL/PLLCNT page at 0x2B201000? |
| [`scout_free.py`](scout_free.py) | read-only: find RAM never written since boot (0x55 fill with rare decayed bits) |
| [`scout_img.py`](scout_img.py) | read-only: which parts of the image region (pool 0x2D 30×26 MB, 0x2E, 0x26) does movie mode write |
| [`scout_mem.py`](scout_mem.py) | read-only: are pool 0x30 (0xF4575C00, 4 MiB) and movie cfg+0x08 (0xF4975C00) used during a 4K take |
| [`scout_pool.py`](scout_pool.py) | read-only: Nikon pool objects (table 0xC1D89768, 0x5C stride) for given pools |
| [`scout_pool2d.py`](scout_pool2d.py) / [`scout_pool2d_raw.py`](scout_pool2d_raw.py) | read-only: chunks of the variable pool 0x2D (allocator 0x101ABDD8) and its raw header with 31 size classes |
| [`scout_region.py`](scout_region.py) | read-only: the region manager (create 0x1019083E / delete 0x1019091E, table 0xC1F20934) |
| [`scout_sro.py`](scout_sro.py) / [`scout_sro_rec.py`](scout_sro_rec.py) | read-only: the ISP block 0x20068000..0x2006A000 in preview and during a plain take (diff vs stock) |
| [`pools_mode.py`](pools_mode.py) | the pool layout of one mode, exactly as 0x1012177A builds it (common table 0x11369B48) |
| [`pools_static.py`](pools_static.py) | the static pool table of the S144 image: 24-byte records {bytes, slot, ?, base, attr, desc} |
| [`test_c2b.py`](test_c2b.py) | the bench for cascade b: the real S144 code in Unicorn |
| [`test_live.py`](test_live.py) | the Z50 LIVE bench: the real S144 hook in Unicorn with the profile PRM1 pages |
| [`test_pdaf_fields.py`](test_pdaf_fields.py) | executes the real S144 hook and register writer; ISP pixels are not emulated |
| [`test_record_cleanup.py`](test_record_cleanup.py) | fault injection: a failed read during recording must disarm the patches before stop |

## analysis/ — clip post-processing (16)

| File | What |
|---|---|
| [`pdaf_rowfix.py`](analysis/pdaf_rowfix.py) | removes the fixed PDAF-row stripe from OG clips (post-processing, no camera) |
| [`seam.py`](analysis/seam.py) … [`seam5.py`](analysis/seam5.py) | locating the PDAF-row chroma seam: per-row discontinuity, left/right U imbalance, column profile, whole-frame signature |
| [`seamcrop.py`](analysis/seamcrop.py) | cropping the seam out of a clip |
| [`band_noise.py`](analysis/band_noise.py) | temporal luma noise per row band and bright-speck count (static scene) |
| [`noise.py`](analysis/noise.py) | row-wise Y/U/V noise in 20-row bands: does anything change near the noise-pyramid end |
| [`botcrop.py`](analysis/botcrop.py) | the bottom strip of the first frame (3×400 columns, ×3) and row means of the last rows |
| [`vreg.py`](analysis/vreg.py) | vertical registration of a stock 4K frame against an OG frame of the same scene |
| [`cmpscan.py`](analysis/cmpscan.py) | every Thumb instruction whose immediate is one of the given values (cmp/sub/mov/movw…) |
| [`dis2.py`](analysis/dis2.py) | disassembly of S148 at addr,count; marks bytes that differ from stock |
| [`impdump.py`](analysis/impdump.py) | IMP block dump (parameters in the header) |
| [`repsnap.py`](analysis/repsnap.py) | another snapshot over a list of addresses |
| [`srodiff.py`](analysis/srodiff.py) | diff of the ISP block between two saved snapshots |

## How to run

- Interpreter: Python 3 (developed on 3.12), run `python -I -B -X utf8 <script.py>`.
- pip dependencies: unicorn (the `test_*` benches), numpy, Pillow, av (analysis/), comtypes
  (transport).
- Workspace-only dependencies (not included): `build_s149` (builds S149 from a stock image;
  imported by `live_layout.py`, `s149_check.py`), `z50_ptp` and `encprobe` (transport; the
  `Z50_EMU_TOOLS` environment variable points at the emulator tools folder), `z50_enctest2`
  (`z50_live.py`); the extracted stock EG image — the `Z50_EG_STOCK` / `Z50_EG_S144` variables.
- Camera: the debug USB firmware (S148-USBW / S70R). Live edits — only per
  [docs/safety.md](../../docs/safety.md); never arm the S96 table outside a record start.
- **`USERPATH`: 4 scripts** carry hard-coded paths of the research workstation — edit the paths at
  the top: `pools_mode.py`, `pools_static.py`, [`analysis/cmpscan.py`](analysis/cmpscan.py), [`analysis/dis2.py`](analysis/dis2.py).
- **`FWREF`: 4 scripts** (the same `pools_mode.py`, `pools_static.py`, [`analysis/cmpscan.py`](analysis/cmpscan.py),
  [`analysis/dis2.py`](analysis/dis2.py)) read firmware image/module bytes; the firmware files themselves are not
  distributed.

## Honest status

Historical research scripts (2026-11-15…12-06): kept as the record of how the live OG recipe was
obtained (camera-proven, `[CAM]`) and the PDAF-row dossier assembled (`[CAM]` + `[STATIC]`); not
maintained. The `test_*` benches were executed in Unicorn (`[UNI]`). `pdaf_range_probe.py` never
ran. [`analysis/impdump.py`](analysis/impdump.py), `repsnap.py`, `srodiff.py` have no first comment in `FILES.tsv`
(short utilities, parameters in their headers).

## Provenance

- workspace: [`emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) (transport, the S149 builder, images), files dated
  2026-11-15…2026-12-06 per [FILES.tsv](FILES.tsv).
