# GitHub-скан «nikon» (страницы 1–13 поиска) — дельта за 20.11.2026

[English version](GITHUB-NIKON-2026-11-20.md)

> Архивный документ. Первоисточник: Z:\proshivka\mv10\sources\GITHUB-NIKON-2026-11-20-RU.md, 2026-11-20.

Дата: 2026-11-20. Источник: `https://github.com/search?q=nikon&type=repositories&s=updated&o=desc&p=1 … p=13`
(топ-130). Метод: GitHub API `search/repositories?q=nikon&sort=updated&order=desc&per_page=50`, страницы 1–3
(150 уникальных ≥ 130). Сырой JSON и **полный инвентарь всех 150 позиций с вердиктами по каждой**:
`gh-search-2026-11-20/page-{1,2,3.json}`, `gh-search-2026-11-20/INVENTORY-2026-11-20.md`.
Предыдущий проход (топ-100, 2026-11-15): [GITHUB-NIKON-2026-11-15.ru.md](GITHUB-NIKON-2026-11-15.ru.md).

Итоги: **1898** репо всего по запросу; в топ-130 — **45 новых** с 15.11 и 85 прежних; камерных/релевантных — 55.
Склонировано новых из выборки — **18** (все <25 МБ), плюс **6 внепоисковых** по наводкам (см. §4).
Прежние клоны с новыми коммитами подтянуты `git pull --ff-only`. Всего в [`mv10/sources/`](../sources-mirror-index.ru.md) теперь **92 папки**.

---

## 1. Новые прошивочно-камерные репо (главное)

| Репо (склонировано) | Что это | Чем полезно нам (Z50/EXPEED 6/M10V) |
|---|---|---|
| `sedirk_nikon-z-astro-firmware` (GPL-3.0) | **Z6 C3.80 «Modified23» астро-прошивка**: обход «Star-Eater» (dark-frame clamping), подавление concentric rings в RAW (реконструкция места ISP-конвейера, где фронтенд кладёт gain-гребёнку), выдержки >30 с, interval-timer; `patches/*.json` по итерациям modified10–16, доказательная база в docs/ | Z6 = ближайший «прошиваемый» родственник на том же поколении EXPEED. Готовая методика: **где искать ISP-инъекции в RAW и как снимать лимит выдержки**; оформить аналогичное для Z50 (наши LUT/OGT-работы — тот же класс задач) |
| `noahengelking_nikon-d7500-firmware-notes` | D7500 (EXPEED 5): контейнер, **3 глобальные XOR-таблицы (одни и те же на 15 телах!)**, дайджест SHA1(body‖K8), репак 1.13 проходит все CRC+digest; `tools/m0_unicorn.py` — запуск модуля в Unicorn @0x10000000 | Кросс-проверка наших EG-раскладок и ключей; Unicorn-запуск модулей — тот же приём, что наши SAPP-харнессы. Конвергенция с LuoStickmin (K8-ключи 5 моделей) |
| `PIPA12344_NikonFirmwarePatch-04.18` | Форк NikonFirmwarePatch до 04.23: Log3G10/RWG, S-Log3/S-Gamut3 + **View Assist, подтверждённый на железе 2026-11-04**, карточный WAV-звук затвора | Самая свежая школа патчей Nikon: как добавляют Log-профили и «вшивают» файлы с карты. Раскрыл новые upstream'ы: `s3lemming/z9-firmware-patch`, `South-Bridge/z8-custom-shutter-sound` (склонированы, §4) |
| `PIPA12344_z8-card-wav`, `PIPA12344_z8-full-pool-shutter-sound` | Карточный WAV-звук затвора Z8: файл выбирается в CUS-меню, PCM-пул 1360 мс | Приём «свой звук/ресурс с SD в память камеры» — прямой аналог нашего LUT-загрузчика, но через патч прошивки |
| `A2Sumie_NijiN.converters` | Clean-room C17-прошивка электронного переходника Sony E→Nikon Z (HC32F460 Cortex-M4F), closed-loop протокол с баштаком Z | Редкий публичный разбор **протокола шины байонета Z** — пригодится для «всего железа» в Linux (управление объективом) |
| `LuoStickmin_nikon-d200-to-e3-evidence` | История контейнера: D200 (2008, H8S+FR, CRC-16/CCITT, 8-байтовый build-stamp) → EXPEED 4/5 | Дополняет карту форматов Nikon (наши EG/NOR-раскладки) |
| `LuoStickmin_D850-QEMU` | D850 (EXPEED 5) в QEMU 11.1: reset word 0x1037CBA8, init 0x1035CE30, LPAE-таблицы, flash 32 МиБ @0x10000000 | Методология «вспомогательного старта» в QEMU — зеркалит наши планы по M10V-эмулятору |
| `tokim25_nikon-z30-research` | Z30: framing-guide панорам + трекинг субъекта (offline scaffold) | Z30 = тот же EXPEED 6, что Z50: адреса/приёмы переносятся почти напрямую |

