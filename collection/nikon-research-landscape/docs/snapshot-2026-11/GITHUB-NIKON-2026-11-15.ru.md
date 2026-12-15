# GitHub-скан «nikon» (страницы 1–10 поиска) — что нового и чем нам полезно

[English version](GITHUB-NIKON-2026-11-15.md)

> Архивный документ. Первоисточник: Z:\proshivka\mv10\sources\GITHUB-NIKON-2026-11-15-RU.md, 2026-11-15.

Дата: 2026-11-15. Источник: `https://github.com/search?q=nikon&type=repositories&s=updated&o=desc`,
страницы 1–10 (по 10 репо = **100 позиций**; выкачаны одним запросом GitHub API
`search/repositories?q=nikon&sort=updated&order=desc&per_page=100` — тот же порядок и состав).
Сырой JSON: `mv10/tmp/github-scan/p1.json`, список-выписка: `mv10/tmp/github-scan/list1.txt`.

Метод: все 100 позиций просмотрены вручную (описания + структура + README каждого скачанного),
сверены с нашим набором в [`mv10/sources/`](../sources-mirror-index.ru.md) (35 репо на момент скана). Скачано **26 новых из выборки
+ 2 базовых репо, найденных по ссылкам внутри выборки** (WonderLantern/z9-qemu и
WonderLantern/Fenestra — базы двух Z8-портов из топа). Всё — `git clone --depth 1` в
`mv10/sources/<автор>_<репо>`, по существующей конвенции. Ничего вне `mv10` не менялось.

## 1. Главная находка: JKWTCN/z7ii-extensions — то, что мы делаем, но на Z7II и «hardware verified»

Нативные C-расширения, **автоматически загружаемые с SD-карты** на Nikon Z7II C1.70. Прямая
параллель нашему SNAKE.NKA/VDLAB, но много дальше по функциональности — и главное **проверено на
железе** (у каждого пункта статус «Hardware verified»): сетки кадрирования с постоянными
настройками, гистограмма + виртуальный горизонт на LCD и в EVF, поворот фото-интерфейса при
вертикальной съёмке, фото-зебры с 8 порогами, **свои DISP-страницы** с нативными прокручиваемыми
списками, отображение фокусного расстояния ручных зумов, процент батареи поверх кадра,
**запись видео без лимита 29:59** (проверено 38:52 при 1080/60p), шорткаты AF-зоны на 5 кнопок
через штатное меню Custom, свой подменю Wi-Fi (регион + 80 МГц AP).

Почему нам ценно: у них есть `sdk/` (заголовки af_control, disp, disp_menu, battery_percent,
focal_length, config…) и `plugins/` (комбинированные C-файлы) — **образец архитектуры
функциональных плагинов и SDK-слоя**, который стоит сравнить с нашим `z50.h`/`app_api.h`
и взять идеи для VDLAB-плагинов (фото-зебры, свои DISP-страницы, безлимитная запись).
Подход «SD-карта → автозагрузка» подтверждает жизнеспособность нашего загрузчика.

## 2. Вторая находка: экосистема Z8/Z9 (EXPEED 7) — зрелые патчеры и два независимых эмулятора

| Репо (скачано) | Что это | Чем нам полезно |
|---|---|---|
| `WonderLantern_z9-qemu` (вне выборки, база) | Z9-эмулятор QEMU, от которого портированы оба Z8 | исходная машина «настоящего» EXPEED 7 — референс для наших QEMU-планов |
| `WonderLantern_z8-qemu` | Z8 C3.11 QEMU 11.1.1: нативные меню, framebuffer/overlays, **NEF-capture на виртуальную NVMe/exFAT** | техника «виртуальная карта» и снапшоты; сравнить с нашим подходом к карточке |
| `YCX81_z8-qemu` | независимый Z8-порт того же базиса + acceptance-протоколы | второй независимый взгляд на те же проблемы |
| `PIPA12344_Fenestra-Z8-C311-source` + `YCX81_fenestra-z8` + `WonderLantern_Fenestra` (база) | **Fenestra: плагин-система с SD-карты** (WLM-модули в `FENESTRA/` на карточке, меню в камере, SDK, Windows-отладочный стол) | **карточная плагин-система + SDK** — самый близкий аналог нашего NKA-загрузчика; предупреждение авторов «не прошивать, риск кирпича» учтено: берём идеи, не бинари |
| `XinmiaoZhao_NikonFirmwarePatch` (★432) | билдер патчей Z8 C3.11: **3:2 open-gate N-RAW, desqueeze, ProRes-качество, ярусы H.265-битрейта, LUT** + `verify.py` | прямая параллель наших MODES/OGT-работ: как оформляют «open gate» и битрейт-ярусы в меню Z8, независимая проверка байтов |
| `xyl-g_Nikon-Pill` | GUI-строитель патчей Z8 из двух схем (NikonFirmwarePatch / Fenestra) | пример упаковки патч-инструментов для пользователя |

