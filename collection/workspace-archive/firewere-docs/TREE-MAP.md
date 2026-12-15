# TREE-MAP — как дерево отображается на адресное пространство EG

Образ: декодированный EG Z50 C2.60, base `0x10020000` (смещение файла = адрес − 0x10020000).
Код: `0x10020000–0x10560000` и `0x119e0000–0x11c00000`; таблицы/данные между ними;
строки до `0x11e0xxxx` [S, плотность `bx lr`].

Разрешение модуля для функции (tools/import_ghidra.py):
1. **микро-диапазоны** — точные зоны из верифицированных сессий (46 записей);
2. **префикс адреса** `0xXXXX` — модульные кластеры (96 записей);
3. иначе — `modules/gen/0xXXXX` (честная генерика).

## Верхний уровень

| Каталог | Регионы адресов | Что там |
|---|---|---|
| `firmware/auto/kernel/` | 0x1002–0x1005 | ядро T-Kernel (обёртки, объекты), старт образа |
| `firmware/auto/lib/` | 0x1017 (+микро: heap/libc/cache/fileapi) | libc, кэш-операции, файловый API, efiutils (String, LinkedList, Unaligned, DevicePath) |
| `firmware/auto/core/` | 0x100e, 0x102f | runtime-стабы диспетчеров, буферы, настройки, бут-регистратор |
| `firmware/auto/drivers/` | 0x1010/0x1011, 0x11a0+, 0x119e | сенсор, TG, RAW, ресайзер, IMP, GPIO, shutter, lens, SD, SoC-драйверы (I2C/UART/IPCU/CGN/AIC) |
| `firmware/auto/services/` | 0x1006–0x1054 | capture, videopipe, movie, muxer, PTP, HDMI/display, storage, settings, network, lifeshare, playback, UI… |
| `firmware/auto/wireless/` | 0x11aa–0x11b9 | wlanapi, RBN, wfa, client/server-стек |
| `firmware/auto/modules/gen/` | прочие | кластеры без верификации |
| `firmware/src/` | — | курированные модули (чистый C по контрактам) |
| `firmware/include/` | — | заголовки: MMIO, T-Kernel, структуры |

## Верифицированные микро-диапазоны (приоритет над префиксами)

| Диапазон | Модуль | Обоснование |
|---|---|---|
| 0x10268000–0x1026a000 | services/hdmi | INT132/133 диспетчеры 0x2016-блока [Q S111] |
| 0x10115000–0x10117000 | drivers/videopipe | писатели T1/T2/RAW/конфиг [Q/S] |
| 0x100e1000–0x100e3000 | services/imp | IMP job service [S] |
| 0x100e3800–0x100e4000 | core/runtime-stubs | стабы 0x100e3f36/0x100e3f44/0x100e3fbe [S] |
| 0x10069000–0x1006a000 | drivers/sensor | serial ch8 FIFO 0x1006990c [S] |
| 0x1010d000–0x1010e000 | drivers/sensor | вход запроса режима 0x1010d050 [S] |
| 0x1011b000–0x1011c000 | drivers/sensor | blob2-селектор, копия 0x50 из блоба [S] |
| 0x102e3000–0x102e4000 | lib/fileapi | FAT/SD API [S] |
| 0x102f8000–0x102f9000 | boot/registrar | бут-регистратор 0x102f8904 [S/Q v10] |
| 0x10328000–0x10329000 | services/ptp | суб-команды 94FD/FE/FF [К] |
| 0x10419000–0x1041a000 | services/ptp | транспорт PTP [S] |
| 0x102c2000–0x102c3000 | services/muxer | MOV-муксер, colr/gama/pasp [Q] |
| 0x101db000–0x101db100 | lib/cache | cache clean/inval/clean_inval [U] |
| 0x10172200–0x10172400 | lib/heap | malloc/free/heap_alloc_core [U] |
| 0x10172f00–0x10173060 | lib/libc | memcpy/memset [U] |
| 0x100bc000–0x100bd000 | services/imp | расчёт тайлов 0x100bc20a [S] |
| 0x10168000–0x10169000 | services/display | прямоугольники LV [К S105/S106] |
| 0x101e5000–0x101e6000 | services/kept-data | KeptData (open-gate-symbols.json) |
| … | см. symbols/modules.json | всего 46 зон |

## Данные (не функции)

Таблицы лежат в `0x10560000–0x119e0000`: ресайзер T1/T2/T3 (`0x1136e4dc/0x1136e564/0x1136e828`),
пулы буферов `0x1136a958`, маски юнитов `0x11368a68`, размеры видео `0x1136b184`,
post-ISP `0x113691e0–80`, PTP-операции `0x11387fe0`, суб-команды `0x1138a154`,
режимы кодера `0x106459cc`, шаблоны муксера `0x10645906/0x10645969`,
таблица запросов сенсора `0x119a9f2e`, DeviceInfo `0x11df7140+`.
Структуры полей — в `firmware/include/fw/*.h`.

## Курированный слой (firmware/src)

| Файл | Контракт | Доказательство |
|---|---|---|
| kernel/tk_syscalls.c | таблица svc-обёрток (61) | tkernel-svc-wrappers.json [U/S] |
| lib/mem.c | memcpy/memset/кэш | декомпилят 0x10172fb4/0x10173018/0x101db0xx [U] |
| lib/fileapi.c | open/write/close | 0x102e3642/0x102924fa/0x102e36d2 [S] |
| drivers/sensor_mode.c | цепочка выбора режима + ch8 | §6.1 [К S22/S46/S48–S50] |
| drivers/resizer.c | применение T1/T2, законы шагов | §8 [К/Q] |
| services/ptp_debug.c | 94FD/FE/FF, whitelist, гейт | §11 [К] |
| services/movie_rec.c | старт/стоп, dual-IMP, муксер | §7/§10 [К/Q/S] |
| services/capture_fsm.c | FSM, завершение кадра | §7 п.9 [S/Q] |
| boot/boot.c | регистратор групп | 0x102f8904 [S/Q v10] |
