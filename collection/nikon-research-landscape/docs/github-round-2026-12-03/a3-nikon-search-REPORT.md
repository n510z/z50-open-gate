# A3 — GitHub "nikon" scan (sort=updated, pages 1–20 ≈ top-200) — report of 2026-12-03

[Русская версия](a3-nikon-search-REPORT.ru.md)

> Archival document. Original: [`Z:\proshivka\isledovania\2026-12-03-github-round\a3-nikon-search`](../../../workspace-archive/isledovania/2026-12-03-github-round/a3-nikon-search/REPORT-RU.md), 2026-12-03.

Sub-investigation A3 of the GitHub scan series of 2026-12-03. Project: Nikon Z50 firmware modification (EG C2.60, EXPEED 6 = Socionext Milbeaut M-10V / SC2000A, 2×Cortex-A7).

---

## 1. Method

- Search: `https://api.github.com/search/repositories?q=nikon&sort=updated&order=desc&per_page=100&page=1..2`
  — the equivalent of search pages 1–20 (the GitHub Search API returns at most 1000 results,
  the same first 200 entries in the same order). 2 requests instead of 20 pages — a saving of the rate limit (10 req/min).
- The `total_count` of the "nikon" query: **1998** repositories (1898 on 11-20, fewer still on 15.11). Growth of ~+100 in 2 weeks.
- Raw JSON: `raw/page1.json`, `raw/page2.json`. The full table with descriptions: **[a3-data-top200.md](a3-data-top200.md)**.
- The diff extract (141 new + 57 updated): [a3-new-and-updated.txt](a3-new-and-updated.txt).
- READMEs read for ~25 priority repos via `raw.githubusercontent.com/<owner>/<repo>/HEAD/README.md`
  (saved in `raw/readmes/`).
- Comparison base: the 11-22 top-100 ([github-top100-2026-11-22.txt](../snapshot-2026-11/github-top100-2026-11-22.txt)), the summaries
  [GITHUB-NIKON-2026-11-15.ru.md](../snapshot-2026-11/GITHUB-NIKON-2026-11-15.md) and
  [GITHUB-NIKON-2026-11-20.ru.md](../snapshot-2026-11/GITHUB-NIKON-2026-11-20.md) (Russian only), and an actual `ls mv10/sources` (~190 folders).
- **A caveat on "newness"**: the 11-22 list.txt covered only the top-100, so "✱NEW" = "absent from the 11-22 top-100",
  cross-checked against the 11-15/11-20 summaries and the sources folders. Positions 101–200 are automatically "new",
  but most of them are junk/coursework; there are few camera finds there, and all are dissected below.

Sample result: **200** entries, of which **141 ✱NEW** against 11-22, **57** with a changed pushed_at.
Flagged "firmware-relevant" by keywords: 92 (including false positives; ~35 manually confirmed).

