# A2 — ОТЧЁТ: экосистема Sony и кросс-вендорная переносимость для проекта Nikon Z50

[English version](a2-sony-REPORT.md)

> Архивный документ. Первоисточник: [`Z:\proshivka\isledovania\2026-12-03-github-round\a2-sony`](../../../workspace-archive/isledovania/2026-12-03-github-round/a2-sony/REPORT-RU.md), 2026-12-03.

Дата: 2026-12-03. Под-исследование A2 серии сканов GitHub от 2026-12-03. Промежуточные заметки: INTERIM-RU.md.
Охват: GitHub-экосистема взломов/модов Sony (кроме org ArcaneLantern — её разбирает под-исследование A1), Sigma, Fujifilm; проверка тезиса о родстве SoC; переносимость на Z50 (EXPEED 6 = Socionext Milbeaut M-10V).

---

## 1. ГЛАВНОЕ КРАТКО

1. **Исходный тезис о родстве процессоров ПОДТВЕРЖДЁН на уровне исходного кода.** Sony платила Fujitsu/Socionext за платформенный код и чипы: (а) в 2009 Sony ставила **Milbeaut MB8AC102 «Gaia»** (2×ARM926EJ) в camcorder'ы DCR-SR67/SX60 — это прямые родственники нашего MB8AC031/M-10V; (б) в GPL-ядре ZV-E10 (`sony-zve10-gpl-2.02`, уже скачан в подборку) платформенный код `mach-cxd900x0` несёт копирайты **«FUJITSU SEMICONDUCTOR LIMITED 2011-2012 / SOCIONEXT INC. 2015»**, рядом `mach-ne1`/`setup-naviengine` (NaviEngine = прародитель Milbeaut); (в) power/boot MCU «Darwin» в Sony alpha = **Fujitsu MB9AF004BGL** (Cortex-M3, FM3-семейство); (г) вся линейка Sony = Linux + µITRON RTOS на ARM — та же «двухмировая» схема, что у Pentax K-3 III (Linux + T-Kernel) и у нашего Z50.
2. **НО бинарно современные Sony не совместимы с Z50:** BIONZ XR (CXD90057 «Mira», a7S III/FX3/ZV-E1/a7 IV) = 4×Cortex-A35, **ARM64**, Linux 4.9 (ядро GPL от DavidBuchanan314), eMMC AES-XTS; Z50 = 2×Cortex-A7, ARMv7 32-bit. Ближе всего к Z50 — поколение **CXD90045 «Astra»** (a6400/ZV-E10/a7 III: ARMv7, 32-bit Linux) — его механики переносимы концептуально 1:1.
3. **Открыт «Манхэттенский проект» Sony-сцены: кастомные прошивки с пересборкой и переподписью** (Erlla/sony-a7m4-custom-firmware 325★; Hearts-Ace/sony-a7r5-custom-firmware 116★) и **RAM-only open gate** (opengate-studio 22★, a6700-open-suite, Sony-Open-Gate-Lab, forks ArcaneLantern/Mehanna98). Плюс RE-заметки DavidBuchanan314 (BootROM, AES-XTS ключи eMMC, **нет проверки подписей**).
4. **Для Z50 самые переносимые трюки:** (а) open gate как «пара таблиц» = окно readout сенсора + конфиг энкодера (Sony-Open-Gate-Lab статически картографировал именно эти таблицы 3840×2560 у a6700); (б) **битрейт-таблица не связана с меню** — leogenot/A7 IV: меню пишет «100M», реальных ~300 Mbps (5.7K 3:2) — у Z50 аналогично патчить таблицы битрейта, а не подписи в меню; (в) **GOP-реструктуризация** (5.7K = только I/P-кадры); (г) нативные 3:2 MP4-заголовки + сохранение трека гироскопа (rtmd) для Gyroflow; (д) дисциплина бэкапа eMMC (двойное чтение + офлайн-верификация, WBI-секторы) перед любым патчем; (е) recovery через BootROM/UART fastboot (у нас уже есть SAPP — мы в этой дисциплине дальше всех).
5. «Sony painter» как отдельный проект НЕ найден (вероятно, имелось в виду что-то из PPLUT/LUT-сцены: snowfoxyz/sony-a7m4-pplut-research, Itinerary200/a7m4-lut, sony-a7r3-research/a7r3-creative-look-lut).

---

## 2. КАРТА SoC SONY (сводка OpenMemories-Docs hardware.rst + наши находки)

