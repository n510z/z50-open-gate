# GitHub scan "nikon" (search pages 1–10) — what is new and what it gives us

[Русская версия](GITHUB-NIKON-2026-11-15.ru.md)

> Archival document. Original: Z:\proshivka\mv10\sources\GITHUB-NIKON-2026-11-15-RU.md, 2026-11-15.

Date: 2026-11-15. Source: `https://github.com/search?q=nikon&type=repositories&s=updated&o=desc`,
pages 1–10 (10 per page = **100 entries**; fetched with a single GitHub API query
`search/repositories?q=nikon&sort=updated&order=desc&per_page=100` — the same order and composition).
Raw JSON: `mv10/tmp/github-scan/p1.json`, the list extract: `mv10/tmp/github-scan/list1.txt`.

Method: all 100 entries reviewed manually (descriptions + structure + the README of every downloaded repo),
cross-checked against our set in [`mv10/sources/`](../sources-mirror-index.md) (35 repos at the time of the scan). Downloaded: **26 new
from the sample + 2 base repos found via links inside the sample** (WonderLantern/z9-qemu and
WonderLantern/Fenestra — the bases of the two top Z8 ports). Everything — `git clone --depth 1` into
`mv10/sources/<author>_<repo>`, per the existing convention. Nothing outside `mv10` was changed.

## 1. The main find: JKWTCN/z7ii-extensions — what we are doing, but on the Z7II and "hardware verified"

Native C extensions, **loaded automatically from the SD card** on the Nikon Z7II C1.70. A direct
parallel to our SNAKE.NKA/VDLAB, but far ahead in functionality — and most importantly **hardware
verified** (each item carries a "Hardware verified" status): framing grids with persistent settings,
histogram + virtual horizon on the LCD and in the EVF, rotation of the photo UI in portrait shooting,
photo zebras with 8 thresholds, **custom DISP pages** with native scrollable lists, focal-length display
for manual zooms, battery percentage over the frame, **video recording without the 29:59 limit**
(verified to 38:52 at 1080/60p), AF-zone shortcuts on 5 buttons via the stock Custom menu, an own
Wi-Fi submenu (region + 80 MHz AP).

Why it is valuable to us: they have `sdk/` (headers af_control, disp, disp_menu, battery_percent,
focal_length, config…) and `plugins/` (combined C files) — **a model of the functional-plugin architecture
and the SDK layer**, worth comparing with our `z50.h`/`app_api.h`, and a source of ideas for VDLAB plugins
(photo zebras, custom DISP pages, unlimited recording). The "SD card → autoload" approach confirms the
viability of our loader.

## 2. The second find: the Z8/Z9 (EXPEED 7) ecosystem — mature patchers and two independent emulators

| Repo (downloaded) | What it is | What it gives us |
|---|---|---|
| `WonderLantern_z9-qemu` (off-sample, base) | a Z9 QEMU emulator from which both Z8 machines were ported | the source machine of "real" EXPEED 7 — a reference for our QEMU plans |
| `WonderLantern_z8-qemu` | Z8 C3.11 QEMU 11.1.1: native menus, framebuffer/overlays, **NEF capture to a virtual NVMe/exFAT** | the "virtual card" technique and snapshots; compare with our approach to the card |
| `YCX81_z8-qemu` | an independent Z8 port of the same base + acceptance protocols | a second independent look at the same problems |
| `PIPA12344_Fenestra-Z8-C311-source` + `YCX81_fenestra-z8` + `WonderLantern_Fenestra` (base) | **Fenestra: a card-based plugin system** (WLM modules in `FENESTRA/` on the card, in-camera menus, an SDK, a Windows debug bench) | **a card plugin system + SDK** — the closest analogue of our NKA loader; the authors' warning "do not flash, brick risk" is heeded: we take ideas, not binaries |
| `XinmiaoZhao_NikonFirmwarePatch` (432★) | a Z8 C3.11 patch builder: **3:2 open-gate N-RAW, desqueeze, ProRes quality, H.265 bitrate tiers, LUT** + `verify.py` | a direct parallel of our MODES/OGT work: how "open gate" and bitrate tiers are presented in the Z8 menus; an independent check of bytes |
| `xyl-g_Nikon-Pill` | a GUI builder of Z8 patches from the two schemes (NikonFirmwarePatch / Fenestra) | an example of packaging patch tools for the user |

