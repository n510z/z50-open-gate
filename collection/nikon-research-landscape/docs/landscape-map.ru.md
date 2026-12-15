# Карта ландшафта: темы, репозитории, зеркало, наши результаты

[English version](landscape-map.md)

Составлено по сканам 2026-11-15/20/22 и 2026-12-03 (детали: [methodology](methodology.ru.md)). Имена папок — записи локального зеркала исходников (конвенция `<owner>_<repo>`, дефис в имени репо → `--`). Метки: **[EXT-CAM]** проверено чужой командой на железе; **[STATIC]** выведено из байтов нашей прошивки; **[CAM]** проверено на нашей камере; **[HYP]** гипотеза.

## 0. Наша точка отсчёта

Nikon Z50 (C2.60): заказной чип Nikon «EXPEED 6» — 2×Cortex-A7 + ARM926EJ-S, SMP T-Kernel 1.00.01, только H.264 (блок `0x24070000`), HEVC нет. Это **не** SC2000/M10V, но того же Fujitsu/Socionext Milbeaut-линьяжа (карта адресов ближе к линии M-8M [HYP]). Детали: [guides/report-expeed6-hardware.ru.md](guides/report-expeed6-hardware.ru.md). Наши репозитории-результаты: `z50-open-gate`, `z50-linux`, `z50-qemu-emulator`, `z50-sapp`, `z50-firmware-re`, `z50-apps-menu`, `z50-h264-codec`, `z50-cpu-perf`.

## 1. Open gate у Nikon

| Репо (зеркало) | Что доказано |
|---|---|
| `Anasshlaibi_nikon-zr-opengate-lab` | **[EXT-CAM]** По реальным .R3D камеры ZR: конверт считывания 3:2 = 6064×4040; 16:9 — кроп 312 строк (NCTG-тег `[6, 6064, 4040, 6064, 3416, 0, 312]`); разбор формата NR3D/TICO-RAW слайсов; синтетический 3:2 .R3D декодируется REDCINE-X; модуль open gate 6K как карточный `.wlm` Fenestra. Модель «полная высота + кроп-строки в таблицах» — та же, что наша таблица режимов 0x106459CC |
| `XinmiaoZhao_NikonFirmwarePatch` (★637) | [EXT-CAM] Z8 (EXPEED 7, C3.11): 3:2 open-gate N-RAW, de-squeeze, ProRes/H.265 качество, N-Log/S-Log3, RAW pre-capture, pixel shift. Кремний другой (Wave5 HEVC, 4×A53) — методология и «магазин патчей», не код |
| `RdWing_z63patch`, `RdWing_Fenestra` | [EXT-CAM] Z6III патчи (EXPEED 7): скрытые строки меню размера кадра; Fenestra — экосистема модов Z8/Z9. Приём «скрытые строки меню» на Z50 **не переносится**: у нас страница размера кадра ровно 13 строк [STATIC] |
| `PIPA12344_Fenestra-Z8-C311-source`, `YCX81_fenestra-z8`, `WonderLantern_Fenestra` | Fenestra-семейство: исходники порта, эмуляция-only сборки, SDK модулей `.wlm` (формат карточных модулей — референс для нашего карточного пути) |
| наши данные | Потолок Z50 **3840×2560 (3:2) @23.976/25p [CAM]** живыми правками RAM; ширина >3840 роняет запись [CAM]; кодер ≈1,28–1,31 млн макроблоков/с; таблица режимов 0x106459CC (30 записей), селектор сверён на Unicorn (5632 входа, 0 расхождений); заготовка модуля `og-rows` (строки 20–23 → 3:2, 180/150 Мбит/с) собрана, не прошивалась → [z50-open-gate](../../../README.ru.md) |

## 2. Open gate / методология у Sony (ArcaneLantern и RAM-only сцена)

Организация `ArcaneLantern` (создана 2026-11-18, 18 репо): временные RAM-патчи по USB service-протоколу на BIONZ XR (ARM64, Linux внутри). **Код не переносится (другой ISA), методология переносится 1:1.** Зеркало: `arcanelantern_fx2/a7iv/a6700/fx30/zve1/a7iii/a7siii/a1ii/a7s-open-gate-test` (9 клонов).

