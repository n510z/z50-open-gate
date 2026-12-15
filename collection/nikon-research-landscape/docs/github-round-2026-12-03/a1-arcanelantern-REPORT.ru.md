# A1 — ФИНАЛЬНЫЙ ОТЧЁТ: организация GitHub ArcaneLantern

[English version](a1-arcanelantern-REPORT.md)

> Архивный документ. Первоисточник: [`Z:\proshivka\isledovania\2026-12-03-github-round\a1-arcanelantern\REPORT-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a1-arcanelantern/REPORT-RU.md), 2026-12-03.

**Дата:** 2026-12-03 | **Под-исследование:** A1 серии сканов GitHub от 2026-12-03 | **Цель исследования:** переносимость наработок ArcaneLantern на Nikon Z50 (EXPEED 6 / Milbeaut M-10V)

---

## 1. Резюме (TL;DR)

**ArcaneLantern — это ОРГАНИЗАЦИЯ на GitHub** (создана 2026-11-18, 18 публичных репо, все пушки — вплоть до дня исследования). Это самый активный в мире проект модификации камер по теме **open gate**: они научили камеры Sony (A7 IV, A7S III, FX3, FX2, FX30, ZV-E1, A6700 и др., SoC BIONZ XR, НЕ Milbeaut) записывать **весь сенсор 3:2 в видео** через временные RAM-патчи по USB.

**Что у них есть и работает на камерах, чего у нас на Z50 нет:**
1. 3840×2560@25p PAL — **есть и у нас** (наш потолок), у них это базовый режим на 8+ камерах.
2. **5760×3840 (5.7K) @24p/25p, 300 Mbps** — записано на A7 IV, FX30-kit готов, PAL-only до **6528×4288 (28 МП)** на FX2.
3. **6912×2880 (2.4:1)** — весь сенсор по ширине с вертикальным сжатием 1.6x (анаморф-нативный режим).
4. **HEVC вместо AVC на 25p PAL** — патч ДВУХ инструкций в `mpr_SetMovieRecParam` (`mov w0,#2 → mov w0,#7`).
5. XAVC S-I (All-Intra) на open-gate размерах; **S-I, записанный как HEVC I-only (~325 Mbps)**.
6. **Отключение шумоподавления и high-ISO лимитера** (1 слово: флаги SHD/CAMNR/YAP/LIM28).
7. **Добавление пунктов меню в RAM** (De-Squeeze Display, 9 вариантов, кастомные клавиши) и переименование пунктов.
8. **Разгон RAW-серии** (100→80 мс интервал, 12.49 fps Hi+) и отключение проверки скорости карты (V90).
9. Инфраструктура: эмуляция патчей на Unicorn, симулятор камеры, read-only проверки, dump-инструменты, Android APK, GUI, Raspberry Pi dongle.

**Прямая переносимость кода: НУЛЕВАЯ** (BIONZ XR ≠ EXPEED 6; другой вектор доставки: у них USB service protocol + libJit.so, у нас SAPP-загрузчик с картой — у нас даже сильнее: полный Linux с консолью).
**Переносимость МЕТОДИКИ: ОЧЕНЬ ВЫСОКАЯ** — их 5-шаговая структура патча (raw write buffer → сенсорные таблицы → output size → энкодер → экран) 1:1 ложится на наш стек (остров 3 = 0x04287000 → таблица режимов 0x106459CC → DCORE → H.264 0x24070000 → JDS DISP). Их crash-форензика, расчёты буферов, бисекция, эмуляция, правила безопасности — всё применимо напрямую.

**Ближайший к Z50 по сенсору kit: A6700 / ZV-E10 II / FX30** (APS-C, сенсор 6192×4128; наш 5568×3712). **Ближайший по архетипу задачи: A7 IV** (тот же первый потолок 3840×2560, который они уже преодолели до 5.7K/6.9K).

---

## 2. Кто такой ArcaneLantern

- Организация GitHub `ArcaneLantern` (id 358149642), профиль: https://github.com/ArcaneLantern
- Цель (из профиля и СМИ): «extend Sony Alpha and FX cameras starting with the A7IV, where full-frame open gate has been proven and is working», плюс снятие лимита 15 fps сторонних объективов.
- Освещение: SonyAlphaRumors, YouTube («hacking the A7IV to shoot 5.7K Open Gate», «AI-assisted firmware hacking»).
- Сообщество: Discord (сервер id 1572476739429597224), донаты Ko-Fi; «could also use donated camera time testing patches for cameras I do not currently possess».
- Модель работы: базовый кит на A7 IV (у автора) → порты на другие камеры контрибьюторами → каждый порт верифицируется против собственной прошивки камеры (SHA-256 файлов обновления) и эмуляции → тестеры проверяют на железе (issues = лабораторный журнал).
- Родословная (зависимости, сами они цитируют):
  - `Erlla/sony-a7m4-custom-firmware` — доказал запуск нативного кода на A7 IV через USB service protocol;
  - `ma1co/Sony-PMCA-RE` — переключение Mass Storage → Service Mode (vendored у них в third_party, MIT);
  - `DavidBuchanan314/fwtool.py` (форк ma1co/fwtool.py) — распаковка прошивок Sony;
  - `leogenot/sony-a7iv-feature-research` — документированная service-рутина A7 IV (docs/OPEN_GATE.md).

---

## 3. Полный список репозиториев (18)

| # | Репо | Камера (fw) | SoC | Язык | ★ | Размер | Последний пуш | Статус open gate |
|---|---|---|---|---|---|---|---|---|
| 1 | `.github` | профиль org | — | — | 5 | 92KB | 2026-11-26 | — |
| 2 | `a7iv-open-gate-test` | Sony A7 IV (6.02) | BIONZ XR | Python | **167** | 40MB | 2026-12-03 | **РАБОТАЕТ**: 4K OG, 5.7K@300Mbps, 6.9K, S-I, S-I-HEVC, HEVC25 |
| 3 | `a7siii-open-gate-test` | A7S III (5.01) | BIONZ XR | C | 51 | 53MB | 2026-12-03 | РАБОТАЕТ (1 тестер): 3840×2560; 4224×2816 pixel-perfect |
| 4 | `a7cii-open-gate-test` | A7C II (2.01) | BIONZ XR | C | 74 | 21MB | 2026-12-03 | Порт a7iv; Де-сквиз меню подтверждено |
| 5 | `zve1-open-gate-test` | ZV-E1 (2.02) | BIONZ XR | C | 72 | 21MB | 2026-12-03 | РАБОТАЕТ: 4K OG, 4224×2816 (PAL 25p), hevc25, burst80 |
| 6 | `fx3-open-gate-test` | FX3/FX3A (7.02/2.02) | BIONZ XR | C | 86 | 24MB | 2026-12-03 | РАБОТАЕТ (2 тестера): 4K OG; 4224×2816 |
| 7 | `fx2-open-gate-test` | FX2 (1.01) | BIONZ XR | C | 9 | 26MB | 2026-12-02 | **РАБОТАЕТ**: 3840×2560 NTSC+PAL; PAL>5.7K до **6528×4288**; HEVC25; Де-сквиз меню |
| 8 | `a7iii-open-gate-test` | A7 III (4.04) | BIONZ X (старый) | Python | 93 | 1.1MB | 2026-12-02 | В разработке: тесты 20/21 с живой картинкой (фронтенд-регистры) |
| 9 | `fx30-open-gate-test` | FX30 (6.01) | BIONZ XR | C | 55 | 21MB | 2026-12-03 | РАБОТАЕТ: 4K OG (NTSC/PAL); 5.7K state готов |
| 10 | `fx6-open-gate-test` | FX6 (6.02) | BIONZ XR | Python | 9 | 35MB | 2026-12-02 | РАБОТАЕТ (2 тестера): 3840×2560 XAVC-I/L |
| 11 | `a7c-open-gate-test` | A7C (2.03) | BIONZ X | Python | 31 | 113KB | 2026-12-03 | Kit 1: только read-only check |
| 12 | `a1ii-open-gate-test` | A1 II (4.00) | BIONZ XR | C | 2 | 20MB | 2026-12-02 | UNTESTED; прямой подход НЕ работает → новый метод «3x3» |
| 13 | `a6700-open-gate-test` | A6700 (2.00) | BIONZ XR | C | 68 | 36MB | 2026-12-03 | Contrib-порт РАБОТАЕТ (у автора порта); 4K OG + 5.76K; T5 точное 3:2 |
| 14 | `a1-open-gate-test` | A1 (4.00) | BIONZ XR | C | 5 | 19MB | 2026-12-02 | UNTESTED (цель 3840×2560) |
| 15 | `a7rv-open-gate-test` | A7R V (4.00) | BIONZ XR | Python | 6 | 17MB | 2026-12-02 | UNTESTED (61MP, 2x2-binned 4752×3168) |
| 16 | `a9iii-open-gate-test` | A9 III (4.00) | BIONZ XR | Python | 1 | 17MB | 2026-12-02 | UNTESTED; +30p вариант; глобальный затвор |
| 17 | `zve10ii-open-gate-test` | ZV-E10 II (1.02) | BIONZ XR | Python | 9 | 17MB | 2026-12-03 | UNTESTED; APS-C; цель 4K OG + 5760×3840 |
| 18 | `a7s-open-gate-test` | A7S I (3.20) | BIONZ X (2014!) | Python | 2 | 45KB | 2026-11-30 | РАБОТАЕТ: 3:2 live view и запись — патч из **2 байт кода** |

Выводы по SoC: у ВСЕХ Sony — BIONZ X / BIONZ XR (собственный Sony, ARM64, Linux внутри: `/proc`, `/tmp_wbshd` RAM-диск, модуль ядра `liro`, kprint). **Milbeaut/Socionext у них НЕТ.** Ближайшая архитектурная параллель — не SoC, а *структура видеоконвейера* (coprocessor сенсорных таблиц + main processor с таблицами буферов/кодека + камера-приложение с меню), которая у EXPEED 6 организована сходно (мы это уже видим по своим находкам: таблица режимов 0x106459CC, DCORE, H.264-блок).

---

## 4. Технологический разбор (что именно у них реализовано)

### 4.1 Вектор доставки (у нас ДРУГОЙ и сильнее)
У них: USB Mass Storage → PMCA-RE service login → запись `/tmp/jiritsu/libJit.so` в service partition → камера сразу загружает .so → конструктор исполняет патч (память only) → .so удаляется. Всё умирает по отключению батареи.
У нас: SAPP-загрузчик с карты грузит полноценный Linux r48 с USB CDC ACM консолью (peek/poke). Это строже и мощнее: у нас есть shell; их fx2read.c (freestanding, no libc, syscall'ы напрямую) — по сути, бедный man's shell. Их инфраструктура dump'ов переносится на наш Linux как обычные скрипты/программы.

### 4.2 Анатомия open-gate патча (их 5 шагов ↔ наша карта на Z50)

| Их шаг (fx2/a7iv) | Что меняют | Наш аналог на Z50 | Комментарий |
|---|---|---|---|
| 1. Raw write buffer (L13, `dmmwb4688_v1`) | 4 слова менеджера памяти: буфер записи RAW 27,864,320 → 33,003,520 B (3958→4688 строк) | Буферы захвата сенсора; наш «силовой остров 3» 0x04287000, менеджер памяти EXPEED | У них `largest_rows_that_fit: 5213` в родительском буфере 73.4MB — МЕТОД расчёта нашего потолка |
| 2. Sensor (L5/P5/H5/K5, `ogsq`, `ogh2560`) | 11 ячеек сенсорной таблицы + 2 image-mode records (0x8c0 NTSC / 0x880 PAL) + 31 байт stored mode record: окно сенсора 7008×4672, полный рост | Таблица видеорежимов 0x106459CC (строки 20–23 заготовлены!), сенсорные регистры | У них per-mode tables: geometry 16×12B, crop 25×20B, stream windows 25×38B, LC 25×14B, readout 25×20B, column map 25×18B — у Nikon наверняка аналогичная структура вокруг 0x106459CC |
| 3. Output size (L16) | 1 слово: 3840×2160 → 3840×2560; для 5.7K: 4 юнита скейлера + запрос буфера id 0x43f размером 30.8MB | DCORE/MAIN (JDS DISP 0x20140000), ресайз-юниты EXPEED | Урок FX2: у FX2 первый скейлер сам подтягивает размер — L16 падал из-за рассогласования «первый скейлер vs второй» (4336×2438 vs 4336×2560). Диагностировано и починено новым шагом H5 |
| 4. Encoder (L19/K19, `ogfile2560`) | 101+6 сайтов: g_videoParamComb (строки кодек-режимов: высота 2160→2560), unit-type таблицы буферов av-cam.bin (порог 8,847,360 px), дескрипторы режимов; для 5.7K: 2 ядра кодера, 300 Mbps, I/P only, MP4-заголовки (tkhd/stsd/PROF) | H.264-кодер 0x24070000, таблицы битрейта eg1630, Writer MP4 | Урок A9 III: проверяй байты, которые прошивка меняет в рантайме (0x13ac000), иначе READY не сходится |
| 5. Screen (S16) | 18 слов: LCD 16:9→3:2 (fit word), координаты фокус/трекинг рамок, формы De-Squeeze | JDS DISP OSD0/OSD1, SPI-панель (подсветка и SPI у нас уже работают) | У них панель «rear type 3 (3:2), EVF type 2 (4:3)»; шаг E16 переводит и EVF в 3:2 |

### 4.3 Что у них РАБОТАЕТ на камерах (доказано тестерами)
- **3840×2560 (3:2) @ 23.976p NTSC и 25p PAL** — на A7 IV, A7S III, FX3, FX2, FX30, ZV-E1, FX6 (XAVC-I/L), A6700 (contrib). У Z50 — тот же размер уже работает у нас. Это валидация нашего подхода независимой командой.
- **5760×3840 @24p, 300 Mbps, I/P-only** — A7 IV (записано), FX2 (протестировано в эмуляции по шагам K5/K16/K19), ZV-E10 II/FX30 (kiты готовы). Требовали: буфер вывода 0x43f 30.8MB у менеджера памяти, 2 ядра кодера, MP4-заголовки.
- **PAL-only open gate beyond 5.7K на FX2** (контрибьютор, PR #18, записано 2026-11-28): 5760×4224, 6144×3968, 6144×4096, 6528×4224, **6528×4288** — XAVC S 4K 25p; с 6144×4096 запись 100M 4:2:0 8-bit. ПОЧЕМУ PAL-only: у 25p (режим 0x880) своя 50Hz-таблица настроек, и кодер 25p принимает больше строк. **Это может быть прямой подсказкой для нашего потолка: наш 3840×2560@25p тоже работает через PAL-режим — возможно, у 25p-строк таблицы 0x106459CC шире допуски.**
- **6.9K 6912×2880 (2.4:1)** — записано на A7 IV: весь сенсор по ширине (7008 колонок → 6912), вертикальное сжатие 1.6x (4672→2880 строк) под анаморф 1.6x. Т.е. «читаем всё, сжимаем по вертикали» — трюк против лимита строк кодера.
- **HEVC на 25p PAL** (`hevc25_v1`, PR #19, записано на PAL FX2): 2 инструкции ARM64 в appFw.so `mpr_SetMovieRecParam`: VideoParamComb XAVC S 4K 4:2:2 10-bit: `mov w0,#2` → `mov w0,#7` (AVC→HEVC). Отдельно: **XAVC S-I как HEVC I-only ~325 Mbps** (каждый кадр IDR) — записано на A7 IV.
- **Отключение NR/LIM28** (`nrsoff`, `nrslim28off`, `lim28off`): одно 32-бит слово флагов SHD/CAMNR/YAP/LIM28 — temporal+spatial NR off + high-ISO лимитер off. «ISO 12800: ~1.45x больше шума в тенях, но нет смаза деталей».
- **Де-сквиз меню** (`dsqmenu_v7`, шаг U37/U38): 9 пунктов (3:2, 2:1, 2.25:1, 2.39:1, 2.55:1, 1.33V–1.7V) в меню Display Option, movie+stills, кастомные клавиши; патчатся таблицы меню (тексты/значения/события/row count/custom-key list/две startup-карты) + маленький кодовый блок на 245 case'ов. На ZV-E10 II — **переименование невидимого пункта** «Viewfinder Magnifi.» в «De-Squeeze Display» (переиспользование).
- **Видоискатель 3:2** (E16, PR #23) — записано на PAL FX2.
- **Разгон и разблокировки (ZV-E1 contrib)**: `burst80_apply` — RAW Hi+ интервал 100→80 ms (12.49 fps); `cardspeed_apply` (FX30) — отключение проверки скорости карты (V90 для S-I / V60 для 200M) — например, под NVMe в переходнике CFexpress Type A.
- **A7S I (2014, BIONZ X): патч из 2 байт кода** — каждая запись Movie запрашивает 3:2 окно вместо 16:9. Эталон «минимального пути».

### 4.4 Их ограничения (важно для наших ожиданий)
- 50p/60p/100p/120p open gate НЕВОЗМОЖНЫ на full-frame Sony: полное чтение сенсора ~26 ms/кадр (штатный быстрейший full-height режим 36.7 fps). Т.е. 30p — предел, и то отдельным шагом (A9 III `rate30`).
- 5.7K не проигрывается в камере (запись ок, playback нет; повторная попытка playback на FX3 вешает камеру).
- Ограничения скейлера: ширина юнита кратна 32 (4240 → 4224 max на A7S III/FX3/ZV-E1); 2-юнитная схема со швом.
- Правила окон сенсора: start row ≡ 2 (mod 4), чётное число PDAF-блоков, margin rule; несоблюдение → блок/артефакт.
- A1 II: «make the camera's own 4K sensor mode read the full sensor height — that cannot work» — на части камер прямой подход тупиковый, нужен обходной (у них «3x3»).
- Смена fps/формата ВО ВРЕМЯ применённого патча → контролируемый рестарт камеры (patch слетает — штатно).
- **Инцидент с потерей камеры (2026-11-28)**: постоянный стартап-загрузчик на флеш без эмуляции → boot-loop → камера недоступна. Итог — жёсткий AGENTS.md: запрещённые списки флеш-инструментов (`mkdosfs`, `pformat.elf`, `ud_fsys_format.elf`, `loader_writer.sh`, `dmode`, `preload`, `Backup.bin`, `ld.so.preload` rewrite, remount, insmod/reboot, sshd), обязательное самоудаление (2 холодные загрузки без карты), шаги только pinned SHA-256. **Прямой чек-лист для нашего SAPP-загрузчика (мы в лучшей позиции: грузимся с карты и флеш не трогаем — но их категории запретов стоит встроить в нашу политику).**

### 4.5 Инфраструктура качества (методика — переносится вся)
1. **Дизайны как данные**: `designs/*.json` — каждый патч = список сайтов {binary, ram_address/file_off, old/new hex, code: bool, note} + summary (числа, пороги, «largest_rows_that_fit»). Патчи версионируются (`_v1`→`_v3`).
2. **Guards**: каждый сайт хранит сток-байты; запись только если 100% совпадение; read-back; авто-undo.
3. **Read-only check** перед любым шагом: VERDICT READY/NOT READY + идентификация камеры/прошивки по SHA-256 трёх библиотек из /proc/self/maps; камеры разных семейств взаимно получают NOT READY («kits cannot be mixed up»).
4. **Эмуляция Unicorn**: подсистемы прошивки запускаются на собственном коде (emu_record_selector, emu_drvparam — калькулятор stored records, emu_size_table, emu_mp4_meta, emu_lcd); «Run alone in emulation, the set-up gives byte for byte the values the tester's camera saved».
5. **Симулятор камеры** (model FX2 / simulated camera): весь план патчей прогоняется «по проводам» до камеры; пакеты совпадают byte-for-byte.
6. **Dump-форензика**: memory map, логи (`/log`, kprint), сенсорный регистровый shadow (колонка 5 = 127/129 rows), stored records, resize-страницы (7008×4672, 4336×2438), workspace менеджера памяти (54 страницы от 0x21a5000, unit objects с ключами 0x57f/0x6fa/0x43f/0x2d9), панель (тип, fit word, frame tables, слова де-сквиза), snapshot-область (0x09A21E00, 48MB, SOLID_SSHOT — переживает рестарт).
7. **Crash-анализ**: kprint задача CAM_VD_SEQUENCE, data abort pc/lr/DFAR, намеренный abort по 11-кадровому таймауту «FW: S-Ele Refresh ng force exception»; распознавание сигнатуры crash'а между камерами (та же сигнатура у A7 IV F662/F667 и ZV-E1).
8. **Бисекция по шагам**: тесты 1–7 (band → squeeze → +output size → +encoder → real rows → +REC → fallback F16); на FX6 та же лестница независимо указала на L16.
9. **Портирование адресов** (`port_addr.py`): MOVW/MOVT-пары → голосование по код-матчам (match_seed.vote) → diff-выравнивание дизассемблера (diff_consts.listing) → адрес-двойник в другой сборке. Каждый порт верифицируется 20–60 emu-чеками.
10. **Кросс-камерные инварианты**: «The FX2 has the A7 IV's sensor: same video modes, same sensor tables and register matrix, same stored records from the FX2's own calculator»; таблицы разных камер одного поколения отличаются константным сдвигом (A6700 av-cam.bin = FX30 + 0xf90 на таблицу).

---

## 5. Сравнительный анализ: что ближе всего к Z50 и что переносимо

### 5.1 Ранжирование по близости к нашей задаче
SoC-родство: **у всех нулевое** (BIONZ ≠ Milbeaut). Ранжирую по *архитектурной и задачной близости*:

| Место | Kit | Почему близок к Z50 |
|---|---|---|
| 1 | **a6700** (+ zve10ii, fx30) | APS-C сенсор 6192×4128 (родственник нашего 5568×3712); их сток 4K = окно 5952×3348 со сквизом 165/191 — наши числа будут того же порядка; PDAF-правила окон применимы к нашему сенсору с фазовым AF |
| 2 | **fx2** | Самый полный пайплайн портирования + PAL-таблицы (наш потолок найден на 25p PAL!) + beyond-5.7K PAL + HEVC25 + Де-сквиз меню + PORT_NOTES 46KB + правила безопасности |
| 3 | **a7iv** | Базовый кит; тот же стартовый потолок 3840×2560, что у нас; все продвинутые режимы (5.7K/6.9K/S-I/HEVC25) отсюда |
| 4 | **a7iii** | Старое поколение = работа «в лоб» через фронтенд-регистры (link generator windows, per-frame strides) — методологически ближе всего к нашим raw peek/poke по DCORE |
| 5 | **a1ii** | Урок «прямой подход не работает на всех камерах» + альтернативный метод 3x3 — страховка на случай, если наш путь через остров 3 упрётся |
| 6 | **zve1** | Разгон (burst80), hevc25, 4224×2816 pixel-perfect, PAL-режим 0x820 |
| 7 | **a7siii/fx3** | Лимиты кратности 32 скейлера; output planes N16; «playback нельзя ретраить» |
| 8 | **a9iii** | 30p open gate; урок про runtime-байты в проверках |
| 9 | **a7s** | Минимальный патч (2 байта) — вдохновение для «дешёвого» 3:2 на Z50 |

### 5.2 Конкретные переносимые идеи на Z50

**(A) Open gate БОЛЬШЕ/КАЧЕСТВЕННЕЕ нашего 3840×2560@25p:**
1. **Расчёт потолка через буферы, как у них**: их `dmmwb4688` + `largest_rows_that_fit` — метод: найти в eg1630 менеджер памяти EXPEED (unit/key таблицы, родительские пулы), посчитать «largest_rows_that_fit» для нашего кадра. Их буферы вырастали на 18% (27.8→33MB) одним словом — у нас, вероятно, тоже словом в таблице пула.
2. **PAL-путь**: их самые большие режимы (до 6528×4288) работают ТОЛЬКО в 25p PAL через отдельную 50Hz-таблицу. Наш потолок найден на 25p — исследовать строки 20–23 таблицы 0x106459CC и их 50Hz-эквиваленты: возможно, 25p-строки допускают больше строк/ширины, чем 24p.
3. **Вертикальный сквиз против лимита кодера** (их 6.9K 6912×2880): читать сенсор Z50 полностью (5568×3712), отдать кодеру сжатые по вертикали строки (например, 5568×2880 ≈ 2:1 → анаморфный файл, растяжка в посте) — обходит лимит строк, даёт максимум ширины. Наш кодер 1.28–1.31M MB/s: 5568×2880@16.6px → 5568/16=348, 2880/16=180 → 62,640 MB/кадр × 25p = 1.57M MB/s — выше лимита; ×21p = 1.32M — на грани возможного; вариант 5376×2880@25p = 1.318M — в лимит. Числа надо мерить, но направление рабочее.
4. **I/P-only + поднять битрейт** (их 100M→300M на 5.7K; «100Mbps caused too much blocking»): у нас проверить, есть ли в eg1630 таблица битрейта для нашего режима и можно ли поднять (их путь: правка g_videoParamComb-аналога + дескриптора качества).
5. **Кратности**: их скейлер требует кратность 32 юниту — проверить наши требования DCORE/H.264 (наш 3840×2560 = 240×160 MB — кратно; шире — следить за кратностями).
6. **Метод 3x3 / обходные пути** (A1 II kit v4) — если прямой «остров 3» путь упрётся, там разбор альтернатив.

**(B) Качество/битрейт:**
7. **Поиск NR/лимитер-флагов в eg1630**: у Sony — 1 слово флагов (SHD/CAMNR/YAP/LIM28) выключает spatial NR + high-ISO лимитер. В eg1630 искать аналогичную структуру настроек обработки (кроме временного — на нашем Linux можно и статично патчить файлы на карте... но осторожно).
8. **cardspeed_apply** (FX30): если у Nikon есть проверка скорости карты (наш битрейт-лимит может быть связан с ней) — найти и отключить.

**(C) HEVC-трюк (главная «замануха»):**
9. Их патч — `mov w0,#2 → mov w0,#7` в `mpr_SetMovieRecParam` (VideoParamComb: AVC=2 → HEVC=7). Ключевой вопрос для нас: **есть ли HEVC-путь в eg1630_026000.bi?** Аргументы «за»: EXPEED 6 — одно семейство с Zf/Z6III; Z6III пишет 5.1K/6K N-RAW и HEVC; значит HEVC-кодер (или как минимум таблицы кодеков) физически присутствует на кристалле/в прошивке семейства. План: grep строк/таблиц HEVC/h265/hvс в eg1630; искать «VideoParamComb»-аналог (таблица строк кодек-режимов с полями высоты/профиля — их формат виден в ogfile2560_hs_s_v1.json); искать переключатель кодека рядом с нашим H.264 0x24070000. Если HEVC в eg1630 нет — у NIKON нет HEVC на EXPEED 6 Z50-класса вообще (Zf пишет HEVC? — проверить спеки; если да, шанс высокий).

**(D) Разгон:**
10. Их burst80 (интервал серии словом в RAM): в eg1630 искать тайминги серийной съёмки — у нас есть полный доступ через Linux, это проще, чем у них.
11. Их опыт с «full-height read-out ~26ms/frame» (36.7 fps max): у нас физический предел чтения 5568×3712 надо померить — это даст честный потолок fps для любого open gate Z50.

**(E) Linux/дисплей:**
12. **fx2read.c как шаблон dump-инструмента Z50**: у нас Linux уже загружен — их категории дампов переносимы как обычные программы: /proc/self/maps + SHA-256 маппингов (идентификация прошивки), /sys/module/*/parameters, /proc/driver/*, страницы памяти (coprocessor→у нас: DCORE 0x20140000+, H.264 0x24070000, остров 0x04287000), регистровый shadow сенсора, workspace менеджера памяти, «панель: тип, fit word, frame tables, слова де-сквиза» — у нас есть SPI-слова панели и DCORE.INTF 0x20145214=0 — их категория «fit word/frame tables» прямо указывает, ЧТО искать дальше у себя.
13. **Экранный шаг S16 → наш JDS DISP**: их 18 слов экранного шага (fit word + focus-frame координаты + де-сквиз формы) — чек-лист регистров OSD0/OSD1 для вывода картинки на ЖК Z50.
14. **Де-сквиз/оверлей меню**: у нас «скрытых строк меню нет», но их техника ДОБАВЛЕНИЯ пунктов (таблицы меню + кодовый блок) и переименования пунктов применима и в RAM, и (у нас, с Linux) потенциально в оверлеях.
15. **port_addr.py**: перенос адресов между прошивками eg16xx (Z50 2.60 ↔ Zfc ↔ Z30 ↔ другие версии 2.x) через MOVW/MOVT + код-голосование. У Nikon прошивки Zfc/Z30 (тот же EXPEED 6, свободно скачиваются) могут содержать включённые режимы, которых нет у Z50 — дифф таблиц 0x106459CC-аналогов между ними может сразу дать недостающие строки.

**(F) Безопасность:**
16. Их AGENTS.md — готовая политика для постоянных компонентов: категории запретных флеш-операций, самоудаление, pinned SHA-256 шагов. Наш SAPP/Linux грузится с карты — но при выходе за пределы «чистого RAM» эти правила брать как есть.

### 5.3 Чего у них НЕТ и что у нас есть (наши преимущества)
- Полноценный Linux на камере с шеллом (у них — limited service session через .so-конструктор, каждый байт через USB-протокол).
- Свободный выбор версии/модификации ядра; peek/poke без цикла «unplug-replug»; логи не через RAM-диск.
- Мы не ограничены «память only»: у нас в принципе доступен и persistance через карту (осознанно избегаем флеша по их же причинам).
- У них НЕТ Milbeaut-опыта; их IP-блоки (Sony image processor) не совпадают с JDS DISP/DWC DSI — прямой реюз регистров невозможен, только категориями («fit word», «frame tables», «scaler units», «memory manager keys»).

---

## 6. СПИСОК НА СКАЧИВАНИЕ

Приоритет 1 — скачать обязательно:

| URL (git clone) | Папка | Причина |
|---|---|---|
| `https://github.com/ArcaneLantern/fx2-open-gate-test.git` | `arcanelantern_fx2-open-gate-test` | Самый полный пайплайн: PAL 3840×2560@25p + beyond-5.7K до 6528×4288 (PAL-only, через 50Hz-таблицу!), HEVC25 (2 инструкции), Де-сквиз меню, 46KB PORT_NOTES (crash-форензика, менеджер памяти, буферы), эмуляция Unicorn, fx2read.c — шаблон dump-инструмента для нашего Linux, AGENTS.md — политика безопасности загрузчиков |
| `https://github.com/ArcaneLantern/a7iv-open-gate-test.git` | `arcanelantern_a7iv-open-gate-test` | База проекта (167★): библиотека designs/*.json (g_videoParamComb, unit-type буферы, дескрипторы режимов — формат таблиц для поиска аналогов в eg1630), 5.7K/6.9K (вертикальный сквиз против лимита кодера), S-I/SI-HEVC ~325Mbps, hevc25_v1.json, nrsoff/lim28off, Android APK |
| `https://github.com/ArcaneLantern/a6700-open-gate-test.git` | `arcanelantern_a6700-open-gate-test` | APS-C 26MP (родственник сенсора Z50 5568×3712): contrib-порт, правила окон сенсора (start row 2 mod 4, чётность PDAF-блоков, margin), T5 точное 3:2 окно, расчёты буферов 6016×3980 |
| `https://github.com/ArcaneLantern/fx30-open-gate-test.git` | `arcanelantern_fx30-open-gate-test` | APS-C видео: 5.7K state, cardspeed_apply (отключение проверки V90 — наш битрейт-лимит может иметь такой же выключатель), урок v1→v2 «What v1 got wrong», 396-строчный README |

Приоритет 2 — скачать желательно:

| URL (git clone) | Папка | Причина |
|---|---|---|
| `https://github.com/ArcaneLantern/zve1-open-gate-test.git` | `arcanelantern_zve1-open-gate-test` | hevc25 (4:2:0 8bit→HEVC 4:2:0 10bit), burst80 (разгон RAW-серии 100→80ms), 4224×2816 pixel-perfect, PAL-режим 0x820 |
| `https://github.com/ArcaneLantern/a7iii-open-gate-test.git` | `arcanelantern_a7iii-open-gate-test` | Старое поколение: фронтенд-регистровая бисекция (link generator windows, per-frame strides) — ближайшая методология к нашим raw peek/poke; штатный 1.2x crop mode (drive 0x13) как готовый обходной режим |
| `https://github.com/ArcaneLantern/a7siii-open-gate-test.git` | `arcanelantern_a7siii-open-gate-test` | Лимит кратности 32 скейлер-юнита (4240→4224), output planes N16, 4224×2816 pixel-perfect, «playback не ретраить» |
| `https://github.com/ArcaneLantern/a1ii-open-gate-test.git` | `arcanelantern_a1ii-open-gate-test` | Урок «штатный 4K sensor mode не может читать полный сенсор» + альтернативный метод 3x3 — страховка для нашего пути через остров 3 |

Приоритет 3 — опционально (маленькие):

| URL (git clone) | Папка | Причина |
|---|---|---|
| `https://github.com/ArcaneLantern/a9iii-open-gate-test.git` | `arcanelantern_a9iii-open-gate-test` | 30p open gate (rate30); урок про runtime-модифицируемые байты в проверках (0x13ac000) |
| `https://github.com/ArcaneLantern/zve10ii-open-gate-test.git` | `arcanelantern_zve10ii-open-gate-test` | APS-C; техника переименования невидимого пункта меню (Viewfinder Magnifi.→De-Squeeze Display) |
| `https://github.com/ArcaneLantern/a7s-open-gate-test.git` | `arcanelantern_a7s-open-gate-test` | Патч из 2 байт кода → 3:2 live view и запись (эталон минимального пути, 45KB) |
| `https://github.com/ArcaneLantern/fx6-open-gate-test.git` | `arcanelantern_fx6-open-gate-test` | XAVC-I/L; memory step от тестера; бисекция L16 |
| `https://github.com/ArcaneLantern/a7rv-open-gate-test.git` | `arcanelantern_a7rv-open-gate-test` | 61MP 2x2-binned (4752×3168), first scaler 4336×2560 |
| `https://github.com/ArcaneLantern/a1-open-gate-test.git` | `arcanelantern_a1-open-gate-test` | Дублирует a1ii концептуально; UNTESTED; брать только вместе с a1ii |
| `https://github.com/ArcaneLantern/a7c-open-gate-test.git` | `arcanelantern_a7c-open-gate-test` | Только read-only kit 1 (questions-first методология); низкий приоритет |

НЕ скачивать: `.github` (пустой профиль), дубликаты форм уже покрыты выше.

Примечание: суммарный размер приоритета 1 ≈ 123MB, приоритеты 1+2 ≈ 220MB, всё ≈ 380MB.

---

## 7. Прямые следствия для нашего проекта (чек-лист идей)

1. **Проверить HEVC в eg1630**: grep бинарника eg1630_026000.bi на HEVC/h265/профильные строки и таблицы-аналоги g_videoParamComb. У Z6III (EXPEED 6) HEVC есть → шанс, что кодер умеет, а прошивка Z50 не активирует.
2. **Исследовать 50Hz/PAL-таблицы**: наш потолок 3840×2560 найден на 25p; у Sony самые большие режимы живут в PAL-таблице. Сравнить строки 20–23 (0x106459CC) с их 50Hz-эквивалентами.
3. **Найти менеджер памяти EXPEED и посчитать largest_rows_that_fit** для открытого gate-кадра (их метод: workspace, unit keys, parent pools).
4. **Вертикальный сквиз** как обход лимита кодера (их 6.9K-приём) — кандидат на «open gate шире» у нас.
5. **Категории дампов fx2read** → скрипты для нашего Linux r48: identity (SHA256 по /proc/self/maps), регистровый shadow сенсора, resize-страницы, workspace менеджера, панель (fit word, frame tables), /log.
6. **DCORE.INTF 0x20145214=0**: их экранный шаг S16 (18 слов: fit word + frame tables + focus frames) — подсказка, какие поля искать вокруг DCORE/OSD.
7. **Битрейт**: искать таблицу битрейта/качества и выключатель проверки скорости карты (их cardspeed/300M путь).
8. **NR/LIM28-флаги**: найти у себя слово флагов обработки (у Sony 1 слово выключает temporal+spatial NR и лимитер).
9. **Unicorn-эмуляция**: eg1630 — Cortex-A7 ARMv7 — Unicorn поддерживает; билдеры emu_*.py — готовые шаблоны.
10. **port_addr.py**: перенос находок между прошивками Z50 2.60 ↔ Zfc ↔ Z30 (тот же EXPEED 6, прошивки свободно доступны) — их сдвиг таблиц между камерами одного поколения был константным (+0xf90).
11. **Правила AGENTS.md** — включить в нашу политику рисков SAPP-загрузчика (категории запретов + самоудаление + pinned SHA-256).
12. **Физика сенсора**: померить время полного чтения 5568×3712 (у Sony full-height ~26ms → 36.7fps max) — даст честный потолок fps open gate Z50.

---

## 8. Метод исследования и надёжность

- Список репо: GitHub REST API `orgs/ArcaneLantern/repos?per_page=100` (2 запроса, лимит не исчерпан).
- README: все 18 через raw.githubusercontent.com/HEAD (без лимитов).
- Углубление: shallow-клоны 4 ключевых китов (fx2, a7iv, a6700, zve1) в локальную папку `~/al_clones` (вне дерева исходников); изучены PORT_NOTES.md, designs/*.json, fx2read.c, build_og_fx2.py, port_addr.py, AGENTS.md, структура tools/.
- Контекст: WebSearch (SonyAlphaRumors, YouTube, зависимые репо).
- Файлы исследования: `INTERIM-RU.md` (промежуточный) и `REPORT-RU.md` (этот документ); пути — в разделе «Первоисточники».
- Клоны в `~/al_clones` — временная копия на локальном диске (не на сетевом); после использования их можно удалить.

## 9. Источники

- https://github.com/ArcaneLantern (организация, 18 репо)
- https://github.com/ArcaneLantern/a7iv-open-gate-test — базовый кит
- https://github.com/ArcaneLantern/fx2-open-gate-test — PAL/beyond-5.7K/HEVC25/PORT_NOTES
- https://github.com/ArcaneLantern/fx3-open-gate-test — порт на FX3
- https://github.com/Erlla/sony-a7m4-custom-firmware — родоначальник вектора (нативный код через USB service)
- https://github.com/leogenot/sony-a7iv-feature-research — docs/OPEN_GATE.md
- https://github.com/ma1co/Sony-PMCA-RE — service mode
- https://github.com/DavidBuchanan314/fwtool.py — распаковка прошивок
- SonyAlphaRumors (освещение проекта), YouTube (демо 5.7K open gate)

---

## Первоисточники

- workspace: [`isledovania/2026-12-03-github-round/a1-arcanelantern/INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a1-arcanelantern/INTERIM-RU.md) (промежуточный отчёт)
- workspace: [`isledovania/2026-12-03-github-round/a1-arcanelantern/REPORT-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a1-arcanelantern/REPORT-RU.md) (этот документ), 2026-12-03
