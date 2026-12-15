# Web research: datasheets, GitHub and the Socionext site API — results of 2026-11-13

[Русская версия](WEB-RESEARCH.ru.md)

> Archival document. Original: Z:\proshivka\mv10\socionext-docs\analysis\WEB-RESEARCH-RU.md, 2026-11-13.

It complements `README-RU.md` (the analysis of the source folder of Socionext documents) and `CORES-2-OR-4-RU.md`.
The checks were done by separate sub-investigations opening every link (WebFetch/HTTP headers/real downloads).
The downloaded files are in [`mv10/socionext-docs/downloads/`](../) (22+ files) and `mv10/socionext-docs/pdf/`.

Markers: **[DOC]** — verified against live files, **[CALC]** — a conclusion, **[HYP]** — a hypothesis.

## 1. The main find: MB86S7X — a Socionext platform on exactly 2× Cortex-A7 [DOC]

LKML 2014, a Fujitsu/Socionext patch series with complete DTS files:

- The archived mail with the complete `mb86s70.dtsi` / `mb86s73.dtsi` (910 lines):
  http://lists.infradead.org/pipermail/linux-arm-kernel/2014-July/271938.html
  — saved locally: `downloads/mb86s70-dts-lkml-2014.html`
- The series cover: https://lists.infradead.org/pipermail/linux-arm-kernel/2014-July/271937.html
- The SCB-mailbox protocol (128 commands, clocks/DVFS via the Cortex-M3): https://lists.infradead.org/pipermail/linux-arm-kernel/2015-March/327595.html

Facts from the DTS:

| What | MB86S7X | EXPEED 6 (Z50) |
|---|---|---|
| Composition | **MB86S70: 2× Cortex-A7 + 2× Cortex-A15 (big.LITTLE, MCPM) + Cortex-M3; MB86S73: only 2 CPU nodes, both `arm,cortex-a7`** — verified by parsing the saved HTML | 2× Cortex-A7 + ARM926EJ-S |
| GIC | 0x2C001000 (i.e. CBAR = **0x2C000000**), full dist/CPU/vgic layout 0x2C001000/2000/4000/6000 | CBAR = **0x2C000000** — matches. Sources: [`REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) §8 [STATIC/CAM] and the emulator model (`emulator/emulator/qemu/nikon-z50-display.c:4098`, `reset-cbar 0x2c000000`, marked as camera-verified) |
| A7 clock | in the MB86S70 DTS: `clock-frequency = <800000000>` (the A15 — 1 GHz) | not defined for the Z50 (needs a measurement); Socionext reference points: A7 400–800 MHz |
| SMP boot | secondary-core trampoline in internal SRAM 0x2E000000+0x3C00 (16 KB ISRAM), controlled via MHU/CM3 | the secondary-core mailbox in boot-SRAM 0x04008FFC (0xBABEBABE), controlled via ARM926/IPCU — the same pattern |
| Power/clock control | `mcpm.c` (big.LITTLE), pm_domains, the SCB/MHU mailbox of 128 commands | per-CPU T-Kernel + IPCU — the same "CPU domains over IPC" school |
| IRQ map | SPI: MHU 68, SDHCI 196/204, Taiki 195, UART 0x3104xxxx = **GIC 352–354**, SP804 timer = **GIC 356**, PMU-A7 50 | UART = **GIC 154–159**, timers = **GIC 140–151**, PCIe 210–214 — **no match** (compared by the `tools/compare_irq_mb86s7x.py` script) |
| Peripheral range | 0x2A…–0x36… | 0x2000_0000–0x2Cxx_xxxx — the same Socionext "addressing style" [CALC] |
| UART | dw-apb 0x31040000… | console 0x2C090000 (a different address; 0x2C090000 on the MB86S7X is taken by the CCI) |
| Clock/power control | via the CM3 + MHU/SCB mailbox (SHM 0x2E000000) | on the Z50 — ARM926 + IPCU (mailboxes in shared memory) — **the same "main SoC + control over IPC" pattern** [CALC] |

Meaning: Socionext did have a **production platform on exactly 2× Cortex-A7** (MB86S73) with the very same
GIC base as the Z50. The hypothesis from [`REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) §8
("EXPEED 6 = platform blocks of the MB86S7x/M-8M line + a camera part") gets a direct
confirmation on the GIC and the core composition. The dual-core EXPEED 6 is not a cut-down but a normal
configuration of this platform.