## 3. Третья находка: Z6III / Z6II — открытый gate 3:2 и service protocol

| Репо | Чем полезно |
|---|---|
| `RdWing_z63patch` (Z6III C2.01, emulator-only, DO_NOT_FLASH) | **[FX 3:2] 6048×4032 30p в штатном меню Frame size/frame rate** — как добавляют НАСТОЯЩИЙ open-gate пункт меню (мы на Z50 шли через PRM1/OGT1); плюс ProRes-градации, ярусы H.265, S-Log3/Log3G10, anamorphic-desqueeze. AGPL-3.0 — читать, не копировать в бинарные артефакты |
| `Findefor_Z6ModKit` (Z6II C1.70) | **service protocol** и границы recovery после сервисных сессий — прямая параллель нашего канала 0x94FD/FE/FF; классы доказательств документа почти дословно совпадают с нашим DEV-GUIDE (static/emulated/hardware-reported/inferred); таблица модулей EG1850 с load base **0x10020000** — как у нас |
| `xtd1145_z6ii-fw-lab` (EG1850) | machine «двухъядерный A15 + Cortex-M4», веб-стенд, **валидация PTP-пакетов: командная таблица и пустые стабы** (наши S69/S70R-диспетчеры — та же техника), layout двойного NOR + BootLoader |
| `xiaoqingfeng0526_z62-qemu-lab` | самодостаточный набор патчей QEMU 11.1.2 для Z62/Z72: cold boot до заводского меню |
| `new-Beginner_z62-qemu` | Z6II QEMU: оригинальная прошивка + виртуальная сцена + software ISP + **Fenestra loader-only на ARM32** |
| `n3therlands_z7-qemu` | Z7-машина с RAW/ISP/LCD-исследовательскими инструментами + браузерный контроллер |
| `LORDHanashiro_nikon-z7ii-research` | честное «N-Log 10-бит внутренне НЕ доказан» с аудитом — образец методологической дисциплины |

## 4. Расшифровка/форматы прошивок

| Репо | Чем полезно |
|---|---|
| `LuoStickmin_D750-QEMU` | **одни и те же ключи расшифровки D3300/D850/D780 (граф E6→E5→E4)**, 12 flash-раскладок, M-core boot → TTBR0, реальная база IDA 0x90020000 — для нас контракт «ключи EXPEED общего семейства» |
| `LuoStickmin_E4_HQ_VID` | мульти-модельный патчер HQ-видео EXPEED 4 (D750 и др.), `keys/` отдельно от прошивок |
| `LuoStickmin_nikon-l-data` | L-контейнер (Distortion Control Data): 32-байт заголовок, CRC16, XOR-обфускация, восстановление ключа — кросс-проверено на 2.017/2.018 |
| `LuoStickmin_FAILED_RESEARCHING` | три направления с **отрицательными доказательствами** (TIF/AVI/640×424) — экономит нам будущие тупики |
| `AleLosco_OpenEXPEED-Nikon-D90-Firmware-Research` | D90: пакеты обновлений, A/B-образы, flash/коммуникации ~55% — ранний EXPEED, но форматы общие |
| `alperkaganavci_nikon-raw-playback` | **clean-room TICO RAW декодер N-RAW (.R3D/.NEV) для FFmpeg** — формат Nikon raw-video в открытом виде |
| `LuoStickmin_Nikon-Expeed-4-and-5-firmware-tool` | уже был у нас — в выборке подтверждён как актуальный (пуш 2026-11-15) |

## 5. Управление камерой по PTP (USB/Wi-Fi) — соседство нашего моста

