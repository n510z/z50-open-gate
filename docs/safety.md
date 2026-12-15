# Safety: what is allowed, what is forbidden, what is proven

[Русская версия](safety.ru.md)

Up: [README.md](../README.md)

Everything in this repository is the result of experiments on a real camera and in emulators. Before
reproducing anything, read this and [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.md) (brick rescue).

## 1. Cases where cameras died or hung

| Case | What happened | Lesson |
|---|---|---|
| **A Z5 (another project)** | a live write to the video-mode table — "protection + camera death" | **live edits of the mode table are not the normal route**; bake into an EG module |
| Our Z50 | a RAM_PD write hung the camera (recovered by battery pull) | hangs are cured by the battery, but that is not a guarantee |
| `og-rows-c` | a module with N=12 in rows 20/21 hangs at boot (caught by QEMU, never reached a camera) | every module with code edits goes through a QEMU boot test first |
| S105 | encoder 3840×2560 in a build — recording died (reference frames + buffer height) | change sizes consistently, following the memory layout |
| Early builds S116/S121/S123/S124/S130 | file never closed / recording hung / hook code bugs | do not flash; the rejected-build lists are in the project history |

## 2. Rules derived by the project

1. **The flash is never written**; the decision to write the camera's flash is still open, and until
   it is made everything stays in RAM and disappears at power-off.
2. Any mode-table changes go through a **flashed EG module** first (the proven route: builds
   S131…S144, the bitrate patch), never live.
3. A live write to the mode table is the exception: VTEST **never ran on camera**, nobody has edited
   selector code in RAM, and such a write killed a Z5. Read-only + `old` verification + page
   permission checks + a separate decision.
4. Modules with code edits — **only after a QEMU boot test** (`--trust-patch`; the emulator's stock
   loader rejects such modules). Only QEMU caught the `og-rows-c` hang; Unicorn benches did not.
5. Do not put **N=12 in rows 20/21** of `0x106459CC` (boot hang); use N=15.
6. Do not create size code 3: `recordable_time_ms` returns 3 minutes for it; reach rows 20–23 by
   renumbering in `mode_row_copy` under `OGT1`.
7. Do not push past 25–30p with the full sensor window (the 1.28–1.31 M MB/s encoder limit).
8. Never place encoder reference frames inside the image area `0x8AF00000…0xB987D000`.
9. Arm the S96 sensor table only at a record start and disarm before the stop (otherwise the resizer
   stalls).
10. Hang recovery: pull the battery for 10 s, set 1080p immediately after power-on; `c2.py restore`
    rolls back live edits.
11. SAPP: **hold the buttons BEFORE inserting the battery** — otherwise the firmware loader will not
    start.
12. "Effects" (creative modes) make clips unusable for measurements; measure in M mode.
13. Emulator: one QEMU instance at a time; machine load spoils timing. The emulator **does not prove
    hardware behaviour** — a project rule.
14. Do not enable `DISP LUT TEST` outside video mode or without logging.

## 3. The evidence matrix

| Claim | Status |
|---|---|
| Open Gate 3840×2560 @23.976/25p via live edits, no band, no bad bottom | **PROVEN on camera** |
| Width >3840 (3856, 3968) kills recording within 0.5 s | **PROVEN**; cause unknown |
| Encoder: ≥2688 rows, ≈1.28–1.31 M MB/s, bitrates 180/150 and 200/168→177 | **PROVEN** |
| NR pyramid ≤661 rows; UHS-I only | **PROVEN / PROVEN** |
| The curve hook reaches screen and file; NKC/LUT/log in LUTLAB 2.8 | **PROVEN** |
| K1/K1b boot in QEMU; og-rows-c hangs because of N=12 | **QEMU** (never on camera) |
| LUTLAB v28: FROM ZERO, HASSEY, 512 files | **stand 86/86** (Unicorn) |
| The 12-bit flag `ctx+0x964` changes job building | **Unicorn** |
| "Developed screen" tables and simulation | **calculation/simulation** |
| 30p for 3840×2560 on camera; the `mode_row_copy` renumbering | **hypothesis** |
| The N=12 hang mechanism; the 3840 width limit; the LTBLASET register | **hypothesis / not found** |
| HEVC, a 10-bit file, a 4:2:2 file | **absent / unproven** (see video-pipeline-cross-model) |

## 4. Publishing

- Stock firmwares, dumps and module images are not kept in the repository tree. The boot-tested
  K1/K1b EG modules are attached as assets of the GitHub Release
  (see [../release/README.md](../release/README.md)); everything else stays in the workspace.
- Before flashing any module — read which EG module the camera actually has (if it is an S131…S144
  build, the edits must be ported into its module, see [mode-table-patch.md](mode-table-patch.md) §5).
- Whatever you do after reading this repository — you do it at your own risk; the researchers are not
  liable for bricked cameras.
