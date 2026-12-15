# A1 — ПРОМЕЖУТОЧНЫЙ ОТЧЁТ (перезаписывается по ходу работы)

Статус: **в работе**. Обновлено: 2026-11-24 (после первого пакета клонов). Этот файл — страховочная копия;
финальный отчёт будет выдан сообщением и перезапишет этот файл.

Правила соблюдены: ничего не удалялось; вне `a1-github\`, `a6-docs\` и [`mv10\sources\`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md) только чтение;
`RdWing/z8-qemu` не клонировался (зарезервирован агенту-эмуляторщику; API показывает, что репо теперь
называется `WonderLantern/z8-qemu` и уже есть у нас как `sources\WonderLantern_z8-qemu`); железо не трогалось.
USB-находки помечены «справочно» (USB решён, docs/45).

Скрипты: `a1-github\scripts\` (gh.py — GitHub API с троттлингом; fetch.py — страницы/PDF/Wikipedia;
readme_peek.py; baseline.py — список 908 уже известных репо; datasheet_gap.py; clone_run.sh).
Сырые данные: `a1-github\api\` (JSON всех поисков + `search-log.txt`), `a1-github\notes\clone-log.txt`.

---

## 1. Таблица находок (клиент/чип → репо → новое? → полезность → путь)

Оценки 0–5 пока **по описанию/README**; детальный разбор содержимого — следующий шаг (помечено «*анализ*»).
Категории: **Д**=дисплей/LCD, **AMP**=Linux+RTOS на одном чипе, **М**=медиа/кодек/open gate, **Э**=эмулятор,
**RE**=инструменты/методы, **Мод**=моды прошивок, **ДС**=даташиты.

### 1.1 Nikon EXPEED 6 (наш класс чипа: Z50/Z5/Z6/Z7/Zfc/Z30; Z6II/Z7II — 2×EXPEED 6)

| Чип/клиент | Репо (URL) | Тип | Новое? | Польза для Z50 | Путь |
|---|---|---|---|---|---|
| E6, Z7 | https://github.com/WonderLantern/z7-qemu | Э | **да** | **Э 5, Д 5*** — «functional RAW/ISP/LCD» QEMU-машина Z7 на нашем поколении; *анализ* | `mv10\sources\WonderLantern_z7-qemu` |
| E6, Z7 | https://github.com/tylermcm/WonderLanternZ7 | Мод | **да** | **Д 5***, Мод 4 — расширения прошивки Z7 C 3.80: custom grids, battery %, «LCD DISP…»; *анализ* | `sources\tylermcm_WonderLanternZ7` |
| E6, Z6 | https://github.com/WonderLantern/WonderLantern-z6 | Мод | **да** | Д 4* (framing guides с кадрированием и маскированием = оверлей на ЖК), Мод 4 | `sources\WonderLantern_WonderLantern-z6` |
| E6, Z5 | https://github.com/youyli03/z5mod | Мод | **да** | Мод 4 — SDK SD-модулей + патчер прошивки Z5 (наш класс), C | `sources\youyli03_z5mod` |
| E6×2, Z6II | https://github.com/xioi/z6iifw_patch | Мод | **да** | Мод 4 — фреймворк SD-расширений Z6II (аналог JKWTCN) | `sources\xioi_z6iifw_patch` |
| E6, Z fc | https://github.com/PuzzleFF/zfc-patchkit | Мод | **да** | Мод 4 — camera-verified патчи Z fc; Мод 3 | `sources\PuzzleFF_zfc-patchkit` |
| E6, Z5/Zfc | https://github.com/PuzzleFF/nikon-z-region-unlock | Мод | **да** | Мод 2 — region/language unlock (EXPEED 6) | `sources\PuzzleFF_nikon-z-region-unlock` |
| E6×2, Z7II | https://github.com/nightglasses/z7ii-qemu | Э | **да** | **Э 4*** — QEMU Z7II C1.70: device models, original firmware execution, debug | `sources\nightglasses_z7ii-qemu` |
| E6×2, Z6II | https://github.com/new-Beginner/nikon-z62-qemu | Э | **да** | Э 4 — вторая (новая) машина автора (главное меню + основной экран) | `sources\new-Beginner_nikon-z62-qemu` |
| E6×2, Z6II | https://github.com/Fly-beep-256/z62_qemu | Э | **да** | Э 3 — **клон неполный: чекаут прерван на 91%** (много мелких файлов), нужно завершить | `sources\Fly-beep-256_z62_qemu` (частично) |
| E6, Coolpix P510 (EXPEED C2) | https://github.com/daqwankoenig/nikon-p510-research | RE | **да** | RE 3, М 3 — RAW capture, focus peaking на компактном Nikon | `sources\daqwankoenig_nikon-p510-research` |
| E6-класс, Coolpix P7000 | https://github.com/huwanduf/P7000-SCN-Firmware | Мод | **да** | Мод 3 — полная кастомная прошивка P7000 (NRW+JPEG, My Menu, батарея) | `sources\huwanduf_P7000-SCN-Firmware` |
| **M10V/SC2000A, Linux 4.4.15 (было у нас)** | `sources\m10v_mono\linux-bsp\linux-4.4.15` | GPL/Linux | нет (новая трактовка) | **Д 5, AMP 5** — находка координатора: `drivers\video\fbdev\mlb_ipcu_fb.c` = Linux-framebuffer поверх IPCU к T-Kernel RTOS (рисует Linux, выводит RTOS/GR/DCORE); `drivers\video\fbdev\socionext\{disp8m-fb.c,disp8m-dpi.c,fdb.c,f_hdmi_tx14.c}`; гейты клоков `sc2000-clk.h` (bLCDCK, bDISPAP/AH/AX); `pinctrl-milbeaut.c`; PWM `socionext,mlb01-pwm`. Ближайший прецедент «Linux на том же кремнии» | `mv10\sources\m10v_mono\linux-bsp\linux-4.4.15` |

### 1.2 Nikon EXPEED 7 (Z5II/Z6III/Z8/Z9/Zf) — справочно + методы

| Репо | Тип | Польза | Путь |
|---|---|---|---|
| https://github.com/He0xD4C0/Nikon_Z5_2-firmware-research | RE/GPL | **AMP 5***, RE 4 — Z5II 1.20: контейнер «старого/нового поколения», initramfs, **OSS-пакет Linux/BusyBox** (манифест `refs/oss/MANIFEST.md`), `FirmwareChkLib.c`, LaMainApp IPC. *Клон неполный: чекаут упал на длинных именах — доводится* | `sources\He0xD4C0_Nikon_Z5_2-firmware-research` (частично) |
| https://github.com/RdWing/Fenestra (ветки `z63-c201-port`, `wip/z63-video-modules-fork-20261110`, `codex/zf-c301-link81`) | Мод/Э | **Д 5***, AMP 5* — в ветках: `include/fenestra_native_display.h`, `src/native_display.c`, `src/platform/z63_c201/display_profile.c`, `host/z63_emulator_smoke.py` (963 строки), у Zf: `linux_profile`/`rtos_profile` — явная модель «RTOS + Linux» в EXPEED 7. У нас только upstream main — **клон веток в очереди** | — |
| https://github.com/ephowe/nikon-z8-halfpress-raw-precapture | Э/М | Э 4, М 4 — QEMU-валидированный прототип NEF pre-capture Z8 | `sources\ephowe_nikon-z8-halfpress-raw-precapture` |
| https://github.com/s3lemming/z9-qemu | Э | Э 4 — GPL-продолжение z9-qemu (native audio…) | `sources\s3lemming_z9-qemu` |
| https://github.com/A2Sumie/NijiN | Мод | Мод 3 — source-only toolchain фич прошивки Z8 | `sources\A2Sumie_NijiN` |
| https://github.com/novaglow577-arch/nikon-z9-0532 | Мод/М | М 4 — Z9 5.32: RAW pre-capture & 30 fps RAW+JPEG | `sources\novaglow577-arch_nikon-z9-0532` |
| https://github.com/icxnc1/nikon-z8-rust-builder | Мод | Мод 2 — GUI-сборщик патчей Z8 на Rust | `sources\icxnc1_nikon-z8-rust-builder` |
| https://github.com/blueicx/NikoZ8S | RE | RE 2 — offline research Z8 C 3.12 | `sources\blueicx_NikoZ8S` |
| https://github.com/RdWing/nikon-lut-to-np3 | LUT | 2 — LUT→NP3 в браузере (справочно к нашей LUT-работе) | `sources\RdWing_nikon-lut-to-np3` |

### 1.3 Nikon — FR-эпоха (D200/D300/D90/D750/D3500) и медиа

| Репо | Польза | Путь |
|---|---|---|
| https://github.com/Pinksert/D300-firmware-analysis , /D90-firmware-analysis , /D200-firmware-analysis | RE 4 — разбор прошивок A/B («A=IO-сопроцессор, B=главный MCU»), сырье для FR80-линейки; у нас был только эмулятор D300 | `sources\Pinksert_D300-firmware-analysis`, `…D90…`, `…D200…` |
| https://github.com/LuisVergara-kun/d3500-expeed4-research | RE 3 — EXPEED 4: docs + evidence | `sources\LuisVergara-kun_d3500-expeed4-research` |
| https://github.com/koshiro/nikond750 | RE 2 — XOR, модули, WiFi BCM43362 | `sources\koshiro_nikond750` |
| https://github.com/missingno7/nevtoraw | **М 4** — 20.11 был пустой, теперь C++ 310 КБ: экстрактор кадров из N-RAW (NEV) | `sources\missingno7_nevtoraw` |
| https://github.com/simeonpilgrim/nikon-firmware-tools | RE 4 — классика (★308), пуши 2026; **только дерево (blobless)**, разбор изменений — дальше | `sources\simeonpilgrim_nikon-firmware-tools` (tree) |

### 1.4 GoPro GP1 = SC2000A = M-10V (тот же кремний, что Z50-класс)

| Репо | Тип | Новое? | Польза | Путь |
|---|---|---|---|---|
| https://github.com/hypoxic/gopro-HERO7 | RE/GPL-артефакты | **да** | **Д 4, AMP 4*** — DTB HERO6/HERO7 (GP1), kernel config, dmesg, cmdline, `c test mode`, `memmap`, «mcu gpio defines»; *анализ DTB на display-узлы* | `sources\hypoxic_gopro-HERO7` |
| https://github.com/ADCDS/gopro-root | RE | **да** | RE 5, AMP 4 — **root на HERO8 Black (GP1) через gpNet SC-команду**: shell на Linux-стороне Milbeaut M10V (справочно к USB) | `sources\ADCDS_gopro-root` |
| https://github.com/KonradIT/gopro-firmware-archive | архив прошивок | **да** | 2 — ссылки на прошивки HERO6–13/MAX (образцы для сравнения) | `sources\KonradIT_gopro-firmware-archive` |
| https://github.com/gopro/OpenGoPro | официальный SDK | **да** | 1–2 — спецификация API BLE/HTTP + демо; Linux-части камеры там, по-видимому, нет; **только дерево**, проверка — дальше | `sources\gopro_OpenGoPro` (tree) |
| блоги hypoxic (GP1/GP2/GP3) | веб | **да (тексты)** | AMP 5 — кто стартует Linux, T-Kernel на 3 ядрах, IPCU, экран; тексты сохранены | [`a1-github\web\hypoxic_gp1_sc2000a_study.md`](web/hypoxic_gp1_sc2000a_study.md), [`hypoxic_gp2_research.md`](web/hypoxic_gp2_research.md), [`hypoxic_gp3_mission1_pipeline.md`](web/hypoxic_gp3_mission1_pipeline.md) |
| https://github.com/hypoxic/m16c-interface | RE-инструмент | **да** | RE 3 — программатор Renesas M16C по UART-boot (fork q3k), дамп флеша M30626FHPFP, timing-атака на ID-PIN (на VER.4.04 не работает, ключ all-zero) — метод «дамп MCU через бутлоадер» | `sources\hypoxic_m16c-interface` |

### 1.5 Leica (MAESTRO = Milbeaut)

| Репо | Польза | Путь |
|---|---|---|
| https://github.com/matnetik/m11-firmware-notes | **RE 4, М 4*** — M11 (MAESTRO III): JPEG color pipeline, **.FW-контейнер и hash chain**, rebuild tools | `sources\matnetik_m11-firmware-notes` |
| https://github.com/Issue421/leica-m10-toolkit | RE 3 — M10: package codec, offline inspector, XPan crop math | `sources\Issue421_leica-m10-toolkit` |
| https://github.com/gasdevmco/leica-m8-firmware | Мод 3 — M8 2.014: 14-bit RAW, in-camera DNG | `sources\gasdevmco_leica-m8-firmware` |
| https://github.com/lukebaze/LeicaM8-mod | Мод 2 — film looks в JPG-конвейер M8 | `sources\lukebaze_LeicaM8-mod` |
| https://github.com/alexhude/LeicaHacks | RE 3 — инструменты реверса Leica M (★82, 2019) | `sources\alexhude_LeicaHacks` |

### 1.6 Pentax / Ricoh (PRIME / GR — Milbeaut)

| Репо | Польза | Путь |
|---|---|---|
| https://github.com/yunhyok/pentax-k3iii-firmware-analysis | RE 4, AMP 4* — K-3 III v2.20: recovered scripts, **«verified Socionext UART source»**; *анализ* | `sources\yunhyok_pentax-k3iii-firmware-analysis` |
| https://github.com/yunhyok/pentax-k3ii-firmware-analysis | RE 3 — ARM startup evidence | `sources\yunhyok_pentax-k3ii-firmware-analysis` |
| https://github.com/yunhyok/pentax-q7-firmware-analysis | RE 2 — MIPS ELF inventory | `sources\yunhyok_pentax-q7-firmware-analysis` |
| https://github.com/Penth4x/k10d-firmware-c | RE 3 — C-декомпилят прошивки K10D | `sources\Penth4x_k10d-firmware-c` |
| https://github.com/xxxizum1kxxx/rev_k52s | RE 2 — K-5 IIs: factory script / debug menu | `sources\xxxizum1kxxx_rev_k52s` |
| https://github.com/i-am-shodan/PentaxFirmwareTool | RE 3 — инструмент прошивок K30 (2014) | `sources\i-am-shodan_PentaxFirmwareTool` |
| https://github.com/i-am-shodan/PHDK | RE | 3 — Pentax Hacker Development Kit; **только дерево** | `sources\i-am-shodan_PHDK` (tree) |
| https://github.com/radium-wang/ricoh-gr4-firmware-analysis-and-feature-expansion | RE 5*, Д 4* — разбор прошивки GR IV (автор закрытых репо Hasselblad); *анализ* | `sources\radium-wang_ricoh-gr4-firmware-analysis-and-feature-expansion` |
| https://github.com/ahonn/GRKit | нативный код | **AMP 5*, Д 5*** — C-код, грузится с SD через «SD script» без правки прошивки (GR III/IIIx/IV), live preview и оверлеи; 110 МБ — **только дерево**, выборочный чекаут — дальше | `sources\ahonn_GRKit` (tree) |
| https://github.com/Nielk74/ricoh-gr3-doom | нативный код | **Д 5*** — нативный DOOM на GR III: camera controls, **live-view rendering** | `sources\Nielk74_ricoh-gr3-doom` |
| https://github.com/caioluders/gr3x-lain-edition | Мод | Д 4* — своя меню (DOOM, Game Boy, boot splash) | `sources\caioluders_gr3x-lain-edition` |
| https://github.com/lemonadesaltbagel/GR4-DOOM | Мод | Д 3 — загрузчик игры патчем прошивки GR IV | `sources\lemonadesaltbagel_GR4-DOOM` |
| https://github.com/cqkking/ricoh-gr4-hlg-mod | Мод | **М 4*** — BT.2100 HLG HDR still на GR IV | `sources\cqkking_ricoh-gr4-hlg-mod` |
| https://github.com/lemonadesaltbagel/GR4-XPanUnlock | Мод | **М 4*** — 65:24 в GR IV = смена окна считывания (к open gate/aspect) | `sources\lemonadesaltbagel_GR4-XPanUnlock` |
| https://github.com/lemonadesaltbagel/GR4-MonoUnlock | Мод | 3 — B&W-looks | `sources\lemonadesaltbagel_GR4-MonoUnlock` |
| https://github.com/lemonadesaltbagel/GR4-LUTSmith | LUT | 3 — .cube → Image Control | `sources\lemonadesaltbagel_GR4-LUTSmith` |
| https://github.com/nils-fl/RicohGR | RE | 3 — read-only study AF subsystem GR IIIx | `sources\nils-fl_RicohGR` |
| https://github.com/idontknownihil/gr3-film-mods | Мод | 2 | `sources\idontknownihil_gr3-film-mods` |
| https://github.com/overscanindustries/koma | новая прошивка | 3 — «новая прошивка» GR DIGITAL 2005 | `sources\overscanindustries_koma` |
| https://github.com/aa2246740/projectricoh | RE | 2 — Ricoh GXR | `sources\aa2246740_projectricoh` |

### 1.7 Sigma fp / Panasonic MN103 / Olympus TruePic / UniPhier

| Репо | Польза | Путь |
|---|---|---|
| https://github.com/wjhrdy/fpl-modkit | **Д 4*** — SIGMA fp L 3.02 mod kit: **Screen Flip source**, camera research; *анализ* | `sources\wjhrdy_fpl-modkit` |
| https://github.com/charlatanshost/fp-codec-lab | **М 4*** — новые кодеки/raw-сжатие записи на SIGMA fp 5.02 (на fpSup) | `sources\charlatanshost_fp-codec-lab` |
| https://github.com/uben001/fp-ELZone-FalseColor-toggle-legends | Мод 2 — AutoRun-карта | `sources\uben001_fp-ELZone-FalseColor-toggle-legends` |
| https://github.com/lachgil/sigma-fp-lab | RE 2 | `sources\lachgil_sigma-fp-lab` |
| https://github.com/flatpanda/om-emu | **Э 4*** — эмулятор прошивок Olympus/OM MN10300 | `sources\flatpanda_om-emu` |
| https://github.com/Meghnus/oly-truepic-harness | Э 4* — harness эмуляции TruePic (MN10300/AM33) | `sources\Meghnus_oly-truepic-harness` |
| https://github.com/xulfr/om-firmware-atlas | RE 3 — карта исследований Olympus/OM | `sources\xulfr_om-firmware-atlas` |
| https://github.com/fishcu/oly_fw_analysis | RE 3 (★103) | `sources\fishcu_oly_fw_analysis` |
| https://github.com/nsud-dev/olympus-firmware-notes | RE 3 | `sources\nsud-dev_olympus-firmware-notes` |
| https://github.com/nivag8899/olympus-em1m3-research | RE 2 | `sources\nivag8899_olympus-em1m3-research` |
| https://github.com/nsud-dev/ghidra-mn103 | RE 4 — Ghidra-модуль процессора MN103/AM33 с декомпилятором (образец «как сделать Ghidra-модуль под чужое ядро») | `sources\nsud-dev_ghidra-mn103` |
| https://github.com/19h/ida-uniphier-ipp | RE 2 — IDA-модуль UniPhier IPP | `sources\19h_ida-uniphier-ipp` |

Не клонировано (осознанно): GoPro-хост-утилиты (webcam/импорт), Ricoh/Pentax/Olympus LUT- и film-приложения,
эмуляторы-дубли Z8 (YCX81/PIPA12344/Fenestra — уже есть), `thrains0220-byte/ep5-fw-reverse` (1,29 ГБ —
взять README/docs через raw), `twang2218/pentax-firmware` (145 МБ бинарников-архив), `crciuperca/Ricoh-GR-IIIX-HDR` (174 МБ),
`maxxponyata-sys/tasrecovery-gopro-hero7` (HERO7 Silver/White = Qualcomm, не Milbeaut).

### 1.8 Веб-архив (уже сохранён, `a1-github\web\`)

[`hypoxic_gp1_sc2000a_study.md`](web/hypoxic_gp1_sc2000a_study.md), [`hypoxic_gp2_research.md`](web/hypoxic_gp2_research.md), [`hypoxic_gp3_mission1_pipeline.md`](web/hypoxic_gp3_mission1_pipeline.md),
[`hypoxic_blog_index.md`](web/hypoxic_blog_index.md), [`hypoxic_hero13_teardown.md`](web/hypoxic_hero13_teardown.md), [`hypoxic_max2_teardown.md`](web/hypoxic_max2_teardown.md),
[`kurnal_expeed7_dieshot.md`](web/kurnal_expeed7_dieshot.md) (+ `img\kurnal_nikon-expeed7_11.58x10.80x0.75mm.jpg`, 4,5 МБ),
[`kurnal_index.md`](web/kurnal_index.md) (у Kurnal из камер только EXPEED 7 и Canon DIGIC X/Accelerator — **die shot EXPEED 6/Milbeaut нет**),
[`grokipedia_milbeaut.md`](web/grokipedia_milbeaut.md) (чипы по поколениям: MB91683 (M-4), MB91696AM (M-6), MB86S22AA (M-7, 55 нм DDC), MB86S27 (M-8M), MBG967, SC2000 (M10V)),
`wikipedia_{milbeaut,expeed,image_processor,socionext,venus_engine}.md`,
[`fujitsu_2007_mb91680a_sigma.md`](web/fujitsu_2007_mb91680a_sigma.md), [`leica_pr_2014_maestro_ii.md`](web/leica_pr_2014_maestro_ii.md), [`panasonic_leica_l2_collab.md`](web/panasonic_leica_l2_collab.md),
[`socionext_eu_customized_image_processors.md`](web/socionext_eu_customized_image_processors.md), [`socionext_emmy_73rd_prnewswire.md`](web/socionext_emmy_73rd_prnewswire.md),
[`techinsights_dfr-2202-803_gp2.md`](web/techinsights_dfr-2202-803_gp2.md), [`kronometric_sigma_true_processors.md`](web/kronometric_sigma_true_processors.md), [`dcrainmaker_gopro_gp3.md`](web/dcrainmaker_gopro_gp3.md), [`deployant_leica_m11.md`](web/deployant_leica_m11.md).
Не отдалось (403): gopro.com GP3 press, panasonic history, 3 темы dpreview — добиваются через WebFetch.

---

## 2. Репозитории, склонированные мной в `Z:\proshivka\mv10\sources\` (точные имена папок)

Все `--depth 1 --no-tags`; (tree) = blobless без чекаута.

| Папка | Что (одной строкой) |
|---|---|
| `hypoxic_gopro-HERO7` | DTB HERO6/7 (GP1), kernel config, dmesg, test mode, memdump |
| `hypoxic_m16c-interface` | программатор Renesas M16C (UART boot, дамп флеша) |
| `WonderLantern_z7-qemu` | QEMU Z7: RAW/ISP/LCD |
| `tylermcm_WonderLanternZ7` | расширения прошивки Z7 C 3.80 (LCD DISP, grids, battery) |
| `WonderLantern_WonderLantern-z6` | расширения прошивки Z6 C 3.80 (3 фичи, EG162080.BIN) |
| `youyli03_z5mod` | SD-модульный SDK + патчер Z5 |
| `xioi_z6iifw_patch` | SD-фреймворк расширений Z6II |
| `PuzzleFF_zfc-patchkit` | патчкит Z fc (проверено на камере) |
| `PuzzleFF_nikon-z-region-unlock` | region unlock Z5/Z fc |
| `nightglasses_z7ii-qemu` | QEMU Z7II C1.70 |
| `new-Beginner_nikon-z62-qemu` | QEMU Z6II (вторая машина new-Beginner) |
| `Fly-beep-256_z62_qemu` | QEMU Z6II — **чекаут неполный (91%)** |
| `ephowe_nikon-z8-halfpress-raw-precapture` | NEF pre-capture прототип Z8 (QEMU) |
| `A2Sumie_NijiN` | toolchain фич прошивки Z8 |
| `s3lemming_z9-qemu` | продолжение z9-qemu |
| `novaglow577-arch_nikon-z9-0532` | Z9 5.32 RAW pre-capture / 30 fps |
| `icxnc1_nikon-z8-rust-builder` | GUI сборщик патчей Z8 |
| `blueicx_NikoZ8S` | offline research Z8 C 3.12 |
| `missingno7_nevtoraw` | экстрактор NEV (N-RAW) |
| `Pinksert_D300-firmware-analysis` | разбор прошивки D300 (A/B) |
| `Pinksert_D90-firmware-analysis` | разбор прошивки D90 (A/B) |
| `Pinksert_D200-firmware-analysis` | разбор прошивки D200 (A/B) |
| `LuisVergara-kun_d3500-expeed4-research` | EXPEED 4 research |
| `koshiro_nikond750` | RE прошивки D750 |
| `daqwankoenig_nikon-p510-research` | RE Coolpix P510 |
| `huwanduf_P7000-SCN-Firmware` | кастомная прошивка P7000 |
| `He0xD4C0_Nikon_Z5_2-firmware-research` | Z5II: контейнеры, OSS Linux, initramfs — **чекаут неполный** |
| `ADCDS_gopro-root` | root на HERO8 (GP1) |
| `KonradIT_gopro-firmware-archive` | архив прошивок GoPro |
| `gopro_OpenGoPro` | (tree) официальный SDK |
| `matnetik_m11-firmware-notes` | RE M11: .FW-контейнер, hash chain |
| `Issue421_leica-m10-toolkit` | тулкит прошивки M10 |
| `gasdevmco_leica-m8-firmware` | патчи прошивки M8 |
| `lukebaze_LeicaM8-mod` | film looks M8 |
| `alexhude_LeicaHacks` | инструменты реверса Leica M |
| `yunhyok_pentax-k3iii-firmware-analysis` | разбор K-3 III, Socionext UART |
| `yunhyok_pentax-k3ii-firmware-analysis` | разбор K-3 II |
| `yunhyok_pentax-q7-firmware-analysis` | разбор Q7 (MIPS) |
| `Penth4x_k10d-firmware-c` | C-декомпилят K10D |
| `xxxizum1kxxx_rev_k52s` | RE K-5 IIs |
| `i-am-shodan_PentaxFirmwareTool` | инструмент прошивок K30 |
| `i-am-shodan_PHDK` | (tree) Pentax Hacker Development Kit |
| `radium-wang_ricoh-gr4-firmware-analysis-and-feature-expansion` | разбор GR IV |
| `ahonn_GRKit` | (tree) SD-script нативный фреймворк GR III/IV |
| `Nielk74_ricoh-gr3-doom` | нативный DOOM GR III (live view) |
| `caioluders_gr3x-lain-edition` | мод GR IIIx (меню, DOOM, GB) |
| `lemonadesaltbagel_GR4-DOOM` | DOOM GR IV патчем |
| `cqkking_ricoh-gr4-hlg-mod` | HLG HDR still GR IV |
| `nils-fl_RicohGR` | study GR IIIx AF/recipes |
| `lemonadesaltbagel_GR4-XPanUnlock` | 65:24 GR IV |
| `lemonadesaltbagel_GR4-LUTSmith` | .cube → Image Control |
| `lemonadesaltbagel_GR4-MonoUnlock` | B&W looks GR IV |
| `idontknownihil_gr3-film-mods` | film looks GR III |
| `overscanindustries_koma` | новая прошивка GR DIGITAL 2005 |
| `aa2246740_projectricoh` | Ricoh GXR research |
| `wjhrdy_fpl-modkit` | SIGMA fp L mod kit (Screen Flip) |
| `charlatanshost_fp-codec-lab` | кодеки записи SIGMA fp |
| `uben001_fp-ELZone-FalseColor-toggle-legends` | AutoRun-карта SIGMA fp |
| `lachgil_sigma-fp-lab` | SIGMA fp lab |
| `flatpanda_om-emu` | эмулятор Olympus MN10300 |
| `Meghnus_oly-truepic-harness` | harness TruePic |
| `nsud-dev_olympus-firmware-notes` | заметки Olympus E-M5 III |
| `xulfr_om-firmware-atlas` | атлас исследований Olympus/OM |
| `fishcu_oly_fw_analysis` | анализ прошивок Olympus/OM |
| `nivag8899_olympus-em1m3-research` | RE E-M1 III |
| `nsud-dev_ghidra-mn103` | Ghidra-модуль MN103 |
| `19h_ida-uniphier-ipp` | IDA-модуль UniPhier IPP |
| `RdWing_nikon-lut-to-np3` | LUT → NP3 (браузер) |
| `simeonpilgrim_nikon-firmware-tools` | (tree) классические инструменты реверса Nikon |

Итого 67 папок (63 в пакете + 2 повторно + 2 hypoxic ранее), из них 2 с неполным чекаутом и 4 tree-only.

---

## 3. Полные списки авторов

### hypoxic — 34 репо (14 own + 20 fork)
- **Есть у нас**: GoPro-Research (HEAD 42ac787 2026-10-15 = актуальный), GP2-linux-4.19.124, stubby-1.60.1; fork gr3x-fw-hack (у нас upstream hhornbacher, HEAD 2026-02-13).
- **Скачал сейчас**: gopro-HERO7, m16c-interface.
- **Пропустил**: gopro-mdb-parser (парсер media-БД GoPro), gopro_db (то же), tools (fixmovlongs/orbitupdateparser/pbnano — утилиты GoPro-файлов), mp4-rotate-tool, ProtrackExtractor (парашютный альтиметр), CYPD2_log2hex (Cypress PD), gopro-pwCreator (Wi-Fi пароли), hero5/hero4-session/GoProInfo (Ambarella-камеры, не Milbeaut); fork'и чужих проектов: OpenGoPro (взял upstream), Sony-PMCA-RE, insta360-ble-api, Osmo-GPS-Controller-Demo, nRF5_SDK, nordic_dfu, flutter-nordic-dfu, pc-nrfutil, IOS-DFU-Library, gpmf-parser, chipshouter-picoemp (EMFI-инжектор), ida-arm-system-highlight, ida-xtensa, sequoia-ptpy (Canon PTP), zbar, Smoothieware, screenly-ose — не про Milbeaut.
- **Важно**: отдельных репо с ядром GP1 или GP3 у hypoxic **нет**.

### RdWing — 20 репо (4 own + 16 fork)
- **Есть у нас**: z63patch (HEAD 7807aab 2026-11-14 = актуальный, «Emulator-only, DO_NOT_FLASH»).
- **z8-qemu**: репо `RdWing/z8-qemu` перенесён → `WonderLantern/z8-qemu` (API-редирект; 35★, QEMU 11.1.1, «native controls and functional RAW capture») — у нас есть `WonderLantern_z8-qemu`; по указанию не клонировал.
- **Fenestra (fork)**: 3 добавленные ветки (см. 1.2) — **клон в очереди** (ветки z63-c201-port / wip-z63-video / codex-zf-c301).
- **nikon-lut-to-np3**: скачал.
- **nev2nef**: fork `hayamdk/nev2nef` (NEV→NEF), пуши 2025-09 — не клонировал (не видно своих изменений; NEV теперь есть в `missingno7_nevtoraw`).
- **Пропустил**: RdWing/RdWing (profile README) и 15 fork'ов не по теме (DVM/MMDVM/P25/NXDNY радиолюборство, iOS-твики, SDR).

---

## 4. Реверс-инструменты и методы (таблица — черновик, дополняется после анализа)

| Метод/инструмент | Где найден | Применим к Z50 | Пробовали ли мы (docs/37) |
|---|---|---|---|
| Linux-fb поверх IPCU к RTOS | `m10v_mono\linux-bsp\...\mlb_ipcu_fb.c` | **да, напрямую** (дисплей: пусть RTOS/GR выводит, Linux рисует в буфер) | нет — [НОВОЕ] |
| DTB/DTS реального устройства на M10V | `hypoxic_gopro-HERO7` (hero6/7_dtb), `hypoxic_GP2-linux-4.19.124` | да: узлы display/panel/backlight | частично (GP2 dts смотрели) |
| Код на камере через SD-script / AutoRun-карту | `ahonn_GRKit` (GR «SD script»), `uben001_fp-ELZone…` (SIGMA AutoRun), `youyli03_z5mod`, `xioi_z6iifw_patch` (SD-модули Nikon) | да — наш NKA-загрузчик того же класса | да (NKA/SAPP) |
| QEMU-машина с работающим ЖК | `WonderLantern_z7-qemu`, `nightglasses_z7ii-qemu`, `new-Beginner_nikon-z62-qemu` | да — модели display/GR/DCORE | да (свой nikon-z50-display.c) |
| Эмуляция чужого ISP-ядра (MN10300) | `flatpanda_om-emu`, `Meghnus_oly-truepic-harness` | метод | да (Unicorn/QEMU) |
| Ghidra-модуль процессора с декомпилятором | `nsud-dev_ghidra-mn103` | метод (если встретится неизвестное ядро) | нет |
| IDA-модуль | `19h_ida-uniphier-ipp`, hypoxic/ida-arm-system-highlight (fork) | метод | нет |
| Дамп MCU через UART-бутлоадер (+timing-атака на ID) | `hypoxic_m16c-interface` | метод для EX MCU (STM32F4 — свой бутлоадер) | частично (EX MCU UART boot) |
| Root-shell через сетевую сервисную команду | `ADCDS_gopro-root` (gpNet SC) | метод: искать factory-команду | аналог cmd65 Hasselblad |
| Разбор контейнера + hash chain (rebuild) | `matnetik_m11-firmware-notes`, `He0xD4C0…` (Z5II, FirmwareChkLib.c) | кросс-проверка нашей крипто-модели | да |
| Die shot | Kurnal Insights (EXPEED 7) | нет (EXPEED 6 в галерее отсутствует) | нет |
| TechInsights DFR (GP2) | [`web\techinsights_dfr-2202-803_gp2.md`](web/techinsights_dfr-2202-803_gp2.md) (только анонс) | нет | нет |
| FCC internal photos | не искал ещё | справочно | нет |

---

## 5. Даташиты — статус

- Полный список 202 PDF `socionextus.com` получен через Wayback CDX: `a6-docs\lists\cdx-socionextus-pdf.txt`;
  автосравнение с `socionext-docs\{pdf,downloads}`: [`a6-docs\lists\gap-report-wayback.md`](../a6-docs/lists/gap-report-wayback.md) (формально 196 «нет»,
  но ~40 из них — те же файлы под другими именами; ручная курируемая выборка ниже).
- **Кандидаты на скачивание (ещё не скачаны)**: `Socionext_Milbeaut_Final_12-01-15_web.pdf` (буклет Milbeaut 2015),
  `socionext_flyer_M6M2_v1.2.pdf`, `socionext_flyer_M7M_v1.2_-eng-2.pdf` (мобильные Milbeaut, у нас нет),
  `360_OmniView_AppNote.pdf`, `Socionext_360_Omniview.pdf`, `MB86M24_M25_M26_datasheet.pdf`,
  `MB86M24_M25_M26_Product_Specifications.pdf`, `MB86M24_M25_M26_Low-delay_Encoding_Specifications.pdf`,
  `FS_SC2M50_AD04-00117-1E-1.pdf`, `SC2002-M11S-Factsheet_2020-.pdf`, `MB86M30_factsheet-07_2020.pdf`,
  `LSI-Line-up_AD04-00082-2E-2020-1-1.pdf`, `Socionext_PlatformSoC_Catalog.pdf`, неопознанные `AD04-00085/00086/00087-1E`, `AD04-00078-2E`, `AD04-00129-4E-2020`.
- Пресс-релизы из документа (GP1 `sn_pr20171002_01e`, MB86S27 `sn_pr20151022_01e`, security Milbeaut `pr2017069`, `sn_pr20180320/20180928/20190717_01e`) — **ещё не скачаны**.
- «SC2006A LSI Specification» (упомянут в GP2 `driver-api/clk-m10v.rst`) — **ещё не искал**.
- Даташитов Fujitsu Milbeaut MB9xxxx (FR80) и Leopard LI-M10V-* сверх имеющихся — **ещё не искал**.

---

## 6. Что осталось

1. Завершить 2 неполных клона (`Fly-beep-256_z62_qemu`, `He0xD4C0_Nikon_Z5_2-firmware-research` — longpaths).
2. Склонировать ветки `RdWing/Fenestra`; выборочный чекаут `ahonn_GRKit` (исходники без ассетов).
3. Анализ содержимого ключевых клонов по приоритетам: Д (z7-qemu LCD, WonderLanternZ7, GRKit, ricoh-gr3-doom, fpl-modkit, `mlb_ipcu_fb.c`/`disp8m-*`), AMP (gopro-root, GRKit, He0xD4C0 Z5II OSS, yunhyok K-3 III UART, GP1 DTB), М (GR4-XPanUnlock, hlg-mod, nevtoraw, fp-codec-lab, z9-0532), Э (z7ii-qemu, z62_qemu, om-emu).
4. Дособрать поиск: `milbeaut in:readme`, FR80/FR30 в кавычках, Ricoh GPL-портал (версии ядер GR IIIx/GR IV/K-3 III), «SC2006A LSI Specification», FCC/TechInsights по Leica MAESTRO.
5. Скачать даташиты-кандидаты и пресс-релизы в `a6-docs\pdf\`; списки «скачано/404».
6. Добить 403-страницы через WebFetch; выжимки из hypoxic-блогов (AMP: кто стартует Linux, экран, кнопки).
7. Финальный отчёт: таблица, списки скачанного с размерами, hypoxic/RdWing, даташит-лукуны, инструменты, ТОП-10, лакуны.


---
**ВОЗОБНОВЛЁН** (после лимита Usage 5h) — 2026-11-24 13:36. Далее файл дополняется после каждого шага; финал пойдёт в [`FINAL-RU.md`](FINAL-RU.md) отдельным файлом.

### Шаг A2 (13:5x). Nielk74_ricoh-gr3-doom — нативный код в RTOS GR III 2.10 (разобран tools/camera.c)

* Запуск: ARM-код вшивается в контейнер прошивки `fwdc239b.bin` (официальная 2.10, SHA-256 d6a3c9c2…), «all non-RTOS sections are retained» → код исполняется **в RTOS (T-Kernel)**, адреса 0x53xxxxxx. Кнопка Fn (назначить Aspect Ratio) → хук обработчика 0x53227118.
* Рисование: обёртка стоковой функции отрисовки UI-корня `0x53391B14(root)`; после неё blit в **canvas живого вида = `*(root+0xEC)`** (640×480, два stride). Перерисовка помечается `c[0x14E]=1` + вызов `0x533AB98C(c->root@c+0x15C)`. Владелец UI — глобаль `0x5580438C` (vtable 0x53B2F9E8), сессия хранится в контроллере по +0x6A4 (magic +0x6A0) — «свободные поля» стокового объекта.
* Кнопки: обёртка диспетчера событий `0x532231E8`; сообщение = u16 id + payload(+4), фаза 1=нажатие, 2=отпускание; id 27 = Fn, 4/8–12/30 = игровые, 1/2/3/5/20/23/24/26/32/38 = выход (затвор, playback…).
* Таймер: factory `0x5320AD88` → менеджер `0x5320B01C`; постановка `0x5322B468(mgr, 29, cb)`, отмена `0x5322B1EC`. Память: malloc `0x536AF31C` / free `0x536AF358` (исполняемая куча), свой стек 128 КБ, ручные fixup’ы, sync I-cache через CP15.
* Сборка/проверка: **Zig как ARM-кросс-компилятор из pip (`ziglang`)**, PureDOOM; `tools/check.py` — Unicorn-прогон настоящего ARM-кода (меню, выстрел, два базовых адреса, оба stride, memory guards, «native updater and BOOT loader probes for both banks» — у GR III два банка A/B). `vendor/grmod/container.ts` — кодек контейнера GR III (из Maxwooow/Ricoh-GRMod).
* **Перенос на Z50 сейчас**: шаблон «обернуть draw-функцию корня UI и писать в canvas (+0xEC) + хук диспетчера кнопок с фазами press/release + таймер T-Kernel + исполняемая куча + fixup» — прямой аналог наших задач LCD-оверлея; адреса найти в EG 2.60 по декомпиляции services/display (у нас уже есть FUN_10371648 и т.п.). Zig-тулчейн — способ собирать Thumb-2 вставки без GCC.


### Шаг B (13:56). Незавершённые клоны доведены (через локальный Temp + robocopy, лог `notes\sparse-log.txt`)

| Папка в [`mv10\sources\`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md) | Состояние |
|---|---|
| `RdWing_Fenestra` | **новая**; ветки `z63-c201-port` (активна), `wip/z63-video-modules-fork-20261110`, `codex/zf-c301-link81` |
| `ahonn_GRKit` | sparse-чекаут исходников (521 файл; без [`web/`](web/) 257 и `effects/` 41 — ассеты) |
| `gopro_OpenGoPro` | sparse: `protobuf/`, [`tools/`](../../../../../tools/), верхний уровень (без `demos/` 842 файла) |
| `i-am-shodan_PHDK` | sparse: всё кроме встроенного тулчейна `gcc-arm-none-eabi` (4441 файл) |
| `simeonpilgrim_nikon-firmware-tools` | полный shallow (184 МБ, 1091 файл) |
| `He0xD4C0_Nikon_Z5_2-firmware-research` | sparse: `research/ audit/ labs/ notes/ refs/ tools/ samples/` (без `evidence/` 5516 файлов; на диске осталась и часть evidence/ от прерванного чекаута) |
| `Fly-beep-256_z62_qemu` | полный (12 676 файлов, 214 МБ) |

Вывод по скорости: git-чекаут на Z: идёт ~1–2 файла/с, robocopy /MT:16 — 40 файлов/с. Все тяжёлые операции далее — через `%USERPROFILE%\AppData\Local\Temp\a1sparse`.

### Шаг A3. radium-wang_ricoh-gr4-firmware-analysis-and-feature-expansion — разбор GR IV 1.11.10.7 (Milbeaut SC2000A, RTOS T-Kernel + Linux 5.15)

* **AMP-карта памяти** (`docs/research/2026-10-13-gr4-linux-1gib-memory.md`): DTB в прошивке `compatible = "milbeaut,sc2000a"`, model «Socionext SC2000A EVB w/ RTOS and NETSEC», Linux видит **только `cpu@3` (cortex-a7)**. Linux RAM: bank0 0x40000000–0x43000000 (48 МиБ) + rootfs slram 0x43000000–0x44F00000 (31 МиБ, `slram=slram0,0x43000000,+0x01F00000`) + bank1 0x44F00000–0x4BF00000 (112 МиБ) = **160 МиБ**; общие RTOS/Linux страницы ~0x4FF00000 (узел FDT `snrtos`); RTOS код 0x53000000–0x55000000, данные 0x55000000+; пулы RTOS 1–13 0x59100000–0x5D8A0000, IMAGE1 0x5D8A0000–0x80000000 (551 МиБ), **IMAGE2 0xA0000000–0xE0000000 (1 ГиБ)**; LPDDR3 2 ГиБ (Nanya NT6CL256T64AJ-H1, PoP). FDT display `draw_addrss`: 0xA93D4000/0x38000 и 0xA962C000/0x54600.
* В прошивке лежат DTB (смещение 0x13F28A0, 32 690 Б) и **zImage Linux 5.15.190** (0x13FB7E0, 5,7 МБ), initfs (SquashFS). Утилиты: `tools\audit_gr4_linux_memory.py` (парсит FDT, вшитый config ядра, 15 вызовов инициализации пулов RTOS), `tools\inspect_initfs_readonly.py`.
* **Метод: стоковое ядро GR IV поднято в QEMU** (`virt,gic-version=2`, Cortex-A7, стоковый BusyBox, синтетический UART-мост) с `mem=48M@0x40000000 mem=112M@0x44f00000 mem=864M@0xaa000000` → shell, `/proc/iomem` проверен. Прямой рецепт для нашего Linux на Z50.
* **Заводские интерфейсы** (`docs\firmware-and-shutdown-image-research.md`, `docs\gr4-debug-mode-analysis.md`): заводское меню = 2 файла в корне SD (`DEVELOP.MOD` = 10 байт `07 01 2C 1F 10 03 1E 16 05 2D`) + удерживать MENU при включении. `Camera Mode: Debug` (сеть свойств `ComPropIf`, property ID 0x0E). Отладочная страница Version: включить Debug, выключить, зажать **нажатие заднего диска ADJ** и включить кнопкой **Playback** (проверено на железе); скрытые последовательности: Playback,Playback,DISP,MENU и Down,Left,Fn,MENU → `DevelopmentMenuController`.
* **RTOS↔Linux мосты**: `SHELLCMD`-блок ~650 команд с адресами обработчиков; `lcmd` = «ExecLinuxCommand» → в Linux `sysmgrd` имеет `RecvExecLinuxCommand`/`ExecWithOutput`/`popen`; на железе не доказано (`docs\2026-10-01-sd-bridge-repeat.md`: `is_linux_boot`=1, но `lcmd` вернул 0, `BRDONE.TXT` не появился — `linux_execution_proven: false`). Serial: `/etc/inittab` getty `ttyUSI0` 115200, `/etc/rc.local` — `ttyUSI1`; меню `Serial Input`, `Shell.cpp` ссылается на `A:\UARTI_ON.BIN`. USB: конфиг-скрипт создаёт `mtp.usb0`, интерфейс занят `ptpcamerad` (25fb:2123).
* **Скриптовый движок камеры = Tera Term Language (TTL)**: заводское `Script: Enable` → при загрузке выполняется `C:\script\startup.ttl` (C: = SD, A: = ресурсы камеры); `filecopy`/`filesearch`/`sendln` (в инженерный shell). Так делают замену картинки выключения (`examples\*.ttl.example`, `tools\create_factory_entry.py`).
* Linux-сторона: `/etc/rc.local` стартует `camctld`, `usbd`, `sysmgrd`; `/etc/udev/rules.d/sd.rules` → `/lib/udev/storage.sh` монтирует карту в `/run/SD/<label>` (rw,noatime…); автозапуска с карты нет. Файлы `C:\custom%d.bin` и `C:\imgipcu.bin` — загрузка своих «image control» (передача данных через IPCU).
* Начальная таблица страниц RTOS: TTBR0 0x53004000, секция 0x53 AP=6 (RO), 0x55/0x59–0x5B AP=3, XN=0 везде (`tools\audit_xpan_memory_map.py`).
* **Пользя для Z50**: (1) полный работающий макет AMP на том же кремнии — «RTOS владеет экраном/кнопками/пулами, Linux на ядре 3 с 160 МиБ»; (2) схема заводского входа «файл на карте + кнопка при включении» — искать аналог у Nikon; (3) метод QEMU-прогона стокового ядра; (4) адресное планирование Linux (0x40000000-банк) — у нас SAPP кладёт zImage в 0xA2000000, стоит сверить с пулами RTOS Nikon (док 12).
* Разбор платы: EE Times Japan / TechanaLye, GR IV teardown — https://eetimes.itmedia.co.jp/ee/articles/2605/27/news008_2.html (маркировка SoC — проверить, в архив ниже).

### Шаг A4. yunhyok_pentax-k3iii-firmware-analysis — Pentax K-3 Mark III 2.20 (`fwdc233b.bin`), Milbeaut SC2000A

* Тот же программный фундамент, что у Ricoh GR IV: в прошивке лежит DTB `compatible = "milbeaut,sc2000a\0socionext,milbeaut-evb"`, model «Socionext SC2000A EVB w/ RTOS and NETSEC» (`verify_findings.py:117-118`). «Verified Socionext UART source» = байты 0x157DF0..0x157DFDE в Linux-ядре прошивки побайтово совпали (SHA-256) с функцией `usio_tx_empty` из открытого драйвера Socionext `milbeaut_usio.c` (mainline), UART `0x1e700010` из mainline-Device Tree совпал с DT прошивки (`docs\audit\2026-11-review.md:122`). Копия драйвера: `source\usio.c` (+COPYING).
* **Цепочка загрузки** (`analysis\guide-boot.html`): **M0 → BOOT → RTOS + Linux**. M0 готовит память и читает следующий образ; BOOT читает таблицу разделов eMMC (записи с селектором «bank»), грузит RTOS и передаёт адреса входа по ядрам; Linux стартует маленьким загрузчиком **Stubby** (тот же, что у GoPro GP1; **Ricoh публикует его исходники (GPL)**). В коде M0/BOOT/Stubby хэшей/подписей не найдено (Boot ROM — нет данных). Подпись в публичном исходнике Stubby есть, но включается опцией сборки (`analysis\stubby-load-auth.html`, `stubby-romfs.html`): Stubby монтирует ROMFS, ядро не копирует (хранит указатель, длина 2 993 056 Б), копирует DTB, правит `initrd` в DTB по заголовку INITFS, читает регистр платы → таблица напряжения CPU; вход: 3 регистра (в т.ч. адрес DTB) → переход на ядро (код загружали по 0x41000000 — как GP1). Проверено исполнением оригинального кода в Unicorn (Cortex-A15 / Cortex-M0).
* Диагностический UART M0: 115200 или 1200 бод, делитель = clock/baud − 1 (USIO), вывод CR+LF (`analysis\m0-diagnostic-serial.html`).
* **SHELLCMD-таблица**: 957 записей фиксированной ширины 64 Б в ASCII «имя, 0xАДРЕС\r\n» + нулевой терминатор `shell_cmd_list_end`; база RTOS 0x52500000 (`rtos_catalog.py`, `analysis\command-analysis.tsv`, `command-groups.tsv`). Гайд по командам и шеллу: `analysis\guide-rtos.html`, `shell-backup-path.html`.
* **UI-стек RTOS** (`analysis\guide-ui.html`, `ui-render-chain.html`, `ui-surface-producers.html`, `ui-viewport-producers.html`, `icon-resources.html`, `ui-port-contract.html`): дерево видов; верхний объект — `Canvas` (строки диагностики `RegistCanvas`, `6Canvas`), регистр слотов (напр. 0x526D9454, активность +0x30), снимок видов → вложенная отрисовка; `StringView` (текст): внутренний объект V+0x11C, текстовая конфигурация V+0x188, viewport V+0x50; «поверхность» = RAM-адрес + формат + stride; буфер 8-бит с палитрой, **два экранных буфера с обменом ролей (double buffering)**; у Q7 — 960×480, исполнение оригинального MIPS-кода в angr (VEX).
* Цвет: полный конвейер цвета настройки камеры прогнан в эмуляторе (10 087 совпадений), 16 DCP-профилей Custom Image, переписанные на C матричные ядра проходят header/checksum (`analysis\recompiled-kernels.html`, `firmware-color-pipeline.html`). AF — серия страниц `af-*.html`.
* **Польза для Z50**: (1) третье независимое подтверждение схемы AMP на SC2000A (RTOS на 0–2 ядрах, Linux на ядре 3 через Stubby) и того, что открытые исходники Stubby и ядра Ricoh публикуются; (2) метод «исполнять оригинальный код загрузчика в Unicorn по случаям успех/неудача» — применимо к нашему SAPP/загрузчику; (3) соответствие `milbeaut_usio.c` (mainline) ↔ прошивка — template проверки «какая периферия совпадает с mainline» для Z50.
* Соседние: `yunhyok_pentax-k3ii-firmware-analysis` (K-3 II 1.12: ARM startup evidence), `yunhyok_pentax-q7-firmware-analysis` (Q7 1.01: MIPS ELF).

### Шаг A5 (дисплей, главное). Карта регистров контроллера дисплея Milbeaut для Z50 — файл [`a1-github\LCD-JDS DISP-REGMAP-FOR-Z50-RU.md`](LCD-JDS%20DISP-REGMAP-FOR-Z50-RU.md)

Источник — уже имевшийся у нас код `m10v_mono\linux-bsp\linux-4.4.15` (копии нужных файлов выложены в `a1-github\extracts\`):
* `include/video/disp8m-fb.h` + `drivers/video/fbdev/socionext/disp8m-fb.c` — драйвер **M-8M (MB86S27)**, compatible **`socionext,jdsdisp2b`** (то самое «jdsdisp»): полный список регистров и **готовая Linux-последовательность прямого программирования контроллера** (без RTOS).
* `drivers/video/fbdev/mlb_ipcu_fb.c` + `mlb_fb.h` + `mlb_fb_disp.h` — ревизия **M-10V (SC2000A)**: блоки DCORE/GR; Linux шлёт по IPCU список «регистр←значение», регистры пишет RTOS.
* Раскладка блоков (M-8M: MAIN +0x000, OUT +0x1000, OSD0 +0x2000, OSD1 +0x3000) **совпадает с Z50**: 0x20144000 = MAIN (Y +0x210, C +0x220 = `LYSA0`/`LCSA0`), 0x20145000 = OUT (`TRG` +0x200 = 0x11 → START+TGKMD; `HCYC` +0x30C = 858), 0x20146000 = OSD0 (`GRIDT` +0x200, `GRSA0` +0x440, `GRASA` +0x4C0 — альфа-плоскость, признак ревизии M-10V), 0x20147000 = OSD1 (предположение). Второй экземпляр 0x20140000 — MAIN/OUT/OSD0/OSD1 на 0x1000 раньше.
* Клокы дисплея (DT M-8M): `lcdclk_gated` (LCDCK), `hifclk_gated` (HIFCK — тактирует и DPI, и HDMI TX; **поправка к docs/37 «HIFCK (USB HIF!)»**), `dispax`, `dispah`, `dispap` (AXI/AHB/APB мастера чтения буферов) + power-domain. Прерывания — VSYNC и ошибки (`INTF` бит 16 = VSYNC, бит 0/4/5 = ошибки передачи MAIN/OSD0/OSD1, бит 8/12 = AXI).
* Порядок включения: сбросы → `IFS` (выбор DPI/HDMI — только при сбросе и выкл. клоках) → MAIN/OSD форматы, размеры, stride → OUT (тени, DOMD, TOCTL, INTE/INTC, `FDOEN=1` принудительный цвет, полосы, DOCTL) → тайминги → `RPGEN` → `OSD GRTRG=1` → **последним `OUT TRG=1`**; первый VSYNC-IRQ снимает `FDOEN`.
* **Предложенные разделительные опыты (не выполнялись)**: (1) `FDOEN=1` + `FODATA` — аппаратный сплошной цвет на шину панели без участия слоёв и их DMA: если панель показывает цвет — питание панели и RGB-шина живы, отказ в чтении буферов (клок DISPAX/адреса/stride); (2) чтение `OUT_INTF` 0x20145214 и `OUT_AXISTS` 0x20145218 под Linux; (3) OSD1 как отдельный оверлей; (4) аппаратные сетки/рамки AF (`G*`, `FF*`).
* Ограничения: блок 0x2014C000 («*031») не объяснён; параллельный RGB-выход (DPI/videophy у M-8M 0x20000000) для Z50 не найден.

### Шаг A6. ADCDS_gopro-root — root на GoPro HERO8…HERO13/MAX2 (справочно + AMP)

* Заводская команда `SC` (scheduled capture) демона `gpNet` (AArch64, base 0x400000, работает от root под PID 1 `/sbin/finit`): HTTP `GET /gp/gpCamera?cmd=SC&p=%02` → `system("/tmp/fuse_d/scheduled_capture.sh&")` с карты (`docs\how-it-works.md`). Проверено на HERO11 Black (GP2). `scripts\fw-scan.py` — скан образов прошивок на наличие уязвимости, `docs\firmware-verification.{md,json}`.
* Архитектура (для AMP): `gpHttpServer` (порт 80) собирает **TLV Socionext** (тип 2 `CAT_CGI_BP_CMD`: тег 0x41 код 2 байта, 0x42 payload, 0x44 «gp<pid>», 0x43 константа, 0xEE конец) в очередь `/to_gpnet`; таблица BP-команд — 66 двухсимвольных кодов; исходник `/src/smarty-camera-support/gpNet/src/gpCommand.c:5767`.
* **`/tmp/fuse_d` = SD-карта, смонтированная как `ipcufs`** — файловая система поверх IPCU: картой владеет RTOS, Linux видит её через `fs/ipcufs.c` (есть у нас: `hypoxic_GP2-linux-4.19.124\fs\ipcufs.c`, `CONFIG_IPCU_FS=y` в defconfig’ах Milbeaut). Rootfs только для чтения (`/dev/root ext4 ro`).
* Польза для Z50: (1) готовый драйвер `ipcufs` — способ дать Linux карту/файлы, которыми владеет RTOS, в схеме AMP; (2) прецедент «фабричная команда запускает скрипт с карты» — искать аналог у Nikon (наш NKA-загрузчик — тот же класс); (3) структура TLV-команд Socionext — если у Nikon те же демоны (`gpNet`-подобные).

### Шаг A7. tylermcm_WonderLanternZ7 — расширения прошивки Nikon Z7 C 3.80 (EXPEED 6 = поколение Z50)

* Сборник отчётов с адресами **родной прошивки Z7** (у Z50 адреса другие, но структуры/смещения переносимы поиском по образцу) — `CLEAN_DISPLAY_RESEARCH.md`:
  - таблица привязок виджетов UI `0x1064D610` (61 дескриптор), в каждом по **девять 32-битных масок видимости с +4**; очистка битов `0x22222` прячет съёмочные индикаторы в упрощённом режиме DISP;
  - заливка растра `0x103FAE10(buffer, 720, 480, 0)`; компоненты поверхности `0xB0B09600` (комп. 0) и `0xB0FB9600` (комп. 2);
  - селектор страниц DISP `0x103673AC` / сеттер `0x103673DE`: property `0x2F15/0x2F16` (фото, LCD), `0x2F17/0x2F18` (видео); вид дисплея `0x103FEF80` (1 = LCD, 4 = альтернативный); снимок `0xA201D4D0+0x18A`; универсальный сеттер property `0x104065B0`;
  - маршрут кнопки DISP: слово колбэка в RAM `0xA1829B0C` (источник 0x11EC5D20) → `0x1030DA57`; диспетчер `0x1030D7AC`; ключ `0x29` → допуск `0x103673F6` → цикл страниц `0x1037061C`; ключ `0x28` → `0x1036763C`;
  - **дескриптор поверхности** `0x10433B80(kind, display_id, dataset)`: LCD = 1, внешний = 2, EVF = 4; компонент 1 = UI-поверхность: **LCD 720×480, EVF 1280×960**; адрес растра в `+0x24`, размеры в `+8`, формат в `+0x34`; запись реестра LCD `0xB045F200`.
* `SPLASH_SCREEN_FEASIBILITY.md`: заставка через патч MAIN (3 сайта: 0x101E3DA0, 0x10269842, 0x1042F152; состояние в 0xA9700000); отрисовка только для вызывающего 0x104FFB19 с дескриптором очистки `[0,0,720,480,255]`; **штоковая функция 0x10431738 = декодирование PNG + выдача в графический движок** — у прошивки есть штатный «нарисовать PNG на LCD».
* Загрузка модулей: SD-хост из JKWTCN/z7ii-extensions (порт с Z7II на Z7): задача ждёт карту, читает `Z72APP.BIN`, проверяет заголовок/CRC, выделяет память, применяет релокации, чистит кэш, вызывает Thumb-инициализатор (`SD_MODULE_PORT.md`, `docs`…). Upstream’ы перечислены в `UPSTREAMS.json`: WonderLantern/z7-qemu, JKWTCN/z7ii-extensions, totwoto02/z7-firmware-extensions. Ещё один upstream найден: **`totwoto02/z7-firmware-extensions`** (не клонировал — оценено по описанию как источник звуковой части).
* Польза для Z50: (1) карта UI-механизмов EXPEED 6: маски видимости, страницы DISP, дескриптор поверхности, PNG-рендер — искать аналоги в EG1630 2.60; (2) готовый порт SD-модульного хоста на «однокристальный» EXPEED 6 (Z7), ближе к Z50, чем Z7II/Z30; (3) методика «assisted QEMU + instruction audits» для проверок модулей.

### Шаг A8. youyli03_z5mod — SDK SD-модулей + патчер для Nikon Z5 C 1.50 (EXPEED 6), проверено на железе автором

* Патчер: `python firmware/patch.py build Z_5_0150.bin --out EG165050.BIN` (вход/выход сверяются по SHA-256 с `firmware/known/1.5.0.json`) → голый EG-модуль прошивается штатным меню (тот же канал, что ha1vk/wonder-lantern-z50-firmware для Z50 C 2.60).
* Загрузчик (`docs/loader.md`): база образа **0x10020000**, размер стока **0x02100238** (34 603 576 Б), строка пути и код загрузчика дописаны в конец образа (код в `0x12120248`), пропатчен литерал колбэка по смещению **0x492224** (оригинал `0x104B1F59`), строка меню MY MENU с id **0x410**; «два уровня CRC перепечатаны».
* Контейнер модуля `.Z5M` → на карте `Z5APP.BIN`: заголовок 32 Б: `+0` magic `Z5MD` (0x444D355A), `+12` смещение входа, `+20` размер (32 < size ≤ 0x7FF00), CRC-32; чтение кусками по 848 Б; **файловый и-memory-сервисы не должны быть заняты одновременно** (иначе зависание — найдено на железе).
* **Соглашение о вызовах сервисов прошивки** (`docs/abi.md`): вход из ARM-состояния, код в `ip = 0x80<сервис><argc>00` (пример `0x80340200` = snd_mbx, 2 аргумента), затем `svc #6`; обёртка `stmfd sp!,{r4}; add r4,sp,#4; stmfd sp!,{lr}; svc #6; ldmfd sp!,{lr}; ldmfd sp!,{r4}`. Совпадает с «kernel handoff svc#6» из карты xtd1145 (docs/37 §5).
* Хук затвора (`docs/hooks.md`): объект `0xC18E648C`, указатель в `+8`; коды 0x03030001 полунажатие, 0x03030004 отпуск, **0x03030003 полное нажатие**, 0x03030005 отпуск; альтернатива — колбэк битовой карты ключей (указатель `0xC1811708`, разрешение битом 0 байта `0xC1811750`; бит 0x80000000 = полунажатие, 0x40000000 = нажатие). В колбэке нельзя посылать сообщения, ставить таймеры, звать аудио/файлы; он идёт без PIC-базы (`r9` не установлен).
* Задачи: «pump task» (в общем насосе сообщений) и «raw task» (свой цикл, обязана `rot_rdq`). Модуль перечитывается и исполняется **на каждой перерисовке меню**, статика сбрасывается — состояние держать в куче.
* Польза для Z50: готовый, проверенный на камере того же поколения дизайн «карточного SDK»: точки входа (строка MY MENU), формат контейнера, правила для колбэков/задач, ABI `svc #6`. Напрямую применимо к нашему NKA-пути и к вопросу «как читать кнопки/затвор» (для дисплея/оверлея в стоке).