## 3. The third find: Z6III / Z6II — open gate 3:2 and the service protocol

| Repo | What it gives us |
|---|---|
| `RdWing_z63patch` (Z6III C2.01, emulator-only, DO_NOT_FLASH) | **[FX 3:2] 6048×4032 30p in the stock Frame size/frame rate menu** — how a REAL open-gate menu item is added (we went via PRM1/OGT1 on the Z50); plus ProRes gradations, H.265 tiers, S-Log3/Log3G10, anamorphic desqueeze. AGPL-3.0 — read, do not copy into binary artifacts |
| `Findefor_Z6ModKit` (Z6II C1.70) | the **service protocol** and the recovery boundaries after service sessions — a direct parallel of our 0x94FD/FE/FF channel; the document's evidence classes almost literally match our DEV-GUIDE (static/emulated/hardware-reported/inferred); the EG1850 module table with load base **0x10020000** — same as ours |
| `xtd1145_z6ii-fw-lab` (EG1850) | a "dual-core A15 + Cortex-M4" machine, a web bench, **PTP packet validation: the command table and empty stubs** (our S69/S70R dispatchers use the same technique), the dual-NOR layout + BootLoader |
| `xiaoqingfeng0526_z62-qemu-lab` | a self-contained set of QEMU 11.1.2 patches for the Z62/Z72: cold boot to the factory menu |
| `new-Beginner_z62-qemu` | Z6II QEMU: the original firmware + a virtual scene + a software ISP + **a Fenestra loader-only on ARM32** |
| `n3therlands_z7-qemu` | a Z7 machine with RAW/ISP/LCD research tools + a browser controller |
| `LORDHanashiro_nikon-z7ii-research` | an honest "N-Log 10-bit internally NOT proven" with an audit — a model of methodological discipline |

## 4. Firmware decryption / formats

| Repo | What it gives us |
|---|---|
| `LuoStickmin_D750-QEMU` | **the same decryption keys for the D3300/D850/D780 (the E6→E5→E4 graph)**, 12 flash layouts, M-core boot → TTBR0, a real IDA base 0x90020000 — for us the contract "EXPEED keys of one family" |
| `LuoStickmin_E4_HQ_VID` | a multi-model EXPEED 4 HQ-video patcher (D750 etc.), `keys/` kept separate from firmwares |
| `LuoStickmin_nikon-l-data` | the L container (Distortion Control Data): a 32-byte header, CRC16, XOR obfuscation, key recovery — cross-checked on 2.017/2.018 |
| `LuoStickmin_FAILED_RESEARCHING` | three directions with **negative evidence** (TIF/AVI/640×424) — saves us future dead ends |
| `AleLosco_OpenEXPEED-Nikon-D90-Firmware-Research` | D90: update packages, A/B images, flash/communications ~55% — early EXPEED, but the formats are shared |
| `alperkaganavci_nikon-raw-playback` | **a clean-room TICO RAW decoder of N-RAW (.R3D/.NEV) for FFmpeg** — the Nikon raw-video format in the open |
| `LuoStickmin_Nikon-Expeed-4-and-5-firmware-tool` | already had it — confirmed current in the sample (push 2026-11-15) |

## 5. Camera control over PTP (USB/Wi-Fi) — the neighbourhood of our bridge

