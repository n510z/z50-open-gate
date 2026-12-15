# tron-forum-extra — the TRON/T-Kernel documents that were not in the project library

[Русская версия](tron-forum-extra-readme.ru.md)

> Archival document. Original: Z:\proshivka\mv10\tron-forum-extra\README-RU.md, 2026-11-12.


Date: 14.11.2026. It complements `firewere/third_party/tron_forum/` (300 texts + `COVERAGE-2026-11-12.md`)
and [`firewere/docs/TKERNEL2-MANUAL-RU.md`](../../../workspace-archive/firewere-docs/TKERNEL2-MANUAL-RU.md). Nothing outside `mv10` was changed.

Lying here: the missing PDFs from tron.org (`pdf/`), the text extracts (`extracts/`),
an inventory of the whole site (`../socionext-docs/downloads/tron_org_media_inventory.json`)
and a diff against the existing crawl (`../socionext-docs/downloads/tron_org_new-pdfs-vs-links-tsv.txt`).

## 1. How to download tron.org (a recipe)

tron.org is a WordPress, the REST endpoint is open without authorization:

```
GET https://www.tron.org/ja/wp-json/wp/v2/media?per_page=100&page=N
```

- In total **1648 media items** (the `X-WP-Total` header), among them **373 PDFs** — an inventory with direct links
  in `socionext-docs/downloads/tron_org_media_inventory.json` (fields: id, date, title, mime, url).
- Script: [`mv10/tools/tron_media_inventory.py`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/tools/tron_media_inventory.py). The Windows console prints UTF-8 with garbage (cp1251) —
  look at the dumps in files, not in stdout.
- The existing crawl (`links.tsv`, 300 links) caught most of the technical specs, but **251 PDFs
  are found via this endpoint and are absent from the crawl**: the meeting protocols, the introductory booklets,
  the TRONSHOW materials, **and also ~27 technical ones** (see the diff file). Downloaded from them — item 3.
- Additionally the TRON Forum has **the GitHub user `tron-forum`** (9 repos) — see item 6.

## 2. A map of the local collections (what was already where)

| Place | Contents |
|---|---|
| `firewere/third_party/tron_forum/` | `links.tsv` (300 URLs), `pdf/` (258 PDFs), `txt/`+`pdf_extra/` (300 texts), `COVERAGE-2026-11-12.md` (a full analysis: 31 KERNEL, 15 COURSE, 3 DRIVER, 23 ITRON, 18 HW, 11 OTHER, 69 ORG, 41 UID, 3 UNREADABLE). The outcome — in [`firewere/docs/TKERNEL2-MANUAL-RU.md`](../../../workspace-archive/firewere-docs/TKERNEL2-MANUAL-RU.md) |
| `firewere/third_party/tkernel_2/` | The complete T-Kernel 2.0 tree (tef_em1d). **`doc/en/`: `manual.html` (the full T-Kernel 2.0 spec in HTML), `tkernel-startup.html`, `tkernel-source.html`, `driver-source.html`, `tmonitor-source.html`, `impl-tef_em1d.txt`, the revisions Ver2.00.01–2.02.00** |
| `mv10/sources/tron-forum_mtkernel_3`, `_tkernel_2`, `_t2ex` | The sources (they were there) |
| `mv10/sources/tron-forum_mtk3_bsp`, `_mtk3_bsp2`, `_mtk3bsp2_samples`, `_mtk3_ext_sec` | **New (14.11.2026)**: the μT-Kernel 3.0 BSP collections. In `mtk3bsp2_samples` — `Device_Samples/ADC_Sample`, `Device_Samples/I2C_Sample`, camera/LCD examples on the STM32N6 and RA8D1. ⚠️ 289 MB (there are IDE/binaries there) |

## 3. The missing PDFs — downloaded here (pdf/)