| Чип | Ядра | Кодовое имя | Год | Камеры | Маркетинг |
|---|---|---|---|---|---|
| CXD4105 | 2× ARM926EJ | Arex | 2006 | DSC-G1, HDR-SR1 | BIONZ |
| CXD4108 | 2× ARM926EJ | Prius | 2007 | DSC-T100 | BIONZ |
| **MB8AC102** | 2× ARM926EJ | **Gaia** | 2009 | DCR-SR67/SX60 camcorder'ы | — (это **Milbeaut**!) |
| CXD4115 | 2× ARM11 MPCore | Ortus/Elvis | 2009 | DSC-T90, HX5, **NEX-3**, SLT-A33 | BIONZ |
| CXD4120 | 3× ARM11 MPCore | Baccarat | 2009 | HDR-AX2000 | BIONZ |
| CXD4132 | 3× ARM11 MPCore | Opal/Avip | 2011 | TX100, RX100, **NEX-6**, NEX-7 | BIONZ |
| **CXD90014** | 4× Cortex-A5 | Musashi | 2013 | **a7, a6000, RX100M3, a7 II, a6500** | BIONZ X |
| **CXD90045** | 4× Cortex-A5 (ARMv7) | **Astra** | 2017 | **a9, a7 III, a6400, ZV-E10, a6600, RX100M6** | BIONZ X |
| **CXD90057** | 4× Cortex-A35 (ARM64) | **Mira** | 2020 | a7S III, FX3, ZV-E1 и далее | **BIONZ XR** |

- DRAM/NAND запаяны PoP на SoC. AV-конвейер живёт в µITRON RTOS на тех же ARM-ядрах; у a6000-поколения есть отдельный **DFE CXD90027GF** («CAMERA SIGNAL PROCESS»), который **владеет readout сенсора** (фаза-AF, дефекты, тайминги, DFELINK), и отдельный кодек-чип **CXD4236 «Beaune»** (MIPS, eSOL) — 4K есть только там, где он припаян (отсюда «почему a6000 не умеет 4K», RafalB82).
- A7 IV (ILCE-7M4): ядро Linux **4.9.337, arm64**, платформа `drivers/udif/mach-cxd900xx`; RAM с адреса 0x400000000; BootROM 0xffff0000 (таблица скремблирования ключей 0xffffb800); SPACC-криптодвижок; eMMC **AES-XTS**, **подписей НЕТ** (Buchanan). У a6400-поколения тоже нет проверки подписи ядра (bionz-x-research E0643).

