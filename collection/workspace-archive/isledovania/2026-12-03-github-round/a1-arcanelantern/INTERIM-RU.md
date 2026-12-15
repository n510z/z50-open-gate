# A1 — ArcaneLantern: промежуточный прогресс (2026-12-03)

## Шаг 1: список репозиториев — ВЫПОЛНЕНО
ArcaneLantern — это ОРГАНИЗАЦИЯ на GitHub (не пользователь), создана 2026-11-18.
Всего 18 публичных репо, все посвящены ОДНОЙ теме: **open gate (запись всего сенсора 3:2) на камерах Sony через USB service protocol**.
Все репо вида `<cam>-open-gate-test` + `.github`. Активность экстремальная: пуши в день исследования (2026-12-03).

| Репо | Камера | Язык | Звёзды | Размер | Последний пуш |
|---|---|---|---|---|---|
| .github | профиль org | — | 5 | 92KB | 2026-11-26 |
| a7iv-open-gate-test | Sony A7 IV (fw 6.02) | Python | 167 | 40MB | 2026-12-03 |
| a7siii-open-gate-test | Sony A7S III | C | 51 | 53MB | 2026-12-03 |
| a7cii-open-gate-test | Sony A7C II | C | 74 | 21MB | 2026-12-03 |
| zve1-open-gate-test | Sony ZV-E1 | C | 72 | 21MB | 2026-12-03 |
| fx3-open-gate-test | Sony FX3 | C | 86 | 24MB | 2026-12-03 |
| fx2-open-gate-test | Sony FX2 (fw 1.01) | C | 9 | 26MB | 2026-12-02 |
| a7iii-open-gate-test | Sony A7 III | Python | 93 | 1.1MB | 2026-12-02 |
| fx30-open-gate-test | Sony FX30 | C | 55 | 21MB | 2026-12-03 |
| fx6-open-gate-test | Sony FX6 | Python | 9 | 35MB | 2026-12-02 |
| a7c-open-gate-test | Sony A7C | Python | 31 | 113KB | 2026-12-03 |
| a1ii-open-gate-test | Sony A1 II | C | 2 | 20MB | 2026-12-02 |
| a6700-open-gate-test | Sony A6700 | C | 68 | 36MB | 2026-12-03 |
| a1-open-gate-test | Sony A1 | C | 5 | 19MB | 2026-12-02 |
| a7rv-open-gate-test | Sony A7R V | Python | 6 | 17MB | 2026-12-02 |
| a9iii-open-gate-test | Sony A9 III | Python | 1 | 17MB | 2026-12-02 |
| zve10ii-open-gate-test | Sony ZV-E10 II | Python | 9 | 17MB | 2026-12-03 |
| a7s-open-gate-test | Sony A7S (I) | Python | 2 | 45KB | 2026-11-30 |

## Шаг 2: все 18 README скачаны (raw.githubusercontent.com, без лимита) — ВЫПОЛНЕНО

## Ключевые факты из README a7iv и fx2 (прочитаны полностью)

### Что делают (все камеры Sony, BIONZ XR, НЕ Milbeaut)
- Вектор атаки: USB Mass Storage → Service Mode (Sony-PMCA-RE) → запись маленькой нативной программы
  (`libJit.so`!) в service partition камеры → камера её загружает → программа патчит RAM (только память,
  прошивка и настройки НЕ трогаются; сброс = вынуть батарею на 10 сек).
- Android APK (OTG) + Windows/macOS лаунчеры; одна USB-сессия на все шаги (6.9 c на FX2).
- Достижения open gate на A7 IV / FX2 (33 МП full-frame, сенсор 7008×4672):
  - 3840×2560 (3:2) @23.976p NTSC и @25p PAL — РАБОТАЕТ (у нас на Z50 тот же потолок!)
  - 5760×3840 (5.7K, полный сенсор) @24p/25p, 300 Mbps, I/P only — РАБОТАЕТ на A7 IV
  - 6912×2880 (2.4:1) — весь сенсор по ширине, вертикальное сжатие 1.6x для анаморфа — записано на A7 IV
  - PAL-only выше 5.7K на FX2: 5760×4224, 6144×3968, 6144×4096, 6528×4224, **6528×4288 (28 МП!)** — записано
  - HEVC вместо AVC на 25p PAL: патч **двух инструкций** кода приложения в памяти — работает
  - XAVC S-I (All-Intra AVC 4:2:2 10-bit) на open-gate размерах; S-I как HEVC I-only (~325 Mb/s)
  - Де-сквиз меню (9 пунктов, movie+stills, кастомные клавиши) — ДОБАВЛЕНИЕ пунктов меню в RAM
  - Видоискатель 3:2 (патч E16)
  - Отключение шумоподавления (NR off)

