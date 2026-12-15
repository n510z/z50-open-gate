# Map of the local mirror `mv10` (around `sources/`)

[Русская версия](local-mirror-map.ru.md)

[`Z:\proshivka\mv10`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace) is the project's "chip/external world" working folder. This document explains what lives where, what has been copied into this repository, and what is only indexed. The source of truth is [`mv10/DEV-GUIDE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/DEV-GUIDE-RU.md) (copy: [guides/dev-guide.md](guides/dev-guide.md)).

## Top level: our guides (copied verbatim → [guides/](guides))

| File in mv10 | Copy here | About |
|---|---|---|
| [`DEV-GUIDE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/DEV-GUIDE-RU.md) | [guides/dev-guide.md](guides/dev-guide.md) | The entry point: the chip, documents, "where to go by task", open questions |
| [`GUIDE-NEW-FINDINGS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/GUIDE-NEW-FINDINGS-RU.md) | [guides/guide-new-findings.md](guides/guide-new-findings.md) | OpenVG/SMAPH-F, BT BCM43455 + iAnywhere Blue SDK, the absence of HEVC, the Level 5.1 encoder budget, why mainline Linux does not fit, tricks from other repos, the ISP LUT mechanics |
| [`REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) | [guides/report-expeed6-hardware.md](guides/report-expeed6-hardware.md) | **WHAT THE CHIP IS**: not SC2000/M10V; 2×A7+ARM926; SYSCONF and boot code against the SDK; IRQ tables of Z50/Z6/Z30/Z8 |
| [`ARM926-BT-LAB-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/ARM926-BT-LAB-RU.md) | [guides/arm926-bt-lab.md](guides/arm926-bt-lab.md) | The ARM926 Unicorn bench: executing the BT/REALOS block, the stack log, the ARM926 GIC, the BT bring-up plan |
| [`GAMEPAD-8BITDO-PRO2-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/GAMEPAD-8BITDO-PRO2-RU.md) | [guides/gamepad-8bitdo-pro2.md](guides/gamepad-8bitdo-pro2.md) | The 8BitDo Pro 2 gamepad: radio/stack in the camera, an HID host over L2CAP, the work plan |

## `mv10/docs/` — 50 topic documents (indexed, not copied)

| Group | Numbers | Topics |
|---|---|---|
| Basics | 01–05 | hardware limits, open gate (pipeline/limits/paths), LUT (4 paths), USB (limits/service channel/debugger), ARM926 (IPCU/CAM_* commands) |
| External sources | 06, 40, 47, 49 | what M10V/T-Kernel sources and related-camera mods give; Sony ZV-E10 USB repos; the Socionext ecosystem; similar SoCs as a "block dictionary" |
| Apps/firmware dev | 07, 14-LUT-APP, 11 | the NKA platform, autoload from card, the computed-module framework |
| Hardware/measurements | 08, 10, 18, 29–31 | HWPROBE/memory map, VDLAB, EX-MCU/power, the PDAF row limit, EXPEED patents, AF neural research |
| SAPP/brick | 17, 19, 20, 32 | the SAPP bootloader, brick recovery, the SAPP audit, the FW-signing service |
| Emulator | 14-LUTLAB-FIX, 15, 21 | the emulator, boot chain, preview fixes |
| Linux | 13, 16, 22, 23, 35 | the OC-Linux autoloader, Linux, findings of 11-20, ideas, the USB/LCD fix dossier |
| Open gate (later) | 24, 25, 34 | the GitHub scan of emulators/OG S161, tall-clean, the PDAF audit |
| USB experiment series | 36, 38, 39, 41–45 | R27…R44: results, traces, code-43 research |
| LUT/memory | 03, 12, 14 | tone tables, memory pools |
| Summaries | 28, 33, 37 | the 11-20 wrap-up + questions, EXMCU co-sim, the RE toolbox |
| Link | — | full paths: `Z:\proshivka\mv10\docs\NN-*-RU.md` |

## `mv10/socionext-docs/` — Socionext/Milbeaut documentation (partially copied → [../socionext-docs/](socionext-docs))

- `pdf/` — 17 PDFs: **`ru-M10V-public-register-sources-summary.pdf`** (the summary of public M-10V register information — our main document, copied), SC2000/M10V factsheets (2018/2020), MB86M30/M31 (HEVC codecs), MB86S27 (M-8M — the closest public codec relative), catalogs/press releases, Leopard Imaging M10V cameras, a **public MB86R11F datasheet**. Four small key files (≤0.4 MB) are copied.
- `downloads/` — ~24 more PDFs (the AD04 series, NAB briefs, whitepapers) — stay in mv10.
- `extracts/` — text extracts from the PDFs (~20 files, copied in full).
- `analysis/` — our write-ups: `README-RU.md`, `CORES-2-OR-4-RU.md` (2 or 4 cores in SC2000), `WEB-RESEARCH-RU.md` (copied).
- `tmp/`, `wp-*.json` — service files, skipped.

Project conclusion: **no public register specification of M10V/SC2000A exists** (NDA); the working substitutes are GPL sources of the same IP, the project's display register map, and the "block dictionary" of similar SoCs (docs/49).

## `mv10/tron-forum-extra/` — T-Kernel specifications (indexed)

PDF/extracts of TRON standards: T-Kernel 2.0 (TEF071-W003, 7 revisions), T-Kernel 3.0 (utk3_300001), T2EX/IPA documents. Our camera runs SMP T-Kernel 1.00.01 — the closest open relative. Source clones: `tron-forum_tkernel_2`, `tron-forum_t2ex`, `tron-forum_mtkernel_3`, `tron-forum_mtk3_bsp*`, `tkernel` — in `sources/`.

## `mv10/evidence/` — project evidence (tables and scripts copied → [../external-notes/](external-notes))

- Tables (17 .txt files, copied): the IRQ name tables of **Z50/Z6/Z30** and **Z8/EXPEED7** (the proof of "one die" / "HEVC only in 7"), CP15 boot disassembly, boot-sequence, ARM926 BT xrefs, IPCU command maps, OpenVG/EGL entry tables, the SDK↔Z50 identifier comparison.
- `scripts/` (18 .py scripts, copied) — reproduce all of the tables.
- `arm926-lab/` — 4 bench result JSONs (not copied; reproducible via the scripts).
- `camera/` — 35 logs from the live camera (HWBOOT/HWPROBE/SAPP-RESUME/btscan/lcdsnap etc.) — **not copied** (raw experiment logs; they belong to the z50-sapp / z50-linux repos).

## `mv10/notes/` — dissections of other projects (copied → [../external-notes/project-notes/](external-notes/project-notes))

[`pentax-k1ii-and-theta.md`](external-notes/project-notes/pentax-k1ii-and-theta.md) (SOFTUNE REALOS/ARM — the same OS as in the ARM926), [`tkernel-api-from-sources.md`](external-notes/project-notes/tkernel-api-from-sources.md) (a T-Kernel API reference from sources), [`zhaoo-m10v.md`](external-notes/project-notes/zhaoo-m10v.md) (an analysis of the GR III project: hooks, trampolines, debugging).

## `mv10/tools/` — small RE scripts (copied → [../re-toolbox/](re-toolbox))

8 scripts: dump/diff of SYSCONF-like ranges, BL-xref search, IRQ table comparison against MB86S7x, secondary-core start search, PDF extraction/identification, TRON media inventory.

## `mv10/apps/` — applications and builders (index only)

Experiment journal: `README-RU.md`; builders `build_*.py` (btscan, enctest, hidh148, hwprobe, lutlab, nes146…, vdlab); tests `test_*.py`; ready NKA files in `out/nesNNN/SNA.NKA`; app subfolders (hwprobe, lutlab, linuxapp, fwpatch, vdlab, nes146/nes, bt/hidh926.c…). **The application code goes to the [z50-apps-menu](https://github.com/n510z/z50-apps-menu) and [z50-linux](https://github.com/n510z/z50-linux) repositories** — only the pointer lives here.

## `mv10/sources/` — 247 entries (index only → [sources-mirror-index.md](sources-mirror-index.md))

~240 git clones (`--depth 1`) + historical scans (GITHUB-NIKON-2026-11-15/20-RU.md, copies in [../snapshot-2026-11/](snapshot-2026-11)) + reference fragments (dwc3, zynqmp-regs, gh-search-2026-11-20). Read-only; growth only via the scripts in [../github-round-2026-12-03/](github-round-2026-12-03).

## `mv10/tmp/` — skipped (service files).
