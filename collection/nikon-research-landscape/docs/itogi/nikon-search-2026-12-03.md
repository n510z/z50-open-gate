# RESULTS 2026-12-03: GitHub search "nikon" (pages 1–20 by updated) — what people invented since 11-22

[Русская версия](nikon-search-2026-12-03.ru.md)

> Archival document. Original: [`Z:\proshivka\isledovania\2026-12-03-github-round`](../../../workspace-archive/isledovania/2026-12-03-github-round/README.md) (the A3 report), 2026-12-03.

Date: 2026-12-03. Compiled by the coordinator from the final report of agent A3
([`isledovania/2026-12-03-github-round/a3-nikon-search/REPORT-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a3-nikon-search/REPORT-RU.md); artifacts: `data-top200-ru.md`
— the full top-200 table, `new-and-updated.txt` — the diff, `raw/` — JSON and READMEs, `scripts/` — reproducibility).
English copy of the round artifacts: [../github-round-2026-12-03/](../github-round-2026-12-03/README.md).

Task from the owner: walk https://github.com/search?q=nikon&type=repositories&s=updated&o=desc
pages 1–20 (~200 most recently updated repos) and figure out what people did — open gate, a better
emulator, camera overclocking, etc.

**Method**: GitHub Search API, 2 queries of 100 (`per_page=100&page=1..2` — the same order as web
pages 1–20). The "nikon" query now totals **1998 repos** (1898 on 11-20, +100 in two weeks).
Diffed against the top-100 of 11-22 (`.tmp_gh_nikon/list.txt`) + the 11-15/11-20 summaries + `ls sources`:
**141 new in the top, 57 updated**.

Markers: **[EXT-CAM]** verified by the authors on hardware (their words), **[STATIC]** our EG C2.60 statics, **[HYP]** hypothesis.

---

## 1. THE MOST IMPORTANT (top-6 by value for our Z50)

1. **A patch for exactly our camera: `Origami-Forever/nikon-z50-3x3-grid`** — a data-only replacement of the
   framing grid d8 4×4→3×3 on **Z50 C 2.60**: patches 6 counters at **0x106627C2/CE/E2/EE/0x10662802/0E** + the CRC
   of module EG163060.BIN (31,404,090 B — **the same module size as our eg1630_026000.bi** [STATIC]). Value:
   (a) independent confirmation of our entire rebuild pipeline (decode→patch→CRC→the camera accepts it);
   (b) the grid data addresses are a region adjacent to our open-gate edits; (c) their patch presentation
   template "confidence/test plan/rollback".
2. **The EXPEED 6 container is fully open: `11ly322/nextz5-fw` (Z5, [EXT-CAM])** — XOR masks T1/T2/T3 are
   **universal for Z5/Z6/Z7II/Z50/Z6II/Z8**; a bare module from the card is accepted by its single CRC16,
   **the container digest is bypassed** (a 1.50→1.51→1.52 ladder on a live camera); version is compared by the
   FILE NAME EG1650??.BIN (ours — EG1630??). Ready Z5 patches: 900 s / 24 h video limits, a
   **bitrate table (135 Mbps)**; the architecture "only hooks in the firmware, 20 functions on the card in Z5APP.BIN".
   This removes the last questions about the "signing" of our EG1630 rebuilds.
3. **SAPP = a brick rescue tool: `WonderLantern/z5-sapp-rescue` ([EXT-CAM], 12-02)** — a dead MAIN on the Z5 is restored
   without disassembly via the bootloader's card path SAPP*.BIN (recognized by the last 16 bytes,
   **no signature/encryption/CRC**). **A CRITICAL OPERATING RULE FOR US: on a brick, press the "3 buttons" BEFORE
   installing the battery** (the EX checks the buttons only during the power-up procedure; the main CPU is already
   powered and spinning in the bootloader loop). The code was withdrawn (a clean-room purge); docs + SAPP_DATA_IO
   (card↔NOR↔journals without MAIN) remain.
4. **RAW video on our silicon generation: `JKWTCN/z7ii-extensions` (updated 12-03, +13★)** — the Z7II
   (EXPEED 6, like ours) records **RAW12 ZRV + CinemaDNG export**, dual recording, segments; video shutter
   speeds up to 1 s; pixel shift 4/8/16/32 with machine IBIS calibration; bird AF; FTP; 28+ features. Meaning:
   "no N-RAW/HEVC in the Z50 firmware" [STATIC] holds for ready codecs, but **the "RAW frames to card" path on
   EXPEED 6 exists and works** [EXT-CAM] (the Z7II is dual-processor with more memory — for the Z50 it is [HYP],
   but the direction is open).
5. **Open gate = a proven sensor crop: `Anasshlaibi/nikon-zr-opengate-lab`** — proven from real ZR .R3D files:
   the readout envelope is **6064×4040 (3:2)**, 16:9 is a 312-line crop (the NCTG tag
   `[6, 6064, 4040, 6064, 3416, 0, 312]`). A Fenestra .wlm open-gate module for 6K 3:2 (6048×4032) was built.
   For the Z50: look for the same "full height + crop rows" structure in EG1630 — our 0x106459CC table is the
   same in meaning.
6. **PTP RAM peek from the live stock camera: `papepopa/d7200fw` ([EXT-CAM])** — the vendor PTP opcode **0x90D0** gives
   a read-only peek of arbitrary RAM (0x10000000–0x27FFFFFF, 384 MiB) over USB/PTP-IP without wedging, many
   sessions. Candidate #1 for our USB tooling: reading the memory of a STOCK camera (our SAPP path boots Linux).
   Also: HQ 64 Mbps, the co64 wrapper for >4 GiB clips (v2b), 9-hour recordings.

---

## 2. The SAPP direction (our native path)

| Repo | Essence | Trace for us |
|---|---|---|
| `WonderLantern/z5-sapp-rescue` [EXT-CAM] | see §1.3 | the "buttons before battery" rule — MANDATORY in our Z50 SAPP instructions; a safe NOR-writer checklist; warning: MMU-on calls to a foreign SD driver write past the buffer (0x10000000 → RAM) |
| `WonderLantern/z30-sapp` | a bare-metal SAPP.BIN for the **Z30 (our EXPEED 6 chip)**: a recovery environment with LCD bring-up from the NOR BootLoader, a menu, a NOR backup, a USB probe; Unicorn tests of the whole image without hardware; "screen = log" on hang | the architecture + a Unicorn test bench for our SAPP apps; confirmation of the card SAPP path on our own chip. Code withdrawn — we take the methodology |

## 3. Open gate / bitrate / quality (our ceiling direction)

- **ZR-opengate-lab** (§1.5): the 3:2 envelope proven by metadata; the NR3D/TICO-RAW slice format dissected
  (a 0x400-B header NRAW/NRFM/NRFH/NRTH, 0xFF20 slices); a synthetic 3:2 .R3D decodes in REDCINE-X —
  the trick "extend the frame to 3:2 and check in post software" applies to our H.264 containers too.
- **nextz5-fw**: the Z5 bitrate table directly points at where to look for the Z50 bitrate table (our rows
  20–23 already carry 180/150 — a 180→220→280 ladder by the Sony recipes of MD #1).
- **`cskx097986/nikon-d5300-firmware-patch` [EXT-CAM]**: a "Bypass RAW corrections" switch — star-eater off,
  the RAW band 600→372, neutralized color-shading rings; [`docs/pipeline.md`](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/docs/pipeline.md) — **a step-by-step dissection of
  the RAW pipeline with formulas** and how to find the same steps in other cameras. Direct methodology for
  EG1630 astro/quality work (our sedirk Z6 Modified22 is the same school).
- **`South-Bridge/z8-single-point-subject-detection`**: subject detection in Single-point AF (the engine is
  in the firmware, just not wired up) + the trick of **a hole in the factory settings block as a persistent
  store** (survives reboots without its own flash driver) — a ready way to store our config without NOR
  extension.
- **`Narrowcat/FReLIT-CMOS` [EXT-CAM]** (D5100): over the stock USB a 1.7-KB program in RAM intercepts the sensor
  bus during Live View and swaps in still-mode **14-bit** parameters + per-row regional exposure.
  For the Z50: our SAPP/USB console can potentially do the same — 14-bit data from the live pipeline.

## 4. QEMU emulators (the trend: "recording inside the emulator")

| Repo | What's new | Value for our Z50 bench |
|---|---|---|
| `WonderLantern/z63-qemu` (a new Z6III machine, 57 patches on QEMU 10.2.4) | an RTOS on 3×A53 + **Linux on the 4th core** (the camera app lives in Linux 4.14); a modeled **body MCU STM32F4** with a real frame-link (I2C buttons, the top LCD, the clock); a synthetic lens on the serial channel + wake/ready; card hot-plug; the TCG plugins z63log/z63watch/z63ftrace | a rich reference for modeling "MCU + SoC + bayonet + cards" — we also have an EX/MCU coprocessor; tracing plugins; the rule "unhandled access = stop VM + print PC", never invent values |
| `WonderLantern/zr-qemu` | the emulator actually records **4K HEVC Main10 and 6K R3D NE 59.94** (functional x264/x265 codecs, host ISP/JPEG); recording qualification: frame checks + byte identity | a template of acceptance tests for our "virtual recorder" (the abaeyens encoder model) |
| updates: `abaeyens/qemu-expeed` (12-01), `WonderLantern/z5-qemu`, `LuoStickmin_D780-QEMU` (EXPEED 6), `LuoStickmin_D850-QEMU`, `YCX81_z8-qemu` | — | a pull list (updated) |

## 5. Container/cryptography and RE methods

- **nextz5-fw** (§1.2): the EXPEED 6 KDF, the digest chain — compare with our EG1630 rebuild.
- **`aiaadikari-glitch/coolpix-p600-re`**: the same three-table XOR scheme **T1^T2^T3** on a Zoran COACH —
  the tables are bootstrapped from image padding (!) — a candidate for a universal key extraction method;
  a post-mortem of a brick = a checklist of invariants before flashing.
- **`Plena258/…-Z6-BIN-restore` [EXT-CAM]**: repairing someone else's mod by diffing against the "registry"; found
  **the exposure/Tv service table (109→119 entries)** on EXPEED 6 — a direct trace for Z50 shutter/limit edits.
- **`mouseos/nikon-coolpix-b500-research`**: hidden service channels — a debug console (`pc`, which enables
  the UVC stack!) and **`EnableTest.txt` on the SD** — factory test modes; ISO/shutter/video limits are purely
  software. Look for analogues on the Z50 (EXPEED bodies historically have them).
- **`iampaulc/open-camera-firmware`** (★34): 23 Nikon DSLR nkpack CFW-FULL + 1M+ Ghidra decompilations —
  a corpus of patterns (AE tables, menu engines); per-model companions are not cloned (legally questionable).
- **`WonderLantern/wonder-lantern-z7` [EXT-CAM]**: a seed-load "the EG161080 bootloader in MAIN + Z7APP.BIN on the
  card + a fallback to stock if the card is missing" — **the safest scheme for delivering our mods to the Z50**;
  an ABI contract loader↔card (contract_sha256).
- **`tylermcm/nikon-z7-extensions`** (the rename of our WonderLanternZ7): pixel shift 4/8/16 hardware-verified
  (IBIS ≤0.15 px), shutter sound in Silent from the card — re-cloned under the new name.

## 6. What people invented — two-week conclusions

1. **Card-loaded modules = the mainstream, and they matured into ecosystems**: Z5 (20 functions), Z7
   (seed-load with a fallback), Z7II (28+, RAW video), Z8/Fenestra (.wlm plugins), Zfc patchkit v2.0. One
   architecture everywhere: tiny hooks in MAIN, all the code on SD; remove the card — stock.
2. **The EXPEED 6 container is "legitimately" open**: a module lives by CRC16, the file name = version, the
   digest is not checked for bare modules (update ladders on live cameras). The XOR masks are universal
   (Z5…Z8, including the Z50).
3. **SAPP became a brick rescuer** + the "buttons BEFORE battery" rule.
4. **Open gate moved from "a hack" to "a proven sensor crop"** (ZR: the 3:2 envelope in the metadata).
5. **Bitrate/limits are beaten en masse**: 64M/9h (D7200), 135M (Z5), co64 >4 GiB, 900s/24h.
6. **RAW video RAW12/CinemaDNG on EXPEED 6** (Z7II).
7. **Emulators record video** (zr-qemu: 6K R3D/4K HEVC) and model MCUs/bayonets (z63-qemu).
8. **Live access to stock without flashing**: the PTP 0x90D0 RAM peek; a USB RAM injection → the 14-bit sensor bus.
9. **Pixel shift became publicly available** via the IBIS service (Z7/Z7II) — the Z50 has IBIS.
10. **The noise grew too**: SEO showcases (Querybuild, 326★ — a fake), AI generations without a camera,
    auto per-model repos. The filter: camera-tested/verified markers and negative results.

## 7. What was downloaded

- New clones (the `download_a3_nikon.sh` script): P1 — Origami-Forever z50-3x3-grid, nextz5-fw,
  z5-sapp-rescue, z30-sapp, Plena258 Z6-restore; P2 — z63-qemu, zr-qemu, zr-opengate-lab, d7200fw;
  P3 — FReLIT-CMOS, d5300-patch, coolpix-p600-re, z8-single-point, b500-research, open-camera-firmware,
  z8-negative-auto, wonder-lantern-z7, tylermcm z7-extensions, D700-trap, zfc-shutter-converter,
  coolpix-research; optional — FenchylFeng z7-qemu, nef-inject.
- Updated (pull): JKWTCN z7ii-extensions (major), NikonFirmwarePatch, wonder-lantern-z30/-z5,
  z5-qemu, abaeyens qemu-expeed, D780/D850-QEMU, zfc-patchkit, Z6ModKit, Fenestra-Z8-C311, YCX81 z8-qemu.
- In parallel, per MD #1, ArcaneLantern (9) and Sony/Sigma/Fuji (24) were downloaded — see
  [arcanelantern-sony-2026-12-03.md](arcanelantern-sony-2026-12-03.md) §3.

## 8. Next steps for the Z50 (the coordinator's recommendation)

1. **Compare SHA-256 and the pipeline**: our eg1630_026000.bi (31,404,090 B) = the Origami module (same size) —
   run their verify_candidate.py on our module; compare their grid addresses 0x10662xxx with our map.
2. **Check the universality of the nextz5-fw XOR masks on our Z50 container** and the "bare module by CRC16"
   trick (we already rebuild the module — add their KDF docs to our chain).
3. **Put the "3 buttons BEFORE battery" rule into the Z50 SAPP instructions** plus the z5-sapp-rescue NOR-writer checklist.
4. **Search EG1630 for**: a bitrate table (modeled on nextz5 135M), an exposure/Tv service table (Plena258),
   a "hole" in the settings block (South-Bridge), EnableTest-class service entries (B500), the "full height +
   crop rows" structure (the ZR NCTG tag).
5. **The PTP opcode 0x90D0** — check whether the vendor opcode exists in EG1630 (a live peek from stock =
   the perfect companion of our SAPP-Linux).
6. Emulator: take the TCG tracing plugins and the "stop the VM on unhandled access" rule from z63-qemu;
   take the recording qualification from zr-qemu.

Primary sources: [`a3-nikon-search/REPORT-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a3-nikon-search/REPORT-RU.md) (full tables, quotes, links), `data-top200-ru.md`,
`new-and-updated.txt`, `raw/readmes/` — English copies under [../github-round-2026-12-03/](../github-round-2026-12-03/README.md).