| # | Repo (NEW = not in the 11-22 top-100, S = already in sources) | FW = firmware-relevant | Language | ★ | Pushed | Description (truncated) |
|---|---|---|---|---|---|---|
| 1 | `jeromeboivin/opencoolscan`NEW | FW | Rust | 0 | 2026-12-03 | Open-source Nikon Scan replacement for Linux: Rust driver and app for the Nikon Coolscan I |
| 2 | `papepopa/d7200fw`NEW | FW | Python | 0 | 2026-12-03 | Firmware patch tools and sources for the Nikon D7200 C 1.04 (HQ 64 Mbps, >4 GiB clips, lon |
| 3 | `ducklove/nikon-value` |  | Python | 1 | 2026-12-03 | 니콘 카메라/렌즈 eBay 중고 시세 트래커 |
| 4 | `Findefor/Z6ModKit`S | FW | Python | 0 | 2026-12-03 | Offline Nikon Z6 II C1.70 firmware research: video pipeline, service protocol, peripheral  |
| 5 | `tlambert03/nd2`NEW |  | Python | 82 | 2026-12-03 | Full-featured nd2 (Nikon NIS Elements) file reader for python. Outputs to numpy, dask, and |
| 6 | `kinyokun/sift` | FW | Rust | 33 | 2026-12-03 | Fast photo culling for JPEG, HEIF, RAW & Apple Photos: instant flipping from embedded prev |
| 7 | `LuoStickmin/D850-QEMU`S | FW | C | 0 | 2026-12-03 | Nikon D850 (EXPEED 5 / E5) firmware boot-chain validation prototype for QEMU |
| 8 | `llldy1012/NikonPatchBuilder-Windows`NEW | FW | C# | 0 | 2026-12-03 |  |
| 9 | `unclemate/nikon-df-recipe`NEW |  | Python | 0 | 2026-12-03 | Nikon DF recipe of NikonPC |
| 10 | `mommymommy0818-boop/nikoniko-notify`NEW |  | JavaScript | 0 | 2026-12-03 |  |
| 11 | `JKWTCN/z7ii-extensions`S | FW | C | 22 | 2026-12-03 | An open-source modular firmware extension framework for the Nikon Z7 II, bringing advanced |
| 12 | `xChipics2/Open-Liveview`NEW | FW | Python | 2 | 2026-12-03 | Free, open-source live view and camera control over USB for Canon, Nikon, Sony, Fujifilm,  |
| 13 | `WonderLantern/wonder-lantern-z30`S | FW | Python | 342 | 2026-12-03 | Source-based Nikon Z30 C 1.20 firmware extensions and patch tools |
| 14 | `amandagibson/35mm`NEW |  | HTML | 0 | 2026-12-03 | film photography, unedited /  Berlin · Stockholm · Södermalm / Shot on Kodak Portra 400, C |
| 15 | `huangsam/photohaul` |  | Java | 84 | 2026-12-03 | Effortless photo management 📸 |
| 16 | `baigeili341-dev/Nikon_filmlike_looks`NEW |  | - | 1 | 2026-12-03 | 尼康相机专用的胶片模拟自定义优化校准 |
| 17 | `iampaulc/open-camera-firmware`NEW | FW | JavaScript | 34 | 2026-12-03 | Modular, zero-dependency reverse-engineering & modding toolkit for Panasonic Lumix, Leica, |
| 18 | `A2Sumie/NijiN.converters`S | FW | - | 4 | 2026-12-03 | Firmware releases & Android ConvMan for BORYOZA Sony E-to-Nikon Z converters / QQ群: 161717 |
| 19 | `iampaulc/nikon-df-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 20 | `iampaulc/nikon-d810a-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 21 | `iampaulc/nikon-d810-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 22 | `iampaulc/nikon-d800e-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 23 | `derinruzgar59-maker/nikon-nx-studio`NEW |  | HTML | 0 | 2026-12-03 | Nikon NX Studio: RAW Edit and Organize Workflow for Windows Photographers |
| 24 | `iampaulc/nikon-d800-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 25 | `iampaulc/nikon-d750-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 26 | `iampaulc/nikon-d7200-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 27 | `iampaulc/nikon-d7000-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 28 | `iampaulc/nikon-d610-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 29 | `iampaulc/nikon-d600-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 30 | `iampaulc/nikon-d5500-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 31 | `iampaulc/nikon-d5300-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 32 | `iampaulc/nikon-d5200-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 33 | `iampaulc/nikon-d5100-firmware-tools`NEW | FW | - | 0 | 2026-12-03 |  |
| 34 | `goldkiss2010-ai/nikon-z70-page-analysis`NEW |  | Python | 0 | 2026-12-03 |  |
| 35 | `JSAmedeo/camera-flight-check` |  | JavaScript | 0 | 2026-12-03 | Camera pre-flight utility - daily station readiness check (Canon/Nikon tethered calibratio |
| 36 | `tylermcm/nikon-z7-extensions`NEW | FW | Python | 12 | 2026-12-03 | Experimental firmware extensions for the original Nikon Z7 (C 3.80): pixel shift, shutter  |
| 37 | `onkelchentobi/Foto-RAW` | FW | HTML | 0 | 2026-12-03 | 📸 Installation-free RAW-to-DNG converter & developer (v0.92 Beta) for your browser (Chrome |
| 38 | `fuziki/lens-list` |  | TypeScript | 0 | 2026-12-03 | A web app that visualizes lens lineups (Nikon Z, Sony E, Canon RF mounts) along a focal le |
| 39 | `Fish-yuS/z30nikon-price-monitor` |  | Python | 0 | 2026-12-03 |  |
| 40 | `QuentinCrane/Nikonix`NEW |  | - | 0 | 2026-12-03 |  |
| 41 | `cfelicio/ScanSieve`NEW |  | Python | 0 | 2026-12-03 | Local-first 16-bit film scan processor for Nikon Coolscan (.NEF), Epson flatbeds, VueScan  |
| 42 | `terudoru/z7_presets`NEW |  | Python | 0 | 2026-12-03 | Nikon Z7 Picture Controls and Lightroom / Camera Raw presets |
| 43 | `SomethingObvious/viewfinder` |  | Rust | 0 | 2026-12-03 | Free webcam app that turns a Canon EOS Rebel T3 or another EOS, Nikon or Sony camera into  |
| 44 | `JaggedJax/Koni-Connect`NEW | FW | Kotlin | 0 | 2026-12-03 | Access Nikon camera photos from android wirelessly |
| 45 | `alandolt/faro-aoki` |  | Python | 0 | 2026-12-03 | Aoki lab microscopes (Olympus IX83 CSU + unit 2, Nikon Ti2-E) for faro |
| 46 | `peterdepaola4/PeterPiper` | FW | Python | 0 | 2026-12-03 | Single-cell fluorescence time courses from Nikon .nd2 movies: click cells, track every ROI |
| 47 | `andreasmalataras/D700-Manual-focus-Trap`NEW | FW | Python | 1 | 2026-12-02 | Trap focus (manual focus) firmware patch for the Nikon D700, A 1.04 / B 1.03 |
| 48 | `CowBug/nikon-z30-guide` |  | HTML | 5 | 2026-12-02 | 尼康 Nikon Z30 双镜头摄影实战典藏馆（8 卷典藏 · 每日自动更新全集） |
| 49 | `FocusPointsLrC/Focus-Points` |  | Perl | 582 | 2026-12-02 | Plugin for Lightroom to show which focus point was active in the camera when a photo was t |
| 50 | `daniki1312-alt/NIKON-LIVE-CONTROL`NEW |  | C# | 0 | 2026-12-02 |  |
| 51 | `pingcheater/nikon_a-gps` |  | Python | 2 | 2026-12-02 | A-GPS File required for quick GPS fix on Nikon D5300 and COOLPIX P900. Unofficial project, |
| 52 | `daqwankoenig/nikon-coolpix-research`NEW | FW | C | 1 | 2026-12-02 | Open research and preservation project for Nikon COOLPIX firmware and hardware, with one s |
| 53 | `l453rp0mm35/AS4RAW`NEW | FW | Python | 1 | 2026-12-02 | Converts raw survey files of total stations and GNSS receivers - Leica GSI/IDX, Sokkia SDR |
| 54 | `iant4093/TruongStream`S |  | Rust | 1 | 2026-12-02 | Free Universal MacOS/Windows webcam utility for Canon, Sony, Nikon, and Fujifilm cameras. |
| 55 | `darkgrade/darkgrade` |  | TypeScript | 36 | 2026-12-03 | Local-first AI for creative pros |
| 56 | `gphoto/libgphoto2` |  | C | 1439 | 2026-12-02 | The libgphoto2 camera access and control library. |
| 57 | `iampaulc/nikon-d5000-firmware-tools`NEW | FW | - | 0 | 2026-12-02 |  |
| 58 | `iampaulc/nikon-d4s-firmware-tools`NEW | FW | - | 0 | 2026-12-02 |  |
| 59 | `iampaulc/nikon-d4-firmware-tools`NEW | FW | - | 0 | 2026-12-02 |  |
| 60 | `iampaulc/nikon-d3s-firmware-tools`NEW | FW | - | 0 | 2026-12-02 |  |
| 61 | `iampaulc/nikon-d3300-firmware-tools`NEW | FW | - | 0 | 2026-12-02 |  |
| 62 | `iampaulc/nikon-d3200-firmware-tools`NEW | FW | - | 0 | 2026-12-02 |  |
| 63 | `iampaulc/nikon-d3100-firmware-tools`NEW | FW | - | 0 | 2026-12-02 |  |
| 64 | `iampaulc/nikon-d300s-firmware-tools`NEW | FW | - | 0 | 2026-12-02 |  |
| 65 | `iampaulc/nikon-a-firmware-tools`NEW | FW | - | 0 | 2026-12-02 |  |
| 66 | `zUrp-Astronomics/Maelstrom`NEW | FW | C | 5 | 2026-12-02 | APS-C cooled astronomical camera, with Nikon D40 CCD sensor |
| 67 | `40gunter-ai/Nikon-Z50II`NEW |  | HTML | 0 | 2026-12-02 | Nikon Z50 II Fotohulp |
| 68 | `kuolas/raw-files` | FW | Rust | 1 | 2026-12-02 | Pure-Rust camera RAW library. Extracts embedded JPEG previews from Nikon NEF and Sony ARW  |
| 69 | `b-z/Nikon-Recipes-to-LR-Profiles`NEW |  | Python | 22 | 2026-12-02 | NRLR (Nikon Recipes to LR Profiles): Nikon Imaging Cloud recipes as adjustable Lightroom a |
| 70 | `shenjiayi692-maker/shutter-count`NEW | FW | JavaScript | 0 | 2026-12-02 | Read a camera's shutter count from one original photo (Nikon, Sony, Pentax, Fujifilm, Cano |
| 71 | `WonderLantern/z30-sapp`NEW | FW | - | 3 | 2026-12-02 | Bare-metal SAPP.BIN for Nikon Z30 (LCD bring-up from NOR BootLoader) |
| 72 | `ciwasaki92-spec/nikoniko-shokutaku-club`NEW |  | CSS | 0 | 2026-12-02 |  |
| 73 | `WonderLantern/wonder-lantern-z5`S | FW | Python | 46 | 2026-12-02 | Nikon Z 5 C 1.50 extensions: custom shutter sound, histogram with level, grid styles, phot |
| 74 | `WonderLantern/z5-sapp-rescue`NEW | FW | - | 3 | 2026-12-02 | Nikon Z 5: repair a broken MAIN firmware without opening the camera, via the boot loader's |
| 75 | `xioi/z6iifw_patch`NEW/S | FW | C | 6 | 2026-12-02 | An open-source custom firmware extension framework for the Nikon Z6 II, enabling new featu |
| 76 | `11ly322/nextz5-fw`NEW | FW | Python | 6 | 2026-12-02 | Nikon Z 5 (EXPEED 6) firmware container research: format, KDF, tooling |
| 77 | `piedecave/nikon-live-meter` |  | HTML | 0 | 2026-12-02 | Web App esposimetro Nikon Z6 III |
| 78 | `mistychirp/nikon-theme-kit`NEW |  | Python | 0 | 2026-12-02 |  |
| 79 | `n3therlands/n3therlands.github.io`NEW | FW | HTML | 0 | 2026-12-02 | Emulate an experimental Nikon Z7 research machine in QEMU with browser control and a Bayer |
| 80 | `Iwasaki-Sako/NikonFG20`NEW |  | TypeScript | 0 | 2026-12-02 | App for my Nikon |
| 81 | `gr3enk/dusklapse`NEW |  | Rust | 1 | 2026-12-01 | Holy-grail timelapse control for networked cameras |
| 82 | `MJ-best/np3-lab`S | FW | TypeScript | 6 | 2026-12-01 | Unofficial Mac app for Nikon Z Flexible Color recipes (.NP3). Insert your SD card to manag |
| 83 | `davejay95/stretch-response-figures`NEW |  | Python | 0 | 2026-12-01 | Finds the stretch-activated neuron in Nikon ND2 calcium recordings (baseline, held stretch |
| 84 | `abaeyens/qemu-expeed`NEW/S | FW | C | 7 | 2026-12-01 | QEMU emulator of the Nikon Z 6II camera and its double Expeed 6 SoC |
| 85 | `mohameddekzi/nikon-institute`NEW |  | HTML | 0 | 2026-12-01 | Nikon Institute website |
| 86 | `cagfriend/nikon-z-remote`NEW |  | Java | 0 | 2026-12-01 | Android USB and Wi-Fi remote for Nikon Z cameras, with PTP/PTP-IP protocol and development |
| 87 | `jgirstmair/Convertodon`NEW |  | Python | 0 | 2026-12-01 | Convertodon is a Python/Tkinter tool that converts Zeiss CZI, Nikon ND2 and Luxendo micros |
| 88 | `WonderLantern/z5-qemu`NEW/S | FW | C | 5 | 2026-12-01 | Experimental Nikon Z5 C 1.50 QEMU machine and UI research tools |
| 89 | `lcqqhahaha-gif/nikon-refurb-sniper`NEW |  | Python | 0 | 2026-12-01 |  |
| 90 | `Narrowcat/FReLIT-CMOS`NEW | FW | C# | 3 | 2026-12-01 | One physical sensor. Multiple logical cameras. Non-destructive RAM firmware for programmab |
| 91 | `AbroadUmedaShota/A0CameraStitcher`NEW |  | C++ | 0 | 2026-12-01 | Windows tool for Nikon D750 dual-camera A0 planar capture and stitching |
| 92 | `PIPA12344/Fenestra-Z8-C311-source`S | FW | C | 18 | 2026-12-03 | Public source for the Fenestra Nikon Z 8 C3.11 port, SDK, modules and build tools. |
| 93 | `aiaadikari-glitch/coolpix-p600-re`NEW | FW | Python | 2 | 2026-12-01 | Nikon COOLPIX P600 firmware reverse engineering: decryption, Zoran Inflater decoder, RAW ( |
| 94 | `PuzzleFF/zfc-patchkit`NEW/S | FW | Python | 14 | 2026-12-01 | Nikon Z fc firmware patchkit: camera-verified feature patches, reproducible from the offic |
| 95 | `PuzzleFF/zfc-shutter-converter`NEW | FW | HTML | 0 | 2026-12-01 | Offline browser tool to convert audio into Nikon Z fc custom firmware shutter WAVs (8 kHz  |
| 96 | `969981/Nikon-Recipes`NEW |  | - | 1 | 2026-12-01 |  |
| 97 | `MarcoMartinezC/EE513Project1`NEW |  | HTML | 0 | 2026-11-30 | EE 513 Project 1, Nikon Z50 Camera Characterization |
| 98 | `billy-ngo/phase-fluor-microscopy-tool`NEW |  | Python | 0 | 2026-11-30 | Desktop app that turns Nikon .nd2 phase and fluorescence timelapses into videos, TIFF fram |
| 99 | `erik-sutton95/OpenZCine` |  | Swift | 75 | 2026-11-30 | open source iOS and Android app for controlling and monitoring the Nikon Z cinema line. |
| 100 | `Ackermancxy/z8-negative-auto`NEW | FW | C | 1 | 2026-11-30 | In-camera color negative inversion and 3D LUT management for Nikon Z8 Fenestra |
| 101 | `jeiang/overshoot` | FW | Zig | 0 | 2026-11-30 | iPhone camera app that emulates a 2012 Canon PowerShot and a 2007 Nikon Coolpix |
| 102 | `IEHSoftLabs-d-o-o/NikonCamera`NEW |  | C# | 0 | 2026-11-30 | Program for taking pictures with Nikon cameras for ArianaLab |
| 103 | `LuoStickmin/E4_HQ_VID`S | FW | Python | 1 | 2026-11-30 | EXPEED 4 DSLR multi-model HQ video bitrate and menu-label patcher |
| 104 | `h4534470-cell/nikoniko`NEW |  | HTML | 0 | 2026-11-30 | ニコニコ |
| 105 | `18818474455/camera-connect-sdk` |  | - | 11 | 2026-11-30 | Pro-grade USB camera connectivity SDK for mobile — Canon, Sony, Nikon, Panasonic. Sub-1.5s |
| 106 | `South-Bridge/z8-single-point-subject-detection`NEW | FW | Python | 2 | 2026-11-30 | Unofficial Nikon Z8 C3.11 patch: subject detection in Single-point AF, AF box + detection  |
| 107 | `nikonura/about_nikonura`NEW |  | - | 0 | 2026-11-30 |  |
| 108 | `LuoStickmin/Nikon-Expeed-4-and-5-firmware-tool`S | FW | Python | 12 | 2026-11-30 | Firmware unpacking and analysis for Nikon Expeed 4/5 DSLRs (D750, D810, etc.), building on |
| 109 | `YCX81/nikon-slot-manager` | FW | HTML | 1 | 2026-11-30 | Single-file offline browser manager for Nikon Fenestra memory card Picture Control slots ( |
| 110 | `YCX81/lut-to-np3`S |  | HTML | 13 | 2026-11-30 | Offline .cube LUT to Nikon Flexible Color (.NP3) Picture Control converter / 尼康云创 .NP3 离线  |
| 111 | `LuoStickmin/D780-QEMU`NEW/S | FW | C | 0 | 2026-11-30 | Nikon D780 (EXPEED 6 / E6) firmware research prototype for QEMU 11.1.0: overlay machine, E |
| 112 | `Nikonus/Nikonus`NEW |  | - | 4 | 2026-11-30 |  |
| 113 | `Plena258/Plena258-NIKON-Z6-BIN-restore`NEW |  | - | 1 | 2026-11-30 | 针对网络上尼康Z6破解固件无法使用机内网络连接的问题做了修改 |
| 114 | `sa1to-asuka/Zync` |  | Dart | 5 | 2026-11-30 | Zync is an open-source Flutter application built around a focused workflow for Nikon Z-ser |
| 115 | `samumalol/PhotoGENicImport`NEW |  | JavaScript | 0 | 2026-11-30 | Shot-by-shot camera coach: Nikon + iPhone prototype with a Python backend and React web pr |
| 116 | `n3therlands/z7-qemu`NEW/S | FW | C | 0 | 2026-11-30 | Emulate a Nikon Z7 research machine with a QEMU overlay and browser controller, running yo |
| 117 | `nikon1313/nikon1313.github.io`NEW |  | HTML | 0 | 2026-11-29 | Transform VS Code into floating rounded islands with native macOS and Windows 11 glass blu |
| 118 | `WonderLantern/wonder-lantern-z7`NEW | FW | Python | 3 | 2026-11-29 | Nikon ℤ 7 C 3.80 extensions: custom grid styles, virtual horizon type, etc. Bring your own |
| 119 | `Desktop-Tooling/nikon-camera-bridge`NEW |  | JavaScript | 0 | 2026-11-29 | Webcam Bridge for Nikon: use your Nikon USB webcam in Zoom, Teams, or OBS as a virtual cam |
| 120 | `sergdruzhynin/nikon-d5200`NEW |  | HTML | 0 | 2026-11-29 |  |
| 121 | `sourcekatsudon/Youtube-nikoniko-danmaku`NEW |  | - | 0 | 2026-11-29 |  |
| 122 | `harrymings/NFView` |  | Python | 1 | 2026-11-29 | A fast Windows preview and photo review app for Nikon RAW (NEF) files. |
| 123 | `sedirk/nikon-z-astro-firmware`S | FW | Python | 7 | 2026-11-29 | Nikon Z-Series Astro RAW, Star-Eater Bypass & Extended Shutter Firmware Suite (Currently s |
| 124 | `githintz/Nikon-transfer`NEW |  | Kotlin | 0 | 2026-11-29 |  |
| 125 | `cskx097986/nikon-d5300-firmware-patch`NEW | FW | Python | 0 | 2026-11-29 | Firmware patch for the Nikon D5300 (C 1.03): NEF compression choice and a switch that bypa |
| 126 | `AchooLuv/NikonLink`S |  | Kotlin | 13 | 2026-11-29 | 尼康图传 NikonLink：尼康 Z 系列相机的无线图传，支持实时取景、点屏对焦、遥控快门、间隔拍摄。简单易用 · 稳定连接 · 极速传图 · 全功能遥控，SnapBridge  |
| 127 | `acta-lgtm/nikon-z-display5-persistence-case-zf` | FW | TeX | 1 | 2026-11-29 | Analysis of Nikon Z f Info-display state transitions and persistence behavior. |
| 128 | `waiw18/video-to-camera-mov`NEW/S |  | Python | 1 | 2026-11-29 | 把普通电脑视频转成尼康相机能直接播放的 MOV（验证机型：Nikon Z5II） |
| 129 | `xtd1145/z6ii-fw-lab`NEW/S | FW | C | 2 | 2026-11-29 | Nikon Z6 II firmware lab: QEMU machine scaffold, web console, analysis scripts (no firmwar |
| 130 | `WonderLantern/z63-qemu`NEW | FW | Go | 22 | 2026-11-29 | emulator for nikon z6iii |
| 131 | `YCX81/z8-qemu`S | FW | C | 10 | 2026-11-29 | Experimental Nikon Z8 C3.11 QEMU emulator with native menus and simulated RAW live view; s |
| 132 | `YCX81/fenestra-z8`S | FW | C | 5 | 2026-11-29 | Emulation-only Fenestra port for Nikon Z8 C3.11. CC BY-NC-SA 4.0 with photography permissi |
| 133 | `nozamdavid/nikon-timelapse-system`NEW |  | Python | 0 | 2026-11-28 |  |
| 134 | `animeemorave/nikonenkoegor-docker-lab10`NEW |  | Dockerfile | 0 | 2026-11-28 |  |
| 135 | `AaronyfDesign/see-through-camera`NEW |  | C | 2 | 2026-11-28 | Composite your photo into a Nikon camera's rear LCD with EXIF info — a client-side waterma |
| 136 | `xyl-g/Nikon-Pill`S | FW | Swift | 2 | 2026-11-28 | 💊 Native desktop firmware patch builder for Nikon Z8 (C 3.11) — SwiftUI (macOS) + WinUI 3  |
| 137 | `Querybuild/nikon-nx-studio-2026`NEW | FW | Rust | 326 | 2026-11-28 | Nikon Nx Studio 2026 for Windows 10/11. Edits and organizes RAW photos from Nikon cameras, |
| 138 | `Anasshlaibi/nikon-zr-opengate-lab`NEW | FW | Python | 4 | 2026-11-28 |  |
| 139 | `vzloy/Intelligent-Microscopy`NEW |  | - | 0 | 2026-11-28 | Structured microscope reference files for LLM-assisted experiment planning in bioimaging a |
| 140 | `VanyaNikonorov/SII_labs_Nikonorov_IVTIIbd-41`NEW |  | Python | 0 | 2026-11-28 | Nikonorov I., IVTIIBd-41 |
| 141 | `Pinksert/D300-emulator-analysis`S | FW | Python | 2 | 2026-11-28 | Function-level emulation of the Nikon D300 main CPU firmware (Fujitsu FR, B-section): disp |
| 142 | `nikowong8221-png/niko-`NEW |  | - | 0 | 2026-11-28 | Nikon |
| 143 | `metril/nikon-camera-control`NEW |  | Python | 1 | 2026-11-28 | Web controller for the Nikon D500 over USB: live view, capture, time-lapse, bracketing, fo |
| 144 | `andreasmalataras/D3S-Manual-focus-Trap`NEW | FW | Python | 0 | 2026-11-28 | Nikon D3S custom firmware: trap focus for manual-focus lenses |
| 145 | `mazls/lumio`NEW |  | C# | 3 | 2026-12-01 | A modern, touch-optimized photobooth software for Windows, Linux & Android. Built for part |
| 146 | `ldx-ckz/nikonikoni_blog`NEW |  | Astro | 2 | 2026-11-27 | A personal blog |
| 147 | `2kpurple/nikon-cloud-res`NEW |  | JavaScript | 0 | 2026-11-27 |  |
| 148 | `XinmiaoZhao/NikonFirmwarePatch`S | FW | Python | 637 | 2026-11-27 | Experimental Nikon Z8 C 3.11 firmware patch builder: 3:2 open-gate N-RAW, desqueeze, ProRe |
| 149 | `iAlias/ReflexMaster`NEW |  | Vue | 0 | 2026-11-27 | Corso di fotografia reflex Canon e Nikon, 19+ lezioni con diagrammi SVG originali |
| 150 | `errchka/os_labs_Nikonova`NEW |  | C | 0 | 2026-11-27 | All Operating Systems lab assignments by Nikonova A., M8O-208BV-25 |
| 151 | `wchyumo2009/nikonmetronome`NEW |  | Java | 0 | 2026-11-27 |  |
| 152 | `nikonotex/nikonote`NEW |  | TypeScript | 0 | 2026-11-27 | a markdown notebook |
| 153 | `teoteo/focus-stack` | FW | Python | 1 | 2026-11-27 | Focus stacking on the microscope from macOS: myFocuserPro2 or Ardufocus focuser + Nikon/Ca |
| 154 | `UtopiaXC/UtopiaNikon`NEW |  | Dart | 0 | 2026-11-27 | A Cross-Platform Wi-Fi Controller for Nikon D-Series DSLR Cameras. |
| 155 | `brinchj/astrostacker`NEW |  | Rust | 0 | 2026-11-27 | Custom astro stacker for my Nikon camera and amateur hobby photos |
| 156 | `xibie111/Leica-M9-For-Nikon`NEW |  | C | 0 | 2026-11-27 | 尼康 NEF 照片的徕卡 M9 风格本地处理工具，支持全尺寸输出、图形界面与批量队列。模型及原有渲染管线来源见 README。 |
| 157 | `xDuyHoangg/nikon-d7000-vietnamese`NEW | FW | Python | 1 | 2026-11-27 | Nikon D7000 Firmware v1.05 Vietnamese Localization, 36px Bitmap Font Generator, Anti-Brick |
| 158 | `Nikon59/Nikon59` |  | - | 0 | 2026-11-27 |  |
| 159 | `Cooljoes/PixelBridge`NEW |  | Swift | 11 | 2026-11-26 | A wireless camera transfer prototype for iPhone and iPad. Discover cameras over Bluetooth, |
| 160 | `missingno7/nevtoraw`S | FW | C++ | 0 | 2026-11-26 | Raw photos extractor from Nikon NEV raw video |
| 161 | `Nikonikotee/Nikonikotee.github.io`NEW |  | HTML | 0 | 2026-11-26 |  |
| 162 | `LuoStickmin/nikon-l-data`NEW/S | FW | Python | 0 | 2026-11-26 | Nikon L firmware (Distortion Control Data) research: container format, CRC16, XOR obfuscat |
| 163 | `activexray/nkscan` |  | Rust | 71 | 2026-11-26 | Cross-platform, performant driver for Nikon (coolscan) film scanners |
| 164 | `HugoDijkstra/picture-control-studio`NEW |  | Python | 0 | 2026-11-25 | Design Nikon Picture Controls (.NP2/.NCP) — film looks, RAW preview, SD-card install. Buil |
| 165 | `jhnnsrs/nd2-converter` |  | Python | 0 | 2026-11-25 | Converts Nikon ND2 files into mikro datasets natively, with NIS-Elements' own metadata (Ar |
| 166 | `LuoStickmin/D750-QEMU`S | FW | Python | 2 | 2026-11-25 | D750 firmware research: QEMU validation prototype (M0), LCD dump, 1080p 64/60 Mbps bitrate |
| 167 | `nikon0iT/nikon0iT`NEW |  | - | 0 | 2026-11-25 | Niko Polis public GitHub profile |
| 168 | `nikon0iT/nikon0it.github.io`NEW |  | HTML | 0 | 2026-11-25 | Official public profile for Niko Polis |
| 169 | `frenkees/NEF_Galerie`NEW |  | Python | 0 | 2026-11-25 | Z NEF souborů vytvoří jeden HTML soubor pro výběr fotek klientem (PC i Android). Python +  |
| 170 | `tanyaflos76/OS_labs_Nikonova`NEW |  | C | 0 | 2026-11-25 |  |
| 171 | `foertsch/muscle-section-quant`NEW |  | Python | 0 | 2026-11-25 | Whole-section quantification of mouse muscle histology in Nikon ND2 scans: dystrophin per  |
| 172 | `mouseos/nikon-coolpix-b500-research`NEW |  | Python | 0 | 2026-11-25 | Nikon COOLPIX B500 ファームウェア (V1.5) の構造とコードの調査記録 |
| 173 | `phanxuanquang/Adobe-Camera-Profiles-Unlocker`NEW | FW | C# | 170 | 2026-11-25 | Unlock Fujifilm, Canon, Nikon and other brands' camera profiles for your camera in Adobe L |
| 174 | `Origami-Forever/nikon-z50-3x3-grid`NEW | FW | Python | 1 | 2026-11-25 | Nikon Z50 C 2.60 data-only 3x3 framing-grid patch tooling; no firmware binaries included |
| 175 | `hpfdentalsolutions/hpf-photoflow`NEW | FW | - | 0 | 2026-11-25 | Dental photography workflow. Clinical photography without friction: from the Nikon camera  |
| 176 | `Axel051171/dng-channel-tool`NEW |  | Python | 2 | 2026-11-25 | All-in-one color channel swap, IR photography toolkit, and universal camera preset convert |
| 177 | `lukaj99/ticoraw`S |  | Rust | 2 | 2026-11-24 | Clean-room, bit-exact Rust decoder for Nikon High Efficiency (HE/HE*) NEF raw files — into |
| 178 | `warmingsmile/nikon_link`NEW |  | Kotlin | 0 | 2026-11-24 |  |
| 179 | `pfyhr/ls50-scan`NEW |  | Python | 0 | 2026-11-24 | Command-line scanning for the Nikon Coolscan LS-50 on macOS: auto-cropped strips, raw 14-b |
| 180 | `AWOD-Team/awod-dataset4`NEW |  | - | 0 | 2026-11-24 | nikon |
| 181 | `rendeyuwei/easy-ncp-pic`NEW |  | TypeScript | 0 | 2026-11-24 | EasyPic — browser-based photo filter tool using Nikon Picture Control (.ncp) filters |
| 182 | `Andrew58555/PKG_2026_Nikonchuk_11b` |  | JavaScript | 0 | 2026-11-24 |  |
| 183 | `jrmckenzie/F5Exiftag`NEW |  | Python | 1 | 2026-11-23 | Tool for Nikon film camera users to import saved shooting data into the EXIF tags of digit |
| 184 | `20Luisma/Nikoncoach`NEW |  | PHP | 1 | 2026-11-23 | AI-powered photography coach for Nikon cameras in PHP 8.4 with PHPStan, PHPUnit (>83% cov) |
| 185 | `icxnc1/nikon-z8-rust-builder`NEW/S | FW | Rust | 2 | 2026-11-23 | Open-source Nikon Z8 Rust patch builder GUI, Windows/Linux executables, reproducible verif |
| 186 | `icxnc1/nikon-z8-project-status` | FW | HTML | 0 | 2026-11-23 | Public, sanitized status monitor for Nikon Z8 firmware emulator research; no Nikon binarie |
| 187 | `A2Sumie/NijiN.WaveletRawDec`S | FW | C++ | 0 | 2026-11-23 | nijinWVDC — Clean-room multi-threaded C++17 decoder for the two wavelet-compressed camera  |
| 188 | `ChrisZqaq/Z-CON`NEW |  | HTML | 0 | 2026-11-23 | Nikon Z Connect |
| 189 | `jpereiranet/nef-inject` |  | Python | 1 | 2026-11-23 | Scientific Python library for Bayer mosaic synthesis and Nikon NEF (14-bit Lossless) RAW i |
| 190 | `DesignDrawingsDatasets/photolithography-machine-nikon-photolithography-machine-complete-set-of-material`NEW |  | - | 0 | 2026-11-23 | Dataset / resource listing. Sponsor to obtain the full data files. |
| 191 | `sergeymeng/AstroField`NEW |  | Swift | 2 | 2026-11-23 | Shoot star fields with a USB-connected Nikon on macOS. Find focus, run timed exposures and |
| 192 | `stefferber/Miranda2Nikon-Z-Adapter`NEW |  | Python | 0 | 2026-11-22 |  |
| 193 | `AbhinavA10/Keeper` |  | Python | 0 | 2026-11-22 | Sort through photos; plays nicely with Nikon |
| 194 | `nikonikolov/nikonikolov.github.io`NEW |  | HTML | 0 | 2026-11-22 |  |
| 195 | `antoniomc76/Ednoki`NEW |  | Python | 0 | 2026-11-22 | Batch editor for Nikon Custom Picture Control internal names and comments |
| 196 | `haotiandi1011-lgtm/1dlut-z30-filters`S |  | Python | 24 | 2026-11-22 | 双端独立写入，让你的 Z30 更容易直出 |
| 197 | `faltawy/viewfinder`NEW |  | Kotlin | 0 | 2026-11-21 | A Nikon D5600 companion for Android: Wi-Fi photos, a live remote, quick sharing, and a cal |
| 198 | `LuisVergara-kun/d3500-expeed4-research`S | FW | - | 2 | 2026-11-21 | Independent reverse-engineering research on the Nikon D3500 (EXPEED 4) — docs + evidence.  |
| 199 | `wchyumo2009/nikon` |  | Java | 0 | 2026-11-27 | a piano metronome for android |
| 200 | `AstroWimSara/SolarEclipseWorkbench` |  | Python | 23 | 2026-11-21 | Plan and automate solar eclipse photography: contact times for your location, timed script |


## 2. NEW since 11-22 — detailed dissection (by decreasing value to us)

### 2.1. Directly our camera / EXPEED 6 platform

| Repo | What it does | Why it matters TO US |
|---|---|---|
| `Origami-Forever/nikon-z50-3x3-grid` ✱NEW, ★1 | **A patch for exactly the Z50 (I) C 2.60**: a data-only edit of the d8 framing grid from 4×4 to 3×3. Changes only 6 pattern counters (`03 00`→`02 00`) at the addresses **0x106627C2/CE/E2/EE, 0x10662802/0E** + 2 bytes of the EG163060.BIN module CRC. There are build tools (Python, stdlib only), an independent auditor `verify_candidate.py`, the stock SHA-256 `Z_50_0260.bin` = `69745c9e…542e49` (31,972,272 B) and of the ready module `241afae2…2a1` (31,404,090 B — **the same EG1630 module size as wonder-lantern-z50-firmware**). It does not distribute firmware/keys: it asks to place the 768-byte legacy XOR table into `firmware/legacy_nikon_mask.hex` or to use the JSON from `nikon-fw-key-tool` | (1) **Independent confirmation of our entire EG1630 C2.60 rebuild pipeline** (decode→patch→CRC→the camera accepts it); (2) concrete grid-data addresses in the EG module (0x10662xxx) — a region adjacent to our edits; (3) their "confidence/test plan/rollback" scheme in the build specs is a good template for how we present our patches |
| `11ly322/nextz5-fw` ✱NEW, ★6 | "NextZ5": a complete toolkit for the **Z 5 (EXPEED 6) C1.50** container — decrypt/verify/mkmodule; the container format dissected to the byte (a 20-B digest + 12 unknowns + 32-B plaintext + catalog + modules + a trailing CRC); **the XOR masks T1/T2/T3 (3×256 B, a 16 MiB period) are claimed COMMON to Z5/Z6/Z7II/Z50/Z6II/Z8**; a bare `EG1650??.BIN` module from the card is accepted by the camera (only the module CRC16 is checked), **the container digest is bypassed** — confirmed on hardware by the 1.50→1.51→1.52 ladder; patches: verify→0, 900 s, 24 h, **a bitrate table (135 Mbps on 1.53)**, "holes"; v1.2 = a 20-feature integration pack (shutter sound, 3×3/2×2 grids, zebras, histogram+level, own DISP0–3, timed Bulb, 4:3/5:4/2.33:1 frames, FUJI400/HP5 grain, faster USB reading, PTP over USB, faster burst…) with the architecture "only hooks in the firmware, the code on the card in Z5APP.BIN" | The closest "relative" of our container: (1) their `docs/digest.md` — the EXPEED 6 KDF and the digest chain — cross-check against our EG1630 rebuild; (2) the confirmation "the masks are universal, including Z50" validates our keys; (3) the trick "the version is compared by the FILE NAME of EG1650??.BIN" — probably the same for EG1630; (4) their 900 s/24 h/bitrate patches are ready-made points for Z50 analogues; (5) Z5APP.BIN = the second sample of "features on the card" after Fenestra |
| `Plena258/Plena258-NIKON-Z6-BIN-restore` ✱NEW, ★1 | Repairing the "broken Wi-Fi" in someone's cracked Z6-BIN: it was found that the author of the "long shutter" mod **replaced the Tv handler and copied the exposure service table (109→119 entries)**, and the PTP stack uses that table; 2×4 more bytes in the "registry" differed from stock. The stock bytes were restored — networking works together with the crack features. Flashed on a Z6 via the "file on card → update menu" channel | (1) one more proof that the EXPEED 6 container accepts unsigned edits; (2) **the structure of the EXPEED 6 exposure/Tv service table** — a direct lead for our shutter-speed/limit edits; (3) the "diff against stock via the registry" method for finding mod side effects |
| `11ly322/z5-fw-research` → closed by its successor | — | the old name is already in sources; replace with nextz5-fw |

### 2.2. The SAPP direction (our USB/SAPP revival path)

| Repo | What it does | Why it matters TO US |
|---|---|---|
| `WonderLantern/z5-sapp-rescue` ✱NEW, ★3 | **Hardware-verified 2026-12-02**: repair of a dead MAIN on Z 5 C1.50 WITHOUT disassembly — via the boot loader's card path `SAPP*.BIN`. The file is recognized only by its last 16 bytes (`"SAPP"`, the load address, Device 3, Model 6) — **no signature, no encryption, no CRC**. The rescuer: reads the card file, compares it with NOR block by block, writes only the differences (16-bit parallel NOR AMD commands, 128 KiB blocks, Micron MT28EW512ABA), verifies everything and returns control to stock. **Critical operational conclusion: on a brick the main CPU is already powered and spinning in the boot loader loop — "3 buttons (OK+MENU+zoom)+power switch" will NOT work; the 3 buttons must be pressed BEFORE INSTALLING THE BATTERY** (the EX checks the buttons only in the power-up procedure). The Z5 boot loader CRC-32 = `0x3A49FEA7`; entry: bit 9 @0x0428201C from EX PE1; MMU/cache off, all cores enter simultaneously; writing to the card goes through the boot loader's own SD driver, sector by sector, into a template file. The code was withdrawn on 12-02 (not clean-room: the panel initialization tables were copied from the firmware); only the docs remain + `docs/SAPP_DATA_IO.md` (card reading, logs to the card, NOR read/write, a "mailbox" via the timer registers, the slot LED) | **This is exactly our SAPP mechanism, taken all the way to brick rescue.** (1) A checklist for a safe NOR writer; (2) the "buttons before battery" operating procedure — mandatory for our Z50 SAPP revival instructions; (3) SAPP_DATA_IO — card↔NOR↔PC without MAIN (our USB console path gains card-side logging); (4) a warning: MMU-on calls to someone else's SD driver write off-target (0x10000000 is mapped into RAM) — account for this in our harnesses |
| `WonderLantern/z30-sapp` ✱NEW, ★3 | A bare-metal SAPP.BIN for the **Z30 (the same EXPEED 6 as the Z50)**: a recovery environment with LCD bring-up from the NOR BootLoader — a menu, SD browsing, NOR backup to the card, verify/restore of the official package, a USB probe. **The code and data were withdrawn** (the same scrub as z5-sapp-rescue); the repo keeps the methodology: Python-generated asm + freestanding C, GNU Arm, a single fixed-address image, a UI as a "list of draw operations" with a Python reference and pixel-by-pixel comparison, **Unicorn tests of the whole image without hardware** (MMIO callbacks, SD/NOR/coprocessor models, fuzzing with random button presses), safety: "read-only first", two-step confirmation of dangerous actions, the screen as a diagnostic when hung | (1) A ready engineering methodology for "a SAPP application on EXPEED 6 with a screen" — take the architecture and the Unicorn test bench, not the code; (2) the confirmation that on the Z30 the boot loader loads SAPP from the card — almost certainly the same on the Z50 (we already use SAPP); (3) the "screen = log" pattern for debugging without a console |

### 2.3. Open gate / RAW video / bitrate (our ceiling direction)

| Repo | What it does | Why it matters TO US |
|---|---|---|
| `Anasshlaibi/nikon-zr-opengate-lab` ✱NEW, ★4 | A research lab for the **Nikon ZR** (EXPEED 7, the new cinema line, emulator-only, DO_NOT_FLASH). Proven from real .R3D files: the full sensor readout envelope is **6064×4040 (3:2)**, and 16:9 is a 312-line crop top/bottom (the NCTG tag 0x0200001b = `[6, 6064, 4040, 6064, 3416, 0, 312]`). The NR3D/TICO-RAW frame format dissected: a 0x400-B NRAW/NRFM/NRFH/NRTH header, "CONTACT_INTOPIX" 0xFF12, 54 vertical slices 0xFF20 of 16 precincts each, a tail slice. A synthetic 3:2 .R3D (6048×4032, 64 slices) really decodes in REDCINE-X. The 6K open-gate C engine (6048×4032, ID 0x7FA0) is built as a **Fenestra .wlm card module** (a 144-B FxCaptureProfile, ARM AK64 ldaxrh/stlxrh instructions, an N-RAW slot budget of 7,763,456 B); 4K 3:2 (0x7FA1) is disabled until traced. A guide to the Ghidra diff Z6III C2.01 → ZR C2.00; an automatic hook locator (an AArch64 prologue + eDSID + OG_FACTORS + 128/384 KiB code caves); verification in `zr-qemu -M nikon-zr-lab` | **The main methodological feed for our open gate**: (1) the proof "the envelope is physically 3:2, 16:9 is a crop in the line tables" — the same model as our 3840×2560 ceiling; look for a `[…, full height, …, crop lines]` tag/table on the Z50; (2) their synthetic technique "extend the slices to 3:2 and check in the post software" applies to our H.264 streams; (3) the Fenestra .wlm + FxCaptureProfile format — a reference for VDLAB card modules; (4) the N-RAW slot budget/quality indices — if we go into RAW video |
| `papepopa/d7200fw` ✱NEW, ★0 | **D7200 C1.04, camera-tested**: HQ video 64/60 Mbps (a port of Nikon-Patch D5300/D3300); `co64` — 64-bit MOV chunk offsets for >4 GiB clips on exFAT (v2b, because v2a corrupted clips!); a clip table `xl` up to **9:00:00**; a time field with hours/elapsed; **a separate "debug bridge" build: a new vendor PTP opcode 0x90D0 — a read-only peek of arbitrary RAM 0x10000000–0x27FFFFFF (384 MiB) over USB/PTP-IP, many sessions without a hang**. Pipeline: JSON specs, a byte-reproducible rebuild, selftest gates, SHA-256 | (1) **The PTP RAM-peek opcode is candidate #1 for our USB console tooling** (we read memory via SAPP; a vendor opcode gives reads from live stock); (2) their ">4 GiB wrapper" is a direct pattern if we raise the bitrate on the Z50 and hit the 4 GiB FAT32/exFAT wall; (3) the specs/rollback discipline — a model |
| `cskx097986/nikon-d5300-firmware-patch` ✱NEW, ★0 | D5300 C1.03 (AI-made, verified on one camera): a NEF compression choice menu (lossy/lossless/uncompressed instead of lossy-only) + a **"Bypass RAW corrections"** switch: star-eater off, bad pixels untouched, the RAW band 600→372, the color-shading correction neutralized (no concentric rings on stacks), dark current stays in the file. Only 359 B of edits (264 B of new code). [`docs/pipeline.md`](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/docs/pipeline.md) — **a step-by-step dissection of the camera's entire RAW pipeline with formulas** and how to find the same steps in other cameras | The method "how to find and switch off the ISP RAW corrections" — transfer to the EG1630 Z50: our astro/quality goals (clean RAW, the gain comb, rings) are covered by the same road as sedirk/Z6 and this work |
| `JKWTCN/z7ii-extensions` (updated 12-03, ★22 +13) | Z7II: now **28+ hardware-verified features**; added since 11-22: **RAW video! — in-camera RAW12 ZRV recording with dual recording, segments and CinemaDNG export**; slow video shutter speeds down to 1 s (1080p/4K M-mode); pixel shift 4/8/16/32 NEF with **machine IBIS auto-calibration** (the IBIS accuracy of 0.5±0.05 px is not guaranteed — calibrate before shooting); bird AF; autofocus-recovery after obstruction; FTP upload (a 4 MiB buffer); a browser gallery of both cards; a composition overlay with transparency; zh-TW/zh/en localization | The Z7II is our EXPEED 6 (two processors). (1) **RAW video on EXPEED 6 exists and works** — proof that N-RAW-class features are possible on our generation (we do not even have HEVC, but the ZRV path shows where in the pipeline RAW is written to the card); (2) pixel shift via the IBIS service — the Z50 has IBIS too; (3) the JPEG+RAW pre-capturer; (4) their SDK/plugins — cross-check with our NKA-API |

### 2.4. QEMU emulators (new/updated)

| Repo | What it is | Value for our Z50 QEMU bench |
|---|---|---|
| `WonderLantern/z63-qemu` ✱NEW, ★22 (Go) | **A new machine `nikon-z63` (Z 6III)**: 57 patches on QEMU 10.2.4. EXPEED 7: an RTOS on 3×Cortex-A53 + **Linux on the 4th core** (the camera application lives in Linux 4.14!); the body MCU is a modeled STM32F4 with its own firmware, talking over a real frame-link (buttons via I2C expanders, the top LCD, the clock). Boots to the GUI, touch/drag/pinch, live view from a synthetic Bayer, JPEG 6048×4032 onto an emulated CFexpress (QEMU nvme, formatted by the camera), standby, playback preview, **a synthetic lens on the 8 MHz serial channel + wake/ready** (the Z bayonet!), card hot-plug, drives/modes via QOM. The weak spots are documented: playback stalls in the resizer, mechanics/EFCS stall, USB/PTP responds but hangs in upload-priority, Wave5 (x264/x265) is built in but recording is not finished. The machine's rule: **an unhandled access = stop the VM + print the PC**, never invent values | (1) A richest reference for modeling "MCU + main SoC + bayonet + cards" — repeat it for the M-10V (our SC2000A: we also have an EX/MCU coprocessor!); (2) the z63log/z63watch/z63ftrace TCG plugins — a ready tracing toolkit; (3) the Wave5 codec model and the NAND/serial-NOR/CFexpress layout; (4) their "Linux on the 4th core of EXPEED 7" is an interesting contrast with our r48 port: on Nikon's bigger bodies Linux already lives in the firmware as standard |
| `WonderLantern/zr-qemu` ✱NEW (entered the top via opengate-lab) | ZR C1.11 on QEMU 10.2.4, the EXPEED7 device shared with z9-qemu. **Real RECORDING confirmed in the emulator**: 4K HEVC Main10 29.97 (909 frames/30.33 s) and **6K R3D NE 59.94 (1803 frames/30.08 s)** — two full start/stop cycles, an independent RED render; shared441 (23.10): queues of 1/1000 s. The codecs are x265/x264 (functional), ISP/JPEG are host implementations; the original ISP/DSP algorithms are not executed. Requires "fingerprinted captured resources" beyond MAIN | A second live example of "a RAW/HEVC pipeline being written inside the emulator". For us: (1) their way of passing resource files and "missing inputs = an explicit error" is good bench UX; (2) the recording qualification logic (frame checks, byte identity) — a template for our acceptance tests |
| `abaeyens/qemu-expeed` (updated 12-01) | A Z 6II with **a double EXPEED 6** in QEMU | pull — the bench closest to our dual-core M-10V |
| `LuoStickmin/D780-QEMU` (11-30) | D780 = an **EXPEED 6** boot-chain prototype | pull — EXPEED 6 specifically |
| `LuoStickmin/D850-QEMU` (12-03), `YCX81_z8-qemu` (11-29), `WonderLantern_z5-qemu` (12-01), `xtd1145_z6ii-fw-lab` (11-29) | scheduled updates | the pull list |

### 2.5. Misc low-level / RE methods

| Repo | What it does | Usefulness |
|---|---|---|
| `Narrowcat/FReLIT-CMOS` ✱NEW, ★3 | **D5100 (EXPEED 2, IMX071)**: during Live View, over the stock USB, a 1.7-KB program is loaded into RAM (no ROM edits), intercepts the sensor bus, swaps the Live View parameters for **14-bit still parameters** (the timing generator EI-155: 29.0→35.0 µs per line; sensor MODE 0; a unity-gain frontend, Big-Endian DMA) and does **per-line regional exposure** — one sensor = several "logical cameras" (the bottom half integrates for 4.5 s while the top shoots 0.1 s frames). Full register maps and the USB/SPI protocol in `docs/hardware-contract.md` | A most powerful trick: "USB channel → RAM injection → direct sensor control bypassing stock". For the Z50: our SAPP/USB console can potentially do the same — swapping the frontend mode (10-bit LV ↔ 14-bit still) gives RAW-class data from the live video path; the "hardware contract" doc format is a model |
| `aiaadikari-glitch/coolpix-p600-re` ✱NEW, ★2 | COOLPIX P600 (Zoran COACH, MIPS32, ThreadX+Linux): encryption = the **XOR stream T1[i&0xFF]^T2[(i>>8)&0xFF]^T3[(i>>16)&0xFF]** (the tables = `g_ucFRM_ScrambleTable`, bootstrapped from the image padding!); integrity = a 32-bit byte sum, no signature; the Zoran Inflater = DEFLATE with custom table serialization, the chunk framing rule `stored*8 == roundup(bits+65,1024)` (a violation = a brick; the author hit one — a POSTMORTEM exists); RAW (NRW) unlocked and shot on the camera (12-bit CFA); ~121k characters of linker map | (1) **The three-table XOR scheme T1^T2^T3 — the same as in our Nikon containers** — is now seen on the Zoran branch too: it is a "signature" Nikon construction, a candidate for a universal key bootstrap from padding; (2) the brick post-mortem = a ready checklist of invariants before flashing; (3) the menu-resource diff method |
| `mouseos/nikon-coolpix-b500-research` ✱NEW, ★0 | B500 (SPCA6350, SUNP BURN FILE): no signatures (magic strings + memcmp after writing); the RAW function exists in the code (0x803672C0) but is not called from the UI; **the UVC stack in the firmware is enabled by a `pc` command of the debug console**; **the factory test mode is enabled by an `EnableTest.txt` file on the SD**; the ISO/shutter/video limits (1800 s, bitrate) are purely software (the AE entry table); HDR (Morpho) and WDR/SuperRes are present in the ISP but not configured | The two hidden channels ("debug console", "EnableTest.txt") are worth looking for on the Z50 too — EXPEED bodies historically have such service entrances; a confirmation that "all the limits are software" |
| `iampaulc/open-camera-firmware` ✱NEW, ★34 | A multi-brand RE toolkit (126 models, 1M+ Ghidra-decompiled functions): the Nikon section — **23 DSLRs (EXPEED 2/3/4), XOR+nkpack, CFW-FULL** with full decrypt/unpack/repack/encrypt and a SHA-256 roundtrip; a companion repo per model (with decompilations and unpacked firmware inside — legally dubious, but useful for reading) | A huge corpus of EXPEED 2/4 decompilations for patterns (menu engines, AE tables, IQ data) — cross-check with our EG structures; download only the main toolkit (the per-model repos — on demand) |
| `South-Bridge/z8-single-point-subject-detection` ✱NEW, ★2 | Z8 C3.11 (internal 04.47): subject detection in Single-point AF (the engine already exists in the firmware, its producer is not connected); a shim producer from Z9 5.30 + mode masks; a UI patch for the "combo state"; **the checkbox lives in a "hole" of the stock settings block** — it survives power-off without its own flash driver; everything in place, the boot prefix untouched; a 1,552-B lite build | (1) the trick "an unused aligned gap in the factory settings as persistent storage" — a ready way to store our config without extending NOR; (2) a minimal 1.5 KiB patch — a model of "lite" builds |
| `Ackermancxy/z8-negative-auto` ✱NEW, ★1 | A Fenestra plugin (.wlm) for the Z8: in-camera color-negative inversion — it scans JPEGs (streaming statistics without a full 45 MP decode), builds a 33×33×33 3D LUT, hooks into the stock "Select LUT"; a photo picker, auto-crop by JPEG blocks without requant, a LUT manager with deletion | A map of the Fenestra SDK capabilities: JPEG decode/stream from a module, writing to the card, integration with the camera's LUT pipeline — cross-check with our NKA-API when designing plugins |
| `andreasmalataras/D700-Manual-focus-Trap` (+D3S) ✱NEW | Trap focus on the D700: the sub-CPU is a **Renesas H8SX** (not a Fujitsu FR as in the D3/D3S), the release logic reverse-engineered from scratch; only the A part of the package is patched; the layout "A=sub-CPU (release/AF/metering), B=main CPU (menus/EXIF)" | Low priority for the Z50 (a different generation), but it confirms: in two-chip Nikons the "button" logic lives in the sub-CPU — on the Z50 that is our EX/MCU; the "patch only one part of the package" trick is useful |
| `WonderLantern/wonder-lantern-z7` ✱NEW, ★3 | A Z7 C3.80 seed load: the boot loader `EG161080.BIN` (in MAIN) + a card `Z7APP.BIN` + `Z7MENU.DAT`; **if Z7APP.BIN is not found, the boot loader falls back to the stock functions**; v2.0 hardware-verified: 2×2/3×3 grids, a new electronic level (Type A like the Z8 3.12), histogram+level, battery %, an ISO double-click, AF-C on AF-ON while in AF-S, focal length, the sub-selector submenu; a Windows one-file builder (no Python/LLVM); QEMU integration via `FenchylFeng/z7-qemu` | An architectural reference "a loader in MAIN + everything on the card + a fallback" — the safest scheme for delivering our mods to the Z50; the loader↔card-module ABI contract (contract_sha256) |
| `tylermcm/nikon-z7-extensions` ✱NEW (the rename of our `tylermcm_WonderLanternZ7`), ★12 | The same project: **pixel shift 4/8/16 hardware-verified on 11-28** (IBIS shifts ≤0.15 px, a merge without demosaicing `merge_z7_pixel_shift.py`), the shutter sound in Silent (a WAV from the card, 10 slots, volume 1–9), upside-down photos (EXIF Orientation 3 + rotated playback), grids/battery/DISP presets | Re-clone under the new name; their IBIS service calls and merge math — if we do pixel shift on the Z50 |

### 2.6. Other notable (low priority, on the radar)

- `daqwankoenig/nikon-coolpix-research` ✱NEW — the rename/expansion of our `daqwankoenig_nikon-p510-research`: a "goals-per-model" methodology with a status matrix; so far "TO BE FILLED" — keep watching.
- `PuzzleFF/zfc-shutter-converter` ✱NEW — a browser WAV→8 kHz/16-bit PCM converter with writing to the SD (File System Access API) for zfc-patchkit v2.0 (we have it in sources; pull — v2.0 is there).
- `xChipics2/Open-Liveview` ✱NEW, ★2 — a libgphoto2 typer with zebras/false color/LUT — host-side, we do not need it, but the feature list shows user expectations.
- `metril/nikon-camera-control` ✱NEW — a D500 web controller (live view, stacking, bulb) — host-side.
- `jpereiranet/nef-inject` ✱NEW — Bayer mosaic synthesis and RAW injection into a 14-bit Lossless NEF with SHA-256 — will be useful for generating test RAWs for our emulator.
- `zUrp-Astronomics/Maelstrom` ✱NEW — a cooled astro camera on a CCD from a D40 — hardware, not firmware.
- `Querybuild/nikon-nx-studio-2026` ✱NEW, **★326 — flagged AS NOISE**: these are not NX Studio sources but an SEO "documentation" page for the official app (the Rust is in the API — a showcase). An example of star inflation; do not download.
- `iampaulc/nikon-dXXX-firmware-tools` ×20 — auto-generated per-model wrappers of the main toolkit (do not download all of them).
- `llldy1012/NikonPatchBuilder-Windows` ✱NEW — a GUI wrapper over XinmiaoZhao v0.5.1 (a byte-identical output) — the CLI is enough for us.

## 3. Answers to the special questions

**(a) Z50/Z30/Zfc/Z5/Z6/Z7 (our silicon):**
- NEW: `Origami-Forever_nikon-z50-3x3-grid` (Z50 C2.60 — the addresses 0x106627C2–0x1066280E!), `WonderLantern_z30-sapp` (bare-metal Z30), `11ly322_nextz5-fw` (Z5: universal XOR masks incl. Z50, the digest bypass, the 900 s/24 h/135 Mbps patches), `WonderLantern_z5-sapp-rescue` (the Z5 SAPP brick rescue), `WonderLantern_wonder-lantern-z7` + `tylermcm_nikon-z7-extensions` (Z7: the seed load + pixel shift), `Plena258_…-Z6-BIN-restore` (Z6: the exposure service table).
- UPDATES (pull): `JKWTCN_z7ii-extensions` (12-03, RAW video ZRV, pixel shift, bird AF…), `WonderLantern_wonder-lantern-z30` (★342), `WonderLantern_wonder-lantern-z5` (★46), `xioi_z6iifw_patch` (12-02), `Findefor_Z6ModKit` (12-03), `xtd1145_z6ii-fw-lab` (11-29), `abaeyens_qemu-expeed` (12-01), `PuzzleFF_zfc-patchkit` (v2.0), `sedirk_nikon-z-astro-firmware` (Modified22), `haotiandi1011-lgtm_1dlut-z30-filters` (11-22).

**(b) Open gate / bitrate / N-RAW / ProRes:**
- `Anasshlaibi_nikon-zr-opengate-lab` — the proven 3:2 envelope 6064×4040 and a synthetic 6K 3:2 .R3D; the Fenestra open-gate module 0x7FA0.
- `papepopa_d7200fw` — 64 Mbps + >4 GiB + 9-hour clips (camera-tested) + the co64 invariant.
- `11ly322_nextz5-fw` — a bitrate table, 135 Mbps on the Z5 (camera-tested).
- `missingno7_nevtoraw` (11-26, pull) — a NEV frame extractor; `lukaj99_ticoraw` (11-24, pull); `A2Sumie_NijiN.WaveletRawDec` (11-23, pull) — the N-RAW/HE codecs.
- `JKWTCN_z7ii-extensions` — RAW12 ZRV + CinemaDNG on EXPEED 6.

**(c) New QEMU emulators:**
- `WonderLantern_z63-qemu` (a new Z6III machine, 57 patches, an STM32F4 MCU, lens-synth) and `WonderLantern_zr-qemu` (R3D/HEVC recording in the emulator) — both ✱NEW for sources.
- Updates: `abaeyens_qemu-expeed`, `WonderLantern_z5-qemu`, `YCX81_z8-qemu`, `WonderLantern_z8-qemu`, `LuoStickmin_D780/D850-QEMU`, `n3therlands_z7-qemu`, `xiaoqingfeng0526_z62-qemu-lab`, `new-Beginner_z62-qemu`.

**(d) Overclocking / low-level features:**
- The PTP opcode 0x90D0 RAM peek of 384 MiB (the D7200 debug bridge) — a candidate for our tooling.
- FReLIT-CMOS: sensor bus interception, 14-bit out of Live View.
- The container digest bypass with a bare module (nextz5-fw) — hardware-confirmed on EXPEED 6.
- "Holes" in the settings blocks as persistent storage (South-Bridge), zebra/grid patches (Origami — on our own Z50).
- Hidden service channels: the `pc`/UVC debug console and `EnableTest.txt` (B500) — look for analogues on the Z50.

## 4. "What people have come up with this time" (two weeks of takeaways)

1. **Card-loaded modules went mainstream and matured into "ecosystems"**: Z5 (Z5APP.BIN, 20 functions), Z7 (EG161080+Z7APP with a stock fallback), Z7II (28+ functions, RAW video), Z8/Fenestra v71.7-r7 (third-party .wlm plugins: negative-auto and others), the Z fc patchkit v2.0. The architecture is the same everywhere: small hooks/a loader in MAIN, code and resources on the SD, removing the card = stock.
2. **The EXPEED 6 container is finally and "legitimately" open**: a module is accepted by a single CRC16, the file name = the version, the container digest is not checked for bare modules (update ladders on live cameras). The XOR masks T1/T2/T3 are universal for Z5/Z6/Z7II/Z50/Z6II/Z8 — the same three-table scheme was found even on a Zoran COOLPIX (P600). This removes the last questions about the "signedness" of our EG1630 rebuild.
3. **The SAPP path has become a brick-rescue tool**: the Z5 experiment proved the unsigned loading of SAPP*.BIN by the boot loader and gave an operating procedure (the buttons BEFORE the battery on a brick). For our SAPP revival of the Z50 this is both a ready emergency-recovery scenario and a warning about the "buttons after the power switch" trap.
4. **Open gate has moved from a "hack" to a "proven sensor crop"**: on the ZR it is proven, by reading the metadata of real .R3D files, that the sensor physically reads 6064×4040 (3:2), and 16:9 is a 312-line crop; the 6K 3:2 container decodes in REDCINE-X. For the Z50 this is a search map: our line/crop table in the EG1630 has the same structure.
5. **Bitrate/limits beaten on the new bodies**: 64 Mbps and 9-hour clips on the D7200 (camera-tested), 135 Mbps on the Z5, 900 s/24 h patches, co64 for >4 GiB. Plus RAW12 RAW video (ZRV/CinemaDNG) on the Z7II — on our EXPEED 6 generation.
6. **The emulators reached recording**: zr-qemu writes 6K R3D and 4K HEVC inside the emulator; z63-qemu boots to the GUI with a modeled MCU, a bayonet and cards. The trend: "an unhandled access = stop the VM" — a strict model without invented values.
7. **Direct hardware control without ROM edits**: FReLIT-CMOS (a USB RAM injection → the sensor bus → 14-bit) and the D7200 PTP RAM peek (0x90D0) show two different channels of live access to the memory/sensor of a stock camera — both are applicable to our Z50 experiments in parallel with SAPP.
8. **RAW quality**: the "star-eater bypass" schools (Z6 Modified22, D5300: the band 600→372, ring neutralization, the compression choice) now ship step-by-step RAW pipeline docs — a direct methodology for our astro/quality mods of the EG1630.
9. **Pixel shift has become publicly available**: Z7 (4/8/16, hardware verified) and Z7II (up to 32, machine IBIS calibration) — via the IBIS service from card modules. The Z50 has IBIS — the technique is transferable.
10. **The noise grew too**: SEO showcases with stars (Querybuild ★326), AI-generated "research" without a camera, auto-generated per-model repos. The filter: look for camera-tested/verified marks and negative evidence.

## 5. Download list (NOT in `mv10/sources`)

Format: a git URL → the folder `<owner>_<repo>` (the existing convention; there are no hyphen exceptions in the names).

### Priority 1 (our camera / SAPP / container)
| Git URL | Folder | Reason (1 line) |
|---|---|---|
| https://github.com/Origami-Forever/nikon-z50-3x3-grid | `Origami-Forever_nikon-z50-3x3-grid` | a data-only patch of our Z50 C2.60: the grid addresses 0x106627C2–80E, build specs, the stock/module SHA-256 |
| https://github.com/11ly322/nextz5-fw | `11ly322_nextz5-fw` | the EXPEED 6 container: KDF, XOR masks universal incl. Z50, the digest bypass, the 900s/24h/bitrate patches |
| https://github.com/WonderLantern/z5-sapp-rescue | `WonderLantern_z5-sapp-rescue` | the hardware-verified Z5 SAPP brick rescue + the "buttons before battery" procedure + SAPP_DATA_IO |
| https://github.com/WonderLantern/z30-sapp | `WonderLantern_z30-sapp` | the bare-metal Z30 SAPP (our chip): architecture, Unicorn tests without hardware, NOR-write safety |
| https://github.com/Plena258/Plena258-NIKON-Z6-BIN-restore | `Plena258_Plena258-NIKON-Z6-BIN-restore` | Z6 EXPEED 6: the exposure/Tv service table, the registry diff, the PTP dependencies of the mods |

### Priority 2 (emulators / open gate / RAW video)
| Git URL | Folder | Reason |
|---|---|---|
| https://github.com/WonderLantern/z63-qemu | `WonderLantern_z63-qemu` | a new Z6III QEMU machine (57 patches, an STM32F4 MCU, a bayonet synth, TCG plugins) — a reference for our M10V bench |
| https://github.com/WonderLantern/zr-qemu | `WonderLantern_zr-qemu` | 6K R3D/4K HEVC recording inside the emulator (Wave5=x264/x265), recording qualification |
| https://github.com/Anasshlaibi/nikon-zr-opengate-lab | `Anasshlaibi_nikon-zr-opengate-lab` | the proven 3:2 sensor envelope 6064×4040, the NR3D/TICO-RAW slice format, the Fenestra .wlm open gate |
| https://github.com/JKWTCN/z7ii-extensions | (already present — PULL, not new) | RAW12 ZRV/CinemaDNG, pixel shift, bird AF — new since 11-22 |
| https://github.com/papepopa/d7200fw | `papepopa_d7200fw` | 64 Mbps + >4 GiB co64 + 9h clips (camera-tested) + the PTP 0x90D0 RAM-peek debug bridge |

### Priority 3 (RE methods / quality / SDK samples)
| Git URL | Folder | Reason |
|---|---|---|
| https://github.com/Narrowcat/FReLIT-CMOS | `Narrowcat_FReLIT-CMOS` | a USB RAM injection: D5100 sensor bus interception, 14-bit from LV, hardware-contract docs |
| https://github.com/cskx097986/nikon-d5300-firmware-patch | `cskx097986_nikon-d5300-firmware-patch` | bypassing the ISP RAW corrections (star-eater/rings/band) + a step-by-step RAW pipeline dissection |
| https://github.com/aiaadikari-glitch/coolpix-p600-re | `aiaadikari-glitch_coolpix-p600-re` | the XOR T1^T2^T3 bootstrap from padding, a brick post-mortem, the RAW unlock on the Zoran branch |
| https://github.com/South-Bridge/z8-single-point-subject-detection | `South-Bridge_z8-single-point-subject-detection` | Z8: a detection producer shim, a "hole" in the settings block as persistent storage, a 1.5 KiB lite build |
| https://github.com/mouseos/nikon-coolpix-b500-research | `mouseos_nikon-coolpix-b500-research` | hidden channels: the `pc`/UVC debug console, the `EnableTest.txt` test mode, limits=software |
| https://github.com/iampaulc/open-camera-firmware | `iampaulc_open-camera-firmware` | 23 Nikon DSLR nkpack CFW-FULL + 1M+ decompiled functions (the main toolkit; do not download per-model) |
| https://github.com/Ackermancxy/z8-negative-auto | `Ackermancxy_z8-negative-auto` | a Fenestra plugin sample: a 3D LUT, JPEG IO, a file manager from a module (SDK capabilities) |
| https://github.com/WonderLantern/wonder-lantern-z7 | `WonderLantern_wonder-lantern-z7` | the Z7 seed load EG161080+Z7APP with a stock fallback — the safest mod delivery scheme |
| https://github.com/tylermcm/nikon-z7-extensions | `tylermcm_nikon-z7-extensions` | the rename of our tylermcm_WonderLanternZ7; pixel shift hardware-verified 11-28 |
| https://github.com/andreasmalataras/D700-Manual-focus-Trap | `andreasmalataras_D700-Manual-focus-Trap` | trap focus via the H8SX sub-CPU (the "A=buttons/B=menus" architecture — our EX/MCU class of tasks) |
| https://github.com/PuzzleFF/zfc-shutter-converter | `PuzzleFF_zfc-shutter-converter` | a browser WAV→8 kHz PCM + writing to the SD (a small utility for zfc-patchkit v2.0) |
| https://github.com/daqwankoenig/nikon-coolpix-research | `daqwankoenig_nikon-coolpix-research` | the rename of our p510-research; the COOLPIX goals/evidence methodology |
| https://github.com/FenchylFeng/z7-qemu | `FenchylFeng_z7-qemu` (optional) | the z7-qemu fork through which wonder-lantern-z7 builds its QEMU integration |
| https://github.com/jpereiranet/nef-inject | `jpereiranet_nef-inject` (optional) | 14-bit NEF generation/injection — test data for our emulator |

### PULL list (already in sources, new commits exist — `git pull --ff-only`)
`JKWTCN_z7ii-extensions` (12-03; RAW video, pixel shift, bird AF, FTP, gallery, localization — big),
`XinmiaoZhao_NikonFirmwarePatch` (★637, v0.5.1), `WonderLantern_wonder-lantern-z30` (★342, +65),
`WonderLantern_wonder-lantern-z5` (★46), `WonderLantern_z5-qemu` (12-01), `WonderLantern_z8-qemu` (11-29),
`YCX81_z8-qemu` (11-29), `YCX81_fenestra-z8` (11-29), `PIPA12344_Fenestra-Z8-C311-source` (12-03),
`abaeyens_qemu-expeed` (12-01), `Findefor_Z6ModKit` (12-03), `LuoStickmin_D850-QEMU` (12-03),
`LuoStickmin_D780-QEMU` (11-30; EXPEED 6), `LuoStickmin_D750-QEMU` (11-25),
`LuoStickmin_Nikon-Expeed-4-and-5-firmware-tool` (11-30), `LuoStickmin_E4_HQ_VID` (11-30),
`LuoStickmin_nikon-l-data` (11-26), `sedirk_nikon-z-astro-firmware` (11-29, Modified22),
`xtd1145_z6ii-fw-lab` (11-29), `xioi_z6iifw_patch` (12-02), `PuzzleFF_zfc-patchkit` (v2.0),
`missingno7_nevtoraw` (11-26), `lukaj99_ticoraw` (11-24), `A2Sumie_NijiN.WaveletRawDec` (11-23),
`A2Sumie_NijiN.converters` (12-03: releases + the Android ConvMan), `waiw18_video-to-camera-mov` (11-29),
`icxnc1_nikon-z8-rust-builder` (11-23), `haotiandi1011-lgtm_1dlut-z30-filters` (11-22),
`MJ-best_np3-lab` (12-01), `AchooLuv_NikonLink` (11-29).

## 6. Artifacts and reproducibility

- `raw/page1.json`, `raw/page2.json` — the raw API responses (100 entries each).
- `raw/readmes/*.md` — the READMEs of the 25 dissected repos (including the withdrawn z30-sapp/z5-sapp-rescue — docs only).
- [a3-data-top200.md](a3-data-top200.md) — the full table of 200 entries (owner/name, language, ★, pushed, description, NEW/[STATIC] marks).
- [a3-new-and-updated.txt](a3-new-and-updated.txt) — the diff extract (141 new, 57 updated).
- [build_table.py](build_table.py), [mk_table.py](mk_table.py) — reproducibility (a re-run rebuilds the tables).
- Licenses/boundaries: z63-patch (AGPL — read), the Fenestra family (CC BY-NC-SA / "do not flash" — ideas, not binaries),
  FReLIT-CMOS (PolyForm NC), the iampaulc companions contain decompilations/unpacked firmware — read-only.
  None of the recommended repos contains Nikon firmware or keys (the bring-your-own-firmware policy is respected,
  except the iampaulc per-model companions — we do not download those).
