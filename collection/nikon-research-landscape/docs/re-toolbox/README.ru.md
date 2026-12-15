# RE-toolbox: скрипты разбора образа и документов

[English version](README.md)

Небольшие самодостаточные скрипты, которыми добыты факты в [../guides/](../guides) и
[../socionext-docs/](../socionext-docs). Пути к образу/файлам задаются аргументом командной
строки или переменными окружения — жёстко прописанных путей нет.

| Скрипт | Что делает | Запуск | Зависимости |
|---|---|---|---|
| [dump_sysconf.py](dump_sysconf.py) | читает таблицу SYSCONF T-Kernel из образа (0x10552080) | `python -I dump_sysconf.py <образ>` (env `Z50_IMAGE`) | стандартная библиотека |
| [dump_ranges.py](dump_ranges.py) | дизасм диапазонов адресов образа | `python -I dump_ranges.py <образ>` (env `Z50_IMAGE`) | `capstone` |
| [find_bl_xrefs.py](find_bl_xrefs.py) | ищет всех вызывающих `bl <адрес>` | `python -I find_bl_xrefs.py <образ> [адрес]` (env `Z50_IMAGE`) | стандартная библиотека |
| [find_secondary_core_start.py](find_secondary_core_start.py) | механизм старта вторичных ядер (ящик 0xBABEBABE) | `python -I find_secondary_core_start.py <образ>` (env `Z50_IMAGE`) | `capstone` |
| [compare_irq_mb86s7x.py](compare_irq_mb86s7x.py) | сверка номеров GIC SPI в DTS MB86S7X с таблицей прерываний Z50 | `python -I compare_irq_mb86s7x.py <dts.html> <irq-table.txt>` (env `Z50_DTS_HTML` / `Z50_IRQ_TABLE`) | стандартная библиотека |
| [extract_pdfs.py](https://github.com/n510z/z50-firmware-re/blob/main/tools/evidence-tools/extract_pdfs.py) | текстовые выжимки PDF (каноническая копия — в z50-firmware-re) | `python -I extract_pdfs.py` | `PyMuPDF` (fitz) |
| [identify_pdfs.py](identify_pdfs.py) | идентификация PDF по содержимому | `python -I identify_pdfs.py` | `PyMuPDF` (fitz) |
| [tron_media_inventory.py](tron_media_inventory.py) | инвентарь медиафайлов tron.org через WordPress API + дифф со списком ссылок | `python -I tron_media_inventory.py [out.json] <links.tsv>` (env `Z50_TRON_OUT` / `Z50_TRON_LINKS`) | стандартная библиотека + `curl` |

## Первоисточники

workspace: [`mv10/tools`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/tools) (копии), 2026-11.
