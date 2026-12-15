# socionext-docs — Socionext documentation (official PDFs and web sources)

[Русская версия](README.ru.md)

> Archival document. Original: Z:\proshivka\mv10\socionext-docs\analysis\README-RU.md, 2026-11-13.

Date: 2026-11-13. The folder was created inside `mv10` (nothing outside it was changed; the original
folder of documents was not edited — only read).

The task context: to understand what processor the Nikon Z50 has (EXPEED 6), what its limits are,
and whether it is "the same chip as GoPro's (SC2000/M10V), but with 4 cores". The source folder is a
collection of official documents of **Socionext** — the very developer of the Milbeaut line.

Files of this analysis:
- `CORES-2-OR-4-RU.md` — the main answer to the "2 or 4 cores" question (evidence from the Z50 bootloader).
- `pdf/` — useful PDFs copied here (renamed for clarity).
- [`extracts/`](../extracts/) — text extracts of all PDFs (made with PyMuPDF, script [`mv10/tools/extract_pdfs.py`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/tools/extract_pdfs.py);
  full identification of all 40 PDFs — [`extracts/identification-e30.txt`](../extracts/identification-e30.txt)).
- `downloads/` — what could be downloaded from the Socionext sites directly (see `WEB-RESEARCH-RU.md`).
- [`mv10/tools/`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/tools) — scripts: [`identify_pdfs.py`](../../re-toolbox/identify_pdfs.py), `extract_pdfs.py`, [`find_secondary_core_start.py`](../../re-toolbox/find_secondary_core_start.py),
  [`find_bl_xrefs.py`](../../re-toolbox/find_bl_xrefs.py), [`dump_ranges.py`](../../re-toolbox/dump_ranges.py).

## 1. Verdict on the source folder of documents

It is a dump of public documents from socionext.com / socionextus.com (factsheets, catalogues,
press releases) + 4 ACM papers + 2 graphical datasheets from Socionext Europe + 3 manuals of 8-bit
Fujitsu microcontrollers. **There is no full datasheet for the SC2000/M10V in the folder, and none exists
on the open internet** — the Milbeaut camera division provided documentation only under NDA with the SDK
(this is also confirmed by the Russian summary from the same folder, see `pdf/ru-M10V-public-register-sources-summary.pdf`).
Still, what is there is valuable: the factsheets and press releases carry exact SC2000 characteristics,
and the catalogues carry the whole Milbeaut lineup and the custom-SoC model.

17 files were copied (of ~40). What and why — the table below.

## 2. The copied files (pdf/) — what they are and why we need them

### Directly about our question (SC2000/M10V = "the GoPro chip with 4 cores")

| File | Contents | Why it is useful |
|---|---|---|
| `SC2000-press-release-2017-01-05-jp-A7-quad-660MHz.pdf` (source: socionext.com, 05.01.2017; SHA-256 `d31894b0ada9ea221a0036d90c434e72811f5b15243e854d0459cbe68ff92ccf`) | Socionext press release of 05.01.2017 (Japanese) about the SC2000 | **Officially: SC2000 = 4× Cortex-A7 @ 660 MHz.** It closes the "GoPro has 4 cores, do we?" question: 4 cores is an SC2000 trait, not our chip's. The first open core-clock figure in this chip school |
| `SC2000-M10V-SNA-Info-spec-table-2018.pdf` | SC2000 spec table (2 pages) | CPU A7-Quad 650 MHz, 28 nm, LPDDR3, 1.2 Gpix/s, H.264 4Kp30 / **HEVC 4Kp60**, 4 sensor inputs, EIS "hardware assist". Full contrast with EXPEED 6: we have 2 cores, no HEVC, one input |
| `SC2000-M10V-factsheet-Jul-2020.pdf` | SC2000 factsheet (latest revision) | Block diagram: Quad A7 + Image DSP + H.265/H.264; <2 W at 4Kp60. The reference block-composition diagram of a "full-weight" chip |
| `SC2000-M10V-factsheet-Jun-2018.pdf` | Early factsheet (GoPro era, HERO5/6) | The same + "3D motion capture"; shows the evolution of the descriptions |
| `SC2002-M11S-factsheet-Jul-2018.pdf` | SC2002 (M11S) — the M10V successor | **2× Cortex-A9**, H.265/H.264 3M@60, <1.5 W. Shows: even the "next generation" of the line is dual-core in the mid range; core count at Socionext is a product parameter |
| `Camera-Solution-Catalogue-AD04-00101-1E-2016-Milbeaut-lineup.pdf` | Milbeaut camera-solution catalogue 2016 | **The chip lineup with their ceilings: MB86S27 (M-8M) = 4K/30p H.264 — exactly the EXPEED 6 ceiling**; MB91696B = 1080p30; MN2WS03101 = 4K60 H.265; MB86S22 = 1080p60i. The EIS/Video HDR/LTM/3DNR descriptions are the same IP blocks that stick out in the GoPro RTOS (B2B/B2R/R2Y/CNR/LTM) |
| `LI-M10V-360-USB30-camera-datasheet-Leopard.pdf` (source: leopardimaging.com; SHA-256 `2ff4ea0c9a6a0538aa911c0ff91eb0b1d7a98b5e5e69faeb57bd45e9a0196dfd`), `LI-M10V-DUAL-USB30-camera-datasheet-Leopard.pdf` (same source) | Datasheets of finished M10V cameras (Leopard Imaging) | What the M10V platform actually delivers under Linux: **H.264 max 4K30** (and MJPG 4K30), a 2.3″ 12 MP sensor, USB3 UVC. The platform's practical ceiling confirmed by a finished product |