### Структура патча open gate (5 шагов — ПРЯМО ПАРАЛЛЕЛЬ на нашей таблице режимов Z50)
1. **Raw write buffer** (4 слова менеджера памяти image processor): 3958 → 4688 строк.
2. **Sensor** (11 ячеек таблицы сенсора + 2 записи 4K-картинки + 31 байт записи режима): полный сенсор вместо полосы 16:9.
3. **Output size** (1 слово): 3840×2160 → 3840×2560.
4. **Encoder** (101+6 сайтов): таблицы кодека + MP4-заголовки 2160→2560; для 5.7K: 2 ядра кодера, 300 Mbps, буфер вывода 30.8MB (id 0x43f у менеджера памяти).
5. **Screen** (18 слов): задний экран 3:2, координаты фокус/трекинг рамок, де-сквиз формы.

### Методология (переносима на Z50 напрямую как подход)
- Бисекция по шагам (тесты 1–7): raw buffer → sensor → output size → encoder → screen; чтение crash-лога
  ("FW: S-Ele Refresh ng force exception", код 0x507da0, 11 кадров таймаут).
- **Эмуляция Unicorn**: каждый патч проверяется на СОБСТВЕННОМ коде прошивки в эмуляторе CPU до отправки на камеру.
- **Симулятор камеры** ("model FX2", "simulated camera"): сухой прогон всего плана патчей, byte-for-byte те же пакеты.
- Read-only check до записи (VERDICT READY), проверка каждого сток-байта, read-back, авто-undo.
- Пошаговые dump-инструменты: memory map, логи камеры, регистры сенсора, внутренние таблицы, записи менеджера памяти, панель (тип, fit word, frame tables, слова де-сквиза).
- PAL = другой видеорежим (0x880 vs 0x8c0), таблицы 50 Hz — прямая аналогия нашей таблицы режимов 0x106459CC.

### Кто они зависят от (ветка Sony-хакинга, полезно для координатора)
- Erlla/sony-a7m4-custom-firmware — нативный код через USB service protocol на A7 IV
- ma1co/Sony-PMCA-RE — service mode
- DavidBuchanan314/fwtool.py — распаковка Sony прошивок
- leogenot/sony-a7iv-feature-research — рутинa service mode A7 IV

## Вывод для проекта Z50 (предварительный)
- Прямая переносимость КОДА: нулевая (BIONZ XR vs EXPEED 6/Milbeaut M-10V; другой USB-вектор).
- Переносимость МЕТОДИКИ: очень высокая — их структура патчей (raw buffer/sensor/output/encoder/screen)
  1:1 соответствует нашей задаче (силовой остров 3, DCORE, таблица режимов 0x106459CC, H.264 кодер 0x24070000).
- Идеи для нашего open gate > 3840×2560@25p: их потолок на кодере подобран так же (I/P only, 300 Mbps,
  буфер вывода под больший кадр, 2 ядра кодера). Их 6.9K-сквиз (все колонки сенсора, вертикальное сжатие) —
  интересный трюк против лимита кодера. Их PAL-трюк: режим 25p использует ОТДЕЛЬНУЮ таблицу настроек —
  у нас строки 20–23 таблицы 0x106459CC могут вести себя так же.
- Их HEVC-патч (2 инструкции переключают AVC→HEVC) — идея проверить, есть ли HEVC-кодек-блок в eg1630
  (EXPEED 6 = тот же софт-стек на Zf/Z6III, где HEVC ЕСТЬ в прошивке!).

