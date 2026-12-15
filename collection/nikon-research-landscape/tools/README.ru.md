# tools/ — скрипты докачки зеркала и рабочие скрипты под-исследований

[English version](README.md)

Рабочие скрипты двух серий: скачивание репозиториев в зеркало по отчётам под-исследований A1/A2/A3 серии сканов GitHub от 2026-12-03 (`download_*.sh` — отчёты и итоги в [`../docs/github-round-2026-12-03/`](../docs/github-round-2026-12-03/README.ru.md), методика докачки — [methodology §2](../docs/methodology.ru.md)), сборщики таблиц поиска A3 ([`a3-nikon-search/scripts/`](a3-nikon-search/scripts/)) и хост-стенд под-исследования expeed6 от 2026-12-04 ([`research/emu-sources/e2a-expeed6/tools/`](research/emu-sources/e2a-expeed6/tools/) — прогон регистровой последовательности драйвера Z50 через порт модели abaeyens `expeed6_h264.c`; сама модель живёт в репозитории [z50-h264-codec](https://github.com/n510z/z50-h264-codec/blob/main/README.ru.md)). Что из скачанного оказалось важным — [sources-mirror-index](../docs/sources-mirror-index.ru.md) и [landscape-map](../docs/landscape-map.ru.md).

## Файлы

Опись-источник: [`FILES.tsv`](FILES.tsv) (путь | байты | дата | первый комментарий | нестандартные импорты | флаги), сгенерирована механически.

| Файл | Байты | Что делает (по первому комментарию) |
|---|---|---|
| [`download_a1_arcanelantern.sh`](download_a1_arcanelantern.sh) | 1 697 | скачивание репозиториев ArcaneLantern по отчёту A1: приоритет 1 (4) + приоритет 2 (4) + a7s |
| [`download_a2_sony.sh`](download_a2_sony.sh) | 3 263 | скачивание по отчёту A2 (Sony/Sigma/Fujifilm): приоритеты A (11) → B (10) → C (3), depth=1, последовательно |
| [`download_a3_nikon.sh`](download_a3_nikon.sh) | 3 864 | скачивание по отчёту A3 (nikon-поиск): P1 (5) → P2 (4) → P3 (11+2 опц.) + refresh-pull 12 существующих |
| [`a3-nikon-search/scripts/build_table.py`](a3-nikon-search/scripts/build_table.py) | 3 935 | сборка таблицы новых результатов поиска A3 |
| [`a3-nikon-search/scripts/mk_table.py`](a3-nikon-search/scripts/mk_table.py) | 2 050 | разметка по ключевым словам для оценки релевантности |
| [`research/emu-sources/e2a-expeed6/tools/bench_z50.c`](research/emu-sources/e2a-expeed6/tools/bench_z50.c) | 12 209 | хост-стенд (C): прогон последовательности регистров драйвера Z50 (C 2.60) через порт модели `expeed6_h264.c` |
| [`research/emu-sources/e2a-expeed6/tools/bench_z50.py`](research/emu-sources/e2a-expeed6/tools/bench_z50.py) | 16 695 | Python-версия того же стенда (порт `expeed6_h264.c`) |
| [`research/emu-sources/e2a-expeed6/tools/disasm.py`](research/emu-sources/e2a-expeed6/tools/disasm.py) | 895 | разбор цикла внутри `104d5356` (ARM), с запасом перед циклом |
| [`research/emu-sources/e2a-expeed6/tools/disasm2.py`](research/emu-sources/e2a-expeed6/tools/disasm2.py) | 494 | вариант разборщика (первый комментарий пуст) |
| [`research/emu-sources/e2a-expeed6/tools/disasm3.py`](research/emu-sources/e2a-expeed6/tools/disasm3.py) | 441 | вариант разборщика (первый комментарий пуст) |
| [`research/emu-sources/e2a-expeed6/tools/hexdump.py`](research/emu-sources/e2a-expeed6/tools/hexdump.py) | 351 | просмотр дампа по имени файла; первый комментарий пуст |
| [`research/emu-sources/e2a-expeed6/tools/lits.py`](research/emu-sources/e2a-expeed6/tools/lits.py) | 344 | просмотр литералов по имени файла; первый комментарий пуст |
| [`research/emu-sources/e2a-expeed6/tools/parse_accessors.py`](research/emu-sources/e2a-expeed6/tools/parse_accessors.py) | 1 886 | классификация обёрточных функций доступа (wrapper → kind) |
| [`research/emu-sources/e2a-expeed6/tools/show_accessors.py`](research/emu-sources/e2a-expeed6/tools/show_accessors.py) | 531 | вывод классификации (по имени файла); первый комментарий пуст |

## Как запускать

- Зависимости: `capstone` (разборщики `disasm*.py`), компилятор C для [`bench_z50.c`](research/emu-sources/e2a-expeed6/tools/bench_z50.c); остальные — только стандартная библиотека Python 3.
- У 12 из 14 скриптов в тексте зашиты пути рабочей машины (флаг `USERPATH` в [`FILES.tsv`](FILES.tsv)): перед запуском поправьте пути в начале скрипта. У отобранных для чтения версий тех же скриптов в [`../docs/github-round-2026-12-03/`](../docs/github-round-2026-12-03/README.ru.md) каталог назначения передаётся аргументом.
- 5 скриптов обращаются к файлам образов/модулей прошивки (флаг `FWREF`): сами образы в репозиторий не входят и не войдут.

## Статус

Исторические исследовательские скрипты серий 2026-12-03 (сканы GitHub и докачка зеркала) и 2026-12-04 (под-исследование expeed6), сохранённые как запись того, как были получены результаты; они не сопровождаются.

## Первоисточники

workspace: [`collection`](../../README.ru.md) (зеркало исходников [Указатель исходников (`sources`)](../docs/sources-mirror-index.ru.md) — см. раздел «Первоисточники» в README репозитория; точные рабочие папки скриптов в [`FILES.tsv`](FILES.tsv) не записаны).
Даты файлов по [`FILES.tsv`](FILES.tsv): 2026-12-03 — 2026-12-04.