### Socionext codecs (what exists "separately from the ISP")

| File | Contents | Why it is useful |
|---|---|---|
| `MB86M30-4K60p-HEVC-H264-codec-factsheet-AD04-00110.pdf` (source: socionext.com, brief AD04-00110-1E; SHA-256 `027c9e5a0d3c08d105d7a709527aff68a2e05b901f8af2c8df405c1af18a5c88`) | A multi-format 4K60 HEVC/H.264 codec | Socionext codecs are separate slave chips with PCIe. It explains why HEVC could be cut out of EXPEED 6 as a separate IP block rather than "simplified" |
| `MB86M31-HEVC-4K60p-encoder-factsheet-AD04-00099.pdf` | A pure HEVC 4K60 encoder | Inside: **1× Cortex-A7 400 MHz** as the control CPU — another reference point on core composition |
| `SC2M50-HEVC-codec-press-release-2017-04-11-en.pdf` | SC2M50 press release | Confirms: 4:2:2 10-bit 4K60 at Socionext means separate broadcast codecs, not a camera ISP |
| `downloads/SC2M15_Flyer_20160608a.pdf` | The junior codec SC2M15: multichannel H.264 FHD, **2× Cortex-A9 @ 1 GHz**, the "IPP3" media processor | Another chip of the line: shows the media-processor generation (IPP3) and the core composition |
| `downloads/MB8AL203x.pdf` | The automotive decoder MB8AL203x: **4× Cortex-A5 + NEON**, HEVC decode + H.264 encode 1080p, POWERVR SGX531, 2 W | Another Socionext core configuration (quad A5) — confirms that core count "floats" from order to order |

### The custom-SoC model (why the EXPEED 6 looks exactly like this)

| File | Contents | Why it is useful |
|---|---|---|
| `PG06-00119-1E-Custom-SoC-ASIC-catalog-Socionext.pdf` | The "Custom SoC (ASIC)" catalogue, 44 pages | **This is the answer to "why does Nikon have its own chip"**: Socionext builds custom SoCs from ASSP assets — "cut the needed IP out of Milbeaut + customer logic". Core number/type is the customer's choice (example: 2×A15 + 2×A7). The catalogue lists the whole IP line: H.264/H.265/JPEG cores, ARM9 (!), Mali, SubLVDS/SLVS-EC, PCIe etc. — it can be used to identify blocks in the Z50. Also: an ISP subsystem of **B2B/B2R/R2Y/CNR/LTM/3DNR/HDR/LDC** blocks — the very names from the GoPro RTOS; a mention of the **MB86S73** board (network-standby check) |
| `AD00-00002-11E-Application-Catalog-2019-04.pdf` | Socionext application catalogue 2019 | The whole product line with application block diagrams (8 pages, mostly pictures — the full text extract is small) |

### A public Socionext register datasheet (an architecture sample)

| File | Contents | Why it is useful |
|---|---|---|
| `ds-MB86R11F-12-13-rev1-00-Socionext-Europe-SoC-public-datasheet.pdf` | A complete 98-page SoC datasheet from Socionext Europe (graphics/automotive) | **The only real engineering SoC datasheet of this company in the folder.** Inside: Cortex-A9 400/533 MHz + GDC MB86298 + **ARM926EJ-S** (our auxiliary core!) + a 16-channel DMAC + XDMAC 8 + HDMAC 8 — the same DMA-block families as in the Z50 IRQ table (`FASP_XDMAC`, `HDMAC`). Socionext's register/channel description style is a model for dissecting Z50 register writers |