- 5 шагов патча: raw write buffer → сенсорные таблицы (NTSC 0x8c0 / **PAL 0x880**) → output size → энкодер (`g_videoParamComb`, 101+6 сайтов) → экран (fit word, frame tables). Наши аналоги: остров 3 `0x04287000` → таблица 0x106459CC → DCORE/JDS DISP → H.264 `0x24070000` → OSD.
- Достижения [EXT-CAM]: 5.7K@300Мбит (A7 IV, I/P-only), PAL-only до 6528×4288 (FX2), 6.9K 6912×2880 вертикальным сквизом (анаморф), HEVC = `mov w0,#2→#7` (FX2), NR/high-ISO-лимитер off одним словом флагов, burst80, cardspeed off, патчи как `designs/*.json` с guards и авто-undo, Unicorn-эмуляция подсистем, `port_addr.py` (перенос адресов через MOVW/MOVT-голосование; таблицы камер одного поколения отличались константным сдвигом +0xf90).
- Уроки-ограничения [EXT-CAM]: full-frame readout ~26 мс → 50p/60p open gate невозможны физически; ширина скейлер-юнита кратна 32; start row ≡ 2 (mod 4), чётность PDAF-блоков; 5.7K не проигрывается в камере (норма).
- RAM-only сцена вокруг: `jeromykovatana_opengate-studio` (3:2 MP4-заголовки + rtmd-гироскоп для Gyroflow), `matheusbgodoi_--_sony-a6700-open-suite` (COW MAP_PRIVATE, 4-слойный бэкап), `RebornTGW_--_Sony-Open-Gate-Lab` (статическая карта сенсор+энкодер таблиц a6700 + **задокументированные тупики**), `leogenot_--_sony-a7m4-custom-firmware-open-gate` (open gate в пересобранной прошивке; «100M» в меню = ~300 Мбит/с реально).
- Что взяли мы: методологию 5 шагов и категории запретов AGENTS.md (flash-forbidden ops) → [z50-open-gate](../../../README.ru.md) и [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.ru.md); расчёты «largest_rows_that_fit» как план поиска менеджера памяти EXPEED.

## 3. Контейнер прошивки и криптография

