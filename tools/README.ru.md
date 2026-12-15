# Инструменты ПК: конвертер LUT, живые правки по USB, сборщики экспериментальных модулей

[English version](README.md)

Предыдущий уровень: [README.ru.md](../README.ru.md)

В этой папке — ПК-инструменты исследования Nikon Z50: конвертер `.cube` → NKC2, живые правки
видеотракта по USB (open gate), сборщики экспериментальных EG-модулей и анализ отснятых клипов.
Кодовые папки — **исторические исследовательские скрипты**: они сохранены как запись того, как был
получен каждый результат серии исследований 2026-11…12-06; сопровождение не ведётся. Все сборщики
правят **декодированный штатный модуль прошивки самого владельца камеры** — файлы прошивки в
репозиторий не входят. В `FILES.tsv` каждой папки: `FWREF` — сколько скриптов ждут образ/модуль
прошивки, `USERPATH` — сколько несут жёсткие пути рабочей станции (перед запуском отредактируйте
пути в шапке скрипта).

## Карта папок

| Папка | Файлов | Что | Результаты описаны в |
|---|---|---|---|
| [cube-fit/](cube-fit) | 6 | конвертер `.cube` → NKC2 (рабочая версия) | [docs/cube-fit.ru.md](../docs/cube-fit.ru.md) |
| [live/](live/README.ru.md) | 47 | живые правки по USB: каскад [`c2.py`](live/c2.py), раскладка S149, PDAF-пробы, scout-скрипты, [`analysis/`](live/analysis/) | [docs/open-gate-recipe.ru.md](../docs/open-gate-recipe.ru.md), [docs/pdaf-row-limit-dossier.ru.md](../docs/pdaf-row-limit-dossier.ru.md) |
| [round2/](round2/README.ru.md) | 64 | серия 2026-12-03/04, под-исследования b1…b7: Unicorn/QEMU-геометрия open gate, подгонка LUT, отладка LUTLAB v28, «12 бит внутри» | [round2/README.ru.md](round2/README.ru.md) |
| [sessions/](sessions/README.ru.md) | 231 | сборщики/анализаторы экспериментов S13…S144 (октябрь–ноябрь 2026): `build_open_gate_sNN*`, `build_diag_sNN*`, `verify_*` | [sessions/README.ru.md](sessions/README.ru.md) |
| [z50_usb/](z50_usb/README.ru.md) | 52 | USB-хелперы живых инструментов: транспорт WPD/PTP, съёмки, анализ сетки/полос, карта кнопок | [z50_usb/README.ru.md](z50_usb/README.ru.md) |

Оригинальные отчёты этой серии исследований собираются в [`docs/archive/`](../docs/archive/) (русский оригинал +
английский перевод); на момент публикации этого файла папка ещё наполняется — см. карту в корневом
[README.ru.md](../README.ru.md).

## cube-fit/ — конвертер `.cube` → NKC2

Описание, таблица ошибок и урок «число узлов = размер LUT»:
[docs/cube-fit.ru.md](../docs/cube-fit.ru.md).

```
python -I -B -X utf8 cube-fit/cube_fit_v2.py INPUT.cube --out OUTDIR --stock <LUTLAB.BIN>
python -I -B -X utf8 cube-fit/cube_fit_v2.py --all DIR --out OUTDIR --stock <LUTLAB.BIN>
```

`<LUTLAB.BIN>` — захват штатной кривой со своей камеры (LUTLAB 2.8 → `SAVE CAPTURE` пишет
`A:\LUTLAB.BIN` на карту). С репозиторием не распространяется: в захватах — штатные байты кривой Nikon.

