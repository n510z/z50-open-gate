# The GitHub scan series of 2026-12-03: sub-investigations A1–A3 — ArcaneLantern, the Sony ecosystem, the "nikon" search

[Русская версия](README.ru.md)

A series of three sub-investigations carried out on 2026-12-03 under a single methodology ([../methodology.md](../methodology.md) §1). This folder holds archival copies of the series' final reports (the Russian text is preserved as written) and their complete English versions; the consolidated digests of the series live in [../itogi/README.md](../itogi/README.md).

Markers used in the series' files: `[STATIC]` = the repository is already present in the sources mirror; ✱NEW = absent from the 2026-11-22 scan (these markers appear only in the A3 files).

## The series' documents

| Sub-investigation | Task | Report (RU) | Report (EN) | Digest |
|---|---|---|---|---|
| **A1** | dissecting the **ArcaneLantern** org (18 repos) | [a1-arcanelantern-REPORT.ru.md](a1-arcanelantern-REPORT.md) | [a1-arcanelantern-REPORT.md](a1-arcanelantern-REPORT.md) | [../itogi/arcanelantern-sony-2026-12-03.md](../itogi/arcanelantern-sony-2026-12-03.md) §1 |
| **A2** | the **Sony/Sigma/Fujifilm** ecosystem + the SoC map | [a2-sony-REPORT.ru.md](a2-sony-REPORT.md) | [a2-sony-REPORT.md](a2-sony-REPORT.md) | the same file, §2 |
| **A3** | the **"nikon"** search by updated (top-200) | [a3-nikon-search-REPORT.ru.md](a3-nikon-search-REPORT.md) | [a3-nikon-search-REPORT.md](a3-nikon-search-REPORT.md) | [../itogi/nikon-search-2026-12-03.md](../itogi/nikon-search-2026-12-03.md) |

## Files in this folder

| File | What it is and how to reproduce it |
|---|---|
| [`a1-arcanelantern-REPORT.md`](a1-arcanelantern-REPORT.md) · [RU](a1-arcanelantern-REPORT.ru.md) | the A1 final report: the 18-repo table, the 5-step patch anatomy, the quality infrastructure, the 12-idea checklist, download lists. An archival copy; the English file is a full translation |
| [`a2-sony-REPORT.md`](a2-sony-REPORT.md) · [RU](a2-sony-REPORT.ru.md) | the A2 final report: the Sony SoC map (CXD4105…CXD90057 + MB8AC102), 30+ projects, Z50 portability. An archival copy; the English file is a full translation |
| [`a3-nikon-search-REPORT.md`](a3-nikon-search-REPORT.md) · [RU](a3-nikon-search-REPORT.ru.md) | the A3 final report: the method, the top-200 summary, a detailed dissection of ~25 repos, download lists + a PULL list |
| [a3-data-top200.ru.md](a3-data-top200.md) / [.md](a3-data-top200.md) | the full table of 200 entries (owner/name, language, stars, pushed, description, NEW/[STATIC] markers). Produced by the [`build_table.py`](build_table.py) script from the raw API responses |
| [`a3-new-and-updated.txt`](a3-new-and-updated.txt) | the diff against the 2026-11-22 top-100: 141 new + 57 updated. The raw output of [`build_table.py`](build_table.py); the content was not edited |
| [`download_a1_arcanelantern.sh`](download_a1_arcanelantern.sh) / [`download_a2_sony.sh`](download_a2_sony.sh) / [`download_a3_nikon.sh`](download_a3_nikon.sh) | mirror-growth scripts following the reports' lists (9 + 24 + 22 clones + 12 pulls). The destination directory is a required first argument or the `Z50_SOURCES_DIR` environment variable; without it the script exits with an error. The query template: [../methodology.md](../methodology.md) §2 |
| [`build_table.py`](build_table.py) | rebuilds the top-200 table (`data-top200-ru.md`) and the `new-and-updated.txt` list from the raw JSON (`raw/page1.json`, `raw/page2.json`), comparing against the previous scan list. Run: `python build_table.py --base <scan-folder> --old <list.txt of 2026-11-22> --sources <mirror>` (or env `Z50_A3_BASE`, `Z50_A3_OLD_LIST`, `Z50_SOURCES_DIR`). The raw JSON is not part of the repository |
| [`mk_table.py`](mk_table.py) | a short fragment of the same table with relevance marks (`table-fragment.md`); the same arguments. It also needs the raw JSON — not included in the repository |

## The series' result in one line

The mirror grew 191 → **247** entries; the main finds: the EXPEED 6 container is fully open (nextz5-fw), SAPP rescues bricks with the "buttons BEFORE battery" rule (z5-sapp-rescue), open gate = a proven sensor crop (ZR-lab), RAW video exists on EXPEED 6 (z7ii-extensions), PTP 0x90D0 = a RAM peek into the live stock camera (d7200fw), an independent validation of our rebuild pipeline (Origami-Forever — for exactly the Z50 C2.60).

## Related documents

- The external research landscape: [../landscape-map.md](../landscape-map.md)
- The search/download methodology: [../methodology.md](../methodology.md)
- The sources mirror index: [../sources-mirror-index.md](../sources-mirror-index.md)
- Research series digests: [../itogi/README.md](../itogi/README.md)
- Repository root: [../../README.md](../../README.md)

## Provenance

- workspace: [`isledovania/2026-12-03-github-round`](../../../workspace-archive/isledovania/2026-12-03-github-round/README.md) — the series' folder in the workspace (the archival copies were taken from here; sub-folders `a1-arcanelantern/`, `a2-sony/`, [`a3-nikon-search/`](../../tools/a3-nikon-search/), 2026-12-03).
- Not copied (they remain only in the workspace): [`a1-arcanelantern/INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a1-arcanelantern/INTERIM-RU.md), [`a2-sony/INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a2-sony/INTERIM-RU.md), [`a3-nikon-search/INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a3-nikon-search/INTERIM-RU.md) — interim notes superseded by the final REPORTs; `a3-nikon-search/raw/` (`page1.json`, `page2.json`, `readmes/`) — raw API responses and saved READMEs, reproducible via the queries in [../methodology.md](../methodology.md) §1; [`a3-nikon-search/table-fragment.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a3-nikon-search/table-fragment.md) — a fragment of data-top200; `a2-sony/sources-list.txt` — a duplicate covered by [../sources-mirror-index.md](../sources-mirror-index.md).
