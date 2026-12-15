# The `mv10/sources` mirror index (247 entries, snapshot 2026-12-03)

[Русская версия](sources-mirror-index.ru.md)

A single table of every entry of the folder `Z:\proshivka\mv10\sources`: ~240 git clones (`--depth 1`) + our historical scan documents + reference fragments. Topic tags follow [landscape-map.md](landscape-map.md).

Evidence marker in the table: `[EXT-CAM]` — verified on hardware by the authors of the other project (their words).

`*` = description derived from the name/scan context; the folder contents were not dissected in detail. The mirror is read-only; growth scripts live in [github-round-2026-12-03/](github-round-2026-12-03/README.md), methodology in [methodology.md](methodology.md).

## Tag legend

| Tag | Topic |
|---|---|
| `og-nikon` | Open gate / video geometry (Nikon) |
| `og-sony` | Open gate (Sony) |
| `fw-container` | Firmware container / crypto / rebuild |
| `sapp` | SAPP / brick rescue |
| `qemu` | Emulators (QEMU/Unicorn) |
| `raw-video` | RAW video and raw codecs |
| `live-access` | Live access (PTP/USB/injections) |
| `nikon-mod` | Nikon EXPEED 6 family (Z5/Z6/Z30/Zfc/Z50/Z6II/Z7II): mods |
| `nikon-mod-e7` | Nikon EXPEED 7 (Z8/Z9/Zf/Z6III/ZR): methodology donors |
| `nikon-re` | Nikon RE (DSLR/older platforms) |
| `coolpix` | COOLPIX |
| `sony-custom` | Sony: custom firmware with re-signing |
| `sony-re` | Sony: RE/rescue/emulation/knowledge base |
| `sony-lut` | Sony: LUT/color |
| `sigma` | Sigma fp (Milbeaut) |
| `fuji` | Fujifilm (RTOS) |
| `pentax-ricoh` | Pentax/Ricoh (Milbeaut/Linux/T-Kernel/REALOS) |
| `gopro` | GoPro GP1/GP2 (= SC2000 silicon) |
| `sdk` | Socionext/Milbeaut SDK and bootloaders |
| `tkernel` | T-Kernel / TRON |
| `linux` | Linux mainline / reference drivers |
| `menu-lut` | Picture Control / NP3 / LUT tools |
| `tools-host` | host-side utilities (tethering, converters) |
| `hasselblad` | Hasselblad |
| `leica` | Leica |
| `olympus` | Olympus/OM System |
| `misc` | Adjacent scenes |
| `scan-doc` | our historical scan document |
| `ref-fragments` | reference documentation fragments |

## Table