**Эмуляция/родня:** `YCX81_lut-to-np3` — оффлайн .cube→NP3 (Flexible Color) — замыкает LUT-цепочку с нашим
1dlut-z30. **RAW-кодеки:** `lukaj99_ticoraw` (Rust, bit-exact TicoRAW/JPEG XS NEF HE→DNG, CI-conformance) и
`A2Sumie_NijiN.WaveletRawDec` (C++20 wavelet, NEV/N-RAW + ARW6, NEON/AVX2) — эталонные clean-room декодеры,
если дойдём до HE-RAW/N-RAW видео. **Tethering/смежное (клонированы «щедро»):** `Thresher1861_NikonAIControl`
(Android-OTG пульт+monitor), `iant4093_TruongStream` (universal webcam), `Maiengelei_Nikon_USB_Export`,
`Maiengelei_Nikon_Pixel_Merge`, `sputier_raw-net` (.NET NEF-читалка), `gerard662_nikon-picture-control-matcher`
(Claude-скилл сборки NP3 через рендер NX Studio).

Полный список новых некамерных (23 шт.: цены, микроскопия, JS-мусор, riflescope-приложения) — с причинами
в `INVENTORY-2026-11-20.md` (документ не входит в репозиторий). Пустое, но перспективное:
`missingno7/nevtoraw` (экстрактор кадров NEV, 0 КБ — «сырок», следить).

## 2. Обновления ранее склонированных (коммиты 15–20.11)

| Репо | Что нового | Ценность |
|---|---|---|
| `JKWTCN_z7ii-extensions` (11-19, 5 релизов) | **subject tracking**, custom wide-AF presets, filtered playback, **нативный JPEG pre-capture** (буфер ДО спуска!), custom silent shutter sound | главный референс SD-плагинов — растёт быстро; сверять SDK с нашим NKA-API |
| `YCX81_fenestra-z8` (11-19) | архив v38–v62: **нативный MOV-playback в камере**, Log-меню, Live shutter fixes, RAW peer playback | «Magic Lantern для Nikon» зреет; их меню/модули — образец для VDLAB |
| `WonderLantern_wonder-lantern-z30` (11-18, PR36) | **gyro e-VR, 3D-tracking AF**, цвета AF-рамок, портретный UI (i-menu, вертикальная гистограмма, слайдеры) | Z30=наш EXPEED 6: патчи-адреса почти переносимы на Z50 |
| `WonderLantern_wonder-lantern-z5` (11-18) | релиз A39: timed Bulb + custom DISP; фикс burst-зависания | тот же класс «расширения меню/таймеров» |
| `LuoStickmin_Nikon-Expeed-4-and-5-firmware-tool` (11-16) | **K8-ключи D5600 C1.20** (5 моделей), `keys/d850_0131_k8.json`, авто-выбор K8 при repack | контейнерная криптография EXPEED — общая |
| `LuoStickmin_E4_HQ_VID` (11-17) | профили D4S/D5500/D5600/D810A; **D750 1.15 — camera-tested** | битовидео-патчи, проверенные на железе |
| `Pinksert_D300-emulator-analysis` (11-16) | трассировки frbox svc89–91 (uITRON-сервисы) | uITRON-родня нашего T-Kernel |
| `AleLosco_OpenEXPEED…D90` (11-18) | Ghidra-скрипты D90Record8Wait* (прогресс до ~55%) | методология Ghidra по EXPEED |
| `Findefor_Z6ModKit` (11-15 16:34, после нашего клона) | trace AVC-конфигурации и special-mode SPS, `analyze_video_path.py` | видеотракт Z6II — сравнить с нашим SPS-шаблонами |
| мелкие | `AchooLuv_NikonLink`, `MJ-best_np3-lab`, `PIPA12344_Fenestra-Z8-C311-source`, `WonderLantern_Fenestra` (README) | CI/docs |

Без изменений: `RdWing_z63patch`, `xtd1145_z6ii-fw-lab`, `terraseraph`, `xiaoqingfeng0526`, `LORDHanashiro`,
`n3therlands`, `new-Beginner`, `waiw18`, `abaeyens_qemu-expeed` и др. `XinmiaoZhao/NikonFirmwarePatch` кода
не менял, но ★432→489. `haotiandi1011-lgtm/1dlut-z30-filters`: pushed_at свежий, HEAD без изменений (пуш в
другую ветку).

## 3. Локальная жемчужина, всплывшая в этом проходе: wonder-lantern-z50-firmware (ha1vk)