| File (extracts/同名.txt) | What it is | Value for the Z50 |
|---|---|---|
| **TEF071-W003-171018_03** | **"MP T-Kernel入門"** — a lecture of Hitachi ULSI about AMP/SMP T-Kernel, 53 pp. | 🔥 The only textbook found exactly about **SMP T-Kernel** (our configuration). The digest — item 4 |
| **TEF071-W003-171018_01** | "T-Kernel入門" — a complete course, 222 pp. (7 chapters: T-Kernel/OS, synchronization, the device manager, interrupts, debugging…) | 🔥 A practical course with code examples; a complement to the spec. The digest — item 5 |
| **TEF071-W003-170909_02** | "T-Kernel 2.0入門" — the same course of a different session, 222 pp. | Almost a duplicate of 171018_01 (the same 7 chapters, the same API hits); in 170909_02 there is slightly less about the SM utilities |
| TEF071-W003-171017_02 | "μITRON入門", 136 pp. | Background: the Z50 core is a T-Kernel, but the ITRON style of tasks is helpful |
| TEF071-W003-171101_01 + _02 | "ITRON入門（中級編）" + "タスク分割のケーススタディ" — **the methodology of splitting into tasks**, 2 lectures | Methodology: how to divide one's own functionality into tasks/priorities |
| TEF071-W003-170824_01 | "組込みリアルタイムOS入門" (an introductory one, 95 pp.) | A base for a newcomer |
| utk3_300001_230309_en (+ja) | **μT-Kernel 3.0 spec v3.00.01 (2023-03)** — newer than the available 3.00.00 (191211) | For reference (μTK3 ≠ the Z50 core, but the API series is common) |
| G000-191105-u04TEF020-S004-03.00.00_en (+ja) | The specification **μT-Kernel 3.0 Ver.3.A2.03** (draft 2019-09) — the file name is misleading, it is not the T-Kernel 2.0 S004 | A duplicate-like of the utk3 spec; for reference |
| G000-171106-u05IPA028-S001-01.B3.03_en (+ja) | **TRON Safe Kernel WG Report** (317 pp.) — a project of a fault-tolerant TRON kernel (functional safety) | For reference: how the TRON school makes protection against hangs (WDT patterns) |

Deleted as duplicates/off-target: 4 identical introductory decks (170909_01, 171017_01, 171121_01, 171209_01 —
the contents are identical to 170824_01, the text size of 22.7K matches) and 2 decks of the uID seminars (180206_01/02 —
about the ucode tags, they have no relation to the camera).

## 4. The digest of "MP T-Kernel入門" (171018_03) — the SMP rules that are absent from the T-Kernel 1.x specs

A comparison with the project: the Z50 = SMP T-Kernel 1.00.01, 2 cores; the Z50 SYSCONF already contains
`TMaxDomId` (domains) and `TSmpcallIpi*` (SGI 1) — the mechanism matches the lecture.

1. **DI/EI (the prohibition of interrupts) does NOT give atomicity on SMP** — "you prohibited the interrupts on your own core,
   the second core keeps working" (slide 28). For shared data: atomics or spinlocks.
   (It agrees with [`TKERNEL2-MANUAL-RU.md`](../../../workspace-archive/firewere-docs/TKERNEL2-MANUAL-RU.md) §16.2–16.3 — here a systematic explanation appears.)
2. **The atomic functions of MP T-Kernel** (a ready list): `atomic_inc/dec/add/sub/xchg/cmpxchg/bitset/bitclr`
   — they are implemented via LL/SC (on the Cortex-A7 — `ldrex/strex`), "a few cycles, applicable everywhere".
3. **Spinlocks**: `SpinLock/SpinUnlock`, `ISpinLock(&lock,&intsts)/ISpinUnlock` (with a prohibition of interrupts
   inside); a read-write variant. The rule: **hold a spinlock as briefly as possible** — examples of bad/good
   code on slide 32; spinlocks are for drivers/the kernel, applications usually do not use them.
4. **A memory barrier** is needed if two cores communicate via memory "bypassing" the kernel
   (the Cortex-A7 does not guarantee the order of observation; in ARM terms — `dmb`).
5. **Domains and object names** — an innovation of MP T-Kernel: an object belongs to a domain; the search for an ID by
   (domain, name); the names are unique within a domain+type. In the Z50 `tk_cre_*` accepts `oname[8]` — the names
   can be used, the search by name goes through `td_*`/`tk_ref_*`.
6. **Binding to a processor (`assprc` / TA_ASSPRC)** — it can be set for tasks, the cyclic/alarm ones and
   **the interrupt handlers**. The caveats (slides 46–49): a bound task can still change its core in the RUN state;
   a priority inversion is possible; the scalability is lost. For the Z50: binding is useful to keep one's own
   task away from core 0, where the Nikon system tasks sit.
7. The AMP part of the lecture (a common space of cores, the init handler `init_hdr` with `TINI_SYNC/TINI_NOSYNC`) —
   it has no relation to the Z50 (we have a single SMP-kernet).

