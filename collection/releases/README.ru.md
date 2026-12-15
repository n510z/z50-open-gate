# Релизные файлы коллекции (состояние 2026-12-16)

> Архивная документация. Ссылки на неопубликованные сборки заменены именами файлов.

[English version](README.md)

**[Собрать YA на ПК из собственного пакета Nikon C2.60](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md)**

YA · [Сборка из одного репозитория](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md). Экспериментальная версия, проверена в Unicorn. `latest` собирает XZ.

**[Linux с рабочим столом, 11 файлов](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2)**

Ниже сохранён каталог локальных сборок. В открытом доступе есть комплект Linux. [Сборка XZ](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.ru.md) · [Сборка Linux](https://github.com/n510z/z50-linux/blob/main/README.ru.md) · [SAPP](https://github.com/n510z/z50-sapp/blob/main/README.ru.md).

`[CAM]` [SNES со звуком](https://github.com/n510z/z50-linux/blob/main/research-2026-12/linux3/docs/31-HANDOFF-Z50-LINUX-AUDIO-CPU-RU.md) работал на v32 с временным процессом pcm33 в ОЗУ. Первый запуск штатного для v32 звука прервался с `status=4`. На карте 33B.2 + RETRO3 есть NES, SNES и Sega. Тест RETRO3 в QEMU с приёмником PCM не проверяет динамик камеры.

> ⚠️ Образы `EG1630*.BIN` — модифицированная прошивка Nikon Z50 C2.60 (содержат код Nikon). Они только для
> владельцев камер и только на свой риск. Стоковая прошивка Nikon (`Z_50_0260.bin`) в коллекцию не входит —
> её берут с сайта Nikon. Игровые ROM-ы, кроме собственного тестового `SCROLL.NES`, не входят.

## linux/ — Linux 6.1.176 для Z50 (загрузка с SD через SAPP, прошивка Nikon не меняется)

| Папка | Что это |
|---|---|
| [33B.2 + RETRO3](https://github.com/n510z/z50-linux/blob/main/README.ru.md) | 33B.2 + RETRO3. В исходном ZIP девять файлов. Для чистой карты нужны ещё DESK3D.SFS и MEDIA3D.SFS. Из корня github2 выполните [Linux 33B.2 + RETRO3](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2). [SFS](linux/desktop-layers-33B2) |
| [base-v32-full-20261215-162602/](linux/base-v32-full-20261215-162602) | полный выпуск v32 (стоял на карте 15.12), основа цепочки |
| [updates/](linux/updates) | исходные инкрементальные пакеты по порядку: 01 33A←v32 (+откат), 02 33B←33A (ядро с DMA, +откат), 03 33B.2←33B, 04 SEGA, 05 SEGA2, 06 RETRO3 (все три — поверх 33B.2) |
| [sources/](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2) | архивы исходников SEGA, SEGA2, RETRO3 (изменения дерева linux4-stageB2, включая FCEUmm) |
| [build-kit-stageB2/](linux/build-kit-stageB2) | сборочный комплект для [`z50-linux/src-linux4-stageB2`](https://github.com/n510z/z50-linux/tree/main/src-linux4-stageB2): [`kit/`](linux/build-kit-stageB2/kit/) (компилятор, Go, исходники пакетов, QEMU для Windows с DLL, prebuilt) и [`py/`](linux/build-kit-stageB2/py/) (встроенный Python). Для RETRO3 также нужен Zig, см. инструкцию Linux |

## firmware/ — модифицированные образы EG (ветка SD-дополнений и Open Gate)

| Папка | Что это | Состояние |
|---|---|---|
| [YA](firmware/EG1630YA-candidate/README.ru.md) | Ранний вход в Picture Control, полный MODS | [UNI] Кандидат |
| [XZ](firmware/EG1630XZ/README.ru.md) | Базовый выпуск, 17 LUT и два режима записи | [UNI] ZC3 и V5 |
| [XM](firmware/EG1630XM-latest) | Историческое название каталога | [CAM] USB · DSC_0071 |
| [EG1630XL/](firmware/EG1630XL) | PLAY DEBUG + USB-монитор плеера; `XL-card.zip`, `XL-update.zip`, README | стенд/QEMU/Unicorn |
| [EG1630XJ/](firmware/EG1630XJ), [EG1630XH-R2/](firmware/EG1630XH-R2) | исправление перехода OG30 (XJ), метки REQ/ACT | не проверены |
| [EG1630XF/](firmware/EG1630XF) | сравнение с WV | владелец подтвердил обрыв OG30 — **не рекомендуется** |
| [EG1630XA/](firmware/EG1630XA), [EG1630WZ/](firmware/EG1630WZ) | варианты IR2 / диагностика WY | частично |
| [EG1630WW/](firmware/EG1630WW) | последняя сборка «старой рабочей линии» WO…WW, исправление пути цвета LUT | на камере не стояла |
| base-WO-WI-for-emulator/ (`firmware/base-WO-WI-for-emulator/`) | WO и WI (ноябрь) — базы с USB-отладчиком; по умолчанию их грузит эмулятор | `[CAM]` |

Как ставить: в корень карты кладётся **один** `EG1630xx.BIN` и файлы дополнений из соответствующего
`*-card.zip`; обновление запускается из меню камеры «Версия прошивки». Порядок файлов в корне важен (см.
README сборки). Откат — установить предыдущий образ тем же способом; аварийный путь — [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.ru.md).

## luts-and-sd-addons/

`card-addons-XL/` — все файлы карты кроме образа: `.Z3D`, `.D4P`, `.NKC`, `.GDE`, `.NKA`, `MOD01–10.Z50`,
`SCROLL.NES`; `cube-sources/` — исходные `.cube` (EMBER, IRVIBES, NORDIC, SILVER, LOG10/12→Stock);
`h32-hue/`, `d4p-direct/`; [`tools/`](../tools/) — конвертеры `pack_cube.py`, `pack_hue.py`, `library.py`, `cube3d.h`.

## emulator-windows/ — эмулятор Z50 (QEMU 10.2.4 + модели Z50) под Windows x64

Готовый `qemu-system-arm.exe` от 15.12.2026 (модели IIP-video, H.264, JPEG, MIPU-LUT, объектив/FTZ,
ориентация, M3, frame-device) с DLL, весь Python-код эмулятора и `run-live-camera.ps1`. Инструкция —
[emulator-windows/README-RU.md](emulator-windows/README-RU.md). Это **второй** QEMU коллекции; QEMU для
тестов Linux (virt/Z50-Linux) лежит в `linux/build-kit-stageB2/kit/qemu/`.