| Repo | What it gives us |
|---|---|
| `terraseraph_nikon-remote` | a Windows USB remote: **live view**, shutter/aperture, AI hints — what their live-view pipeline does over PTP (our bridge can do it only "from inside" via VDLAB) |
| `AchooLuv_NikonLink` | Android PTP/IP: **4 MiB streaming chunks** over Wi-Fi (AP and STA) — a wireless control channel without MTP limitations; if we ever outgrow WPD — a ready protocol |
| `waiw18_video-to-camera-mov` | a converter of ordinary video into a MOV the camera **plays itself** (Z5II, 1080p59.94 H.265 PCM24) — a potential "feature for the Z50" via our bridge |
| `MJ-best_np3-lab` | a manager of Flexible Color (.NP3) recipes right on the SD — the NP3 format |
| `haotiandi1011-lgtm_1dlut-z30-filters` | writing own **1D LUTs into the Z30's calibration slots C1–C9 via a "private protocol"** without flashing — a relative of our SETTINGS experiments |

## 6. History / platform (T-Kernel relatives etc.)

| Repo | What it gives us |
|---|---|
| `Pinksert_D300-emulator-analysis` | full-system D300 (Fujitsu FR) emulation in pure Python + 18 drivers for the nikonhacker emulator — the same "uITRON world" our T-Kernel grew out of; A-section IO handling |
| `FreexFox_project-arcoiris` | a D300s v1.02 custom firmware: manual live view — a sample of pre-EXPEED-era patches |
| `XCQi_Nikon-1-custom-firmware` | J5: MF peaking, 1 s interval, item unlocks — a small EXPEED platform |

## 7. What to adopt specifically (intersection with our tasks)

1. **VDLAB/bridge**: z7ii-extensions and Fenestra have a mature SD-plugin architecture (SDK, plugins,
   activation menus). Cross-check our NKA API against their `sdk/*.h`; maybe add photo zebras/histogram/
   custom DISP pages to our screens following their pattern.
2. **Recording without the 29:59 limit** — the Z50 has a recording timer too; on the Z7II it was lifted
   in software and verified to 38:52 — find their patch point and look for the analogous one in ours.
3. **Open gate via the menu (Z6III [FX 3:2])** — an alternative to our PRM1 path: adding a row to the
   stock Frame size list. Compare with the 0x106459CC/OGT1 table.
4. **The service protocol (Z6II)** — cross-check their findings against our 0x94FD/0x94FE/0x94FF channel
   and S145–S148: their document about recovery after service sessions may explain the "clean"
   transaction-completion requirements.
5. **PTP/IP (Wi-Fi)** as a fallback channel if WPD/MTP becomes a bottleneck (4 MiB chunks).
6. **EXPEED keys are shared** (D750-QEMU, E4_HQ_VID) — for future integrity checks of our EG rebuilds.

## 8. The full inventory of the sample (100 entries, verdicts)

Legend: **✓dl** = downloaded today; **have** = already in mv10/sources; otherwise — the reason for rejection.