---
**ВОЗОБНОВЛЁН 2-й раз** (после лимита) — 2026-11-24 15:0x.

**Статус на этот момент**
* Клоны: всё доведено (см. «Шаг B» выше): в [`mv10\sources`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md) 187 папок; `RdWing_Fenestra` (3 ветки) создан; `Fly-beep-256_z62_qemu` и `He0xD4C0_Nikon_Z5_2-firmware-research` доведены через Temp+robocopy (`notes\sparse-log.txt`, все rc=0). Пункт «незавершённые клоны» закрыт.
* Разбор содержимого (готово): дисплеевая карта регистров [`LCD-JDS DISP-REGMAP-FOR-Z50-RU.md`](LCD-JDS%20DISP-REGMAP-FOR-Z50-RU.md); `Nielk74_ricoh-gr3-doom` (шаг A2); `radium-wang_ricoh-gr4-…` (A3); `yunhyok_pentax-k3iii-…` (A4); `ADCDS_gopro-root` (A6); `tylermcm_WonderLanternZ7` (A7); `youyli03_z5mod` (A8); `ahonn_GRKit` — наполовину (архитектура; ниже A9).
* Осталось: даташиты (не начаты) → медиа (GR4-XPanUnlock, hlg-mod, nevtoraw, fp-codec-lab, z9-0532) → эмуляторы (z7-qemu, z7ii-qemu, z62-qemu, om-emu) → ветки RdWing_Fenestra → добить поиск (milbeaut in:readme, Ricoh GPL, SC2006A, FCC Leica, выжимка hypoxic) → [`FINAL-RU.md`](FINAL-RU.md).

