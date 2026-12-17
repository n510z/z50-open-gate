# z50-open-gate — Open Gate 3840×2560 and Video LUTs for the Nikon Z50

[Русская версия](README.ru.md)

**[SENSOR PLUS results](sensor-tests/README.md) · [Build and 13 ARM tests](sensor-tests/ya/README.md) · [Future tests and other cameras](sensor-tests/NEXT.md) · [Z30 bench](https://github.com/n510z/z30-open-gate/blob/main/lab/bench30/README.md)**

Two Z50 YA captures matched across 24 records and eight calibration blocks. The owner reported normal completion of SENSOR PLUS. Run `py -3.12 sensor-tests/compare.py` on Windows or `python3.12 sensor-tests/compare.py` on macOS without a camera or firmware.

<!-- quick-start -->
## Nikon Z50 C2.60 · Open Gate + LUT · YA

[Скачать сборщик / Download builder](https://github.com/n510z/z50-sd-mods/archive/refs/heads/main.zip) · [Nikon C2.60](https://downloadcenter.nikonimglib.com/en/download/fw/555.html) · [Видео / Video · 03:09](https://youtu.be/uACvmyoeXV8?t=189)

| English | Русский |
| --- | --- |
| **For the build, download just `z50-sd-mods` using the link above.** This `z50-open-gate` repository hosts [measurements and the shooting guide](GUIDE.md). | **Для сборки скачайте только `z50-sd-mods` по ссылке выше.** Здесь, в `z50-open-gate`, лежат [замеры и инструкция по съёмке](GUIDE.ru.md). |
| **YA** builds on XZ and changes how Picture Control waits for the ISP. It includes Open Gate **3840×2560 25p** and **3216×2160 30p**, 17 LUTs, 10 menus and 10 apps including CAL, Snake and Dendy. [Linux is a separate download](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2). | **YA** — экспериментальная сборка на базе XZ с исправлением ожидания ISP в Picture Control. В комплекте Open Gate **3840×2560 25p** и **3216×2160 30p**, 17 LUT, 10 меню и 10 приложений, включая CAL, Snake и Dendy. [Linux скачивается отдельно](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2). |

> **Только для оригинальной Nikon Z50, база C2.60.** Для сборки камера и карта не нужны.
>
> **Автор проекта проверил YA на реальной Nikon Z50.** Прошивка остаётся экспериментальной. При обновлении возможен сбой, после которого камера перестанет загружаться. Если это произошло, сначала прочитайте [руководство по восстановлению Z50 через SAPP](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.ru.md). Восстановление не гарантировано.
>
> **Original Nikon Z50 only, based on C2.60.** You can build without a camera or SD card.
>
> **The project author tested YA on a physical Nikon Z50.** This firmware is still experimental. An update can fail and leave the camera unable to start. If that happens, read the [Z50 SAPP recovery guide](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.md) before attempting recovery. Recovery is not guaranteed.

### 1. Подготовка · Preparation

| English | Русский |
| --- | --- |
| **1.** Install [Python 3.12](https://www.python.org/downloads/release/python-31210/) for your system. On Windows include the `py` launcher. Building YA requires no Git, compiler or extra Python packages. | **1.** Установите [Python 3.12](https://www.python.org/downloads/release/python-31210/) для своей системы. На Windows установите также модуль запуска `py`. Git, компилятор и дополнительные пакеты Python для YA не нужны. |
| **2.** Extract the [builder ZIP](https://github.com/n510z/z50-sd-mods/archive/refs/heads/main.zip) into Downloads. Open **`z50-sd-mods-main`**. Look for `build.py`, `tools` and `experiments`. | **2.** Распакуйте [ZIP сборщика](https://github.com/n510z/z50-sd-mods/archive/refs/heads/main.zip) в «Загрузки». Откройте **`z50-sd-mods-main`**. В ней должны быть `build.py`, `tools` и `experiments`. |
| **3.** Get the original **`Z_50_0260.bin`** from [Nikon](https://downloadcenter.nikonimglib.com/en/download/fw/555.html). Place it next to **`build.py`**. The builder creates a modified copy locally. | **3.** Скачайте у [Nikon](https://downloadcenter.nikonimglib.com/en/download/fw/555.html) оригинальный **`Z_50_0260.bin`** и положите его рядом с **`build.py`**. Сборщик создаст локальную копию с изменениями. |

### 2. Сборка · Build

**Windows · PowerShell**

Open the folder containing `build.py` in File Explorer, type `powershell` in the address bar and press Enter.

Откройте папку с `build.py` в Проводнике, введите `powershell` в адресной строке и нажмите Enter.

```powershell
py -3.12 --version
py -3.12 -I -S -B build.py
```

**macOS · Терминал / Terminal**

Open Terminal. For a different location, type `cd` and a space, drag the folder from Finder and press Return.

Откройте Терминал. Если папка в другом месте, введите `cd` и пробел, перетащите папку из Finder и нажмите Return.

```sh
cd "$HOME/Downloads/z50-sd-mods-main"
python3.12 --version
python3.12 -I -S -B build.py
```

| English | Русский |
| --- | --- |
| Wait for **`PASS YA 99/99`**. The builder creates XZ first, then YA. `PASS YA candidate` is an intermediate message. The separate `z50fw.py latest` command produces XZ. | Дождитесь **`PASS YA 99/99`**. Сначала собирается XZ, затем YA. Сообщение `PASS YA candidate` — промежуточное. Отдельная команда `z50fw.py latest` выдаёт XZ. |
| If the Python command is missing, open a new terminal after installation. With the Python.org macOS installer, you can replace `python3.12` with `/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12`. | Если команда Python не найдена, откройте новое окно после установки. На Mac с установщиком Python.org вместо `python3.12` можно указать `/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12`. |

### 3. Результат · Output

```text
out-YA/
├── SD-card/
│   ├── EG1630YA.BIN
│   └── MODS/
├── EG1630YA.BIN
├── SD-card-SHA256.txt
├── YA-card.zip
└── YA-card.zip.sha256.json
```

| English | Русский |
| --- | --- |
| Open **`SD-card`** at the path printed next to `Folder`. It contains one BIN and 98 MODS files. `YA-card.zip` contains the same kit. Repeat builds use `out-YA-2`, then `out-YA-3`, and so on. | Откройте **`SD-card`** по пути из строки `Folder`. В комплекте 1 BIN и 98 файлов MODS. `YA-card.zip` содержит тот же комплект. Повторная сборка создаёт `out-YA-2`, затем `out-YA-3` и т. д. |
| Stop if the build fails or a file hash differs. ZIP metadata can differ between macOS and Windows. Check the files inside and the BIN’s SHA-256. | При ошибке сборки или несовпадении контрольной суммы остановитесь. На Mac и Windows могут отличаться метаданные ZIP. Сравнивайте файлы внутри и SHA-256 самого BIN. |

**SHA-256 · `EG1630YA.BIN`**

```text
9f2e6e8975db9da71ddf1c17e400897c24821709c1e769c7a0ee1841126ba139
```

<details>
<summary>Проверить вручную · Verify manually</summary>

Подставьте имя своей папки вывода. / Use your actual output directory.

**Windows**

```powershell
(Get-FileHash .\out-YA\SD-card\EG1630YA.BIN -Algorithm SHA256).Hash.ToLower()
```

**macOS**

```sh
(cd out-YA/SD-card && shasum -a 256 -c ../SD-card-SHA256.txt)
shasum -a 256 out-YA/SD-card/EG1630YA.BIN
```

Two runs of the separate local kit on macOS with Python 3.12.7 produced 99 identical files. The public `build.py` has been tested on Windows. Its macOS run still needs confirmation.

На Mac два запуска отдельного локального комплекта на Python 3.12.7 дали одинаковые 99 файлов. Публичный `build.py` проверен на Windows. Его запуск на macOS ещё требует подтверждения.

</details>

### 4. Карта и меню · Card and menus

| English | Русский |
| --- | --- |
| **Before installing**, read the [YA instructions](https://github.com/n510z/z50-sd-mods/blob/main/YA.md) and [precautions](docs/safety.md). Back up the card and settings to your computer. Use a separate empty card formatted by the camera. | **До установки** прочитайте [инструкцию YA](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md) и [меры предосторожности](docs/safety.ru.md). Сохраните копию карты и настроек на ПК. Для эксперимента подготовьте отдельную чистую карту, отформатированную камерой. |
| Copy the **contents** of `SD-card` to the card root. Check for `EG1630YA.BIN` and `MODS/MENU/MOD01.Z50`. Keep exactly one `EG1630*.BIN` in the root. Replacing MODS alone leaves XZ firmware unchanged. | Скопируйте **содержимое** `SD-card` в корень карты. Проверьте `EG1630YA.BIN` и `MODS/MENU/MOD01.Z50`. В корне должен быть ровно один `EG1630*.BIN`. Замена только MODS оставит прошивку XZ без изменений. |
| If you choose to install YA, fully charge the battery and disconnect USB. Select **MENU → Setup → Firmware version → Update**. Leave the camera powered on until the update finishes. | Если решите установить YA, полностью зарядите батарею и отключите USB. Выберите **MENU → Настройка → Версия прошивки → Обновить**. Не выключайте камеру до завершения. |
| In movie mode open **VIDEO PROFILES**, choose **OG25** or **OG30**, and check the size and frame rate before REC. For LUTs in **i → Picture Control**, wait for **YA ISP READY** and press OK. MENU cancels the wait. | В видеорежиме откройте **VIDEO PROFILES**, выберите **OG25** или **OG30**, проверьте размер и частоту перед REC. Для LUT в **i → Picture Control** дождитесь **YA ISP READY** и нажмите OK. MENU отменяет ожидание. |

<details>
<summary>Проверить геометрию и LUT без камеры · Check geometry and LUTs without a camera</summary>

В папке **`z50-open-gate`** с [reproduce.py](reproduce.py) можно проверить пять [замеров кадра](tools/og-coverage/README.ru.md) и [подгонку LUT EMBER](docs/cube-fit.ru.md). Это отдельный тест с NumPy.

In **`z50-open-gate`**, run [reproduce.py](reproduce.py) to check five [frame measurements](tools/og-coverage/README.md) and [fit the EMBER LUT](docs/cube-fit.md). This separate test uses NumPy.

**Windows**

```powershell
py -3.12 -m pip install numpy
py -3.12 -B reproduce.py
```

**macOS**

```sh
python3.12 -m pip install numpy
python3.12 -B reproduce.py
```

Ожидаемые сообщения / Expected messages — `GEOMETRY-PASS`, `EMBER-PASS` (35 937 точек / 35,937 samples).

[Опыты по теме / Related tests (reports in Russian)](collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.ru.md) · [Все 12 серий / All 12 series](collection/workspace-archive/isledovania/README.ru.md)

</details>

<!-- /quick-start -->

[Open Gate guide](GUIDE.md) · [Firmware, apps and LUTs](https://github.com/n510z/z50-sd-mods/blob/main/YA.md) · [Download Linux](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2) · [All projects](collection/README.md)

[![Nikon Z50 in action — Open Gate, LUTs, apps and Linux](images/nikon-z50-open-gate-youtube.jpg)](https://youtu.be/uACvmyoeXV8)

**[Watch on YouTube in Russian — Nikon Z50 in action — Open Gate, LUTs, apps and Linux](https://youtu.be/uACvmyoeXV8)**

[03:09 Open Gate profiles](https://youtu.be/uACvmyoeXV8?t=189) · [04:08 Comparison with 16:9](https://youtu.be/uACvmyoeXV8?t=248) · [04:24 LUTs for video and photos](https://youtu.be/uACvmyoeXV8?t=264)

> **[Support the project](https://donatr.ee/zondst/)** · Development took nearly two months. Your support helps me continue researching the Nikon Z50, test new features on the camera and release updates.

Results of researching the **Nikon Z50** firmware (EXPEED 6, 2× Cortex-A7) in two directions:

1. **Open Gate** — 3840×2560 (3:2, square pixels) video recording on a stock camera: live RAM edits
   over USB (camera-proven) and boot-tested EG firmware modules (QEMU-tested).
2. **Video LUTs** — a tone/colour grading system for the video path: IMP table hooks, the NKC2 file
   format, the on-camera LUTLAB app, a PC-side `.cube` converter, log curves.

[CAM] The original USB experiments used C2.60. Later WV tests on a modified camera produced 663 decoded frames at 4096×2304. XR recorded 171 frames of 3216×2160 from the menu. [UNI] XZ offers OG25 and OG30. See the [measurements](GUIDE.md) and [recording history](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.md).

> ⚠️ **Safety.** Live RAM writes into a running camera and flashing modified modules can kill it.
> One such write to the video-mode table killed a Z5 (another project). Read
> [docs/safety.md](docs/safety.md) before reproducing anything. Whatever you do — you do it at your
> own risk.

## On the Nikon Z50 display

Open **SD Add-ons → OG Video Profiles**. The selected mode in the video is 3840×2560 25p. [Guide and test results](GUIDE.md).

| 25p and 30p profiles | Recording in OG 2560 25P |
| --- | --- |
| [![25p and 30p profiles](images/demo-og-menu.jpg)](https://youtu.be/uACvmyoeXV8?t=190) | [![Recording in OG 2560 25P](images/demo-og-rec.jpg)](https://youtu.be/uACvmyoeXV8?t=207) |

## Status: proven / emulator-only / hypothesis

| Status | What |
|---|---|
| **PROVEN ON CAMERA** | Open Gate 3840×2560 @ 23.976p and 25p via live USB edits; no PDAF band (`--start 26 --ch 2640`), no bottom noise (`--pyr 660`); encoder accepts ≥2688 rows; encoder limit ≈1.28–1.31 M macroblocks/s; early attempts above 3840 failed before later layout changes; UHS-I card only; bitrates 180/150 and 200/168→177 real Mbps; the curve hook `0x100e271e` reaches both screen and file; NKC curves and log curves in LUTLAB 2.8 |
| **QEMU/BENCH ONLY** | EG modules K1 (29.97p) and K1b (23.976p) — boot in QEMU, **never flashed to a camera**; the `og-rows-c` module hang caused by N=12 in rows 20/21 (caught by the emulator); LUTLAB v28 — stand 86/86, never run on a camera; the "12-bit inside" flag `ctx+0x964` — Unicorn |
| **HYPOTHESIS** | the N=12 hang mechanism; the cause of early failures above 3840; row renumbering in `mode_row_copy` as the way to reach rows 20–23; display LUT via `0x2014a000` (enable register address unknown) |

Status legend (evidence tags used in the documents):

| Tag | Meaning |
|---|---|
| `[CAM]` | confirmed on the physical camera (log lines, files, photos) |
| `[QEMU]` | executed by real firmware code in QEMU |
| `[UNI]` | executed in Unicorn / host stand with stub services |
| `[STATIC]` | derived from image bytes / disassembly / decompiled C — not executed |
| `[CALC]` | our calculation / simulation |
| `[EXT]` | claims by other projects' authors (their words, not verified here) |
| `[HYP]` | hypothesis, unverified |
| `[DOC]` | stated in the description of an external project or document |
| `[CODE]` | read in the code or files of an external project |
| `[EMU]` | model only: Unicorn / QEMU / test stand |

## Repository layout

| Path | Contents |
|---|---|
| [docs/open-gate-recipe.md](docs/open-gate-recipe.md) | the working Open Gate recipe over USB (camera-proven) |
| [docs/open-gate-limits.md](docs/open-gate-limits.md) | every measured pipeline limit + the K1…K7 candidate table |
| [docs/pdaf-row-limit-dossier.md](docs/pdaf-row-limit-dossier.md) | the dossier: where the ISP PDAF-row correction limit is set — atlas, `0x2006B300` registers, camera probes, the H2 check and its withdrawal |
| [docs/mode-table-patch.md](docs/mode-table-patch.md) | video mode table `0x106459CC`, selector, K1/K1b modules, baking rules |
| [docs/encoder-limits.md](docs/encoder-limits.md) | H.264 encoder `0x24070000`: driver, live session, size ladder, bitrate/GOP |
| [docs/lut-hooks.md](docs/lut-hooks.md) | where the video curves and colour live (IMP0, `imp_config`), NKC2 format |
| [docs/lut-from-zero.md](docs/lut-from-zero.md) | "LUT from zero": why Monochrome stays B/W and how that is fixed |
| [docs/lutlab-app.md](docs/lutlab-app.md) | the on-camera LUTLAB app: menu, versions 2.8/v28, stand, safe first run |
| [docs/cube-fit.md](docs/cube-fit.md) | the PC `.cube` → NKC2 converter and the "node count = LUT size" lesson |
| [docs/log-and-screen.md](docs/log-and-screen.md) | log curves (LOG8/10/12) and "developed screen — log file" |
| [docs/bitdepth-12bit.md](docs/bitdepth-12bit.md) | the live "12-bit inside → 8-bit to card" branch (`ctx+0x964`) |
| [docs/video-pipeline-cross-model.md](docs/video-pipeline-cross-model.md) | Z6/Z8/Z9/Zf/Z50II: 4:2:2, 10 bit, HEVC — what transfers to the Z50 |
| [docs/safety.md](docs/safety.md) | safety rules and the evidence matrix |
| [docs/gallery-raw.md](docs/gallery-raw.md) | the raw-frame gallery by experiment: ENCTEST, grid/comb, PDAF ripple, full sensor, preview and the LCD during recording |
| [docs/archive/](docs/archive/README.md) | archive of the original research reports: verbatim Russian originals and full English translations (addresses, experiment logs, probes) |
| [patches/](patches/README.md) | Historical K1/K1b patches, builders and checksums. YA does not require them. |
| [release/](release/README.md) | Historical K1/K1b specifications and an assembly script for local inputs. |
| [apps/lutlab/](apps/lutlab/README.md) | LUTLAB app sources (2.8 — working, v28 — fixed) |
| [tools/](tools/README.md) | PC tools: the LUT converter, live USB edits, experimental module builders and clip analysis. Historical research scripts (the series of 2026-11…12-06); every builder patches the owner's own decoded stock module, no firmware files are in the tree |
| [tools/sessions/](tools/sessions/README.md) | 231 builders/analysers of the S13…S144 experiments (October–November 2026): `build_open_gate_sNN*` (97), `build_diag_sNN*` (25), `verify_*`, analysis labs |
| [tools/z50_usb/](tools/z50_usb/README.md) | 52 USB helpers of the live tools: the WPD/PTP transport, recording sessions, read-only register dumps, grid/band analysis, the key map |
| [tools/live/](tools/live/README.md) | 47 live tools of the USB channel: the [`c2.py`](tools/live/c2.py) cascade, the S149 layout, PDAF probes, scout scripts, [`analysis/`](tools/live/analysis/) post-processing |
| [tools/round2/](tools/round2/README.md) | 64 scripts of the 2026-12-03/04 series (b1…b7): static/Unicorn/QEMU open-gate geometry, LUT fitting, LUTLAB v28 debugging, "12-bit inside" |
| [lut/](lut/README.md) | ready NKC files for the camera (14 files, which ones to use) |
| [images/](images) | screenshots and diagrams (all embedded in the docs) |

## Research · early USB method

The commands below document earlier experiments. Skip them when building and installing YA.

**Open Gate (live recipe, camera-proven).** Over USB the camera is given: a sensor window starting
at row 26 (sensor edit table, the `OGT1` latch at `0xD0395EC0`), a video mode switch D0A0 7→1, then
memory-layout and pipeline edits ([`c2.py`](tools/live/c2.py)): ISP crop 2640 rows, noise-reduction pyramid 660/330,
IMP output 3984×2656, encoder 3840×2560, reference frame at `0xF236B000`:

```
live_layout.py                                   # S149 memory layout without flashing
OGT1 -> 0xD0395EC0, D0A0: 7 -> 1                 # select Open Gate over USB
c2.py b --ref1 0xF236B000 --d0a0 2 --start 26 --ch 2640 --pyr 660    # 24p
                                              (--d0a0 1 for 25p)
```

Field of view — ~99 % of the sensor height and ~99 % of its width. This is **not pixel-to-pixel**:
readout decimates 7/5 into a 4000-column buffer (3976 real columns, ~71 % of the sensor's linear
resolution). The edits live until power-off; the flash is never written.

### The result in frames

![Full-sensor frame without stripes, build S131](images/og-full-sensor-frame-s131.png)
*S131, DSC_0161 (4K30 3216×2160), a full-sensor frame: a flat wall, no stripes; per the session
measurement the column peaks are 0.03–0.05 % against 3.4–3.6 % for S128 [CAM].*

![PDAF ripple diagnostics: ×30 modulation boost](images/og-pdaf-band-x30.png)
*S125, DSC_0138, diagnostics (analysis only): the 20–40-row band with a ×30 modulation boost —
the residual ripple of period 7.14 rows shows as regular horizontal stripes [CALC].*

![ENCTEST-2 frame: colour shift and the UV plane below](images/encoder-enctest-2688-rows.jpg)
*ENCTEST-2, DSC_0224: a strong colour shift of the whole frame (orange cast); at the bottom — the
green UV plane the encoder read as luma past the frame edge [CAM].*

![ColorChecker: the ARCTIC LUT on top, the fitted model below](images/lut-arctic-colorchecker.png)
*An ARCTIC (33³) run: top — the LUT, bottom — the "curves + matrix" model [CALC].*

The full gallery of frames by experiment — [docs/gallery-raw.md](docs/gallery-raw.md).

**Video LUT.** The video path tone tables live in RAM and are loaded by `0x100e271e`
(6 tables × 103 words, 205 nodes, **linear 15-bit domain**, before NV12 8-bit packing); colour is
loaded by `0x100e279a` (CSC matrix `0x20380b00…b10`, unit 512). The LUTLAB app replaces both curves
and matrix; a LUT file is NKC2 (1272 bytes: 3 curves + a 3×3 matrix). LUTLAB uses three curves and a matrix. These tests do not establish whether the chip has a dedicated 3D LUT. See [XZ colour measurements](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.md) for the later D4P path.

## Sibling repositories

- [z50-sd-mods](https://github.com/n510z/z50-sd-mods) — YA builder, menus and SD add-ons.

- [z50-firmware-re](https://github.com/n510z/z50-firmware-re/blob/main/README.md) — firmware RE, container, CRC pipeline;
- [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator/blob/main/README.md) — the emulator, module boot tests;
- [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.md) — brick rescue;
- [z50-linux](https://github.com/n510z/z50-linux/blob/main/README.md) — Linux on the camera;
- [z50-apps-menu](https://github.com/n510z/z50-apps-menu/blob/main/README.md) — menu engine, running NKA apps from the card;
- [z50-h264-codec](https://github.com/n510z/z50-h264-codec/blob/main/README.md) — encoder protocol;
- [z50-cpu-perf](https://github.com/n510z/z50-cpu-perf/blob/main/README.md) — CPU performance;
- [z50-ghidra](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/README.md) — Ghidra: every dependency and how things were searched;
- [nikon-research-landscape](collection/nikon-research-landscape/README.md) — survey of other projects.
- [z50-firmware-reconstruction](https://github.com/n510z/z50-firmware-reconstruction/blob/main/README.md) — a readable C reconstruction of the EG module by verified contracts, the symbol map with evidence classes, the EG-RECON image with self-tests

The open-gate methodology and the "patch as data" discipline (JSON with expected bytes) grew out of
the public Sony projects **WonderLantern / ArcaneLantern** (5.7K open gate on a7IV/a7SIII/fx30) —
many thanks; our work is a port to a different platform (EXPEED 6) with its own limits.

## Credits

The Sony projects **WonderLantern / ArcaneLantern** (open-gate inspiration and the "patch as data"
discipline), the public DNG colour data (darktable/rawspeed `cameras.xml`) behind the HASSEY matrix,
and the Sharma reference pairs for the CIEDE2000 check.

## License and rights

This repository is published under a free license, **GNU GPL v3.0 or later**
(`GPL-3.0-or-later`); the license text is the [LICENSE](LICENSE) file in the
repository root. The license covers the own materials: the documentation, the
dossiers and stands, the patches and diffs, the LUT files in [`lut/`](lut/) (our own
generation: curves from our formulas and public DNG data), the screenshots and
camera frames. Files without their own SPDX header are covered by the repository
license.

- The source files that carry an `SPDX-License-Identifier: GPL-3.0-or-later` header
  (207 files) keep it (the `.c`/`.h` sources, most Python tools and stand scripts); the header
  matches the repository license.

Files that carry another license keep it and are not relicensed:

| Files | License | Origin |
| --- | --- | --- |
| [`tools/sessions/build_nor_partitions.py`](tools/sessions/build_nor_partitions.py), [`tools/sessions/fps_timing_analysis.py`](tools/sessions/fps_timing_analysis.py), [`tools/sessions/fps_timing_cross_mode.py`](tools/sessions/fps_timing_cross_mode.py), [`tools/sessions/pack_s111_changes.py`](tools/sessions/pack_s111_changes.py), [`tools/z50_usb/emu_camera.py`](tools/z50_usb/emu_camera.py) | GPL-2.0-or-later | own files of this repository, headers kept |

- **This repository contains no stock Nikon firmware images.** The early K1/K1b experiments modified 28 bytes of C2.60. The [K1/K1b notes](release/README.md) document those experiments. Nikon Corporation retains rights to its code.
- The pictures and frames of this research (including the frames showing a room interior)
  are published under the repository license by the maintainers' decision of 2026-12-06.

Anyone reusing the materials must name this repository and the original
repositories and projects listed in the Credits section.

## Provenance

See the [Open Gate and LUT experiment archive](collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.md) and [emulator workspace](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) for reports and examples. Extracted Nikon images are excluded.

## Update 2026-12-16

What was added after Dec 07 and where (in Russian): [UPDATE-2026-12-16.ru.md](UPDATE-2026-12-16.ru.md). Collection-wide summary: [GAPS-AUDIT.md](collection/GAPS-AUDIT.md).

## Guides and document catalogue (2026-12-16)

[GUIDE.md](GUIDE.md) — how to shoot Open Gate; [DOCS-INDEX.md](DOCS-INDEX.md) — all documents by topic.
