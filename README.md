# z50-open-gate — Open Gate 3840×2560 and Video LUTs for the Nikon Z50

[Русская версия](README.ru.md)

<!-- quick-start -->
**RU**  На Nikon Z50 режим Open Gate сохраняет кадр 3840×2560 с пропорциями 3:2. Здесь собраны результаты съёмок и инструменты для подбора цвета. [Посмотреть режимы в видео](https://youtu.be/uACvmyoeXV8?t=189).

**EN**  Open Gate captures 3840×2560 video at a 3:2 aspect ratio on the Nikon Z50. Explore camera tests and colour tools. [See the modes in action](https://youtu.be/uACvmyoeXV8?t=189).

## Проверка на ПК · Check on your PC

| Русский | English |
|---|---|
| Проверьте [геометрию кадра](tools/og-coverage/README.ru.md) по пяти замерам и обработайте LUT EMBER. Понадобятся Python 3.12 и NumPy. | Check [frame geometry](tools/og-coverage/README.md) from five recorded measurements and fit the EMBER LUT with Python 3.12 and NumPy. |
| `EMBER-PASS` означает, что совпали цветовая матрица и контрольные значения ошибок на 35 937 точках. | `EMBER-PASS` confirms the RGB matrix and reference error ranges across 35,937 samples. |

**Code → Download ZIP** · Распакуйте проект и откройте PowerShell в папке с [reproduce.py](reproduce.py). / Extract the project and open PowerShell in the folder containing [reproduce.py](reproduce.py).

```powershell
py -3.12 -m pip install numpy
py -3.12 -B reproduce.py
```

**RU**  **Сборка прошивки.** Скачайте [z50-sd-mods](https://github.com/n510z/z50-sd-mods) и откройте его папку. Для XZ нужен ваш пакет Nikon C2.60. [Подгонка LUT и экспорт NKC](docs/cube-fit.ru.md) описывают, где потребуется таблица LUTLAB.

**EN**  **Firmware.** Use [z50-sd-mods](https://github.com/n510z/z50-sd-mods) with your Nikon C2.60 package to build XZ. See [LUT fitting and NKC export](docs/cube-fit.md) for the LUTLAB table requirement.

**RU** · [Режимы Open Gate](GUIDE.ru.md) · [Сборка](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.ru.md) · [Карта и меню](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.ru.md) · [Подгонка LUT](docs/cube-fit.ru.md)

**EN** · [Open Gate modes](GUIDE.md) · [Build](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.md) · [Card and menus](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.md) · [LUT fitting](docs/cube-fit.md)

[Опыты по теме / Related tests (reports in Russian)](collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.md) · [Все 12 серий / All 12 series](collection/workspace-archive/isledovania/README.md)

<!-- /quick-start -->

[Open Gate guide](GUIDE.md) · [Firmware, apps and LUTs](https://github.com/n510z/z50-sd-mods/blob/main/YA.md) · [Download Linux](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2) · [All projects](collection/README.md)

[![Nikon Z50 in action — Open Gate, LUTs, apps and Linux](images/nikon-z50-open-gate-youtube.jpg)](https://youtu.be/uACvmyoeXV8)

**[Watch on YouTube in Russian — Nikon Z50 in action — Open Gate, LUTs, apps and Linux](https://youtu.be/uACvmyoeXV8)**

[03:09 Open Gate profiles](https://youtu.be/uACvmyoeXV8?t=189) · [04:08 Comparison with 16:9](https://youtu.be/uACvmyoeXV8?t=248) · [04:24 LUTs for video and photos](https://youtu.be/uACvmyoeXV8?t=264)

> **[Support the project](https://donatr.ee/zondst/)** · Development took nearly two months. Your support helps me continue researching the Nikon Z50, test new features on the camera and release updates.

Results of researching the **Nikon Z50** firmware (EXPEED 6, 2× Cortex-A7) in two directions:

1. **Open Gate** — 3840×2560 (3:2, square pixels) video recording on a stock camera: live RAM edits
   over USB (camera-proven) and boot-tested EG firmware modules (QEMU-tested).
2. **Video LUTs** — a tone/colour grading system for the video path: IMP table hooks, the NKC2 file
   format, the on-camera LUTLAB app, a PC-side `.cube` converter, log curves.

[CAM] The original USB experiments used C2.60. Later WV tests on a modified camera produced 663 decoded frames at 4096×2304. XR recorded 171 frames of 3216×2160 from the menu. [UNI] XZ offers OG25 and OG30. See the [measurements](GUIDE.md) and [recording history](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.md).

> ⚠️ **Safety.** Live RAM writes into a running camera and flashing modified modules can kill it.
> One such write to the video-mode table killed a Z5 (another project). Read
> [docs/safety.md](docs/safety.md) before reproducing anything. Whatever you do — you do it at your
> own risk.

## On the Nikon Z50 display

Open **SD Add-ons → OG Video Profiles**. The selected mode in the video is 3840×2560 25p. [Guide and test results](GUIDE.md).

| 25p and 30p profiles | Recording in OG 2560 25P |
| --- | --- |
| [![25p and 30p profiles](images/demo-og-menu.jpg)](https://youtu.be/uACvmyoeXV8?t=190) | [![Recording in OG 2560 25P](images/demo-og-rec.jpg)](https://youtu.be/uACvmyoeXV8?t=207) |

## Status: proven / emulator-only / hypothesis

| Status | What |
|---|---|
| **PROVEN ON CAMERA** | Open Gate 3840×2560 @ 23.976p and 25p via live USB edits; no PDAF band (`--start 26 --ch 2640`), no bottom noise (`--pyr 660`); encoder accepts ≥2688 rows; encoder limit ≈1.28–1.31 M macroblocks/s; early attempts above 3840 failed before later layout changes; UHS-I card only; bitrates 180/150 and 200/168→177 real Mbps; the curve hook `0x100e271e` reaches both screen and file; NKC curves and log curves in LUTLAB 2.8 |
| **QEMU/BENCH ONLY** | EG modules K1 (29.97p) and K1b (23.976p) — boot in QEMU, **never flashed to a camera**; the `og-rows-c` module hang caused by N=12 in rows 20/21 (caught by the emulator); LUTLAB v28 — stand 86/86, never run on a camera; the "12-bit inside" flag `ctx+0x964` — Unicorn |
| **HYPOTHESIS** | the N=12 hang mechanism; the cause of early failures above 3840; row renumbering in `mode_row_copy` as the way to reach rows 20–23; display LUT via `0x2014a000` (enable register address unknown) |

Status legend (evidence tags used in the documents):

| Tag | Meaning |
|---|---|
| `[CAM]` | confirmed on the physical camera (log lines, files, photos) |
| `[QEMU]` | executed by real firmware code in QEMU |
| `[UNI]` | executed in Unicorn / host stand with stub services |
| `[STATIC]` | derived from image bytes / disassembly / decompiled C — not executed |
| `[CALC]` | our calculation / simulation |
| `[EXT]` | claims by other projects' authors (their words, not verified here) |
| `[HYP]` | hypothesis, unverified |
| `[DOC]` | stated in the description of an external project or document |
| `[CODE]` | read in the code or files of an external project |
| `[EMU]` | model only: Unicorn / QEMU / test stand |

## Repository layout

| Path | Contents |
|---|---|
| [docs/open-gate-recipe.md](docs/open-gate-recipe.md) | the working Open Gate recipe over USB (camera-proven) |
| [docs/open-gate-limits.md](docs/open-gate-limits.md) | every measured pipeline limit + the K1…K7 candidate table |
| [docs/pdaf-row-limit-dossier.md](docs/pdaf-row-limit-dossier.md) | the dossier: where the ISP PDAF-row correction limit is set — atlas, `0x2006B300` registers, camera probes, the H2 check and its withdrawal |
| [docs/mode-table-patch.md](docs/mode-table-patch.md) | video mode table `0x106459CC`, selector, K1/K1b modules, baking rules |
| [docs/encoder-limits.md](docs/encoder-limits.md) | H.264 encoder `0x24070000`: driver, live session, size ladder, bitrate/GOP |
| [docs/lut-hooks.md](docs/lut-hooks.md) | where the video curves and colour live (IMP0, `imp_config`), NKC2 format |
| [docs/lut-from-zero.md](docs/lut-from-zero.md) | "LUT from zero": why Monochrome stays B/W and how that is fixed |
| [docs/lutlab-app.md](docs/lutlab-app.md) | the on-camera LUTLAB app: menu, versions 2.8/v28, stand, safe first run |
| [docs/cube-fit.md](docs/cube-fit.md) | the PC `.cube` → NKC2 converter and the "node count = LUT size" lesson |
| [docs/log-and-screen.md](docs/log-and-screen.md) | log curves (LOG8/10/12) and "developed screen — log file" |
| [docs/bitdepth-12bit.md](docs/bitdepth-12bit.md) | the live "12-bit inside → 8-bit to card" branch (`ctx+0x964`) |
| [docs/video-pipeline-cross-model.md](docs/video-pipeline-cross-model.md) | Z6/Z8/Z9/Zf/Z50II: 4:2:2, 10 bit, HEVC — what transfers to the Z50 |
| [docs/safety.md](docs/safety.md) | safety rules and the evidence matrix |
| [docs/gallery-raw.md](docs/gallery-raw.md) | the raw-frame gallery by experiment: ENCTEST, grid/comb, PDAF ripple, full sensor, preview and the LCD during recording |
| [docs/archive/](docs/archive/README.md) | archive of the original research reports: verbatim Russian originals and full English translations (addresses, experiment logs, probes) |
| [patches/](patches/README.md) | the K1/K1b byte diffs (`.diff.json`), builders and checksums; the module files themselves are Release assets |
| [release/](release/README.md) | the GitHub Release assets: K1/K1b module files (names, sizes, SHA-256, install), the assembler script |
| [apps/lutlab/](apps/lutlab/README.md) | LUTLAB app sources (2.8 — working, v28 — fixed) |
| [tools/](tools/README.md) | PC tools: the LUT converter, live USB edits, experimental module builders and clip analysis. Historical research scripts (the series of 2026-11…12-06); every builder patches the owner's own decoded stock module, no firmware files are in the tree |
| [tools/sessions/](tools/sessions/README.md) | 231 builders/analysers of the S13…S144 experiments (October–November 2026): `build_open_gate_sNN*` (97), `build_diag_sNN*` (25), `verify_*`, analysis labs |
| [tools/z50_usb/](tools/z50_usb/README.md) | 52 USB helpers of the live tools: the WPD/PTP transport, recording sessions, read-only register dumps, grid/band analysis, the key map |
| [tools/live/](tools/live/README.md) | 47 live tools of the USB channel: the [`c2.py`](tools/live/c2.py) cascade, the S149 layout, PDAF probes, scout scripts, [`analysis/`](tools/live/analysis/) post-processing |
| [tools/round2/](tools/round2/README.md) | 64 scripts of the 2026-12-03/04 series (b1…b7): static/Unicorn/QEMU open-gate geometry, LUT fitting, LUTLAB v28 debugging, "12-bit inside" |
| [lut/](lut/README.md) | ready NKC files for the camera (14 files, which ones to use) |
| [images/](images) | screenshots and diagrams (all embedded in the docs) |

## In short: how it works

**Open Gate (live recipe, camera-proven).** Over USB the camera is given: a sensor window starting
at row 26 (sensor edit table, the `OGT1` latch at `0xD0395EC0`), a video mode switch D0A0 7→1, then
memory-layout and pipeline edits ([`c2.py`](tools/live/c2.py)): ISP crop 2640 rows, noise-reduction pyramid 660/330,
IMP output 3984×2656, encoder 3840×2560, reference frame at `0xF236B000`:

```
live_layout.py                                   # S149 memory layout without flashing
OGT1 -> 0xD0395EC0, D0A0: 7 -> 1                 # select Open Gate over USB
c2.py b --ref1 0xF236B000 --d0a0 2 --start 26 --ch 2640 --pyr 660    # 24p
                                              (--d0a0 1 for 25p)
```

Field of view — ~99 % of the sensor height and ~99 % of its width. This is **not pixel-to-pixel**:
readout decimates 7/5 into a 4000-column buffer (3976 real columns, ~71 % of the sensor's linear
resolution). The edits live until power-off; the flash is never written.

### The result in frames

![Full-sensor frame without stripes, build S131](images/og-full-sensor-frame-s131.png)
*S131, DSC_0161 (4K30 3216×2160), a full-sensor frame: a flat wall, no stripes; per the session
measurement the column peaks are 0.03–0.05 % against 3.4–3.6 % for S128 [CAM].*

![PDAF ripple diagnostics: ×30 modulation boost](images/og-pdaf-band-x30.png)
*S125, DSC_0138, diagnostics (analysis only): the 20–40-row band with a ×30 modulation boost —
the residual ripple of period 7.14 rows shows as regular horizontal stripes [CALC].*

![ENCTEST-2 frame: colour shift and the UV plane below](images/encoder-enctest-2688-rows.jpg)
*ENCTEST-2, DSC_0224: a strong colour shift of the whole frame (orange cast); at the bottom — the
green UV plane the encoder read as luma past the frame edge [CAM].*

![ColorChecker: the ARCTIC LUT on top, the fitted model below](images/lut-arctic-colorchecker.png)
*An ARCTIC (33³) run: top — the LUT, bottom — the "curves + matrix" model [CALC].*

The full gallery of frames by experiment — [docs/gallery-raw.md](docs/gallery-raw.md).

**Video LUT.** The video path tone tables live in RAM and are loaded by `0x100e271e`
(6 tables × 103 words, 205 nodes, **linear 15-bit domain**, before NV12 8-bit packing); colour is
loaded by `0x100e279a` (CSC matrix `0x20380b00…b10`, unit 512). The LUTLAB app replaces both curves
and matrix; a LUT file is NKC2 (1272 bytes: 3 curves + a 3×3 matrix). LUTLAB uses three curves and a matrix. These tests do not establish whether the chip has a dedicated 3D LUT. See [XZ colour measurements](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.md) for the later D4P path.

## Sibling repositories

Full context lives in the collection:

- [z50-firmware-re](https://github.com/n510z/z50-firmware-re/blob/main/README.md) — firmware RE, container, CRC pipeline;
- [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator/blob/main/README.md) — the emulator, module boot tests;
- [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.md) — brick rescue;
- [z50-linux](https://github.com/n510z/z50-linux/blob/main/README.md) — Linux on the camera;
- [z50-apps-menu](https://github.com/n510z/z50-apps-menu/blob/main/README.md) — menu engine, running NKA apps from the card;
- [z50-h264-codec](https://github.com/n510z/z50-h264-codec/blob/main/README.md) — encoder protocol;
- [z50-cpu-perf](https://github.com/n510z/z50-cpu-perf/blob/main/README.md) — CPU performance;
- [z50-ghidra](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/README.md) — Ghidra: every dependency and how things were searched;
- [nikon-research-landscape](collection/nikon-research-landscape/README.md) — survey of other projects.
- [z50-firmware-reconstruction](https://github.com/n510z/z50-firmware-reconstruction/blob/main/README.md) — a readable C reconstruction of the EG module by verified contracts, the symbol map with evidence classes, the EG-RECON image with self-tests

The open-gate methodology and the "patch as data" discipline (JSON with expected bytes) grew out of
the public Sony projects **WonderLantern / ArcaneLantern** (5.7K open gate on a7IV/a7SIII/fx30) —
many thanks; our work is a port to a different platform (EXPEED 6) with its own limits.

## Credits

The Sony projects **WonderLantern / ArcaneLantern** (open-gate inspiration and the "patch as data"
discipline), the public DNG colour data (darktable/rawspeed `cameras.xml`) behind the HASSEY matrix,
and the Sharma reference pairs for the CIEDE2000 check.

## License and rights

This repository is published under a free license, **GNU GPL v3.0 or later**
(`GPL-3.0-or-later`); the license text is the [LICENSE](LICENSE) file in the
repository root. The license covers the own materials: the documentation, the
dossiers and stands, the patches and diffs, the LUT files in [`lut/`](lut/) (our own
generation: curves from our formulas and public DNG data), the screenshots and
camera frames. Files without their own SPDX header are covered by the repository
license.

- The source files that carry an `SPDX-License-Identifier: GPL-3.0-or-later` header
  (207 files) keep it (the `.c`/`.h` sources, most Python tools and stand scripts); the header
  matches the repository license.

Files that carry another license keep it and are not relicensed:

| Files | License | Origin |
| --- | --- | --- |
| [`tools/sessions/build_nor_partitions.py`](tools/sessions/build_nor_partitions.py), [`tools/sessions/fps_timing_analysis.py`](tools/sessions/fps_timing_analysis.py),
[`tools/sessions/fps_timing_cross_mode.py`](tools/sessions/fps_timing_cross_mode.py), [`tools/sessions/pack_s111_changes.py`](tools/sessions/pack_s111_changes.py),
[`tools/z50_usb/emu_camera.py`](tools/z50_usb/emu_camera.py) | GPL-2.0-or-later | own files of this repository, headers kept |

- **No stock Nikon firmware binaries are in the tree.** The boot-tested K1/K1b modules are stock
  Nikon code (stock C2.60 + 28 changed bytes); they are not committed — they ship as GitHub Release
  assets ([release/README.md](release/README.md)); © Nikon Corporation remains with Nikon.
- The pictures and frames of this research (including the frames showing a room interior)
  are published under the repository license by the maintainers' decision of 2026-12-06.

Anyone reusing the materials must name this repository and the original
repositories and projects listed in the Credits section.

## Provenance

Workspace: the research series of 2026-11…12-04 ([`emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16),
[`Z:\proshivka\isledovania\2026-12-03-round2-lut-opengate\`](collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.md)), which holds the extracted firmware
images, the emulator, the build and test scratch folders; none of it is part of the repository.
Details per document — in the "Provenance" sections at the end of each document.

## Update 2026-12-16

What was added after Dec 07 and where (in Russian): [UPDATE-2026-12-16.ru.md](UPDATE-2026-12-16.ru.md). Collection-wide summary: [../GAPS-AUDIT.md](collection/GAPS-AUDIT.md).

## Guides and document catalogue (2026-12-16)

[GUIDE.md](GUIDE.md) — how to shoot Open Gate; [DOCS-INDEX.md](DOCS-INDEX.md) — all documents by topic.