### Шаг C (даташиты) — ГОТОВО. Итог в [`a1-github\datasheets\DATASHEETS-RU.md`](datasheets/DATASHEETS-RU.md), файлы в `a1-github\datasheets\` (+ `txt\`)

* Скачано **32 PDF (~46 МБ)**, 2 — побайтные дубликаты имеющегося, 3 — зашифрованы паролем, 1 — усечён в архиве. Логи [`LIST.md`](datasheets/LIST.md), [`LIST-2.md`](datasheets/LIST-2.md).
* Главное новое: **MB86S27 (M-8M) = 2× Cortex-A5 400 МГц «(Socionext RTOS/Linux)», H.264 FullHD120/4K30 до 6 потоков, 1,3 Вт, subLVDS 12 линий** (`sn_pr20151022_01e_Milbeaut_MB86S27.pdf`); **M6M2 = MB91696B**, **M7M = MB86S22A** (flyer’ы); SC2002 factsheet 2020; SC2M50 factsheet; M30 2020/2018; M31 + референс M300 (Cortex-A9 ×2 500 МГц); пресс-релизы GP1, 360°, NAB 2018, Photokina 2018 (Leica ↔ Socionext, с 2008), e8; Leica/Socionext 2016.
* Неопознанные AD04 оказались телевизионными/медиа SoC UniPhier (MN2WS0270/0290/03201/03101AA) и автомобильной графикой. `360_OmniView_AppNote` — автомобильная сшивка Fujitsu 360WAV (Linux, MB86R13), не Milbeaut.
* **Зашифрованы (AES-128, нужен пароль; не подбирался)**: `MB86M24_M25_M26_{datasheet,Product_Specifications,Low-delay_Encoding_Specifications}.pdf`.
* **Усечён в Wayback**: буклет `Socionext_Milbeaut_Final_12-01-15_web.pdf` (1 МиБ, сохранён с суффиксом `.TRUNCATED-1MiB`).
* Технически: python-urllib к `socionext.com` падает по TLS (handshake failure) и обрезает Wayback на 1 МиБ; **curl с браузерным UA качает пресс-релизы и Wayback нормально** (кроме усечённого снимка).

