# Landscape map: topics, repositories, the mirror, our results

[Русская версия](landscape-map.ru.md)

Compiled from the scans of 2026-11-15/20/22 and 2026-12-03 (details: [methodology](methodology.md)). Folder names are entries of the local sources mirror (convention `<owner>_<repo>`, a hyphen in the repo name becomes `--`). Markers: **[EXT-CAM]** verified on hardware by another team; **[STATIC]** derived from bytes of our firmware; **[CAM]** verified on our camera; **[HYP]** hypothesis.

## 0. Our frame of reference

Nikon Z50 (C2.60): a Nikon-custom chip "EXPEED 6" — 2×Cortex-A7 + ARM926EJ-S, SMP T-Kernel 1.00.01, H.264 only (block `0x24070000`), no HEVC. It is **not** SC2000/M10V, but of the same Fujitsu/Socionext Milbeaut lineage (its address map is closer to the M-8M line [HYP]). Details: [guides/report-expeed6-hardware.md](guides/report-expeed6-hardware.md). Our result repositories: `z50-open-gate`, `z50-linux`, `z50-qemu-emulator`, `z50-sapp`, `z50-firmware-re`, `z50-apps-menu`, `z50-h264-codec`, `z50-cpu-perf`.

## 1. Open gate at Nikon

| Repo (mirror entry) | What was proven |
|---|---|
| `Anasshlaibi_nikon-zr-opengate-lab` | **[EXT-CAM]** From real .R3D files of the Nikon ZR: the sensor readout envelope is 3:2 = 6064×4040; 16:9 is a 312-line crop (NCTG tag `[6, 6064, 4040, 6064, 3416, 0, 312]`); NR3D/TICO-RAW slice format dissected; a synthetic 3:2 .R3D decodes in REDCINE-X; a 6K open-gate module built as a Fenestra card module (`.wlm`). The "full height + crop rows in tables" model matches our video-mode table 0x106459CC |
| `XinmiaoZhao_NikonFirmwarePatch` (637★) | [EXT-CAM] Z8 (EXPEED 7, C3.11): 3:2 open-gate N-RAW, desqueeze, ProRes/H.265 quality controls, N-Log/S-Log3, RAW pre-capture, pixel shift. Different silicon (Wave5 HEVC, 4×A53) — transferable as methodology and a "patch shop", not code |
| `RdWing_z63patch`, `RdWing_Fenestra` | [EXT-CAM] Z6III patches (EXPEED 7): hidden frame-size menu rows; Fenestra — the Z8/Z9 mod ecosystem. The "hidden menu rows" trick does **not** transfer to the Z50: our frame-size page has exactly 13 rows [STATIC] |
| `PIPA12344_Fenestra-Z8-C311-source`, `YCX81_fenestra-z8`, `WonderLantern_Fenestra` | The Fenestra family: port sources, emulation-only builds, the `.wlm` card-module SDK (a reference for our card-loading path) |
| our data | The Z50 ceiling is **3840×2560 (3:2) @23.976/25p [CAM]** via live RAM edits; width >3840 kills recording [CAM]; encoder ≈1.28–1.31 M macroblocks/s; video-mode table 0x106459CC (30 records), selector verified on Unicorn (5632 inputs, 0 mismatches); a module stub `og-rows` (rows 20–23 → 3:2, 180/150 Mbps) is built but never flashed → [z50-open-gate](../../../README.md) |

## 2. Open gate / methodology at Sony (ArcaneLantern and the RAM-only scene)

The `ArcaneLantern` org (created 2026-11-18, 18 repos): temporary RAM patches over the USB service protocol on BIONZ XR (ARM64, Linux inside). **The code does not transfer (different ISA), the methodology transfers 1:1.** Mirror entries: `arcanelantern_fx2/a7iv/a6700/fx30/zve1/a7iii/a7siii/a1ii/a7s-open-gate-test` (9 clones).

