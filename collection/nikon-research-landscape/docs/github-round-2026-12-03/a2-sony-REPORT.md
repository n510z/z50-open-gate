# A2 — REPORT: the Sony ecosystem and cross-vendor portability for the Nikon Z50 project

[Русская версия](a2-sony-REPORT.ru.md)

> Archival document. Original: [`Z:\proshivka\isledovania\2026-12-03-github-round\a2-sony`](../../../workspace-archive/isledovania/2026-12-03-github-round/a2-sony/REPORT-RU.md), 2026-12-03.

Date: 2026-12-03. Sub-investigation A2 of the GitHub scan series of 2026-12-03. Interim notes: INTERIM-RU.md.
Scope: the GitHub hacking/modding ecosystem of Sony (excluding the ArcaneLantern org — it is covered by sub-investigation A1), Sigma, Fujifilm; checking the SoC-kinship thesis; portability to the Z50 (EXPEED 6 = Socionext Milbeaut M-10V).

---

## 1. THE MAIN POINTS

1. **The original processor-kinship thesis is CONFIRMED at the source-code level.** Sony paid Fujitsu/Socionext for platform code and chips: (a) in 2009 Sony used the **Milbeaut MB8AC102 "Gaia"** (2×ARM926EJ) in the DCR-SR67/SX60 camcorders — direct relatives of our MB8AC031/M-10V; (b) in the ZV-E10 GPL kernel (`sony-zve10-gpl-2.02`, already downloaded into the source collection) the platform code `mach-cxd900x0` carries the **"FUJITSU SEMICONDUCTOR LIMITED 2011-2012 / SOCIONEXT INC. 2015"** copyrights, next to `mach-ne1`/`setup-naviengine` (NaviEngine = the Milbeaut ancestor); (c) the alpha power/boot MCU "Darwin" = the **Fujitsu MB9AF004BGL** (Cortex-M3, FM3 family); (d) the whole Sony line = Linux + a µITRON RTOS on ARM — the same "two-world" scheme as the Pentax K-3 III (Linux + T-Kernel) and our Z50.
2. **BUT modern Sonys are not binary-compatible with the Z50:** BIONZ XR (CXD90057 "Mira", a7S III/FX3/ZV-E1/a7 IV) = 4×Cortex-A35, **ARM64**, Linux 4.9 (the GPL kernel from DavidBuchanan314), eMMC AES-XTS; the Z50 = 2×Cortex-A7, ARMv7 32-bit. The closest to the Z50 is the **CXD90045 "Astra"** generation (a6400/ZV-E10/a7 III: ARMv7, 32-bit Linux) — its mechanics transfer conceptually 1:1.
3. **The Sony scene's "Manhattan project" is open: custom firmwares with rebuild and re-signing** (Erlla/sony-a7m4-custom-firmware 325★; Hearts-Ace/sony-a7r5-custom-firmware 116★) and **RAM-only open gate** (opengate-studio 22★, a6700-open-suite, Sony-Open-Gate-Lab, the ArcaneLantern/Mehanna98 forks). Plus DavidBuchanan314's RE notes (BootROM, AES-XTS eMMC keys, **no signature checks**).
4. **The most transferable tricks for the Z50:** (a) open gate as "a pair of tables" = the sensor readout window + the encoder config (Sony-Open-Gate-Lab statically mapped exactly these 3840×2560 tables on the a6700); (b) **the bitrate table is decoupled from the menu** — leogenot/A7 IV: the menu says "100M", the real rate is ~300 Mbps (5.7K 3:2) — on the Z50, likewise, patch the bitrate tables, not the menu labels; (c) **GOP restructuring** (5.7K = I/P frames only); (d) native 3:2 MP4 headers + keeping the gyro track (rtmd) for Gyroflow; (e) eMMC backup discipline (a double read + offline verification, WBI sectors) before any patch; (f) recovery via BootROM/UART fastboot (we already have SAPP — we are the farthest along in this discipline).
5. "Sony painter" as a separate project was NOT found (probably something from the PPLUT/LUT scene was meant: snowfoxyz/sony-a7m4-pplut-research, Itinerary200/a7m4-lut, sony-a7r3-research/a7r3-creative-look-lut).

---

## 2. THE SONY SoC MAP (a summary of OpenMemories-Docs hardware.rst + our findings)