### Шаг A9. ahonn/GRKit (Rust-тулчейн + C/asm runtime; GR III/IIIx/IV) — доведено. Sparse-чекаут удался (521 файл) — `mv10\sources\ahonn_GRKit`

* Архитектура ([`docs\architecture.md`](../a2-emulator/ext/RdWing_z8-qemu/docs/architecture.md)): пакет на SD-карте **на каждом включении кладёт частный код в RAM и вешает хуки на работающий RTOS**; прошивку не меняет, вынул карту — камера стоковая. Три домена: Rust-инструменты на ПК/в браузере (WASM); **установщик исполняется в Linux камеры, его запускает SD-скрипт** («на официальной прошивке только Linux может писать в область кода RTOS»); хуки, ядро и модули работают в RTOS.
* Цепочка (найдена в `crates\grkit-core\src\runtime\loader.rs`, снапшоты `crates\grkit-build\src\tests\snapshots\*.TTL`): заводской `SCRIPT/STARTUP.TTL` → `include LOADER.TTL` → `sendln 'lcmd_resp on'` (перед этим обязательная пауза ≥1 с: обработчик `lcmd_resp` в RTOS пишет через нулевой указатель, пока не построены хост-таблицы команд) → `sendln 'lcmd sh /media/storage1/SCRIPT/GRKIT/SCAN.SH'` → `sendln 'lcmd sh …/INSTALL.SH'` → резидент `RESIDENT.TTL`. **Карта в Linux видна как `/media/storage1`**; `lcmd` синхронный (возвращается после завершения команды Linux). Это и есть тот мост «SD → RTOS shell → Linux shell», который у radium-wang остался недоказанным.
* Установщик в Linux (`runtime\installer.c:1062`): статический ARM-бинарник на «голых» svc-вызовах, открывает **`/dev/mem` O_RDWR|O_SYNC** и `mmap2 MAP_SHARED` — пишет напрямую в физическую память RTOS: частный код кладётся в свободное исполняемое окно **после образа RTOS, ниже 0x55000000** (хвост выровнен на 4 КиБ), правятся только сайты хуков (каждый должен содержать штатную инструкцию). Адреса прошивки ищутся в работающем образе по окну оригинальных байт (перенос между сборками — «relocation»). `runtime\dump\dump.c` — чтение `/dev/mem` только PROT_READ (снятие дампа прошивки для портирования).
* «Fast-boot firmware» (`docs\fastboot.md`, `runtime\fastboot\backend.c`) — официальная прошивка с 2–3 мелкими правками, чтобы SD-скрипты запускали код с карты сразу после включения (в RTOS, до монтирования карты Linux).
* Дисплей (`runtime\viewfinder.h`, `canvas.h`, `framing.c/.S`, `picture.c/.S`): «still-viewfinder service владеет жизненным циклом холста, legacy-слоями, строкой статуса»; **холст живого вида = 720×480, 4 байта/пиксель (ARGB, 0xff000000 + серый)**, `Surface {data, stride}`; `Canvas::Draw` очищает растр перед каждым кадром (`framing_prepare`); надписи — таблицы меток/глифов с прозрачными пикселями (не режут маску кадрирования); рамки/кроп — через изменение области съёмки (`framing.c`). `runtime\targets\gr3-2.10.h`, `gr4-*.h` — адреса и сайты хуков по сборкам прошивок (6 таргетов: gr3-2.10, gr3-2.21, gr4-1.11, gr4-1.20, gr4-1.20-0528, gr4-1.21). Включение SD-скриптов — файлами с карты («Mode Set Command → Complete», камера выключается).
* **Польза для Z50 (AMP)**: (1) доказанная рабочая схема «Linux — загрузчик/отладчик для RTOS» на том же кремнии: `/dev/mem` из Linux даёт запись в память RTOS (сам RTOS свой код писать не может — AP=6/RO); (2) готовый паттерн live-оверлея: хук службы видоискателя + холст 720×480 ARGB + очистка перед кадром; (3) заводская точка входа «скрипт на карте» — у Nikon искать аналог (наш NKA-загрузчик — аналог); (4) при AMP на Z50 Linux через `/dev/mem` может ставить хуки в живой T-Kernel EG — путь к «Linux запущен из приложения на стоке» (док 46 §8.1) без правки прошивки.

