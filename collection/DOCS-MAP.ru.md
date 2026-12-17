# Карта документации Nikon Z50 (16.12.2026)

[English](DOCS-MAP.md) · обзор коллекции — [README.ru.md](README.ru.md) · что добавлено в github2 — [GAPS-AUDIT.ru.md](GAPS-AUDIT.ru.md)

**[Готовая прошивка YA и все моды для карты](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md)** · [SHA-256](releases/firmware/EG1630YA-candidate/SHA256.txt) · [Сборщик для ПК](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md)

YA · [Сборка из одного репозитория](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md). Экспериментальная версия, проверена в Unicorn. `latest` собирает XZ.

**[Linux с рабочим столом, 11 файлов](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2)**

**XZ · 16 декабря 2026**. Два режима записи Open Gate и 17 общих LUT. [CAM] Предыдущие серии JPEG и MOV на XZ. [UNI] Итоговые таблицы ZC3 и CAL VIDEO V5.

[Комплект XZ](releases/firmware/EG1630XZ/README.ru.md) · [Запись и PLAY](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.ru.md) · [Замеры JPEG и MOV](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.ru.md) · [Меню и тесты CAL](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.ru.md)

**Сборка**. [SAPP на ПК](https://github.com/n510z/z50-sapp/blob/main/README.ru.md) · [Linux с NES, SNES и Sega](https://github.com/n510z/z50-linux/blob/main/README.ru.md) · [XZ из C2.60](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.ru.md) · [Проверка результатов](EVIDENCE.ru.md). Для подготовки Linux с двумя слоями выполните [Проверить 11 файлов](https://github.com/n510z/z50-linux/blob/main/README.ru.md).

## Я хочу…

| Задача | Инструкция | Готовые файлы |
|---|---|---|
| **YA из одного репозитория** | [Сборка и перенос на карту](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md) | [Готовая карта](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md) · [Сборщик](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md) |
| поставить прошивку с SD-меню, свои LUT, сетки, приложения | [z50-sd-mods/GUIDE.ru.md](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.ru.md) · [галерея](https://github.com/n510z/z50-sd-mods/blob/main/GALLERY.ru.md) | [releases/firmware](releases/firmware), [releases/luts-and-sd-addons](releases/luts-and-sd-addons) |
| **собрать прошивку сам**: любую версию WE…XZ или свою | [z50-sd-mods/FIRMWARE-BUILD.ru.md](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.ru.md) | инструмент [z50fw.py](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/README.md), патчи и рецепты там же |
| **USB-отладка** через нашу прошивку: подключение, клиенты, добавить свою команду | [z50-sd-mods/USB-DEBUG.ru.md](https://github.com/n510z/z50-sd-mods/blob/main/USB-DEBUG.ru.md) | справочник канала — [usb-debugging.ru.md](https://github.com/n510z/z50-firmware-re/blob/main/docs/usb-debugging.ru.md) |
| снимать Open Gate (3840×2560, 3216×2160) | [z50-open-gate/GUIDE.ru.md](../GUIDE.ru.md) · [галерея](../GALLERY.ru.md) | [z50-open-gate/tools](../tools) |
| запустить Linux, игры NES/SNES/Sega, плеер | [z50-linux/GUIDE.ru.md](https://github.com/n510z/z50-linux/blob/main/GUIDE.ru.md) · [галерея](https://github.com/n510z/z50-linux/blob/main/GALLERY.ru.md) | [releases/linux](releases/linux) |
| запустить эмулятор камеры на Windows | [z50-qemu-emulator/GUIDE.ru.md](https://github.com/n510z/z50-qemu-emulator/blob/main/GUIDE.ru.md) · [галерея](https://github.com/n510z/z50-qemu-emulator/blob/main/GALLERY.ru.md) | [releases/emulator-windows](releases/emulator-windows/README-RU.md) |
| спасти камеру, которая не включается | [z50-sapp/docs/rescue-guide.ru.md](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.ru.md) | — |

## Каталоги документов (классификация по темам)

| Репозиторий | Каталог | Темы |
|---|---|---|
| z50-qemu-emulator | [DOCS-INDEX.ru.md](https://github.com/n510z/z50-qemu-emulator/blob/main/DOCS-INDEX.ru.md) | с чего начать; этапы S158–S170, S174–S191, S193–S213, S214–S230; ТЗ; устройство прошивки; Open Gate S109–S143; USB/PTP; приложения и звук; внешние источники |
| z50-open-gate | [DOCS-INDEX.ru.md](../DOCS-INDEX.ru.md) | итоги и передачи; результаты на камере S228–S238; 4176/40p; пределы ширины M10V; OG30; другие камеры; эмулятор и разгон; инструменты |
| z50-linux | [DOCS-INDEX.ru.md](https://github.com/n510z/z50-linux/blob/main/DOCS-INDEX.ru.md) | сборки и обновления; звук; скорость, 4K, железо; журнал экспериментов; линия v3d/v4; ретро и питание |
| z50-sd-mods | [DOCS-INDEX.ru.md](https://github.com/n510z/z50-sd-mods/blob/main/DOCS-INDEX.ru.md) | теория LUT/LOG; передачи и результаты на камере; формат дополнений и API; прототипы; сборки WO…WZ и XA…XZ |
| z50-firmware-re | [DOCS-INDEX.ru.md](https://github.com/n510z/z50-firmware-re/blob/main/DOCS-INDEX.ru.md) | разработка; железо EXPEED 6; Open Gate и PDAF; LUT; USB; Linux/SAPP/LCD; эмулятор; восстановление |
| вся коллекция | [project-state-2026-12-16](project-state-2026-12-16/README.ru.md) | память экспериментов, этапы S1–S239, дорожная карта |
| хронология | [TIMELINE.ru.md](TIMELINE.ru.md) | ноябрь — 16 декабря 2026 |

## Метки достоверности

`[CAM]` — подтверждено на камере · `[QEMU]` — исполнено реальной прошивкой в эмуляторе · `[UNI]` — стенд Unicorn ·
`[STATIC]` — из дизассемблирования · `[HYP]` — гипотеза. Результат эмулятора не равен результату камеры.

## Для разработчиков и агентов

[AGENT-HANDOFF.ru.md](AGENT-HANDOFF.ru.md) — сводка состояния, правила, куда класть новые сборки и исследования, как
регистрировать и проверять сборки (`z50fw.py add` / `verify`), как обновлять каталоги и ссылки.
