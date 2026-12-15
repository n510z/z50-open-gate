# External Research Landscape: Nikon/Sony Firmware Hacking (Index + Local Mirror)

[Русская версия](README.ru.md)

> **[Support the project](https://donatr.ee/zondst/)** · Development took nearly two months. Your support helps me continue researching the Nikon Z50, test new features on the camera and release updates.

Snapshot date: **2026-12-03** (GitHub scans); the local mirror [`mv10/sources`](docs/sources-mirror-index.md) holds **247 entries** (~240 git clones).

This repository is **not code — it is a map**: it indexes the world-wide camera firmware hacking scene around Nikon (and the neighboring silicon: Sony, Sigma, Fujifilm, Pentax, GoPro), explains who proved what, which folders of our local sources mirror correspond to which topic, how to re-download everything, and which external findings fed our own result repositories.

> ⚠️ **Safety first.** Everything described here comes from experiments on real hardware. Flashing modified firmware or writing to the RAM of a live camera can **brick your camera** (precedents: a Z5 killed by a live write to the video-mode table; a boot-loop from a persistent loader at ArcaneLantern). Rescue rules live in [z50-sapp](https://github.com/n510z/z50-sapp). This repository contains and will never contain Nikon firmware binaries or keys.

## What the projects report about their cameras

| # | Fact | Who proved it | Fed into our repo |
|---|---|---|---|
| 1 | **EXPEED 6 container is fully open**: XOR masks T1/T2/T3 are universal for Z5/Z6/Z7II/**Z50**/Z6II/Z8; a bare module is accepted by its single CRC16 alone, the container digest is bypassed; version is compared by file name | [11ly322/nextz5-fw](https://github.com/11ly322/nextz5-fw) (Z5, 1.50→1.52 ladder on live cameras) | [z50-firmware-re](https://github.com/n510z/z50-firmware-re) |
| 2 | **SAPP rescues bricks**: the bootloader loads an unsigned `SAPP*.BIN` from the card; on a brick you must press the "3 buttons" **BEFORE inserting the battery** | [WonderLantern/z5-sapp-rescue](https://github.com/WonderLantern/z5-sapp-rescue) (hardware-proven 02.12) | [z50-sapp](https://github.com/n510z/z50-sapp) |
| 3 | **Open gate = proven sensor crop**: on the Nikon ZR, real .R3D metadata shows a 3:2 readout envelope of 6064×4040; 16:9 is a 312-line crop applied in tables | [Anasshlaibi/nikon-zr-opengate-lab](https://github.com/Anasshlaibi/nikon-zr-opengate-lab) | [z50-open-gate](../..) |
| 4 | **RAM-only open gate on Sony**: 3840×2560@25p as the base mode, 5.7K@300Mbps I/P-only, PAL-only up to 6528×4288, HEVC via a 2-instruction switch; applicability to the Z50 needs independent testing | [ArcaneLantern](https://github.com/ArcaneLantern) (18 repos, 8+ cameras) | [z50-open-gate](../..) |
| 5 | **RAW video exists on EXPEED 6**: the Z7II records RAW12 (ZRV) with CinemaDNG export; pixel shift 4/8/16/32 via the IBIS service | [JKWTCN/z7ii-extensions](https://github.com/JKWTCN/z7ii-extensions) | idea backlog for [z50-open-gate](../..) |
| 6 | **Live peek into a stock camera without flashing**: the vendor PTP opcode 0x90D0 reads arbitrary RAM (384 MiB) over USB from a live D7200 | [papepopa/d7200fw](https://github.com/papepopa/d7200fw) | tooling candidate |
| 7 | **Independent validation of our module rebuild pipeline**: a data-only framing-grid patch **for exactly our Z50 C2.60** (grid counters at 0x106627C2–0x1066280E), module size matches our `eg1630_026000.bi` exactly | [Origami-Forever/nikon-z50-3x3-grid](https://github.com/Origami-Forever/nikon-z50-3x3-grid) | [z50-firmware-re](https://github.com/n510z/z50-firmware-re) |
| 8 | **Emulators record video and model MCUs**: zr-qemu records 6K R3D / 4K HEVC inside QEMU; z63-qemu models the body MCU (STM32F4) plus the lens bayonet; `abaeyens/qemu-expeed` models the H.264 encoder at **our** address 0x24070000 | WonderLantern, abaeyens | [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator), [z50-h264-codec](https://github.com/n510z/z50-h264-codec) |

The full topic map: [docs/landscape-map.md](docs/landscape-map.md).

## Evaluating sources

A camera-tested label reports an author’s claim. Look for the model, firmware version, conditions, files and logs. Check reproducibility and failures. Star counts cannot establish whether a test is reliable.

## Status and legend

Snapshot: 2026-12-03 (GitHub scans; the mirror holds 247 entries). Facts tagged `[CAM]` were
verified on the project's real camera; `[EXT-CAM]` — verified on hardware by the authors of other
projects (their words); `[STATIC]` is derived from firmware bytes; `[CALC]` is a calculation or a
conclusion; `[HYP]` is a hypothesis, never verified on a camera; `[DOC]` is documentary evidence.

| Tag | Meaning |
|---|---|
| `[CAM]` | confirmed on the physical camera (log lines, files, photos) |
| `[QEMU]` | executed by real firmware code in QEMU |
| `[UNI]` | executed in Unicorn / on a host stand with stub services |
| `[STATIC]` | derived from image bytes / disassembly / decompiled C — not executed |
| `[HYP]` | hypothesis, unverified |
| `[CALC]` | a calculation or a conclusion |
| `[DOC]` | documentary evidence (vendor PDFs and texts) |
| `[EXT-CAM]` | verified on hardware by the authors of another project — their words |
| `[NOTFOUND]` | not found in the available sources |
| `[TRM]` | ARM documentation (TRM) |
| `[SDK]` | vendor SDK sources or documentation |

## Repository map

| Path | Contents |
|---|---|
| [docs/landscape-map.md](docs/landscape-map.md) | **The main map**: scene topics (open gate, container/XOR, QEMU emulators, SAPP rescue, RAW video, PTP/diagnostics, Sony/Sigma analogues) → mirror folders → our repos |
| [docs/sources-mirror-index.md](docs/sources-mirror-index.md) | **Mirror index**: all 247 entries of [`mv10/sources`](docs/sources-mirror-index.md) — topic tag, why it is interesting |
| [docs/local-mirror-map.md](docs/local-mirror-map.md) | What lives in `mv10` around `sources/`: our guides, evidence, notes on other people's projects, Socionext/Milbeaut documents, T-Kernel |
| [docs/methodology.md](docs/methodology.md) | GitHub scan methodology (API limits, no gh CLI), how to grow the mirror, the SEO-fake filter, discipline |
| [docs/itogi/](docs/itogi) | Final documents of the 2026-11-25 and 2026-12-03 research series (RU — verbatim source copies, EN — translations) |
| [docs/github-round-2026-12-03/](docs/github-round-2026-12-03) | Sub-investigation reports A1/A2/A3 + download scripts `download_*.sh` + the top-200 table |
| [docs/snapshot-2026-11/](docs/snapshot-2026-11) | Historical scan snapshots: 11-15 / 11-20 / top-100 of 11-22 |
| [docs/guides/](docs/guides) | Our distilled guides (developer reference, EXPEED 6 chip report, ARM926/BT lab, gamepad): RU — verbatim copies, EN — translations/adaptations |
| [docs/external-notes/](docs/external-notes) | Our notes on external projects (Pentax/Theta, zhaoo/m10v, T-Kernel API) + small evidence tables |
| [docs/socionext-docs/](docs/socionext-docs) | Socionext/Milbeaut documentation we hold: M-10V public register-info summary, factsheets, text extracts |
| [docs/re-toolbox/](docs/re-toolbox) | Our small RE scripts (SYSCONF, xrefs, IRQ comparison) |
| [docs/research/](docs/research) | Archival research dossiers (EXPEED/Milbeaut patents, the Z30/Z50/Z6 autofocus/"neural network", the Sony ZV-E10 and the DWC3 USB block): RU — verbatim source copies, EN — full translations |
| [docs/archive/](docs/archive/README.md) | archive of the original research reports: verbatim Russian originals and full English translations (addresses, experiment logs, probes) |
| [tools/](tools/README.md) | Working scripts of the mirror downloads (the GitHub scan series of 2026-12-03), the A3 search table builders and the host stand of the expeed6 sub-investigation (2026-12-04) |

Indexed but **not copied**: the ~240 clones themselves (a read-only sources mirror), the application code in [`mv10/apps`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/apps) (goes to [z50-apps-menu](https://github.com/n510z/z50-apps-menu) and [z50-linux](https://github.com/n510z/z50-linux)), raw scan JSON.

## How to read it "by task"

| Task | Where |
|---|---|
| "What is happening in the open-gate world?" | [landscape-map](docs/landscape-map.md) `1–2 |
| "How to rebuild/flash a Z50 module?" | [landscape-map, §3](docs/landscape-map.md#3-firmware-container-and-cryptography) + [z50-firmware-re](https://github.com/n510z/z50-firmware-re) |
| "The camera is dead — now what?" | [landscape-map, §4](docs/landscape-map.md#4-sapp-the-card-path-and-brick-rescue) + [z50-sapp](https://github.com/n510z/z50-sapp) |
| "I want to emulate the camera" | [landscape-map, §5](docs/landscape-map.md#5-qemu-emulators) + [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator) |
| "Find repo X in the mirror" | [sources-mirror-index](docs/sources-mirror-index.md) |
| "How to check a repo is not fake" | [methodology, §3](docs/methodology.md#3-the-seo-fake-and-noise-filter-a-mandatory-trust-rule) |
| "Download new repos" | [methodology, §2](docs/methodology.md#2-how-to-grow-the-mirror) + `docs/github-round-2026-12-03/download_*.sh` |

## Credits

The scene we learned from: **WonderLantern** (Z30/Z5/Z7 mods, SAPP rescue, the QEMU family), **ArcaneLantern** (Sony open gate, patch methodology), **11ly322** (EXPEED 6 container), **Origami-Forever** (the first public patch for exactly the Z50), **XinmiaoZhao** (NikonFirmwarePatch, Z8), **abaeyens** (qemu-expeed, the encoder model), **ma1co** (OpenMemories/PMCA — the foundation of the Sony scene), **DavidBuchanan314** (BIONZ XR RE), **gueipul** (open gate on the Milbeaut-based Sigma fp L), **fujihack** (RTOS hooks), **RdWing**, **PIPA12344/Fenestra**, **YCX81**, **LuoStickmin**, **simeonpilgrim** and many more — see [sources-mirror-index](docs/sources-mirror-index.md).

## Related repositories

- [z50-open-gate](../..) — open gate and the video-pipeline limits
- [z50-linux](https://github.com/n510z/z50-linux) — Linux on the camera
- [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator) — the Z50 QEMU emulator
- [z50-sapp](https://github.com/n510z/z50-sapp) — card loading and brick rescue
- [z50-firmware-re](https://github.com/n510z/z50-firmware-re) — firmware container analysis and rebuild
- [z50-ghidra](https://github.com/n510z/z50-firmware-re/tree/main/z50-ghidra/) — the Ghidra infrastructure: dependencies, how everything was searched
- [z50-apps-menu](https://github.com/n510z/z50-apps-menu) — card-loaded apps
- [z50-h264-codec](https://github.com/n510z/z50-h264-codec) — the H.264 encoder model
- [z50-cpu-perf](https://github.com/n510z/z50-cpu-perf) — CPU, memory, clocks
- [z50-firmware-reconstruction](https://github.com/n510z/z50-firmware-reconstruction) — a readable C reconstruction of the EG module by verified contracts, the symbol map with evidence classes, the EG-RECON image with self-tests
- nikon-research-landscape — this repository (the scene index)

## License and rights

This repository is published under a free license, **GNU GPL v3.0 or later**
(`GPL-3.0-or-later`); the license text is the [LICENSE](LICENSE) file in the
repository root. The license covers the own materials: the documents, guides,
tables and scripts written in this repository. No files in this repository carry
license headers — they are covered by the repository license.

The mentioned third-party projects and documents keep their own licenses
(examples: AGPL-3.0 — `RdWing/z63patch`; CC BY-NC-SA — the YCX81 Fenestra port;
PolyForm NC — `FReLIT-CMOS`; the "Confidential" marking — the iAnywhere Blue SDK
headers; the Socionext/Leopard Imaging PDFs belong to the vendors). This
repository stores links, text extracts and SHA-256 sums only — no file copies.

Anyone reusing the materials must name this repository and the original
repositories and projects listed in the Credits section.

## Provenance

workspace: Z:\proshivka (sources mirror: [Source index (`sources`)](docs/sources-mirror-index.md),
247 entries, snapshot 2026-12-03).