В `sources/wonder-lantern-z50-firmware` (клон от 31.10, в отчёте 15.11 не фигурировал) — **готовая кастомная
прошивка ровно под нашу камеру**: Z50 (I) + C 2.60, модуль `eg1630_026000.bi` (SHA-256 `57e834fa…30fc1`,
31 404 090 Б). В патче (31 426 722 Б, +22,6 КБ): пункт «快门声音/Shutter sound» в SETUP-меню (WAV с карты,
PCM 8 кГц/16-бит/моно ≤1,08 с, конфиг `WL-SOUND.CFG` на SD), просмотр счётчика срабатываний затвора,
локализация. **Прошивается штатным меню SETUP → Firmware version** — т.е. контейнер Z50 C2.60
пересобирается и принимается камеру без подписи (только контрольные суммы). Для нас это: (1) подтверждение
канала доставки постоянных модов на нашей версии; (2) образец вживления меню+чтения с карты в EG1630;
(3) запасной путь вернуть камеру в строй поверх SAPP-оживления (прошить сток C2.60 той же дорогой).
Источник: https://github.com/ha1vk/wonder-lantern-z50-firmware

## 4. Внепоисковые доклоны 20.11 (по наводкам веб-разведки/инвентаря)

| Новая директория | Репо | Зачем |
|---|---|---|
| `WonderLantern_z30-qemu` | WonderLantern/z30-qemu | **QEMU-машина Z30 = тот же EXPEED 6, что Z50** (dual-core, MAIN @0x10020000, assisted emulation, ISP→LCD) — готовая база для нашего M10V-эмулятора |
| `WonderLantern_nikon-fw-key-tool` | WonderLantern/nikon-fw-key-tool | восстановление XOR-таблиц/перепаковка образов Z8/Z9 — школа контейнерной криптографии Nikon |
| `WonderLantern_wonder-lantern-z30` | уже был, обновлён | см. §2 |
| `hypoxic_GP2-linux-4.19.124` | hypoxic/GP2-linux-4.19.124 | **GPL-ядро Linux 4.19 для Milbeaut SC2000 (GoPro GP2)**: `mach-milbeaut` (platsmp + `milb_cpu_hotplug.c`), DTS/defconfig M10V, драйверы, которых нет в mainline: sdhci-milbeaut (m10v-sdhci-3.0/4.0), USB3-гаджет `f_usb30dr_fp_m10v` (dwc3), i2c-milbeaut, pinctrl, clk-milbeaut (реальный CCU/PLL!), reset/exsint/misctop, **IPCU** (`drivers/block/ipcu.c` + `drivers/snidsp/sni_dsp_ipcu_comm.c` — блочное устройство связи RTOS↔Linux), timer64. Главное для доков 22/23 |
| `s3lemming_z9-firmware-patch` | s3lemming/z9-firmware-patch | upstream патчей Z9 (найден через PIPA12344) |
| `South-Bridge_z8-custom-shutter-sound` | South-Bridge/z8-custom-shutter-sound | upstream карточного звука затвора Z8 |

Примечание: репо `WonderLantern/wonder-lantern-z50` не существует (404) — Z50-специфичных инструментов
у WonderLantern нет; ближайший — z30 (наш чип).

## 5. Что взять в работу (пересечение с задачами Z50)

1. **sedirk/nikon-z-astro-firmware** — карту ISP-инъекций Z6 наложить на наши адреса EG1630 (доки 09/11):
   где читается gain-гребёнка RAW, где лимит 30 с — кандидаты на те же моды для Z50.
2. **noahengelking + LuoStickmin K8** — сверить «общие XOR-таблицы на 15 тел» с нашим контейнером Z50
   (использовать при следующей пересборке EG/NOR).
3. **wonder-lantern-z50-firmware** — дизассемблировать их +22 КБ (где хук меню, где WAV-плеер): готовый
   шаблон «свой пункт меню + файл с карты» для наших постоянных модов.
4. **z30-qemu + qemu-expeed (DOOM на Z6II!)** — наш QEMU-стенд (док 21) сверить с их машинами; их способ
   запуска чужого кода задачей T-Kernel на камере — прямой конкурент/союзник нашего NKA-пути.
5. **GP2-ядро** — донор драйверов для Linux-порта (подробно — док 22 §5 и док 23).

## 6. Счётчики и артефакты

- Склонировано из выборки: 18; внепоисково: +6; обновлено pull: ~12. Всего папок в `sources/`: 92.
- Не клонированы: 2 репо >300 МБ (`1162107757/nikon-camera` — мусор 389 МБ; `symeng4442/SZCrack` — датасет
  507 МБ), прочие пропуски — построчно в INVENTORY с причинами.
- Из старого топ-100 выпало 1 (A2Sumie/NijiN.LiteBurstSuite — мимо и тогда).
- `linux-mainline-milbeaut`, `m10v_ca7_rtos`, `tkernel` — распакованные исходники (не git), сверка по датам.
