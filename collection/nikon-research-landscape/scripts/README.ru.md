# Скрипты обслуживания репозитория

[English version](README.md)

| Файл | Назначение | Запуск | Зависимости |
|---|---|---|---|
| [build_sources_index.py](build_sources_index.py) | генерирует [docs/sources-mirror-index.md](../docs/sources-mirror-index.ru.md) и `.ru.md` из таблицы ROWS внутри скрипта (запись зеркала, тег темы, обоснование RU/EN) | `python -I scripts/build_sources_index.py` | стандартная библиотека |

После докачки зеркала: дополнить ROWS и перегенерировать пару. Методика докачки —
[docs/methodology.ru.md](../docs/methodology.ru.md) §2.

## Первоисточники

workspace: [Указатель исходников (`sources`)](../docs/sources-mirror-index.ru.md) (срез 247 позиций, 2026-12-03).