| Файл | Что |
|---|---|
| `cube_fit_v2.py` | **исправленный конвертер** — пользуйтесь только им |
| `cube_fit.py` | исходная версия B5 (тесты проходят; для LUT < 33³ давал «пилу» — оставлен как документация и как библиотека, которую импортирует v2) |
| [`test_cube_fit.py`](cube-fit/test_cube_fit.py) | 30 тестов подгонки |
| `curves_14to8.py` | «14 бит внутри, 8 снаружи»: таблицы кодов/EV для STOCK/LOG10/LOG12/HASSEY, генератор [`lut_builtin_hasselblad.h`](../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/b5-lut-fit/out/lut_builtin_hasselblad.h) |
| `screen_log_lut.py` | обратные экран-таблицы LOG10/LOG12 (33 точки для `0x2014a000` + 256×u8 для софт-варианта) + симуляция |
| [`hasselblad.py`](cube-fit/hasselblad.py) | кросс-матрица Nikon → Hasselblad X1D II/X2D из публичных DNG-данных |

Зависимости: numpy (без scipy), Python 3.12. Требования `python -I -B`: не писать `__pycache__` и не
читать его. Необязательный файл захвата `--stock` (`<LUTLAB.BIN>`) снимается со своей камеры
(см. [docs/cube-fit.ru.md](../docs/cube-fit.ru.md)).

## live/ — живые правки по USB (open gate)

| Файл | Что |
|---|---|
| [`live_layout.py`](live/live_layout.py) | раскладка памяти S149 без прошивки (перенос пула `0x1B`, кольцо 40) — первый шаг рецепта OG |
| [`c2.py`](live/c2.py) | высокая геометрия: `c2.py b --ref1 0xF236B000 --d0a0 2 --start 26 --ch 2640 --pyr 660`; `restore` — откат |
| [`livecore.py`](live/livecore.py) | транспорт USB (WPD-камера, чтение/запись слов, псевдонимы физических адресов) |
| [`profiles.py`](live/profiles.py) | профили тракта для [`c2.py`](live/c2.py) |
| [`og_geometry.py`](live/og_geometry.py) | расчёт таблицы кандидатов геометрии (без камеры) |
| [`pdaf_start.py`](live/pdaf_start.py) | старт окна сенсора через таблицу S96 (старый способ; таблицу S96 не взводить вне старта записи — правило 9 из [docs/safety.ru.md](../docs/safety.ru.md)) |
| [`pdaf_range_probe.py`](live/pdaf_range_probe.py) | пробник только для чтения (блок PdAf, списки PixelMappingServ; не запускался) |
| [`ring_test.py`](live/ring_test.py) | живой тест кольца 40 кадров вместо 60 |

Полная таблица всех 47 файлов (включая `analysis/` — расшивка швов, удаление PDAF-полосы, шум) —
в [live/README.ru.md](live/README.ru.md).

**Честное предупреждение:** скрипты даны как есть и являются документацией метода. У них есть
зависимости только из рабочего окружения (не входят в репозиторий): `build_s149.py` (сборка S149 из
стокового образа, `live_layout.py` импортирует его), транспортные модули USB `z50_ptp` и `encprobe`
(укажите переменную окружения `Z50_EMU_TOOLS` на папку инструментов эмулятора, где они лежат) и
извлечённый стоковый EG-образ (переменные `Z50_EG_STOCK` / `Z50_EG_S144`). Чтобы скрипты заработали,
нужны: (1) свой извлечённый образ C2.60 (см. z50-firmware-re), (2) сборщик S149,
(3) камера с отладочной USB-прошивкой (S148-USBW / S70R) — **на штатной прошивке транспорт USB не
работает**. Живые правки — только по правилам [docs/safety.ru.md](../docs/safety.ru.md).

Порядок применения — [docs/open-gate-recipe.ru.md](../docs/open-gate-recipe.ru.md).

## sessions/ — сборщики экспериментальных модулей (октябрь–ноябрь 2026)

231 файл: сборщики `build_open_gate_sNN*.py` (97) и `build_diag_sNN*.py` (25), отладчики USB,
декодеры журналов, проверки `verify_*` и лаборатории анализа. Каждая сессия SNN — свой
экспериментальный EG-модуль поверх декодированного штатного; итоги серии — в
[docs/open-gate-limits.ru.md](../docs/open-gate-limits.ru.md) и
[docs/mode-table-patch.ru.md](../docs/mode-table-patch.ru.md). Таблицы файлов и запуска —
[sessions/README.ru.md](sessions/README.ru.md).

## z50_usb/ — USB-хелперы живых инструментов

