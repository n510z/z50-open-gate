# Карта локального зеркала `mv10` (вокруг `sources/`)

[English version](local-mirror-map.md)

[`Z:\proshivka\mv10`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace) — рабочая папка «чип/внешний мир» проекта. Здесь — что где лежит, что скопировано в этот репозиторий, а что только индексируется. Источник истины — [`mv10/DEV-GUIDE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/DEV-GUIDE-RU.md) (копия: [guides/dev-guide.ru.md](guides/dev-guide.ru.md)).

## Верхний уровень: наши гайды (скопированы verbatim → [guides/](guides))

| Файл в mv10 | Копия здесь | О чём |
|---|---|---|
| [`DEV-GUIDE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/DEV-GUIDE-RU.md) | [guides/dev-guide.ru.md](guides/dev-guide.ru.md) | Входная точка: чип, документы, «куда идти по задаче», открытые вопросы |
| [`GUIDE-NEW-FINDINGS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/GUIDE-NEW-FINDINGS-RU.md) | [guides/guide-new-findings.ru.md](guides/guide-new-findings.ru.md) | OpenVG/SMAPH-F, BT BCM43455 + iAnywhere Blue SDK, отсутствие HEVC, бюджет кодера Level 5.1, Linux-mainline не подходит, приёмы из чужих репо, LUT-механика ISP |
| [`REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) | [guides/report-expeed6-hardware.ru.md](guides/report-expeed6-hardware.ru.md) | **ЧТО ТАКОЕ ЧИП**: не SC2000/M10V; 2×A7+ARM926; SYSCONF и стартовый код против SDK; таблицы прерываний Z50/Z6/Z30/Z8 |
| [`ARM926-BT-LAB-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/ARM926-BT-LAB-RU.md) | [guides/arm926-bt-lab.ru.md](guides/arm926-bt-lab.ru.md) | Unicorn-стенд ARM926: исполнение BT/REALOS-блока, журнал стека, GIC ARM926, план запуска BT |
| [`GAMEPAD-8BITDO-PRO2-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/GAMEPAD-8BITDO-PRO2-RU.md) | [guides/gamepad-8bitdo-pro2.ru.md](guides/gamepad-8bitdo-pro2.ru.md) | Геймпад 8BitDo Pro 2: радио/стек в камере, HID-хост поверх L2CAP, план работ |

## `mv10/docs/` — 50 документов по темам (индексируется, не копируется)

| Группа | Номера | Темы |
|---|---|---|
| База | 01–05 | пределы железа, open gate (тракт/пределы/пути), LUT (4 пути), USB (ограничения/служебный канал/отладчик), ARM926 (IPCU/команды CAM_*) |
| Внешние источники | 06, 40, 47, 49 | что дают исходники M10V/T-Kernel/моды родственных камер; Sony ZV-E10 USB-репо; экосистема Socionext; похожие SoC как «словарь блоков» |
| Приложения/прошивка | 07, 14-LUT-APP, 11 | NKA-платформа, автозагрузка с карты, каркас расчётных модулей |
| Железо/измерения | 08, 10, 18, 29–31 | HWPROBE/карта памяти, VDLAB, EX-MCU/питание, PDAF-лимит строк, патенты EXPEED, AF-нейронные исследования |
| SAPP/кирпич | 17, 19, 20, 32 | бутлоадер SAPP, восстановление кирпича, аудит SAPP, FW-signing-service |
| Эмулятор | 14-LUTLAB-FIX, 15, 21 | эмулятор, boot-chain, фиксы превью |
| Linux | 13, 16, 22, 23, 35 | OC-Linux-автозагрузчик, Linux, находки 20.11, идеи, USB/LCD-фикс-досье |
| Open gate (поздние) | 24, 25, 34 | GitHub-скан эмуляторов/OG S161, tall-clean, PDAF-аудит |
| USB-серии экспериментов | 36, 38, 39, 41–45 | R27…R44: результаты, трассы, code-43 исследования |
| LUT/память | 03, 12, 14 | тон-таблицы, пулы памяти |
| Сводки | 28, 33, 37 | итог 20.11 + вопросы, EXMCU co-sim, RE-toolbox |
| Ссылка | — | полные пути: `Z:\proshivka\mv10\docs\NN-*-RU.md` |

## `mv10/socionext-docs/` — документация Socionext/Milbeaut (частично скопирована → [../socionext-docs/](socionext-docs))