### Шаг D1 (эмуляторы, дисплей). WonderLantern_z7-qemu — QEMU-оверлей для Z7 C 3.80 (один EXPEED 6, 2× Cortex-A15), «функциональный конвейер Bayer → ISP → LCD»

* [`README.md`](../../../../../README.md), [`docs\architecture.md`](../a2-emulator/ext/RdWing_z8-qemu/docs/architecture.md): исходный оверлей для **QEMU 10.2.4**; машина `nikon-z7`: 2× Cortex-A15, GIC, MAIN @0x10020000 (33 052 088 Б, SHA-256 e6df1764…), загрузочный SRAM 0x04008000, RAM приложений с 0xA1800000; «assisted startup» (хост останавливает гостя на чекпоинтах и вызывает штатные функции памяти/питания/состояния). Конвейер: синтетический RAW (RGGB u16 2780×932, stride 5568, black 64 / white 4095) → DMA-дескрипторы → функциональный ISP (NV12) → буферы гостя → **GPU-команды (SMAPH-F/OpenVG-подмножество)** → LCD-сканаут с альфой → QMP-скриншот → браузерный пульт. Файлы: `qemu\nikon-z7-lab.c` (168 КБ), `nikon-z7-gpu.h` (28 КБ), `nikon-z7-isp.h`, `nikon-z7-isp-pixels.h`, `nikon-z7-shoulder.h`; тесты `tests\test_gpu.c`, `test_isp.c`, `test_shoulder_display.py`.
* **GPU EXPEED 6 = Fujitsu SMAPH-F (OpenVG)**: `nikon-z7-gpu.h` реализует пути, трансформации, fill/stroke, сэмплирование растров, альфу, упакованные/планарные форматы (регистр цвета заливки 185 — LE RGBA). У нас модели GPU нет — готовый донор.
* Прерывания (из [`docs\architecture.md`](../a2-emulator/ext/RdWing_z8-qemu/docs/architecture.md)): IRQ99 статус `0x20380024` — бит 1 = RAW-ввод завершён, бит 12 = обработка MIPU завершена; IRQ102 статус `0x20100020` — завершение банка команд; останов RAW: 4 drain-запроса → маска `0x014A0000`.
* **Модель контроллера дисплея (`nikon-z7-lab.c` ≈ строки 2464–2680) — карта регистров EXPEED 6, совпадающая с ревизией M-10V** (смещение внутри экземпляра 0x4000; второй экземпляр = 0x20144000):
  - `0x100 / 0x1200 / 0x2100 / 0x3100` — триггеры MAIN/OUT/OSD0/OSD1, маска `0x13` (биты 1:0 + бит 4);
  - `0x1100` — **режим OUT (0…3)** = `IFS` (выбор интерфейса), функция прошивки `0x102410D4`, геттер `0x10241004`; читается 3 ⇒ **у блока 0x20145000 «+0x100 = старт/стоп» из докa 46 — это режим IFS, триггер — `+0x200`**;
  - `0x1210` (запись) / `0x1214` (write-1-to-clear) — маска и статус прерывания дисплея (`z7_display_irq_update`) = `INTE/INTF`;
  - OUT: `0x1204`, `0x1208` (0x301), `0x120C` (`0x10243532/40`), `0x1300` (0x11111 = POLSEL), `0x1304` (TSL), `0x1308` (VCYC), `0x130C` (HCYC), `0x1310` (0x103FF = OVPW), `0x1314`, `0x1318`, `0x131C`, `0x1320`, `0x1324`, `0x1328`, `0x132C` (16 бит), `0x1330`, `0x1338`; `0x1340` (`0x10242752`); `0x1400` (0x030100FF = DOMD, «10241DC4: output conversion and timing»), `0x1420`/`0x1424`; **`0x1480` = порядок компонент на выходе (маска 0x3333, `0x1024209C`)**, `0x14B0–0x14C8` = «additional output conversion geometry» (`0x1024246A`), `0x14D0` (0x333333) / `0x14D4` (0x7711) / `0x14D8` (0x30131) = «**шесть селекторов компонент, enables и byte remapping**» (`0x1024255E`), `0x14E0`/`0x14E4` (0x1024270A); матрицы R2Y `0x1490–0x14A8`, Y2R `0x14F0–0x1508`; **`0x1600–0x1618` = «output crop/scaling rectangle» (`0x10242186`)** = регистры сетки G*; `0x1510` (0x606, TBLASET);
  - MAIN: `0x200` (0x37F0311F = LIDT, «10241706: source dimensions, pixel format and crop»), `0x204` (LISIZE), `0x210–0x22C` (по 4 адреса Y и C = LYSA0-3/LCSA0-3, «10241698»), `0x240`/`0x250` (16 бит = LYHGA/LCHGA), `0x260` (0x30300), `0x400`/`0x40C` (0xFF), `0x404`, `0x408`, `0x410`/`0x430` (0x301 «optional correction enable» `0x10241A0E`), `0x414`, `0x418`, `0x41C`, `0x420`, `0x424`, `0x4A0–0x4B8` и `0x4D0–0x4E8` (матрицы), `0x4C0` (0x606), `0x4F0` (0xFF «lookup-table controls» `0x10243348`), `0x500` (0xFF);
  - OSD0/OSD1 (для OSD1 то же +0x1000): `0x2200` (0x137F0017 = GRIDT «source format and geometry», `0x10242A2C`; **значение Z50 0x30006 укладывается в маску**), `0x2204` (GRTISIZE), `0x2208` (GRTDSTA), `0x2210` (0x03030303 = GRIPO), `0x2214` (0x30300 = GRSCCTL), `0x2218` (0/1 = GRERCV); «102427CE/2924: десять областей на оверлей»: `0x2400–0x2428` (GRISIZE), `0x2440–0x244C` (4 адреса = GRSA0, «10241698»), `0x2480–0x24A4` (GRSA), `0x24C0–0x24E8` (GRASA — альфа), `0x2500–0x2528` (16 бит = GRHGA), `0x2540–0x2568` (GRAHGA), `0x2580–0x25A8` (GRDSTA), `0x25C0` (0x3FF = GRAREN), `0x25C4` (GRBSL), `0x25E0–0x25F4`, `0x2600`, `0x2604` (3), `0x2810`/`0x2814`/`0x2818` («format conversion» `0x10242B9E` = RSZ), `0x2840–0x284C` (матрица), `0x2880`;
  - сбросы: `0x20140000/1000/2000/3000` и `0x20144000/5000/6000/7000`;
  - **за пределами двух экземпляров**: `0x2014C0A0` = 1 «enable/disable» (функции `0x102436F0/FC`, внешний выход не моделируется), `0x2014D100` = 1 «configuration hold, write then clear after delay», `0x2014D200` = «configuration under hold» (`0x102434CC/DE/F0`), `0x2014E000` (`0x10241074..88`). У Z50 «загадочный» блок 0x2014C000 (+0 = «*031») — это, судя по модели, **блок управления выходом/DPI**, а не статус.
