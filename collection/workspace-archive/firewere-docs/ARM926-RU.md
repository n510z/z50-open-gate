# ARM926 — прошивка второго процессора внутри EG

Дата: 2026-11-09. Найдено опытом E-04 ([TYPING-B1-RU.md](TYPING-B1-RU.md) §4e,
[EMU-EXPERIMENTS-RU.md](EMU-EXPERIMENTS-RU.md) §2.5).

## 1. Что это

В образе EG (база 0x10020000) по адресам **0x119ec030–0x11c32ef0** (0x246ec0 Б,
2,3 МБ) лежит прошивка второго процессора **ARM926EJ-S** (ARMv5TEJ). Главный CPU
(Cortex-A, T-Kernel) её не исполняет, а копирует и запускает:

```
задача 0x102f9874 (создаётся в 0x102f98ec, флаг "AM926EF" 0xc1d49418):
  copy(0xc1000000, 0x119ec030, *(u32*)0x11c32ef0)   ; 0x101c364e, 0x246ec0 Б
  copy(0x04008000, 0x119ec030, 0x40)                ; векторы в загрузочную SRAM ARM926
  set_flg(AM926EF, 1); ресурс 0xe8 (снятие сброса 0x101d961c / 0x101d9616)
```

Доказательства [S]:
- таблица векторов ARM по 0x119ec030: `ldr pc,[pc,#0x18]` ×5, `b .`, литералы
  reset `0xc1000060`, обработчики `0xc11035f0…0xc11041a0`;
- строки `Booted ARM926 Firmware[Ver.%02u.%02u.%02u].`,
  `**** !! ARM926 exception !! ****`, `Arm926IpcuService.c`,
  `CArm926IpcuService_SendToTheOther`;
- собственные драйверы: `SdDriver.c`, `GpioDriver.c`, `I2cDriver.c`,
  `UartDriver.c`, `AUartDriver.c`, `CgnDriver.c`, `IpcuDriver.c`,
  `LsiTopDriver.c`, `ExsTopDriver.c`;
- в эмуляторе (QEMU, стоковая C2.60) главный CPU этот код не исполняет; память
  области равна образу байт в байт (`tools/e04_island_probe.py`).

**Назначение [S]:** ARM926 — процессор связи. Он ведёт чип Murata Type 1MW
(Broadcom/Cypress BCM43455: Wi-Fi 802.11ac + Bluetooth 4.2/LE) по SDIO и UART,
несёт стек Bluetooth (BR/EDR + LE, GATT, SPP, iAP), TCP/IP (matrixNET),
DHCP-клиент/сервер, mDNS, WPS, тестовые утилиты (iperf, Wi-Fi Alliance Sigma DUT),
а с главным CPU общается через IPCU (§8). Это и есть SnapBridge/Wi-Fi камеры.

## 2. Состав блоба

| Линк ARM926 | Образ EG | Что | Код |
|---|---|---|---|
| 0xc1000000–0xc110c000 | 0x119ec030–0x11af8030 | **собственно прошивка ARM926** — 6 262 функции, 73 модуля (§6) | ARM + Thumb-1 |
| 0xc110c000–0xc110cf94 | 0x11af8030–0x11af8fc4 | данные ARM926 | |
| 0xc110cf94–0xc1227780 | 0x11af8fc4–0x11c137b0 | **груз для чипа BCM43455** (§7): патч BT, два образа Wi-Fi, NVRAM | Thumb-2 (Cortex-M3 / Cortex-R4) |
| 0xc1227780–0xc1246ec0 | 0x11c137b0–0x11c32ef0 | строки и таблицы ARM926 | |

Участок Thumb-2 — не «третье ядро камеры», а прошивки, которые ARM926 загружает
в беспроводной чип. Поэтому прежние 1 030 «вызовов в 0xc0e1…0xc0ff» — это вызовы
образов Wi-Fi в **ПЗУ чипа** (адреса 0x414…0x1536aa), посчитанные от неверной базы.

## 3. Отдельная программа Гидры

| | |
|---|---|
| вход | `arm926.bin` = байты блоба (`tools/arm926/prep_arm926.py`) |
| язык | `ARM:LE:32:v7`, база `0xc1000000` (v7 — надмножество; на v5t Гидра не разбирает Thumb-2 груз и анализ висел больше часа; с v7 — 256 с) |
| сид | `tools/ghidra-server/Z50Arm926Seed.java`: ARM-входы (векторы, E92D-прологи) в ARM-режиме ПЕРВЫМИ, затем Thumb-входы атласа, пересчитанные `link = addr − 0x119ec030 + 0xc1000000` |
| анализ | + Decompiler Parameter ID (`Z50ParamIdOn.java`) |
| экспорт | `Z50VarArgs.java` (variadic), `Z50FullExport.java` |
| дерево | `python tools/import_ghidra.py --fresh --target arm926 --export-dir <export>` → `firmware/auto-arm926/`, `firmware/protos-arm926/`, `firmware/INDEX-arm926.csv` |
| модули/имена | `symbols/modules-arm926.json` (диапазоны + груз), `symbols/symbols-arm926.json` (имена) |
| проверки | `Z50_TREE=arm926` для `gen_data_protos.py`, `cc_error_audit.py`, `arity_report.py` (пути с суффиксом `-arm926`) |