| Chip | Cores | Codename | Year | Cameras | Marketing |
|---|---|---|---|---|---|
| CXD4105 | 2× ARM926EJ | Arex | 2006 | DSC-G1, HDR-SR1 | BIONZ |
| CXD4108 | 2× ARM926EJ | Prius | 2007 | DSC-T100 | BIONZ |
| **MB8AC102** | 2× ARM926EJ | **Gaia** | 2009 | DCR-SR67/SX60 camcorders | — (**this is Milbeaut!**) |
| CXD4115 | 2× ARM11 MPCore | Ortus/Elvis | 2009 | DSC-T90, HX5, **NEX-3**, SLT-A33 | BIONZ |
| CXD4120 | 3× ARM11 MPCore | Baccarat | 2009 | HDR-AX2000 | BIONZ |
| CXD4132 | 3× ARM11 MPCore | Opal/Avip | 2011 | TX100, RX100, **NEX-6**, NEX-7 | BIONZ |
| **CXD90014** | 4× Cortex-A5 | Musashi | 2013 | **a7, a6000, RX100M3, a7 II, a6500** | BIONZ X |
| **CXD90045** | 4× Cortex-A5 (ARMv7) | **Astra** | 2017 | **a9, a7 III, a6400, ZV-E10, a6600, RX100M6** | BIONZ X |
| **CXD90057** | 4× Cortex-A35 (ARM64) | **Mira** | 2020 | a7S III, FX3, ZV-E1 and on | **BIONZ XR** |

- DRAM/NAND are PoP-soldered on the SoC. The AV pipeline lives in a µITRON RTOS on the same ARM cores; the a6000 generation has a separate **DFE CXD90027GF** ("CAMERA SIGNAL PROCESS") that **owns the sensor readout** (phase AF, defects, timings, DFELINK), and a separate codec chip **CXD4236 "Beaune"** (MIPS, eSOL) — 4K exists only where it is soldered (hence "why the a6000 cannot do 4K", RafalB82).
- A7 IV (ILCE-7M4): Linux kernel **4.9.337, arm64**, the `drivers/udif/mach-cxd900xx` platform; RAM at address 0x400000000; the BootROM at 0xffff0000 (the key-scrambling table at 0xffffb800); a SPACC crypto engine; eMMC **AES-XTS**, **NO signatures** (Buchanan). The a6400 generation also has no kernel signature check (bionz-x-research E0643).