* Другие блоки EXPEED 6 из той же таблицы: GPU `0x20060000–0x200682E0` (подача команд `0x20060028–30` функцией `0x1010C62A/632`, восемь слов масок прерываний `0x20068200…2E0`), графический контроллер `0x20180000–0x2018155C` (загрузка таблиц, «0x104FEA6E initial graphics configuration»), маршрутизация форматов `0x20102800–38` (13 записей 0x0F330F33), ISP `0x20380000`/`0x203C0000`, «две банки serial format/clock configuration» `0x2C080108–118`/`0x2C080208–218`, «program address, processor execution unmodeled» `0x2C040014`, USB disable controls `0x2B100000` (`0x103201E0/F6`), клок-гейты `0x04281030` (0x3F07FF07), GPIO `0x04280024` («output enable used by graphics init 0x1044FAB0»), маски прерываний по пинам `0x0426F000–18`.
* **Польза для Z50**: (1) независимо построенная карта регистров дисплея EXPEED 6 с масками и адресами функций Z7 — сверить с нашей моделью `nikon-z50-display.c` и со снимком стока; (2) готовые модели GPU (SMAPH-F), функционального ISP и RAW-DMA — доноры для эмулятора; (3) исправление семантики `+0x100` у OUT и указание на блок 0x2014C0xx (enable/hold/config) как кандидата на «внешний выход» — то, чего не хватало в доке 46 §7.4.

### Шаг D2 (медиа) и D3 (эмуляторы, ветки Fenestra)

**Медиа**