| Mirror entry | Tag | Why it is interesting |
|---|---|---|
| `11ly322_nextz5-fw` | `fw-container` | EXPEED 6 container (Z5 C1.50): XOR masks T1/T2/T3 universal for Z5/Z6/Z7II/Z50/Z6II/Z8; bare module accepted by CRC16 alone, digest bypassed; 900 s/24 h and 135 Mbps patches [EXT-CAM] |
| `11ly322_z5-fw-research` | `fw-container` | Predecessor of nextz5-fw (the author's older repo name) |
| `1219864497a-tech_A7R3A-Expanded-Menu-P5` | `sony-custom` | Memory injection: a 7th menu category on the a7R IIIA without flash writes |
| `19h_ida-uniphier-ipp` | `sdk` | IDA loader/analysis of Uniphier IPP — an ISP-block reference from a neighboring lineage |
| `23202_goprofw` | `gopro` | GoPro firmware lab: ispterm (an RTOS shell from Linux), AMP blueprints — 'the RTOS dictates capabilities' |
| `3376135811-prog_A7R3-BionzX-cRAW-Research` | `sony-re` | readout/bandwidth audit, 2.6K 12-bit internal cRAW — parallel to our ceiling problems |
| `A2Sumie_NijiN` | `nikon-re` | BORYOZA Sony E→Nikon Z converters: converter firmware releases, Android ConvMan |
| `A2Sumie_NijiN.WaveletRawDec` | `raw-video` | clean-room multi-threaded C++17 decoder for wavelet camera formats (N-RAW/HE class) |
| `A2Sumie_NijiN.converters` | `nikon-re` | releases + the Android ConvMan companion of NijiN |
| `ADCDS_gopro-root` | `gopro` | root on GoPro via a service command |
| `AchooLuv_NikonLink` | `tools-host` | Android remote for Z cameras: live view, tap-to-focus, intervalometer |
| `Ackermancxy_z8-negative-auto` | `nikon-mod-e7` | a Fenestra plugin (.wlm): negative inversion, a 33×33×33 3D LUT, a LUT manager — a sample of module SDK capabilities |
| `AleLosco_OpenEXPEED-Nikon-D90-Firmware-Research` | `nikon-re` | D90 (early EXPEED): packages, A/B images, Ghidra scripts D90Record8Wait*, ~55% done — formats shared with ours |
| `Anasshlaibi_nikon-zr-opengate-lab` | `og-nikon` | the ZR 3:2 readout envelope 6064×4040 proven from real .R3D files; TICO-RAW slice format; 6K open gate as a Fenestra card module (.wlm) [EXT-CAM] |
| `Aristyo2006_z50-HighBitrate` | `nikon-mod` | a Z50 high-bitrate attempt (early-scan context)* |
| `DavidBuchanan314_--_ILCE-7M4-RE` | `sony-re` | BootROM serial boot, RP2040 fastboot payload, unsigned AES-XTS eMMC — keys published |
| `DavidBuchanan314_--_Sony-ILCE-7M4-Linux` | `sony-re` | the GPL BIONZ XR 4.9 arm64 kernel (udif/mach-cxd900xx) — driver-base comparison |
| `Djoulzy_PentaxK1mark2` | `pentax-ricoh` | Pentax K-1 II firmware research (SOFTUNE REALOS) |
| `Erlla_--_sony-a7m4-custom-firmware` | `sony-custom` | the reference custom firmware: rebuild+re-sign, install via the stock updater from SD; filters/sounds/LUTs |
| `FenchylFeng_z7-qemu` | `qemu` | the z7-qemu fork that wonder-lantern-z7 builds its QEMU integration on |
| `Findefor_Z6ModKit` | `nikon-mod` | offline Z6 II C1.70 research: video pipeline, service protocol, peripherals, recovery evidence |
| `Fly-beep-256_z62_qemu` | `qemu` | a Z6 II emulator (incomplete clone) |
| `FreexFox_project-arcoiris` | `nikon-re` | D300s v1.02 custom firmware with manual live view — a sample of pre-EXPEED-era patches |
| `GITHUB-HASSELBLAD-SJCAM-2026-11-22-RU.md` | `scan-doc` | our 'hasselblad/sjcam' scan summary of 11-22 (historical) |
| `GITHUB-M10V-ARMV7-2026-11-22-RU.md` | `scan-doc` | our 'milbeaut/armv7' scan summary of 11-22 (historical) |
| `GITHUB-NIKON-2026-11-15-RU.md` | `scan-doc` | the first 'nikon' scan summary of 11-15 (also copied into docs/snapshot-2026-11/) |
| `GITHUB-NIKON-2026-11-20-RU.md` | `scan-doc` | the second 'nikon' scan summary of 11-20 (also copied into docs/snapshot-2026-11/) |
| `GoPro-Research` | `gopro` | GP1 = SC2000A (our silicon class): DTS, RTOS tasks, utilities |
| `He0xD4C0_Nikon_Z5_2-firmware-research` | `nikon-mod` | Z5 II firmware research (incomplete clone)* |
| `Hearts-Ace_--_sony-a7r5-custom-firmware` | `sony-custom` | porting Erlla's custom firmware to a different body (A7M4→A7RM5): the porting methodology |
| `Issue421_leica-m10-toolkit` | `leica` | Leica M10 firmware toolkit* |
| `Itinerary200_a7m4-lut` | `sony-lut` | .cube → camera-look v2 JSON converter (the A7 IV LUT-bank format) |
| `JKWTCN_z7ii-extensions` | `nikon-mod` | Z7II (our EXPEED 6): 28+ features — RAW12 ZRV + CinemaDNG, pixel shift 4/8/16/32 with IBIS calibration, bird AF, FTP [EXT-CAM] |
| `Jimmy6Smiles_--_Hasselblad-X2DII-400MP-Source` | `hasselblad` | X2DII 400MP source/research* |
| `Jimmy6Smiles_--_Hasselblad-X2DII-Extensions` | `hasselblad` | X2DII extensions* |
| `Jimmy6Smiles_--_Sony-Alpha-Research` | `sony-re` | α1 II fw 4.00: a native-code chain MSC→Jiritsu→ld.so.preload→SD |
| `Kagander_a6000-Mods` | `sony-custom` | an on-camera mods-menu installer (a6000, a related ARMv7 body) |
| `Konamill-bot_--_x2d-cim-notes` | `hasselblad` | X2D CIM (camera interface module) notes* |
| `KonradIT_gopro-firmware-archive` | `gopro` | an archive of GoPro firmware |
| `LORDHanashiro_nikon-z7ii-research` | `nikon-mod` | Z7II research* |
| `Lincan19540_--_fx30-firmware-research` | `sony-re` | the full FX30 service chain with executable code |
| `Lost-week-1025_CXD90057-CST` | `sony-re` | BIONZ XR firmware container/crypto/integrity + an offline verifier |
| `LuisVergara-kun_d3500-expeed4-research` | `nikon-re` | D3500 (EXPEED 4) reverse-engineering research: docs + evidence, no firmware distributed |
| `LuoStickmin_D750-QEMU` | `qemu` | D750: a QEMU boot-chain validation prototype (M0), LCD dumps, 1080p 64/60 bitrate |
| `LuoStickmin_D780-QEMU` | `qemu` | D780 = EXPEED 6: a QEMU 11.1 boot-chain prototype (overlay machine) |
| `LuoStickmin_D850-QEMU` | `qemu` | D850 (EXPEED 5): a QEMU boot-chain validation prototype |
| `LuoStickmin_E4_HQ_VID` | `nikon-re` | EXPEED 4: a multi-model HQ-bitrate and menu-label patcher |
| `LuoStickmin_FAILED_RESEARCHING` | `nikon-re` | an honest 'negative-results' journal of failed research |
| `LuoStickmin_Nikon-Expeed-4-and-5-firmware-tool` | `nikon-re` | EXPEED 4/5 unpacking/analysis (D750, D810…), K8 keys for 5 models |
| `LuoStickmin_nikon-d200-to-e3-evidence` | `nikon-re` | D200→E3 evidence (EXPEED evolution)* |
| `LuoStickmin_nikon-l-data` | `fw-container` | the 'L firmware' container (Distortion Control Data): CRC16+XOR |
| `MJ-best_np3-lab` | `menu-lut` | an unofficial Mac app for Nikon Z Flexible Color (.NP3) recipes via SD |
| `Maiengelei_Nikon_Pixel_Merge` | `tools-host` | a host-side pixel-merge utility (tethering)* |
| `Maiengelei_Nikon_USB_Export` | `tools-host` | a host-side USB export utility (tethering)* |
| `Meghnus_oly-truepic-harness` | `olympus` | an Olympus TruePic harness* |
| `Narrowcat_FReLIT-CMOS` | `live-access` | D5100: a 1.7-KB USB RAM injection intercepts the sensor bus → 14-bit still data from Live View [EXT-CAM] |
| `Nielk74_ricoh-gr3-doom` | `pentax-ricoh` | DOOM on the GR III — a 'is it possible at all' proof for Milbeaut+Linux |
| `NikonUnlock` | `nikon-mod` | summershrimp: HDMI RAW unlock for Z6/Z7/Z6II/Z7II — the only HDMI-pipeline project on our chip |
| `Ninals-GitHub_TRON` | `tkernel` | a TRON materials mirror* |
| `Origami-Forever_nikon-z50-3x3-grid` | `nikon-mod` | a data-only grid patch for exactly the Z50 C2.60: counters 0x106627C2–0x1066280E + CRC; module size equals our eg1630 [EXT-CAM] |
| `PIPA12344_Fenestra-Z8-C311-source` | `nikon-mod-e7` | public sources of the Fenestra Z8 C3.11 port: SDK, modules, build tools |
| `PIPA12344_NikonFirmwarePatch-04.18` | `nikon-mod-e7` | a NikonFirmwarePatch fork up to 04.23: Log3G10/RWG, S-Log3 + View Assist (hardware-proven 11-04), WAV from card |
| `PIPA12344_z8-card-wav` | `nikon-mod-e7` | card-loaded WAV shutter sound on the Z8 (satellite repo) |
| `PIPA12344_z8-full-pool-shutter-sound` | `nikon-mod-e7` | the Z8 'full pool' shutter sound (satellite repo) |
| `PacoZhou1_--_Open-Hasselblad` | `hasselblad` | open Hasselblad research* |
| `Penth4x_k10d-firmware-c` | `pentax-ricoh` | K10D firmware (an older Pentax platform)* |
| `Pinksert_D200-firmware-analysis` | `nikon-re` | D200 firmware analysis* |
| `Pinksert_D300-emulator-analysis` | `nikon-re` | function-level emulation of the D300 main CPU (Fujitsu FR, B-section) |
| `Pinksert_D300-firmware-analysis` | `nikon-re` | D300 firmware analysis* |
| `Pinksert_D90-firmware-analysis` | `nikon-re` | D90 firmware analysis* |
| `Plena258_Plena258-NIKON-Z6-BIN-restore` | `fw-container` | [EXT-CAM] repairing a broken third-party Z6 mod by registry diff; found the exposure/Tv service table (109→119) |
| `PrintStructor_--_sony-cxd90014-swd-recovery` | `sony-re` | non-destructive SWD debug/boot-loop recovery on CXD90014 |
| `PuzzleFF_nikon-z-region-unlock` | `nikon-mod` | a Z-series region unlock (scan context)* |
| `PuzzleFF_zfc-patchkit` | `nikon-mod` | Zfc: camera-verified patches reproducible from the official package (v2.0) |
| `PuzzleFF_zfc-shutter-converter` | `nikon-mod-e7` | a browser WAV→8 kHz/16-bit PCM converter with SD write (for zfc-patchkit) |
| `RafalB82_sony-a6000-re` | `sony-re` | 'why the a6000 cannot do 4K': the DFE CXD90027 owns readout, the CXD4236 codec is a separate chip |
| `RdWing_Fenestra` | `nikon-mod-e7` | RdWing's Fenestra port (the Z8/Z9/Zf/Z6III school) |
| `RdWing_nikon-lut-to-np3` | `menu-lut` | a LUT→NP3 converter (a YCX81 duplicate) |
| `RdWing_z63patch` | `nikon-mod-e7` | Z6III patches (EXPEED 7): hidden frame-size menu rows |
| `RebornTGW_--_Sony-Open-Gate-Lab` | `og-sony` | a static map of the a6700 sensor+encoder tables for 3840×2560 + documented PTP dead ends |
| `Soptik1290_--_Hasselblad-X1D-50c-Firmware-Toolkit` | `hasselblad` | X1D-50c firmware toolkit* |
| `South-Bridge_z8-custom-shutter-sound` | `nikon-mod-e7` | custom Z8 shutter sound (an upstream found via PIPA12344) |
| `South-Bridge_z8-single-point-subject-detection` | `nikon-mod-e7` | Z8: subject detection in Single-point AF + the 'settings-block gap as persistent storage' trick |
| `Thresher1861_NikonAIControl` | `tools-host` | an Android-OTG remote + monitor (tethering)* |
| `WeiCheng97_--_Hasselblad-X2d-series-5g-unlock` | `hasselblad` | an X2D-series 5G unlock* |
| `WonderLantern_Fenestra` | `nikon-mod-e7` | the WonderLantern Fenestra family (Z8/Z9/Zf mods) |
| `WonderLantern_WonderLantern-z6` | `nikon-mod` | Z6: shutter sound, grids (binaries/overlays) |
| `WonderLantern_nikon-fw-key-tool` | `fw-container` | firmware decryption for Z5…Z50/Zfc — our XOR keys match the universal ones |
| `WonderLantern_wonder-lantern-z30` | `nikon-mod` | Z30 C1.20 (our chip): bitrate to 400M, slow-mo, aspect masks, zebras, module-host — the closest donor (342★) |
| `WonderLantern_wonder-lantern-z7` | `nikon-mod` | Z7 C3.80 seed-load: EG161080 in MAIN + Z7APP.BIN on card + stock fallback — the safest delivery scheme |
| `WonderLantern_z30-qemu` | `qemu` | the Z30 emulator (our EXPEED 6): RAW→ISP→screen; nikon-z30-gpu.h (SMAPH-F) is reused by our emulator |
| `WonderLantern_z30-sapp` | `sapp` | bare-metal SAPP.BIN for the Z30 (our chip): LCD from the NOR BootLoader, Unicorn tests of the whole image; code withdrawn, methodology remains |
| `WonderLantern_z5-sapp-rescue` | `sapp` | [EXT-CAM] Z5 brick rescue via the card-path SAPP*.BIN (unsigned); '3 buttons BEFORE battery'; SAPP_DATA_IO |
| `WonderLantern_z63-qemu` | `qemu` | the new Z6III machine: 57 QEMU 10.2.4 patches, an STM32F4 body MCU, lens synth, TCG plugins |
| `WonderLantern_z7-qemu` | `qemu` | the Z7 C3.80 emulator |
| `WonderLantern_z8-qemu` | `qemu` | the Z8 emulator |
| `WonderLantern_z9-qemu` | `qemu` | the Z9 emulator (the base EXPEED 7 machine) |
| `WonderLantern_zr-qemu` | `qemu` | ZR: 4K HEVC Main10 and 6K R3D NE recorded inside the emulator; recording qualification |
| `XCQi_Nikon-1-custom-firmware` | `nikon-re` | Nikon 1 J5: MF peaking, 1 s interval, item unlocks — a small EXPEED platform |
| `XinmiaoZhao_NikonFirmwarePatch` | `nikon-mod-e7` | [EXT-CAM] Z8 C3.11 (637★): 3:2 open-gate N-RAW, desqueeze, ProRes/H.265, N-Log, pre-capture, pixel shift |
| `YCX81_fenestra-z8` | `nikon-mod-e7` | an emulation-only Fenestra Z8 C3.11 port (CC BY-NC-SA) |
| `YCX81_lut-to-np3` | `menu-lut` | an offline .cube → Nikon Flexible Color (.NP3) converter |
| `YCX81_z8-qemu` | `qemu` | the Z8 C3.11 emulator with native menus and simulated RAW live view |
| `aa2246740_projectricoh` | `pentax-ricoh` | a Ricoh project (context)* |
| `abaeyens_qemu-expeed` | `qemu` | Z6II with dual EXPEED 6; an H.264 encoder model at our address 0x24070000 — the basis of our virtual recorder |
| `adasngle_testmywatch` | `sdk` | iAnywhere Blue SDK 2.1.1 headers (the BT stack like the camera's ARM926; Confidential — constants only) |
| `ahonn_GRKit` | `pentax-ricoh` | native code from SD on the GR: live preview/overlays — a sample of on-screen drawing without firmware edits |
| `aiaadikari-glitch_coolpix-p600-re` | `coolpix` | COOLPIX P600 (Zoran COACH): XOR T1^T2^T3 bootstrapped from image padding; a brick post-mortem; RAW unlock |
| `alexhude_LeicaHacks` | `leica` | LeicaHacks — tools for the M series* |
| `alperkaganavci_nikon-raw-playback` | `raw-video` | a clean-room TICO RAW decoder for N-RAW (.R3D/.NEV) for FFmpeg — the Nikon raw-video format in the open |
| `andreasmalataras_D700-Manual-focus-Trap` | `nikon-re` | D700 trap focus: a Renesas H8SX sub-CPU, reversed release logic; the 'A=buttons/B=menus' layout |
| `arcanelantern_a1ii-open-gate-test` | `og-sony` | A1 II: the 'direct approach cannot work' lesson + the alternative 3x3 method |
| `arcanelantern_a6700-open-gate-test` | `og-sony` | APS-C 6192×4128 ≈ our sensor: a contrib port, window rules (start row mod 4, PDAF parity) |
| `arcanelantern_a7iii-open-gate-test` | `og-sony` | old BIONZ X: frontend-register bisection — methodologically our peek/poke world |
| `arcanelantern_a7iv-open-gate-test` | `og-sony` | the base kit (167★): designs/*.json, 5.7K@300Mbps I/P-only, 6.9K squeeze, 2-instruction HEVC, nrsoff |
| `arcanelantern_a7s-open-gate-test` | `og-sony` | A7S I (2014): a 2-byte code patch → 3:2 — the reference minimal path |
| `arcanelantern_a7siii-open-gate-test` | `og-sony` | the scaler-unit multiple-of-32 limit (4240→4224), 4224×2816 pixel-perfect |
| `arcanelantern_fx2-open-gate-test` | `og-sony` | the most complete pipeline: PAL 3840×2560@25p + up to 6528×4288, HEVC25, desqueeze menu, 46 KB PORT_NOTES, AGENTS.md |
| `arcanelantern_fx30-open-gate-test` | `og-sony` | APS-C video: the 5.7K state, cardspeed_apply (the V90 gate off), the v1→v2 lesson |
| `arcanelantern_zve1-open-gate-test` | `og-sony` | hevc25, burst80 (burst speedup), 4224×2816 pixel-perfect |
| `bionz-x-research` | `sony-re` | a6400: a QEMU+Unicorn platform; Mod Loader v2 (a 'Mods' tab), LogC3, RAM injection into im.elf |
| `blueicx_NikoZ8S` | `nikon-mod-e7` | NikoZ8S (scan context)* |
| `caioluders_gr3x-lain-edition` | `pentax-ricoh` | a GR IIIx 'lain edition' mod* |
| `charlatanshost_fp-codec-lab` | `sigma` | a Sigma fp codec lab |
| `chen001-design_nikon-z50-downloads` | `nikon-mod` | a Z50 downloads page (context)* |
| `cokeenet_zve10-qemu` | `sony-re` | a ZV-E10 QEMU with stock fw; a real brick rescued by a one-byte ld.so.preload edit |
| `cqkking_ricoh-gr4-4k-mod` | `pentax-ricoh` | a GR IV 4K mod (a relative of our ceiling problems) |
| `cqkking_ricoh-gr4-ai-af-mod` | `pentax-ricoh` | a GR IV AI-AF mod* |
| `cqkking_ricoh-gr4-hlg-mod` | `pentax-ricoh` | a GR IV HLG mod* |
| `cskx097986_nikon-d5300-firmware-patch` | `nikon-re` | D5300: NEF compression choice + 'Bypass RAW corrections' (star-eater off, band 600→372); [docs/pipeline.md](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/docs/pipeline.md) dissects the RAW pipeline |
| `daqwankoenig_nikon-coolpix-research` | `coolpix` | the renamed/expanded p510-research: a 'goals per model' methodology |
| `daqwankoenig_nikon-p510-research` | `coolpix` | COOLPIX P510 research (the predecessor of coolpix-research) |
| `derrickyau9_--_Hasselblad-X2DII-ADB-Enable` | `hasselblad` | enabling ADB on the X2DII* |
| `duart38_--_Hazel-firmware` | `hasselblad` | the 'Hazel' platform firmware (Hasselblad)* |
| `dwc3-reference-fragments` | `ref-fragments` | our DWC3 (USB) documentation fragments for reference |
| `ea_bosch_headunit_root` | `sdk` | root of a Bosch head unit on Milbeaut — a consumer example of the same chip |
| `ephowe_nikon-z8-halfpress-raw-precapture` | `nikon-mod-e7` | half-press RAW pre-capture on the Z8 (context)* |
| `fishcu_oly_fw_analysis` | `olympus` | Olympus firmware analysis (context)* |
| `flatpanda_om-emu` | `olympus` | an OM System emulator (context)* |
| `fujihack_fujihack` | `fuji` | Fujifilm (483★): USB read/write/exec, RTOS API headers, POSIX/graphics layers — RTOS-hook techniques |
| `gasdevmco_leica-m8-firmware` | `leica` | Leica M8 firmware* |
| `gerard662_nikon-picture-control-matcher` | `menu-lut` | a Picture Control matcher (host-side) |
| `gh-search-2026-11-20` | `scan-doc` | our service dump of the 11-20 search results |
| `gopro_OpenGoPro` | `gopro` | the official Open GoPro (protocol, not firmware) |
| `gr3x-fw-hack` | `pentax-ricoh` | a GR IIIx firmware hack (the Linux side) |
| `gueipul_--_sigma-fp-l-opengate-cinemod` | `sigma` | [EXT-CAM] open gate on a Milbeaut camera (Sigma fp L): 1:1/4:3/6:5 + 48/50p — the closest-by-silicon precedent |
| `haotiandi1011-lgtm_1dlut-z30-filters` | `menu-lut` | 1D-LUT filters on the Z30 (dual-side write from PC/camera) |
| `huwanduf_P7000-SCN-Firmware` | `coolpix` | a COOLPIX P7000 SCN firmware (pre-EXPEED era)* |
| `hypoxic_GP2-linux-4.19.124` | `gopro` | the official GP2 GPL kernel (4.19): Socionext drivers — GPIO/CLKSTOP/EXIU layouts of exactly our kinds |
| `hypoxic_gopro-HERO7` | `gopro` | HERO7 (GP1): the Linux-side DTB without display nodes (the RTOS owns them); the T-Kernel task list |
| `hypoxic_m16c-interface` | `gopro` | an M16C UART programmer (the GoPro coprocessor) |
| `i-am-shodan_PHDK` | `pentax-ricoh` | PHDK (Pentax dev kit?) (context)* |
| `i-am-shodan_PentaxFirmwareTool` | `pentax-ricoh` | a Pentax firmware tool (context)* |
| `iampaulc_open-camera-firmware` | `nikon-re` | a multi-brand RE toolkit (126 models): 23 Nikon DSLR nkpack CFW-FULL; per-model companions are not cloned |
| `iant4093_TruongStream` | `tools-host` | a universal webcam utility (tethering) |
| `icxnc1_nikon-z8-rust-builder` | `nikon-mod-e7` | a Rust Z8 patch-builder GUI with reproducible verification |
| `idontknownihil_gr3-film-mods` | `pentax-ricoh` | GR III film mods* |
| `jeromykovatana_opengate-studio` | `og-sony` | RAM-only open gate FX3/a7S III/ZV-E1: native 3:2 MP4 headers + the rtmd gyro track for Gyroflow |
| `jhihhe_Jhih-FilmLab` | `sigma` | 82 color recipes on the Sigma fp (fpSup) |
| `jpereiranet_nef-inject` | `tools-host` | Bayer mosaic synthesis and RAW injection into 14-bit NEF — test data for our emulator |
| `jr4qpv_rtk_kernel` | `tkernel` | T-Kernel 2.02 + T2EX on the Raspberry Pi (Pi 2 = Cortex-A7) — a live board of the same school |
| `keowu_--_sjcam` | `misc` | SJCAM firmware research* |
| `killsmm_m10v_multimedia_server` | `sdk` | a SC2000 SDK companion: the Linux-side media server |
| `killsmm_m10v_qt_host_controller` | `sdk` | a SC2000 SDK companion: the Qt host controller |
| `knowXD_--_nex7-firmware-research` | `sony-re` | NEX-7 (CXD4132) RE notes — Sony SoC genealogy |
| `koshiro_nikond750` | `nikon-re` | D750 research (context)* |
| `lachgil_sigma-fp-lab` | `sigma` | a Sigma fp lab |
| `lemonadesaltbagel_GR4-DOOM` | `pentax-ricoh` | DOOM on the GR IV |
| `lemonadesaltbagel_GR4-LUTSmith` | `pentax-ricoh` | a GR IV LUT smith |
| `lemonadesaltbagel_GR4-MonoUnlock` | `pentax-ricoh` | a GR IV Mono-profile unlock |
| `lemonadesaltbagel_GR4-XPanUnlock` | `pentax-ricoh` | GR IV XPanUnlock: a readout-window change — a relative of open gate |
| `leogenot_--_sony-a7m4-custom-firmware-open-gate` | `og-sony` | open gate in a rebuilt A7 IV firmware: an Open Gate menu item, ~300 Mbps at '100M', I/P-only |
| `linux-mainline-analogs-8d7fe988` | `linux` | 14 mainline files as a 'block dictionary': exynos fimd, rockchip/imx PLL, ti clkctrl, dw-mipi-dsi… |
| `linux-mainline-milbeaut` | `linux` | M10V mainline drivers: milbeaut-m10v.dtsi, clk/sdhci/hdmac/xdmac/usio/timer |
| `lukaj99_ticoraw` | `raw-video` | a clean-room bit-exact Rust decoder for HE/HE* NEF |
| `lukebaze_LeicaM8-mod` | `leica` | a Leica M8 mod* |
| `m10v_ca7_rtos` | `sdk` | the factory SC2000 SDK: SMP T-Kernel for CA7MPCore — our kernel reference (SYSCONF/T_CTSK/boot match format-for-format) |
| `m10v_mono` | `sdk` | the same SDK (linux-bsp/app; a full Windows checkout is impossible due to aux.c) |
| `ma1co_OpenMemories-Docs` | `sony-re` | the canonical Sony knowledge base: the SoC table (MB8AC102 = Milbeaut!), µITRON |
| `ma1co_Sony-PMCA-RE` | `sony-re` | the Sony USB service protocol: backup properties, dumps, apps — the scene's foundation |
| `masterflai_pmca-re-reloaded` | `sony-re` | an active Rust fork of PMCA-RE |
| `matheusbgodoi_--_sony-a6700-open-suite` | `og-sony` | an a6700 BIONZ XR engineering reference: COW-RAM mechanics, a 4-layer read-only backup |
| `matnetik_m11-firmware-notes` | `olympus` | M11 firmware notes (context)* |
| `missingno7_nevtoraw` | `raw-video` | a frame extractor for Nikon NEV raw video |
| `mouseos_nikon-coolpix-b500-research` | `coolpix` | B500: the `pc` debug console (enables UVC!) and EnableTest.txt — factory test modes; limits are software |
| `n3therlands_z7-qemu` | `qemu` | Z7: a QEMU overlay + a browser controller + a Bayer scene |
| `new-Beginner_nikon-z62-qemu` | `qemu` | a Z6 II emulator (duplicate naming) |
| `new-Beginner_z62-qemu` | `qemu` | a Z6 II emulator |
| `nightglasses_z7ii-qemu` | `qemu` | a Z7II emulator |
| `nils-fl_RicohGR` | `pentax-ricoh` | Ricoh GR (context)* |
| `nivag8899_olympus-em1m3-research` | `olympus` | OM-1 Mark III research (context)* |
| `noahengelking_nikon-d7500-firmware-notes` | `fw-container` | D7500 (EXPEED 5): **the same 3 global XOR tables across 15 bodies!**, the SHA1(body‖K8) digest, a module run in Unicorn |
| `novaglow577-arch_nikon-z9-0532` | `nikon-mod-e7` | Z9 0532 (scan context)* |
| `nsud-dev_ghidra-mn103` | `tools-host` | a Ghidra MN103 processor module — tooling for dissecting neighboring platforms |
| `nsud-dev_olympus-firmware-notes` | `olympus` | Olympus firmware notes (context)* |
| `ottokiksmaler_nx500_nx1_modding` | `misc` | the classic Samsung NX500/NX1 modding reference |
| `overscanindustries_koma` | `misc` | koma (scan context)* |
| `papepopa_d7200fw` | `live-access` | [EXT-CAM] D7200: HQ 64 Mbps, co64 >4 GiB, 9-hour clips; **PTP opcode 0x90D0 = a 384 MiB RAM peek from the live stock camera** |
| `radium-wang_ricoh-gr4-firmware-analysis-and-feature-expansion` | `pentax-ricoh` | GR IV firmware analysis: AMP memory, the factory menu, booting the stock kernel in QEMU |
| `ricoh-imaging_oss` | `pentax-ricoh` | the Ricoh GPL portal: GR IIIx/GR IV/K-3 III kernels (Stubby 1.00.1 + Linux 5.15 for GR IV — newer than our m10v_mono) |
| `rikardwallen_--_x1d-remote` | `hasselblad` | an X1D remote* |
| `s3lemming_z9-firmware-patch` | `nikon-mod-e7` | a Z9 patches upstream (found via PIPA12344) |
| `s3lemming_z9-qemu` | `qemu` | the s3lemming Z9 emulator |
| `scanfsec_--_cim-diffs-public` | `hasselblad` | public CIM diffs (X2D)* |
| `scanfsec_--_hasselblad-x-unleashed` | `hasselblad` | Hasselblad X 'unleashed'* |
| `sedirk_nikon-z-astro-firmware` | `nikon-mod` | Z-series astro firmware (Z6 Modified22): star-eater bypass, shutter to 900 s — the school for our EG1630 work |
| `simeonpilgrim_nikon-firmware-tools` | `fw-container` | the classic Nikon container decoder (DSLR generations) |
| `sony-zve10-gpl-2.02` | `sony-re` | the ZV-E10 2.02 GPL kernel (Linux 3.0.27): mach-cxd900x0 with FUJITSU/SOCIONEXT copyrights — kinship proven |
| `soralis0912_--_sony-a7cii-open-gate-test` | `og-sony` | a WIP A7C II kit (design format, offline checker) |
| `soralis0912_MB8AC031-CFW` | `sony-custom` | custom firmware based on MB8AC031 — the author also works on the Nikon Milbeaut line |
| `sputier_raw-net` | `tools-host` | a .NET NEF reader (tethering satellite) |
| `stubby-1.60.1` | `sdk` | the Socionext stubby bootloader for SC2000/GP1/M8M |
| `t2r05_fx30-senser-map` | `sony-re` | the FX30 Senser/Jiritsu command map + equal-length appFw product-flag patches |
| `terraseraph_nikon-remote` | `tools-host` | a Windows USB remote with live view — what their PTP pipeline can do |
| `tkernel` | `tkernel` | T-Kernel sources (the TRON Forum download) |
| `tokim25_nikon-z30-research` | `nikon-mod` | Z30 (our chip): a boot-loop report — a risk warning |
| `trolldbois_theta` | `pentax-ricoh` | Ricoh Theta S: SOFTUNE REALOS/ARM — the same OS as in the Z50 ARM926 block |
| `tron-forum_mtk3_bsp` | `tkernel` | the T-Kernel 3.0 BSP (a reference kernel) |
| `tron-forum_mtk3_bsp2` | `tkernel` | the T-Kernel 3.0 BSP rev.2 |
| `tron-forum_mtk3_ext_sec` | `tkernel` | the T-Kernel 3.0 Extension/Security specifications |
| `tron-forum_mtk3bsp2_samples` | `tkernel` | T-Kernel 3.0 BSP2 samples |
| `tron-forum_mtkernel_3` | `tkernel` | mtkernel 3 (µT-Kernel) sources |
| `tron-forum_t2ex` | `tkernel` | T2EX extension sources |
| `tron-forum_tkernel_2` | `tkernel` | T-Kernel 2.0 sources (the closest open relative of the camera's SMP T-Kernel 1.00.01) |
| `tylermcm_WonderLanternZ7` | `nikon-mod` | the old name of tylermcm/nikon-z7-extensions |
| `tylermcm_nikon-z7-extensions` | `nikon-mod` | Z7: pixel shift 4/8/16 hardware-verified (IBIS ≤0.15 px), card WAV sound, grids |
| `uben001_fp-ELZone-FalseColor-toggle-legends` | `sigma` | EL-Zone/False Color toggles on the Sigma fp |
| `waiw18_video-to-camera-mov` | `tools-host` | a 'PC video → camera-playable MOV' converter (verified on the Z5II) |
| `wjhrdy_fpl-modkit` | `sigma` | a Sigma fp modkit (Screen Flip etc.) |
| `wonder-lantern-z30` | `nikon-mod` | a clone of wonder-lantern-z30 under the old flat name |
| `wonder-lantern-z5` | `nikon-mod` | a clone of wonder-lantern-z5 (Z5 C1.50: histogram, zebras, grids, a module loader) |
| `wonder-lantern-z50-firmware` | `nikon-mod` | ha1vk: **a custom firmware for exactly the Z50 C2.60** — shutter sound (+22 KB hooks); the only Z50-specific project |
| `xiaoqingfeng0526_z62-qemu-lab` | `qemu` | a Z6 II emulator lab |
| `xioi_z6iifw_patch` | `nikon-mod` | a Z6 II patch framework |
| `xtd1145_z6ii-fw-lab` | `nikon-mod` | Z6 II fw lab: a QEMU scaffold, a web console, analysis scripts (29 patch packages) |
| `xulfr_om-firmware-atlas` | `olympus` | an OM firmware atlas (context)* |
| `xxxizum1kxxx_rev_k52s` | `misc` | REV K52S (scan context)* |
| `xyl-g_Nikon-Pill` | `nikon-mod-e7` | a native Z8 patch-builder GUI (SwiftUI + WinUI 3) |
| `youyli03_z5mod` | `nikon-mod` | Z5 C1.50: an SD module loader via MY MENU, shutter sound replacement, RAM logging |
| `yunhyok_pentax-k3ii-firmware-analysis` | `pentax-ricoh` | K-3 II firmware analysis (context)* |
| `yunhyok_pentax-k3iii-firmware-analysis` | `pentax-ricoh` | K-3 III: 'verified Socionext UART source' — Socionext UART confirmed |
| `yunhyok_pentax-q7-firmware-analysis` | `pentax-ricoh` | Q7 firmware analysis (context)* |
| `z5-qemu` | `qemu` | a z5-qemu clone under the flat name |
| `z6-qemu-ref` | `qemu` | a reference z6-qemu clone |
| `zhaoo_m10v` | `sdk` | GR III (zhaoo/m10v): word-checked guide hooks, trampolines, debugging — techniques we transferred into our builders |
| `zve10-2026-11-22` | `sony-re` | the ZV-E10 repo bundle from the 11-22 scan (the dino2048 toolkit, QEMU, languages etc.) |
| `zynqmp-regs-trm-md-usb3-fragments` | `ref-fragments` | our Zynq UltraScale+ TRM fragments (USB3) for reference |

*Total: 247 entries. Generated by [scripts/build_sources_index.py](../scripts/build_sources_index.py); after growing the mirror, extend the table and re-run it.*
