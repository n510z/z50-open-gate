# Аудит пробелов: github (07.12.2026) → github2 (16.12.2026)

[English version](GAPS-AUDIT.md)

## XZ · опыты и сборка

38 образов из патчей и 34 сборки из исходников совпали с оригиналами побайтно. **XZ · 16 декабря 2026**. Два режима записи Open Gate и 17 общих LUT. [CAM] Предыдущие серии JPEG и MOV на XZ. [UNI] Итоговые таблицы ZC3 и CAL VIDEO V5.

[Запись и PLAY](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.ru.md) · [Замеры JPEG и MOV](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.ru.md) · [Меню и тесты CAL](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.ru.md)

Также восстановлены [заметки о загрузчике NKA1](https://github.com/n510z/z50-apps-menu/blob/main/docs/01-nka-format-and-loader.md) и [ранние опыты Linux](https://github.com/n510z/z50-linux/blob/main/EARLY.ru.md). Прежние числа ниже относятся к первому срезу XM.

Коллекция `github` собрана 05–07.12.2026. За 9 дней после этого рабочая папка [`Z:\proshivka`](README.ru.md) выросла на
десятки гигабайт: новые сборки эмулятора S168–S239, Open Gate до 4096×2560, платформа SD-дополнений с LUT
(прошивки WO…XM), Linux v3d → v4 → v32 → 33A/33B/33B.2 → SEGA/SEGA2/RETRO3 со звуком и эмуляторами
приставок. Кроме того, при сверке выяснилось, что часть **старых** материалов (до 07.12) в `github` так и не
попала. Исходные скрипты первого среза XM не воспроизводят последующие изменения XZ.
[tools/assemble-github2.ps1](tools/assemble-github2.ps1), [tools/assemble-releases.ps1](tools/assemble-releases.ps1).

## 1. Новое после 07.12 — что получили и куда положено

| Тема | Что нового получено (статус) | Где в github2 |
|---|---|---|
| **Эмулятор** | S168–S239: интерактивное MENU, запись валидных MOV 1080p/4K/OG 3216×2160 реальной прошивкой (S169 `[QEMU]`), модель MIPU Real-LUT и конвертер `.cube` (S170), виртуальный объектив и FTZ (S176–S178), Live View и запись на виртуальную SD (S179–S189), 4K25 и OG 3840×2560 (S190–S199), 4176×2784 25p и UHD 40p в QEMU (S200–S225), IIP-очередь 4096 (S229–S231) | [`z50-qemu-emulator/workspace-2026-12-16/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) (S*-STATUS-RU.md, docs, tools, reports, исходники), `patches/qemu-overlay-2026-12-15/`, `patches/models-2026-12-15/` |
| Эмулятор под Windows | готовый `qemu-system-arm.exe` 15.12 + DLL + `run-live-camera.ps1` | [`releases/emulator-windows/`](releases/emulator-windows/) |
| **Open Gate** | `[CAM]` В тесте WV по USB [декодированы 663 кадра](../docs/dec2026/30-Z50-S238-WV-4096-RU.md) 4096×2304 25p до защитной остановки на 26,52 с. Для DSC_0059 [948 кадров за 37,92 с](../docs/dec2026/32-Z50-OG30-HISTORY-RU.md) посчитаны по индексу MOV без полного декодирования. В меню XZ вариантов 4096 нет. | [XZ](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.ru.md) |
| **SD-дополнения и LUT** | новая платформа: `MODxx.Z50`, `.Z3D/.D4P/.H32/.NKC/.GDE/.NKA/.NES`; **LUT меняет цвет в записанном MOV** (WS `[CAM]`); дефекты WY (IR), OG30, полоса в Play | **новый репозиторий** [`z50-sd-mods/`](https://github.com/n510z/z50-sd-mods) (исходники 28 сборок, документы), образы — [`releases/firmware/`](releases/firmware/), файлы карты — [`releases/luts-and-sd-addons/`](releases/luts-and-sd-addons/) |
| **Linux** | v3d/v4: быстрые C-интерфейсы, плеер z50play4k, IIP-воспроизведение, загрузка ~1 мин; **звук**: кодек WM8962 через SIO6, PLL3, HDMAC1 (исследован), звук SNES с временным pcm33 в ОЗУ; выключение через EX-MCU; 33A/33B (ядро с DMA)/33B.2 (колесо громкости); SEGA/SEGA2/RETRO3 (PicoDrive, FCEUmm, Snes9x) | [`z50-linux/src-linux4-stageB2/`](https://github.com/n510z/z50-linux/tree/main/src-linux4-stageB2) (актуальное дерево), `src-linux4-v32/`, `src-linux4-stageA|B/`, `research-2026-12/` (linux3 docs 01–31, linux2-r103, runs, sega-логи, audio-hw-stock), `docs/dec2026/` |
| Linux | 33B.2 + RETRO3. В исходном ZIP девять файлов. Для чистой карты нужны ещё DESK3D.SFS и MEDIA3D.SFS. [Проверить 11 файлов](https://github.com/n510z/z50-linux/blob/main/README.ru.md). | [SFS](releases/linux/desktop-layers-33B2) |
| USB-управление камерой | `z50_remote.py`, `livecore.py`, fwpatch `log156.c`, PTP-монитор XL | [`z50-firmware-re/mv10-workspace/apps/`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/apps) |
| Состояние проекта | память экспериментов, указатель S1–S239, дорожная карта, сводки владельца `final.txt`/`final2.txt` | [`project-state-2026-12-16/`](project-state-2026-12-16/) |

## 2. Старые пробелы (существовали ещё до 07.12)

| Пробел в github | Что было на диске | Где теперь |
|---|---|---|
| В TIMELINE серии S113–S125 и S132–S153 «отсутствуют в журналах» | указатель [`11-Z50-STAGES-RU.md`](project-state-2026-12-16/11-Z50-STAGES-RU.md) теперь даёт для 35 из этих номеров строки со ссылками на первичные источники (журналы [`mv10/docs`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs), [`emulator/reports`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/reports)) | [`project-state-2026-12-16/11-Z50-STAGES-RU.md`](project-state-2026-12-16/11-Z50-STAGES-RU.md) |
| S157, S162, S164–S166 «только сырые журналы» | разобраны в `mv10/docs/24-…S161`, `28-ITOG-20-11`, `33-EXMCU-COSIM…`, `reports/s166-pdaf-gen-probe.json` | [`z50-firmware-re/mv10-workspace/docs/`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs), [`z50-qemu-emulator/workspace-2026-12-16/reports/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/reports) |
| Хроника эмулятора доведена до S167 (23.11); статусы `S158/S159/S167-STATUS-RU.md` не входили | все `S158…S230-STATUS-RU.md` | [`z50-qemu-emulator/workspace-2026-12-16/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) |
| Оверлей QEMU в [`patches/`](../patches/) — версия ноября (display.c 241 КБ, 9 файлов) | версия 15.12: display.c 325 КБ + модели h264, iip-video, jpeg, lens, lens-dma, mipu-lut, readout, m3-ipcu, jdsdisp, isp-stats, usb-idle | [`z50-qemu-emulator/patches/qemu-overlay-2026-12-15/`](https://github.com/n510z/z50-qemu-emulator/tree/main/patches/qemu-overlay-2026-12-15), `models-2026-12-15/` |
| [`emulator/docs`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/docs) (106 документов: S1–S108, IMP-2000, покрытие 11.12, V11, Open-Gate roadmap…) — в github только переведённый отбор | все исходные документы | [`z50-qemu-emulator/workspace-2026-12-16/docs/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/docs) |
| [`mv10/docs`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs) (50 документов: LCD, USB, ARM926, SAPP, кодер, EX-MCU co-sim, S161) и `mv10/*.md` (ARM926-BT-LAB, DEV-GUIDE, GAMEPAD-8BITDO, REPORT-EXPEED6-HARDWARE) — не входили | все | [`z50-firmware-re/mv10-workspace/`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace) |
| Серии исследований [`isledovania/2026-11-24…2026-12-06`](workspace-archive/isledovania/README.ru.md) — в github только итоговые документы (переведённые) | 793 исходных документа раундов (Socionext-LCD, GitHub-раунды, LUT/OG round2, CPU/FPU, emu-sources, linux-plan, menu-ext, perf, video-playback, DSP, GEVG, UI-speed) + [`2026-12-07-Z50-CAMERA-UI-FAST-PATHS-RU.md`](workspace-archive/isledovania/2026-12-07-Z50-CAMERA-UI-FAST-PATHS-RU.md) (не входил вовсе) | [`workspace-archive/isledovania/`](workspace-archive/isledovania/) |
| История Linux r1–r102 (`линукс`) — 483 документа не входили | все текстовые документы и малые улики ≤1 МБ | [`workspace-archive/linux-r1-r102/`](workspace-archive/linux-r1-r102/) |
| `linux2` (r103-ui) — 31 документ не входил | дерево с документами | [`z50-linux/research-2026-12/linux2-r103/`](https://github.com/n510z/z50-linux/tree/main/research-2026-12/linux2-r103) |
| [`firewere/docs`](workspace-archive/firewere-docs/) (12), `zf-research` (61), `z50-work`, `from-c-desktop` | документы и скрипты | [`workspace-archive/`](workspace-archive/) |
| Релизы: в github только `make_release.py` и описания, самих файлов не было | готовые карты и образы | [`releases/`](releases/) |

## 3. Что сознательно НЕ включено

- Стоковая прошивка Nikon (`Z_50_0260.bin`, `Z_30_0120.bin`, Z6) и извлечённые стоковые EG — берутся с сайта Nikon.
- Коммерческие ROM игр (Super Mario World, Sonic и т. д.), папки `ROMS`; включён только собственный `SCROLL.NES`.
- Личные данные карты: `Z50LINUX/` (пароли Wi-Fi, пары Bluetooth, домашний образ), `card-backup`, `DCIM`.
- Сторонние зеркала: [`mv10/sources`](nikon-research-landscape/docs/sources-mirror-index.ru.md) (245 тыс. файлов GitHub-проектов, 5,5 ГБ), `mv10/external` (8,8 ГБ),
  `socionext-docs` (PDF производителя), `tron-forum-extra` — у них свои лицензии; список источников остаётся в
  [nikon-research-landscape](nikon-research-landscape/README.ru.md).
- Кеши и временные сборки (`.build`, `work`, `output` промежуточных сборок, `__pycache__`), файлы видео
  (MOV/MP4 с камеры — кроме двух коротких роликов владельца `workspace-archive/owner-videos/`), файлы > 5 МБ в
  деревьях исходников (> 2 МБ в исследованиях). Большие улики остаются в рабочей папке.

## 4. Что остаётся открытым (на 16.12.2026)

- [YA](https://github.com/n510z/z50-sd-mods/blob/main/experiments/ya-isp/README.ru.md). Воспроизведено ожидание XZ, проверен повтор после позднего старта ISP. Автор подтвердил проверку YA на Nikon Z50. Время холодного старта на камере отдельно не измерялось в этом тесте.

- **XZ**. Требуются новая запись V5, проверка цвета ZC3, мигания LCD и нижних строк OG30.
- **Open Gate**: ранний STOP 4096×2560 (очередь IIP), 4176×2784 и UHD 40p — только QEMU/LV; 10-минутные дубли
  не сделаны; полный охват матрицы в 4096×2560 не измерен; длительные дубли 4096 не входят в XZ. Два режима XZ и их проверки описаны в [инструкции](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.ru.md).
- **Linux**: RETRO3 и 33B.2 на камере не ставились; полный темп SNES со звуком не достигнут; передача звука по HDMAC1-DMA, ALSA, Bluetooth-аудио, HDMI и съёмка с сенсора в этом комплекте не подтверждены.
- **Эмулятор**: звук моделируется тишиной; длительности и нагрузка IIP — модель, не камера.

## 5. Инструкции и сборка до XM включительно

Новую серию до XZ проверяли отдельно. [Результаты 38 и 34 сборок](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/REBUILD-REPORT.md).

- Карта документации — [DOCS-MAP.ru.md](DOCS-MAP.ru.md); в каждом пополненном репозитории `GUIDE` (инструкция) и `DOCS-INDEX`
  (все документы по темам), на русском и английском: z50-sd-mods, z50-open-gate, z50-linux, z50-qemu-emulator, z50-firmware-re (только каталог).
- Сборка прошивки — [z50-sd-mods/FIRMWARE-BUILD.ru.md](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.ru.md) и инструмент `z50-sd-mods/tools/z50fw/z50fw.py`:
  27 сборок WE…XM восстанавливаются из стоковой прошивки патчами (только наши байты, ~700 КБ) побайтно; свои сборки — по рецепту;
  все 23 исходных сборщика WP…XM пересобраны из github2 с совпадением SHA-256 ([REBUILD-REPORT](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/REBUILD-REPORT.md)).
- Добавлен недостававший входной файл сборщиков WP…WW: `z50-sd-mods/builds/sd-menu-mod/out/Z50-MOD-card.zip` (только файлы карты).