### Соответствие с нашим Z50
| Свойство | Z50 (M-10V / SC2000A-семейство) | Sony CXD90045 «Astra» | Sony CXD90057 «Mira» (BIONZ XR) |
|---|---|---|---|
| Ядра | 2× Cortex-A7 (ARMv7 32-bit) | 4× Cortex-A5 (ARMv7 32-bit) | 4× Cortex-A35 (ARMv8 64-bit) |
| ОС | Linux (наш r48 через SAPP) + RTOS Nikon | Linux 3.0.27 + µITRON | Linux 4.9 + RTOS |
| Сервис-канал | USB-консоль/SAPP | Senser/**Jiritsu** USB | Jiritsu (инвертированные backup-команды на новых корпусах!) |
| Подписи | прошивка Nikon (ключи — WonderLantern/nikon-fw-key-tool) | CRC32-манифесты, без подписей (a6000-ген); a6400 — нет проверки ядра | AES-XTS без подписей |
| Родство | тот же Socionext-линьяж, что у платформенного кода Sony | производная Fujitsu/Socionext BSP | тот же вендор, новое поколение |

---

## 3. ТАБЛИЦА ПРОЕКТОВ SONY

### 3.1 Кастомные прошивки с полной пересборкой (высший уровень зрелости)
| Проект | Камера / fw | Что реализовано | Метод |
|---|---|---|---|
| **Erlla/sony-a7m4-custom-firmware** (325★, GPLv3) | A7 IV (ILCE-7M4) fw **6.02** | Кастомные фильтры/creative looks (JSON/BIN, банк с ΔE00-метриками), свои звуки затвора (WAV), LUT-библиотека, AI-Agent-инструкции по установке | Пересборка официального пакета с **переподписью**, установка **штатным апдейтером с SD**; рядом fastboot-инструменты и **RP2040-Zero boot-мост** для отката/ремонта |
| **leogenot/sony-a7m4-custom-firmware-open-gate** (19★) | то же | **Open gate 4K 3:2 (3840×2560) и 5.7K 3:2 (5760×3840) пунктом меню** (MENU > Shooting > Media > Open Gate); 5.7K ≈ **300 Mbps** при «100M» в меню; **GOP только I/P**; проигрывание 4K 3:2 в камере есть, 5.7K нет | Форк Erlla: правки таблиц видеорежимов + меню-пламбинг в пересобранной прошивке |
| **Hearts-Ace/sony-a7r5-custom-firmware** (116★) | A7R V (ILCE-7RM5) fw 4.00 → сборка **4.76** | FL2/FL3, фильтры, звуки, Fn, **пропорции/кропы**, **real-time waveform V2 через ASP2-мост с хот-свитчем из нативного меню**, APS-C S; починены конкурентные_race 3D LUT-банков и мигание при записи | **Адаптация чужой кастом-прошивки (Erlla A7M4) на другой корпус** — методика портирования между боди; пересборка 4 компонентов/4 разделов; подписи+CRC+RO-FS+расшифровка проверены; шести-слотовый readback-инструмент |

### 3.2 RAM-only open gate сцена (без записи во флеш)
| Проект | Камеры | Что реализовано | Метод |
|---|---|---|---|
| **jeromykovatana/opengate-studio** (22★, GPL-3.0) | FX3 7.02, a7S III 5.01, ZV-E1 2.02 (+a7C/ZV-E10 exp) | **3840×2560 3:2** при 23.98/25/29.97p; нативные 3:2 MP4-заголовки + **rtmd-гироскоп** для Gyroflow; эксп. пакеты HDMI/битрейт/All-Intra; preflight-привязка к хэшам fw | **Volatile RAM only** через `/tmp/jiritsu/` (камера = Linux!); батарея 10 c = сток; 50/60/120p под 3:2 = превышение readout-потолка IMX510 → краш |
| **matheusbgodoi/sony-a6700-open-suite** (5★, GPL-3.0) | a6700 fw 2.00 | Open Gate 3:2 10-bit 4:2:2 XAVC HS/S/S-I + телеметрия IBIS (18.76 ms Gyroflow); Anti-Dust шторка; Cine EI; film sims; HUD; 4-слойный read-only бэкап NAND/NVRAM | Zero-flash: volatile Linux **MAP_PRIVATE COW RAM** / RAM сопроцессора; единый WinUSB-стек; каталогизация «опасных» инструментов (writer.elf, pilot_ap_flash.so, cpdelta.so) |
| **RebornTGW/Sony-Open-Gate-Lab** (6★) | a6700 fw 2.00 | **Статическая карта «сенсорных + энкодерных таблиц» 3840×2560**; 61 вендорный PTP-опкод 0x92xx; multi-exposure; **отрицательный результат**: на fw 2.00 все три пути записи закрыты (CAMSETxx.DAT, PTP 0xD211 игнор, StartSenser→STALL) | Read-only PTP/SDIO-зонд + RAM-research; документация «что не работает» — экономит время всем |
| soralis0912/sony-a7cii-open-gate-test (2★) | A7C II fw 2.01 | WIP-кит (формат дизайна, офлайн-чекер, пробы fw) | — (автор совпадает с автором soralis0912_MB8AC031-CFW) |
| Mehanna98/Project-Wildcard-a6700 | a6700 | RAM-only open gate fork (упомянут a6700-open-suite) | — |
| eddysangalli/a7s-ii-OpenGate-Tests | a7S II fw 3.01 | Неудача/неопределённость — старое поколение BIONZ X | офлайн-RE |
| (смежное) lostfoundead/arcane-lantern-bridge, xanderlzy/fx30-open-gate-mac | — | Mac-обёртки над китами ArcaneLantern | вне охвата этого обзора (см. под-исследование A1) |

### 3.3 RE/рескью/эмуляция
| Проект | Цель | Что сделано |
|---|---|---|
| **DavidBuchanan314/ILCE-7M4-RE** (112★) | A7 IV | Секретный **serial boot mode BootROM** (биты в RX аксессуарного разъёма после ресета); bare-metal **fastboot payload** (RP2040) для дамп/записи eMMC; **AES-XTS без подписей, все ключи опубликованы**; memory map (serials 0xf1000000+, SPACC, eSRAM, BootROM) |
| **DavidBuchanan314/Sony-ILCE-7M4-Linux** | A7 IV | **GPL-ядро BIONZ XR** (4.9.337 arm64) + `elpspacc` — образец драйверной базы для сравнения с M-10V |
| ivica00/bionz-x-research (185★; в подборке источников есть и форк, и оригинал) | a6400 2.00, 13 корпусов | QEMU+Unicorn-платформа; **Mod Loader v2** (7-я вкладка «Mods» в нативном меню, SMOD-формат); моды: MenuTouchFull (тач на всё меню), **Arrivederci** (ARRI LogC3 tone curve в EC record 31 + матрица), **opengate_5400_test**, **rcraw_enable_test** (raw over USB), usb_streaming_test; ZV-E10 — прямая RAM-инъекция в `im.elf` через Senser-терминал |
| cokeenet/zve10-qemu (в подборке источников) | ZV-E10 (CXD90045) | BootROM UART→fastboot→eMMC r/w (спасён реальный кирпич однобайтовой правкой ld.so.preload); QEMU со стоковой fw; порт меню ZV-1M2 «ASTRA» Gen5 → ZV-E10 Gen4 |
| dino2048/zv-e10-toolkit + ZV-E10-5GHz-WiFi-Unlock (в подборке источников) | ZV-E10 2.02/2.03 | **Разблок 5 ГГц Wi-Fi = 1 байт в `CautionConfig.so` (0xD778E4: 20→1B) + 3 Backup-свойства**; тулкит: сервис-терминал, дамп eMMC/BootROM, fastboot-рескью |
| XiaoQAQ10086/ZV-E10-Firmware-Research (в подборке источников) | ZV-E10 | Gate-protected инсталлятор (state machine, двойной бэкап, WBI-инвалидация); тест звука затвора (отрицательный: звуки не из `avsystemsound`) |
| jaluma/zv-e10ii-language-unlock (в подборке источников) | ZV-E10 II | **BACKUP_WRITE vs BACKUP_PDT_WRITE инвертированы** относительно a7 IV; снятие per-property protection-бита (attr&~1); 1/35→19/35 языков |
| nolan2628/Sony-ZVE-10-Camtool + ZVE10-Astra-Public (в подборке источников) | ZV-E10 | cam.py 40+ подкоманд; Jiritsu-транспорт (auth+packets); payload-билдеры; портирование **меню UI Gen5 ASTRA → Gen4** с QEMU-цепочкой |
| qn06142/zv-e10-re (в подборке источников) | ZV-E10 | Цель: **нативный Bayer RAW по USB**; VGA color bars через кастомный USB-транспорт; форк Sony-PMCA-RE |
| Jimmy6Smiles_--_Sony-Alpha-Research (в подборке источников) | **α1 II (ILCE-1M2) fw 4.00** | Цепочка нативного кода: MSC → сервисная аутентификация → **Jiritsu fixed-slot library exec** → ld.so.preload персистентность → SD-расширения → нативное меню |
| PrintStructor/sony-cxd90014-swd-recovery | a7R II (CXD90014) | Неразрушающий **SWD** debug/восстановление boot-loop |
| BI2QFA/a6300_updater_emu | a6300 (CXD90014) | Апдейтер-прошивка камеры в QEMU на Windows |
| knowXD/nex7-firmware-research | NEX-7 (CXD4132) | RE-заметки старого поколения |
| Lost-week-1025/CXD90057-CST | CXD90057 (BIONZ XR) | Анализ контейнера/шифрования/целостности fw + офлайн-верификатор |
| Rem021/sony-fx3-fx6-lab; chocotan/fx30-qemu; chocotan/a7m4-qemu; 16480000/sony-a7iv-qemu; OlliV/fx30_fw; Lincan19540/fx30-firmware-research; t2r05/fx30-senser-map | FX30/FX3/FX6/a7 IV | QEMU-рантаймы; **карта Senser/Jiritsu команд + appFw product-flag патчи** (t2r05); сервис-цепочка с кодом (Lincan19540) |
| 1219864497a-tech/A7R3A-Expanded-Menu-P5 | a7R IIIA | **Memory-injection: +7-я категория меню, 6 функций, без записи во флеш** |
| Kagander/a6000-Mods | a6000 3.21 | Онкамерный инсталлятор «Mods»-меню: ISP Looks (LogC3, S-Log2, ЧБ, Classic Chrome), RAM-only |
| sony-a7r3-research/a7r3-creative-look-lut | a7R III 3.10 | CamCore **405-точечный 8-банковый 3D LUT** кодек; ARW-инспектор |
| Itinerary200/a7m4-lut | A7 IV | .cube → camera-look v2 JSON, 9 LOG-кривых, ΔE00 медиана 1.51 |
| snowfoxyz/sony-a7m4-pplut-research; chengong-art/a7m4-lut-log-shooting | A7 IV 6.02 | PPLUT/Log Shooting поведенческие заметки |
| 3376135811-prog/A7R3-BionzX-cRAW-Research | a7R III | Аудит 10-bit + исследование **2.6K 12-bit внутреннего cRAW** — анализ readout/пропускной способности (прямо наша тема потолков) |
| stoutput/xperia-camera-mod | Xperia (телефоны) | LSPosed-модуль EXCAL→BIONZ XR pipeline — не переносимо, но полезно как карта обработки |

Детальный разбор репозиториев ZV-E10 (12 скачанных клонов) и регистрового совпадения USB-блока DWC3 поколения CXD90045 с Z50 бит-в-бит — в архивном досье [../research/sony-zve10-usb-repos.ru.md](../research/sony-zve10-usb-repos.ru.md) (первоисточник 2026-11-22, раньше этой серии).

### 3.4 ma1co-экосистема PMCA/OpenMemories (поколение CXD90014/CXD90045, база знаний)
| Проект | Суть | Статус |
|---|---|---|
| ma1co/OpenMemories-Docs | **hardware.rst — каноническая таблица SoC** (воспроизведена выше), µITRON, SA DSP, MCP/PoP упаковка | база, на момент скана НЕ скачана |
| ma1co/Sony-PMCA-RE | USB-протокол сервис/приложений PMCA: backup-свойства, дамп fw, установка приложений | база (jaluma/qn06142 форкают) |
| ma1co/OpenMemories-Tweak | Разблок скрытых настроек как PMCA-приложение | база |
| ma1co/OpenMemories-Platform | Распаковка образов fw Sony | база |
| masterflai/pmca-re-reloaded | Rust-порт PMCA-RE | активный форк |
| Peetz0r/a7hacks | a7 II fw hacks (старое) | малоактивный |

---

## 4. SIGMA И FUJIFILM (Milbeaut/RTOS-соседи)

| Проект | Камера | Что сделано | Новизна для нас |
|---|---|---|---|
| **gueipul/sigma-fp-l-opengate-cinemod** («TIPSYTIGER FPL CineMod») | Sigma fp L fw 3.02 | **Open gate + произвольные пропорции 1:1/4:3/6:5 + 48/50p + корректный аспект дисплея** | НОВЫЙ: open gate на Milbeaut-камере (Sigma = Milbeaut TruePhoto), прямая методологическая параллель с Z50 |
| jhihhe/Jhih-FilmLab | Sigma fp fw 5.02 | 82 цвет-рецепта/73 набора параметров через fpSup | цвет-моды на Milbeaut |
| (уже скачано в подборку) lachgil/sigma-fp-lab; wjhrdy/fpl-modkit (Screen Flip); charlatanshost/fp-codec-lab; uben001 fp-моды | Sigma fp L | — | — |
| **fujihack/fujihack** (483★, GPLv3) | Fujifilm X-серия (X100T и др.) | **Фирмваре-патчи: read/write/exec по USB; заголовки RTOS API; POSIX/Graphics/IO-слои поверх RTOS; мод лимита записи видео; ремаппинг кнопок; fdoom** | на момент скана не скачан; Fujifilm = RTOS (не Linux) — техники RTOS-хуков пригодятся для RTOS-мира Nikon; у старых FinePix внутри Milbeaut MB86xxx |
| xChipics2/Open-Liveview | все бренды (USB-host) | Magic-Lantern-style инструменты БЕЗ прошивок: зебры, интервалометр, фокус-стекинг, web-cam | опционально: референс фич для нашего Linux-бута |

Fujifilm новых open-gate/битрейт-репо не обнаружено (поиски «fujifilm firmware hack/mod», «x-trans firmware hack» пусты; сцена сосредоточена в fujihack).

---

## 5. ЧТО ПЕРЕНОСИМО НА NIKON Z50 (конкретно)

### 5.1 Прямо сейчас, концептуально 1:1
1. **Open gate = пара таблиц (окно readout сенсора + конфиг энкодера) + меню-пламбинг.** RebornTGW статически картографировал именно эти таблицы у a6700; leogenot включил их пунктом меню в пересобранной прошивке. У Z50 наш потолок 3840×2560@23.976/25p — тот же класс задачи; паттерн Sony: менять таблицы, а не лезть в меню-ресурсы; **ограничение по частотам кадров — реальное (readout-потолок сенсора)**: у Sony 50p+ под 3:2 крашит камеру, у Z50 аналогично не пытаться 30p+ под 3840×2560 без аудита readout.
2. **Битрейт: таблицы отделены от подписей меню.** A7 IV: «100M» реально пишет ~300 Mbps (5.7K). Для Z50 (у нас H.264, ~1.3M MB/s бюджет): искать таблицу битрейта в Nikon fw по форме «массив значений на режим записи» (analog `BM3`/record-mode tables) и править значения, не трогая строки меню. GOP-реструктуризация (I/P-only у 5.7K) — второй рычаг качества при том же битрейте: уменьшить длину GOP/убрать B-кадры для снижения нагрузки.
3. **Контейнер/метаданные:** Sony хранит родной 3:2 MP4-заголовок и трек rtmd-гироскопа для Gyroflow. Для Z50: при нестандартных режимах сохранять родные заголовки Nikon MOV (наши утилиты waiw18_video-to-camera-mov, sputier_raw-net уже работают с контейнером) и считать, что **плеер камеры может не проигрывать сверхрежимы** (у Sony 5.7K не играет — это норма, не баг).
4. **Дисциплина бэкапов перед патчем:** Sony-стандарт = 4-слойный read-only бэкап NAND/NVRAM (a6700-suite), двойное чтение eMMC + офлайн-верификация (dino2048), **WBI-секторы целостности** (запись без инвалидации WBI1 = кирпич на ZV-E10). Для Z50: найти аналог WBI в Nikon-упаковке (наши SAPP-загрузчик и fw-key-tool — отправная точка), патчить только после полного дампа.
5. **Рескью-цепочка:** BootROM serial injection → fastboot payload → eMMC r/w (Buchanan A7 IV; cokeenet/dino2048 ZV-E10). У Z50 уже есть SAPP + USB-консоль — мы в этой дисциплине **впереди Sony-сцены**; полезно перенять однобайтовые ремонты (BPB-скан каталога ld.so.preload) и watchdog-протокол ( disarm через WDT_SET_STOP).

### 5.2 Переносимо как инженерные подходы (не байт-в-байт)
6. **Пересборка прошивки с переподписью** (Erlla/Hearts-Ace): если для Nikon удастся восстановить ключи подписи (wonder-lantern_nikon-fw-key-tool уже скачан в подборку), открывается путь «кастом-прошивка штатным апдейтером с SD» — у Sony это работает даже на новых BIONZ XR, потому что **подписи проверяются, но ключи не ротируются**. До тех пор наш путь — SAPP-загрузчик Linux (эквивалент Sony-овского BootROM-fastboot маршрута, только без риска).
7. **RAM-only моды:** Sony-паттерн `/tmp/jiritsu/` + COW (MAP_PRIVATE) — у Z50 после SAPP-загрузки мы просто живём в своём Linux: наш аналог ещё безопаснее (нет вообще чужого процесса).
8. **Продукт-флаги appFw:** t2r05/fx30-senser-map патчит «product-flag» равной длины в appFw — тот же приём, что наши патчи таблиц видеорежимов: **равно-длинные правки бинарных таблиц вместо структурных**.
9. **Фичи-референсы для нашего Linux:** тач-меню (MenuTouchFull), 5 ГГц Wi-Fi unlock (однобайтный флаг в конфиг-либе + backup-свойства — у Nikon Z50 Wi-Fi модуль свой, но идеология «скрытая нативная опция = флаг в конфиге» универсальна), цвет-профили/LUT-банки (CamCore 405-точечный 3D LUT), интервалометр/фокус-стекинг (Open-Liveview).
10. **Чего НЕ переносить:** PTP/SDIO-вендорные опкоды (у нас прямой Linux — не нужен), PMCA-приложения (мертвый магазин Sony), ARM64-артефакты BIONZ XR.

### 5.3 Ответ на «open gate и качество видео у Sony»
- Механика open gate Sony: сенсор физически читает 3:2 строки (IMX510), сток вертикально режет до 16:9 **перед энкодером**; хак = восстановить полную высоту в таблицах + поправить контейнер. Ограничитель = **пропускная способность readout сенсора** (50p под 3:2 = краш) и **бюджет энкодера** (битрейт-таблица; у 5.7K потребовалось ~300 Mbps и переход на I/P).
- Для Z50: наш потолок 3840×2560@23.976/25p совпадает с классом «4K 3:2» Sony. Следующие шаги по Sony-рецептам: (а) таблица битрейта → поднять выше стока при неизменном меню; (б) сократить GOP; (в) проверить, читает ли сенсор Z50 полные 3:2 при уже работающих 3840×2560 — да (у нас уже open gate 3:2 потолок), значит свободный ресурс энкодера = рычаг битрейта, а не разрешения; (г) повышать fps сверх 25p не пытаться без аудита readout-потолка IMX-сенсора Z50.

---

## 6. СПИСОК НА СКАЧИВАНИЕ (точные URL, папка `<author>_<repo>` / `<author>_--_<repo>` при дефисах)

### Приоритет A (ядро Sony-сцены)
| URL | Папка | Причина |
|---|---|---|
| https://github.com/Erlla/sony-a7m4-custom-firmware | `Erlla_--_sony-a7m4-custom-firmware` | Эталон кастом-прошивки с пересборкой/переподписью, SD-установкой, фильтрами/звуками; методология для Z50-прошивки |
| https://github.com/Hearts-Ace/sony-a7r5-custom-firmware | `Hearts-Ace_--_sony-a7r5-custom-firmware` | Порт кастом-fw на ДРУГОЙ корпус (A7M4→A7RM5): готовая методика адаптации = наш сценарий «перенести режимы между Nikon» |
| https://github.com/DavidBuchanan314/ILCE-7M4-RE | `DavidBuchanan314_--_ILCE-7M4-RE` | BootROM serial, fastboot payload, AES-XTS ключи eMMC, memory map BIONZ XR |
| https://github.com/DavidBuchanan314/Sony-ILCE-7M4-Linux | `DavidBuchanan314_--_Sony-ILCE-7M4-Linux` | GPL-ядро BIONZ XR (arm64 4.9, udif) — сравнение драйверной базы с M-10V |
| https://github.com/jeromykovatana/opengate-studio | `jeromykovatana_opengate-studio` | RAM-only open gate FX3/a7S III/ZV-E1: readout-потолки, 3:2 MP4-заголовки, rtmd-гироскоп, preflight-привязка к хэшам fw |
| https://github.com/leogenot/sony-a7m4-custom-firmware-open-gate | `leogenot_--_sony-a7m4-custom-firmware-open-gate` | Open gate в пересобранной fw: 4K/5.7K 3:2, ~300 Mbps при «100M», I/P-only GOP, ограничения playback |
| https://github.com/matheusbgodoi/sony-a6700-open-suite | `matheusbgodoi_--_sony-a6700-open-suite` | Инженерный справочник BIONZ XR a6700, COW-RAM механики, 4-слойный бэкап |
| https://github.com/RebornTGW/Sony-Open-Gate-Lab | `RebornTGW_--_Sony-Open-Gate-Lab` | Статическая карта sensor+encoder таблиц 3840×2560 (a6700) + задокументированные тупики |
| https://github.com/ma1co/OpenMemories-Docs | `ma1co_OpenMemories-Docs` | Каноническая таблица SoC Sony (hardware.rst), µITRON/SA DSP — база знаний, на момент скана отсутствовала в подборке |
| https://github.com/ma1co/Sony-PMCA-RE | `ma1co_Sony-PMCA-RE` | База USB-протокола backup/Jiritsu; на нём стоят все форки ZV-E10 |
| https://github.com/masterflai/pmca-re-reloaded | `masterflai_pmca-re-reloaded` | Активный Rust-форк PMCA-RE |

### Приоритет B (механики и доказательства)
| URL | Папка | Причина |
|---|---|---|
| https://github.com/t2r05/fx30-senser-map | `t2r05_fx30-senser-map` | Карта Senser/Jiritsu команд + appFw product-flag патчи равной длины (прямой аналог наших патчей таблиц) |
| https://github.com/Lincan19540/fx30-firmware-research | `Lincan19540_--_fx30-firmware-research` | Полная сервис-цепочка с исполняемым кодом (FX30) |
| https://github.com/Lost-week-1025/CXD90057-CST | `Lost-week-1025_CXD90057-CST` | Контейнер/шифрование/целостность fw BIONZ XR + офлайн-верификатор |
| https://github.com/PrintStructor/sony-cxd90014-swd-recovery | `PrintStructor_--_sony-cxd90014-swd-recovery` | SWD-рескью CXD90014 (запасной канал восстановления) |
| https://github.com/knowXD/nex7-firmware-research | `knowXD_--_nex7-firmware-research` | Старое поколение CXD4132 — генеалогия SoC |
| https://github.com/Kagander/a6000-Mods | `Kagander_a6000-Mods` | Онкамерный установщик модов-меню на родственном ARMv7-корпусе |
| https://github.com/1219864497a-tech/A7R3A-Expanded-Menu-P5 | `1219864497a-tech_A7R3A-Expanded-Menu-P5` | Memory-injection кастомной категории меню |
| https://github.com/3376135811-prog/A7R3-BionzX-cRAW-Research | `3376135811-prog_A7R3-BionzX-cRAW-Research` | Аудит readout/пропускной способности, 12-bit cRAW 2.6K — параллель нашей задаче потолков |
| https://github.com/Itinerary200/a7m4-lut | `Itinerary200_a7m4-lut` | cube→camera-look v2 JSON конвертер (формат LUT-банков) |
| https://github.com/soralis0912/sony-a7cii-open-gate-test | `soralis0912_--_sony-a7cii-open-gate-test` | Автор MB8AC031-CFW работает и по Sony A7C II open gate — связка проектов |

### Приоритет C (Sigma/Fujifilm — Milbeaut/RTOS соседи)
| URL | Папка | Причина |
|---|---|---|
| https://github.com/gueipul/sigma-fp-l-opengate-cinemod | `gueipul_--_sigma-fp-l-opengate-cinemod` | Open gate 1:1/4:3/6:5 + 48/50p на Milbeaut-камере Sigma fp L 3.02 |
| https://github.com/jhihhe/Jhih-FilmLab | `jhihhe_Jhih-FilmLab` | Цвет-рецепты fpSup на Milbeaut |
| https://github.com/fujihack/fujihack | `fujihack_fujihack` | 483★: RTOS API хуки, USB r/w/exec, мод лимита записи — техники для RTOS-мира Nikon |

### Опционально (низкий приоритет)
| URL | Папка | Причина |
|---|---|---|
| https://github.com/ma1co/OpenMemories-Tweak | `ma1co_OpenMemories-Tweak` | Классика разблоков настроек |
| https://github.com/ma1co/OpenMemories-Platform | `ma1co_OpenMemories-Platform` | Распаковщик fw Sony |
| https://github.com/chocotan/fx30-qemu | `chocotan_fx30-qemu` | QEMU FX30 (автор chocotan — его ZV-E10 QEMU-проект тоже в подборке) |
| https://github.com/chocotan/a7m4-qemu | `chocotan_a7m4-qemu` | QEMU A7 IV с обходом setup |
| https://github.com/16480000/sony-a7iv-qemu | `16480000_sony-a7iv-qemu` | QEMU A7 IV, альтернативный |
| https://github.com/Rem021/sony-fx3-fx6-lab | `Rem021_sony-fx3-fx6-lab` | QEMU FX3/FX6 + браузерные инструменты меню |
| https://github.com/OlliV/fx30_fw | `OlliV_fx30_fw` | RE fw FX30 |
| https://github.com/Mehanna98/Project-Wildcard-a6700 | `Mehanna98_Project-Wildcard-a6700` | RAM-only open gate fork a6700 |
| https://github.com/eddysangalli/a7s-ii-OpenGate-Tests | `eddysangalli_a7s-ii-OpenGate-Tests` | Отрицательный результат на старом BIONZ X — экономит время |
| https://github.com/BI2QFA/a6300_updater_emu | `BI2QFA_a6300_updater_emu` | CXD90014 апдейтер в QEMU |
| https://github.com/snowfoxyz/sony-a7m4-pplut-research | `snowfoxyz_--_sony-a7m4-pplut-research` | PPLUT/Log Shooting заметки |
| https://github.com/xChipics2/Open-Liveview | `xChipics2_Open-Liveview` | Кросс-бренд USB-host фичи (зебры/интервалометр) без прошивок |
| https://github.com/sony-a7r3-research/a7r3-creative-look-lut | `sony-a7r3-research_--_a7r3-creative-look-lut` | CamCore 405-точечный 3D LUT кодек |
| https://github.com/Peetz0r/a7hacks | `Peetz0r_a7hacks` | Историческое |

НЕ качать: stoutput/xperia-camera-mod (телефоны), xanderlzy/fx30-open-gate-mac и lostfoundead/arcane-lantern-bridge (обёртки ArcaneLantern — охват под-исследования A1), nathan-real/sony-a6000-open-gate (пусто), BaoGiaHeo/Fujifilm-Camera-Mode (пусто).

---

## 7. ОГОВОРКИ И ТОЧНОСТЬ
- Звёздности/даты — на момент поиска 2026-12-03.
- «Sony painter» — не найдено; ближайшие смыслы: PPLUT/LUT-инструменты (раздел 3.3).
- CXD90057 «Mira» = a7S III/FX3/ZV-E1; точный чип A7 IV/a1 II в открытых источниках не назван (контейнер CXD90057-CST и Buchanan указывают поколение udif/mach-cxd900xx — один класс с Mira).
- Про Sigma «TruePhoto = Milbeaut»: официального исчерпывающего подтверждения нет, но fp-сцена (fp-codec-lab, fpl-modkit, TIPSYTIGER) работает с Milbeaut-подобной архитектурой; в проекте это принято как рабочая гипотеза — новых противоречий не найдено.
- Проверка «у Sony есть Milbeaut» — подтверждена прямо: MB8AC102 «Gaia» в DCR-SR67 (2009) из таблицы OpenMemories-Docs.

---

## Первоисточники

- workspace: [`isledovania/2026-12-03-github-round/a2-sony/INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a2-sony/INTERIM-RU.md) (промежуточные заметки)
- workspace: [`isledovania/2026-12-03-github-round/a2-sony/REPORT-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a2-sony/REPORT-RU.md) (этот документ), 2026-12-03
