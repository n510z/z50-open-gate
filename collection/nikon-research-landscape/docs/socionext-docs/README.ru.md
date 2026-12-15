# socionext-docs — документация Socionext/Milbeaut (выжимки и разборы)

[English version](README.md)

Папка собирает то, что проект знает о платформе Socionext/Milbeaut — ближайшем публичном
родственнике заказного чипа Nikon EXPEED 6 (Nikon Z50): текстовые выжимки из официальных PDF и
три разбора (число ядер EXPEED 6, веб-поиск даташитов, сводка по исходной папке документов).
Полные PDF в git-дерево не входят (политика бинарных файлов): ниже — их названия, источники и SHA-256;
копии хранятся в локальном зеркале [`mv10/socionext-docs/`](./) (pdf/ и downloads/).

## Состав папки

| Файл/папка | Что это |
|---|---|
| [analysis/README.ru.md](analysis/README.ru.md) · [en](analysis/README.ru.md) | сводка по исходной папке документов Socionext: что скопировано, что нет и почему |
| [analysis/CORES-2-OR-4.ru.md](analysis/CORES-2-OR-4.ru.md) · [en](analysis/CORES-2-OR-4.ru.md) | «2 или 4 ядра у EXPEED 6?» — доказательства из загрузчика Z50 |
| [analysis/WEB-RESEARCH.ru.md](analysis/WEB-RESEARCH.ru.md) · [en](analysis/WEB-RESEARCH.ru.md) | веб-поиск: даташиты, GitHub, API сайта Socionext |
| [`extracts/`](extracts/) | текстовые выжимки PDF (PyMuPDF; идентификация всех PDF — [`extracts/identification-e30.txt`](extracts/identification-e30.txt)) |

## Сторонние PDF, исключённые из дерева (link + SHA-256 вместо файла)

| Файл (в зеркале `mv10/socionext-docs/pdf/`) | Название/содержимое | Источник | SHA-256 |
|---|---|---|---|
| `LI-M10V-360-USB30-camera-datasheet-Leopard.pdf` (372 КБ) | Даташит камеры Leopard Imaging LI-M10V-360 (USB3, платформа M10V) | leopardimaging.com, документация на продукт | `2ff4ea0c9a6a0538aa911c0ff91eb0b1d7a98b5e5e69faeb57bd45e9a0196dfd` |
| `MB86M30-4K60p-HEVC-H264-codec-factsheet-AD04-00110.pdf` (299 КБ) | Socionext AD04-00110-1E: факты-лист кодека MB86M30 (4K60p HEVC/H.264) | socionext.com, продуктовый бриф AD04-00110-1E | `027c9e5a0d3c08d105d7a709527aff68a2e05b901f8af2c8df405c1af18a5c88` |
| `SC2000-press-release-2017-01-05-jp-A7-quad-660MHz.pdf` (306 КБ) | Пресс-релиз Socionext от 05.01.2017 (яп.): SC2000 = ARM Cortex-A7 Quad 660 МГц | socionext.com, пресс-релиз 05.01.2017 | `d31894b0ada9ea221a0036d90c434e72811f5b15243e854d0459cbe68ff92ccf` |
| `ru-M10V-public-register-sources-summary.pdf` (89 КБ) | «Свод публичных источников о регистрах M10V» (RU, 4 стр.) — собственный документ проекта | составлен проектом из открытых источников (текстовая версия — [`extracts/ru-summary-m10v-public-info.txt`](extracts/ru-summary-m10v-public-info.txt)) | `236c7d0e8c32d6f079100ea3b563e641311a62ee2c5beb8b39a7af27ef43585b` |

Текстовое содержимое всех четырёх (и остальных PDF исходной папки) доступно в [`extracts/`](extracts/) —
файлы в дереве репозитория не нужны.

## Лицензии и права

- Выжимки ([`extracts/`](extracts/)) — цитаты из публичных документов Socionext/Leopard Imaging и статей ACM,
  приведённые в объёме, необходимом для исследований; права на исходные документы — у их владельцев.
- Разборы ([`analysis/`](analysis/)) — собственные тексты проекта.

## Первоисточники

workspace: Z:\proshivka\mv10\socionext-docs (pdf/, downloads/, extracts/, analysis/, tmp/), 2026-11-13.
