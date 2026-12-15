# socionext-docs — Socionext/Milbeaut documentation (extracts and analyses)

[Русская версия](README.ru.md)

This folder collects what the project knows about the Socionext/Milbeaut platform — the closest public
relative of the Nikon EXPEED 6 custom chip (Nikon Z50): text extracts from official PDFs and three
analyses (the EXPEED 6 core count, the datasheet web research, the summary of the source document folder).
Full PDFs are not part of the git tree (the binary policy): below are their titles, sources and SHA-256;
copies live in the local mirror [`mv10/socionext-docs/`](./) (pdf/ and downloads/).

## Folder contents

| File/folder | What it is |
|---|---|
| [analysis/README.md](analysis/README.md) · [ru](analysis/README.md) | a summary of the source Socionext document folder: what was copied, what was not and why |
| [analysis/CORES-2-OR-4.md](analysis/CORES-2-OR-4.md) · [ru](analysis/CORES-2-OR-4.md) | "2 or 4 cores in the EXPEED 6?" — evidence from the Z50 bootloader |
| [analysis/WEB-RESEARCH.md](analysis/WEB-RESEARCH.md) · [ru](analysis/WEB-RESEARCH.md) | web research: datasheets, GitHub, the Socionext site API |
| [`extracts/`](extracts/) | text extracts of the PDFs (PyMuPDF; identification of all PDFs — [`extracts/identification-e30.txt`](extracts/identification-e30.txt)) |

## Third-party PDFs excluded from the tree (link + SHA-256 instead of the file)

| File (in the mirror `mv10/socionext-docs/pdf/`) | Title/contents | Source | SHA-256 |
|---|---|---|---|
| `LI-M10V-360-USB30-camera-datasheet-Leopard.pdf` (372 KB) | Datasheet of the Leopard Imaging LI-M10V-360 camera (USB3, the M10V platform) | leopardimaging.com, product documentation | `2ff4ea0c9a6a0538aa911c0ff91eb0b1d7a98b5e5e69faeb57bd45e9a0196dfd` |
| `MB86M30-4K60p-HEVC-H264-codec-factsheet-AD04-00110.pdf` (299 KB) | Socionext AD04-00110-1E: MB86M30 codec factsheet (4K60p HEVC/H.264) | socionext.com, product brief AD04-00110-1E | `027c9e5a0d3c08d105d7a709527aff68a2e05b901f8af2c8df405c1af18a5c88` |
| `SC2000-press-release-2017-01-05-jp-A7-quad-660MHz.pdf` (306 KB) | Socionext press release of 2017-01-05 (JP): SC2000 = ARM Cortex-A7 Quad 660 MHz | socionext.com, press release 2017-01-05 | `d31894b0ada9ea221a0036d90c434e72811f5b15243e854d0459cbe68ff92ccf` |
| `ru-M10V-public-register-sources-summary.pdf` (89 KB) | "Summary of public M10V register sources" (RU, 4 pages) — the project's own document | compiled by the project from public sources (its text version — [`extracts/ru-summary-m10v-public-info.txt`](extracts/ru-summary-m10v-public-info.txt)) | `236c7d0e8c32d6f079100ea3b563e641311a62ee2c5beb8b39a7af27ef43585b` |

The text content of all four (and of the other PDFs of the source folder) is available in [`extracts/`](extracts/) —
the files themselves are not needed in the repository tree.

## Licenses and rights

- The extracts ([`extracts/`](extracts/)) are quotes from public Socionext/Leopard Imaging documents and ACM papers,
  reproduced to the extent needed for research; the rights to the source documents belong to their owners.
- The analyses ([`analysis/`](analysis/)) are the project's own texts.

## Provenance

workspace: Z:\proshivka\mv10\socionext-docs (pdf/, downloads/, extracts/, analysis/, tmp/), 2026-11-13.