## Шаг 3: чтение остальных 13 README — ВЫПОЛНЕНО
Ключевые находки по камерам:
- A6700/ZV-E10 II (APS-C 26MP, сенсор 6192×4128 — родственник Z50): stock 4K = окно 5952×3348 → open gate
  5952×3876 (файл 3840×2560) или 5760×3840 (5.76K); правила окон: start row = 2 mod 4, чётное число PDAF-блоков,
  margin rule; вертикальный сквиз 27/32; буфер 6016×3980.
- FX30 (APS-C): 5.7K state; cardspeed_apply — ОТКЛЮЧЕНИЕ ПРОВЕРКИ СКОРОСТИ КАРТЫ (V90); урок v1→v2 ("What v1 got wrong").
- ZV-E1: hevc25 (XAVC S 4K 25p 100M 4:2:0 8bit → HEVC 4:2:0 10bit); burst80 — РАЗГОН RAW-СЕРИИ 100→80ms (12.49 fps Hi+);
  4224×2816 pixel-perfect; PAL-режим 0x820 (SteadyShot Active 0x2820).
- A7S III/FX3/ZV-E1: лимит ширины скейлера — кратность 32 на юнит (4240 → 4224 max); output planes step N16.
- A7 III (старое поколение): фронтенд-регистровая бисекция (link generator windows, per-frame windows/strides),
  штатный 1.2x crop mode (drive 0x13, 5056 px) как путь к 1.185x crop; full height 4036 rows от row 61 (PAL 696/2030).
- A1 II: ПРЯМОЙ ПОДХОД НЕ РАБОТАЕТ ("make the camera's own 4K sensor mode read the full sensor height. That cannot work"),
  новый метод 3x3 (v4 kit).
- A9 III: 30p open gate (open_gate_apply_rate30); урок: страницы кода 0x13ac000 содержат runtime-байты —
  проверки стока должны их маскировать.
- A7R V: 61MP 2x2-binned 4752×3168; first scaler 4336×2560.
- FX6: XAVC-I/L, memory step от тестера, бисекция упирается в L16.
- A7S (первый, 2013): элегантный МИНИМАЛЬНЫЙ патч — 2 байта кода в RAM → все movie entry запрашивают 3:2 окно вместо 16:9.
- ZV-E10 II: переименование пункта меню (Viewfinder Magnifi. → De-Squeeze Display) — переиспользование невидимого пункта.

## Шаг 4: shallow-клоны fx2, a7iv, a6700, zve1 в ~/al_clones (локальный диск C:, НЕ в sources) — ВЫПОЛНЕНО

### Структура кита (fx2 как эталон)
- windows/tools/camera_tests/CT6_memory_read_check/helper_fx2/: fx2read.c (freestanding AArch64, no libc;
  загружается камерой как /tmp/jiritsu/libJit.so, конструктор исполняется сразу), libJit_fx2_<STEP>.so для каждого шага
  (L13, L5, L16, L19, S16, P5, Q5, H5, K5, K16, K19, I19, G19, U37, U38, E16...), rdhevc.c, s25hevc.c.
- windows/tools/modding/fx2/: build_*.py — билдеры патчей на Unicorn; emu_*.py — эмуляции подсистем камеры
  (drvparam, record_selector, size_table, mp4_meta, lcd, rcinput); PORT_NOTES.md (46KB), FX2_PORT_DSQMENU.md.