52 файла: транспорт WPD/PTP (`z50_ptp.py`), сеансы съёмки и дампы регистров, анализ сетки/полос
записанных клипов, скан карты кнопок. Используются скриптами [`live/`](live/); таблица —
[z50_usb/README.ru.md](z50_usb/README.ru.md).

## round2/ — серия исследований 2026-12-03/04 (b1…b7)

64 файла в восьми под-папках: b1/b2 — сводка design-JSON Sony и перенос адресов с других моделей
Nikon; b3 — статика LUT-хуков; b4a/b4q — геометрия «open gate выше 2640» на Unicorn и в QEMU;
b5 — подгонка `.cube` → NKC2; b6 — отладка LUTLAB v28 на стенде; b7 — флаг «12 бит внутри».
Результаты — в [docs/open-gate-limits.ru.md](../docs/open-gate-limits.ru.md),
[docs/mode-table-patch.ru.md](../docs/mode-table-patch.ru.md),
[docs/lutlab-app.ru.md](../docs/lutlab-app.ru.md), [docs/bitdepth-12bit.ru.md](../docs/bitdepth-12bit.ru.md)
и других документах; карта под-исследований — [round2/README.ru.md](round2/README.ru.md).

## Статус, зависимости и пути (сводно)

| Папка | Файлов | `USERPATH` | `FWREF` |
|---|---|---|---|
| sessions/ | 231 | 6 | 124 |
| z50_usb/ | 52 | 1 | 7 |
| live/ | 47 | 4 | 4 |
| round2/ | 64 | 30 | 2 |

- `FWREF` — скрипт ссылается на образ/модуль прошивки (декодированный штатный EG C2.60). **Сами
  файлы прошивки в репозиторий не входят**; для повторения нужен свой извлечённый образ C2.60
  (см. z50-firmware-re).
- `USERPATH` — в скрипте остались жёсткие пути рабочей станции исследования; перед запуском
  отредактируйте пути в шапке скрипта (полные списки — в README каждой папки).
- Многие скрипты импортируют модули, оставшиеся в рабочем окружении и в репозиторий не вошедшие
  (workspace-only dependency, not included): `build_z50`, `build_safe`, `build_s149`, `build_nka`,
  `z50_debug`, `z50_params`, `z50_ptp`, `encprobe`, `recording_lab`, `readout_geometry_lab`,
  `decrypt_firmware`, `z50_addresses`, `z50_native`, `og_geometry`, `hasselblad` и др.
  Из pip-пакетов встречаются: numpy, capstone, unicorn, keystone, Pillow, av, scipy, comtypes.
- Честный статус: исторические исследовательские скрипты, сохранены как запись того, как был
  получен каждый результат; не сопровождаются. То, что проверено на камере / в QEMU / только на
  стенде, зафиксировано в документах [`docs/`](../docs/) (метки `[CAM]` / `[QEMU]` / `[UNI]` / `[STATIC]`).

## Общее

- Лицензия: скрипты с шапкой `SPDX-License-Identifier` — GPL-3.0-or-later или GPL-2.0-or-later
  (пять файлов, см. первые строки файлов); у остальных шапки нет, они покрыты лицензией
  репозитория — GNU GPL v3.0 или новее (файл [LICENSE](../LICENSE) в корне репозитория).
- Никириллический вывод: при `python -I` игнорируется `PYTHONIOENCODING` — скрипты, печатающие
  кириллицу, сами вызывают `sys.stdout.reconfigure(encoding='utf-8')`.

## Первоисточники

Рабочее окружение (в репозиторий не входит):

- [`Z:\proshivka\emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) — папка инструментов эмулятора серии экспериментов S
  (sessions: 2026-11-05…11-18; z50_usb: 2026-11-05…11-14; live: 2026-11-15…12-06): транспортные
  модули USB, сборщики `build_z50` / `build_s149` / `build_nka` и извлечённые образы прошивки,
  против которых разрабатывались скрипты;
- [`Z:\proshivka\isledovania\2026-12-03-round2-lut-opengate\`](../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.ru.md) — рабочие папки серии 2026-12-03/04
  (round2: 2026-12-03…12-04).