Импорт ARM926 оставляет только функции до конца кода `code_end` = 0xc110c000
(и достижимые из него вызовами — сейчас ни одной): 3 296 «функций» груза,
которые Гидра разобрала по чужой базе, в дерево не попадают. Функции на метках
switch (`switchD_X::caseD_Y` — пространство имён Гидры) получают плоское имя
`switchD_X_caseD_Y`.

Образец команды Гидры: `tools/arm926/run_arm926_ghidra.cmd`.

## 4. Результаты

**Дерево ARM926** `firmware/auto-arm926/`:

| Показатель | 2026-11-09, первый импорт | сейчас |
|---|---|---|
| функций | 9 558 | **6 359** (груз BCM43455 убран; +97 обработчиков IPCU из прогона v8) |
| модулей | 34 по 64 КБ (`arm926/0xc100`…) | **75 именованных** (`arm926/drv/SdDriver`, `arm926/bt/l2cap`, `arm926/app/cam_api`…) |
| имён функций | 0 | **309**: 78 вручную (IPCU, сокеты, загрузка прошивок чипа, assert, лог) + 65 по строкам открытых исходников + 12 по графу вызовов (§6) + 154 по таблицам команд IPCU (§8.1) |
| cc-check strict (500, seed 42) | 77,6 % | 88,6 % (выборка сменилась после переименования модулей) |
| cc-check strict, все файлы | — | **89,8 %** (5 709 из 6 359) |
| мест вызова, не совпадающих с определением | 0 | **0** |

Что подняло cc-check: строковые метки `s_…_c1xxxxxx` / `u_…` и `PTR_` на них
объявляются (`gen_data_protos.py`: `extern char s_…[]`), `DAT_x`, который
разыменовывается (`*DAT_x`), объявляется указателем `undefined1 *`, имена
`switchD_X::caseD_Y` сделаны идентификаторами. Остаток (52 из 500): 15 «expected
expression» (касты Гидры), 15 необъявленных `_FUN_`/`_LAB_`/`register0x…`,
11 разыменований слова, которое в файле не видно как указатель.

Общие правки генератора деклараций прогнаны и на **главном дереве**: strict
94,6 % → **94,8 %** (500, seed 42), ничего не сломалось.

## 5. Модули (`symbols/modules-arm926.json`)

| Группа | Функций | Модули (по строкам) |
|---|---|---|
| `drv` | 610 | SdDriver (SD0/SD1, SDIO к Wi-Fi), GpioDriver, I2cDriver, AUartDriver, UartDriver (HCI к BT), CgnDriver, IpcuDriver, LsiTopDriver, ExsTopDriver |
| `ipcu` | 15 | Arm926IpcuService (§8) |
| `app` | 276+ | CameraApi (обработчики сервисов IPCU), cam_status, **cam_api** (реализации команд сервиса 2), cam_api_core, shell, appcmn_netif |
| `bt` | 2 631 | aic_cam_api (`CAM_*`, `aic_api_rt_gatt.c`), os_ddb, gattdb, hdp, cmgrle, devid_sdp, spp, radiomgr, gatt_*, leatt, lel2cap, mele, phylink, hci, l2cap, me_con, me_sec, me_amp, me_if, rfcomm, sdp, chip_bcm4345 |
| `net` | 823 | TcpSocket, tasks, mdns_probe, ks_echod, dhcpc, dns, kstack_init, snmp_mib2, kstack, dhcpd, ubi_mdns_app, mdns_responder |
| `wlan` | 624 | wlanapi (`wlanapi_sys.c`), wlan_test, bcm_wl_iovar, bcm_fwload, bcm_fwload_tables, softap, wps, nvram_params |
| `os` | 270 | devtab, kernel_init, RBN (`RBN_*.c`), kernel, task_status |
| `test` | 396 | wfa_traffic, wfa_dut, wfa_dut_sta (Sigma DUT), iperf (два участка), iperf_compat, iperf_getopt (Settings + gnu_getopt) |
| `lib` | 557 | libc_stdio, libc |
| `sys` | 60 | startup_debug (векторы, reset, отладочные команды) |

Границы с якорем — по функции, ссылающейся на имя файла (`*.c`) или тег лога [S];
модули без якорей (`bt/stack_core`, `bt/stack_misc`, `os/kernel`, `lib/*`) — [H],
граница с точностью до окна 4 КБ. Доказательство каждого диапазона — поле
`evidence` в JSON.

## 6. Найденный готовый код (сверено в сети 2026-11-09)

