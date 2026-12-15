# Внешние заметки: доказательства, скрипты, разборы чужих проектов

[English version](README.md)

Служебный блок «внешний мир»: доказательные таблицы и скрипты — опора разборов чужих
камерных платформ — и три больших заметки о смежных проектах.

| Папка | Что это |
|---|---|
| [`evidence/`](evidence/) | только страница-указатель: сами семнадцать таблиц живут в соседнем репозитории [z50-firmware-re/evidence/](https://github.com/n510z/z50-firmware-re/blob/main/evidence/README.ru.md) |
| [`evidence-scripts/`](evidence-scripts/) | скрипты, которыми получены таблицы [`evidence/`](evidence/) (статический разбор и эмуляция) |
| [`project-notes/`](project-notes/) | разборы чужих проектов: Pentax K-1 II / Theta, T-Kernel API по исходникам, zhaoo/m10v (пока только по-русски) |

Зависимости скриптов [`evidence-scripts/`](evidence-scripts/): пакеты `capstone`, `unicorn`, `numpy` (внешние
зависимости, в репозиторий не входят; ставятся через pip).

## Лицензии и права

Таблицы и скрипты — собственные; заметки в [`project-notes/`](project-notes/) цитируют публичные репозитории,
права на которые остаются у их авторов.

## Первоисточники

workspace: [`mv10/evidence`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/evidence), [`mv10/notes`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/notes), 2026-11.