- `pdf/` — 17 PDF: **`ru-M10V-public-register-sources-summary.pdf`** (свод публичных данных о регистрах M-10V — главный наш документ, скопирован), фактыheets SC2000/M10V (2018/2020), MB86M30/M31 (HEVC-кодеки), MB86S27 (M-8M — ближайший публичный родственник по кодеку), каталоги/пресс-релизы, Leopard Imaging камеры на M10V, **публичный datasheet MB86R11F**. Скопированы 4 маленьких ключевых (≤0,4 МБ).
- `downloads/` — ещё ~24 PDF (AD04-серия, NAB-брифы, whitepapers) — остаются в mv10.
- `extracts/` — текстовые выжимки из PDF (~20 файлов, скопированы целиком).
- `analysis/` — наши разборы: `README-RU.md`, `CORES-2-OR-4-RU.md` (2 или 4 ядра у SC2000), `WEB-RESEARCH-RU.md` (скопированы).
- `tmp/`, `wp-*.json` — служебное, пропущено.

Вывод проекта: **регистровой спецификации M10V/SC2000A в открытой сети нет** (NDA); рабочая замена — GPL-исходники того же IP + карта регистров дисплея проекта + «словарь блоков» похожих SoC (docs/49).

## `mv10/tron-forum-extra/` — спецификации T-Kernel (индексируется)

PDF/extracts стандартов TRON: T-Kernel 2.0 (TEF071-W003, 7 ревизий), T-Kernel 3.0 (utk3_300001), T2EX/IPA-доки. Наша камера: SMP T-Kernel 1.00.01 — ближайшая открытая родня. Клоны исходников: `tron-forum_tkernel_2`, `tron-forum_t2ex`, `tron-forum_mtkernel_3`, `tron-forum_mtk3_bsp*`, `tkernel` — в `sources/`.

## `mv10/evidence/` — доказательства проекта (таблицы и скрипты скопированы → [../external-notes/](external-notes))

- Таблицы (17 файлов .txt, скопированы): таблицы имён прерываний **Z50/Z6/Z30** и **Z8/EXPEED7** (доказательство «один кристалл» / «HEVC только в 7»), дизассм старта CP15, boot-sequence, xrefs ARM926 BT, карты команд IPCU, таблицы входов OpenVG/EGL, сравнение идентификаторов SDK↔Z50.
- `scripts/` (18 скриптов .py, скопированы) — воспроизведение всех таблиц.
- `arm926-lab/` — 4 JSON-результата стендов (скопированы? нет — остались в mv10; воспроизводятся скриптами).
- `camera/` — 35 журналов с живой камеры (HWBOOT/HWPROBE/SAPP-RESUME/btscan/lcdsnap и пр.) — **не копируются** (сырые логи опытов; относятся к репо z50-sapp / z50-linux).

## `mv10/notes/` — разборы чужих проектов (скопированы → [../external-notes/project-notes/](external-notes/project-notes))

[`pentax-k1ii-and-theta.md`](external-notes/project-notes/pentax-k1ii-and-theta.md) (SOFTUNE REALOS/ARM — та же ОС, что в ARM926), [`tkernel-api-from-sources.md`](external-notes/project-notes/tkernel-api-from-sources.md) (API-справочник T-Kernel из исходников), [`zhaoo-m10v.md`](external-notes/project-notes/zhaoo-m10v.md) (разбор GR III-проекта: хуки, трамплины, отладка).

## `mv10/tools/` — RE-мелочи (скопированы → [../re-toolbox/](re-toolbox))

8 скриптов: dump/diff SYSCONF-подобных диапазонов, поиск BL-xrefs, сравнение таблиц прерываний с MB86S7x, поиск стартов вторых ядер, извлечение/идентификация PDF, инвентаризация TRON-медиа.

## `mv10/apps/` — приложения и сборщики (индексируется только)

Журнал опытов: `README-RU.md`; сборщики `build_*.py` (btscan, enctest, hidh148, hwprobe, lutlab, nes146…, vdlab); тесты `test_*.py`; готовые NKA в `out/nesNNN/SNA.NKA`; подпапки-приложения (hwprobe, lutlab, linuxapp, fwpatch, vdlab, nes146/nes, bt/hidh926.c…). **Код приложений уходит в репозитории [z50-apps-menu](https://github.com/n510z/z50-apps-menu) и [z50-linux](https://github.com/n510z/z50-linux)** — здесь только указатель.

## `mv10/sources/` — 247 позиций (индексируется только → [sources-mirror-index.ru.md](sources-mirror-index.ru.md))

~240 git-клонов (`--depth 1`) + исторические сканы (GITHUB-NIKON-2026-11-15/20-RU.md, копии в [../snapshot-2026-11/](snapshot-2026-11)) + справочные фрагменты (dwc3, zynqmp-regs, gh-search-2026-11-20). Read-only; докачка только скриптами [../github-round-2026-12-03/](github-round-2026-12-03).

## `mv10/tmp/` — пропущено (служебное).