- designs/*.json (a7iv): формат патчей = sites/patches: {binary: appFw.so|libmpr.so|av-cam.bin|cpapp-b.bin,
  ram_address/file_off, va, old/new hex, code: true/false, note}. Примеры:
  - hevc25_v1.json: 2 инструкции ARM64 в mpr_SetMovieRecParam (appFw.so): mov w0,#2 → mov w0,#7 — переключение
    VideoParamComb XAVC S 4K 4:2:2 10-bit с AVC на HEVC. РАБОТАЕТ на камере (PAL FX2 25p).
  - ogfile2560_hs_s_v1.json: 105 сайтов: libmpr.so g_videoParamComb rows 5/7 (HEVC 4:2:0/4:2:2 10-bit) высота
    2160→2560; av-cam.bin unit-type table (буферные классы по пикселям, порог 8,847,360 px); descriptor #406.
  - dmmwb4688_v1.json: 4 сайта, буфер 27,864,320 → 33,003,520 байт (4688 строк); summary: parent_key 0x6fa,
    parent 73.4MB, largest_rows_that_fit: 5213.
  - lim28off_v1.json / nrslim28off_v1.json: 1 слово 0x1a39188: флаги SHD/CAMNR/YAP/LIM28 — отключение
    spatial NR и high-ISO лимитера атомарно.
  - og57n_v1.json: 5.7K = 13 сайтов; summary: front_end [5760,3840], final_columns [2880,2880], seam_overlap 22,
    lrc_step_q12 [4983,4983] — сенсор читается двумя половинами по 2880 колонок со швом 22px и субпиксельным шагом Q12.
- linux/ (fx2): Raspberry Pi dongle (opengate_dongle.py, systemd unit) — автономный USB-брелок применения патча.
- android/: APK с теми же tools; desktop/: GUI-окно (Python).
- AGENTS.md/CLAUDE.md: ЖЁСТКИЕ правила для постоянных загрузчиков. Причина: 2026-11-28 их загрузчик на флеш
  ушёл в boot-loop при камере — КАМЕРУ ПОТЕРЯЛИ. Правила: загрузчику разрешено читать всё, писать только свою
  RAM-диск лог и шаги, запиненные SHA-256; ЗАПРЕЩЕНЫ mkdosfs/pformat/ud_fsys_format/nor write/dmode/preload/
  Backup.bin/ld.so.preload-реврайты/remount/insmod/reboot/sshd; самоудаление = 2 холодные загрузки без карты.

### Внутренности Sony (карта для понимания их стека — у Nikon свой, но принципы совпадают)
- coprocessor: cpapp-b.bin, RAM 0x400000000+, sensor register matrix, drive modes (30 шт., индексы 9/10 = 0x8c0/0x880),
  per-mode tables: geometry 16×12B, crop 25×20B, stream-0/1 windows 25×38B, LC 25×14B, readout 25×20B, column map 25×18B.
- image-mode records: 0xdf9958/0xdfa510 (по паре на режим), stored drive-parameter record 0x170B, calculator 0x3d3024.
- main processor: av-cam.bin (физ. 0x401000000; unit-type таблицы буферов, дескрипторы режимов: #406 = 4:2:2 10-bit
  23.98p, quality class 26, key 101702), libmpr.so (g_videoParamComb — таблица кодек-режимов, mpr_SetMovieRecParam),
  appFw.so (камера-приложение: меню, настройки, mpr_SetMovieRecParam).
- memory manager: workspace 54 страницы от 0x21a5000 (указатель 0x192fc28), unit objects с ключами
  (0x57f write buffer, 0x6fa parent, 0x43f/0x2d9/0x295/0x4c3/0x4c4 output).
- crash-форензика: kprint, task CAM_VD_SEQUENCE, data abort pc 0x507dae DFAR 0; намеренный abort по таймауту 11 кадров
  "FW: S-Ele Refresh ng force exception" (0x507d28/0x507e4c); snapshot image /cp/tomco.txt, addr 0x09A21E00, 48MB,
  tag SOLID_SSHOT, переживает рестарт.
- порт-инструмент port_addr.py: перенос адресов между сборками прошивки через MOVW/MOVT-пары + голосование
  по код-матчам + diff-выравнивание дизассемблера.

### Контекст проекта (WebSearch)
- Проект публично освещён (SonyAlphaRumors, YouTube): цель — расширить open gate на все Sony Alpha/FX +
  снятие лимита 15fps сторонних линз; A7 IV получил 5.7K. Discord-сервер. Ko-fi донаты.
- Зависимости (родословная): Erlla/sony-a7m4-custom-firmware (нативный код через USB service protocol),
  ma1co/Sony-PMCA-RE, DavidBuchanan314/fwtool.py, leogenot/sony-a7iv-feature-research (docs/OPEN_GATE.md).

## Шаг 5 (следующий): финальный REPORT-RU.md