## 5. The digest of the "T-Kernel入門" courses (171018_01 / 170909_02) — what complements the spec

1. **The complete API list of the device manager** with the synchronous and 64-bit variants:
   `tk_opn_dev / tk_cls_dev / tk_rea_dev / tk_rea_dev_du / tk_srea_dev / tk_srea_dev_d /
   tk_wri_dev / tk_wri_dev_du / tk_swri_dev / tk_swri_dev_d / tk_def_dev` — convenient as a checklist
   when wrapping the access to the Nikon devices via their drivers.
2. **Interrupts**: `tk_def_int` / `tk_ret_int`; a figure of the flow "IRQ → the handler → tk_ret_int →
   the scheduler"; **a handler with TA_HLNG must not call tk_ret_int itself** (the call is implicit).
   It matches §6 of the manual — but here there are diagrams.
3. **The T-Kernel/SM utilities for drivers**: `CnvPhysicalAddr()` (phys→virt), `MapMemory()`,
   `UnmapMemory()` — how a T-Kernel driver maps the registers. The Z50 has its own memory map and Nikon drivers,
   but the pattern is the same: one's own mods map the MMIO through TTBR tables/sections, as in the bootloader.
4. The cyclic and alarm handlers (`tk_def_cyc/tk_sta_cyc`, `tk_cre_alm/tk_sta_alm`) —
   the periodic jobs in one's own mods (a logger, polling) should be done through them, not through an
   infinite loop with tk_dly_tsk.

## 6. GitHub tron-forum — the complete map (9 repos, 14.11.2026)

| Repo | ★ | Status | What is inside |
|---|---|---|---|
| mtkernel_3 | 296 | present | μT-Kernel 3.0 |
| tkernel_2 | 36 | present | T-Kernel 2.0 (tef_em1d) |
| t2ex | 11 | present | T2EX |
| **mtk3_bsp** | 40 | **downloaded** | A BSP collection of μTK3 (many boards) |
| **mtk3_bsp2** | 27 | **downloaded** | BSP v2 (config, driver, sysdepend) |
| **mtk3bsp2_samples** | 8 | **downloaded** | **Device_Samples: ADC, I2C + LCD/camera examples** — live skeletons of the T-Kernel device drivers |
| **mtk3_ext_sec** | 4 | **downloaded** | Secure Extension |
| mtk3_devenv | 12 | no (an IDE environment, it has no relation to the Z50 code) | An Eclipse environment |
| tron-forum.github.io | 7 | no (a site) | — |

Practice: the driver skeletons from `mtk3bsp2_samples/Device_Samples/` — the structural reference
(`drv_open/drv_read/drv_write/drv_close`, registration via `tk_def_dev`) for one's own
Z50 driver-mods; NB: they are for μTK3 (the API differs slightly), in the Z50 they will work only
in terms of the structure of the ideas.

## 7. An index: which task — which document

| A task on the Z50 | The document |
|---|---|
| Writing one's own task/synchronization | [`TKERNEL2-MANUAL-RU.md`](../../../workspace-archive/firewere-docs/TKERNEL2-MANUAL-RU.md) §5, §12.1–12.2; the examples in `TEF071-W003-171018_01` |
| Data between the two cores | §16 of the manual + **item 4 of this file** (atomics/spinlocks) |
| One's own interrupt handler | §6 of the manual; the diagrams in 171018_01 (chapters (E)) |
| One's own "driver" via tk_def_dev | §7.1 of the manual + the API list from item 5; the skeleton — `mtk3bsp2_samples/Device_Samples/I2C_Sample` |
| Splitting the functionality into tasks | `TEF071-W003-171101_02` (a case study on splitting) |
| The complete spec of the T-Kernel 2.0 core | `firewere/third_party/tkernel_2/doc/en/manual.html` + `txt/TEF020-S001-02.01.00_en.txt` |
| What changed in the μTK3 series | `utk3_300001_230309_en.txt` (v3.00.01, 2023) |

## 8. What remains outside our reach (for completeness)

- T-Engine Development Center (t-engine.org): the complete "T-Kernel 2.0 Device Driver Development Guide"
  and the other guide series — behind a registration. Their main content is partially covered by
  `txt/TEF040-S216-01.00.01_en.txt` (the standard drivers) and `WG024-W009` (PDIC) in the project library.
- IEEE 2050-2018 (the μT-Kernel 3.0 standard) — paid.
- The strictly-NDA materials of the TRON Forum (the SST series) — membership only.