| Репо | Факты (пути) | Польза для Z50 |
|---|---|---|
| `lemonadesaltbagel_GR4-XPanUnlock` | один скрипт `gr4_xpanunlock.py` (769 строк) превращает официальный GR IV 1.11 `fwdc248b.bin` (SHA-256 a2f664df…, 38 648 776 Б) в прошивку с **пятым форматным кадром XPan 65:24**. Список патчей `CHANGES = [(смещение, оригинал, новое, смысл)]` в декодированном payload: `0x01a6e18`, `0x01a6e68` — «live view: whole frame with the crop dimmed»; **`0x01d1e5c: 0400a0e3 → 0500a0e3`** (`mov r0,#4` → `mov r0,#5`) — «aspect menu: XPan as a fifth ratio»; `ICON_OFFSET = 0x3b73cc0` (иконка). Форматы в прошивке — табличные, число форматов зашито иммедиатами; v1.x менял 16:9 на XPan, v2.0.0 добавляет | Метод «добавить форматный кадр» для Z50 (у Z50 только 3:2 и 16:9): искать в EG1630 счётчик форматов (`mov r0,#2`) и таблицу размеров/кропа; live-view — затемнение вне кадра |
| `cqkking_ricoh-gr4-hlg-mod` | HLG-фото для GR IV v1.21 (проверено на железе): пост-патчер Node.js `tools\hlg_patcher_v121\gr4_v121_hlg_patcher.mjs` (9/9 самопроверок), BT.2408-калибровка, Rec.2020 Q12-матрица, 14-бит LUT, хук `SetupAppNInfo` («полярность бита возврата `lr & 0x200` у v1.21 обратна v1.11/v1.20»), APP2 CICP. **Побочные материалы ценнее мода**: `analysis\shellcmd_symbols.csv` — **650 команд SHELLCMD GR IV v1.11 с адресами** (name, vaddr, rtos_offset, payload_offset); `analysis\linux_rootfs_summary.md` — компоненты Linux GR IV (`/etc/revisions`: kernel, camera-controller, camera-ipcu-spec, shmem-manager, system-manager, mtp-server, webapi-server, meta-ricoh-dpf/eg1; `libcmfwk.so` = FJ_IPCU, `libshmem_manager.so`, `camctld`, `sysmgrd`, `webapid`, `membinrdwr`); `tools\fw_container.py` (контейнер: RTOS по смещению 0x17d28, длина 0x140ce00) | Символьная таблица RTOS Milbeaut (имена функций по адресам) — как смотренная Djoulzy для K-1 II/K-3 III; список демонов Linux камеры-родственника |
| `missingno7_nevtoraw` v0.2.0 | C++: кадры N-RAW (`.NEV`) → Bayer DNG (`src\dng.cpp`), стеки серий, суперразрешение 2×; `docs\raw-formats.md`, `docs\development-notes.md`, `src\camera_profiles_extra.json` (профили камер) | Для Z50 N-RAW нет; годится код DNG-писателя и профили Nikon (NEF/NRW) |
| `charlatanshost_fp-codec-lab` | SIGMA fp 5.02 на базе fpSup: LJ92 lossless (работает на FHD), 10-бит, **HEVC: «режим 8 принудительно — патч встаёт, запись падает; в прошивке вообще нет HEVC-муксинга»**, H.264 GOP=1 принимается драйвером, Bayer в H.264/HEVC; `codec-driver-map\regmap-C0700000-C0730000.txt` — регистры кодека | Прямая аналогия для вопроса «включить HEVC на Z50»: даже при наличии энкодера без муксера в прошивке запись не пойдёт |
| `novaglow577-arch_nikon-z9-0532` | Z9 5.32 «RAW pre-capture / 30 fps RAW+JPEG»: исходник внедряемого модуля `firmware_z9.c` (1433 строк, C, AArch64): перехват штатного писателя (`ORIG_WRITE 0x406c8d9c`), DCF-база (`DB_ADD`, `DCF_NAME`…), JPEG-движок (`ENGINE 0x40e8617c`, `RC_PARAMS`), файловый I/O, аллокатор; читает настройки по глобалям (`G_MODE`, `G_LIMIT`, `G_RAWREC`: 1 lossless, 3 HE*, 4 HE); `z9_sitemap.json` — адреса функций и сайты патчей; `build_z9.py`, `linker_z9.py`, `seal_z9.py` | Дизайн «кольцо предзаписи + штатный писатель NEF + DCF API» — переносимая схема для Z50 (свои адреса) |

**Эмуляторы**

