# A3 — GitHub-скан «nikon» (sort=updated, страницы 1–20 ≈ топ-200) — отчёт от 2026-12-03

[English version](a3-nikon-search-REPORT.md)

> Архивный документ. Первоисточник: [`Z:\proshivka\isledovania\2026-12-03-github-round\a3-nikon-search`](../../../workspace-archive/isledovania/2026-12-03-github-round/a3-nikon-search/REPORT-RU.md), 2026-12-03.

Под-исследование A3 серии сканов GitHub от 2026-12-03. Проект: модификация прошивки Nikon Z50 (EG C2.60, EXPEED 6 = Socionext Milbeaut M-10V / SC2000A, 2×Cortex-A7).

---

## 1. Методика

- Поиск: `https://api.github.com/search/repositories?q=nikon&sort=updated&order=desc&per_page=100&page=1..2`
  — эквивалент поисковых страниц 1–20 (GitHub Search API отдаёт максимум 1000 результатов,
  те же 200 первых позиций в том же порядке). 2 запроса вместо 20 страниц — экономия лимита (10 запр/мин).
- `total_count` запроса «nikon»: **1998** репозиториев (20.11 было 1898, 15.11 — ещё меньше). Рост ~+100 за 2 недели.
- Сырой JSON: `raw/page1.json`, `raw/page2.json`. Полная таблица с описаниями: **[a3-data-top200.ru.md](a3-data-top200.ru.md)**.
- Дифф-выписка (141 новое + 57 обновлённых): [a3-new-and-updated.txt](a3-new-and-updated.txt).
- README прочитаны у ~25 приоритетных репо через `raw.githubusercontent.com/<owner>/<repo>/HEAD/README.md`
  (сохранены в `raw/readmes/`).
- База сравнения: топ-100 от 22.11 ([github-top100-2026-11-22.txt](../snapshot-2026-11/github-top100-2026-11-22.txt)), своды
  [GITHUB-NIKON-2026-11-15.ru.md](../snapshot-2026-11/GITHUB-NIKON-2026-11-15.ru.md) и
  [GITHUB-NIKON-2026-11-20.ru.md](../snapshot-2026-11/GITHUB-NIKON-2026-11-20.ru.md), фактический `ls mv10/sources` (~190 папок).
- **Оговорка о «новизне»**: list.txt 22.11 покрывал только топ-100, поэтому «✱NEW» = «не было в топ-100 от 22.11»
  с перекрёстной сверкой по сводкам 15.11/20.11 и папкам sources. Позиции 101–200 автоматически «новые»,
  но большинство из них — мусор/курсовые; камерных находок там мало и все разобраны ниже.

Итог выборки: **200** позиций, из них **141 ✱NEW** против 22.11, **57** с изменённым pushed_at.
Помечено «прошивочно-релевантных» по ключевым словам: 92 (включая ложные срабатывания; вручную подтверждено ~35).