| Репо | Чем полезно |
|---|---|
| `terraseraph_nikon-remote` | Windows USB-пульт: **live view**, выдержка/диафрагма, AI-подсказки — что их live-view-конвейер делает по PTP (наш мост так умеет только «изнутри» через VDLAB) |
| `AchooLuv_NikonLink` | Android PTP/IP: **4 МиБ чанки стриминга** по Wi-Fi (AP и STA) — беспроводной канал управления без MTP-ограничений; если нам надоест WPD — готовый протокол |
| `waiw18_video-to-camera-mov` | конвертер обычного видео в MOV, который камера **проигрывает сама** (Z5II, 1080p59.94 H.265 PCM24) — потенциальная «функция для Z50» через наш мост |
| `MJ-best_np3-lab` | менеджер рецептов Flexible Color (.NP3) прямо на SD — формат NP3 |
| `haotiandi1011-lgtm_1dlut-z30-filters` | запись своих **1D LUT в калибровочные слоты C1–C9 Z30 через «частный протокол»** без прошивки — родня наших SETTINGS-экспериментов |

## 6. История/платформа (T-Kernel родня и др.)

| Репо | Чем полезно |
|---|---|
| `Pinksert_D300-emulator-analysis` | полносистемная эмуляция D300 (Fujitsu FR) на чистом Python + 18 драйверов к эмулятору nikonhacker — тот же «uITRON-мир», из которого вырос наш T-Kernel; Io-обработка A-секции |
| `FreexFox_project-arcoiris` | кастомная прошивка D300s v1.02: ручной live view — образец патчей до-EXPEED эпохи |
| `XCQi_Nikon-1-custom-firmware` | J5: MF-лупы, интервал 1 с, разблокировка пунктов — маленькая EXPEED-платформа |

## 7. Что взять на вооружение конкретно (пересечение с нашими задачами)

1. **VDLAB/bridge**: у Z7II-extensions и Fenestra — зрелая SD-плагин-архитектура (SDK, плагины,
   меню активации). Сверить наш NKA-API с их `sdk/*.h`, возможно добавить к нашим экранам
   фото-зебры/гистограмму/свои DISP-страницы по их образцу.
2. **Запись без лимита 29:59** — на Z50 у нас тоже есть таймер записи; у Z7II он снят программно
   и проверен до 38:52 — найти их точку патча и искать аналогичную у нас.
3. **Open-gate через меню (Z6III [FX 3:2])** — альтернативный нашему PRM1-путь: добавить строку в
   штатный список Frame size. Сравнить с таблицей 0x106459CC/OGT1.
4. **Service protocol (Z6II)** — сверить их находки с нашим каналом 0x94FD/0x94FE/0x94FF и
   S145–S148: их документ про recovery после сервисных сессий может объяснить требования
   «чистого» завершения транзакций.
5. **PTP/IP (Wi-Fi)** как резервный канал, если WPD/MTP станет узким местом (4 МиБ чанки).
6. **Ключи EXPEED общие** (D750-QEMU, E4_HQ_VID) — для будущих проверок целостности наших
   пересборок EG.

## 8. Полный инвентарь выборки (100 позиций, вердикты)

Легенда: **✓ск** = скачано сегодня; **есть** = уже было в mv10/sources; остальное — причина отказа.

