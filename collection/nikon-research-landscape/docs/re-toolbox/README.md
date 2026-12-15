# RE-toolbox: image and document analysis scripts

[Русская версия](README.ru.md)

Small self-contained scripts that produced the facts in [../guides/](../guides) and
[../socionext-docs/](../socionext-docs). The image/file paths are given as a command-line argument
or environment variables — no hard-coded paths.

| Script | What it does | Run | Dependencies |
|---|---|---|---|
| [dump_sysconf.py](dump_sysconf.py) | reads the T-Kernel SYSCONF table from the image (0x10552080) | `python -I dump_sysconf.py <image>` (env `Z50_IMAGE`) | standard library |
| [dump_ranges.py](dump_ranges.py) | disassembles address ranges of the image | `python -I dump_ranges.py <image>` (env `Z50_IMAGE`) | `capstone` |
| [find_bl_xrefs.py](find_bl_xrefs.py) | finds all callers of `bl <addr>` | `python -I find_bl_xrefs.py <image> [addr]` (env `Z50_IMAGE`) | standard library |
| [find_secondary_core_start.py](find_secondary_core_start.py) | the secondary-core start mechanism (the 0xBABEBABE mailbox) | `python -I find_secondary_core_start.py <image>` (env `Z50_IMAGE`) | `capstone` |
| [compare_irq_mb86s7x.py](compare_irq_mb86s7x.py) | cross-checks the GIC SPI numbers of the MB86S7X DTS against the Z50 IRQ table | `python -I compare_irq_mb86s7x.py <dts.html> <irq-table.txt>` (env `Z50_DTS_HTML` / `Z50_IRQ_TABLE`) | standard library |
| [extract_pdfs.py](https://github.com/n510z/z50-firmware-re/blob/main/tools/evidence-tools/extract_pdfs.py) | text extracts of PDFs (canonical copy — in z50-firmware-re) | `python -I extract_pdfs.py` | `PyMuPDF` (fitz) |
| [identify_pdfs.py](identify_pdfs.py) | PDF identification by content | `python -I identify_pdfs.py` | `PyMuPDF` (fitz) |
| [tron_media_inventory.py](tron_media_inventory.py) | a tron.org media inventory via the WordPress API + a diff against a links list | `python -I tron_media_inventory.py [out.json] <links.tsv>` (env `Z50_TRON_OUT` / `Z50_TRON_LINKS`) | standard library + `curl` |

## Provenance

workspace: [`mv10/tools`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/tools) (copies), 2026-11.