| Модуль ARM926 | Открытый аналог | Польза |
|---|---|---|
| `test/wfa_*` (`wts\11ac\dut\wfa_dut.c`, `lib\wfa_tg.c`, `wfa_sock.c`, `wfa_wmmps.c`, `wfa_tlv.c`, `wfa_thr.c`) | Wi-Fi Test Suite Linux DUT (Wi-Fi Alliance, ISC; зеркало [chromiumos/third_party/Wi-FiTestSuite-Linux-DUT](https://chromium.googlesource.com/chromiumos/third_party/Wi-FiTestSuite-Linux-DUT/+/refs/heads/release-R99-14469.B/dut/)) | имена функций по совпадению строк |
| `test/iperf*` (`src\Client.c`, `Listener.c`, `Reporter.c`, `Server.c`, `PerfSocket.c`, `compat\Thread.c`) | iperf 2 (BSD-подобная лицензия) | то же |
| `test/iperf_getopt` | `src/gnu_getopt.c` + `src/Settings.cpp` из iperf 2.0.2 | имена/сигнатуры |
| груз `.hcd`, `chip_bcm4345` | формат Broadcom HCD (Linux `drivers/bluetooth/btbcm.c`: BCM4345C0 = 003.001.025) | разбор патча, команды HCI |
| `wlan/bcm_*`, `bcm_wl_iovar` | Linux brcmfmac / Broadcom DHD (протокол SDPCM/BCDC, iovar-имена) | смысл обмена ARM926 ↔ чип |
| образы Wi-Fi 7.45.244 | соседние сборки CYW43455 7.45.234/7.45.265 есть в пакетах Raspberry Pi / OpenWrt `cypress-firmware-43455-sdio` | сверка, не код |

Закрытые, кода в сети нет: стек Bluetooth (теги `MeCon`, `CMGRLE`, `LEATT`, обёртка
`CAM_*`/`AIC_*`, `jp.co.aicp`), TCP/IP **matrixNET** (TEPCO UQUEST, IPv6 Ready),
mDNS **UBI** (`ubi_mdns_*`), ОС под обёрткой `RBN_*`.

**Скачано (2026-11-09)** в `third_party/` (происхождение, хэши, лицензии —
`third_party/README-ARM926-SOURCES.md`):
- `iperf-2.0.2/` — ровно та версия, что в камере (строка `iperf version 2.0.2
  (03 May 2005) single threaded` 0xc12277c6); архив Debian snapshot, SHA1 сверен;
- `wifi-test-suite-linux-dut/` — GitHub Wi-FiTestSuite/Wi-FiTestSuite-Linux-DUT (master;
  в камере более старая сборка «WTS 11ac»).

**Имена по исходникам** — `python tools/arm926/name_from_sources.py <arm926.bin>`:
строковые литералы функций исходника (и глобальные `const char x[]` iperf из
`src/Locale.c`) сравниваются со строками функций дерева ARM926. Имя ставится
при ≥ 2 общих редких строках [S] или одной длинной строке, уникальной для
функции исходника [H]; ничьи и повторные имена отбрасываются, ручные имена не
трогаются. Итог: **65 имён** (Wi-Fi Test Suite 54, iperf 11; 16 [S], 49 [H]),
отчёт `build/arm926-source-match.json`, записи `origin: source-match` в
`symbols/symbols-arm926.json`. Примеры: `wfaSendBitrateData` 0xc10f5462 (7 строк),
`wfa_dut_init` 0xc10fd384 (6), `Client_Run` 0xc10fb00a, `reporter_printstats`
0xc10ffa98. Попутно уточнены границы модулей: iperf занимает и 0xc10ff800–0xc1100000,
а «getopt» 0xc10f2e00 — это `Settings.cpp` + `gnu_getopt.c` iperf (`test/iperf_getopt`).
Nikon перевёл iperf с C++ на C (`src\Client.c`), поэтому методы названы
`Класс_метод` (`Client_Run`).

**Имена по графу вызовов** — `python tools/arm926/name_by_callgraph.py` (после
`name_from_sources.py`, на импортированном дереве). От уже сопоставленных пар
(A в ARM926 ↔ S в исходнике): вызываемые A в `test/*` и вызываемые S в том же
проекте выстраиваются по порядку первого появления; названные пары — якоря,
отрезки равной длины между якорями сопоставляются по порядку; если якорь не на
месте — функция пропускается. Плюс правило единственного вызывающего. Защита от
сдвига: функция исходника ≥ 15 строк не отдаётся обёртке ARM926 < 0x20 Б.
Итог: **12 имён** [H], отчёт `build/arm926-callgraph-match.json`
(`origin: callgraph`). Проверено вручную: `int2BuffBigEndian` 0xc10f5c68
(4 байта старшим вперёд), `wfa_itime_diff` 0xc10f5c3c (разность sec/usec как в
`wfa_miscs.c`), `wfaSleepMilsec` 0xc10f544c, `byte_snprintf` 0xc10fd138 (единицы
'B'/'G'), `getsock_tcp_mss` 0xc10fffd2 (4 Б: без `TCP_MAXSEG` iperf возвращает 0).
Отброшено защитой: `Settings_Interpret` → 0xc10fd004 (это обёртка
`gnu_getopt_long`; сдвиг возник, пока парсер не понимал K&R-определения
`gnu_getopt*.c` — исправлено).

Почему имён по графу мало: Nikon встроил в iperf/WFA свои обвязки (вызовы в
`wlanapi`, `net/*` вне `test/*`), и у многих функций число вызываемых в ARM926 не
равно числу в исходнике — такие отрезки не сопоставляются (лучше без имени, чем
с неверным).

## 7. Груз для чипа BCM43455 (`tools/arm926/extract_payloads.py`)

| Файл (`build/arm926-payloads/`) | Линк ARM926 / EG | Куда грузится | Доказательство |
|---|---|---|---|
| `bt_patch_bcm4345c0.hcd` (0xfe45) | 0xc110cfb4 / 0x11af8fe4 | BT-ядро (Cortex-M3): Write_RAM 0x0d0200–0x0dcdc8 и 0x2177ec–0x21afa7, затем Launch_RAM | имя `BCM4345C0_003.001.025.0187.0364`, 328 HCI-записей; `BcmFw_GetBtPatch` 0xc10efef8 отдаёт (адрес, 0xfe45) |
| `wlan_43455c0_sta.bin` (0x84c91) | 0xc111ce9c / 0x11b08ecc | RAM Wi-Fi ядра (Cortex-R4) **0x198000** | `43455c0-roml/sdio-ag-idsup-idauth-wme-…`, 7.45.244 (408afbc CY), 2022-01-18 |
| `wlan_43455c0_apsta.bin` (0x852e6) | 0xc11a1b30 / 0x11b8db60 | то же, **0x198000** | `…-apcs-…-pktctx-…`, 2022-01-17 |
| `wlan_nvram_bcm943455wlsagb_Type1MW_Nikon_SAR_180319.txt` | 0xc1226e16 / 0x11c12e46 | NVRAM платы (106 переменных) | `NVRAMRev`, `boardtype=0x6e4`, `xtalfreq=37400` |

База 0x198000 [S]: из 3 724 литералов образа STA, попадающих в его диапазон,
1 819 указывают ровно на начало строки (для баз ±4 и 0x180000 — не больше 72);
у APSTA — 1 833 из 3 744. Оба образа зовут одно и то же ПЗУ чипа: 1 145 из ~1 165
целей вызовов ниже 0x198000 совпадают (самая частая — 0x3834, 816 раз).
Выбор образа — `BcmFw_GetWlanImage` 0xc10f2500: режим 1 → STA, 2 → APSTA
(точка доступа + клиент), 3 → внешний буфер.

Чтобы разобрать образ Wi-Fi в Гидре: Thumb-2, Cortex-R4 (`ARM:LE:32:v7`), база
0x198000; вызовы в ПЗУ останутся неразрешёнными (ПЗУ чипа в EG нет).

## 8. IPCU — протокол между главным CPU и ARM926

**Железо [H].** Блок IPCU 0 по адресу 0x04250000 (в адресах ARM926; ещё блоки
0x24061000 и 0x2c041000): 16 слов прерываний каналов `+0x80…+0xbc` (у главного CPU
таблица имён прерываний `IPCU_0…IPCU_15` по 0x105524b6), 8 почтовых ящиков по
0x80 Б (`+0x100…+0x480`), слово занятости ящиков `+0x900`. Регистры ящика
(номер слова, `IpcuDrv_RegAddr` 0xc1017f32):

| слово | смысл | ARM926 | главный CPU |
|---|---|---|---|
| 0 | владелец: запись `1<<src`, чтение назад = захват; 0 = освободить | `IpcuDrv_AcquireMailbox` 0xc1017b16 / `ReleaseMailbox` 0xc1017ba6 | 0x101bc19e / 0x101bc236 |
| 1 | режим `&7`: 0 — с подтверждением, 4 — асинхронно | `SetMode` 0xc1017bca | 0x101bc266 |
| 2 | отправить (1) | `Send` 0xc1017e0e | 0x101bc320 |
| 4 | маска каналов-получателей | `SetDest` 0xc1017be8 | 0x101bc27a |
| 5 / 0xc | подтверждение приёма / ответное подтверждение | `AckSet` 0xc1017e6a / `AckReply` 0xc1017ea0 | 0x101bc360 / 0x101bc38a |
| 0xe / 0xd | статус подтверждений / сброс | 0xc1017ed6 / 0xc1017efc | 0x101bc410 / 0x101bc420 |
| 0x10–0x18 | данные, до 9 слов | `WriteData` 0xc1017c58 / `ReadData` 0xc1017cd8 | 0x101bc2c8 / 0x101bc2f4 |

**Каналы [S/H]** (таблица ARM926 0xc123fd48; у главного CPU — константы в коде):

| Направление | синхронный запрос | асинхронный запрос | ответ | подтверждение отправителю |
|---|---|---|---|---|
| главный CPU → ARM926 (src 0) | канал 8 | канал 9 | ARM926 отвечает в канал 4 | каналы 0/1 |
| ARM926 → главный CPU (src 0xb) | канал 2 | канал 3 | главный CPU отвечает в канал 0xa | каналы 0xb/0xc |

**Сообщение — 8 слов:** `{seq, service 0..7, cmd, arg[4], sync}`. Сервер принимающей
стороны (ARM926: задачи `Arm926IpcuService_StartServers` 0xc1018842; главный CPU:
0x1030b4bc) зовёт `handler[service](cmd, &arg)` и при `sync=1` отвечает
**4 словами** `{seq, service, cmd, result}`; вызывающий ждёт ответ с тем же `seq`
в очереди своего канала. Объекты синхронизации одинаковы у обоих: флаги
`AM926EFS` (запросы) и `AM926EFR` (ответы), семафоры `AM926SR0…7`.

| | ARM926 | главный CPU |
|---|---|---|
| создать объекты | `Arm926IpcuService_CreateObjects` 0xc101861a | 0x1030b25c |
| инициализация | `Arm926IpcuService_Init` 0xc10187f8 (ресурс 0x152) | 0x1030b330 (ресурс 0x153) |
| прерывание | `Arm926IpcuService_Isr` 0xc1018690 | 0x1030b29e |
| отправка в ящик | `CArm926IpcuService_SendToTheOther` 0xc10189ac | 0x1030b38c |
| вызов сервиса | `Arm926IpcuService_Call` 0xc1018876 | 0x1030b402 |
| регистрация обработчика | `Arm926IpcuService_RegisterHandler` 0xc101886e | 0x1030b382 |

**Карта вызовов** — `python tools/arm926/ipcu_map.py <arm926.bin>` →
`build/ipcu-map.md`/`.json`. На 2026-11-09:
- главный CPU → ARM926: 25 мест, сервисы 0–7 (больше всего — 4 и 6 из `boot`
  0x102fb112…0x102fb698, это обёртки «Arm926Service»); обработчики ARM926 всех
  8 сервисов — в `arm926/app/CameraApi` (0xc1018ba0, 0xc1018cd4, 0xc1018db8,
  0xc1018c98, 0xc1019ba8…0xc1019bc6);
- ARM926 → главный CPU: 6 мест (сервисы 0, 2, 4, все асинхронные); обработчики
  главного CPU: сервис 0 — `boot` (0x102f9942, рядом с загрузчиком ARM926),
  2 — `services/storage` 0x1030bef4, 4 и 6 — `lib/fileapi` (0x102fb0c6, 0x102fb09c):
  ARM926 просит главный CPU о файловом доступе.

### 8.1 Сервисы и команды (2026-11-09)

Таблицы команд ARM926 разобраны (`ipcu_map.py` пишет полный список в
`build/ipcu-map.md`, раздел «таблицы команд»); имена — в `symbols/symbols-arm926.json`
и, для главного CPU, в `symbols/symbols.json` (`Arm926Ipcu_*`, `Arm926Sock_*`, …).

| Сервис | Назначение | Главный CPU → ARM926 | ARM926 → главный CPU |
|---|---|---|---|
| 0 | система | cmd0 запуск (`Arm926Sys_Start` 0x102f99ce → 0xc1093e3a + Kick), cmd1 отладочная команда-строка (→ 0xc1001214, «Error debug command!»), cmd2 (→ 0xc104068a…), cmd3 прерывание 0xd7 вкл/выкл | cmd0 строка лога (`Ipcu_LogToMain`), cmd1 уведомление (обработчик у загрузчика ARM926, 0x102f9942) |
| 1 | консоль ARM926 | cmd0 (buf, len) → оболочка 0xc10bf9ce (`Arm926Console_Input` 0x102eb750); команды вроде `throughput` | — |
| 2 | **API камеры `CAM_*`** (BT/Wi-Fi) | `Arm926CamApi_Call(cmd, …)` 0x1030cc1c: **115 команд**, таблица 0xc123fdb4 → `app/cam_api` 0xc1093344…0xc10944d6 (возврат 1 — стек не запущен, 0x12 — неверный параметр); **все 115 названы — §8.2** (BT, SPP, FTP, LE, GATT, iAP, Wi-Fi, WPS) | cmd0 событие API (`CamApi_EventToMain`; обработчик `Arm926Ipcu_OnCamApiEvent` 0x1030bef4) |
| 3 | ? | cmd0 → 0xc10d8b96 (6 арг.), cmd1 → 0xc10d8cc8 | — |
| 4 | сеансы передачи данных по TCP | cmd0 открыть порт (`DataSvc_OpenListen`: socket/setsockopt/bind/listen), cmd1–2 закрыть, cmd3, cmd4 приём, cmd5 событие | cmd4 «дай данные», cmd3 «отправлено, итог», cmd1 «сеанс закрыт» (`DataSvc_SendTask`); обработчик главного CPU — `lib/fileapi` [H: отдача файлов телефону] |
| 5 | mDNS + завершение блокирующих сокетов | cmd0 `mdns_RegisterService`, cmd1 `mdns_DeregisterService` | cmd2–7: accept/send/sendto/recv/recvfrom/select, выполненные рабочей задачей |
| 6 | **сокеты BSD** (20 команд) | 0 socket, 1 bind, 2 listen, 3 accept*, 4 connect, 5 send*, 6 sendto*, 7 recv*, 8 recvfrom*, 9 close, 0xa shutdown, 0xb setsockopt, 0xc getsockopt, 0xd getsockname, 0xe getpeername, 0xf select*, 0x10–0x13 FD_SET/FD_CLR/FD_ISSET/FD_ZERO (* — через очередь `Ipcu_Svc6_QueueBlockingOp`, ответ сервисом 5) | — |
| 7 | DHCP-сервер | cmd0 список аренд (`dhcpd_GetLeases`) | — |

Доказательства сокетов [S]: `DataSvc_OpenListen` 0xc1019c5e вызывает команды 0, 0xb,
1, 2 как `socket(2,1,0)`, `setsockopt(s, 0xffff = SOL_SOCKET, 4, &1, 4)`,
`bind(s, sockaddr_in, 0x10)`, `listen(s, 8)`; число аргументов остальных совпадает
с BSD API, порядок таблицы — стандартный [H].

**Вывод [H]:** своего TCP/IP у главного CPU нет — сеть камеры (PTP/IP, SnapBridge,
передача снимков) работает через сокеты ARM926 по IPCU; BT/Wi-Fi управляются
командами `CAM_*` сервиса 2.

**Пропущенные Гидрой обработчики — исправлено прогоном v8.** На 97 обёрток команд
(и переходники сервисов 1, 3, 4–7) ведут только таблицы — прогон v7 их не создал.
`ipcu_map.py` пишет все 156 таких входов в `symbols/arm926-extra-entries.txt`,
`prep_arm926.py` добавляет их к Thumb-входам. Прогон v8
(`%USERPROFILE%\z50-ghidra\arm926v8`, образец `tools/arm926/run_arm926_ghidra.cmd`)
дал 9 655 функций вместо 9 558; в дереве теперь все 150 команд. Обёртки получают
имена по таблице: `Ipcu<сервис>_Cmd<cmd>[_<цель>]` (`Ipcu6_Cmd00_so_socket`,
origin `ipcu-table`, 154 имени), переходники — `Ipcu_Svc<N>_Dispatch`.

**Порядок пересборки дерева ARM926:** `import_ghidra --target arm926` →
`name_from_sources.py` → `name_by_callgraph.py` → `name_cam_api.py <arm926.bin>`
(§8.2) → `ipcu_map.py <arm926.bin>` (имена по таблицам) → снова
`import_ghidra --target arm926` → `gen_data_protos.py`; главное дерево —
`import_ghidra` (имена `Arm926Cam_*` из `symbols.json`).

### 8.2 Команды `CAM_*` сервиса 2 (2026-11-09)

Все 115 команд названы; полная таблица с адресами реализации, ядра и обёртки
главного CPU — `build/cam-api.md` (автогенерация `tools/arm926/name_cam_api.py`).

| cmd | группа | имена (по порядку) |
|---|---|---|
| 0x00–0x1e | BT, классика (сообщение стеку класс 0x01) | Init, Deinit, GetLocalAddr, SetLocalCOD, SetLocalName, GetLocalName, SetAccessMode, SetConnMasterRole, SetSecurity, SetDebugMode, SetPin, SspConfirm, SspPassKey, ExtractAddr, Inquiry, CancelInquiry, GetRemoteName, CancelGetRemoteName, GetRSSI, QuerySDP, CancelQuery, SaveDDB, GetDDBPtr (синхронно), SetDDB, QueryDDB, EnumDDB, DeleteDDB, ReqSniff, ReqUnsniff, EnterSleepMode, LeaveSleepMode |
| 0x1f, 0x20 | служебные | 0x1f `BtGattDb_SetDatabase` (пишет указатель `bt/gattdb`) [H]; 0x20 `CAM_GetBtLibVersion` — возвращает строку `"1.9"`, тест печатает `BTLIB_VER:%s` [H-имя] |
| 0x21–0x26 | SPP (класс 0x04) | SppOpen, SppRespond, SppClose, SppRead, SppWrite, SppModem |
| 0x27–0x32 | FTP/OBEX (класс 0x07) | FtpServerOpen, FtpServerClose, FtpServerRespond, FtpServerAbort, FtpConnect, FtpDisconnect, FtpSetFolder, FtpGetFolderListing, FtpWrite, FtpRead, FtpPullObject, FtpPushObject |
| 0x33–0x41 | BLE (класс 0x0a; 0x3f–0x41 — разбор рекламы, синхронно) | LeInit, LeDeinit, LeSetRandomAddress, LeGetAdvertTxPower, LeStartScanning, LeStopScanning, LeSetVendorAdvertisingData, LeSetAdvertData, LeSetScanRspData, LeSetAdvertParms, LeStartAdvertising, LeStopAdvertising, LeExtractUuid, LeExtractBtDevAddr [H: порядок + копия 7 байт], LeExtractDeviceName |
| 0x42–0x48 | GATT-клиент (класс 0x0d) | GattcConnect, GattcDisconnect, GattcDiscoverService, GattcDiscoverCharacteristic, GattcReadCharacteristicValue, GattcWriteCharacteristicValue, GattcSetNotify |
| 0x49–0x52 | GATT-сервер (класс 0x0f) | GattsRegister, GattsUnregister, GattsInitService, GattsAddCharacteristic, GattsDisconnect, GattsReadCharacteristicResponse, GattsWriteCharacteristicResponse, GattsNotifyCharacteristic, GattsIndicateCharacteristic, GattsSetDeviceInfoService |
| 0x53–0x5a | iAP (Apple) | iAPConfig, iAPInfo, iAPOpen, iAPClose, iAPRead, iAPWrite, iAPTest, iAPRequestAppLaunch |
| 0x5b–0x69 | Wi-Fi (класс 0x19) | WifiInit, WifiDeinit, WifiSoftApStart, WifiSoftApStop, WifiSoftApDeauth, WifiPrintLog, WifiGetStatus (откладывается в очередь IPCU, заглушка 0xc101938c), WifiGetVersion, WifiGetMac, WifiSetCountryCode, WifiGetChannelList, WifiScan, WifiConnect, WifiDisconnect, WifiNetifUp |
| 0x6a–0x72 | WPS (класс 0x1c) | WpsRegInit, WpsRegDeinit, WpsRegStart, WpsRegCancel, WpsEnlInit, WpsEnlDeinit, WpsEnlStart, WpsEnlCancel, WpsEnlCreatePinCode |

**Признаки** (скрипт сверяет каждое имя с ними; конфликтов 0, без признаков — только
0x1f, 0x20, 0x40):
- **E** — таблица имён событий: `FUN_c1091508(код)` прогоняется в Unicorn и даёт
  190 кодов: подтверждения `CAM_*_ACCEPT` (0x1000 BT, 0x1100 SPP, 0x1200 FTP,
  0x2000 LE, 0x2100 GATTC, 0x2200 GATTS, 0x7000 Wi-Fi, 0x8000 WPS) и уведомления
  (0x4000 BT, 0x4100 SPP, 0x4200 FTP, 0x5000 LE, 0x5100 GATT, 0x6110 iAP,
  0x9000 Wi-Fi, 0xa000 WPS);
- **L** — строка лога тестов Nikon (`bt/aic_cam_api`, 386 функций): `bl <реализация>`,
  затем `printf("CAM_Xxx(...) return=%d(%s)")` (между ними допускается только
  0xc1025ca8 — код → строка ошибки) — у 74 команд;
- **T** — тест пишет ожидаемое событие в `[0xc124002c+8]` (`strh`) перед вызовом — 35 команд;
- **C** — ядро (`app/cam_api_core`) шлёт стеку сообщение {класс `+0xc`, подкод `+0xd`};
  подкод = номер подтверждения + 1 (класс 0x01: +2, после 0x16 — +3) — 100 команд.

Состояние Wi-Fi `*0xc1094514` (проверяется каждой Wi-Fi командой) = строки
`CAM_WIFI_STATUS_*`: 0 не инициализирован, 1 AP инициализирован, 2 AP запущен,
3 к AP подключились, 4 STA инициализирован, 5 STA подключается, 6 STA подключён.
Пример: `WifiSetCountryCode` — только в состоянии 0 (страна задаётся до старта),
`WifiScan`/`WifiConnect` — только в STA.

Имена: реализации — `CAM_*`, ядра — `CamCore_*` (`symbols-arm926.json`, origin
`cam-api`, 219 имён; плюс локальные `CAM_CameraApiInit` 0xc1093ddc и
`CAM_CameraApiDeinit` 0xc1093e3a без номера IPCU и ядро `CamCore_WifiSoftApChannelSwitch`
0xc1095836 — есть событие 0x7005, но команды в таблице нет); обёртки ARM926 —
`Ipcu2_Cmd<cmd>_CAM_*`; главный CPU — по одной обёртке на команду, `Arm926Cam_*`
(`symbols.json`, 115 имён, 0x1030c170…; бывший `Arm926CamApi_Cmd61Async` 0x1030c9ea =
`Arm926Cam_WifiGetStatus`).

**Исправлено:** прежние пометки §8.1 «0x61 — событие в очередь» (это отложенный
`CAM_WifiGetStatus`) и «0x16, 0x53–0x5a — база устройств» (0x16 — `CAM_GetDDBPtr`,
0x53–0x5a — iAP). Поиск по окну из нескольких BL ошибочно давал 0x20 =
`CAM_CameraApiInit` — в скрипте берётся только непосредственно предыдущий вызов.

### 8.3 Главный CPU над `Arm926Cam_*` (2026-11-09)

`tools/arm926/name_cam_main.py` (origin `cam-main`, 144 имени в `symbols.json`; после
прогона Гидры 3c — 101 запрос и 40 функций `Wdc*`, см. «Дополнено 2026-11-10» ниже):

| слой | адреса | имена | доказательство |
|---|---|---|---|
| 1. вызов IPCU | 0x1030bf…0x1030cc (`services/storage`) | `Arm926Cam_<X>` — `Arm926CamApi_Call(cmd, …)` | номер команды [S] |
| 2. запрос с ожиданием | 0x102fa344…0x102fb018 (`boot`) | `Arm926CamReq_<X>` (62 шт.): `Arm926CamReq_Begin(ctx, код CAM_*_ACCEPT)` → `Arm926Cam_<X>` → `Arm926CamReq_End(рез.)` | код подтверждения в каждой функции совпал с командой — конфликтов 0 [S] |
| — | 0x102fa2ca, 0x102fb05e, 0x102fb056 | `Arm926Cam_SubscribeEvent(код, fn)` (таблица 0xc1d89270), `Arm926CamReq_Begin/End` (мьютекс 0xc1d89264) | [S] |
| — | 0x102fa5ec, 0x102fad58…0x102fad74 | `thunk_<адрес>_Arm926Cam_<X>` (8 переходников к `GetDDBPtr` и `iAP*`) — `import_ghidra.py` теперь берёт хвост имени переходника из имени цели | [S] |
| 3. управление связью | 0x102e3988…0x102ec800, модуль **`services/wdc`** (был `lib/fileapi`) | `WdcBle_*`, `WdcBtc_*`, `WdcWifi_*`, `Wdc_*` (40) | подписки на события [S]; остальное по набору команд [H] |

Исходники третьего слоя видны по строкам-именам файлов в коде: `WdcBleCtrl.c`
(≈0x102e3…0x102e4a58), `WdcBtcCtrl.c` (…0x102e7208), `WdcCtrl.c` (…0x102e7fa8);
Wi-Fi (0x102ea…0x102ec) — без строки. Выше — `LifeShare*.c` (0x102c6…0x102ca,
0x102f7…: `LifeShareBle`, `LifeShareBtc`, `LifeShareWifi`, `LifeShareBleAuthentication`,
`LifeShareBleConnection`) — по-видимому, внутреннее имя SnapBridge [H].

Ключевые функции: `Wdc_BtPowerOn` (Init → SetLocalName → LeInit), `Wdc_WifiPowerOn`
(страна + WifiInit, 3 попытки), `WdcBle_StartAdvertising` (адрес, мощность, данные
рекламы и ответа на скан, параметры, старт — реклама BLE для телефона),
`WdcBle_RegisterGattService` (GATT-сервис камеры), подписки `WdcBle/WdcBtc/WdcWifi_SubscribeEvents`.

**Дополнено 2026-11-10.**
- *Код без функций.* `tools/arm926/cam_missing_entries.py` нашёл в EG все Thumb BL на
  `Arm926Cam_*`/`Arm926CamReq_*`: 232 места, 63 — вне функций дерева. По ближайшему
  прологу — 55 входов (`symbols/main-extra-entries.txt`); прогон Гидры главного CPU
  **3c** (`%USERPROFILE%\z50-ghidra\run3c.cmd`, `entries3c.tsv` = entries.tsv + эти
  входы, экспорт `export3c`, 47 846 функций = 47 791 + 55) их создал: дерево 37 594
  функции. Теперь видны ещё 39 запросов (FTP, Gattc, WpsReg, CancelInquiry, GetRSSI,
  SaveDDB…; всего `Arm926CamReq_*` — 101, код подтверждения сверен у всех) и 15
  функций Wi-Fi/BT (`WdcWifi_Scan/GetStatus/GetMac/NetifUp/Reconnect`,
  `WdcWifi_WpsEnrollee*`, подписки на 0x9000/0x9001/0x6110/0x6111).
- *Оговорка:* у 28 запросов вход в 3c стоит на `push`, а настоящее начало на 4–6 байт
  раньше (`mov r2,r1; movw r1,#код`) — константа подтверждения вне функции; имя
  проверено по `movw` в образе (note «вход Гидры смещён»). Инструмент исправлен,
  `main-extra-entries.txt` уже с верными входами (35 шт.) — для следующего прогона.
- *Не оформлено и входом не лечится:* 3 места после обрыва функции (0x102e449c,
  0x102e44c4 после 0x102e4016; 0x102e527c после 0x102e507a) — ложный noreturn,
  этап 4 плана; 0x1071e164 — совпадение в данных (отсеяно).
- *Модули:* `symbols/modules.json` — `services/wdc` 0x102e3988…0x102ec800 (314
  функций), `lib/fileapi` сужен до 0x102e3000…0x102e3988; LifeShare* перенесены в
  `services/lifeshare`: 0x102b377a…0x102b6898, 0x102c6a16…0x102ce000,
  0x102cf000…0x102d0000, 0x102f73c8…0x102f8000 (границы [H] — по строкам исходников).
- *Граф вызовов:* `tools/repair_callgraph.py` брал старый экспорт
  (`build/ghidra-typed`/`E:`) — теперь `Z50_GHIDRA_EXPORT` или самый свежий
  `z50-ghidra/export*`; перестроен по export3c (прежний — `build/callgraph.prev-2026-11-07.json`).

## 9. Что дальше

- Оставшиеся функции `test/*` без имён — вручную по исходникам в `third_party/`
  (граф вызовов дал всё, что можно без риска, §6).
- Назвать вызывающих `Arm926Cam_*` на главном CPU (SnapBridge, Wi-Fi меню) —
  по именам команд из §8.2.
- При желании — отдельная программа Гидры для образа Wi-Fi (Cortex-R4, база 0x198000).