| № | Репо | Вердикт |
|---|---|---|
| 1 | FocusPointsLrC/Focus-Points (★580) | Lightroom-плагин — мимо |
| 2 | AchooLuv/NikonLink | ✓ск — PTP/IP Wi-Fi канал |
| 3 | LuoStickmin/Nikon-Expeed-4-and-5-firmware-tool | есть |
| 4 | sa1to-asuka/Zync | дубль темы NikonLink (Flutter) — мимо |
| 5 | JKWTCN/z7ii-extensions | ✓ск — SD-плагины, hardware verified (главная находка) |
| 6 | LuoStickmin/E4_HQ_VID | ✓ск |
| 7 | Fish-yuS/z30nikon-price-monitor | монитор цен — мимо |
| 8 | Aspis0/phaseit-readers | ND2-микроформаты — мимо |
| 9 | Pinksert/D300-emulator-analysis | ✓ск |
| 10 | pingcheater/nikon_a-gps | A-GPS файлы — мимо |
| 11 | jhnnsrs/nd2-converter | мимо |
| 12 | ducklove/nikon-value | цены — мимо |
| 13 | AstroWimSara/SolarEclipseWorkbench | затменные скрипты — мимо |
| 14 | RdWing/z63patch | ✓ск — Z6III open gate 3:2 (emulator-only) |
| 15 | mohameddekzi/nikon-institute | сайт — мимо |
| 16 | xtd1145/z6ii-fw-lab | ✓ск — EG1850 machine + PTP-стабы |
| 17 | carminegallina/NiwaCore-public | RPi-хаб — мимо |
| 18 | WonderLantern/wonder-lantern-z5 | есть |
| 19 | A2Sumie/NijiN.LiteBurstSuite | RAW-апскейлер вне прошивки — мимо |
| 20 | 969981/NikonConnect-Android | пустой клон — мимо |
| 21 | alperkaganavci/nikon-raw-playback | ✓ск — N-RAW/TICO декодер |
| 22 | L-Mic/nikon-recipe-sidecar | пусто — мимо |
| 23 | symeng4442/SZCrack | датасет трещин — мимо |
| 24 | terraseraph/nikon-remote | ✓ск — USB live view Windows |
| 25 | ChrisZqaq/NiKConnect | пусто — мимо |
| 26 | LuoStickmin/nikon-l-data | ✓ск |
| 27 | CowBug/nikon-z30-guide | гайды — мимо |
| 28 | wchyumo2009/nikon | метроном — мимо |
| 29 | KatsuraIwamoto/z-mount-product-database | база объективов — мимо |
| 30 | LuoStickmin/FAILED_RESEARCHING | ✓ск — отрицательные доказательства |
| 31 | lcqqhahaha-gif/nikon-refurb-sniper | цены — мимо |
| 32 | activexray/nkscan | плёночные сканеры — мимо |
| 33 | teoteo/focus-stack | микрофокус — мимо |
| 34 | kuolas/raw-files | Rust RAW-превью — мимо |
| 35 | tanyaflos76/OS_labs_Nikonova | лабы — мимо |
| 36 | 2kpurple/nikon-cloud-res | пусто — мимо |
| 37 | darkgrade/darkgrade | AI-проект — мимо |
| 38 | WonderLantern/wonder-lantern-z30 | есть |
| 39 | xiaoqingfeng0526/z62-qemu-lab | ✓ск |
| 40 | kinyokun/sift | culling — мимо |
| 41 | gphoto/libgphoto2 (★1427) | НЕ скачан: универсальная PTP-библиотека ~гигант; наши NikonUnlock+z50_ptp закрывают PTP-слой; вернёмся, если понадобится чужой PTP-код |
| 42 | AbroadUmedaShota/A0CameraStitcher | мимо |
| 43 | fuziki/lens-list | мимо |
| 44 | diydewey/scope-holds | прицельные сетки — мимо |
| 45 | khoimr11/Nikon-_-Report-B2C | пусто — мимо |
| 46 | peterdepaola4/PeterPiper | ND2 — мимо |
| 47 | patchingfailed/...hotspot-ftp-transfer | FTP-перекачка — мимо |
| 48 | sergeymeng/AstroField | астроприложение — мимо |
| 49 | AleLosco/OpenEXPEED-Nikon-D90-Firmware-Research | ✓ск |
| 50 | ldx-ckz/nikonikoni_blog | блог — мимо |
| 51 | AdamRountrey/back-and-forth-releases | КТ-софт — мимо |
| 52 | MarinChen99097/raw-editor | веб-RAW — мимо |
| 53 | Findefor/Z6ModKit | ✓ск — service protocol Z6II |
| 54 | hurui200320/nsg | GPS-железо — мимо |
| 55 | dormail/NikonMicroscope | микроскопы — мимо |
| 56 | 11OP-group/practice-Nikonorov_Roman | мимо |
| 57 | 11ly322/z5-fw-research | есть |
| 58 | WonderLantern/z5-qemu | есть |
| 59 | AmoghKumar/Python-microscope-valves | мимо |
| 60 | naharfg/protether-nx-android | мимо |
| 61 | abaeyens/qemu-expeed | есть |
| 62 | AaronyfDesign/see-through-camera | водяные знаки — мимо |
| 63 | xyl-g/Nikon-Pill | ✓ск — GUI-сборщик патчей Z8 |
| 64 | JSAmedeo/camera-flight-check | мимо |
| 65 | QingSi1145/spektralab-...-patch | «AI-generated, unmaintained» — мимо |
| 66 | YCX81/fenestra-z8 | ✓ск |
| 67 | YCX81/z8-qemu | ✓ск |
| 68 | standinga/dark-sky-measurements | мимо |
| 69 | acta-lgtm/...persistence-case-zf | TeX-заметка — мимо |
| 70 | MJ-best/np3-lab | ✓ск |
| 71 | 1162107757/nikon-camera | пусто — мимо |
| 72 | bp9889/shutterdex | гайды — мимо |
| 73 | lcat2000/nikon1-zhtw-language-patch | языковые скрипты J5/V2 — низкий приоритет, не скачан |
| 74 | XCQi/Nikon-1-custom-firmware | ✓ск |
| 75 | LuoStickmin/D780-QEMU | есть |
| 76 | XinmiaoZhao/NikonFirmwarePatch (★432) | ✓ск — Z8 open-gate/ProRes/H.265 |
| 77 | haotiandi1011-lgtm/1dlut-z30-filters | ✓ск |
| 78 | PIPA12344/Fenestra-Z8-C311-source | ✓ск |
| 79 | ThomasHMD/retro-ingenierie-boitiers | film-look JPEG — мимо |
| 80 | LuoStickmin/D750-QEMU | ✓ск — ключи E6→E4 общие |
| 81 | siamakenna/tmem-neuron-aligner | мимо |
| 82 | liuzhh1/z8-transfer | мимо |
| 83 | LORDHanashiro/nikon-z7ii-research | ✓ск — честный N-Log аудит |
| 84 | cwood1967/napari-nikon-nd2 | мимо |
| 85 | FreexFox/project-arcoiris | ✓ск |
| 86 | yunmin311/nikon-np3-recipes | рецепты (дубль np3-lab) — мимо |
| 87 | janerikl/photonloom | tether — мимо |
| 88 | 18818474455/camera-connect-sdk | закрытый mobile SDK — мимо |
| 89 | steemandavid/D3000-rocket-photography | ESP32-кулибины — мимо |
| 90 | n3therlands/n3therlands.github.io | витрина — мимо (машина скачана отдельно) |
| 91 | n3therlands/z7-qemu | ✓ск |
| 92 | nikon1313/nikon1313.github.io | VS Code-тема — мимо |
| 93 | erik-sutton95/OpenZCine (★69) | мобильный клиент Z cinema — не скачан: API поверх штатного SDK, для прошивочных работ не нужен |
| 94 | 20Luisma/Nikoncoach | мимо |
| 95 | WonderLantern/z8-qemu | ✓ск |
| 96 | errchka/os_labs_Nikonova | лабы — мимо |
| 97 | GiacomoCunardi2005/AkeruOS | COOLPIX ARC700 — другая архитектура — мимо |
| 98 | new-Beginner/z62-qemu | ✓ск |
| 99 | waiw18/video-to-camera-mov | ✓ск |
| 100 | angli339/NikonTiCtrl | микроскопы — мимо |

Скачано из выборки: **26**. Плюс по ссылкам из выборки (вне топ-100): `WonderLantern_z9-qemu`,
`WonderLantern_Fenestra` — обе базы упоминаются в README скачанных как первоисточники.
Итого в [`mv10/sources/`](../sources-mirror-index.ru.md) теперь 63 репо; `git clone --depth 1`, без бинарей и прошивок.

## 9. Лицензии и границы

- `RdWing_z63patch` — **AGPL-3.0**: только читать/сравнивать подходы; не переносить код в наши
  артефакты без раскрытия исходников.
- `JKWTCN_z7ii-extensions`, `Findefor_Z6ModKit`, `new-Beginner_z62-qemu`, `xtd1145_z6ii-fw-lab`,
  `xiaoqingfeng0526_z62-qemu-lab`, `n3therlands_z7-qemu`, `LuoStickmin_*` — MIT/GPL-2+ в основном:
  смотреть LICENSE в каждом.
- Fenestra: авторы прямо предупреждают — **не прошивать текущие версии и непроверенные форки**
  (риск кирпича). Берём архитектурные идеи, не бинари.
- Ничего из скачанного не содержит прошивок Nikon или ключей расшифровки (авторы отделяют
  «bring your own firmware»); наша политика не меняется.
