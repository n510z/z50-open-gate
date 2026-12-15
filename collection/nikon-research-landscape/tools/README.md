# tools/ — mirror download scripts and sub-investigation working scripts

[Русская версия](README.ru.md)

Working scripts of two series: downloading repositories into the mirror per the sub-investigation reports A1/A2/A3 of the GitHub scan series of 2026-12-03 (`download_*.sh` — reports and results in [`../docs/github-round-2026-12-03/`](../docs/github-round-2026-12-03/README.md), the download methodology in [methodology §2](../docs/methodology.md)), the table builders of the A3 search ([`a3-nikon-search/scripts/`](a3-nikon-search/scripts/)) and the host stand of the expeed6 sub-investigation of 2026-12-04 ([`research/emu-sources/e2a-expeed6/tools/`](research/emu-sources/e2a-expeed6/tools/) — replaying the Z50 driver register sequence through the port of the abaeyens `expeed6_h264.c` model; the model itself lives in the [z50-h264-codec](https://github.com/n510z/z50-h264-codec/blob/main/README.md) repository). What the downloads turned out to be worth — [sources-mirror-index](../docs/sources-mirror-index.md) and [landscape-map](../docs/landscape-map.md).

## Files

Inventory source: [`FILES.tsv`](FILES.tsv) (path | bytes | date | first comment | non-stdlib imports | flags), generated mechanically.

| File | Bytes | What it does (from its first comment) |
|---|---|---|
| [`download_a1_arcanelantern.sh`](download_a1_arcanelantern.sh) | 1 697 | downloads the ArcaneLantern repositories per report A1: priority 1 (4) + priority 2 (4) + a7s |
| [`download_a2_sony.sh`](download_a2_sony.sh) | 3 263 | downloads per report A2 (Sony/Sigma/Fujifilm): priorities A (11) → B (10) → C (3), depth=1, sequential |
| [`download_a3_nikon.sh`](download_a3_nikon.sh) | 3 864 | downloads per report A3 (the "nikon" search): P1 (5) → P2 (4) → P3 (11+2 optional) + refresh-pull of 12 existing clones |
| [`a3-nikon-search/scripts/build_table.py`](a3-nikon-search/scripts/build_table.py) | 3 935 | builds the table of new A3 search results |
| [`a3-nikon-search/scripts/mk_table.py`](a3-nikon-search/scripts/mk_table.py) | 2 050 | keyword tagging for relevance |
| [`research/emu-sources/e2a-expeed6/tools/bench_z50.c`](research/emu-sources/e2a-expeed6/tools/bench_z50.c) | 12 209 | host stand (C): replays the Z50 driver register sequence (C 2.60) through the port of the `expeed6_h264.c` model |
| [`research/emu-sources/e2a-expeed6/tools/bench_z50.py`](research/emu-sources/e2a-expeed6/tools/bench_z50.py) | 16 695 | Python version of the same stand (port of `expeed6_h264.c`) |
| [`research/emu-sources/e2a-expeed6/tools/disasm.py`](research/emu-sources/e2a-expeed6/tools/disasm.py) | 895 | parses the loop inside `104d5356` (ARM), starting a bit before the loop |
| [`research/emu-sources/e2a-expeed6/tools/disasm2.py`](research/emu-sources/e2a-expeed6/tools/disasm2.py) | 494 | disassembler variant (first comment empty) |
| [`research/emu-sources/e2a-expeed6/tools/disasm3.py`](research/emu-sources/e2a-expeed6/tools/disasm3.py) | 441 | disassembler variant (first comment empty) |
| [`research/emu-sources/e2a-expeed6/tools/hexdump.py`](research/emu-sources/e2a-expeed6/tools/hexdump.py) | 351 | dump viewer by name; first comment empty |
| [`research/emu-sources/e2a-expeed6/tools/lits.py`](research/emu-sources/e2a-expeed6/tools/lits.py) | 344 | literal viewer by name; first comment empty |
| [`research/emu-sources/e2a-expeed6/tools/parse_accessors.py`](research/emu-sources/e2a-expeed6/tools/parse_accessors.py) | 1 886 | classifies accessor wrapper functions (wrapper → kind) |
| [`research/emu-sources/e2a-expeed6/tools/show_accessors.py`](research/emu-sources/e2a-expeed6/tools/show_accessors.py) | 531 | prints the classification (by file name); first comment empty |

## How to run

- Dependencies: `capstone` (the `disasm*.py` parsers), a C compiler for [`bench_z50.c`](research/emu-sources/e2a-expeed6/tools/bench_z50.c); the rest use only the Python 3 standard library.
- 12 of the 14 scripts carry hard-coded paths of the research workstation (flag `USERPATH` in [`FILES.tsv`](FILES.tsv)): edit the paths at the top of a script before running it. The reader-facing curated versions of the same scripts in [`../docs/github-round-2026-12-03/`](../docs/github-round-2026-12-03/README.md) take the destination directory as an argument.
- 5 scripts reference firmware image/module files (flag `FWREF`): the images themselves are not and will not be part of the repository.

## Status

Historical research scripts of the 2026-12-03 series (GitHub scans and mirror downloads) and of 2026-12-04 (the expeed6 sub-investigation), kept as the record of how each result was obtained; they are not maintained.

## Provenance

workspace: [`collection`](../../README.md) (the sources mirror [Source index (`sources`)](../docs/sources-mirror-index.md) — see the "Provenance" section of the repository README; the exact workspace folders of the scripts are not recorded in [`FILES.tsv`](FILES.tsv)).
File dates per [`FILES.tsv`](FILES.tsv): 2026-12-03 — 2026-12-04.