### Match with our Z50
| Property | Z50 (M-10V / SC2000A family) | Sony CXD90045 "Astra" | Sony CXD90057 "Mira" (BIONZ XR) |
|---|---|---|---|
| Cores | 2× Cortex-A7 (ARMv7 32-bit) | 4× Cortex-A5 (ARMv7 32-bit) | 4× Cortex-A35 (ARMv8 64-bit) |
| OS | Linux (our r48 via SAPP) + the Nikon RTOS | Linux 3.0.27 + µITRON | Linux 4.9 + RTOS |
| Service channel | USB console/SAPP | Senser/**Jiritsu** USB | Jiritsu (inverted backup commands on newer bodies!) |
| Signatures | Nikon firmware (keys — WonderLantern/nikon-fw-key-tool) | CRC32 manifests, no signatures (a6000 gen); a6400 — no kernel check | AES-XTS without signatures |
| Kinship | the same Socionext lineage as Sony's platform code | a Fujitsu/Socionext BSP derivative | the same vendor, a newer generation |

---

## 3. THE SONY PROJECT TABLES

### 3.1 Custom firmware with a full rebuild (the highest maturity level)
| Project | Camera / fw | What is implemented | Method |
|---|---|---|---|
| **Erlla/sony-a7m4-custom-firmware** (325★, GPLv3) | A7 IV (ILCE-7M4) fw **6.02** | Custom filters/creative looks (JSON/BIN, a bank with ΔE00 metrics), own shutter sounds (WAV), a LUT library, AI-agent installation instructions | Rebuilding the official package with **re-signing**, installed by the **stock updater from SD**; alongside fastboot tools and an **RP2040-Zero boot bridge** for rollback/repair |
| **leogenot/sony-a7m4-custom-firmware-open-gate** (19★) | the same | **Open gate 4K 3:2 (3840×2560) and 5.7K 3:2 (5760×3840) as a menu item** (MENU > Shooting > Media > Open Gate); 5.7K ≈ **300 Mbps** while the menu says "100M"; **a I/P-only GOP**; 4K 3:2 plays back in-camera, 5.7K does not | A fork of Erlla: edits of the video-mode tables + menu plumbing in the rebuilt firmware |
| **Hearts-Ace/sony-a7r5-custom-firmware** (116★) | A7R V (ILCE-7RM5) fw 4.00 → build **4.76** | FL2/FL3, filters, sounds, Fn, **aspects/crops**, **real-time waveform V2 via an ASP2 bridge with hot-switching from the native menu**, APS-C S; a race in the 3D LUT banks and the recording flicker fixed | **Adapting someone else's custom firmware (Erlla A7M4) to another body** — a body-to-body porting methodology; a rebuild of 4 components/4 partitions; signatures+CRC+RO-FS+decryption verified; a six-slot readback tool |

### 3.2 The RAM-only open-gate scene (no flash writes)
| Project | Cameras | What is implemented | Method |
|---|---|---|---|
| **jeromykovatana/opengate-studio** (22★, GPL-3.0) | FX3 7.02, a7S III 5.01, ZV-E1 2.02 (+a7C/ZV-E10 exp) | **3840×2560 3:2** at 23.98/25/29.97p; native 3:2 MP4 headers + the **rtmd gyro** for Gyroflow; experimental HDMI/bitrate/All-Intra packages; preflight binding to fw hashes | **Volatile RAM only** via `/tmp/jiritsu/` (the camera is Linux!); a 10 s battery pull = stock; 50/60/120p under 3:2 exceeds the IMX510 readout ceiling → a crash |
| **matheusbgodoi/sony-a6700-open-suite** (5★, GPL-3.0) | a6700 fw 2.00 | Open Gate 3:2 10-bit 4:2:2 XAVC HS/S/S-I + IBIS telemetry (18.76 ms Gyroflow); the Anti-Dust shutter; Cine EI; film sims; a HUD; a 4-layer read-only NAND/NVRAM backup | Zero-flash: volatile Linux **MAP_PRIVATE COW RAM** / the coprocessor's RAM; a single WinUSB stack; a catalog of "dangerous" tools (writer.elf, pilot_ap_flash.so, cpdelta.so) |
| **RebornTGW/Sony-Open-Gate-Lab** (6★) | a6700 fw 2.00 | **A static map of the "sensor + encoder tables" at 3840×2560**; 61 vendor PTP opcodes 0x92xx; multi-exposure; **a negative result**: on fw 2.00 all three write paths are closed (CAMSETxx.DAT, the PTP 0xD211 ignore, StartSenser→STALL) | A read-only PTP/SDIO probe + RAM research; documentation of "what does not work" — saves everyone time |
| soralis0912/sony-a7cii-open-gate-test (2★) | A7C II fw 2.01 | A WIP kit (the design format, an offline checker, fw probes) | — (the author is the same as the author of soralis0912_MB8AC031-CFW) |
| Mehanna98/Project-Wildcard-a6700 | a6700 | A RAM-only open-gate fork (mentioned by a6700-open-suite) | — |
| eddysangalli/a7s-ii-OpenGate-Tests | a7S II fw 3.01 | Failure/uncertainty — the old BIONZ X generation | offline RE |
| (adjacent) lostfoundead/arcane-lantern-bridge, xanderlzy/fx30-open-gate-mac | — | Mac wrappers over the ArcaneLantern kits | outside the scope of this review (see sub-investigation A1) |

### 3.3 RE/rescue/emulation
| Project | Target | What was done |
|---|---|---|
| **DavidBuchanan314/ILCE-7M4-RE** (112★) | A7 IV | The secret BootROM **serial boot mode** (bits in the RX line of the accessory connector after a reset); a bare-metal **fastboot payload** (RP2040) for eMMC dump/write; **AES-XTS without signatures, all keys published**; a memory map (serials 0xf1000000+, SPACC, eSRAM, BootROM) |
| **DavidBuchanan314/Sony-ILCE-7M4-Linux** | A7 IV | The **BIONZ XR GPL kernel** (4.9.337 arm64) + `elpspacc` — a sample driver base for comparison with the M-10V |
| ivica00/bionz-x-research (185★; the source collection holds both a fork and the original) | a6400 2.00, 13 bodies | A QEMU+Unicorn platform; **Mod Loader v2** (a 7th "Mods" tab in the native menu, the SMOD format); mods: MenuTouchFull (touch on the whole menu), **Arrivederci** (the ARRI LogC3 tone curve in EC record 31 + a matrix), **opengate_5400_test**, **rcraw_enable_test** (raw over USB), usb_streaming_test; ZV-E10 — a direct RAM injection into `im.elf` via the Senser terminal |
| cokeenet/zve10-qemu (in the source collection) | ZV-E10 (CXD90045) | BootROM UART→fastboot→eMMC r/w (a real brick rescued by a one-byte ld.so.preload edit); a QEMU with the stock fw; a menu port ZV-1M2 "ASTRA" Gen5 → ZV-E10 Gen4 |
| dino2048/zv-e10-toolkit + ZV-E10-5GHz-WiFi-Unlock (in the source collection) | ZV-E10 2.02/2.03 | **The 5 GHz Wi-Fi unlock = 1 byte in `CautionConfig.so` (0xD778E4: 20→1B) + 3 backup properties**; the toolkit: a service terminal, eMMC/BootROM dumps, fastboot rescue |
| XiaoQAQ10086/ZV-E10-Firmware-Research (in the source collection) | ZV-E10 | A gate-protected installer (a state machine, a double backup, WBI invalidation); a shutter-sound test (negative: the sounds are not in `avsystemsound`) |
| jaluma/zv-e10ii-language-unlock (in the source collection) | ZV-E10 II | **BACKUP_WRITE vs BACKUP_PDT_WRITE are inverted** relative to the a7 IV; removing the per-property protection bit (attr&~1); 1/35→19/35 languages |
| nolan2628/Sony-ZVE-10-Camtool + ZVE10-Astra-Public (in the source collection) | ZV-E10 | cam.py with 40+ subcommands; the Jiritsu transport (auth+packets); payload builders; porting the **menu UI Gen5 ASTRA → Gen4** with a QEMU chain |
| qn06142/zv-e10-re (in the source collection) | ZV-E10 | The goal: **native Bayer RAW over USB**; VGA color bars via a custom USB transport; a fork of Sony-PMCA-RE |
| Jimmy6Smiles_--_Sony-Alpha-Research (in the source collection) | **α1 II (ILCE-1M2) fw 4.00** | A native-code chain: MSC → service authentication → **Jiritsu fixed-slot library exec** → ld.so.preload persistence → SD extensions → the native menu |
| PrintStructor/sony-cxd90014-swd-recovery | a7R II (CXD90014) | Non-destructive **SWD** debug/boot-loop recovery |
| BI2QFA/a6300_updater_emu | a6300 (CXD90014) | The camera's updater firmware in QEMU on Windows |
| knowXD/nex7-firmware-research | NEX-7 (CXD4132) | RE notes of the old generation |
| Lost-week-1025/CXD90057-CST | CXD90057 (BIONZ XR) | An analysis of the fw container/encryption/integrity + an offline verifier |
| Rem021/sony-fx3-fx6-lab; chocotan/fx30-qemu; chocotan/a7m4-qemu; 16480000/sony-a7iv-qemu; OlliV/fx30_fw; Lincan19540/fx30-firmware-research; t2r05/fx30-senser-map | FX30/FX3/FX6/a7 IV | QEMU runtimes; **the Senser/Jiritsu command map + appFw product-flag patches** (t2r05); a service chain with code (Lincan19540) |
| 1219864497a-tech/A7R3A-Expanded-Menu-P5 | a7R IIIA | **Memory injection: an extra 7th menu category, 6 functions, no flash writes** |
| Kagander/a6000-Mods | a6000 3.21 | An on-camera installer of a "Mods" menu: ISP Looks (LogC3, S-Log2, B&W, Classic Chrome), RAM-only |
| sony-a7r3-research/a7r3-creative-look-lut | a7R III 3.10 | The CamCore **405-point 8-bank 3D LUT** codec; an ARW inspector |
| Itinerary200/a7m4-lut | A7 IV | .cube → camera-look v2 JSON, 9 LOG curves, a ΔE00 median of 1.51 |
| snowfoxyz/sony-a7m4-pplut-research; chengong-art/a7m4-lut-log-shooting | A7 IV 6.02 | PPLUT/Log Shooting behavioural notes |
| 3376135811-prog/A7R3-BionzX-cRAW-Research | a7R III | A 10-bit audit + a study of the **2.6K 12-bit internal cRAW** — a readout/bandwidth analysis (directly our ceilings topic) |
| stoutput/xperia-camera-mod | Xperia (phones) | An LSPosed module EXCAL→BIONZ XR pipeline — not transferable, but useful as a processing map |

A detailed teardown of the ZV-E10 repositories (12 downloaded clones) and of the bit-for-bit register match between the CXD90045-generation DWC3 USB block and the Z50 — in the archival dossier [../research/sony-zve10-usb-repos.md](../research/sony-zve10-usb-repos.md) (its source is dated 2026-11-22, earlier than this series).

### 3.4 The ma1co PMCA/OpenMemories ecosystem (the CXD90014/CXD90045 generation, a knowledge base)
| Project | Essence | Status |
|---|---|---|
| ma1co/OpenMemories-Docs | **hardware.rst — the canonical SoC table** (reproduced above), µITRON, SA DSP, MCP/PoP packaging | the base, NOT downloaded at the time of the scan |
| ma1co/Sony-PMCA-RE | The PMCA USB service/app protocol: backup properties, fw dumps, app installation | the base (jaluma/qn06142 fork it) |
| ma1co/OpenMemories-Tweak | Unlocking hidden settings as a PMCA app | the base |
| ma1co/OpenMemories-Platform | Unpacking Sony fw images | the base |
| masterflai/pmca-re-reloaded | A Rust port of PMCA-RE | an active fork |
| Peetz0r/a7hacks | a7 II fw hacks (old) | barely active |

---

## 4. SIGMA AND FUJIFILM (Milbeaut/RTOS neighbors)

| Project | Camera | What was done | The novelty for us |
|---|---|---|---|
| **gueipul/sigma-fp-l-opengate-cinemod** ("TIPSYTIGER FPL CineMod") | Sigma fp L fw 3.02 | **Open gate + arbitrary aspects 1:1/4:3/6:5 + 48/50p + a correct display aspect** | NEW: open gate on a Milbeaut camera (Sigma = Milbeaut TruePhoto), a direct methodological parallel to the Z50 |
| jhihhe/Jhih-FilmLab | Sigma fp fw 5.02 | 82 color recipes/73 parameter sets via fpSup | color modes on Milbeaut |
| (already downloaded into the collection) lachgil/sigma-fp-lab; wjhrdy/fpl-modkit (Screen Flip); charlatanshost/fp-codec-lab; uben001 fp mods | Sigma fp L | — | — |
| **fujihack/fujihack** (483★, GPLv3) | Fujifilm X series (X100T etc.) | **Firmware patches: read/write/exec over USB; RTOS API headers; POSIX/graphics/IO layers over the RTOS; a video recording-limit mod; button remapping; fdoom** | not downloaded at the time of the scan; Fujifilm = an RTOS (not Linux) — RTOS-hook techniques will be useful for Nikon's RTOS world; old FinePix bodies contain a Milbeaut MB86xxx |
| xChipics2/Open-Liveview | all brands (USB host) | Magic-Lantern-style tools WITHOUT firmware: zebras, an intervalometer, focus stacking, web-cam | optional: a feature reference for our Linux boot |

No new Fujifilm open-gate/bitrate repos found (the searches for "fujifilm firmware hack/mod", "x-trans firmware hack" are empty; the scene is concentrated in fujihack).

---

## 5. WHAT IS PORTABLE TO THE NIKON Z50 (concretely)

### 5.1 Right now, conceptually 1:1
1. **Open gate = a pair of tables (the sensor readout window + the encoder config) + menu plumbing.** RebornTGW statically mapped exactly these tables on the a6700; leogenot enabled them as a menu item in the rebuilt firmware. On the Z50, our 3840×2560@23.976/25p ceiling is the same class of task; the Sony pattern: change the tables, do not dig into menu resources; **the frame-rate limit is real (the sensor readout ceiling)**: on Sony, 50p+ under 3:2 crashes the camera; on the Z50, likewise, do not attempt 30p+ at 3840×2560 without a readout audit.
2. **Bitrate: the tables are decoupled from the menu labels.** A7 IV: "100M" actually writes ~300 Mbps (5.7K). For the Z50 (we have H.264, a ~1.3M MB/s budget): look for the bitrate table in the Nikon fw by the shape "an array of values per record mode" (analogous to the `BM3`/record-mode tables) and edit the values without touching the menu strings. GOP restructuring (I/P-only at 5.7K) is the second quality lever at the same bitrate: shorten the GOP/remove B-frames to reduce the load.
3. **Container/metadata:** Sony keeps the native 3:2 MP4 header and the rtmd gyro track for Gyroflow. For the Z50: in non-standard modes keep the native Nikon MOV headers (our utilities waiw18_video-to-camera-mov and sputier_raw-net already work with the container) and assume that **the camera player may not play super-modes** (Sony's 5.7K does not play — this is the norm, not a bug).
4. **Backup discipline before patching:** the Sony standard = a 4-layer read-only NAND/NVRAM backup (a6700-suite), a double eMMC read + offline verification (dino2048), **WBI integrity sectors** (a write without WBI1 invalidation = a bricked ZV-E10). For the Z50: find the WBI analogue in the Nikon packaging (our SAPP loader and fw-key-tool are the starting point), patch only after a full dump.
5. **The rescue chain:** BootROM serial injection → fastboot payload → eMMC r/w (Buchanan A7 IV; cokeenet/dino2048 ZV-E10). The Z50 already has SAPP + a USB console — we are **ahead of the Sony scene** in this discipline; it is useful to borrow the one-byte repairs (the BPB scan of the ld.so.preload directory) and the watchdog protocol (disarm via WDT_SET_STOP).

### 5.2 Portable as engineering approaches (not byte-for-byte)
6. **A firmware rebuild with re-signing** (Erlla/Hearts-Ace): if the Nikon signing keys can be recovered (wonder-lantern_nikon-fw-key-tool is already downloaded into the collection), the "custom firmware via the stock updater from SD" path opens — on Sony this works even on new BIONZ XR because **signatures are checked but the keys are not rotated**. Until then our path is the SAPP Linux loader (an equivalent of the Sony BootROM-fastboot route, only without the risk).
7. **RAM-only mods:** the Sony pattern `/tmp/jiritsu/` + COW (MAP_PRIVATE) — on the Z50, after the SAPP boot, we simply live in our own Linux: our analogue is even safer (no foreign process at all).
8. **appFw product flags:** t2r05/fx30-senser-map patches a "product-flag" of equal length in appFw — the same trick as our video-mode table patches: **equal-length edits of binary tables instead of structural ones**.
9. **Feature references for our Linux:** the touch menu (MenuTouchFull), the 5 GHz Wi-Fi unlock (a one-byte flag in a config library + backup properties — the Nikon Z50 has its own Wi-Fi module, but the ideology "a hidden native option = a config flag" is universal), color profiles/LUT banks (the CamCore 405-point 3D LUT), an intervalometer/focus stacking (Open-Liveview).
10. **What NOT to transfer:** PTP/SDIO vendor opcodes (we have direct Linux — not needed), PMCA apps (a dead Sony store), the ARM64 artifacts of BIONZ XR.

### 5.3 An answer to "Sony open gate and video quality"
- The mechanics of Sony open gate: the sensor physically reads 3:2 rows (IMX510), the stock firmware vertically crops to 16:9 **before the encoder**; the hack = restore the full height in the tables + fix the container. The limiter = **the sensor readout bandwidth** (50p under 3:2 = a crash) and **the encoder budget** (the bitrate table; 5.7K required ~300 Mbps and a switch to I/P).
- For the Z50: our 3840×2560@23.976/25p ceiling matches Sony's "4K 3:2" class. The next steps, following the Sony recipes: (a) the bitrate table → raise it above stock with the menu unchanged; (b) shorten the GOP; (c) check whether the Z50 sensor reads full 3:2 at the already-working 3840×2560 — yes (we already have an open-gate 3:2 ceiling), hence the free encoder resource = the bitrate lever, not the resolution; (d) do not attempt fps above 25p without an audit of the readout ceiling of the Z50's IMX sensor.

---

## 6. DOWNLOAD LIST (exact URLs, folder `<author>_<repo>` / `<author>_--_<repo>` when there are hyphens)

### Priority A (the core of the Sony scene)
| URL | Folder | Reason |
|---|---|---|
| https://github.com/Erlla/sony-a7m4-custom-firmware | `Erlla_--_sony-a7m4-custom-firmware` | The reference custom firmware with rebuild/re-signing, SD installation, filters/sounds; the methodology for Z50 firmware |
| https://github.com/Hearts-Ace/sony-a7r5-custom-firmware | `Hearts-Ace_--_sony-a7r5-custom-firmware` | Porting a custom fw to a DIFFERENT body (A7M4→A7RM5): a ready adaptation methodology = our "port modes between Nikons" scenario |
| https://github.com/DavidBuchanan314/ILCE-7M4-RE | `DavidBuchanan314_--_ILCE-7M4-RE` | BootROM serial, the fastboot payload, the AES-XTS eMMC keys, the BIONZ XR memory map |
| https://github.com/DavidBuchanan314/Sony-ILCE-7M4-Linux | `DavidBuchanan314_--_Sony-ILCE-7M4-Linux` | The BIONZ XR GPL kernel (arm64 4.9, udif) — comparing the driver base with the M-10V |
| https://github.com/jeromykovatana/opengate-studio | `jeromykovatana_opengate-studio` | RAM-only open gate FX3/a7S III/ZV-E1: readout ceilings, 3:2 MP4 headers, the rtmd gyro, preflight binding to fw hashes |
| https://github.com/leogenot/sony-a7m4-custom-firmware-open-gate | `leogenot_--_sony-a7m4-custom-firmware-open-gate` | Open gate in a rebuilt fw: 4K/5.7K 3:2, ~300 Mbps at "100M", an I/P-only GOP, playback limits |
| https://github.com/matheusbgodoi/sony-a6700-open-suite | `matheusbgodoi_--_sony-a6700-open-suite` | The BIONZ XR a6700 engineering reference, COW-RAM mechanics, the 4-layer backup |
| https://github.com/RebornTGW/Sony-Open-Gate-Lab | `RebornTGW_--_Sony-Open-Gate-Lab` | The static map of the 3840×2560 sensor+encoder tables (a6700) + documented dead ends |
| https://github.com/ma1co/OpenMemories-Docs | `ma1co_OpenMemories-Docs` | The canonical Sony SoC table (hardware.rst), µITRON/SA DSP — a knowledge base missing from the collection |
| https://github.com/ma1co/Sony-PMCA-RE | `ma1co_Sony-PMCA-RE` | The base USB backup/Jiritsu protocol; all the ZV-E10 forks stand on it |
| https://github.com/masterflai/pmca-re-reloaded | `masterflai_pmca-re-reloaded` | An active Rust fork of PMCA-RE |

### Priority B (mechanics and proofs)
| URL | Folder | Reason |
|---|---|---|
| https://github.com/t2r05/fx30-senser-map | `t2r05_fx30-senser-map` | The Senser/Jiritsu command map + equal-length appFw product-flag patches (a direct analogue of our table patches) |
| https://github.com/Lincan19540/fx30-firmware-research | `Lincan19540_--_fx30-firmware-research` | A full service chain with executable code (FX30) |
| https://github.com/Lost-week-1025/CXD90057-CST | `Lost-week-1025_CXD90057-CST` | The BIONZ XR fw container/encryption/integrity + an offline verifier |
| https://github.com/PrintStructor/sony-cxd90014-swd-recovery | `PrintStructor_--_sony-cxd90014-swd-recovery` | CXD90014 SWD rescue (a fallback recovery channel) |
| https://github.com/knowXD/nex7-firmware-research | `knowXD_--_nex7-firmware-research` | The old CXD4132 generation — the SoC genealogy |
| https://github.com/Kagander/a6000-Mods | `Kagander_a6000-Mods` | An on-camera mods-menu installer on a related ARMv7 body |
| https://github.com/1219864497a-tech/A7R3A-Expanded-Menu-P5 | `1219864497a-tech_A7R3A-Expanded-Menu-P5` | Memory injection of a custom menu category |
| https://github.com/3376135811-prog/A7R3-BionzX-cRAW-Research | `3376135811-prog_A7R3-BionzX-cRAW-Research` | A readout/bandwidth audit, 12-bit cRAW 2.6K — parallel to our ceilings task |
| https://github.com/Itinerary200/a7m4-lut | `Itinerary200_a7m4-lut` | The cube→camera-look v2 JSON converter (the LUT bank format) |
| https://github.com/soralis0912/sony-a7cii-open-gate-test | `soralis0912_--_sony-a7cii-open-gate-test` | The author of MB8AC031-CFW also works on the Sony A7C II open gate — a project link |

### Priority C (Sigma/Fujifilm — Milbeaut/RTOS neighbors)
| URL | Folder | Reason |
|---|---|---|
| https://github.com/gueipul/sigma-fp-l-opengate-cinemod | `gueipul_--_sigma-fp-l-opengate-cinemod` | Open gate 1:1/4:3/6:5 + 48/50p on the Milbeaut camera Sigma fp L 3.02 |
| https://github.com/jhihhe/Jhih-FilmLab | `jhihhe_Jhih-FilmLab` | fpSup color recipes on Milbeaut |
| https://github.com/fujihack/fujihack | `fujihack_fujihack` | 483★: RTOS API hooks, USB r/w/exec, the recording-limit mod — techniques for Nikon's RTOS world |

### Optional (low priority)
| URL | Folder | Reason |
|---|---|---|
| https://github.com/ma1co/OpenMemories-Tweak | `ma1co_OpenMemories-Tweak` | The classic settings unlocks |
| https://github.com/ma1co/OpenMemories-Platform | `ma1co_OpenMemories-Platform` | A Sony fw unpacker |
| https://github.com/chocotan/fx30-qemu | `chocotan_fx30-qemu` | QEMU FX30 (the author chocotan — his ZV-E10 QEMU project is also in the collection) |
| https://github.com/chocotan/a7m4-qemu | `chocotan_a7m4-qemu` | QEMU A7 IV with a setup bypass |
| https://github.com/16480000/sony-a7iv-qemu | `16480000_sony-a7iv-qemu` | QEMU A7 IV, an alternative one |
| https://github.com/Rem021/sony-fx3-fx6-lab | `Rem021_sony-fx3-fx6-lab` | QEMU FX3/FX6 + browser menu tools |
| https://github.com/OlliV/fx30_fw | `OlliV_fx30_fw` | FX30 fw RE |
| https://github.com/Mehanna98/Project-Wildcard-a6700 | `Mehanna98_Project-Wildcard-a6700` | A RAM-only open-gate fork of a6700 |
| https://github.com/eddysangalli/a7s-ii-OpenGate-Tests | `eddysangalli_a7s-ii-OpenGate-Tests` | A negative result on the old BIONZ X — saves time |
| https://github.com/BI2QFA/a6300_updater_emu | `BI2QFA_a6300_updater_emu` | A CXD90014 updater in QEMU |
| https://github.com/snowfoxyz/sony-a7m4-pplut-research | `snowfoxyz_--_sony-a7m4-pplut-research` | PPLUT/Log Shooting notes |
| https://github.com/xChipics2/Open-Liveview | `xChipics2_Open-Liveview` | Cross-brand USB-host features (zebras/intervalometer) without firmware |
| https://github.com/sony-a7r3-research/a7r3-creative-look-lut | `sony-a7r3-research_--_a7r3-creative-look-lut` | The CamCore 405-point 3D LUT codec |
| https://github.com/Peetz0r/a7hacks | `Peetz0r_a7hacks` | Historical |

Do NOT download: stoutput/xperia-camera-mod (phones), xanderlzy/fx30-open-gate-mac and lostfoundead/arcane-lantern-bridge (ArcaneLantern wrappers — the scope of sub-investigation A1), nathan-real/sony-a6000-open-gate (empty), BaoGiaHeo/Fujifilm-Camera-Mode (empty).

---

## 7. CAVEATS AND ACCURACY
- Star counts/dates are as of the search date, 2026-12-03.
- "Sony painter" — not found; the closest meanings: the PPLUT/LUT tools (section 3.3).
- CXD90057 "Mira" = a7S III/FX3/ZV-E1; the exact chip of the A7 IV/a1 II is not named in public sources (the CXD90057-CST container and Buchanan point to the udif/mach-cxd900xx generation — one class with Mira).
- On Sigma "TruePhoto = Milbeaut": there is no exhaustive official confirmation, but the fp scene (fp-codec-lab, fpl-modkit, TIPSYTIGER) works with a Milbeaut-like architecture; the project accepts this as the working hypothesis — no new contradictions found.
- The check "Sony has Milbeaut" — confirmed directly: the MB8AC102 "Gaia" in the DCR-SR67 (2009), from the OpenMemories-Docs table.

---

## Provenance

- workspace: [`isledovania/2026-12-03-github-round/a2-sony/INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a2-sony/INTERIM-RU.md) (the interim notes)
- workspace: [`isledovania/2026-12-03-github-round/a2-sony/REPORT-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a2-sony/REPORT-RU.md) (this document), 2026-12-03