* `nightglasses_z7ii-qemu` (QEMU v11.1.2, сабмодуль): «diagnostic QEMU machine for unchanged Nikon Z7II C1.70 firmware components». Прошивка Z7II = 5 компонент (EX / TPJ / MAS / VR / SLA); домены: **MAS = 2× Cortex-A7** (старт CPU0 с VA 0x10103BC8; CPU1 — вторичный init / ожидание RTOS), SLA = 2× Cortex-A7 (частная память и GIC), EX = 1× Cortex-M4; generic timer CNTFRQ 48 МГц, GIC 256 IRQ. Документация по устройствам `docs\devices\*` (gate/*, pairs/* — ступени ISP; banks, transfer, fill, hdmac, ipud, mxic (SPI NOR), memc…), `docs\architecture\expeed6.md` (честно: внутренняя разделка двух EXPEED 6 неизвестна,родной сканаут не достигнут). **`docs\refmap\REFS.tsv` (600 КБ) — карта ссылок: адрес кода → роль → адрес устройства** (примеры: 0x1046D3C6 — сеттер «packed tuple» банка 1 → 0x20145420/24; 0x106EE3CA — обработчик IRQ129 (подтверждение в 0x20181020); 0x106EE3D6 — IRQ130 (0x20180C18); область параметров считывания 0x2006B000: +0x20 адрес, +0x24 stride, +0x28 размер, +0x2C/+0x30 — вторичная плоскость, +0x34 формат (0x00400040 или 0x00010001); `0x20145200` читается 0x12 = «paused»). `docs\startup\display.md`: «banks 0x20140000/0x20144000 — два порта пакетов по десять слоёв, primary/subplane адреса и stride → Pixman → консоль»; `transfer 0x20180000` — графический DMA (IRQ130), парные плоскости (IRQ129); цель EVF — **1024×682 YUVA**, LCD — 720×480.
* `new-Beginner_nikon-z62-qemu` (публичная версия Z62-эмулятора того же автора; ядро QEMU 10.2.4, плата `nikon-z62-dual-lab`): для Z6II C1.70 нужны `eg1850_mas_01700.BIN` (38 750 138 Б), `eg1850_sla_01700.BIN` (8 832 194 Б), `ex1850_012000_bi.bin` (524 290 Б), параметры из 64 МиБ NOR (группы 17, 18, 32); идёт родная загрузка master/slave/controller, меню, съёмочный экран (OSD: экспорежим, MF, уровень, батарея, ISO; фон зелёный), виртуальная SD 4 ГиБ FAT32 монтируется штатно («осталось 485 кадров»), консоль в браузере. `analyze\qemu_display.py`, `firmware_structure.py`, `platform_configuration.py`.
* `flatpanda_om-emu` (JavaScript, браузер): эмулятор MN10300 (AM33) для прошивок Olympus/OM (OM-1 v1.9 E143): контроллер прерываний, таймеры, **OSD-engine, VSC-дисплейный композитор**, интерфейс SCPU; исполняется собственное ядро uITRON, GUI и приложение камеры; отсутствующее заменяется именованными подставками (S-SCENE, S-CARD); «порты» переводят адреса E143 в другие сборки. Документы-спецификации (`docs\om1-*-spec.md`, `mn10300-isa-spec.md`, `model-survey.md` 415 КБ) — образец того, как оформлять карту эмулятора.
* `RdWing_Fenestra` (ветка `z63-c201-port`, Z6III C2.01, EXPEED 7): `include\fenstra_native_display.h` — **`FxNativeDisplayProfile`: ~60 адресов ролей нативного GUI** (compound_draw, gui_draw_body, gui_mark_object_dirty, gui_object_insert/remove, gui_set_visible, gui_target_dimensions, native_constant_paint_rectangle, native_global_surface, native_graphics_target_enable, native_menu_compositor_submit, graphics_acquire/release, **vg* — OpenVG API прошивки** (vgDrawPath, vgCreatePaint, vgDrawImage, vgLoadMatrix…)); `src\platform\z63_c201\display_profile.c` — «исходные вызывающие публикуют состояние цели через владельца графики и пересобирают список композиции; сырой записи в байты цели недостаточно». Ветки: `codex/zf-c301-link81` (Zf: `host\zf_c301_{display,linux,rtos}_profile.py` — явное разделение «RTOS / Linux» на EXPEED 7), `wip/z63-video-modules-fork-20261110` (видеомодули, 31 коммит).
* **Что перенести сейчас**: (1) из `WonderLantern_z7-qemu` — модель GPU SMAPH-F и карту регистров дисплея (шаг D1) в наш `nikon-z50-display.c`; (2) из `nightglasses_z7ii-qemu` — формат `REFS.tsv` и приём «доказанный уровень» для каждого устройства; (3) профиль `FxNativeDisplayProfile` — как чек-лист из ~60 GUI-функций, которые нужно найти в EG1630, чтобы рисовать собственными средствами прошивки (для NKA-приложений и оверлея).

### Шаг E1 (добивка поиска). Новое из `milbeaut in:readme` и FR-поиска — 2 репо докачаны (в `mv10\sources`, всего 190 папок)

* **`23202_goprofw`** (41 КБ, Python + docs, 2026-11-18) — статический разбор `DATA.bin` (257 600 064 Б, `GPRO`) прошивки новейших GoPro на Milbeaut (DTB: `socionext,milbeaut-tpk-evb`, «Socionext TPK EVB»). `docs\01-container-format.md`: пакет = `FWUPD.TXT` (`CAMERA:1`, 10 Б) + `CAMFWV.bin` (64 Б: `WFPG` + код продукта + версия + **crc32(DATA.bin)**) + `DATA.bin`: заголовок 0x200 и таблица разделов по 16 Б (`name[8]` = `MILBEAUT`, flags, size): **p1** stage-1 ARM64 104 448 Б (открытый текст) / **p2** RTOS+ISP 111 481 360 Б — единственное AES-шифрованное (энтропия 8.000) / **p3** ядро Linux Image 9 681 440 Б / **p4** squashfs+LZ4 rootfs 66 088 976 Б / **p5** DTB 23 840 Б / **p6** ресурсы `GPRS` 70 219 392 Б. Заголовок `GPRO`: +0x004 подпись 96 Б (размер P-384, похоже ECDSA), +0x0A4 константный «слот ключа» 16 Б, +0x0C8 16-байтный тег (не MD5/SHA — похоже на MAC). `docs\05-boot-chain.md`: ROM (ключи в OTP) → p1 → (p3, p5, p2); «8K60 ограничен не Linux и не конфигами, а зашифрованным RTOS (p2)»; диапазон проверки подписи без эксперимента не определить. `docs\03-8k60.md`: **таблицу возможностей (res, fps, fov) выдаёт RTOS** (`libgpCtrlD.so`: `GPCONTROL_GET_CAMERA_CAPABILITIES` = «camera-capabilities/v1.0»; цепочка App/HTTP → gpControlD → libgpCtrlD → IPC(mbox) → RTOS), `settings.json` — лишь «перечислимая оболочка», чёрные списки исполняет `libgpBlacklistHandler.so`; номера моделей 64/65/69/71/74. `docs\06-attack-surface.md`: в Linux есть **`ispterm` = `gpRTOSConsole`** (`ispcmd [t=TTY]`, по умолчанию `/dev/ttyGS0`, либо общая память `shared_commem/term-io-addr` / `term-io-size` из Device Tree) — **консоль RTOS-шелла с приглашением `a:\>`** (пример команды `t hiber wipeout`); `gpltcmd` (набор mbox-тестов), `gpsend`, `gpChpTestChannel` (тестовый канал для Linux-команд с белым списком `validateCardID`), adb-скрипты, `gplogd`, заводские данные `cammodel`, `CSI_MODEL_NUMBER`, `CSI_FW_FORCE_UPDATE`. Инструменты: `tools\unpack.py`, `diff_chunks.py`, `build_hybrid.py`.
  → Для Z50: (1) констатируется общая схема Milbeaut-AMP «Linux = UI/сеть/USB, RTOS = конвейер и таблицы возможностей»; (2) **`ispterm` / term-io через `shared_commem`** — ещё один штатный мост Linux↔RTOS, которого не было в наших выжимках; (3) модель «фичи режет RTOS-образ, а не Linux-конфиг» — та же логика, что у Nikon Z50/Z50II/Z30/Z5/Zfc на одном EXPEED 6: отличия следует искать в EG-модуле.
* **`soralis0912_MB8AC031-CFW`** (2,1 МБ) — самописная прошивка для тюнеров Fujitsu/Socionext MB8AC031 (MB86M01/02/03) и MB8AC018: образ главного ядра FR на C собирается **`fr30-elf` GCC** (binutils 2.43.1 `--target=fr30-elf`, GCC 14.2.0; FR — big-endian, `objdump -b binary --endian=big`), образы aux- и ARM-ядра, хост-протокол `FRQ1`/`FRC1` (64-байтный кадр), Python-эмулятор машины для тестов (`docs\toolchain.md`, `docs\image.md`, `docs\frc1.md`, `host\ci\toolchain.sh`). → Единственный найденный живой рецепт сборки тулчейна под семейство FR (для ранних EXPEED: D90/D300/D200 у Pinksert).
* Прочее из добивки: `SC2006A_LSI_Specification.pdf` — только ссылка в `hypoxic_GP2-linux-4.19.124\Documentation\driver-api\clk-m10v.rst` (строка 8, список литературы); в сети файла нет (в GitHub «sc2006» — код курсов NTU). Имя подсказывает: GP1 = SC2000A = M10V, GP2 ≈ SC2006A = M20V (в том же файле — `milbeaut,m20v-clock.h`). `zhaoo/gremote` (Dart, 39 МБ) — приложение-компаньон GR того же автора, не качал; `elliothux/fuji-boost`, `armijnhemel/binaryanalysis-ng` — мимо; `ge0rg/samsung-nx-hacks` упоминает Milbeaut — уже был отклонён как методологический.

### Шаг E2. Ricoh GPL-портал найден и скачан; карта регистров дополнена

* **Ricoh OSS**: рабочая страница — `https://www.ricoh-imaging.co.jp/english/products/oss/` (со слэшем; без него 404). Сохранена: [`a1-github\web\ricoh_oss.md`](web/ricoh_oss.md), список всех **65 архивов** — `web\ricoh_oss_links.txt`. Модели: GR IV/IV HDF (1.01…1.21), GR IV Monochrome (1.00…1.11), GR III/III HDF (1.00…2.21), GR IIIx/IIIx HDF (1.00…1.41), G900SE (1.00…1.06), G900SE II, **PENTAX K-3 Mark III (1.00…2.20)** и Monochrome (1.00…2.20).
* Скачаны (в `mv10\sources\ricoh-imaging_oss\_tarballs\`): **`GRIV_121.tar.gz`** (237 855 178 Б) и **`GRIII_221.tar.gz`** (195 922 137 Б). Внутри: ядро **Linux 5.15.182** (GR IV) и `linux-kernel-1.21.2` (GR III), **`stubby-1.00.1`** и **`stubby-1.21.2`** (исходники загрузчика с `RS_MILBCM0-ES3.bin`, конфигами `config-sc2000-{rtos,rtos-2core,linux}.h`, `src\crypto\` rsa/bigint/sha256, скриптами подписи), busybox, systemd/glibc (GR III), udev/dbus/mwifiex/util-linux (GR IV). `GRIIIx_141` и `K3mkIII_220` по пути `/resources/…` дали 404 — на странице они ведут на `/japan/products/oss/…` (не докачивал).
* Что показал список файлов ядра GR IV 5.15.182 (32-бит ARM, SC2000A): defconfig **`milbeaut_ricoh_EG1_HM_defconfig`**, DTS **`sc2000-ricoh.dtsi`**, `fs\ipcufs.c`, `drivers\block\ipcu.c`, clk-milbeaut/clk-mlb01, usio, spi-sni, DMA milbeaut-*, reset-exstop, dwc3-sn, f_usb20hdc, sdhci-milbeaut, pinctrl-milbeaut — и **ни одного дисплеевoго драйвера**. У GR III (ядро 1.21.2) есть `drivers\video\fbdev\mlb_ipcu_fb.c`, `socionext\{disp8m-fb,disp8m-dpi,fdb,f_hdmi_tx14}.c`, `drivers\sniipcu\*`, `mailbox\{f_ipcu,snrtos_ipcu,ipcu_client}.c` — то же семейство, что `m10v_mono\linux-bsp\linux-4.4.15`.
* Распаковка выбранных файлов в `mv10\sources\ricoh-imaging_oss\{GRIV_121,GRIII_221}\` — фоновая (`notes\ricoh-oss-log.txt`).
* [`LCD-JDS DISP-REGMAP-FOR-Z50-RU.md`](LCD-JDS%20DISP-REGMAP-FOR-Z50-RU.md) дополнен разделом 8 (сверка с моделью z7-qemu): ревизия EXPEED 6 = M-10V; **+0x100 у блока 0x20145000 — режим `IFS`, не «старт/стоп»** (поправка к доке 46); OSD1 = 0x20147000; блоки `0x2014C0A0`, `0x2014D100`, `0x2014D200`, `0x2014E000` — управление выходом.
* FCC Leica: через поиск страница fccid.io не нашлась (только упоминание на Reddit о_internal photos M11-V) — лакунa. `WebFetch` для 403-страниц в этом сеансе не применял (тексты hypoxic-блогов уже лежат локально, выжимка ниже).

---
**ВОЗОБНОВЛЁН 3-й раз** (лимит сброшен) — 2026-11-25. Остаток по §Ж координатора: докачка `Socionext_Milbeaut_Final_12-01-15_web.pdf`, ветки Fenestra (клон есть — дописать выжимку), выборочный чекаут GRKit (проверить), финальный отчёт [`FINAL-RU.md`](FINAL-RU.md).

### Шаг F1 (возобновление 3). Milbeaut_Final — закрыто

* Снимок в Wayback сам обрезан ровно на 1 048 576 байтах (CDX-поле length=964 607 не соответствует факту; проверены id_ и обычный режим, два таймстемпа, curl и urllib). PDF невосстановим (0 страниц в pdftotext и PyMuPDF). Из префикса извлечены 4 JPEG-потока: обложка (3D-чип socionext) сохранена как `datasheets\Socionext_Milbeaut_Final_12-01-15_web.pdf.cover-recovered.jpg`, остальные пустые.
* **Замена скачана**: `datasheets\KAGA_Milbeaut_Factsheet_6_12.pdf` (KAGA FEI Europe, 2020, 652 664 Б) — факты-лист Milbeaut-IP: 9-е поколение, «используется в high-end DSLR премиум-производителей», 300 Мпикс/с (референс 55 нм), MIPI 4/2/1×1,5 Гбит/с, 512 КиБ SRAM. [`DATASHEETS-RU.md`](datasheets/DATASHEETS-RU.md) дополнен.

### Шаг F2. RdWing_Fenestra (3 ветки, уже в `mv10\sources\RdWing_Fenestra`) — выжимка по дисплею/AMP

* **`src\native_display.c`** (676 строк, общий для портов Z63/Zf): привязка к **родному GUI/рендер-сервису Nikon** — «No MMU, physical address arithmetic, emulator register layout or owned scanout buffer is used; the base-object/list/paint ABI is derived from this firmware's own menu callers (403bc830..403bc8c4, 40331468..40331574, 40400358..403e8)». Ключевые факты: (1) рисование идёт **через OpenVG-сервис прошивки** (vgCreatePath/vgDrawPath/vgCreateImage/vgLoadMatrix; 16 уровней яркости; прямоугольники через path; картинки через vgDrawImage с **отрицательным stride** для переворота top-down→bottom-up); (2) «**Nikon paint service also establishes the graphics-service target; GUI object binding alone only updates selection metadata**» — чтобы реально рисовать, нужен и bind объекта, и вызов отрисовки; (3) «**The full-surface scene must not inherit a menu text box's clip**» — состояние OpenVG восстанавливать внутри graphics lock; (4) `gui_mark_object_dirty` — это операция «child-dirty» КОНТЕЙНЕРА, не базового объекта (у листьев портит поля); (5) строки меню содержат кэшированные картинки/тексты-дети — помечать недостаточно, надо помечать и детей; (6) «Native pages share menu surfaces» — категории-иконки принадлежат родительской странице; (7) модальный foreground конструируется лениво, дескриптор 0x80 байт, «native graphics tuple» внутри, первое слово 0x7fdf.
* **`host\zf_c301_display_profile.py`** (ветка codex/zf-c301-link81, 249 строк): таблица **«Z9 ↔ Zf» пар из ~48 функций GUI** с адресами и SHA-256 окон (native_menu_progress, compound_draw 3348 Б, gui_draw_body, gui_object_insert/remove, gui_set_visible, native_constant_paint_rectangle, native_global_surface/target, graphics_acquire/release, row_draw 1212 Б, second_compound_draw 2276 Б, mutex, rgba_float_conversion, transparent_clear_rectangle, view_id/state…). Комментарий: **«OpenVG-библиотека байт-в-байт одинаковая по коду на тех же адресах [0x40250000,0x40258000) у Z9 и Zf»** — то есть OpenVG-слой не меняется между камерами, адреса GUI-объектов меняются. Проверка каждого хука — SHA-256 окна оригинала (метод «preimage»).
* **`host\zf_c301_linux_profile.py`**: «Zf Linux transport helpers» — receive 0x40CA00CC, allocate 0x40CA0B24, release 0x40CA0CD4, offset, try_lock/unlock, enqueue, notify — т.е. в EXPEED 7 есть **штатный транспорт RTOS↔Linux** (очередь с alloc/release/enqueue/notify). `zf_c301_rtos_profile.py`: «native RTOS debug helpers» — command 0x40C018A8, format, create, start, delay (создание задач и задержки). `docs\z63-c201-port.md`: «original Linux shell IPC and the Linux RAM agent pass» — в Z6III порт пользуется **оригинальным IPC к Linux-shell** и агентом в RAM Linux.
* **Для Z50 (EXPEED 6)**: (1) чек-лист из ~48 ролей GUI-функций + OpenVG-слой — искать в EG1630 (у EXPEED 6 GPU тоже SMAPH-F/OpenVG, см. z7-qemu `nikon-z7-gpu.h`); (2) метод «Z9↔Zf пары с SHA окон» переносится на пары «Z6II↔Z50»/«Z30↔Z50» (у нас прошивки тех же камер уже есть); (3) факт «OpenVG-библиотека не меняется между поколениями» — если подтвердится на EXPEED 6, это готовый API рисования для NKA-приложений без реверса каждого вызова.

### Шаг F3. GRKit live-view/оверлеи — дополнение к A9 (файлы в `mv10\sources\ahonn_GRKit\runtime\`)

* **Структура холста живого вида GR III/IV** (`viewfinder.h`, `framing.c`): «canvas» — объект прошивки; `canvas_bitmap()` проверяет: у canvas слово `+0x28` = **720**, `+0x2c` = **480**; у bitmap-объекта `BYTE(+2)`=5 (формат), `HALF(+0x1a)`=480 (строки), `HALF(+0x1c)`=720, `HALF(+0x1e)`=480; данные: `WORD(bitmap,+4)` ≥ stride×480×4, stride в [720,1024], адрес в [0x40000000, 0x80000000−…], выравнивание 4. Т.е. **формат поверхности — 32-бит ARGB, stride до 1024, размеры хранятся в объекте bitmap прошивки**.
* **Ритм отрисовки**: `framing_prepare(canvas)` (= `viewfinder_prepare`) вызывается до каждой отрисовки (очищает bitmap), затем `framing_paint(canvas, bitmap)` — полный кадр с модульными слоями, и `framing_paint_after` — после «native children» канваса (обёртки в `framing.S`). Модульные слои (`module_layers_paint`): модули получают `Surface*` (свой или производный кроп-кадр `frame/focal/cropped`) и paint-функцию. **Overlay-надписи**: `overlay_entry_shaded` пишет пиксели `0xff000000 | gray` прямо в `s->data + (top+y)*s->stride*4 + left` (прозрачные пиксели не трогают холст — «не режут маску кадрирования»), таблица глифов с «spans» (count + u16 first + u16 length + пиксели).
* **Native UI-виджеты** (`targets\gr3-2.10.h`, 133 адреса): `FW_VIEW_INVALIDATE 0x533AD308` («View::Invalidate: запрос перерисовки, если не висит (+0xa0)»), `FW_VIEW_SET_VISIBLE/TOUCH/TOUCHABLE/PARENT/X`, `FW_LINE_VIEW_*` (линии), `FW_ICON_VIEW_*` (иконки), `FW_STRING_VIEW_*`, `FW_LIST_*`, `FW_ROW_SET_ICON/CHECK`, `FW_CANVAS_FILL 0x534C8D64` («IIP rectangle fill»), `FW_SETTINGS 0x5320B31C`, `FW_STILL_ASPECT_GET/SET`, `FW_CROP_GET/SET` (float в s0!), `FW_ALLOCATE`, векторные insert/erase, `FW_LIVE_VIEW_END/STOP`.
* **Для Z50**: это готовый «словарь» ролевых имён виджетных подсистем RTOS-прошивки Milbeaut: invalidate/set-visible/line-view/icon-view/string-view/list/row/canvas-fill/aspect/crop. В EG1630 2.60 ищутся аналоги (у Nikon UI-объекты свои, но классы похожи — см.WonderLanternZ7 «таблица привязок виджетов 0x1064D610, 61 дескриптор, 9 масок видимости»); paint-цепочка «prepare→paint→paint_after + overlay в ARGB с прозрачностью» переносится в NKA-приложение один-в-один (наш nikon-z50-display уже знает адреса слоёв).
* Проверка: **sparse-чекаут на Z: подтверждён** — `runtime\` 89 файлов, `runtime\targets\` 14 (gr3-2.10/2.21, gr4-1.11/1.20/1.20-0528/1.21 + `-native`-варианты + `gr4-processing.S`).

---
**ФИНАЛ ЗАПИСАН** (2026-11-25): [`a1-github\FINAL-RU.md`](FINAL-RU.md) — таблица находок с оценками по содержимому, даташиты ([DATASHEETS-RU.md](datasheets/DATASHEETS-RU.md)), RE-инструменты (сверка с docs/37), ТОП-10 для Z50 с разбивкой (а)дисплей/(б)AMP/(в)USB-справ./(г)медиа/(д)эмулятор, списки скачанного/не-скачанного, лакуны, полный список артефактов. Все задачи задания закрыты.