- The 5 patch steps: raw write buffer → sensor tables (NTSC 0x8c0 / **PAL 0x880**) → output size → encoder (`g_videoParamComb`, 101+6 sites) → screen (fit word, frame tables). Our counterparts: power island 3 `0x04287000` → table 0x106459CC → DCORE/JDS DISP → H.264 `0x24070000` → OSD.
- Achievements [EXT-CAM]: 5.7K@300Mbps (A7 IV, I/P-only), PAL-only up to 6528×4288 (FX2), 6.9K 6912×2880 via vertical squeeze (anamorphic), HEVC via `mov w0,#2→#7` (FX2), NR/high-ISO-limiter off with one flag word, burst80, card-speed check off; patches as `designs/*.json` with guards and auto-undo; Unicorn emulation of subsystems; `port_addr.py` (address porting via MOVW/MOVT voting; tables of same-generation cameras differed by a constant shift of +0xf90).
- Lessons/limits [EXT-CAM]: full-frame readout ~26 ms → 50p/60p open gate physically impossible; scaler unit width is a multiple of 32; start row ≡ 2 (mod 4), PDAF-block parity; 5.7K does not play back in-camera (normal).
- The RAM-only scene around it: `jeromykovatana_opengate-studio` (native 3:2 MP4 headers + rtmd gyro track for Gyroflow), `matheusbgodoi_--_sony-a6700-open-suite` (COW MAP_PRIVATE, 4-layer backup), `RebornTGW_--_Sony-Open-Gate-Lab` (a static map of the a6700 sensor+encoder tables plus **documented dead ends**), `leogenot_--_sony-a7m4-custom-firmware-open-gate` (open gate in a rebuilt firmware; "100M" in the menu is really ~300 Mbps).
- What we took: the 5-step methodology and the AGENTS.md forbidden-operations categories (flash-forbidden ops) → [z50-open-gate](../../../README.md) and [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.md); the "largest_rows_that_fit" calculations as a plan for finding the EXPEED memory manager.

## 3. Firmware container and cryptography

