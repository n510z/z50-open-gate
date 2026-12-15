# 07. Внешние репозитории: что из присланных ссылок применимо к Z50 (2026-12-11)

## Исходные условия
- Пользователь прислал 27 ссылок. Их разобрал субагент; полная таблица вердиктов — `Z:\proshivka\mv10\external\INDEX.md`.
- Все репозитории считаются недоверенными данными: ничего не собиралось и не запускалось, файлы только читались.
- git и gh на машине нет, поэтому репозитории скачаны zip-архивами с codeload.github.com по закреплённым в ссылках коммитам. Во всех трёх случаях закреплённый коммит совпадает с HEAD ветки по умолчанию.

## Итог триажа
| Вердикт | Репозитории |
|---|---|
| **Релевантен, скачан** | `ijigen/fpSup` (SIGMA fp, SoC XZ01 = Socionext Milbeaut), `Maxwooow/Ricoh-GRMod` (Ricoh GR III/IIIx/IV, GR ENGINE) |
| Методика, скачан | `lostmaguss/zrno-g10` (Canon G10, DIGIC 4 через CHDK) |
| Слабое «может быть», не скачан | `openhisilicon/HIVIEW` (HiSilicon, другой SoC); `necessary-nu/qemu` (зеркало upstream QEMU; из камерных SoC только штатный `hw/arm/digic.c`) |
| Нерелевантны | остальные 22: Broadcom PHY, нейронаука, SAP ABAP, игры, сетевой стек и т. д. |

## Где лежит
| Репозиторий | Путь на Z: | Коммит | Объём | Лицензия |
|---|---|---|---|---|
| Ricoh-GRMod | `Z:\proshivka\mv10\external\Maxwooow__Ricoh-GRMod\Ricoh-GRMod-e28181f3…\` | `e28181f32d49` | 1377 файлов, 29.8 MB | GPL-2.0 |
| fpSup (исходники и заметки) | `Z:\proshivka\mv10\external\ijigen__fpSup\subset-raw\` | `f3b6b5fed9db` | 3959 файлов | в корне лицензии нет, у `fpSup/` свои LICENSE/NOTICE |
| fpSup (полный архив) | `Z:\proshivka\mv10\external\_zips\ijigen__fpSup-f3b6b5fed9db.zip` | тот же | загрузка оборвалась на 2.44 GB (17:25); архив неполный, без центрального каталога, распаковать нельзя. Всё нужное есть в `subset-raw` | — |
| zrno-g10 | `Z:\proshivka\mv10\external\lostmaguss__zrno-g10\zrno-g10-aac23e96…\` | `aac23e96c4da` | 382 файла, 23.9 MB | GPL-2.0 |

## Что применимо к Z50

### 1. SIGMA fp (fpSup): SoC XZ01 = Socionext Milbeaut — ближайший к Z50 открыто изученный чип
- Ядро класса Cortex-A7, код ARM+Thumb (компилятор IAR), RTOS в стиле µITRON (eSOL) и два сопроцессора ARM926. Это та же линия, что EXPEED 6 и M10V из [`mv10\sources`](../../collection/nikon-research-landscape/docs/sources-mirror-index.ru.md).
- Полезные заметки:
  - `research\firmware\notes\FIRMWARE_INVENTORY.md`, `FORMAT.md` — формат прошивки: секции с суммой байтов, таблица `@DFI`, сжатие LZSS;
  - `CPU_GLOBAL_CONFIG.md` — диспетчер IRQ (таблица обработчиков в RAM `0xC30000AC + n*4`), таблица страниц, функции обслуживания кэша;
  - `SECURITY.md` — методика поиска проверки подписи.
- **Применение:**
  - сравнить их диспетчер IRQ с нашим, особенно для честной модели ISP IRQ 94..98;
  - сверить с их картой ISP-блоков, какие блоки дают покадровые статусы.
- **Ограничение:** адреса регистров ISP у fp (`0x30xxxxxx`) не совпадают с Z50 (`0x2006xxxx`). Переносить можно имена блоков и принципы, адреса — нет. Строк EXIU, IPCU и HDMAC в репозитории нет.

### 2. Исполнение отдельных функций прошивки в Unicorn (fpSup и GRMod)
- fpSup: `.claude\skills\fp-unicorn-emulation\SKILL.md`, `fpSup\fp_usb_shell\test_loader_hook.py`.
- GRMod: `tools\gr4v121\handnight\sim.py`.
- У нас тот же подход уже есть (diffexec, тесты open-gate на Unicorn). Их заглушки ядра RTOS можно сравнить с нашими и перенять недостающее.

### 3. Ricoh GR IV: SMP T-Kernel на Cortex-A9
- Адреса `tk_*` перечислены в `tools\gr4v121\handnight\mfmod.c` (строки около 117–130).
- Z50 тоже работает на T-Kernel (S26–S27: `tk_cre_tsk`, `tk_sta_tsk`, TA_ONAME). Это готовый образец набора системных вызовов для логгер-задач и диагностики. Сверить с `m10v_ca7_rtos\target\cpu_tkernel` и с [`research/TKERNEL-S27-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/research/TKERNEL-S27-RU.md).

### 4. USB-шелл поверх штатного PTP (fpSup)
- `fpSup\fp_usb_shell\README.md`: патч из 7 слов прошивки, три endpoint'а (чтение, запись, вызов).
- У нас аналог — S70R (FEE0/FEE1/FEE2, только чтение, работает только в видео-режиме). Их схема — образец для будущего, тоже ограниченного видео-режимом, вызова функций. Сейчас камера только читается, и это не меняется без отдельного решения пользователя.

### 5. Перенос патчей между версиями прошивки (GRMod)
- `tools\port\` — перенос по картам адресов.
- `core\src\fw\container.ts` — контейнер GR (LZ, сумма слов = 0).
- Пригодится при переносе наших патчей Z50 на Z30 и Z fc: у нас есть Ghidra-сопоставление функций B (`reports/server-research/b`).

### 6. Сенсоры Sony (fpSup)
- `research\imaging-hw\notes\SENSOR_REGISTER_DECODE.md` и `research\imx410\notes\*` — разбор I²C-таблиц режимов IMX410; частоту кадров задаёт VMAX.
- Для Z50 (кадры ch8 `81 hi lo data`, S47–S48) это подсказка, как читать регистры кадровой развёртки в журнале S48.

### 7. zrno-g10 (методика)
- Зонды регистров цветового блока через USB, хостовые тесты, перехват конвейера проявки. Можно перенять для проверки ISP-моделей, но сам чип другой (DIGIC 4).

## Открытые задачи
- Полный архив fpSup не докачан (2.44 GB из ~15.4). Перезапускать только по просьбе пользователя.
- Сделано в S172j (см. 05/06): карта IRQ Z50 (`s172-tools/z50_irqmap.json`), реестр SDES `0xc1806be0`, счётчики ISR в эмуляторе, профиль `lv-state` дополнен GIC и SDES. Осталось снять профиль на камере.
