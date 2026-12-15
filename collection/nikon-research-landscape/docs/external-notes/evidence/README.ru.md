# evidence — указатель на таблицы-доказательства

[English version](README.md)

Семнадцать текстовых таблиц-доказательств по заводской прошивке Z50 (и соседним камерам
для сравнения) хранятся в соседнем репозитории
[z50-firmware-re, папка `evidence/`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/README.ru.md);
раньше здесь лежала их копия, она удалена как дубликат. Там же — скрипты, которыми
таблицы получены: [`tools/evidence-tools/`](https://github.com/n510z/z50-firmware-re/blob/main/tools/evidence-tools/README.ru.md).
Состав таблиц:

| Таблица | Что содержит | Метка |
|---|---|---|
| [arm926-ipcu-command-map.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/arm926-ipcu-command-map.txt) | 115 команд диспетчера IPCU ядра ARM926: группа/код, слова сообщения и ответ; исполнено в Unicorn | [UNI] |
| [arm926-ipcu-handlers.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/arm926-ipcu-handlers.txt) | дизассемблировка всех 115 обработчиков IPCU | [STATIC] |
| [cp15-register-reads.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/cp15-register-reads.txt) | счётчики инструкций `MRC p15` по регистрам (MPIDR, SCTLR, ACTLR, CNTFRQ…) | [STATIC] |
| [irq-name-table-z50-z6-z30.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/irq-name-table-z50-z6-z30.txt) | таблицы имён прерываний GIC трёх камер: Z50, Z6, Z30 | [STATIC] |
| [irq-name-table-z8-expeed7.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/irq-name-table-z8-expeed7.txt) | таблица имён прерываний Z8 (EXPEED 7) для сравнения поколений SoC | [STATIC] |
| [m10v-sdk-vs-z50-common-identifiers.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/m10v-sdk-vs-z50-common-identifiers.txt) | идентификаторы, общие для образа Z50 и публичного SDK Socionext m10v | [STATIC] + [SDK] |
| [z50-arm926-bt-adr-xrefs.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-arm926-bt-adr-xrefs.txt) | PC-относительные ссылки на строки BT-стека ARM926 | [STATIC] |
| [z50-arm926-bt-string-xrefs.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-arm926-bt-string-xrefs.txt) | те же строки с литерал-пулами; строка чипа BCM4345C0 | [STATIC] |
| [z50-arm926-cam-codes.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-arm926-cam-codes.txt) | расшифровка кодов `CAM_*` (BT-менеджмент, SPP, FTP, BLE/GATT, события) | [UNI] |
| [z50-boot-sequence.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-boot-sequence.txt) | разбор старта EG: вход 0x10020000, настройка SCTLR/ACTLR/VBAR, стеки по MPIDR | [STATIC] |
| [z50-cp15-boot-disasm.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-cp15-boot-disasm.txt) | дизассемблировка участков вокруг чтений CBAR, CNTFRQ, ACTLR | [STATIC] |
| [z50-eg-arm926-ch2-callers.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-eg-arm926-ch2-callers.txt) | обёртка IPCU-канала 2 (0x1030cc1c) и все её вызовы из кода EG | [STATIC] |
| [z50-eg-bt-event-handlers.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-eg-bt-event-handlers.txt) | регистрации обработчиков событий BT в EG (коды 0x4000–0x510c) | [STATIC] |
| [z50-eg-bt-wrapper-callers.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-eg-bt-wrapper-callers.txt) | для каждой команды канала 2 — обёртка EG и её вызывающий адрес | [STATIC] |
| [z50-eg-bt-wrappers-ch6.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-eg-bt-wrappers-ch6.txt) | обёртки EG, отправляющие IPCU по каналу 6 (Bluetooth CAM API) | [STATIC] |
| [z50-egl-entry-table.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-egl-entry-table.txt) | таблица «имя → функция» EGL (41 вход) | [STATIC] |
| [z50-openvg-egl-entry-table.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-openvg-egl-entry-table.txt) | таблица «имя → функция» OpenVG/VGU (111 входов) | [STATIC] |

Скрипты этого репозитория, которыми таблицы здесь получались раньше, — в папке
[`evidence-scripts/`](../evidence-scripts/); разбор «что из этого следует» — в
[z50-firmware-re/docs/evidence-tables](https://github.com/n510z/z50-firmware-re/blob/main/docs/evidence-tables.ru.md).

## Первоисточники

- workspace: [`mv10/evidence`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/evidence) — оригиналы таблиц (ноябрь 2026); канонические
  копии — в репозитории z50-firmware-re.