### Source maps (where to dig next)

| File | Contents | Why it is useful |
|---|---|---|
| `wayback-index-of-socionextus-com-pdf-files.pdf` | A Wayback Machine index: all 204 PDFs ever hosted on socionextus.com | The list of documents that can still be fetched from web.archive.org; more camera AD04 docs are there (Graphics-Display-Controllers, SC1220/SC1221 SNA etc.) |
| `ru-M10V-public-register-sources-summary.pdf` (the project's own document; SHA-256 `236c7d0e8c32d6f079100ea3b563e641311a62ee2c5beb8b39a7af27ef43585b`) | A Russian summary (4 pages) from the same folder | It states honestly: a full SC2000 datasheet does not exist and will not exist openly; all low-level M10V specification lives in Linux mainline (`milbeaut-m10v.dtsi`, `platsmp.c`, `clk-milbeaut.c`, `pinctrl-milbeaut.c`, `irq-milbeaut-exiu.c`, `milbeaut-hdmac/xdmac.c`, `milbeaut_usio.c`) — already downloaded into `mv10/sources/linux-mainline-milbeaut`. It gives ready search queries for leaked UniPhier/MB86Sxx datasheets |

## 3. What was NOT copied and why (the useless part)

Completeness check: the `tmp/media_inventory.json` inventory holds 137 PDFs from the vendor site.
All Milbeaut/camera ones were downloaded (see section 5, `downloads/`); the other 111 were manually checked
against the key candidates (16 items, including both MN04 manuals and all unknown AD04s) — these are
TV demodulators (MN884433/44434/MN88473/MN8691xx), automotive graphics (SC1810, SC17xx, CGI Studio),
codec boxes (X500E, e8, M820L — finished devices, not chips), server SynQuacers, RF sensors,
SerDes papers and corporate profiles. No register material on camera chips there.

| Files | Reason |
|---|---|
| `SC2000M10V_factsheet_May-2018(.1).pdf`, `Jul-2018.pdf`, `Jul-2020 (1)/(2).pdf`, `Jun-2018-1 (1).pdf` | Duplicates of the two factsheets that were copied |
| `AD00-00002-8E.pdf` | An older revision of the application catalogue (11E exists) |
| `2.pdf`, `3.pdf`, `4.pdf`, `5.pdf` | Pages of the same Wayback index that was copied in full |
| `DS_stm32mp135a.pdf` | STM32MP135 — a completely different vendor (ST); it has an A7@1GHz, but neither registers nor the Socionext school |
| `Digital-TV-Demod-AD04-00072-1E-1.pdf`, `AD04-00063-2E.pdf` | The MN88436 TV demodulator and an HDMI→V-by-One bridge — no relation to the Z50 camera pipeline |
| `AD04-00134-3E.pdf`, `CN00010AE-SOCIONEXT.pdf`, `AD04-00149-1E.pdf` | 60/24 GHz RF sensors and an LPWA tag — not about our chip |
| `WP-I/III-ADC-DSP-*.pdf` | SerDes white papers — not about a camera SoC |
| `Socionext-CS101/201/251/302-*.pdf` | ASIC process datasheets (90/65/55/40 nm) — the SC2000 is made on 28 nm and the EXPEED 6 inherits 28/40 nm, but these docs contain no registers or blocks; pure marketing |
| `ds-SC1701BK3-BH5-*.pdf` | Automotive display TCONs — no CPU cores at all, no block overlap |
| `infineon-f2mc-8l-mb89530/580b-*.pdf` | 1990s Fujitsu/Cypress 8-bit MCUs — a dead branch, unrelated to the ARM school |
| `2744769.2744893.pdf` (HLS flow), `3240765.3240788.pdf` (AVS), `3394885.3431575.pdf` (MWVS), `3408352.3408694.pdf` (ARM virtualization) | Papers on the development methodology at Socionext/Cadence/Synopsys — useless for reverse engineering |
| `3566097.pdf` | Full ASP-DAC 2023 proceedings, 807 pages, 162 MB — 1–2 Socionext talks inside, everything else off-target |

## 4. The main facts mined from the folder (quick reference)

1. **SC2000 = 4× Cortex-A7 @ 650–660 MHz, 28 nm, H.264 4Kp30 + HEVC 4Kp60, 1.2 Gpix/s, LPDDR3.**
   Source: the 2017 press release + the SNA table. (The GoPro GP1 is an SC2000.)
2. **MB86S27 (M-8M) = 4K/30p H.264, 360° distortion correction** — the ceiling matches the EXPEED 6 ceiling,
   which strengthens the [`REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) §2 hypothesis: the EXPEED 6 ISP/codec is of the M-8M generation.
3. **The core count at Socionext is a custom-SoC parameter** (the PG06 catalogue: example 2×A15+2×A7; ARM9 in the IP line).
   A dual-core configuration is a normal order, not a "stub".
4. **No full datasheet of the camera Milbeaut chips exists anywhere** — NDA/SDK only; the low-level M10V
   specification is in Linux mainline (already downloaded). Socionext's public engineering datasheets cover only
   the graphics/automotive lines (MB86Rxx — ARM926EJ-S/A9; the MB86R11F was copied).
5. **Socionext codecs are separate chips** (MB86M30/M31, SC2M50): HEVC could have been excluded from
   EXPEED 6 at the IP-selection stage — it cannot be "added" from other firms' firmwares.

## 5. Related project documents

- [`mv10/REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) — the base EXPEED 6 chip analysis (the evidence core).
- `mv10/socionext-docs/CORES-2-OR-4-RU.md` — the new core-start analysis (this supplement).
- `mv10/socionext-docs/WEB-RESEARCH-RU.md` — the internet research results (datasheets, GitHub, site API).
- `mv10/sources/linux-mainline-milbeaut`, `mv10/sources/m10v_ca7_rtos`, `mv10/sources/m10v_mono`,
  `mv10/sources/GoPro-Research`, `mv10/sources/stubby-1.60.1` — the already available SC2000/M10V code.

## 6. New repositories cloned into mv10/sources (2026-11-13)

| Repository | What it is | Why it is in our folder |
|---|---|---|
| `mv10/sources/Aristyo2006_z50-HighBitrate` | **A working, live-camera-verified H.264 bitrate patch for the Z50 C2.60** (4K 144→200 Mbps, 1080p60 56→108); the table at **0x106459CC**, the install channel — a bare `EG163060.BIN` in the SD root | A direct working example of modifying the EXPEED 6 H.264 pipeline on our hardware; confirms the encoder ceiling of ≥200 Mbps |
| `mv10/sources/chen001-design_nikon-z50-downloads` | "Z50 Lab r10.1" — a modified-Z50-firmware builder (shutter sounds, a battery-voltage item), the same bare `EG163060.BIN` channel | A second independent example of the same channel on the Z50; a sample of adding menu items |
| `mv10/sources/11ly322_z5-fw-research` | A full analysis of the Z5 (EXPEED 6) firmware format: XOR masks T1/T2/T3, a key KDF, load base 0x10020000, a "hole" for stubs, tools decrypt/verify/mkmodule | The format reference of our platform; explains why the "bare module" is the practical path (K8 cannot be recovered without ROM) |
| `mv10/sources/abaeyens_qemu-expeed` | An emulator of the **Z6II with two EXPEED 6 chips**: real firmware 1.70 — live view, menus, JPEG/NEF | The most functional public emulator of our chip — a source of device models |
| `mv10/sources/LuoStickmin_D780-QEMU` | A D780 QEMU prototype (EXPEED 6, `-smp 2`, payload 0x10020000) | Another E6 model; the author is looking for SPI dumps of E6/E5/E4 cameras |
| `mv10/sources/z5-qemu` (WonderLantern) | A QEMU model of the **Nikon Z5 C1.50 — EXPEED 6**: the GUI renders, menus/keys via the original interfaces | The closest public emulator of our chip; Z5 addresses fall into Z50 ranges |
| `mv10/sources/cqkking_ricoh-gr4-4k-mod` | A Ricoh GR IV mod (Milbeaut): 3072×1728 injection, **a macroblock grid on the Milbeaut VPU**, bitrate tables, H.264 Level 5.1 | The only public source on Milbeaut VPU programming — directly relevant to the Z50 task |
| `mv10/sources/gr3x-fw-hack` (hhornbacher) | Ricoh GR III(x) reverse engineering — an SC2000 camera (4×A7 650 MHz): unpacking, IPCU/shmem mocks, a docker-run Linux side | A live public SC2000-architecture project; demonstrates IPCU mailboxes (the Z50 has the same IPCU) |

The full list of found repos (including not-cloned ones) — `WEB-RESEARCH-RU.md` §7.