| Repo (mirror entry) | Essence |
|---|---|
| `11ly322_nextz5-fw` (+ `11ly322_z5-fw-research`, the older name) | **[EXT-CAM]** The EXPEED 6 container (Z5 C1.50) dissected to the byte: XOR masks T1/T2/T3 (3×256 B, 16 MiB period) are **universal for Z5/Z6/Z7II/Z50/Z6II/Z8**; a bare `EG1650??.BIN` module from the card is accepted by its single CRC16 alone, the container digest is bypassed; version = file name. Patches: 900 s / 24 h limits, bitrate table (135 Mbps), Z5APP.BIN = 20 functions on the card. Removes any doubt about the "signing" of our EG1630 rebuilds |
| `WonderLantern_nikon-fw-key-tool` | Firmware decryption for Z5…Z50/Zfc (our XOR keys match their universal ones) |
| `aiaadikari-glitch_coolpix-p600-re` | The same `T1^T2^T3` scheme on a Zoran COACH (COOLPIX): tables bootstrapped **from image padding** — a candidate for universal key extraction; a post-mortem of a bricked camera |
| `Origami-Forever_nikon-z50-3x3-grid` | **[EXT-CAM]** A data-only patch for exactly our Z50 C2.60: grid 4×4→3×3, counters at 0x106627C2/CE/E2/EE/0x10662802/0E + module CRC; module size equals our `eg1630_026000.bi` (31,404,090 B). Independent confirmation of our decode→patch→CRC pipeline |
| `Plena258_Plena258-NIKON-Z6-BIN-restore` | [EXT-CAM] Repairing a broken third-party Z6 mod by diffing against the "registry"; found the exposure/Tv service table (109→119 entries) on EXPEED 6 |
| `LuoStickmin_nikon-l-data` | The "L firmware" container (Distortion Control Data): the same CRC16+XOR scheme |
| `simeonpilgrim_nikon-firmware-tools` | The classic Nikon container decoder (DSLR generations) |
| `iampaulc_open-camera-firmware` | 23 DSLR nkpack CFW-FULL (EXPEED 2/3/4) + 1M+ Ghidra decompilations in companion repos (not cloned — legally questionable) |
| our pipeline | → [z50-firmware-re](https://github.com/n510z/z50-firmware-re/blob/main/README.md) |

## 4. SAPP: the card path and brick rescue

| Repo (mirror entry) | Essence |
|---|---|
| `WonderLantern_z5-sapp-rescue` | **[EXT-CAM]** A dead MAIN on the Z5 restored via the card-path `SAPP*.BIN`: recognized by the last 16 bytes, **no signature/CRC**; a NOR writer with block-by-block diffing. **Operating rule: on a brick, press the 3 buttons (OK+MENU+zoom) BEFORE inserting the battery** (the EX-MCU checks buttons only during power-up). The code was withdrawn by the author (not clean-room); docs + SAPP_DATA_IO remain |
| `WonderLantern_z30-sapp` | Bare-metal SAPP.BIN for the Z30 (**our chip**): LCD bring-up from the NOR BootLoader, menu, NOR backup, Unicorn tests of the whole image. Code withdrawn — we take the architecture and the test bench |
| our data | The Z50 SAPP loader is already used to boot Linux r48; the critical "buttons before battery" rule is embedded in our instructions → [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.md) |

## 5. QEMU emulators

| Repo (mirror entry) | Machine | Capabilities |
|---|---|---|
| `WonderLantern_z7-qemu`, `z9-qemu`, `z8-qemu`, `z30-qemu`, `z5-qemu` | Z7/Z9/Z8/Z30/Z5 | The WonderLantern family: RAW→ISP→screen; z30-qemu is the closest by chip (EXPEED 6); `nikon-z30-gpu.h` (SMAPH-F OpenVG) is reused in our emulator |
| `WonderLantern_z63-qemu` | Z6III (new, 57 patches on QEMU 10.2.4) | RTOS on 3×A53 + **Linux on the 4th core**; a modeled body MCU (STM32F4) over frame-link; a synthetic lens on the serial channel; TCG plugins z63log/z63watch/z63ftrace; the rule "unhandled access = stop VM" |
| `WonderLantern_zr-qemu` | ZR | **Recording inside the emulator**: 4K HEVC Main10 and 6K R3D NE (host x264/x265), recording qualification (frame checks, byte identity) |
| `abaeyens_qemu-expeed` | Z6II, dual EXPEED 6 | **An H.264 encoder model at our address 0x24070000** (STATUS 0xC28, ACK 0xC30, ENABLE 0x454, GOP 0xE10) — the basis for our "virtual recorder" [HYP: cross-checking the 8 status-read sites of our driver is not finished] |
| `LuoStickmin_D750/D780/D850-QEMU`, `YCX81_z8-qemu`, `n3therlands_z7-qemu`, `FenchylFeng_z7-qemu`, `new-Beginner_z62-qemu`, `xiaoqingfeng0526_z62-qemu-lab`, `xtd1145_z6ii-fw-lab`, `Fly-beep-256_z62_qemu`, `nightglasses_z7ii-qemu`, `s3lemming_z9-qemu`, `Pinksert_D300-emulator-analysis` | others | DSLR/mirrorless emulators of various generations; D780 = EXPEED 6 |
| our emulator | Z50 | Boots the real C2.60 firmware, LCD capture to MP4; **does not execute the ARM926** (a separate Unicorn bench, see [guides/arm926-bt-lab.md](guides/arm926-bt-lab.md)); the baeyens encoder model plugs in → [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator/blob/main/README.md), [z50-h264-codec](https://github.com/n510z/z50-h264-codec/blob/main/README.md) |

## 6. RAW video and NEV/N-RAW

| Repo (mirror entry) | Essence |
|---|---|
| `JKWTCN_z7ii-extensions` | **[EXT-CAM]** Z7II (our EXPEED 6): RAW12 ZRV + CinemaDNG export, dual recording/segments; shutter speeds to 1 s; pixel shift 4/8/16/32 with machine IBIS calibration; bird AF; FTP; 28+ features. Proves the "RAW frames to card" path exists on EXPEED 6 |
| `missingno7_nevtoraw` | Frame extractor for Nikon NEV raw video |
| `lukaj99_ticoraw`, `A2Sumie_NijiN.WaveletRawDec` | Clean-room decoders for N-RAW/TICO and wavelet formats |
| `tylermcm_nikon-z7-extensions`, `tylermcm_WonderLanternZ7` | Pixel shift 4/8/16 hardware-verified (IBIS ≤0.15 px) on the Z7 |
| `Anasshlaibi_nikon-zr-opengate-lab` | (see §1) TICO-RAW slice format |
| Conclusion for the Z50 | The Z50 firmware has no HEVC/N-RAW [STATIC: 0 hits for hvc1/hev1/hvcC; the encoder is H.264-only], but **a RAW path like the Z7II's is a legitimate direction** [HYP] → [z50-open-gate](../../../README.md) |

## 7. Live access without flashing: PTP, USB, injections

| Repo (mirror entry) | Essence |
|---|---|
| `papepopa_d7200fw` | **[EXT-CAM]** D7200: HQ 64 Mbps, `co64` (clips >4 GiB on exFAT), 9-hour clips, and a **debug build with the vendor PTP opcode 0x90D0 — read-only peek of RAM 0x10000000–0x27FFFFFF from a live stock camera** over USB/PTP-IP. Candidate #1 for our USB tooling |
| `Narrowcat_FReLIT-CMOS` | **[EXT-CAM]** D5100: a 1.7-KB program loaded into RAM over the stock USB intercepts the sensor bus and swaps Live View parameters for still **14-bit** ones + per-row regional exposure. The "USB → RAM injection → direct sensor control" trick |
| `ma1co_Sony-PMCA-RE`, `ma1co_OpenMemories-Docs`, `masterflai_pmca-re-reloaded` | The foundation of the Sony scene: the USB service protocol, the canonical Sony SoC table (the 2009 MB8AC102 "Gaia" = Milbeaut!), dumps/backup properties |
| our data | Our own path: a USB debugger (peek/poke of RAM+registers in video mode) and Linux r48 with a console [CAM] → [z50-linux](https://github.com/n510z/z50-linux/blob/main/README.md) |

## 8. The Sony ecosystem (besides ArcaneLantern)

| Class | Repo (mirror entry) | Essence |
|---|---|---|
| Custom firmware with re-signing | `Erlla_--_sony-a7m4-custom-firmware`, `Hearts-Ace_--_sony-a7r5-custom-firmware` | [EXT-CAM] Rebuild of the official package + re-signing, installed by the stock updater from SD; filters/sounds/waveform; cross-body porting methodology |
| RE/rescue | `DavidBuchanan314_--_ILCE-7M4-RE`, `DavidBuchanan314_--_Sony-ILCE-7M4-Linux` | BootROM serial boot, RP2040 fastboot payload, **AES-XTS eMMC without signatures, keys published**; the GPL BIONZ XR 4.9 kernel |
| QEMU/ZV-E10 | `cokeenet_zve10-qemu`, `bionz-x-research`, the zve10 bundle (see the index) | QEMU with stock firmware; Mod Loader v2 (a "Mods" tab in the native menu); LogC3; brick rescue by a one-byte edit |
| Point unlocks | `dino2048` ZV-E10 5 GHz Wi-Fi (in the bundle) | 1 byte in `CautionConfig.so` + 3 backup properties |
| SoC map | `ma1co_OpenMemories-Docs` | Sony 2009 = Milbeaut MB8AC102; the ZV-E10 GPL kernel (`sony-zve10-gpl-2.02`, mach-cxd900x0) carries Fujitsu/Socionext copyrights. Modern BIONZ XR = ARM64 — binary incompatible; the closest generation is CXD90045 "Astra" (ARMv7) |

The thesis "Sony's processor is the same Fujitsu/Socionext" is confirmed at the source-code level, with a caveat about generations: mechanics transfer, bytes do not. A teardown of the CXD90045-generation DWC3 USB block (a bit-for-bit match with the Z50) and a survey of 28 ZV-E10 repositories — [research/sony-zve10-usb-repos.md](research/sony-zve10-usb-repos.md).

## 9. Sigma / Fujifilm (Milbeaut and RTOS neighbors)

| Repo (mirror entry) | Essence |
|---|---|
| `gueipul_--_sigma-fp-l-opengate-cinemod` | **[EXT-CAM]** Open gate on a **Milbeaut camera** (Sigma fp L): 1:1/4:3/6:5 + 48/50p. The closest-by-silicon open-gate precedent outside Sony/Nikon |
| `jhihhe_Jhih-FilmLab`, `lachgil_sigma-fp-lab`, `wjhrdy_fpl-modkit`, `charlatanshost_fp-codec-lab`, `uben001_fp-ELZone-FalseColor-toggle-legends` | The Sigma fp scene: color recipes, screen mods, codec lab |
| `fujihack_fujihack` (483★) | Fujifilm: USB read/write/exec, RTOS API headers, POSIX/graphics layers over the RTOS — RTOS-hook techniques for Nikon's RTOS world |
| `gr3x-fw-hack`, `caioluders_gr3x-lain-edition`, `idontknownihil_gr3-film-mods` | Ricoh GR IIIx mods (the Linux side) |

## 10. Silicon neighbors: GoPro, Pentax/Ricoh, Socionext SDK, T-Kernel

| Repo (mirror entry) | Essence |
|---|---|
| `GoPro-Research`, `23202_goprofw`, `ADCDS_gopro-root`, `hypoxic_gopro-HERO7`, `hypoxic_GP2-linux-4.19.124`, `hypoxic_m16c-interface`, `KonradIT_gopro-firmware-archive`, `gopro_OpenGoPro` | The GoPro GP1 = **SC2000A (the same silicon class as ours)**: DTS, RTOS tasks, root; GP2 Linux 4.19 — official Socionext drivers (GPIO/CLKSTOP/EXIU layouts of exactly our kinds) |
| `m10v_ca7_rtos`, `m10v_mono`, `killsmm_m10v_multimedia_server`, `killsmm_m10v_qt_host_controller` | The factory Socionext SC2000 SDK (SMP T-Kernel for CA7MPCore): our kernel reference — SYSCONF, T_CTSK, boot code match format-for-format [STATIC] |
| `linux-mainline-milbeaut`, `linux-mainline-analogs-8d7fe988`, `zynqmp-regs-trm-md-usb3-fragments`, `dwc3-reference-fragments` | M10V mainline drivers (HDMAC/XDMAC/USIO/SDHCI) + analog drivers (exynos/rockchip/ti/sunxi) as a "block dictionary" |
| `stubby-1.60.1`, `19h_ida-uniphier-ipp`, `ea_bosch_headunit_root` | The stubby bootloader (SC2000/M8M), an Uniphier IPP IDA loader, a Bosch head unit on Milbeaut |
| `jr4qpv_rtk_kernel`, `tron-forum_tkernel_2`, `tron-forum_t2ex`, `tron-forum_mtkernel_3`, `tron-forum_mtk3_bsp*`, `tkernel`, `Ninals-GitHub_TRON`, `tron-forum-extra/` | T-Kernel 2.x/3.x and mtkernel — the reference kernel of the same school as the in-camera SMP T-Kernel 1.00.01 |
| Pentax/Ricoh: `ricoh-imaging_oss`, `ahonn_GRKit`, `Nielk74_ricoh-gr3-doom`, `radium-wang_ricoh-gr4-firmware-analysis-and-feature-expansion`, `cqkking_ricoh-gr4-*`, `lemonadesaltbagel_GR4-*`, `nils-fl_RicohGR`, `aa2246740_projectricoh`, `i-am-shodan_PHDK`, `i-am-shodan_PentaxFirmwareTool`, `Penth4x_k10d-firmware-c`, `Djoulzy_PentaxK1mark2`, `yunhyok_pentax-*`, `trolldbois_theta`, `Meghnus_oly-truepic-harness`, `fishcu_oly_fw_analysis`, `nivag8899_olympus-em1m3-research`, `nsud-dev_olympus-firmware-notes`, `xulfr_om-firmware-atlas`, `flatpanda_om-emu`, `duart38_--_Hazel-firmware`, `matnetik_m11-firmware-notes` | Pentax K-3 III = Linux+T-Kernel on Milbeaut (the "two-world" scheme like ours); GR IV/GR III mods (XPanUnlock — a readout-window change, a relative of open gate); Theta = SOFTUNE REALOS/ARM, the same OS as in the Z50 ARM926 block |
| our dossiers (docs/research/) | The EXPEED/Milbeaut/ISP/sensor patent dossier (47 verified patents, tied to our tasks) — [research/patents-expeed-dossier.md](research/patents-expeed-dossier.md); autofocus and the "neural network" (no NN in EXPEED 6; a CNN in the K-3 III on the same M10V; carrying the Z30→Z50 mods) — [research/af-neural-research.md](research/af-neural-research.md) |
| Hasselblad/Leica/SJCAM: `Jimmy6Smiles_--_*`, `Soptik1290_--_Hasselblad-X1D-50c-Firmware-Toolkit`, `PacoZhou1_--_Open-Hasselblad`, `Konamill-bot_--_x2d-cim-notes`, `scanfsec_--_*`, `derrickyau9_--_*`, `WeiCheng97_--_*`, `rikardwallen_--_x1d-remote`, `overscanindustries_koma`, `Issue421_leica-m10-toolkit`, `alexhude_LeicaHacks`, `gasdevmco_leica-m8-firmware`, `lukebaze_LeicaM8-mod`, `keowu_--_sjcam` | Adjacent scenes; X2DII CIM notes; Leica M8/M10. Context/techniques, few transfers |
| other tools: `FreexFox_project-arcoiris`, `He0xD4C0_Nikon_Z5_2-firmware-research`, `Aristyo2006_z50-HighBitrate`, `chen001-design_nikon-z50-downloads`, `wonder-lantern-z50-firmware`, `ha1vk` (Z50 shutter sound), `tokim25_nikon-z30-research` (a boot-loop — a warning), `novaglow577-arch_nikon-z9-0532`, `s3lemming_z9-firmware-patch`, `blueicx_NikoZ8S`, `ephowe_nikon-z8-halfpress-raw-precapture`, `South-Bridge_z8-*`, `xyl-g_Nikon-Pill`, `PuzzleFF_*`, `xioi_z6iifw_patch`, `Findefor_Z6ModKit`, `LORDHanashiro_nikon-z7ii-research`, `XCQi_Nikon-1-custom-firmware`, `huwanduf_P7000-SCN-Firmware`, `Pinksert_D200/D300/D90-*`, `koshiro_nikond750`, `noahengelking_nikon-d7500-firmware-notes`, `LuisVergara-kun_d3500-expeed4-research`, `AleLosco_OpenEXPEED-*`, `xxxizum1kxxx_rev_k52s`, `terraseraph_nikon-remote`, `iant4093_TruongStream`, `gerard662_nikon-picture-control-matcher`, `Maiengelei_Nikon_*`, `Thresher1861_NikonAIControl`, `alperkaganavci_nikon-raw-playback`, `waiw18_video-to-camera-mov`, `sputier_raw-net`, `daqwankoenig_*`, `mouseos_nikon-coolpix-b500-research`, `aiaadikari-glitch_coolpix-p600-re`, `cskx097986_nikon-d5300-firmware-patch`, `andreasmalataras_D700-*`, `jpereiranet_nef-inject` | The full annotated list — [sources-mirror-index.md](sources-mirror-index.md) |

## 11. Scan timeline and mirror growth

| Date | Artifact | What happened |
|---|---|---|
| 2026-11-15 | [`snapshot-2026-11/GITHUB-NIKON-2026-11-15.ru.md`](snapshot-2026-11/GITHUB-NIKON-2026-11-15.ru.md) | first "nikon" summary |
| 2026-11-20 | [`snapshot-2026-11/GITHUB-NIKON-2026-11-20.ru.md`](snapshot-2026-11/GITHUB-NIKON-2026-11-20.ru.md) | second summary; ~120 folders in the mirror |
| 2026-11-22 | [`snapshot-2026-11/github-top100-2026-11-22.txt`](snapshot-2026-11/github-top100-2026-11-22.txt) | top-100 by updated; total_count=1898 |
| 2026-12-03 | [`docs/github-round-2026-12-03/`](github-round-2026-12-03/) | top-200 + the ArcaneLantern org + the Sony ecosystem; total_count=1998; ~50 new clones + 12 pulls; the mirror holds **247 entries** |

Diffing against these snapshots is how "what's new" is found: `a3-new-and-updated.txt` (141 new, 57 updated in two weeks).

## 12. What must not be used

- ARM64 BIONZ XR artifacts, Sony PTP/SDIO opcodes (we have direct Linux), the PMCA store.
- EXPEED 7 drivers (Wave5/HEVC, 4×A53) — different silicon.
- GoPro/Ricoh Linux loaders (SC2000: 4×A7 + Cortex-M0 — a different core composition).
- 50p+ open gate over the full window without a readout audit (crashes Sony cameras).
- iampaulc per-model companions (decompilations + unpacked firmware inside — legally questionable), SEO showcases and auto-generated repos (see [methodology](methodology.md) §3).