| № | Репо (NEW=нет в топ-100 от 22.11, S=уже в sources) | П=прошивочно | Язык | ★ | Pushed | Описание (обрезано) |
|---|---|---|---|---|---|---|
| 1 | `jeromeboivin/opencoolscan`NEW | П | Rust | 0 | 2026-12-03 | Open-source Nikon Scan replacement for Linux: Rust driver and app for the Nikon Coolscan I |
| 2 | `papepopa/d7200fw`NEW | П | Python | 0 | 2026-12-03 | Firmware patch tools and sources for the Nikon D7200 C 1.04 (HQ 64 Mbps, >4 GiB clips, lon |
| 3 | `ducklove/nikon-value` |  | Python | 1 | 2026-12-03 | 니콘 카메라/렌즈 eBay 중고 시세 트래커 |
| 4 | `Findefor/Z6ModKit`S | П | Python | 0 | 2026-12-03 | Offline Nikon Z6 II C1.70 firmware research: video pipeline, service protocol, peripheral  |
| 5 | `tlambert03/nd2`NEW |  | Python | 82 | 2026-12-03 | Full-featured nd2 (Nikon NIS Elements) file reader for python. Outputs to numpy, dask, and |
| 6 | `kinyokun/sift` | П | Rust | 33 | 2026-12-03 | Fast photo culling for JPEG, HEIF, RAW & Apple Photos: instant flipping from embedded prev |
| 7 | `LuoStickmin/D850-QEMU`S | П | C | 0 | 2026-12-03 | Nikon D850 (EXPEED 5 / E5) firmware boot-chain validation prototype for QEMU |
| 8 | `llldy1012/NikonPatchBuilder-Windows`NEW | П | C# | 0 | 2026-12-03 |  |
| 9 | `unclemate/nikon-df-recipe`NEW |  | Python | 0 | 2026-12-03 | Nikon DF recipe of NikonPC |
| 10 | `mommymommy0818-boop/nikoniko-notify`NEW |  | JavaScript | 0 | 2026-12-03 |  |
| 11 | `JKWTCN/z7ii-extensions`S | П | C | 22 | 2026-12-03 | An open-source modular firmware extension framework for the Nikon Z7 II, bringing advanced |
| 12 | `xChipics2/Open-Liveview`NEW | П | Python | 2 | 2026-12-03 | Free, open-source live view and camera control over USB for Canon, Nikon, Sony, Fujifilm,  |
| 13 | `WonderLantern/wonder-lantern-z30`S | П | Python | 342 | 2026-12-03 | Source-based Nikon Z30 C 1.20 firmware extensions and patch tools |
| 14 | `amandagibson/35mm`NEW |  | HTML | 0 | 2026-12-03 | film photography, unedited /  Berlin · Stockholm · Södermalm / Shot on Kodak Portra 400, C |
| 15 | `huangsam/photohaul` |  | Java | 84 | 2026-12-03 | Effortless photo management 📸 |
| 16 | `baigeili341-dev/Nikon_filmlike_looks`NEW |  | - | 1 | 2026-12-03 | 尼康相机专用的胶片模拟自定义优化校准 |
| 17 | `iampaulc/open-camera-firmware`NEW | П | JavaScript | 34 | 2026-12-03 | Modular, zero-dependency reverse-engineering & modding toolkit for Panasonic Lumix, Leica, |
| 18 | `A2Sumie/NijiN.converters`S | П | - | 4 | 2026-12-03 | Firmware releases & Android ConvMan for BORYOZA Sony E-to-Nikon Z converters / QQ群: 161717 |
| 19 | `iampaulc/nikon-df-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 20 | `iampaulc/nikon-d810a-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 21 | `iampaulc/nikon-d810-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 22 | `iampaulc/nikon-d800e-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 23 | `derinruzgar59-maker/nikon-nx-studio`NEW |  | HTML | 0 | 2026-12-03 | Nikon NX Studio: RAW Edit and Organize Workflow for Windows Photographers |
| 24 | `iampaulc/nikon-d800-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 25 | `iampaulc/nikon-d750-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 26 | `iampaulc/nikon-d7200-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 27 | `iampaulc/nikon-d7000-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 28 | `iampaulc/nikon-d610-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 29 | `iampaulc/nikon-d600-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 30 | `iampaulc/nikon-d5500-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 31 | `iampaulc/nikon-d5300-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 32 | `iampaulc/nikon-d5200-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 33 | `iampaulc/nikon-d5100-firmware-tools`NEW | П | - | 0 | 2026-12-03 |  |
| 34 | `goldkiss2010-ai/nikon-z70-page-analysis`NEW |  | Python | 0 | 2026-12-03 |  |
| 35 | `JSAmedeo/camera-flight-check` |  | JavaScript | 0 | 2026-12-03 | Camera pre-flight utility - daily station readiness check (Canon/Nikon tethered calibratio |
| 36 | `tylermcm/nikon-z7-extensions`NEW | П | Python | 12 | 2026-12-03 | Experimental firmware extensions for the original Nikon Z7 (C 3.80): pixel shift, shutter  |
| 37 | `onkelchentobi/Foto-RAW` | П | HTML | 0 | 2026-12-03 | 📸 Installation-free RAW-to-DNG converter & developer (v0.92 Beta) for your browser (Chrome |
| 38 | `fuziki/lens-list` |  | TypeScript | 0 | 2026-12-03 | A web app that visualizes lens lineups (Nikon Z, Sony E, Canon RF mounts) along a focal le |
| 39 | `Fish-yuS/z30nikon-price-monitor` |  | Python | 0 | 2026-12-03 |  |
| 40 | `QuentinCrane/Nikonix`NEW |  | - | 0 | 2026-12-03 |  |
| 41 | `cfelicio/ScanSieve`NEW |  | Python | 0 | 2026-12-03 | Local-first 16-bit film scan processor for Nikon Coolscan (.NEF), Epson flatbeds, VueScan  |
| 42 | `terudoru/z7_presets`NEW |  | Python | 0 | 2026-12-03 | Nikon Z7 Picture Controls and Lightroom / Camera Raw presets |
| 43 | `SomethingObvious/viewfinder` |  | Rust | 0 | 2026-12-03 | Free webcam app that turns a Canon EOS Rebel T3 or another EOS, Nikon or Sony camera into  |
| 44 | `JaggedJax/Koni-Connect`NEW | П | Kotlin | 0 | 2026-12-03 | Access Nikon camera photos from android wirelessly |
| 45 | `alandolt/faro-aoki` |  | Python | 0 | 2026-12-03 | Aoki lab microscopes (Olympus IX83 CSU + unit 2, Nikon Ti2-E) for faro |
| 46 | `peterdepaola4/PeterPiper` | П | Python | 0 | 2026-12-03 | Single-cell fluorescence time courses from Nikon .nd2 movies: click cells, track every ROI |
| 47 | `andreasmalataras/D700-Manual-focus-Trap`NEW | П | Python | 1 | 2026-12-02 | Trap focus (manual focus) firmware patch for the Nikon D700, A 1.04 / B 1.03 |
| 48 | `CowBug/nikon-z30-guide` |  | HTML | 5 | 2026-12-02 | 尼康 Nikon Z30 双镜头摄影实战典藏馆（8 卷典藏 · 每日自动更新全集） |
| 49 | `FocusPointsLrC/Focus-Points` |  | Perl | 582 | 2026-12-02 | Plugin for Lightroom to show which focus point was active in the camera when a photo was t |
| 50 | `daniki1312-alt/NIKON-LIVE-CONTROL`NEW |  | C# | 0 | 2026-12-02 |  |
| 51 | `pingcheater/nikon_a-gps` |  | Python | 2 | 2026-12-02 | A-GPS File required for quick GPS fix on Nikon D5300 and COOLPIX P900. Unofficial project, |
| 52 | `daqwankoenig/nikon-coolpix-research`NEW | П | C | 1 | 2026-12-02 | Open research and preservation project for Nikon COOLPIX firmware and hardware, with one s |
| 53 | `l453rp0mm35/AS4RAW`NEW | П | Python | 1 | 2026-12-02 | Converts raw survey files of total stations and GNSS receivers - Leica GSI/IDX, Sokkia SDR |
| 54 | `iant4093/TruongStream`S |  | Rust | 1 | 2026-12-02 | Free Universal MacOS/Windows webcam utility for Canon, Sony, Nikon, and Fujifilm cameras. |
| 55 | `darkgrade/darkgrade` |  | TypeScript | 36 | 2026-12-03 | Local-first AI for creative pros |
| 56 | `gphoto/libgphoto2` |  | C | 1439 | 2026-12-02 | The libgphoto2 camera access and control library. |
| 57 | `iampaulc/nikon-d5000-firmware-tools`NEW | П | - | 0 | 2026-12-02 |  |
| 58 | `iampaulc/nikon-d4s-firmware-tools`NEW | П | - | 0 | 2026-12-02 |  |
| 59 | `iampaulc/nikon-d4-firmware-tools`NEW | П | - | 0 | 2026-12-02 |  |
| 60 | `iampaulc/nikon-d3s-firmware-tools`NEW | П | - | 0 | 2026-12-02 |  |
| 61 | `iampaulc/nikon-d3300-firmware-tools`NEW | П | - | 0 | 2026-12-02 |  |
| 62 | `iampaulc/nikon-d3200-firmware-tools`NEW | П | - | 0 | 2026-12-02 |  |
| 63 | `iampaulc/nikon-d3100-firmware-tools`NEW | П | - | 0 | 2026-12-02 |  |
| 64 | `iampaulc/nikon-d300s-firmware-tools`NEW | П | - | 0 | 2026-12-02 |  |
| 65 | `iampaulc/nikon-a-firmware-tools`NEW | П | - | 0 | 2026-12-02 |  |
| 66 | `zUrp-Astronomics/Maelstrom`NEW | П | C | 5 | 2026-12-02 | APS-C cooled astronomical camera, with Nikon D40 CCD sensor |
| 67 | `40gunter-ai/Nikon-Z50II`NEW |  | HTML | 0 | 2026-12-02 | Nikon Z50 II Fotohulp |
| 68 | `kuolas/raw-files` | П | Rust | 1 | 2026-12-02 | Pure-Rust camera RAW library. Extracts embedded JPEG previews from Nikon NEF and Sony ARW  |
| 69 | `b-z/Nikon-Recipes-to-LR-Profiles`NEW |  | Python | 22 | 2026-12-02 | NRLR (Nikon Recipes to LR Profiles): Nikon Imaging Cloud recipes as adjustable Lightroom a |
| 70 | `shenjiayi692-maker/shutter-count`NEW | П | JavaScript | 0 | 2026-12-02 | Read a camera's shutter count from one original photo (Nikon, Sony, Pentax, Fujifilm, Cano |
| 71 | `WonderLantern/z30-sapp`NEW | П | - | 3 | 2026-12-02 | Bare-metal SAPP.BIN for Nikon Z30 (LCD bring-up from NOR BootLoader) |
| 72 | `ciwasaki92-spec/nikoniko-shokutaku-club`NEW |  | CSS | 0 | 2026-12-02 |  |
| 73 | `WonderLantern/wonder-lantern-z5`S | П | Python | 46 | 2026-12-02 | Nikon Z 5 C 1.50 extensions: custom shutter sound, histogram with level, grid styles, phot |
| 74 | `WonderLantern/z5-sapp-rescue`NEW | П | - | 3 | 2026-12-02 | Nikon Z 5: repair a broken MAIN firmware without opening the camera, via the boot loader's |
| 75 | `xioi/z6iifw_patch`NEW/S | П | C | 6 | 2026-12-02 | An open-source custom firmware extension framework for the Nikon Z6 II, enabling new featu |
| 76 | `11ly322/nextz5-fw`NEW | П | Python | 6 | 2026-12-02 | Nikon Z 5 (EXPEED 6) firmware container research: format, KDF, tooling |
| 77 | `piedecave/nikon-live-meter` |  | HTML | 0 | 2026-12-02 | Web App esposimetro Nikon Z6 III |
| 78 | `mistychirp/nikon-theme-kit`NEW |  | Python | 0 | 2026-12-02 |  |
| 79 | `n3therlands/n3therlands.github.io`NEW | П | HTML | 0 | 2026-12-02 | Emulate an experimental Nikon Z7 research machine in QEMU with browser control and a Bayer |
| 80 | `Iwasaki-Sako/NikonFG20`NEW |  | TypeScript | 0 | 2026-12-02 | App for my Nikon |
| 81 | `gr3enk/dusklapse`NEW |  | Rust | 1 | 2026-12-01 | Holy-grail timelapse control for networked cameras |
| 82 | `MJ-best/np3-lab`S | П | TypeScript | 6 | 2026-12-01 | Unofficial Mac app for Nikon Z Flexible Color recipes (.NP3). Insert your SD card to manag |
| 83 | `davejay95/stretch-response-figures`NEW |  | Python | 0 | 2026-12-01 | Finds the stretch-activated neuron in Nikon ND2 calcium recordings (baseline, held stretch |
| 84 | `abaeyens/qemu-expeed`NEW/S | П | C | 7 | 2026-12-01 | QEMU emulator of the Nikon Z 6II camera and its double Expeed 6 SoC |
| 85 | `mohameddekzi/nikon-institute`NEW |  | HTML | 0 | 2026-12-01 | Nikon Institute website |
| 86 | `cagfriend/nikon-z-remote`NEW |  | Java | 0 | 2026-12-01 | Android USB and Wi-Fi remote for Nikon Z cameras, with PTP/PTP-IP protocol and development |
| 87 | `jgirstmair/Convertodon`NEW |  | Python | 0 | 2026-12-01 | Convertodon is a Python/Tkinter tool that converts Zeiss CZI, Nikon ND2 and Luxendo micros |
| 88 | `WonderLantern/z5-qemu`NEW/S | П | C | 5 | 2026-12-01 | Experimental Nikon Z5 C 1.50 QEMU machine and UI research tools |
| 89 | `lcqqhahaha-gif/nikon-refurb-sniper`NEW |  | Python | 0 | 2026-12-01 |  |
| 90 | `Narrowcat/FReLIT-CMOS`NEW | П | C# | 3 | 2026-12-01 | One physical sensor. Multiple logical cameras. Non-destructive RAM firmware for programmab |
| 91 | `AbroadUmedaShota/A0CameraStitcher`NEW |  | C++ | 0 | 2026-12-01 | Windows tool for Nikon D750 dual-camera A0 planar capture and stitching |
| 92 | `PIPA12344/Fenestra-Z8-C311-source`S | П | C | 18 | 2026-12-03 | Public source for the Fenestra Nikon Z 8 C3.11 port, SDK, modules and build tools. |
| 93 | `aiaadikari-glitch/coolpix-p600-re`NEW | П | Python | 2 | 2026-12-01 | Nikon COOLPIX P600 firmware reverse engineering: decryption, Zoran Inflater decoder, RAW ( |
| 94 | `PuzzleFF/zfc-patchkit`NEW/S | П | Python | 14 | 2026-12-01 | Nikon Z fc firmware patchkit: camera-verified feature patches, reproducible from the offic |
| 95 | `PuzzleFF/zfc-shutter-converter`NEW | П | HTML | 0 | 2026-12-01 | Offline browser tool to convert audio into Nikon Z fc custom firmware shutter WAVs (8 kHz  |
| 96 | `969981/Nikon-Recipes`NEW |  | - | 1 | 2026-12-01 |  |
| 97 | `MarcoMartinezC/EE513Project1`NEW |  | HTML | 0 | 2026-11-30 | EE 513 Project 1, Nikon Z50 Camera Characterization |
| 98 | `billy-ngo/phase-fluor-microscopy-tool`NEW |  | Python | 0 | 2026-11-30 | Desktop app that turns Nikon .nd2 phase and fluorescence timelapses into videos, TIFF fram |
| 99 | `erik-sutton95/OpenZCine` |  | Swift | 75 | 2026-11-30 | open source iOS and Android app for controlling and monitoring the Nikon Z cinema line. |
| 100 | `Ackermancxy/z8-negative-auto`NEW | П | C | 1 | 2026-11-30 | In-camera color negative inversion and 3D LUT management for Nikon Z8 Fenestra |
| 101 | `jeiang/overshoot` | П | Zig | 0 | 2026-11-30 | iPhone camera app that emulates a 2012 Canon PowerShot and a 2007 Nikon Coolpix |
| 102 | `IEHSoftLabs-d-o-o/NikonCamera`NEW |  | C# | 0 | 2026-11-30 | Program for taking pictures with Nikon cameras for ArianaLab |
| 103 | `LuoStickmin/E4_HQ_VID`S | П | Python | 1 | 2026-11-30 | EXPEED 4 DSLR multi-model HQ video bitrate and menu-label patcher |
| 104 | `h4534470-cell/nikoniko`NEW |  | HTML | 0 | 2026-11-30 | ニコニコ |
| 105 | `18818474455/camera-connect-sdk` |  | - | 11 | 2026-11-30 | Pro-grade USB camera connectivity SDK for mobile — Canon, Sony, Nikon, Panasonic. Sub-1.5s |
| 106 | `South-Bridge/z8-single-point-subject-detection`NEW | П | Python | 2 | 2026-11-30 | Unofficial Nikon Z8 C3.11 patch: subject detection in Single-point AF, AF box + detection  |
| 107 | `nikonura/about_nikonura`NEW |  | - | 0 | 2026-11-30 |  |
| 108 | `LuoStickmin/Nikon-Expeed-4-and-5-firmware-tool`S | П | Python | 12 | 2026-11-30 | Firmware unpacking and analysis for Nikon Expeed 4/5 DSLRs (D750, D810, etc.), building on |
| 109 | `YCX81/nikon-slot-manager` | П | HTML | 1 | 2026-11-30 | Single-file offline browser manager for Nikon Fenestra memory card Picture Control slots ( |
| 110 | `YCX81/lut-to-np3`S |  | HTML | 13 | 2026-11-30 | Offline .cube LUT to Nikon Flexible Color (.NP3) Picture Control converter / 尼康云创 .NP3 离线  |
| 111 | `LuoStickmin/D780-QEMU`NEW/S | П | C | 0 | 2026-11-30 | Nikon D780 (EXPEED 6 / E6) firmware research prototype for QEMU 11.1.0: overlay machine, E |
| 112 | `Nikonus/Nikonus`NEW |  | - | 4 | 2026-11-30 |  |
| 113 | `Plena258/Plena258-NIKON-Z6-BIN-restore`NEW |  | - | 1 | 2026-11-30 | 针对网络上尼康Z6破解固件无法使用机内网络连接的问题做了修改 |
| 114 | `sa1to-asuka/Zync` |  | Dart | 5 | 2026-11-30 | Zync is an open-source Flutter application built around a focused workflow for Nikon Z-ser |
| 115 | `samumalol/PhotoGENicImport`NEW |  | JavaScript | 0 | 2026-11-30 | Shot-by-shot camera coach: Nikon + iPhone prototype with a Python backend and React web pr |
| 116 | `n3therlands/z7-qemu`NEW/S | П | C | 0 | 2026-11-30 | Emulate a Nikon Z7 research machine with a QEMU overlay and browser controller, running yo |
| 117 | `nikon1313/nikon1313.github.io`NEW |  | HTML | 0 | 2026-11-29 | Transform VS Code into floating rounded islands with native macOS and Windows 11 glass blu |
| 118 | `WonderLantern/wonder-lantern-z7`NEW | П | Python | 3 | 2026-11-29 | Nikon ℤ 7 C 3.80 extensions: custom grid styles, virtual horizon type, etc. Bring your own |
| 119 | `Desktop-Tooling/nikon-camera-bridge`NEW |  | JavaScript | 0 | 2026-11-29 | Webcam Bridge for Nikon: use your Nikon USB webcam in Zoom, Teams, or OBS as a virtual cam |
| 120 | `sergdruzhynin/nikon-d5200`NEW |  | HTML | 0 | 2026-11-29 |  |
| 121 | `sourcekatsudon/Youtube-nikoniko-danmaku`NEW |  | - | 0 | 2026-11-29 |  |
| 122 | `harrymings/NFView` |  | Python | 1 | 2026-11-29 | A fast Windows preview and photo review app for Nikon RAW (NEF) files. |
| 123 | `sedirk/nikon-z-astro-firmware`S | П | Python | 7 | 2026-11-29 | Nikon Z-Series Astro RAW, Star-Eater Bypass & Extended Shutter Firmware Suite (Currently s |
| 124 | `githintz/Nikon-transfer`NEW |  | Kotlin | 0 | 2026-11-29 |  |
| 125 | `cskx097986/nikon-d5300-firmware-patch`NEW | П | Python | 0 | 2026-11-29 | Firmware patch for the Nikon D5300 (C 1.03): NEF compression choice and a switch that bypa |
| 126 | `AchooLuv/NikonLink`S |  | Kotlin | 13 | 2026-11-29 | 尼康图传 NikonLink：尼康 Z 系列相机的无线图传，支持实时取景、点屏对焦、遥控快门、间隔拍摄。简单易用 · 稳定连接 · 极速传图 · 全功能遥控，SnapBridge  |
| 127 | `acta-lgtm/nikon-z-display5-persistence-case-zf` | П | TeX | 1 | 2026-11-29 | Analysis of Nikon Z f Info-display state transitions and persistence behavior. |
| 128 | `waiw18/video-to-camera-mov`NEW/S |  | Python | 1 | 2026-11-29 | 把普通电脑视频转成尼康相机能直接播放的 MOV（验证机型：Nikon Z5II） |
| 129 | `xtd1145/z6ii-fw-lab`NEW/S | П | C | 2 | 2026-11-29 | Nikon Z6 II firmware lab: QEMU machine scaffold, web console, analysis scripts (no firmwar |
| 130 | `WonderLantern/z63-qemu`NEW | П | Go | 22 | 2026-11-29 | emulator for nikon z6iii |
| 131 | `YCX81/z8-qemu`S | П | C | 10 | 2026-11-29 | Experimental Nikon Z8 C3.11 QEMU emulator with native menus and simulated RAW live view; s |
| 132 | `YCX81/fenestra-z8`S | П | C | 5 | 2026-11-29 | Emulation-only Fenestra port for Nikon Z8 C3.11. CC BY-NC-SA 4.0 with photography permissi |
| 133 | `nozamdavid/nikon-timelapse-system`NEW |  | Python | 0 | 2026-11-28 |  |
| 134 | `animeemorave/nikonenkoegor-docker-lab10`NEW |  | Dockerfile | 0 | 2026-11-28 |  |
| 135 | `AaronyfDesign/see-through-camera`NEW |  | C | 2 | 2026-11-28 | Composite your photo into a Nikon camera's rear LCD with EXIF info — a client-side waterma |
| 136 | `xyl-g/Nikon-Pill`S | П | Swift | 2 | 2026-11-28 | 💊 Native desktop firmware patch builder for Nikon Z8 (C 3.11) — SwiftUI (macOS) + WinUI 3  |
| 137 | `Querybuild/nikon-nx-studio-2026`NEW | П | Rust | 326 | 2026-11-28 | Nikon Nx Studio 2026 for Windows 10/11. Edits and organizes RAW photos from Nikon cameras, |
| 138 | `Anasshlaibi/nikon-zr-opengate-lab`NEW | П | Python | 4 | 2026-11-28 |  |
| 139 | `vzloy/Intelligent-Microscopy`NEW |  | - | 0 | 2026-11-28 | Structured microscope reference files for LLM-assisted experiment planning in bioimaging a |
| 140 | `VanyaNikonorov/SII_labs_Nikonorov_IVTIIbd-41`NEW |  | Python | 0 | 2026-11-28 | Никоноров И., ИВТИИбд-41 |
| 141 | `Pinksert/D300-emulator-analysis`S | П | Python | 2 | 2026-11-28 | Function-level emulation of the Nikon D300 main CPU firmware (Fujitsu FR, B-section): disp |
| 142 | `nikowong8221-png/niko-`NEW |  | - | 0 | 2026-11-28 | Nikon |
| 143 | `metril/nikon-camera-control`NEW |  | Python | 1 | 2026-11-28 | Web controller for the Nikon D500 over USB: live view, capture, time-lapse, bracketing, fo |
| 144 | `andreasmalataras/D3S-Manual-focus-Trap`NEW | П | Python | 0 | 2026-11-28 | Nikon D3S custom firmware: trap focus for manual-focus lenses |
| 145 | `mazls/lumio`NEW |  | C# | 3 | 2026-12-01 | A modern, touch-optimized photobooth software for Windows, Linux & Android. Built for part |
| 146 | `ldx-ckz/nikonikoni_blog`NEW |  | Astro | 2 | 2026-11-27 | A personal blog |
| 147 | `2kpurple/nikon-cloud-res`NEW |  | JavaScript | 0 | 2026-11-27 |  |
| 148 | `XinmiaoZhao/NikonFirmwarePatch`S | П | Python | 637 | 2026-11-27 | Experimental Nikon Z8 C 3.11 firmware patch builder: 3:2 open-gate N-RAW, desqueeze, ProRe |
| 149 | `iAlias/ReflexMaster`NEW |  | Vue | 0 | 2026-11-27 | Corso di fotografia reflex Canon e Nikon, 19+ lezioni con diagrammi SVG originali |
| 150 | `errchka/os_labs_Nikonova`NEW |  | C | 0 | 2026-11-27 | Все лабораторные работы по Операционным системам Никоновой А., М8О-208БВ-25 |
| 151 | `wchyumo2009/nikonmetronome`NEW |  | Java | 0 | 2026-11-27 |  |
| 152 | `nikonotex/nikonote`NEW |  | TypeScript | 0 | 2026-11-27 | a markdown notebook |
| 153 | `teoteo/focus-stack` | П | Python | 1 | 2026-11-27 | Focus stacking on the microscope from macOS: myFocuserPro2 or Ardufocus focuser + Nikon/Ca |
| 154 | `UtopiaXC/UtopiaNikon`NEW |  | Dart | 0 | 2026-11-27 | A Cross-Platform Wi-Fi Controller for Nikon D-Series DSLR Cameras. |
| 155 | `brinchj/astrostacker`NEW |  | Rust | 0 | 2026-11-27 | Custom astro stacker for my Nikon camera and amateur hobby photos |
| 156 | `xibie111/Leica-M9-For-Nikon`NEW |  | C | 0 | 2026-11-27 | 尼康 NEF 照片的徕卡 M9 风格本地处理工具，支持全尺寸输出、图形界面与批量队列。模型及原有渲染管线来源见 README。 |
| 157 | `xDuyHoangg/nikon-d7000-vietnamese`NEW | П | Python | 1 | 2026-11-27 | Nikon D7000 Firmware v1.05 Vietnamese Localization, 36px Bitmap Font Generator, Anti-Brick |
| 158 | `Nikon59/Nikon59` |  | - | 0 | 2026-11-27 |  |
| 159 | `Cooljoes/PixelBridge`NEW |  | Swift | 11 | 2026-11-26 | A wireless camera transfer prototype for iPhone and iPad. Discover cameras over Bluetooth, |
| 160 | `missingno7/nevtoraw`S | П | C++ | 0 | 2026-11-26 | Raw photos extractor from Nikon NEV raw video |
| 161 | `Nikonikotee/Nikonikotee.github.io`NEW |  | HTML | 0 | 2026-11-26 |  |
| 162 | `LuoStickmin/nikon-l-data`NEW/S | П | Python | 0 | 2026-11-26 | Nikon L firmware (Distortion Control Data) research: container format, CRC16, XOR obfuscat |
| 163 | `activexray/nkscan` |  | Rust | 71 | 2026-11-26 | Cross-platform, performant driver for Nikon (coolscan) film scanners |
| 164 | `HugoDijkstra/picture-control-studio`NEW |  | Python | 0 | 2026-11-25 | Design Nikon Picture Controls (.NP2/.NCP) — film looks, RAW preview, SD-card install. Buil |
| 165 | `jhnnsrs/nd2-converter` |  | Python | 0 | 2026-11-25 | Converts Nikon ND2 files into mikro datasets natively, with NIS-Elements' own metadata (Ar |
| 166 | `LuoStickmin/D750-QEMU`S | П | Python | 2 | 2026-11-25 | D750 firmware research: QEMU validation prototype (M0), LCD dump, 1080p 64/60 Mbps bitrate |
| 167 | `nikon0iT/nikon0iT`NEW |  | - | 0 | 2026-11-25 | Niko Polis public GitHub profile |
| 168 | `nikon0iT/nikon0it.github.io`NEW |  | HTML | 0 | 2026-11-25 | Official public profile for Niko Polis |
| 169 | `frenkees/NEF_Galerie`NEW |  | Python | 0 | 2026-11-25 | Z NEF souborů vytvoří jeden HTML soubor pro výběr fotek klientem (PC i Android). Python +  |
| 170 | `tanyaflos76/OS_labs_Nikonova`NEW |  | C | 0 | 2026-11-25 |  |
| 171 | `foertsch/muscle-section-quant`NEW |  | Python | 0 | 2026-11-25 | Whole-section quantification of mouse muscle histology in Nikon ND2 scans: dystrophin per  |
| 172 | `mouseos/nikon-coolpix-b500-research`NEW |  | Python | 0 | 2026-11-25 | Nikon COOLPIX B500 ファームウェア (V1.5) の構造とコードの調査記録 |
| 173 | `phanxuanquang/Adobe-Camera-Profiles-Unlocker`NEW | П | C# | 170 | 2026-11-25 | Unlock Fujifilm, Canon, Nikon and other brands' camera profiles for your camera in Adobe L |
| 174 | `Origami-Forever/nikon-z50-3x3-grid`NEW | П | Python | 1 | 2026-11-25 | Nikon Z50 C 2.60 data-only 3x3 framing-grid patch tooling; no firmware binaries included |
| 175 | `hpfdentalsolutions/hpf-photoflow`NEW | П | - | 0 | 2026-11-25 | Dental photography workflow. Clinical photography without friction: from the Nikon camera  |
| 176 | `Axel051171/dng-channel-tool`NEW |  | Python | 2 | 2026-11-25 | All-in-one color channel swap, IR photography toolkit, and universal camera preset convert |
| 177 | `lukaj99/ticoraw`S |  | Rust | 2 | 2026-11-24 | Clean-room, bit-exact Rust decoder for Nikon High Efficiency (HE/HE*) NEF raw files — into |
| 178 | `warmingsmile/nikon_link`NEW |  | Kotlin | 0 | 2026-11-24 |  |
| 179 | `pfyhr/ls50-scan`NEW |  | Python | 0 | 2026-11-24 | Command-line scanning for the Nikon Coolscan LS-50 on macOS: auto-cropped strips, raw 14-b |
| 180 | `AWOD-Team/awod-dataset4`NEW |  | - | 0 | 2026-11-24 | nikon |
| 181 | `rendeyuwei/easy-ncp-pic`NEW |  | TypeScript | 0 | 2026-11-24 | EasyPic — browser-based photo filter tool using Nikon Picture Control (.ncp) filters |
| 182 | `Andrew58555/PKG_2026_Nikonchuk_11b` |  | JavaScript | 0 | 2026-11-24 |  |
| 183 | `jrmckenzie/F5Exiftag`NEW |  | Python | 1 | 2026-11-23 | Tool for Nikon film camera users to import saved shooting data into the EXIF tags of digit |
| 184 | `20Luisma/Nikoncoach`NEW |  | PHP | 1 | 2026-11-23 | AI-powered photography coach for Nikon cameras in PHP 8.4 with PHPStan, PHPUnit (>83% cov) |
| 185 | `icxnc1/nikon-z8-rust-builder`NEW/S | П | Rust | 2 | 2026-11-23 | Open-source Nikon Z8 Rust patch builder GUI, Windows/Linux executables, reproducible verif |
| 186 | `icxnc1/nikon-z8-project-status` | П | HTML | 0 | 2026-11-23 | Public, sanitized status monitor for Nikon Z8 firmware emulator research; no Nikon binarie |
| 187 | `A2Sumie/NijiN.WaveletRawDec`S | П | C++ | 0 | 2026-11-23 | nijinWVDC — Clean-room multi-threaded C++17 decoder for the two wavelet-compressed camera  |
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
| 198 | `LuisVergara-kun/d3500-expeed4-research`S | П | - | 2 | 2026-11-21 | Independent reverse-engineering research on the Nikon D3500 (EXPEED 4) — docs + evidence.  |
| 199 | `wchyumo2009/nikon` |  | Java | 0 | 2026-11-27 | a piano metronome for android |
| 200 | `AstroWimSara/SolarEclipseWorkbench` |  | Python | 23 | 2026-11-21 | Plan and automate solar eclipse photography: contact times for your location, timed script |


## 2. НОВОЕ с 22.11 — детальный разбор (по убыванию ценности для нас)

### 2.1. Прямо наша камера/платформа EXPEED 6

| Репо | Что умеет | Чем полезно НАМ |
|---|---|---|
| `Origami-Forever/nikon-z50-3x3-grid` ✱NEW, ★1 | **Патч ровно Z50 (I) C 2.60**: data-only правка сетки кадрирования d8 с 4×4 на 3×3. Меняет только 6 счётчиков шаблонов (`03 00`→`02 00`) по адресам **0x106627C2/CE/E2/EE, 0x10662802/0E** + 2 байта CRC модуля EG163060.BIN. Есть билд-инструменты (Python, только stdlib), независимый аудитор `verify_candidate.py`, SHA-256 стока `Z_50_0260.bin` = `69745c9e…542e49` (31 972 272 Б) и готового модуля `241afae2…2a1` (31 404 090 Б — **тот же размер модуля EG1630, что у wonder-lantern-z50-firmware**). Не распространяет прошивку/ключи: 768-байтовую legacy XOR-таблицу просит класть в `firmware/legacy_nikon_mask.hex` или использовать JSON от `nikon-fw-key-tool` | (1) **Независимое подтверждение всего нашего конвейера пересборки EG1630 C2.60** (декод→патч→CRC→камера принимает); (2) конкретные адреса данных сеток в EG-модуле (0x10662xxx) — соседний регион к нашим правкам; (3) их схема «уверенность/тест-план/откат» в билд-спеках — хороший шаблон оформления наших патчей |
| `11ly322/nextz5-fw` ✱NEW, ★6 | «NextZ5»: полный инструментарий контейнера **Z 5 (EXPEED 6) C1.50** — decrypt/verify/mkmodule; формат контейнера разобран до байта (20-Б дайджест + 12 неизвестных + 32-Б plaintext + каталог + модули + хвостовой CRC); **XOR-маски T1/T2/T3 (3×256 Б, период 16 МиБ) заявлены ОБЩИМИ для Z5/Z6/Z7II/Z50/Z6II/Z8**; голый модуль `EG1650??.BIN` с карты принимается камерой (проверка только CRC16 модуля), **дайджест контейнера обходится** — подтверждено на железе лестницей 1.50→1.51→1.52; патчи: verify→0, 900 с, 24 ч, **таблица битрейта (135 Мбит/с на 1.53)**, «дыры»; v1.2 = интеграционный пакет из 20 функций (звук затвора, сетки 3×3/2×2, зебры, гистограмма+уровень, свои DISP0–3, timed Bulb, кадры 4:3/5:4/2.33:1, зерно FUJI400/HP5, ускорение USB-чтения, PTP по USB, ускорение серий…) с архитектурой «в прошивке только крючки, код на карте в Z5APP.BIN» | Самый близкий «родственник» нашего контейнера: (1) их `docs/digest.md` — KDF EXPEED 6 и цепочка дайджестов — сверить с нашей пересборкой EG1630; (2) подтверждение «маски универсальны, включая Z50» — валидация наших ключей; (3) трюк «версия сравнивается по ИМЕНИ файла EG1650??.BIN» — вероятно, то же у EG1630; (4) их патчи 900 с/24 ч/битрейт — готовые точки для аналогов на Z50; (5) Z5APP.BIN = второй после Fenestra образец «функции на карте» |
| `Plena258/Plena258-NIKON-Z6-BIN-restore` ✱NEW, ★1 | Ремонт «сломанного Wi-Fi» в чьём-то крякнутом Z6-BIN: нашли, что автор мода на «длинную выдержку» **подменил обработчик Tv и скопировал таблицу сервисов экспозиции (109→119 записей)**, а PTP-стек использует эту таблицу; ещё 2×4 байта в «реестре» отличались от стока. Вернул сток-байты — сеть работает вместе с кряк-функциями. Прошито на Z6 по каналу «файл на карту → меню обновления» | (1) ещё одно доказательство, что контейнер EXPEED 6 принимает неподписанные правки; (2) **структура таблицы сервисов экспозиции/Tv на EXPEED 6** — прямой след для наших правок выдержек/лимитов; (3) метод «дифф с стоком по реестру» для поиска побочных эффектов модов |
| `11ly322/z5-fw-research` → закрыто преемником | — | старое имя уже в sources; заменить на nextz5-fw |

### 2.2. SAPP-направление (наш USB/SAPP-путь оживления)

| Репо | Что умеет | Чем полезно НАМ |
|---|---|---|
| `WonderLantern/z5-sapp-rescue` ✱NEW, ★3 | **Проверено на железе 02.12.2026**: ремонт убитой MAIN на Z 5 C1.50 БЕЗ разбора — через карточный путь бутлоадера `SAPP*.BIN`. Файл опознаётся только по последним 16 байтам (`"SAPP"`, адрес загрузки, Device 3, Model 6) — **без подписи, шифрования и CRC**. Спасатель: читает карточный файл, блочно сравнивает с NOR, пишет только отличия (16-бит параллельный NOR AMD-команды, 128 КиБ блоки, Micron MT28EW512ABA), проверяет всё и возвращает управление стоку. **Критичный операционный вывод: на кирпиче главный CPU уже запит и крутится в цикле бутлоадера — «3 кнопки (OK+MENU+зум)+включатель» НЕ сработают; нужно жать 3 кнопки ДО УСТАНОВКИ БАТАРЕИ** (EX проверяет кнопки только в процедуре подачи питания). CRC-32 бутлоадера Z5 = `0x3A49FEA7`; вход: бит 9 @0x0428201C от EX PE1; MMU/кэш выключены, все ядра входят одновременно; запись на карту — через собственный SD-драйвер бутлоадера секторами в шаблонный файл. Код отозван 02.12 (не clean-room: таблицы инициализации панели скопированы из прошивки), остались только доки + `docs/SAPP_DATA_IO.md` (чтение карты, журналы на карту, чтение/запись NOR, «почтовый ящик» через таймерные регистры, LED слота) | **Это ровно наш SAPP-механизм, доведённый до спасения кирпича.** (1) Чек-лист безопасного NOR-писателя; (2) операционный регламент «кнопки до батареи» — обязателен для нашей инструкции по SAPP-оживлению Z50; (3) SAPP_DATA_IO — карта↔NOR↔ПК без MAIN (наш USB-консольный путь дополняется карточным журналированием); (4) предупреждение: MMU-on-вызовы чужого SD-драйвера пишут мимо (0x10000000 отображён в RAM) — учесть в наших харнессах |
| `WonderLantern/z30-sapp` ✱NEW, ★3 | Bare-metal SAPP.BIN для **Z30 (тот же EXPEED 6, что Z50)**: среда восстановления с LCD bring-up из NOR BootLoader — меню, просмотр SD, бэкап NOR на карту, сверка/восстановление официального пакета, USB-пробник. **Код и данные отозваны** (та же чистка, что у z5-sapp-rescue); в репо осталась методология: Python-генерация asm + freestanding C, GNU Arm, единый образ с фиксированным адресом, UI как «список draw-операций» с Python-референсом и попиксельным сравнением, **Unicorn-тесты всего образа без железа** (MMIO-колбэки, модели SD/NOR/копроцессора, fuzz случайными нажатиями), безопасность: «только-чтение сначала», двухшаговое подтверждение опасного, экран как диагност при зависании | (1) Готовая инженерная методология «SAPP-приложение на EXPEED 6 с экраном» — взять архитектуру и тестовый стенд Unicorn, не код; (2) подтверждение, что на Z30 бутлоадер грузит SAPP с карты — почти наверняка то же на Z50 (у нас SAPP уже используется); (3) паттерн «экран = лог» для отладки без консоли |

### 2.3. Open gate / RAW-видео / битрейт (наше потолочное направление)

| Репо | Что умеет | Чем полезно НАМ |
|---|---|---|
| `Anasshlaibi/nikon-zr-opengate-lab` ✱NEW, ★4 | Исследовательская лаборатория **Nikon ZR** (EXPEED 7, новая кино-линейка, эмулятор-only, DO_NOT_FLASH). Из реальных .R3D-файлов доказано: полный конверт считывания сенсора **6064×4040 (3:2)**, 16:9 = обрезка 312 строк сверху/снизу (NCTG-тег 0x0200001b = `[6, 6064, 4040, 6064, 3416, 0, 312]`). Формат кадра NR3D/TICO-RAW разобран: 0x400-Б заголовок NRAW/NRFM/NRFH/NRTH, «CONTACT_INTOPIX» 0xFF12, 54 вертикальных слайса 0xFF20 по 16 прецinct'ов, хвостовой слайс. Синтетический 3:2 .R3D (6048×4032, 64 слайса) реально декодируется REDCINE-X. C-движок open gate 6K (6048×4032, ID 0x7FA0) собран как **Fenestra .wlm карточный модуль** (144-Б FxCaptureProfile, армит AK64 ldaxrh/stlxrh, бюджет N-RAW слота 7 763 456 Б); 4K 3:2 (0x7FA1) отключён до трассировки. Гид по Ghidra-диффу Z6III C2.01 → ZR C2.00; авто-локатор хуков (AArch64 пролог + eDSID + OG_FACTORS + code caves 128/384 КиБ); верификация в `zr-qemu -M nikon-zr-lab` | **Главная методологическая подпитка нашего open gate**: (1) доказательство «конверт физически 3:2, 16:9 — это кроп в таблицах строк» — та же модель, что наш потолок 3840×2560; искать у Z50 тег/таблицу `[…, полная высота, …, кроп-строки]`; (2) их синтетический приём «достроить слайсы до 3:2 и проверить в пост-софте» применим к нашим H.264-потокам; (3) формат Fenestra .wlm + FxCaptureProfile — референс для карточных модулей VDLAB; (4) N-RAW слот-бюджет/индексы качества — если пойдём в RAW-видео |
| `papepopa/d7200fw` ✱NEW, ★0 | **D7200 C1.04, проверено на камере**: HQ-видео 64/60 Мбит/с (порт Nikon-Patch D5300/D3300); `co64` — 64-бит офсеты чанков MOV для клипов >4 ГиБ на exFAT (v2b, т.к. v2a портила клипы!); таблица клипов `xl` до **9:00:00**; поле времени с часами/elapsed; **отдельный билд «debug bridge»: новый вендорский PTP-опкод 0x90D0 — read-only peek произвольной RAM 0x10000000–0x27FFFFFF (384 МиБ) по USB/PTP-IP, много сессий без клина**. Пайплайн: JSON-спеки, побайтово воспроизводимая пересборка, selftest-гейты, SHA-256 | (1) **PTP RAM-peek опкод — кандидат №1 для нашего USB-консольного тулинга** (мы читаем память через SAPP; вендор-опкод даёт чтение из живого стока); (2) их «обёртка >4 ГиБ» — прямой паттерн, если поднимем битрейт на Z50 и упрёмся в 4 ГиБ FAT32/exFAT; (3) дисциплина спеков/откатов — образец |
| `cskx097986/nikon-d5300-firmware-patch` ✱NEW, ★0 | D5300 C1.03 (сделано ИИ, проверено на одной камере): меню выбора NEF-сжатия (lossy/lossless/uncompressed вместо только lossy) + переключатель **«Bypass RAW corrections»**: выкл star-eater, плохие пиксели не трогаются, пол RAW 600→372, нейтрализована цвето-шейдинг-коррекция (нет концентрических колец на стаках), dark current остаётся в файле. Всего 359 Б правок (264 Б нового кода). [`docs/pipeline.md`](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/docs/pipeline.md) — **пошаговый разбор всего RAW-пайплайна камеры с формулами** и как искать те же шаги в других камерах | Методика «как найти и выключить ISP-коррекции RAW» — перенести на EG1630 Z50: наши астро/качественные цели (чистый RAW, гейн-гребёнка, кольца) закрываются той же дорогой, что у sedirk/Z6 и этой работы |
| `JKWTCN/z7ii-extensions` (обновлён 12-03, ★22 +13) | Z7II: теперь **28+ железо-проверенных функций**, с 22.11 добавлены: **RAW-видео! — запись RAW12 ZRV в камере с дубль-записью, сегментами и экспортом CinemaDNG**; видео-медленные выдержки до 1 с (1080p/4K M-режим); pixel shift 4/8/16/32 NEF с **машинной IBIS-автокалибровкой** (точность IBIS 0.5±0.05 px не гарантирована — калибруйся перед съёмкой); bird AF; autofocus-recovery после заслонения; FTP-аплоад (буфер 4 МиБ); браузер-галерея обеих карт; композишн-оверлей с прозрачностью; локализация zh-TW/zh/en | Z7II = наш EXPEED 6 (два процессора). (1) **RAW-видео на EXPEED 6 существует и работает** — доказательство возможности N-RAW-класса функций на нашем поколении (у нас даже HEVC нет, но ZRV-путь показывает, где в конвейере RAW пишется на карту); (2) pixel shift через IBIS-сервис — у Z50 тоже есть IBIS; (3) пре-кэпчер JPEG+RAW; (4) их SDK/plugins — сверить с нашим NKA-API |

### 2.4. Эмуляторы QEMU (новые/обновлённые)

| Репо | Что это | Ценность для нашего QEMU-стенда Z50 |
|---|---|---|
| `WonderLantern/z63-qemu` ✱NEW, ★22 (Go) | **Новая машина `nikon-z63` (Z 6III)**: 57 патчей на QEMU 10.2.4. EXPEED 7: RTOS на 3×Cortex-A53 + **Linux на 4-м ядре** (камерное приложение живёт в Linux 4.14!); корпусной MCU — моделированный STM32F4 со своим firmware, общается по реальному frame-link (кнопки через I2C-экспандеры, верхний LCD, часы). Загружается до GUI, тач/драг/пинч, live view из синтетического Bayer, JPEG 6048×4032 на эмулированный CFexpress (QEMU nvme, форматируется камерой), standby, playback-превью, **синтетический объектив на серийном канале 8 МГц + wake/ready** (Z-байонет!), hot-plug карт, диски/режимы через QOM. Слабые места задокументированы: playback стопорится на ресайзере, механика/EFCS стопорит, USB/PTP отвечает но зависает в upload-priority, Wave5 (x264/x265) встроен, но запись не завершена. Правило машины: **необслуживаемый доступ = стоп VM + печать PC**, никогда не изобретать значения | (1) Богатейший референс моделирования «MCU + главный SoC + байонет + карты» — повторить для M-10V (наш SC2000A: у нас тоже есть EX/MCU-копроцессор!); (2) TCG-плагины z63log/z63watch/z63ftrace — готовый инструментарий трассировки; (3) модель Wave5 кодека и NAND/serial-NOR/CFexpress раскладки; (4) их «Linux на 4-м ядре EXPEED 7» — интересный контраст с нашим r48-портом: у Nikon на старших телах Linux уже штатно живёт в прошивке |
| `WonderLantern/zr-qemu` ✱NEW (внёсся в топ через opengate-lab) | ZR C1.11 на QEMU 10.2.4, устройство EXPEED7 общее с z9-qemu. **В эмуляторе подтверждена настоящая ЗАПИСЬ**: 4K HEVC Main10 29.97 (909 кадров/30.33 с) и **6K R3D NE 59.94 (1803 кадра/30.08 с)** — два полных старт/стоп цикла, независимый рендер RED; shared441 (23.10): очереди 1/1000 с. Кодеки — x265/x264 (функциональные), ISP/JPEG — хостовые реализации; оригинальные алгоритмы ISP/DSP не выполняются. Требует «fingerprinted captured resources» помимо MAIN | Второй живой пример «RAW/HEVC-конвейер пишется в эмуляторе». Для нас: (1) их способ прокидывания файлов-ресурсов и «недостающие входы = явная ошибка» — хороший UX стенда; (2) логика квалификации записи (проверка кадров, byte-identity) — шаблон для наших acceptance-тестов |
| `abaeyens/qemu-expeed` (обновлён 12-01) | Z 6II с **двойным EXPEED 6** в QEMU | pull — ближайший к нашему M-10V двойному ядру стенд |
| `LuoStickmin/D780-QEMU` (11-30) | D780 = **EXPEED 6** boot-chain прототип | pull — EXPEED 6 конкретно |
| `LuoStickmin/D850-QEMU` (12-03), `YCX81_z8-qemu` (11-29), `WonderLantern_z5-qemu` (12-01), `xtd1145_z6ii-fw-lab` (11-29) | плановые обновления | pull-лист |

### 2.5. Разное низкоуровневое / RE-методы

| Репо | Что умеет | Полезность |
|---|---|---|
| `Narrowcat/FReLIT-CMOS` ✱NEW, ★3 | **D5100 (EXPEED 2, IMX071)**: во время Live View по штатному USB загружается 1.7-КБ программа в RAM (без правок ROM), перехватывает шину сенсора, подменяет параметры Live View на **still-параметры 14 бит** (тайминг-генератор EI-155: 29.0→35.0 мкс строка; сенсор MODE 0; фронтенд unity gain, Big-Endian DMA) и делает **региональную экспозицию по строкам** — один сенсор = несколько «логических камер» (нижняя половина копит 4.5 с, верхняя снимает кадры 0.1 с). Полные карты регистров и USB/SPI-протокол в `docs/hardware-contract.md` | Мощнейший приём «USB-канал → RAM-инъекция → прямой контроль сенсора в обход стока». Для Z50: наш SAPP/USB-консоль потенциально умеет то же — подмена режима фронтенда (10-бит LV ↔ 14-бит still) даёт RAW-класс данных из живого видеотракта; doc-формат «hardware contract» — образец |
| `aiaadikari-glitch/coolpix-p600-re` ✱NEW, ★2 | COOLPIX P600 (Zoran COACH, MIPS32, ThreadX+Linux): шифрование = **XOR-поток T1[i&0xFF]^T2[(i>>8)&0xFF]^T3[(i>>16)&0xFF]** (таблицы = `g_ucFRM_ScrambleTable`, бутстрапятся из паддинга образа!); целостность = 32-бит байтовая сумма, без подписи; Zoran Inflater = DEFLATE с кастомной сериализацией таблиц, правило кадрирования чанков `stored*8 == roundup(bits+65,1024)` (нарушение = кирпич, у автора он случился — есть POSTMORTEM); RAW (NRW) разблокирован и снят на камере (12-бит CFA); ~121k символов линкermap | (1) **Трёхтабличная XOR-схема T1^T2^T3 — та же, что в наших контейнерах Nikon** — теперь видна и на Zoran-ветке: это «фирменная» конструкция Nikon, кандидаты на универсальный бутстрап ключей из паддинга; (2) посмертный разбор кирпича = готовый чек-лист инвариантов перед прошивкой; (3) методика диффа меню-ресурсов |
| `mouseos/nikon-coolpix-b500-research` ✱NEW, ★0 | B500 (SPCA6350, SUNP BURN FILE): подписи нет (магич. строки + memcmp после записи); RAW-функция в коде есть (0x803672C0), но не вызывается из UI; **UVC-стек в прошивке включается командой `pc` отладочной консоли**; **заводской тест-режим включается файлом `EnableTest.txt` на SD**; лимиты ISO/выдержки/видео (1800 с, битрейт) — чисто софтовые (AE entry table); HDR (Morpho) и WDR/SuperRes в ISP присутствуют, но не конфигурированы | Двух скрытых каналов («отладочная консоль», «EnableTest.txt») стоит поискать и на Z50 — у EXPEED-тел такие сервисные входы исторически есть; подтверждение «все лимиты — софт» |
| `iampaulc/open-camera-firmware` ✱NEW, ★34 | Мульти-брендовый RE-тулкит (126 моделей, 1M+ декомпилированных функций Ghidra): Nikon-секция — **23 DSLR (EXPEED 2/3/4), XOR+nkpack, CFW-FULL** с полным decrypt/unpack/repack/encrypt и roundtrip SHA-256; компаньон-репо на каждую модель (с декомпиляцией и распакованной прошивкой внутри — юридически сомнительно, но для чтения полезно) | Огромный корпус декомпиляций EXPEED 2/4 для паттернов (меню-движки, AE-таблицы, IQ-данные) — сверять с нашими EG-структурами; качать только главный тулкит (per-model репо — по потребности) |
| `South-Bridge/z8-single-point-subject-detection` ✱NEW, ★2 | Z8 C3.11 (внутр. 04.47): детекция субъекта в Single-point AF (движок в прошивке уже есть, не подключён producer); шим-продюсер от Z9 5.30 + маски режимов; UI-патч «комбо-состояние»; **чекбокс живёт в «дыре» штатного блока настроек** — переживает выключение без своего драйвера флеша; всё in-place, boot-префикс не тронут; lite-сборка 1 552 Б | (1) приём «unused aligned gap в заводских настройках как persistent-хранилище» — готовый способ хранения нашего конфига без расширения NOR; (2) минимальный патч 1.5 КиБ — образец «lite» сборок |
| `Ackermancxy/z8-negative-auto` ✱NEW, ★1 | Fenestra-плагин (.wlm) для Z8: инверсия цветного негатива в камере — сканирует JPEG (стриминг статистики без полной decode 45 МП), строит 33×33×33 3D LUT, подключается к штатному «Select LUT»; пикировщик фото, авто-кроп по JPEG-блокам без requant, менеджер LUT с удалением | Карта возможностей SDK Fenestra: JPEG decode/stream из модуля, запись на карту, интеграция с LUT-пайплайном камеры — сверять с нашим NKA-API при дизайне плагинов |
| `andreasmalataras/D700-Manual-focus-Trap` (+D3S) ✱NEW | Trap focus на D700: суб-CPU — **Renesas H8SX** (не Fujitsu FR как у D3/D3S), логика спуска реверсирована с нуля; патчится только A-часть пакета; раскладка «A=sub-CPU (спуск/AF/замер), B=main CPU (меню/EXIF)» | Низкоприоритетно для Z50 (другое поколение), но подтверждает: у двухчиповых Nikon «кнопочная» логика живёт в суб-CPU — у Z50 это наш EX/MCU; приём «патч только одной части пакета» полезен |
| `WonderLantern/wonder-lantern-z7` ✱NEW, ★3 | Z7 C3.80 сид-лоад: бут-загрузчик `EG161080.BIN` (в MAIN) + карточный `Z7APP.BIN` + `Z7MENU.DAT`; **если Z7APP.BIN не найден — загрузчик уходит в штатные функции**; v2.0 железо-проверено: сетки 2×2/3×3, новый электронный уровень (Type A как Z8 3.12), гистограмма+уровень, батарея %, ISO-даблклик, AF-C по AF-ON при AF-S, фокусное, подменю суб-селектора; Windows one-file builder (без Python/LLVM); QEMU-интеграция через `FenchylFeng/z7-qemu` | Архитектурный референс «загрузчик в MAIN + всё на карте + фолбэк» — самая безопасная схема доставки наших модов на Z50; ABI-контракт loader↔card-модуль (contract_sha256) |
| `tylermcm/nikon-z7-extensions` ✱NEW (переименование нашего `tylermcm_WonderLanternZ7`), ★12 | Тот же проект: **pixel shift 4/8/16 подтверждён на железе 28.11** (IBIS сдвиги ≤0.15 px, merge без демозаики `merge_z7_pixel_shift.py`), звук затвора в Silent (WAV с карты, 10 слотов, том 1–9), перевёрнутые фото (EXIF Orientation 3 + поворот playback), сетки/батарея/DISP-пресеты | Переклонировать под новым именем; их IBIS-сервисные вызовы и merge-математика — если сделаем pixel shift на Z50 |

### 2.6. Прочее заметное (низкий приоритет, на радар)

- `daqwankoenig/nikon-coolpix-research` ✱NEW — переименование/расширение нашего `daqwankoenig_nikon-p510-research`: методология «цели-на-каждую-модель» с матрицей статусов; пока «TO BE FILLED» — следить.
- `PuzzleFF/zfc-shutter-converter` ✱NEW — браузерный WAV→8 кГц/16-бит PCM с записью на SD (File System Access API) для zfc-patchkit v2.0 (у нас в sources; pull — там v2.0).
- `xChipics2/Open-Liveview` ✱NEW, ★2 — libgphoto2-типер с зебрами/фальс-колором/LUT — host-side, нам не нужно, но список функций показывает ожидания пользователей.
- `metril/nikon-camera-control` ✱NEW — веб-контроллер D500 (live view, стекинг, bulb) — host-side.
- `jpereiranet/nef-inject` ✱NEW — синтез Bayer-мозаики и инъекция RAW в NEF 14-bit Lossless с SHA-256 — пригодится для генерации тестовых RAW нашему эмулятору.
- `zUrp-Astronomics/Maelstrom` ✱NEW — охлаждаемая астро-камера на CCD от D40 — железо, не прошивка.
- `Querybuild/nikon-nx-studio-2026` ✱NEW, **★326 — помечено КАК ШУМ**: это не исходники NX Studio, а SEO-страница-«документация» к официальному приложению (Rust в API — витрина). Пример накрутки звёзд; не скачивать.
- `iampaulc/nikon-dXXX-firmware-tools` ×20 — авто-сгенерированные per-model обёртки главного тулкита (не качать все).
- `llldy1012/NikonPatchBuilder-Windows` ✱NEW — GUI-обёртка над XinmiaoZhao v0.5.1 (побайтово идентичный вывод) — нам CLI достаточно.

## 3. Ответы на специальные вопросы исследования

**(а) Z50/Z30/Zfc/Z5/Z6/Z7 (наш кремний):**
- НОВОЕ: `Origami-Forever_nikon-z50-3x3-grid` (Z50 C2.60 — адреса 0x106627C2–0x1066280E!), `WonderLantern_z30-sapp` (bare-metal Z30), `11ly322_nextz5-fw` (Z5: универсальные XOR-маски вкл. Z50, обход дайджеста, патчи 900 с/24 ч/135 Мбит/с), `WonderLantern_z5-sapp-rescue` (Z5 SAPP-спасение кирпича), `WonderLantern_wonder-lantern-z7` + `tylermcm_nikon-z7-extensions` (Z7: сид-лоад + pixel shift), `Plena258_…-Z6-BIN-restore` (Z6: таблица сервисов экспозиции).
- ОБНОВЛЕНИЯ (pull): `JKWTCN_z7ii-extensions` (12-03, RAW-видео ZRV, pixel shift, bird AF…), `WonderLantern_wonder-lantern-z30` (★342), `WonderLantern_wonder-lantern-z5` (★46), `xioi_z6iifw_patch` (12-02), `Findefor_Z6ModKit` (12-03), `xtd1145_z6ii-fw-lab` (11-29), `abaeyens_qemu-expeed` (12-01), `PuzzleFF_zfc-patchkit` (v2.0), `sedirk_nikon-z-astro-firmware` (Modified22), `haotiandi1011-lgtm_1dlut-z30-filters` (11-22).

**(б) Open gate / битрейт / N-RAW / ProRes:**
- `Anasshlaibi_nikon-zr-opengate-lab` — доказанный 3:2-конверт 6064×4040 и синтетический 6K 3:2 .R3D; Fenestra-модуль open gate 0x7FA0.
- `papepopa_d7200fw` — 64 Мбит/с + >4 ГиБ + 9-часовые клипы (camera-tested) + co64-инвариант.
- `11ly322_nextz5-fw` — таблица битрейта, 135 Мбит/с на Z5 (camera-tested).
- `missingno7_nevtoraw` (11-26, pull) — экстрактор кадров NEV; `lukaj99_ticoraw` (11-24, pull); `A2Sumie_NijiN.WaveletRawDec` (11-23, pull) — кодеки N-RAW/HE.
- `JKWTCN_z7ii-extensions` — RAW12 ZRV + CinemaDNG на EXPEED 6.

**(в) Новые эмуляторы QEMU:**
- `WonderLantern_z63-qemu` (новая машина Z6III, 57 патчей, MCU STM32F4, lens-synth) и `WonderLantern_zr-qemu` (запись R3D/HEVC в эмуляторе) — обе ✱NEW для sources.
- Обновления: `abaeyens_qemu-expeed`, `WonderLantern_z5-qemu`, `YCX81_z8-qemu`, `WonderLantern_z8-qemu`, `LuoStickmin_D780/D850-QEMU`, `n3therlands_z7-qemu`, `xiaoqingfeng0526_z62-qemu-lab`, `new-Beginner_z62-qemu`.

**(г) Разгон / низкоуровневые функции:**
- PTP-опкод 0x90D0 RAM-peek 384 МиБ (D7200 debug bridge) — кандидат в наш тулинг.
- FReLIT-CMOS: перехват шины сенсора, 14-бит из Live View.
- Обход дайджеста контейнера голым модулем (nextz5-fw) — подтверждён на железе EXPEED 6.
- «Дыры» в блоках настроек как persistent-хранилище (South-Bridge), зебры/грид-патчи (Origami — на нашей Z50).
- Скрытые сервисные каналы: отладочная консоль `pc`/UVC и `EnableTest.txt` (B500) — искать аналоги на Z50.

## 4. «Что люди напридумывали нового» (выводы за 2 недели)

1. **Карточные модули стали мейнстримом и созрели до «экосистем»**: Z5 (Z5APP.BIN, 20 функций), Z7 (EG161080+Z7APP с фолбэком на сток), Z7II (28+ функций, RAW-видео), Z8/Fenestra v71.7-r7 (сторонние плагины .wlm: negative-auto и др.), Z fc patchkit v2.0. Архитектура везде одна: в MAIN — маленькие крючки/загрузчик, код и ресурсы на SD, удаление карты = сток.
2. **Контейнер EXPEED 6 вскрыт окончательно и «легитимно»**: модуль принимается по одному CRC16, имя файла = версия, дайджест контейнера не проверяется для голых модулей (лестницы обновлений на живых камерах). XOR-маски T1/T2/T3 универсальны для Z5/Z6/Z7II/Z50/Z6II/Z8 — та же трёхтабличная схема нашлась даже на Zoran COOLPIX (P600). Это снимает последние вопросы о «подписанности» нашей EG1630-пересборки.
3. **SAPP-путь превратился в инструмент спасения кирпича**: Z5-эксперимент доказал безподписную загрузку SAPP*.BIN бутлоадером и дал операционный регламент (кнопки ДО батареи на кирпиче). Для нашего SAPP-оживления Z50 это и готовый сценарий аварийного восстановления, и предупреждение о ловушке «кнопки после включателя».
4. **Open gate переведён из «хака» в «доказанный кроп сенсора»**: на ZR доказано чтением метаданных реальных .R3D, что сенсор физически читает 6064×4040 (3:2), а 16:9 — обрезка 312 строк; 6K 3:2 контейнер декодируется в REDCINE-X. Для Z50 это карта поиска: наша таблица строк/кропа в EG1630 — та же структура.
5. **Битрейт/лимиты побеждены на новых телах**: 64 Мбит/с и 9-часовые клипы на D7200 (camera-tested), 135 Мбит/с на Z5, 900 с/24 ч патчи, co64 для >4 ГиБ. Плюс RAW-видео RAW12 (ZRV/CinemaDNG) на Z7II — на нашем поколении EXPEED 6.
6. **Эмуляторы вышли на запись**: zr-qemu пишет 6K R3D и 4K HEVC внутри эмулятора; z63-qemu грузится до GUI с modeled MCU, байонетом и картами. Тренд: «необслуживаемый доступ = стоп VM» — строгая модель без выдуманных значений.
7. **Прямой контроль железа без правки ROM**: FReLIT-CMOS (RAM-инъекция по USB → шина сенсора → 14-бит) и D7200 PTP RAM-peek (0x90D0) показывают два разных канала живого доступа к памяти/сенсору стоковой камеры — оба применимы к нашим экспериментам на Z50 параллельно с SAPP.
8. **Качество RAW**: школы «star-eater bypass» (Z6 Modified22, D5300: пол 600→372, нейтрализация колец, выбор сжатия) теперь имеют пошаговые доки RAW-пайплайна — прямая методология для наших астро/качественных модов EG1630.
9. **Pixel shift стал общедоступным**: Z7 (4/8/16, hardware verified) и Z7II (до 32, машинная IBIS-калибровка) — через сервис IBIS из карточных модулей. У Z50 IBIS есть — техника переносима.
10. **Шум тоже вырос**: SEO-витрины со звёздами (Querybuild ★326), ИИ-сгенерированные «исследования» без камеры, авто-сгенерированные per-model репо. Фильтр: искать camera-tested/verified-метки и отрицательные доказательства.

## 5. Список на скачивание (НЕТ в `mv10/sources`)

Формат: git URL → папка `<owner>_<repo>` (конвенция существующих; дефисов-исключений в именах нет).

### Приоритет 1 (наша камера / SAPP / контейнер)
| Git URL | Папка | Причина (1 строка) |
|---|---|---|
| https://github.com/Origami-Forever/nikon-z50-3x3-grid | `Origami-Forever_nikon-z50-3x3-grid` | data-only патч нашей Z50 C2.60: адреса сеток 0x106627C2–80E, билд-спеки, SHA-256 стока/модуля |
| https://github.com/11ly322/nextz5-fw | `11ly322_nextz5-fw` | контейнер EXPEED 6: KDF, XOR-маски универсальные вкл. Z50, обход дайджеста, патчи 900с/24ч/битрейт |
| https://github.com/WonderLantern/z5-sapp-rescue | `WonderLantern_z5-sapp-rescue` | железо-проверенное SAPP-спасение кирпича Z5 + регламент «кнопки до батареи» + SAPP_DATA_IO |
| https://github.com/WonderLantern/z30-sapp | `WonderLantern_z30-sapp` | bare-metal SAPP Z30 (наш чип): архитектура, Unicorn-тесты без железа, безопасность NOR-записи |
| https://github.com/Plena258/Plena258-NIKON-Z6-BIN-restore | `Plena258_Plena258-NIKON-Z6-BIN-restore` | Z6 EXPEED 6: таблица сервисов экспозиции/Tv, реестр-дифф, PTP-зависимости модов |

### Приоритет 2 (эмуляторы / open gate / RAW-видео)
| Git URL | Папка | Причина |
|---|---|---|
| https://github.com/WonderLantern/z63-qemu | `WonderLantern_z63-qemu` | новая QEMU-машина Z6III (57 патчей, MCU STM32F4, байонет-synth, TCG-плагины) — референс нашего M10V-стенда |
| https://github.com/WonderLantern/zr-qemu | `WonderLantern_zr-qemu` | запись 6K R3D/4K HEVC внутри эмулятора (Wave5=x264/x265), квалификация записи |
| https://github.com/Anasshlaibi/nikon-zr-opengate-lab | `Anasshlaibi_nikon-zr-opengate-lab` | доказанный 3:2-конверт сенсора 6064×4040, формат NR3D/TICO-RAW слайсов, Fenestra .wlm open gate |
| https://github.com/JKWTCN/z7ii-extensions | (уже есть — PULL, не новый) | RAW12 ZRV/CinemaDNG, pixel shift, bird AF — новое с 22.11 |
| https://github.com/papepopa/d7200fw | `papepopa_d7200fw` | 64 Мбит/с + >4 ГиБ co64 + 9ч клипы (camera-tested) + PTP 0x90D0 RAM-peek дебаг-мост |

### Приоритет 3 (RE-методы / качество / SDK-образцы)
| Git URL | Папка | Причина |
|---|---|---|
| https://github.com/Narrowcat/FReLIT-CMOS | `Narrowcat_FReLIT-CMOS` | RAM-инъекция по USB: перехват шины сенсора D5100, 14-бит из LV, hardware-contract доки |
| https://github.com/cskx097986/nikon-d5300-firmware-patch | `cskx097986_nikon-d5300-firmware-patch` | обход RAW-коррекций ISP (star-eater/кольца/пол) + пошаговый разбор RAW-пайплайна |
| https://github.com/aiaadikari-glitch/coolpix-p600-re | `aiaadikari-glitch_coolpix-p600-re` | XOR T1^T2^T3 бутстрап из паддинга, посмертный разбор кирпича, RAW unlock на Zoran-ветке |
| https://github.com/South-Bridge/z8-single-point-subject-detection | `South-Bridge_z8-single-point-subject-detection` | Z8: producer-шим детекции, «дыра» в блоке настроек как persistent-хранилище, lite-сборка 1.5 КиБ |
| https://github.com/mouseos/nikon-coolpix-b500-research | `mouseos_nikon-coolpix-b500-research` | скрытые каналы: отладочная консоль `pc`/UVC, `EnableTest.txt` тест-режим, лимиты=софт |
| https://github.com/iampaulc/open-camera-firmware | `iampaulc_open-camera-firmware` | 23 Nikon DSLR nkpack CFW-FULL + 1M+ декомпилированных функций (главный тулкит; per-model не качать) |
| https://github.com/Ackermancxy/z8-negative-auto | `Ackermancxy_z8-negative-auto` | образец плагина Fenestra: 3D LUT, JPEG IO, менеджер файлов из модуля (SDK-возможности) |
| https://github.com/WonderLantern/wonder-lantern-z7 | `WonderLantern_wonder-lantern-z7` | Z7 сид-лоад EG161080+Z7APP с фолбэком на сток — самая безопасная схема доставки модов |
| https://github.com/tylermcm/nikon-z7-extensions | `tylermcm_nikon-z7-extensions` | переименование нашего tylermcm_WonderLanternZ7; pixel shift hardware-verified 28.11 |
| https://github.com/andreasmalataras/D700-Manual-focus-Trap | `andreasmalataras_D700-Manual-focus-Trap` | trap focus через суб-CPU H8SX (архитектура «A=кнопки/B=меню» — наш EX/MCU-класс задач) |
| https://github.com/PuzzleFF/zfc-shutter-converter | `PuzzleFF_zfc-shutter-converter` | браузерный WAV→8кГц PCM + запись на SD (мелкий utility к zfc-patchkit v2.0) |
| https://github.com/daqwankoenig/nikon-coolpix-research | `daqwankoenig_nikon-coolpix-research` | переименование нашего p510-research; методология целей/доказательств COOLPIX |
| https://github.com/FenchylFeng/z7-qemu | `FenchylFeng_z7-qemu` (опционально) | форк z7-qemu, через который wonder-lantern-z7 строит свою QEMU-интеграцию |
| https://github.com/jpereiranet/nef-inject | `jpereiranet_nef-inject` (опционально) | генерация/инъекция 14-бит NEF — тестовые данные для нашего эмулятора |

### PULL-лист (уже в sources, есть новые коммиты — `git pull --ff-only`)
`JKWTCN_z7ii-extensions` (12-03; RAW-видео, pixel shift, bird AF, FTP, галерея, локализация — крупное),
`XinmiaoZhao_NikonFirmwarePatch` (★637, v0.5.1), `WonderLantern_wonder-lantern-z30` (★342, +65),
`WonderLantern_wonder-lantern-z5` (★46), `WonderLantern_z5-qemu` (12-01), `WonderLantern_z8-qemu` (11-29),
`YCX81_z8-qemu` (11-29), `YCX81_fenestra-z8` (11-29), `PIPA12344_Fenestra-Z8-C311-source` (12-03),
`abaeyens_qemu-expeed` (12-01), `Findefor_Z6ModKit` (12-03), `LuoStickmin_D850-QEMU` (12-03),
`LuoStickmin_D780-QEMU` (11-30; EXPEED 6), `LuoStickmin_D750-QEMU` (11-25),
`LuoStickmin_Nikon-Expeed-4-and-5-firmware-tool` (11-30), `LuoStickmin_E4_HQ_VID` (11-30),
`LuoStickmin_nikon-l-data` (11-26), `sedirk_nikon-z-astro-firmware` (11-29, Modified22),
`xtd1145_z6ii-fw-lab` (11-29), `xioi_z6iifw_patch` (12-02), `PuzzleFF_zfc-patchkit` (v2.0),
`missingno7_nevtoraw` (11-26), `lukaj99_ticoraw` (11-24), `A2Sumie_NijiN.WaveletRawDec` (11-23),
`A2Sumie_NijiN.converters` (12-03: релизы + Android ConvMan), `waiw18_video-to-camera-mov` (11-29),
`icxnc1_nikon-z8-rust-builder` (11-23), `haotiandi1011-lgtm_1dlut-z30-filters` (11-22),
`MJ-best_np3-lab` (12-01), `AchooLuv_NikonLink` (11-29).

## 6. Артефакты и воспроизводимость

- `raw/page1.json`, `raw/page2.json` — сырые ответы API (по 100 позиций).
- `raw/readmes/*.md` — README 25 разобранных репо (включая отозванные z30-sapp/z5-sapp-rescue — только доки).
- [a3-data-top200.ru.md](a3-data-top200.ru.md) — полная таблица 200 позиций (owner/name, язык, ★, pushed, описание, метки NEW/[STATIC]).
- [a3-new-and-updated.txt](a3-new-and-updated.txt) — дифф-выписка (141 новых, 57 обновлённых).
- [build_table.py](build_table.py), [mk_table.py](mk_table.py) — воспроизводимость (повторный запуск пересобирает таблицы).
- Лицензии/границы: z63-patch (AGPL — читать), Fenestra-семейство (CC BY-NC-SA / «не прошивать» — идеи, не бинари),
  FReLIT-CMOS (PolyForm NC), iampaulc-компаньоны содержат декомпиляции/распакованную прошивку — только чтение.
  Прошивок Nikon и ключей ни один из рекомендуемых репо не содержит (bring-your-own-firmware политика соблюдена,
  кроме Per-Model компаньонов iampaulc — их не качаем).