| Репо (зеркало) | Суть |
|---|---|
| `11ly322_nextz5-fw` (+ `11ly322_z5-fw-research`, старое имя) | **[EXT-CAM]** Контейнер EXPEED 6 (Z5 C1.50) разобран до байта: XOR-маски T1/T2/T3 (3×256 Б, период 16 МиБ) **универсальны для Z5/Z6/Z7II/Z50/Z6II/Z8**; голый модуль `EG1650??.BIN` с карты принимается по одному CRC16 модуля, дайджест контейнера обходится; версия = имя файла. Патчи: 900 с / 24 ч, таблица битрейта (135 Мбит/с), Z5APP.BIN = 20 функций на карте. Снимает вопрос «подписанности» нашей пересборки EG1630 |
| `WonderLantern_nikon-fw-key-tool` | Расшифровка прошивок Z5…Z50/Zfc (наши XOR-ключи совпали с их универсальными) |
| `aiaadikari-glitch_coolpix-p600-re` | Та же схема `T1^T2^T3` на Zoran COACH (COOLPIX): таблицы бутстрапятся **из паддинга образа** — кандидат на универсальное извлечение ключей; посмертный разбор кирпича |
| `Origami-Forever_nikon-z50-3x3-grid` | **[EXT-CAM]** Data-only патч ровно Z50 C2.60: сетка 4×4→3×3, счётчики по 0x106627C2/CE/E2/EE/0x10662802/0E + CRC модуля; размер модуля = наш `eg1630_026000.bi` (31 404 090 Б). Независимое подтверждение нашего конвейера декод→патч→CRC |
| `Plena258_Plena258-NIKON-Z6-BIN-restore` | [EXT-CAM] Ремонт чужого мода Z6 диффом по «реестру»; найдена таблица сервисов экспозиции/Tv (109→119 записей) на EXPEED 6 |
| `LuoStickmin_nikon-l-data` | Контейнер «L firmware» (Distortion Control Data): та же CRC16+XOR схема |
| `simeonpilgrim_nikon-firmware-tools` | Классический декодер контейнера Nikon (DSLR-поколения) |
| `iampaulc_open-camera-firmware` | 23 DSLR nkpack CFW-FULL (EXPEED 2/3/4) + 1M+ декомпиляций Ghidra в компаньонах (не качаем — юридически сомнительны) |
| наш конвейер | → [z50-firmware-re](https://github.com/n510z/z50-firmware-re/blob/main/README.ru.md) |

## 4. SAPP: путь с карты и спасение кирпича

| Репо (зеркало) | Суть |
|---|---|
| `WonderLantern_z5-sapp-rescue` | **[EXT-CAM]** Убитая MAIN на Z5 восстановлена через карточный `SAPP*.BIN`: опознание по последним 16 байтам, **без подписи/CRC**; NOR-писатель с блочной сверкой. **Регламент: на кирпиче 3 кнопки (OK+MENU+zoom) жать ДО установки батареи** (EX-MCU проверяет кнопки только при подаче питания). Код отозван автором (не clean-room), остались доки + SAPP_DATA_IO |
| `WonderLantern_z30-sapp` | Bare-metal SAPP.BIN для Z30 (**наш чип**): LCD bring-up из NOR BootLoader, меню, бэкап NOR, Unicorn-тесты всего образа. Код отозван — берём архитектуру и тестовый стенд |
| наши данные | SAPP-загрузчик Z50 уже используется для Linux r48; критический регламент «кнопки до батареи» включён в инструкцию → [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.ru.md) |

## 5. QEMU-эмуляторы

| Репо (зеркало) | Машина | Что умеет |
|---|---|---|
| `WonderLantern_z7-qemu`, `z9-qemu`, `z8-qemu`, `z30-qemu`, `z5-qemu` | Z7/Z9/Z8/Z30/Z5 | Семейство WonderLantern: RAW→ISP→экран; z30-qemu — ближайший по чипу (EXPEED 6); `nikon-z30-gpu.h` (SMAPH-F OpenVG) используется в нашем эмуляторе |
| `WonderLantern_z63-qemu` | Z6III (новая, 57 патчей QEMU 10.2.4) | RTOS на 3×A53 + **Linux на 4-м ядре**; модель корпусного MCU STM32F4 через frame-link; синтетический объектив на серийном канале; TCG-плагины z63log/z63watch/z63ftrace; правило «необслуживаемый доступ = стоп VM» |
| `WonderLantern_zr-qemu` | ZR | **Запись внутри эмулятора**: 4K HEVC Main10 и 6K R3D NE (x264/x265 хостовые), квалификация записи (проверка кадров, byte-identity) |
| `abaeyens_qemu-expeed` | Z6II, двойной EXPEED 6 | **Модель H.264-кодера на нашем адресе 0x24070000** (STATUS 0xC28, ACK 0xC30, ENABLE 0x454, GOP 0xE10) — основа нашего «виртуального рекордера» [HYP: сверка 8 мест чтения статуса нашего драйвера не завершена] |
| `LuoStickmin_D750/D780/D850-QEMU`, `YCX81_z8-qemu`, `n3therlands_z7-qemu`, `FenchylFeng_z7-qemu`, `new-Beginner_z62-qemu`, `xiaoqingfeng0526_z62-qemu-lab`, `xtd1145_z6ii-fw-lab`, `Fly-beep-256_z62_qemu`, `nightglasses_z7ii-qemu`, `s3lemming_z9-qemu`, `Pinksert_D300-emulator-analysis` | прочие | Эмуляторы DSLR/зеркалок разных поколений; D780 = EXPEED 6 |
| наш эмулятор | Z50 | Грузит настоящую прошивку C2.60, съём LCD в MP4; **ARM926 не исполняет** (отдельный Unicorn-стенд [guides/arm926-bt-lab.ru.md](guides/arm926-bt-lab.ru.md)); модель кодера baeyens подключается → [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator/blob/main/README.ru.md), [z50-h264-codec](https://github.com/n510z/z50-h264-codec/blob/main/README.ru.md) |

## 6. RAW-видео и NEV/N-RAW

| Репо (зеркало) | Суть |
|---|---|
| `JKWTCN_z7ii-extensions` | **[EXT-CAM]** Z7II (наш EXPEED 6): RAW12 ZRV + экспорт CinemaDNG, дубль-запись/сегменты; выдержки до 1 с; pixel shift 4/8/16/32 с машинной IBIS-калибровкой; bird AF; FTP; 28+ функций. Доказывает: путь «RAW-кадры на карту» на EXPEED 6 существует |
| `missingno7_nevtoraw` | Экстрактор кадров из Nikon NEV raw-видео |
| `lukaj99_ticoraw`, `A2Sumie_NijiN.WaveletRawDec` | Декодеры N-RAW/TICO и wavelet-форматов (clean-room) |
| `tylermcm_nikon-z7-extensions`, `tylermcm_WonderLanternZ7` | Pixel shift 4/8/16 hardware-verified (IBIS ≤0.15 px) на Z7 |
| `Anasshlaibi_nikon-zr-opengate-lab` | (см. §1) формат TICO-RAW слайсов |
| Вывод для Z50 | HEVC/N-RAW в прошивке Z50 нет [STATIC: 0 строк hvc1/hev1/hvcC; кодер только H.264], но **RAW-путь как у Z7II — допустимое направление** [HYP] → [z50-open-gate](../../../README.ru.md) |

## 7. Живой доступ без прошивки: PTP, USB, инъекции

| Репо (зеркало) | Суть |
|---|---|
| `papepopa_d7200fw` | **[EXT-CAM]** D7200: HQ 64 Мбит/с, `co64` (клипы >4 ГиБ на exFAT), клипы до 9 ч, и **debug-билд с вендорским PTP-опкодом 0x90D0 — read-only peek RAM 0x10000000–0x27FFFFFF из живого стока** по USB/PTP-IP. Кандидат №1 в наш USB-тулинг |
| `Narrowcat_FReLIT-CMOS` | **[EXT-CAM]** D5100: 1.7-КБ программа в RAM по штатному USB перехватывает шину сенсора и подменяет Live View параметры на still **14 бит** + региональная экспозиция. Приём «USB → RAM-инъекция → прямой контроль сенсора» |
| `ma1co_Sony-PMCA-RE`, `ma1co_OpenMemories-Docs`, `masterflai_pmca-re-reloaded` | Фундамент Sony-сцены: USB service-протокол, каноническая таблица SoC Sony (MB8AC102 «Gaia» 2009 = Milbeaut!), дампы/backup-свойства |
| наши данные | Свой путь — USB-отладчик (peek/poke RAM+регистры в видеорежиме) и Linux r48 с консолью [CAM] → [z50-linux](https://github.com/n510z/z50-linux/blob/main/README.ru.md) |

## 8. Sony-экосистема (кроме ArcaneLantern)

| Класс | Репо (зеркало) | Суть |
|---|---|---|
| Кастом-прошивки с переподписью | `Erlla_--_sony-a7m4-custom-firmware`, `Hearts-Ace_--_sony-a7r5-custom-firmware` | [EXT-CAM] Пересборка официального пакета + переподпись, установка штатным апдейтетелем с SD; фильтры/звуки/waveform; методика портирования между корпусами |
| RE/рескью | `DavidBuchanan314_--_ILCE-7M4-RE`, `DavidBuchanan314_--_Sony-ILCE-7M4-Linux` | BootROM serial boot, fastboot payload на RP2040, **AES-XTS eMMC без подписей, ключи опубликованы**; GPL-ядро BIONZ XR 4.9 |
| QEMU/ZV-E10 | `cokeenet_zve10-qemu`, `bionz-x-research`, zve10-бандл (см. индекс) | QEMU со стоковой fw; Mod Loader v2 (вкладка «Mods» в нативном меню); LogC3; спасение кирпича однобайтовой правкой |
| Точечные разблоки | `dino2048` ZV-E10 5 ГГц Wi-Fi (в бандле) | 1 байт в `CautionConfig.so` + 3 backup-свойства |
| Карта SoC | `ma1co_OpenMemories-Docs` | Sony 2009 = Milbeaut MB8AC102; GPL ZV-E10 (`sony-zve10-gpl-2.02`, mach-cxd900x0) несёт копирайты Fujitsu/Socionext. Современный BIONZ XR = ARM64 — бинарно несовместим; ближайшее поколение CXD90045 «Astra» (ARMv7) |

Тезис «процессор Sony — тот же Fujitsu/Socionext» подтверждён на уровне исходников, но с оговоркой о поколениях: переносимы механики, не байты. Разбор USB-блока DWC3 поколения CXD90045 (совпадение с Z50 бит-в-бит) и обзор 28 репозиториев ZV-E10 — [research/sony-zve10-usb-repos.ru.md](research/sony-zve10-usb-repos.ru.md).

## 9. Sigma / Fujifilm (Milbeaut- и RTOS-соседи)

| Репо (зеркало) | Суть |
|---|---|
| `gueipul_--_sigma-fp-l-opengate-cinemod` | **[EXT-CAM]** Open gate на **Milbeaut-камере** (Sigma fp L): 1:1/4:3/6:5 + 48/50p. Ближайший по кремнию прецедент open gate вне Sony/Nikon |
| `jhihhe_Jhih-FilmLab`, `lachgil_sigma-fp-lab`, `wjhrdy_fpl-modkit`, `charlatanshost_fp-codec-lab`, `uben001_fp-ELZone-FalseColor-toggle-legends` | Sigma fp сцена: цвет-рецепты, моды экрана, кодек-лаборатория |
| `fujihack_fujihack` (★483) | Fujifilm: USB read/write/exec, заголовки RTOS API, POSIX/graphics-слои поверх RTOS — техники RTOS-хуков для RTOS-мира Nikon |
| `gr3x-fw-hack`, `caioluders_gr3x-lain-edition`, `idontknownihil_gr3-film-mods` | Ricoh GR IIIx моды (Linux-сторона) |

## 10. Соседи по кремнию: GoPro, Pentax/Ricoh, Socionext SDK, T-Kernel

| Репо (зеркало) | Суть |
|---|---|
| `GoPro-Research`, `23202_goprofw`, `ADCDS_gopro-root`, `hypoxic_gopro-HERO7`, `hypoxic_GP2-linux-4.19.124`, `hypoxic_m16c-interface`, `KonradIT_gopro-firmware-archive`, `gopro_OpenGoPro` | GoPro GP1 = **SC2000A (тот же кремний, что наш класс)**: DTS, RTOS-задачи, root; GP2 Linux 4.19 — официальные драйверы Socionext (GPIO/CLKSTOP/EXIU раскладки ровно наших видов) |
| `m10v_ca7_rtos`, `m10v_mono`, `killsmm_m10v_multimedia_server`, `killsmm_m10v_qt_host_controller` | Заводской SDK Socionext SC2000 (SMP T-Kernel для CA7MPCore): наш справочник ядра — SYSCONF, T_CTSK, boot-код совпадают формат-в-формат [STATIC] |
| `linux-mainline-milbeaut`, `linux-mainline-analogs-8d7fe988`, `zynqmp-regs-trm-md-usb3-fragments`, `dwc3-reference-fragments` | Драйверы M10V из mainline (HDMAC/XDMAC/USIO/SDHCI) + аналоговые драйверы (exynos/rockchip/ti/sunxi) как «словарь блоков» |
| `stubby-1.60.1`, `19h_ida-uniphier-ipp`, `ea_bosch_headunit_root` | Загрузчик stubby (SC2000/M8M), IDA-загрузчик Uniphier IPP, головное устройство Bosch на Milbeaut |
| `jr4qpv_rtk_kernel`, `tron-forum_tkernel_2`, `tron-forum_t2ex`, `tron-forum_mtkernel_3`, `tron-forum_mtk3_bsp*`, `tkernel`, `Ninals-GitHub_TRON`, `tron-forum-extra/` | T-Kernel 2.x/3.x и mtkernel — справочное ядро той же школы, что SMP T-Kernel 1.00.01 в камере |
| Pentax/Ricoh: `ricoh-imaging_oss`, `ahonn_GRKit`, `Nielk74_ricoh-gr3-doom`, `radium-wang_ricoh-gr4-firmware-analysis-and-feature-expansion`, `cqkking_ricoh-gr4-*`, `lemonadesaltbagel_GR4-*`, `nils-fl_RicohGR`, `aa2246740_projectricoh`, `i-am-shodan_PHDK`, `i-am-shodan_PentaxFirmwareTool`, `Penth4x_k10d-firmware-c`, `Djoulzy_PentaxK1mark2`, `yunhyok_pentax-*`, `trolldbois_theta`, `Meghnus_oly-truepic-harness`, `fishcu_oly_fw_analysis`, `nivag8899_olympus-em1m3-research`, `nsud-dev_olympus-firmware-notes`, `xulfr_om-firmware-atlas`, `flatpanda_om-emu`, `duart38_--_Hazel-firmware`, `matnetik_m11-firmware-notes` | Pentax K-3 III = Linux+T-Kernel на Milbeaut («двухмировая» схема как у нас); GR IV/GR III моды (XPanUnlock — смена окна считывания, родня open gate); Theta = SOFTUNE REALOS/ARM, та же ОС, что в блоке ARM926 Z50 |
| наши досье (docs/research/) | Патентное досье EXPEED/Milbeaut/ISP/сенсоров (47 верифицированных патентов, привязка к нашим задачам) — [research/patents-expeed-dossier.ru.md](research/patents-expeed-dossier.ru.md); автофокус и «нейросеть» (нет НС в EXPEED 6; CNN у K-3 III на том же M10V; перенос модов Z30→Z50) — [research/af-neural-research.ru.md](research/af-neural-research.ru.md) |
| Hasselblad/Leica/SJCAM: `Jimmy6Smiles_--_*`, `Soptik1290_--_Hasselblad-X1D-50c-Firmware-Toolkit`, `PacoZhou1_--_Open-Hasselblad`, `Konamill-bot_--_x2d-cim-notes`, `scanfsec_--_*`, `derrickyau9_--_*`, `WeiCheng97_--_*`, `rikardwallen_--_x1d-remote`, `overscanindustries_koma`, `Issue421_leica-m10-toolkit`, `alexhude_LeicaHacks`, `gasdevmco_leica-m8-firmware`, `lukebaze_LeicaM8-mod`, `keowu_--_sjcam` | Смежные сцены; X2DII CIM-заметки; Leica M8/M10. Контекст/приёмы, переносов мало |
| прочие утилиты: `FreexFox_project-arcoiris`, `He0xD4C0_Nikon_Z5_2-firmware-research`, `Aristyo2006_z50-HighBitrate`, `chen001-design_nikon-z50-downloads`, `wonder-lantern-z50-firmware`, `ha1vk` (звук затвора Z50), `tokim25_nikon-z30-research` (boot-loop — предупреждение), `novaglow577-arch_nikon-z9-0532`, `s3lemming_z9-firmware-patch`, `blueicx_NikoZ8S`, `ephowe_nikon-z8-halfpress-raw-precapture`, `South-Bridge_z8-*`, `xyl-g_Nikon-Pill`, `PuzzleFF_*`, `xioi_z6iifw_patch`, `Findefor_Z6ModKit`, `LORDHanashiro_nikon-z7ii-research`, `XCQi_Nikon-1-custom-firmware`, `huwanduf_P7000-SCN-Firmware`, `Pinksert_D200/D300/D90-*`, `koshiro_nikond750`, `noahengelking_nikon-d7500-firmware-notes`, `LuisVergara-kun_d3500-expeed4-research`, `AleLosco_OpenEXPEED-*`, `xxxizum1kxxx_rev_k52s`, `terraseraph_nikon-remote`, `iant4093_TruongStream`, `gerard662_nikon-picture-control-matcher`, `Maiengelei_Nikon_*`, `Thresher1861_NikonAIControl`, `alperkaganavci_nikon-raw-playback`, `waiw18_video-to-camera-mov`, `sputier_raw-net`, `daqwankoenig_*`, `mouseos_nikon-coolpix-b500-research`, `aiaadikari-glitch_coolpix-p600-re`, `cskx097986_nikon-d5300-firmware-patch`, `andreasmalataras_D700-*`, `jpereiranet_nef-inject` | Полный список с аннотациями — [sources-mirror-index.ru.md](sources-mirror-index.ru.md) |

## 11. Хронология сканов и рост зеркала

| Дата | Артефакт | Что произошло |
|---|---|---|
| 2026-11-15 | [`snapshot-2026-11/GITHUB-NIKON-2026-11-15.ru.md`](snapshot-2026-11/GITHUB-NIKON-2026-11-15.ru.md) | первый свод «nikon» |
| 2026-11-20 | [`snapshot-2026-11/GITHUB-NIKON-2026-11-20.ru.md`](snapshot-2026-11/GITHUB-NIKON-2026-11-20.ru.md) | свод; в зеркале ~120 папок |
| 2026-11-22 | [`snapshot-2026-11/github-top100-2026-11-22.txt`](snapshot-2026-11/github-top100-2026-11-22.txt) | топ-100 по updated; total_count=1898 |
| 2026-12-03 | [`docs/github-round-2026-12-03/`](github-round-2026-12-03/) | топ-200 + org ArcaneLantern + Sony-экосистема; total_count=1998; скачано ~50 новых + 12 pull; в зеркале **247 позиций** |

Диффы против этих снимков — способ находить «что нового»: `a3-new-and-updated.txt` (141 новое, 57 обновившихся за 2 недели).

## 12. Что использовать нельзя

- ARM64-артефакты BIONZ XR, PTP/SDIO-опкоды Sony (у нас прямой Linux), PMCA-магазин.
- Драйверы EXPEED 7 (Wave5/HEVC, 4×A53) — другой кремний.
- GoPro/Ricoh Linux-загрузчики (SC2000: 4×A7 + Cortex-M0 — другой состав ядер).
- 50p+ open gate под полное окно без аудита readout (у Sony крашит камеры).
- iampaulc per-model компаньоны (декомпиляции+распакованная прошивка внутри — юридически сомнительны), SEO-витрины и авто-репо (см. [methodology](methodology.ru.md) §3).