| # | Repo | Verdict |
|---|---|---|
| 1 | FocusPointsLrC/Focus-Points (580★) | a Lightroom plugin — off-target |
| 2 | AchooLuv/NikonLink | ✓dl — the PTP/IP Wi-Fi channel |
| 3 | LuoStickmin/Nikon-Expeed-4-and-5-firmware-tool | have |
| 4 | sa1to-asuka/Zync | a duplicate of the NikonLink theme (Flutter) — off-target |
| 5 | JKWTCN/z7ii-extensions | ✓dl — SD plugins, hardware verified (the main find) |
| 6 | LuoStickmin/E4_HQ_VID | ✓dl |
| 7 | Fish-yuS/z30nikon-price-monitor | a price monitor — off-target |
| 8 | Aspis0/phaseit-readers | ND2 microformats — off-target |
| 9 | Pinksert/D300-emulator-analysis | ✓dl |
| 10 | pingcheater/nikon_a-gps | A-GPS files — off-target |
| 11 | jhnnsrs/nd2-converter | off-target |
| 12 | ducklove/nikon-value | prices — off-target |
| 13 | AstroWimSara/SolarEclipseWorkbench | eclipse scripts — off-target |
| 14 | RdWing/z63patch | ✓dl — Z6III open gate 3:2 (emulator-only) |
| 15 | mohameddekzi/nikon-institute | a website — off-target |
| 16 | xtd1145/z6ii-fw-lab | ✓dl — the EG1850 machine + PTP stubs |
| 17 | carminegallina/NiwaCore-public | an RPi hub — off-target |
| 18 | WonderLantern/wonder-lantern-z5 | have |
| 19 | A2Sumie/NijiN.LiteBurstSuite | a RAW upscaler outside firmware — off-target |
| 20 | 969981/NikonConnect-Android | an empty clone — off-target |
| 21 | alperkaganavci/nikon-raw-playback | ✓dl — an N-RAW/TICO decoder |
| 22 | L-Mic/nikon-recipe-sidecar | empty — off-target |
| 23 | symeng4442/SZCrack | a crack dataset — off-target |
| 24 | terraseraph/nikon-remote | ✓dl — USB live view, Windows |
| 25 | ChrisZqaq/NiKConnect | empty — off-target |
| 26 | LuoStickmin/nikon-l-data | ✓dl |
| 27 | CowBug/nikon-z30-guide | guides — off-target |
| 28 | wchyumo2009/nikon | a metronome — off-target |
| 29 | KatsuraIwamoto/z-mount-product-database | a lens database — off-target |
| 30 | LuoStickmin/FAILED_RESEARCHING | ✓dl — negative evidence |
| 31 | lcqqhahaha-gif/nikon-refurb-sniper | prices — off-target |
| 32 | activexray/nkscan | film scanners — off-target |
| 33 | teoteo/focus-stack | microfocus — off-target |
| 34 | kuolas/raw-files | Rust RAW previews — off-target |
| 35 | tanyaflos76/OS_labs_Nikonova | coursework — off-target |
| 36 | 2kpurple/nikon-cloud-res | empty — off-target |
| 37 | darkgrade/darkgrade | an AI project — off-target |
| 38 | WonderLantern/wonder-lantern-z30 | have |
| 39 | xiaoqingfeng0526/z62-qemu-lab | ✓dl |
| 40 | kinyokun/sift | culling — off-target |
| 41 | gphoto/libgphoto2 (1427★) | NOT downloaded: a universal PTP library, enormous; our NikonUnlock+z50_ptp cover the PTP layer; we will return if we ever need foreign PTP code |
| 42 | AbroadUmedaShota/A0CameraStitcher | off-target |
| 43 | fuziki/lens-list | off-target |
| 44 | diydewey/scope-holds | reticles — off-target |
| 45 | khoimr11/Nikon-_-Report-B2C | empty — off-target |
| 46 | peterdepaola4/PeterPiper | ND2 — off-target |
| 47 | patchingfailed/...hotspot-ftp-transfer | FTP transfer — off-target |
| 48 | sergeymeng/AstroField | an astro app — off-target |
| 49 | AleLosco/OpenEXPEED-Nikon-D90-Firmware-Research | ✓dl |
| 50 | ldx-ckz/nikonikoni_blog | a blog — off-target |
| 51 | AdamRountrey/back-and-forth-releases | CT software — off-target |
| 52 | MarinChen99097/raw-editor | web RAW — off-target |
| 53 | Findefor/Z6ModKit | ✓dl — the Z6II service protocol |
| 54 | hurui200320/nsg | GPS hardware — off-target |
| 55 | dormail/NikonMicroscope | microscopes — off-target |
| 56 | 11OP-group/practice-Nikonorov_Roman | off-target |
| 57 | 11ly322/z5-fw-research | have |
| 58 | WonderLantern/z5-qemu | have |
| 59 | AmoghKumar/Python-microscope-valves | off-target |
| 60 | naharfg/protether-nx-android | off-target |
| 61 | abaeyens/qemu-expeed | have |
| 62 | AaronyfDesign/see-through-camera | watermarks — off-target |
| 63 | xyl-g/Nikon-Pill | ✓dl — a GUI builder of Z8 patches |
| 64 | JSAmedeo/camera-flight-check | off-target |
| 65 | QingSi1145/spektralab-...-patch | "AI-generated, unmaintained" — off-target |
| 66 | YCX81/fenestra-z8 | ✓dl |
| 67 | YCX81/z8-qemu | ✓dl |
| 68 | standinga/dark-sky-measurements | off-target |
| 69 | acta-lgtm/...persistence-case-zf | a TeX note — off-target |
| 70 | MJ-best/np3-lab | ✓dl |
| 71 | 1162107757/nikon-camera | empty — off-target |
| 72 | bp9889/shutterdex | guides — off-target |
| 73 | lcat2000/nikon1-zhtw-language-patch | language scripts for J5/V2 — low priority, not downloaded |
| 74 | XCQi/Nikon-1-custom-firmware | ✓dl |
| 75 | LuoStickmin/D780-QEMU | have |
| 76 | XinmiaoZhao/NikonFirmwarePatch (432★) | ✓dl — Z8 open-gate/ProRes/H.265 |
| 77 | haotiandi1011-lgtm/1dlut-z30-filters | ✓dl |
| 78 | PIPA12344/Fenestra-Z8-C311-source | ✓dl |
| 79 | ThomasHMD/retro-ingenierie-boitiers | film-look JPEG — off-target |
| 80 | LuoStickmin/D750-QEMU | ✓dl — E6→E4 keys shared |
| 81 | siamakenna/tmem-neuron-aligner | off-target |
| 82 | liuzhh1/z8-transfer | off-target |
| 83 | LORDHanashiro/nikon-z7ii-research | ✓dl — an honest N-Log audit |
| 84 | cwood1967/napari-nikon-nd2 | off-target |
| 85 | FreexFox/project-arcoiris | ✓dl |
| 86 | yunmin311/nikon-np3-recipes | recipes (a duplicate of np3-lab) — off-target |
| 87 | janerikl/photonloom | tethering — off-target |
| 88 | 18818474455/camera-connect-sdk | a closed mobile SDK — off-target |
| 89 | steemandavid/D3000-rocket-photography | ESP32 contraptions — off-target |
| 90 | n3therlands/n3therlands.github.io | a showcase — off-target (the machine downloaded separately) |
| 91 | n3therlands/z7-qemu | ✓dl |
| 92 | nikon1313/nikon1313.github.io | a VS Code theme — off-target |
| 93 | erik-sutton95/OpenZCine (69★) | a Z cinema mobile client — not downloaded: an API over the stock SDK, not needed for firmware work |
| 94 | 20Luisma/Nikoncoach | off-target |
| 95 | WonderLantern/z8-qemu | ✓dl |
| 96 | errchka/os_labs_Nikonova | coursework — off-target |
| 97 | GiacomoCunardi2005/AkeruOS | COOLPIX ARC700 — a different architecture — off-target |
| 98 | new-Beginner/z62-qemu | ✓dl |
| 99 | waiw18/video-to-camera-mov | ✓dl |
| 100 | angli339/NikonTiCtrl | microscopes — off-target |

Downloaded from the sample: **26**. Plus, via links from the sample (outside the top-100): `WonderLantern_z9-qemu`,
`WonderLantern_Fenestra` — both bases are named as primary sources in the READMEs of the downloaded repos.
[`mv10/sources/`](../sources-mirror-index.md) now holds 63 repos in total; `git clone --depth 1`, no binaries or firmware.

## 9. Licenses and boundaries

- `RdWing_z63patch` — **AGPL-3.0**: read/compare approaches only; do not port code into our
  artifacts without disclosing sources.
- `JKWTCN_z7ii-extensions`, `Findefor_Z6ModKit`, `new-Beginner_z62-qemu`, `xtd1145_z6ii-fw-lab`,
  `xiaoqingfeng0526_z62-qemu-lab`, `n3therlands_z7-qemu`, `LuoStickmin_*` — mostly MIT/GPL-2+:
  see the LICENSE in each.
- Fenestra: the authors explicitly warn — **do not flash the current versions and unverified forks**
  (brick risk). We take architectural ideas, not binaries.
- Nothing downloaded contains Nikon firmware or decryption keys (the authors practise
  "bring your own firmware"); our policy does not change.
