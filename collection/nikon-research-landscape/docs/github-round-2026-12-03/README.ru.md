# Серия сканов GitHub от 2026-12-03: под-исследования A1–A3 — ArcaneLantern, экосистема Sony, поиск «nikon»

[English version](README.md)

Серия из трёх под-исследований, выполненных 2026-12-03 по единой методике ([../methodology.ru.md](../methodology.ru.md) §1). В этой папке — архивные копии итоговых отчётов серии (русский текст сохранён как есть) и их полные английские версии; сводные выжимки по итогам серии — в [../itogi/README.ru.md](../itogi/README.ru.md).

Метки в файлах серии: `[STATIC]` = репозиторий уже лежит в зеркале источников; ✱NEW = отсутствовал в скане от 2026-11-22 (метки встречаются только в файлах A3).

## Документы серии

| Под-исследование | Задача | Отчёт (RU) | Отчёт (EN) | Сводка |
|---|---|---|---|---|
| **A1** | разбор org **ArcaneLantern** (18 репо) | [a1-arcanelantern-REPORT.ru.md](a1-arcanelantern-REPORT.ru.md) | [a1-arcanelantern-REPORT.md](a1-arcanelantern-REPORT.ru.md) | [../itogi/arcanelantern-sony-2026-12-03.ru.md](../itogi/arcanelantern-sony-2026-12-03.ru.md) §1 |
| **A2** | экосистема **Sony/Sigma/Fujifilm** + карта SoC | [a2-sony-REPORT.ru.md](a2-sony-REPORT.ru.md) | [a2-sony-REPORT.md](a2-sony-REPORT.ru.md) | там же, §2 |
| **A3** | поиск **«nikon»** по updated (топ-200) | [a3-nikon-search-REPORT.ru.md](a3-nikon-search-REPORT.ru.md) | [a3-nikon-search-REPORT.md](a3-nikon-search-REPORT.ru.md) | [../itogi/nikon-search-2026-12-03.ru.md](../itogi/nikon-search-2026-12-03.ru.md) |

## Файлы папки

| Файл | Что это и как воспроизвести |
|---|---|
| [`a1-arcanelantern-REPORT.ru.md`](a1-arcanelantern-REPORT.ru.md) · [EN](a1-arcanelantern-REPORT.md) | финальный отчёт A1: таблица 18 репо, 5-шаговая анатомия патча, инфраструктура качества, чек-лист 12 идей, списки на скачивание. Архивная копия; английский файл — полный перевод |
| [`a2-sony-REPORT.ru.md`](a2-sony-REPORT.ru.md) · [EN](a2-sony-REPORT.md) | финальный отчёт A2: карта SoC Sony (CXD4105…CXD90057 + MB8AC102), 30+ проектов, переносимость на Z50. Архивная копия; английский файл — полный перевод |
| [`a3-nikon-search-REPORT.ru.md`](a3-nikon-search-REPORT.ru.md) · [EN](a3-nikon-search-REPORT.md) | финальный отчёт A3: методика, топ-200 свод, детальный разбор ~25 репо, списки на скачивание + PULL-лист |
| [a3-data-top200.ru.md](a3-data-top200.ru.md) / [.md](a3-data-top200.ru.md) | полная таблица 200 позиций (owner/name, язык, ★, pushed, описание, метки NEW/[STATIC]). Создана скриптом [`build_table.py`](build_table.py) из сырых ответов API |
| [`a3-new-and-updated.txt`](a3-new-and-updated.txt) | дифф против топ-100 от 2026-11-22: 141 новое + 57 обновившихся. Сырой вывод [`build_table.py`](build_table.py), содержимое не редактировалось |
| [`download_a1_arcanelantern.sh`](download_a1_arcanelantern.sh) / [`download_a2_sony.sh`](download_a2_sony.sh) / [`download_a3_nikon.sh`](download_a3_nikon.sh) | докачка зеркала по спискам отчётов (9 + 24 + 22 клона + 12 pull). Каталог назначения — обязательный первый аргумент или переменная окружения `Z50_SOURCES_DIR`; без него скрипт завершается с ошибкой. Шаблон запросов — [../methodology.ru.md](../methodology.ru.md) §2 |
| [`build_table.py`](build_table.py) | воспроизводит таблицу топ-200 (`data-top200-ru.md`) и список `new-and-updated.txt` из сырых JSON (`raw/page1.json`, `raw/page2.json`), сравнивая со списком предыдущего скана. Запуск: `python build_table.py --base <папка скана> --old <list.txt от 2026-11-22> --sources <зеркало>` (или env `Z50_A3_BASE`, `Z50_A3_OLD_LIST`, `Z50_SOURCES_DIR`). Сырые JSON в репозиторий не входят |
| [`mk_table.py`](mk_table.py) | короткий фрагмент той же таблицы с пометками релевантности (`table-fragment.md`); те же аргументы. Тоже требует сырые JSON — в репозитории их нет |

## Результат серии одной строкой

Зеркало выросло 191 → **247** позиций; главные находки: контейнер EXPEED 6 вскрыт (nextz5-fw), SAPP спасает кирпич с правилом «кнопки ДО батареи» (z5-sapp-rescue), open gate = доказанный кроп сенсора (ZR-lab), RAW-видео на EXPEED 6 существует (z7ii-extensions), PTP 0x90D0 = RAM-peek живого стока (d7200fw), независимая валидация нашего конвейера пересборки (Origami-Forever — ровно Z50 C2.60).

## Связанные документы

- Ландшафт внешних исследований: [../landscape-map.ru.md](../landscape-map.ru.md)
- Методология поисков и скачиваний: [../methodology.ru.md](../methodology.ru.md)
- Указатель зеркала источников: [../sources-mirror-index.ru.md](../sources-mirror-index.ru.md)
- Сводки серий исследований: [../itogi/README.ru.md](../itogi/README.ru.md)
- Корень репозитория: [../../README.ru.md](../../README.ru.md)

## Первоисточники

- workspace: [`isledovania/2026-12-03-github-round`](../../../workspace-archive/isledovania/2026-12-03-github-round/README.ru.md) — папка серии в рабочем окружении (отсюда взяты архивные копии; под-папки `a1-arcanelantern/`, `a2-sony/`, [`a3-nikon-search/`](../../tools/a3-nikon-search/), 2026-12-03).
- Не копировались (остались только в рабочей папке): [`a1-arcanelantern/INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a1-arcanelantern/INTERIM-RU.md), [`a2-sony/INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a2-sony/INTERIM-RU.md), [`a3-nikon-search/INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a3-nikon-search/INTERIM-RU.md) — промежуточные заметки, перекрыты финальными REPORT; `a3-nikon-search/raw/` (`page1.json`, `page2.json`, `readmes/`) — сырые ответы API и сохранённые README, воспроизводятся запросами из [../methodology.ru.md](../methodology.ru.md) §1; [`a3-nikon-search/table-fragment.md`](../../../workspace-archive/isledovania/2026-12-03-github-round/a3-nikon-search/table-fragment.md) — фрагмент data-top200; `a2-sony/sources-list.txt` — дубликат, покрыт [../sources-mirror-index.ru.md](../sources-mirror-index.ru.md).