Additional platform material:
- The CRG11 clock-controller binding: https://github.com/greearb/linux-ct-5.4/blob/master/Documentation/devicetree/bindings/clock/fujitsu,mb86s70-crg11.txt
- The MB86S73 EVB GSG (u-boot, loading at 0x80008000): https://linuxlink.timesys.com/docs/gsg/mb86s73

## 2. The EXPEED 6 codec = the MB86S27 (M-8M) ceiling — documentary [DOC]

`downloads/AD04-00104-1E_Milbeaut_MB86S27.pdf` (the official product brief, Dec 2016):

- CPU: **ARM Cortex-A5 MP 400 MHz** (I$32K + D$32K + L2 128K)
- H.264: **FHD 120 fps / 4K 30 fps, up to 6 streams**
- Sensor: SubLVDS 12lane 800 Mbps; processing 594 Mpix/s
- JPEG 600 Mpix/s; HDMI up to FHD30; USB2.0; PCIe Gen2 ×2; DDR3 16-bit ×3 channels; 1.3 W

Comparison with the Z50: H.264 4K30 + 1080p120 — **exactly the same codec ceiling** as proven from the Z50
firmware ([`REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) §3). I.e. the EXPEED 6 codec/ISP is of the M-8M generation with
the cores replaced A5→A7. This also explains the absence of HEVC: the M-8M never had it.

## 3. The full SC2000 spec + the series roadmap [DOC]

`downloads/AD04-00113-3E_Milbeaut_SC2000.pdf` (May 2017) — the fullest public SC2000 document:
28 nm; CPU **Cortex-A7 Quad 650 MHz**; H.264 4Kp30 / HEVC 4Kp30; 1.2 Gpix/s; 15×15 mm PoP;
LPDDR3; MIPI Rx 4lane 2.3G ×1ch + S-LVDS 16lane + SLVS-EC 8lane ×4ch; PCIe/USB3.0/1GbE; HDMI 2.0;
**Full HD 240 fps (slow motion)**; HDR/EIS/3DNR/LDC — hardware. Page 1 carries a "Milbeaut Series
Product Roadmap" (a diagram picture).

`downloads/SC2000_SNA-Info_ISP-FS-30139-2018.pdf` — the 2018 revision: HEVC already 4Kp60. I.e. within the
SC2000 family the HEVC capabilities "floated" even between document revisions — marketing, not a different silicon.

## 4. The vendor site API — what could be extracted [DOC]

### socionextus.com (WordPress)
- `GET https://socionextus.com/wp-json/wp/v2/media?per_page=100&page=N` — **fully open**:
  1990 media in total, 1305 records dumped, 137 PDFs among them. Inventory: `socionext-docs/tmp/media_inventory.json`.
- Via the Yoast map (`/sitemap_index.xml`) hidden post types were found: `documents` (41),
  `products` (65) and the `documenttype/documentcategories/documentkeyword` taxonomies.
- `wp-json/wp/v2/posts?search=milbeaut` — 25 press releases (including the GoPro GP1 one).
- Closed (401, a nonce required): `pods/v1/pods`, `facetwp/v1/fetch` — the backend of their "Document Search".

### www.socionext.com (global)
- The real document-search backend found: `https://www.socionext.com/cgi-bin/document/document_search.cgi`
  (parameters DOCNAME, PARTNO, DOCTYPE=D01..D24, DLANG, STYMD/EDYMD).
- A run over Milbeaut names (MB86S27, SC2000, MB86M30, SC2M50, MB91696) × 24 types — **0 results**:
  the camera chips are discontinued and scrubbed from the database. The search is useful for live products (SC17xx GDC etc.).
- `eu.socionext.com` — a sitemap of 456 URLs, "Customized Image Processors" — marketing only.

### The bottom line for Milbeaut on the vendor sites
Squeezed dry: there is no Milbeaut register/SDK documentation in the open (an NDA portal).
The maximum is 2-page AD04 briefs with spec tables + roadmaps. All of it downloaded.

## 5. Downloaded into downloads/ (from the vendor site) [DOC]

| Group | Files |
|---|---|
| SC2000/M10V | `AD04-00113-3E_Milbeaut_SC2000.pdf` (spec+roadmap), `SC2000_SNA-Info_ISP-FS-30139-2018.pdf`, `SC2002_SNA-Info_ISP-FS-30138-2018.pdf`, `M11S-Factsheet_Jul-2018.pdf`, `Socionext-Application-Catalog-2017-09.pdf` |
| MB86S27 / camera | `AD04-00104-1E_Milbeaut_MB86S27.pdf`, `AD04-00084-1E_MN2WS0230.pdf` |
| Codecs | `AD04-00099-1E_MB86M31.pdf`, `AD04-00097-3E_MB86M25.pdf`, `MB86M25_FactSheet.pdf`, `MB86M31_flyer_*.pdf` ×2, `M30-Media-Cloud-solution-Factsheet.pdf`, `NAB17_M30_*.pdf`, `NAB17_M50.pdf` (SC2M50), `NAB17_M820_EdgeServerBox.pdf` |
| Mobile Milbeaut | `socionext_flyer_M10MO_v1.1_eng.pdf` (MBG965…), `M12MO` (MB86S29/MBG967), `MH1` |
| Other | `Advantech-Socionext_Whitepaper_HW-accelerated-video-processing-UHD.pdf`, `ds-MB86R11F-12-13-rev1-00.pdf` (a duplicate), `fujitsu-find-24-1e-milbeaut-m4-mb91680.pdf` (Fujitsu FIND 2006: the architecture of the early Milbeaut M-3/M-4 on FR80, the M-1…M-4 roadmap), `mb86s70-dts-lkml-2014.html` (the complete MB86S7X DTS) |

## 6. Datasheets: the verdict per target [DOC]

| Target | A datasheet? | What exists instead |
|---|---|---|
| MB86S27 (M-8M) | **No.** | AD04-00104 (the spec, downloaded), press releases |
| MB86S73 | **No.** | **Complete DTS in LKML (peripheral addresses!)** + the Timesys GSG + the CRG11 binding |
| MB91696B | — | Not a single mention on the web, only a catalogue card from 2016 |
| MN2WS0230 / MN2WS03101 | No PDF | AD04-00084 downloaded (0230); for 03101 — a press release only |
| SC2000/M10V | **No.** | AD04-00113 + SNA-Info + factsheets (downloaded) |
| UniPhier (LD6b/LD11/LD20/LD30) | No PDF | Registers — in the mainline DTS + U-Boot/ATF; boot chain: trustedfirmware-a.readthedocs.io/en/latest/plat/socionext-uniphier.html |
| Early Milbeaut M-1…M-4 | No | Fujitsu FIND 2006 (downloaded) — block diagrams and roadmap |
| FR80 (the EXPEED 1/2/3 core) | **A full Hardware Manual!** | https://www.infineon.com/assets/row/public/documents/10/57/infineon-fr80-mb91605a-series-hardware-manual-additionaltechnicalinformation-en.pdf (Fujitsu CM71-10147-2E: CPU registers, I/D-cache, clocks, timers, ext.bus/SDRAM, I/O map). Not directly applicable to the EXPEED 6 — but it is the only real register manual of the EXPEED line |
| The EXPEED 6 die | A photo/marking **not found** | An EXPEED 7 dieshot: https://kurnal-insights.com/en/dieshot/nikon-expeed7 (TSMC N16/N12, 125 mm², 2021); EXPEED 7 video teardowns on Bilibili (BV143Yq6KEjm); a paid TechInsights report on the EXPEED 3 |

## 7. GitHub: new projects [DOC] — all verified by opening the pages, cloned (where noted)

### 7.1 Directly about the Z50 / EXPEED 6 (the most valuable block)

| Repository | What it is | Use for the Z50 | Locally |
|---|---|---|---|
| `Aristyo2006/z50-HighBitrate` | **A working, live-camera-verified H.264 bitrate patch for the Z50 C2.60** (data-only): 4K High 144→200 Mbps, 1080p60 56→108, 1080p30 28→72. The bitrate table in runtime at **0x106459CC** (0x1C-byte records, speeds at +0x14), 8 pairs edited + CRC | Direct proof: the Z50 encoder accepts ≥200 Mbps; a ready install channel — **a bare `EG163060.BIN` (31 404 090 bytes) in the SD root**, no container digest needed. The same EG-module size as our `z50-eg-stock.bin` | ✅ `mv10/sources/Aristyo2006_z50-HighBitrate` |
| `chen001-design/nikon-z50-downloads` | "Z50 Lab r10.1" — a modified-Z50-firmware builder (shutter sounds "M5" + a battery-voltage item), also generating a bare `EG163060.BIN` (31 665 490 bytes, CRC16 665B) | **A second independent confirmation** of the "bare module" channel on the Z50; a sample of adding menu items | ✅ `mv10/sources/chen001-design_nikon-z50-downloads` |
| `11ly322/z5-fw-research` | A full analysis of the **Z5 (EXPEED 6) firmware format**: header digest = SHA1(body[0x20:]+K8), the key KDF `k[i]=b+a*((i+1)*0x260+i(i+1)/2) mod 256`, XOR masks T1/T2/T3 of 256 B each (a 16 MiB period, reused across models), **the module load base 0x10020000**, a 4096-byte "hole" for stubs | The format reference of our platform: K8 cannot be recovered without ROM — so the bare-module channel is the practical path; the XOR key tables are reusable | ✅ `mv10/sources/11ly322_z5-fw-research` |
| `abaeyens/qemu-expeed` | A **Z6II emulator with two EXPEED 6 chips** on QEMU: it runs the real firmware 1.70 — live view, menus, playback, JPEG/NEF to emulated slots; DOOM as a T-Kernel task (indirect T-Kernel confirmation) | The most functional public E6 emulator — a source of device models for our QEMU machine | ✅ `mv10/sources/abaeyens_qemu-expeed` |
| `LuoStickmin/D780-QEMU` | A QEMU prototype for the D780 (EXPEED 6): `-smp 2`, CPU — 2× Cortex-A15, payload-base 0x10020000; the firmware reaches an idle spin; the author asks for SPI-flash dumps of E6/E5/E4 cameras | Another E6 model; our project could potentially supply the SPI dumps | ✅ `mv10/sources/LuoStickmin_D780-QEMU` |
| `WonderLantern/z5-qemu` | A QEMU machine for the **Nikon Z5 C1.50 — EXPEED 6**: the GUI renders, menus/keys via the original interfaces (`0x101ED678`), the occupancy field `0xC1828D48` | Directly our chip; Z5 addresses fall into Z50 ranges (0x2006xxxx) | ✅ `mv10/sources/z5-qemu` |
| `WonderLantern/nikon-fw-key-tool` | Firmware decryption: XOR tables T1/T2/T3, CRC-16 poly 0x1021, SHA1+K8; supports Z_50_0260.bin | Already used by the project | have |
| `WonderLantern/Fenestra` (+ the `RdWing/Fenestra` fork, active 2026-11-13) | A runtime of `.wlm` modules for the Z9/ZR + a porting guide (`platform_profiles.py`, hook points) | The module-porting methodology between cameras | — |
| `JKWTCN/z7ii-extensions` | A framework of native Z7II extensions: **Z72APP.BIN modules from SD**, limits of 1 MiB per module / 4 MiB image+BSS, clang/ld.lld | An architectural model of "SD modules with an SDK" for the Z50 | — |
| `WonderLantern/z63-qemu`, `z9-qemu`, `e7-bird-network`; `XinmiaoZhao/NikonFirmwarePatch` (416★); `RdWing/z63patch`; `YCX81/z8-qemu`; `n3therlands/z7-qemu` | The EXPEED 7 generation: emulators, a Z8 patch builder (open-gate N-RAW, ProRes), extraction of the "resource744" neural network from firmware | Patch-architecture methodology; the chip itself is not ours | — |

### 7.2 Milbeaut / Socionext chips

| Repository | What it is | Use | Locally |
|---|---|---|---|
| `cqkking/ricoh-gr4-4k-mod` | A **GR IV** mod (Milbeaut class): a 3072×1728 injection via an ARM hook in `LiveViewMovieSetup`, **a custom macroblock grid on the Milbeaut VPU**, a memory pool 0x00798000, a `MovieRecordTable` bitrate table (slots 5–8), H.264 Level 5.1 | **The only public source on Milbeaut H.264 VPU programming** (macroblocks, bitrate tables) — lands directly on the Z50 H.264 task | ✅ `mv10/sources/cqkking_ricoh-gr4-4k-mod` |
| `atsidaev/samsung-nx-kernel` | Linux kernel sources for the NX300/NX2000 (Milbeaut **MB86S22A**): ready ISP/VPU/GPIO/CSI drivers | A register reference of the older-generation Milbeaut peripherals | — (116 MB; will be downloaded if needed) |
| `yunhyok/pentax-k3iii-firmware-analysis` | An analysis of the **Pentax K-3 III** (a Socionext SoC): firmware rebuild, a C color-matrix function, AF, **"verified Socionext UART source"** | A fresh Socionext camera with a verified UART — a source of on-hardware logging methodology | — |
| `i-am-shodan/PHDK` | Pentax K30: the CPU identified as **Cortex-M4 @ 0xA0000000 = Fujitsu MB91696AM** — an exact hit on the missing member of the line | MB91696 is just a Fujitsu MCU-class chip (Cortex-M4), not a camera SoC; it closes the "empty" row of the lineup | — |
| `hypoxic/stubby-1.60.1` | The original stubby re-uploaded under the hypoxic account: "Stubby and SD based bootloader for GP1, SC2000 and other ARM Socionext Milbeaut DSC Processors" | Our `sources/stubby-1.60.1` is the same thing | have |
| `hypoxic/GP2-linux-4.19.124` | The extracted open-source Linux for the **GP2** (a next-generation GoPro chip) | A reference of the Socionext DSC-generation peripherals | — |
| `hhornbacher/gr3x-fw-hack` | An active Ricoh GR III(x) reverse-engineering effort (SC2000): unpacking, IPCU/shmem mocks, `docs/system.md`, a docker-run Linux side | A live example of the SC2000 architecture | ✅ `mv10/sources/gr3x-fw-hack` |
| `killsmm/m10v_qt_host_controller`, `m10v_multimedia_server` | Host programs by the same author as m10v_mono | The Linux side of the M10V stack | — |
| `armijnhemel/binaryanalysis-ng` (BANG) | A firmware unpacker, **explicit Milbeaut support** | A ready tool for automatic dump dissection | — |

### 7.3 GoPro, T-Kernel, other

- GoPro: `evilwombat/gopro-fw-tools`, `KonradIT/gopro-firmware(-archive)`, `hypoxic/hero4-session`, `hypoxic/gopro-HERO7`; gethypoxic.com articles on the SC2000a (GP1) boot/update sequence.
- T-Kernel: `jr4qpv/rtk_kernel` (T-Kernel 2.02 + T2EX on ARM — already in `sources/jr4qpv_rtk_kernel`), `HIDEYUKI-KISHIDA/tkernel2-aarch64` (a QEMU port).
- Camera RE methodology: `fujihack/fujihack` (Fuji), `Pinksert/D300-emulator-analysis` (the best public dissection of a Nikon REALOS/μITRON kernel, the FR generation), `simeonpilgrim/nikon-firmware-tools` (NKBinTool — a unpacking classic, 304★).
- UniPhier: `uniphier/uniphier-bl` — a Socionext first-stage loader (ARM64).

### 7.4 Practical conclusions

1. **The "bare EG163060.BIN in the SD root" channel on the Z50 is confirmed by two independent projects** — the
   shortest path to an executable patch: the header-digest cannot be recomputed (K8 from ROM), and the bare
   module is accepted by the camera.
2. `11ly322/z5-fw-research` — the main format reference for EXPEED 6 (masks, KDF, base 0x10020000, the "hole" for stubs).
3. On the H.264 VPU: `ricoh-gr4-4k-mod` (the Milbeaut VPU, macroblocks) + `z50-HighBitrate` (the Z50 table at 0x106459CC) + `E4_HQ_VID` (EXPEED 4 H.264 tables) — a trio of sources for our bitrate/open-gate task.
4. Three independent QEMU emulators of EXPEED 6 (ours, abaeyens/z6ii, LuoStickmin/d780, plus z5-qemu) — device models can be cross-checked.
5. `D780-QEMU` actively asks for SPI dumps/UART logs of E6/E5/E4 cameras — a dump exchange would be mutually useful.

## 8. The updated picture of the EXPEED 6 origin [HYP→CALC]

It assembles like this (all supports verified):

1. **The platform:** an MB86S7x-class Socionext — 2× Cortex-A7, GIC CBAR 0x2C000000 (matches the Z50),
   clock/power control via a separate small processor over a mailbox
   (MB86S7x: CM3+MHU; Z50: ARM926+IPCU). **BUT the IRQ map does not match** (the table above) —
   EXPEED 6 is not "MB86S7x silicon" but a custom die of the same school: the GIC base and the styles
   are borrowed, the peripheral layout is its own. The comparison with the MB86S7X DTS now has both sides
   (addresses/IRQs) and yields a negative result — also a result: Z50 peripherals must be sought
   by register writers, not by foreign DTS.
2. **The camera part:** an ISP/codec of the M-8M/MB86S27 generation — H.264 4K30/FHD120, no HEVC, a JPEG block.
3. **Customisation:** per the PG06 catalogue, the number/type of cores and the IP set are the customer's choice (Nikon).
4. Consequence: "4 cores like GoPro" is SC2000 (a different product with HEVC and an Image DSP);
   the EXPEED 6 dual-core design is built into the platform (see `CORES-2-OR-4-RU.md`).

What remains to be done to finish the identification: compare the Z50 DMA/USIO/timer register layouts
(once we find the writers in the firmware) with the MB86S7X DTS from LKML — both sides of the equation now exist.
