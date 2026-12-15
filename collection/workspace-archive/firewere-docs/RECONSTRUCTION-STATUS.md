# RECONSTRUCTION-STATUS

## Обновление 2026-11-12: аудит вызовов ядра, обработчики из таблиц, ре-экспорт run3l

- Аудит вызовов ядра по `symbols/tkernel/z50-svc.json`: 132 имени есть в спеке, 101
  прототип совпадает со спекой; консоль ядра посеяна; рёбра через переходники
  (`thunk_*`) учитываются в графе.
- `gen_type_seed.py`: 111 сигнатур, 17 структур (добавлены `T_CTSK/CSEM/CFLG/CMBX/
  CMTX/CMBF/CMPF/CMPL`), 37 tk-типов. **`T_MSG` в сид структурой не добавлять** — в
  run3k 4-байтовая структура дала 92 ошибки cc. Непрозрачные tk-типы в `tk_defs.h`
  под `RECON_CC_CHECK` — `unsigned char`, иначе `struct`.
- Гидра пропускала обработчики, на которые есть только указатель из таблицы (лежат в
  промежутках между функциями). `tools/gap_entries_scan.py` + `gap_entries_filter.py`
  → `symbols/main-gap-entries.txt` (13 214 входов; ниже `0x10053000` — зона ARM-кода
  ядра и данных — не сеять, даёт `halt_baddata`). Новые входы поглощают общие хвосты
  прежних функций, поэтому прежние входы сеются явно: `symbols/main-prev-entries.txt`
  (360). `main-extra-arm-entries.txt`: +`0x10052ec8`.
- Гидра run3l (`%USERPROFILE%\z50-ghidra\run3l.cmd`, export3l): 61 867 функций в
  экспорте, в дереве main **51 615** (было 37 609), 73 модуля; ARM926 — 9 238 отдельно.
  Граф: 225 847 рёбер, покрытие 94,4 %. `halt_baddata`: 923 файла (run3d — 959).
- `import_ghidra.py`: имена на метках switch (`switchD_x::caseD_y`, `::caseD_0`,
  `default`) сплющиваются и для main.
- Остатки: 3 функции поглощены соседями (`0x100b76fc`, `0x10115b78`, `0x102f55f6`);
  40 вызовов ядра из хвостов без владельца-функции.
- Ловушка: `Copy-Item` сохраняет старое mtime заголовка → cc-check берёт старый PCH;
  после копирования заголовков обновлять `LastWriteTime`.
- Проверки: cc-check strict main — 100 % (51 615/0), check_tree 51 615/0, src_check
  19/0, selftest/diff PASS, diff-funcs 2692/0 PASS, build_image OK (vector0 0xea000006).

## Обновление 2026-11-10 (ночь): английские спецификации из Web Archive, G4 закрыт

- tron.org отвечает 429 на всё; новый `tools/tron_fetch_wayback.py` ищет реальные
  снимки через CDX и качает `<ts>id_/`: 93 из 94 недостающих PDF (en: T-Kernel 2.0
  TEF020-S001-02.01.00, T-Monitor S002, μT-Kernel 2.0 S004, T2EX S009, Standard
  Extension S006, μITRON 4.0 TEF024-S001, AMP/SMP Standard Extension TEF021-S003/S004 и
  др.). Текст — `tron_pdf2txt.py`; сортировка полезное/мусор (Haiku-субагенты) —
  `third_party/tron_forum/README.md`.
- По англ. спеке ядра SMP (TEF021-S002) и местам создания в образе **закрыт G4**:
  `T_CSEM` (хелпер `0x10172d60`, oname +0x14), `T_CMTX` (`0x10172e9c/ede`, +0x10),
  `T_CFLG` (`0x10173136`, +0x10); `T_CMBX/CMBF/CMPF/CMPL` и `TD_RTSK` (0x44, G5) — по
  спеке. Структуры с проверкой размера — `include/tk/tkernel.h`; мануал §3.3, §9, §14, §15.
- Исправлено в мануале: TEF021-S004 — это SMP **Standard Extension** (`tkse_*`), не ядро.
- Проверки: src_check 19/0, build_image OK (vector0 0xea000006).

## Обновление 2026-11-10 (вечер): имена ядра исправлены во всём дереве, ре-экспорт Гидры run3d

Ядро Z50 — SMP T-Kernel 1.00.01 с нумерацией `svc #6` «T-Kernel 2.0 минус 6»
(docs/TKERNEL-Z50-SVC-MAP-RU.md). Старые имена брались по официальной таблице
напрямую — 46 из 62 обёрток и все сигнатуры к ним были чужими. Сделано:

- `tools/name_tkernel_svcs.py` переписан (скан образа + правило −6 + доказанные
  исключения) → `symbols/tkernel/z50-svc.json`; `verified.json`/`symbols.json`:
  переименовано 53, добавлено 67 (td_* ×35, tm_* ×4, console_out,
  _GetKernelCommonArea, seg_svc_010a/b, клей `nk_evf_*` ×11, 21 переходник
  `thunk_<адрес>_<обёртка>`). Бэкап — `build/symbols.prev-svc-z50/`.
- Закрыты G1 (`0x100362c0` = `tk_ref_tsk`, буфер T_RTSK у 4 вызовов), G2
  (`0x10036108` = **`tk_get_cfn`**, 10 вызовов с "TMax*Id"), G6 (SEG-обёртки в EG
  не используются). Клей `0x10173180/86/ca` был назван `tk_set_flg/tk_set_evt/
  tk_wai_flg` — это `nk_evf_set/clr/twait_or` над объектом `{ID id; char name[8]}`.
- `gen_type_seed.py`: 109 сигнатур (tk_* + td_* dbgspt.h + tm_* tmonitor.h +
  tk_get_cfn sysmgr.h + клей); 66 ARM-входов обёрток в `build/arm_entries.txt`
  (Гидра раньше не создавала `tk_set_flg 0x10036338`, `td_hok_int`, `console_out`…;
  `fix_entries.py` теперь находит их сам).
- Гидра run3d (`%USERPROFILE%\z50-ghidra\run3d.cmd`, export3d) → дерево
  переимпортировано: 37 609 функций (+15). `import_ghidra.py`: метки модулей
  Z50FullSeed (`kernel_svc_<адрес>`) заменяются именем из symbols; танк, названный
  Гидрой по метке цели, получает `thunk_<свой>_<цель>` (`0x10172d3e` =
  `thunk_10172d3e_tk_dly_tsk`, 289 вызовов); `Z50TypeSeed.java` переименовывает
  такие метки в следующих прогонах.
- `repair_callgraph.py`: отправители/получатели сообщений и IRQ-регистрации — по
  карте svc (было: `0x10035fb8` = tk_cre_sem, `0x10036230` = tk_ref_mbx, буферы
  сообщений, `tk_def_int` = `0x10036278` = tk_ref_mpl). Регистраций IRQ найдено 35
  (было 0). [MESSAGES.md](MESSAGES.md), [BOOT-SEQUENCE.md](BOOT-SEQUENCE.md), [WRITERS-MAP.md](WRITERS-MAP.md) пересобраны.
- `include/tk/tkernel.h`: прототипы клея `nk_evf_*`, `NK_EVF`, `TWF_*`,
  `tk_get_cfn`; `src/kernel/tk_syscalls.c`: полная таблица (132 записи).
- Проверки: cc-check strict main — 100 % (после `gen_data_protos.py`; без него
  23 файла с новыми `DAT_*`), check_tree 37 609/0, src_check 19/0, selftest/diff/
  diff-funcs PASS, build_image OK (EG-RECON.BIN, vector0 0xea000006) — на Z:.

## Обновление 2026-11-09 (B1): дерево переэкспортировано с согласованными сигнатурами

- **cc-check strict: 52,2 % → 92,2 %** (500 файлов, seed 42). Ошибки числа
  аргументов («too few/many arguments»), бывшие ~3/4 всех, — **0**. Из 188 244
  мест вызова с определением в дереве с ним расходятся 122 (0,1 %).
  Подробно и как повторить: [TYPING-B1-RU.md](TYPING-B1-RU.md).
- Что сделано:
  1. тип `code` в `ghidra_types.h` = тип функции, не указатель;
  2. сид типов: таблицы ресайзера 0x1136e4dc/564/828 = 17 дескрипторов `{base,count}`;
  3. Гидра с **Decompiler Parameter ID** (раньше не запускался) → сигнатуры в БД;
  4. **129 ARM-функций** (ядро T-Kernel, библиотека 0x11ab–0x11bf) разбираются в
     ARM-режиме (`fix_entries.py`, `Z50FullSeed.java`); DECOMPILE FAILED 136 → 46;
  5. **28 variadic-функций** (лог-printf 0x11a04a80, sprintf 0x10172e70 и др.,
     `detect_varargs.py`, `Z50VarArgs.java`): места вызова с реальным числом
     аргументов;
  6. генераторы заголовков: `size_t`, структуры сида в `tk_defs.h`, неоднозначные
     имена `caseD_*`, неизвестный возврат = `undefined4`.
- Дерево `firmware/auto` (47 791 функция) и `firmware/protos` заменены; прежние —
  `firmware/auto.prev-2026-11-07`, `firmware/protos.prev-2026-11-07`,
  `build/INDEX.prev-2026-11-07.csv`.
- **E-04 закрыт:** 0x119ec030–0x11c32ef0 (2,3 МБ, ~10 900 функций дерева) — прошивка
  второго процессора **ARM926**, скомпонованная под 0xc1000000; главный CPU лишь
  копирует её (задача 0x102f9874). Отсюда ~960 `halt_baddata` и «вызовы в данные».
- **ARM926 вынесен (2026-11-09):** отдельная программа Гидры (база 0xc1000000,
  язык v7) → `firmware/auto-arm926/` (9 558 функций, strict 77,6 %, арность 0),
  `INDEX-arm926.csv`, `protos-arm926/`; проверки с `Z50_TREE=arm926`. Внутри блоба
  найден Thumb-2 участок ещё одного ядра (~0x11af8000–0x11bfffff, база неизвестна).
  Дерево главного CPU теперь **37 539 функций, strict 94,6 %, арность 0,
  `halt_baddata` 18**. Подробно: [ARM926-RU.md](ARM926-RU.md).
- **ARM926 разобран (2026-11-09, вечер):** это процессор связи (Wi-Fi/BT чипа
  Murata 1MW = BCM43455). Thumb-2 участок — не ядро камеры, а груз для чипа:
  патч BT `.hcd` (BCM4345C0) и два образа Wi-Fi 7.45.244 с базой **0x198000** + NVRAM
  (`tools/arm926/extract_payloads.py`). Дерево ARM926 — **6 262 функции, 73 модуля
  по строкам драйверов** (`symbols/modules-arm926.json`), 36 имён
  (`symbols/symbols-arm926.json`), strict **89,6 %**, арность 0. Протокол **IPCU**
  главный CPU ↔ ARM926 описан с обеих сторон, карта вызовов — `tools/arm926/ipcu_map.py`
  ([ARM926-RU.md](ARM926-RU.md) §8). Главное дерево после общих правок деклараций — strict **94,8 %**.
- **Открытые исходники ARM926 скачаны:** `third_party/iperf-2.0.2` (ровно версия камеры)
  и `third_party/wifi-test-suite-linux-dut`; `tools/arm926/name_from_sources.py` дал
  65 имён по совпадению строк, `tools/arm926/name_by_callgraph.py` — ещё 12 по графу
  вызовов (всего в ARM926 — 113).
- **Команды IPCU разобраны ([ARM926-RU.md](ARM926-RU.md) §8.1):** 8 сервисов; сервис 2 — 115 команд
  API камеры `CAM_*`, сервис 6 — сокеты BSD (socket…select, FD_*), 5 — mDNS и
  завершение блокирующих сокетов, 4 — передача данных по TCP, 7 — аренды DHCP.
  Вывод [H]: своей сети у главного CPU нет — всё через сокеты ARM926. Имена с обеих
  сторон (`Arm926Ipcu_*`, `Arm926Sock_*` в `symbols.json` — главное дерево
  пересобрано, strict 94,8 %, арность 0). Прогон Гидры ARM926 v8 с входами из таблиц
  добавил 97 обработчиков: ARM926 — 6 359 функций, 309 имён, strict 89,8 % по всем файлам. Все 6 262 файла ARM926:
  strict 89,6 % (имена ничего не ломают — тот же счёт без них).
- **Все 115 команд `CAM_*` сервиса 2 названы ([ARM926-RU.md](ARM926-RU.md) §8.2, `build/cam-api.md`):**
  BT 0x00–0x1e, SPP, FTP, BLE, GATT-клиент/сервер, iAP, Wi-Fi 0x5b–0x69, WPS 0x6a–0x72.
  `tools/arm926/name_cam_api.py` сверяет каждое имя с таблицей событий (Unicorn),
  логами и ожиданиями тестов Nikon и классом/подкодом сообщения стеку — конфликтов 0,
  без признаков 3 (0x1f, 0x20, 0x40 — [H]). ARM926 — 528 имён (`CAM_*`, `CamCore_*`,
  `Ipcu2_Cmd*_CAM_*`), главный CPU — 115 обёрток `Arm926Cam_*` (`symbols.json` 2 939).
  Оба дерева пересобраны: strict 89,8 % / 94,8 %, арность 0.
- **Главный CPU над `Arm926Cam_*` назван ([ARM926-RU.md](ARM926-RU.md) §8.3):** 62 запроса
  `Arm926CamReq_*` (каждый ждёт своё `CAM_*_ACCEPT` — сверено, конфликтов 0),
  `Arm926CamReq_Begin/End`, `Arm926Cam_SubscribeEvent`, 25 функций управления связью
  `Wdc*` (исходники WdcBleCtrl.c/WdcBtcCtrl.c/WdcCtrl.c; LifeShare*.c — по-видимому,
  SnapBridge). `symbols.json` 3 027.
- **2026-11-10: этапы 0–1 плана сделаны.** Метрика — всё дерево по файлам
  (`tools/cc_perfile.py`, UTF-8, предкомпилированный заголовок ×2,7): ARM926
  **89,8 → 96,15 %**, главный CPU **93,4 (выборка) → 96,89 %** (весь, 37 594 файла),
  арность 0. Прогон Гидры главного CPU 3c (+55 функций по
  `symbols/main-extra-entries.txt`): ещё 39 запросов `Arm926CamReq_*` (всего 101) и 15
  функций `Wdc*`; переходники именуются по цели (`thunk_102fa5ec_Arm926Cam_GetDDBPtr`);
  модули `services/wdc` (314) и `services/lifeshare` (+LifeShare*.c); граф вызовов
  перестроен по export3c ([ARM926-RU.md](ARM926-RU.md) §8.3).
- **2026-11-10: этапы 2–3 плана сделаны** ([COMPILE-100-PLAN-RU.md](COMPILE-100-PLAN-RU.md)):
  cc-check strict — главный CPU **96,89 → 100 %** (37 594 из 37 594), ARM926
  **96,15 → 99,67 %** (остаток 21 — ошибки типов Гидры, этап 4); арность 0.
  Этап 2 — `tools/fix_thunk_protos.py` (прототипы переходников по определениям: 75 и 14);
  этап 3 — нормализация артефактов Гидры в копии для gcc (`cc_check.prepare_stage3`,
  дерево не меняется) и режим заголовков `-DRECON_CC_CHECK`. Исправлено в импорте:
  устаревшие модули прототипов (→ `build/stale-protos*`), перенесённые определения,
  устаревшая подмена сигнатур libc, `*/` в заметке.
- **План до 100 % strict — [COMPILE-100-PLAN-RU.md](COMPILE-100-PLAN-RU.md).** Поправка
  метрики: главное дерево на выборке 3 000 — **93,4 %** (выборка 500 давала 94,8 %).
  Большинство ошибок — дефекты наших объявлений данных (`f(DAT_x)` принят за
  приведение типа — проверенная правка чинит 202 из 219 файлов ARM926).

## Обновление 2026-11-09: гигиена путей, карта MCU/дисплея, загрузчик+Змейка, навигация для ИИ

- **ПОЧИНЕН verify-конвейер на этой машине (2 дефекта путей):**
  1. `tools/paths.py` переписан на автопоиск EMU (env Z50_EMU_ROOT → соседний
     `../emulator` → Desktop → admin) и gcc (env Z50_MSYS_BIN → реальный mingw64);
     13 инструментов сняты с хардкода `%USERPROFILE% и `E:/new`.
  2. `qemu_recon_evidence.py` брал DLL QEMU из пустого junction `EMU/.toolchain`
     → теперь `paths.MSYS_BIN`. **QEMU boot снова PASS (16/16, 0.84 c).**
  Регрессии: verify.cmd ALL PASS (selftest 19/19, diff, diff-funcs 2692/2692,
  QEMU 16/16), src_check 19/19.
- **Карта MCU и дисплея внесена в заголовки** (раньше жила только в модели/отчётах):
  - `include/fw/exmcu.h` — внешний MCU: транспорт SPI, таблица семейств
    `0x11367d8c` (прочитана из байтов стока), декодер кнопок id7 `0x10243f32`,
    точка опроса снимка кнопок `0xc29722cc`, диск режимов (байт +0x10).
  - `include/hw/hw_map_ext.h` — контроллер дисплея 0x20140000 (LCD/оверлей 0x107),
    выходной канал ресайзера (DMA-прогресс, сигнатура стопора 0x0e900000),
    IMP0/IMP1 доп-регистры, SD, MCU-GPIO.
- **Загрузчик программ с SD + игра «Змейка» (проект + проверенное ядро):**
  - `include/fw/app_api.h` — формат NKA1 (CRC-16/XMODEM) и переносимая таблица
    сервисов `app_api_t` (malloc/free/mem/cache, tk_*, файлы, settings, кнопки,
    LCD, keymap, log, stop_request).
  - `src/apps/snake/snake_core.c` — ядро игры, **проверено хостовым gcc**
    (`tools/test_snake_host.py`: движение/еда/стена/самопересечение/разворот-180/
    пауза/детерминизм — все PASS, демо-кадр `build/snake-frame.ppm`).
  - `src/apps/snake/snake_app.c` — обвязка под камеру [ГИПОТЕЗА]; **оба файла
    чисто собираются под ARM Cortex-A15 Thumb** и под хост (src_check 19/19).
  - Теория и ярусы D1–D5: [`docs/LOADER-AND-APPS-RU.md`](LOADER-AND-APPS-RU.md).
- **Документы для будущего ИИ/сессий:**
  - [`docs/AI-NAVIGATION-RU.md`](AI-NAVIGATION-RU.md) — как ориентироваться в 47k дереве (INDEX.csv,
    verified.json, _MODULE.md, callgraph, классы доказательности, карта доков).
  - [`docs/GAPS-AND-IMPROVEMENT-PLAN-RU.md`](GAPS-AND-IMPROVEMENT-PLAN-RU.md) — пробелы (G1–G7) + максимальный план
    (ярусы A–D с критериями приёмки).
  - [`docs/EMU-EXPERIMENTS-RU.md`](EMU-EXPERIMENTS-RU.md) — прогоны эмулятора и адреса для дальнейшей
    реконструкции (загрузчик, кнопки, экран, open gate), опыты E-01…E-03, C-next.

## Обновление 2026-11-08 (ночь 2): Этапы 1/3/4 плана «Воссоздание и улучшение»

- **Этап 1 — сервисный слой v2 — ГОТОВО: K1–K13 13/13 PASS** (+ selftest
  19/19, verify ALL PASS): K9 cre_mbx (первое применение mailbox.c), K10
  snd_mbx, K11 imp-протокол acquire→READY, K12 полный цикл → DONE, K13
  полный IRQ-круг SGI5→GICD_SGIR→irq_entry→inthdr_startup→C-ISR→флаг.
  kernel_main.c: imp_server_task = первая задача-сервис на rcv_mbx (как
  задачи-события стока). НОВЫЕ обёртки: cre/snd/rcv_mbx, def_int.
- **БАГ-ФИКС порта (4-й корневой)**: vectors.S irq_entry `ldr lr,[ip],#4`
  — пост-инкремент уводил ip на слот+4 → inthdr_startup получал dintno+1
  → hll_inthdr[N+1]=NULL → blx в никуда. У стока writeback НА слоте.
  Таймер не ловил баг (raw-хендлер не читает ip-арг).
- **[docs/TASK-ATLAS.md](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/task-atlas.md)**: все 34 задачи стока (19 с именами из реестра
  FUN_101730f4: PTPIP/DisSvD00/GuiAfEv1/WDC*/IPUDREV1/AM926EF/FILSVEV3...)
  + 35 IRQ-регистраций. Гипотезы-семантики по модулям.
- **Этап 3.5 — дифф-реестр 2692 кейса PASS**: t1/t2_select (90+90)
  байт-в-байт. ОТКРЫТИЕ: **mode-фильтр 0x10100ecc (TBB)** перед выбором
  записи — area 2/7/0xb/0xd/0xe/0x10 → ВСЕГДА mode 0; area 0/3/0xf: 4→1;
  area 4/5/6/8/9/0xa/0xc: 2→0. firmware/src/lib/stage_select.c (15-й файл
  src). Важно для П4: если playback-путь идёт по «нулевым» областям —
  выбор записи[0] гарантирован фильтром. P4-TABLE-MAP дополнен.
- **Этап 4.1 — tools/paths.py**: единая точка EMU-пути (env Z50_EMU_ROOT),
  9 тулз переведены с хардкода, импорт устойчив к python -I.
- **Этап 2 — A2-спецификация готова** (S112-док эмулятора): продюсер =
  гость-вызов мостика 0x101b4038 (→ сеттер завершения 0x10193908 с тегом
  0x42E0nnn) по кику точки 0x102b02ee; критерий — mode2ack доводит
  StartLV до честного возврата. Реализация = lv_step46 в emulator-репо
  (следующий юнит). В модели уже есть образцы: SYSTEM-peer (family 1),
  image-control (family 10 = SDES-класс, длина 151) за env-гейтами
  Z50_EXMCU_TEST_DEVICE/IMAGE_CONTROL_TEST.
- Регрессии: verify.cmd ALL PASS, v2 K1–K13 PASS, diff-funcs 2692 PASS.

## Обновление 2026-11-08 (вечер): svc-журнал v2 + cc-check честный рост

- **svc#6-журнал v2** (tools/qemu_svc_journal_v2.py): 12/12 обёрток
  распознаны, последовательность вызовов ровно по логике K1–K8:
  `get_tid → cre_flg → cre_tsk → sta_tsk → wai_flg(блок) → get_tid(воркер)
  → set_flg → get_tim → dly_tsk → ext_tsk → get_tim → ref_tsk`. Журнал
  стока (40 761 попаданий) теперь имеет пару для сравнения. Грабль:
  gdbstub re-trap требует 's' step-over после КАЖДОГО стопа и в журнале.
- **cc-check честный рост: strict 45.0 → 52.2%, relaxed 65.6 → 74.4%**:
  1. tools/proto_sync_defs.py — синхронизация прототипов с ОПРЕДЕЛЕНИЯМИ
     (правильный консенсус: связка прототип↔определение должна быть
     совместимой; 2 228 прототипов отстали от обновлённых декомпилятором
     определений — в основном void-thunk'и). Голосование ВЫЗОВАМИ
     (proto_consensus) НЕ применимо — ломает связку (strict падал до 40).
  2. ФИКС cc_check.check_one: prepare_text-фиксы (субполя ._N_M_, метки-
     дамми) СОВСЕМ не применялись — stub инклудил исходник с диска вместо
     записи подготовленного текста. Работало чисто случайно (data_decls
     инъекция была отдельно). Теперь — прямо текст.
- **[MESSAGES.md](MESSAGES.md)**: 429 строк размечены ([С] 427 + [К] якоря), 59 честно
  помечены «тёмная зона: FUN_… вне декомпилята» (все — функции из
  недекомпилированных областей, 0 callers).
- **П4-инструменты готовы к камерной сессии**: tools/patch_p4_playback.py
  (официальный движок Edit+SHA-256+CRC16, dry показывает area-таблицы),
  tools/p4_value_validator.py (9 записей живых / 5 гейт-мёртвых;
  **null-слов в валидных записях T1 НЕТ** → заглушка — отдельный сброс
  плеера → приоритет кандидата B (селектор/путь), A — только если трасса
  покажет запись с null).
- Регрессии: verify.cmd ALL PASS, QEMU v2 PASS (оба), src_check 14/14.

## Обновление 2026-11-08: **Я2 ЗАКРЫТ — ядро T-Kernel 2.0 работает полностью**

- **selftest 19/19 PASS + ОС-тесты K1–K8 8/8 PASS** в QEMU
  (EG-RECON-V2.BIN, checkpoint достигается, elapsed 2.7 c) +
  регрессия v1 `VERIFY: ALL PASS`. Официальное ядро из исходников создаёт
  задачи, флаги, ждёт/будит по тику таймера через штатные svc#6.
- **Три корневых бага, найденных пошаговой трассой QEMU**
  (tools/qemu_kernel_trace.py / qemu_kernel_step2.py — новые):
  1. **Обёртки tk_* теряли lr**: svc (машинно) затирает lr_svc, а call_entry
     на возврате оставляет lr=l_retsvc (mov lr,pc) → `bx lr` обёртки прыгал
     ОБРАТНО в ядро → повторный проход возвратного пути по съеденному кадру →
     r9=0 → abort `str r2,[r9,#220]`. Стоковые обёртки EG с тем же каркасом
     работают потому, что задачи стока живут в контракте, где lr сохраняет
     ядро. ФИКС: `push {r4,lr}; add r4,sp,#8; …; pop {r4,pc}`
     (firmware/image/tk_wrappers.S) — r4-контракт (база стековых аргументов)
     сохранён.
  2. **GIC EOI + одноразовый CNTP**: (а) vectors.S читал IAR деструктивно,
     а end_of_hw_timer_interrupt читал IAR СНОВА (спуриус 1023, PPI29 не
     деактивировался) → фикс: vectors.S stash INTID в gic_ack_id, EOI берёт
     его; (б) CNTP TVAL-режим ОДНОРАЗОВЫЙ — после срабатывания ISTATUS
     держится → interrupt storm (CPU крутился на ldrex в IRQ) → фикс:
     перезавод write_cntp_tval в end_of_hw_timer_interrupt.
  3. **Возврат из задачи**: setup_context не инициализировал lr_svc кадра —
     worker_task, вернувшийся из start-функции, прыгал по мусорному lr →
     pc=0. ФИКС двойной: worker_task зовёт tk_ext_tsk() явно + setup_context
     ставит ssp->lr_svc = tk_ext_tsk (защита для любой задачи).
- Прочие фиксы сессии: swp→ldrex/strex в TK_RET_INT_FIQ и TEXHDR_ENTRY
  (asm_depend.h; третья и четвёртая замены — оба SWP убраны), kr→
  kernel_results (VERIFY_SYMS теперь видит реальные 0xc18022xx),
  EIT_DABORT → z50_dabort_park (vectors.S) пишет dabort_info {DFAR, DFSR,
  lr_abt} — abort'ы больше не молчаливые.
- Инструменты: qemu_kernel_trace.py (bp-трасса первого svc-окна),
  qemu_kernel_step2.py (пошаговый прогон от заданной точки),
  qemu_kernel_diag.py (ловля dabort_park/таймера/чекпоинта).
- **П4 (статика, без камеры) — docs/P4-TABLE-MAP-RU.md**: таблицы
  0x1136e4dc/0x1136e564 = дескрипторы площадей {base, count} (не записи!);
  все 9 сайтов 0x0E900000 — ДАННЫЕ (хвостовые слова записей T1/T2-областей
  и 0x11dc-шаблонов); механика: вход в playback заливает блок ресайзера
  заглушкой, валидная конфигурация не применяется (mode≥count → t1/t2_select
  → 0 → гейт закрыт). Патч-кандидаты A (правка записи 1920) / B (правка
  селектора) — выбор по runtime-трассе msg->pad0[] с камеры (финальный этап).
- **Фаза 3**: [docs/MESSAGES.md](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/messages.md) — 427/489 сообщений размечены [С]
  (домен по модулям callgraph; якоря [К] сохранены; 59 без модуля) —
  tools/msg_autoname.py. tools/proto_consensus.py — карта 6 676 арностных
  расхождений гидры; ВЫВОД: голосование вызовами НЕ применимо к strict
  (определения фиксированы — conflicting types; strict упал 45→40,
  откачено) — рассинхрон арности = артефакт гидры, честная метрика
  прогресса = relaxed (65.6%). П1-пининг базы 0x11dc статикой невозможен
  (0 xref-литералов, top-reader FUN_1018067c — компаратор, не читатель):
  нужен diffexec (отложен) или камерная трасса.
- cc-check strict 45.0% / relaxed 65.6% (без изменений).

Обновление 2026-11-07 ночь, Фаза 1 плана «T-Kernel 2.0 из исходников → EG-RECON v2»:
- **ГЛАВНОЕ ОТКРЫТИЕ**: svc#6 с кодом 0x80NNAA00 — **ШТАТНЫЙ механизм T-Kernel 2.0**
  (`SWI_SVC=6` в include/tk/sysdepend/*/sysdef_depend.h; обработчик call_entry в
  em1d/cpu_support.S: код отрицательный → _svctbl[fn], argc-байт → копия 5+ аргументов
  из [r4]). ABI стока Nikon = родной ABI официального ядра → ядро собирается из
  официальных исходников БЕЗ переделки обёрток.
- **Ядро собирается и запускается**: EG-RECON-V2.BIN = **84 320 байт кода**
  (официальные исходники kernel/tkernel/src + наш порт z50a15; против 3108 v1).
  Прогресс bring-up (каждая ступень доказана в QEMU): бут ✓ → VBAR/вектора ✓ →
  cpu_init ✓ → tkdev_init (GIC-400 @0x2c001000/0x2c002000) ✓ → SYSCONF-парсер ✓ →
  все модули init ✓ → первый dispatch ✓ → main-задача стартует ✓ → **первый
  svc#6 от задачи отрабатывает ✓** → текущий падеж: возврат из call_entry
  (abort на str svc_ssp→TCB) — одна ступень до полной рабочей ОС.
- **Порт z50a15** (в third_party/tkernel_2, T-License, помечены производные):
  include/tk+sys/sysdepend/z50a15 (машина/память/SCArea@0xc3700000),
  cpu/{vectors.S — VBAR+GIC IAR, cpu_init.c — SCTLR A15, cpu_support.S — swp→ldrex},
  device/{GIC, CNTP-таймер PPI 29 @48МГц, UART 0x2c090000}, SYSCONF/DEVCONF.
- **Новые инструменты**: tools/build_kernel_image.py (сборка v2 без make/perl,
  gnu89 для ядра + gnu11 для нашего, -mno-unaligned-access — Cortex-A15
  требует при U-семантике), tools/qemu_kernel_evidence.py (бут v2 + чтение
  recon_results + kernel_results, step-over для gdbstub re-trap),
  tools/gen_kernel_conf.py (SYSCONF→C, замена perl-генератора),
  tools/gen_tk_offsets.py (**offset.h из offsetof(TCB,…) текущей конфигурации** —
  офсеты em1d не подходят, layout зависит от SYSCONF).
- **Грабли bring-up (для следующих сессий)**: (1) инвертированные циклы
  data-copy/bss-zero в start_v2.S — данные не попадали в RAM;
  (2) TMaxPorId/ResId/SsyId=0 ломают безусловные InitModule → минимум 1;
  (3) unaligned strh в TCB → abort → -mno-unaligned-access;
  (4) offset.h em1d ≠ наш layout TCB → генерировать всегда;
  (5) `TEF_EM1D 1` остался в копии machine_depend.h → конфликт веток заголовков;
  (6) GDB re-trap на брейкпоинте после 'c' — нужен 's' step-over;
  (7) GICD_IPRIORITYR — выравнивание банков (intid/4*4).
- Регрессия v1 зелёная: selftest PASS, diff-funcs 2512/2512 PASS, QEMU PASS,
  check_tree 47 065/0, src_check 14/14.
- Дальше: (а) добить возврат call_entry (диагностика abort-адреса через
  Z1@dabort_entry + lr_abt), (б) ОС-тесты kernel_main (K1–K8), (в) камерная
  фаза П4 (playback-профиль), (г) Фаза 3 авто-нейминг.

Обновление 2026-11-07, продолжение Этапов 3/5 (сенсор, П1, svc#6-журнал):
- **sensor_request_type_build 2160/2160 байт-в-байт** против 0x1011e0cc:
  карта классов 0..8 → типы запросов 0..11 (слот msg[3] не читается;
  6-арг вызов — стековая конвенция добавлена в verify_recon.call()).
  Итого дифф-реестр: **2512 кейсов** (imp_tiles 64 + stage_dims 288 + sensor 2160).
- **П1: структура таблицы прямоугольников 0x11dc\* установлена**: записи
  stride 0x40, заголовок u16 **src 3840×2160 (4K UHD) + 2304**, +0x0a=1,
  далее u32-пары dst W. 6 записей: **3984** (full open-gate) ×2, **1024**
  (малое превью) ×2, **1920** (превью 1080p), **290** (миниатюра?) — пары
  «запись + превью» по сценариям. **КОРРЕЛЯЦИЯ [К+С]: imp0+0x4c8 при
  4K→3280-записи = 3984 = dst W full-шаблона.** Сырых xref на записи 0 —
  доступ базой+индексом (базу пинить — кандидаты 0x11dc0042-семья,
  топ-читатель 0x101806xx). В [WRITERS-MAP.md](WRITERS-MAP.md).
- **Этап 5: svc#6-журнал работает** (`tools/qemu_svc_journal.py`): все
  обёртки tk_* — ARM с раскладом push/add/push, `ldr ip,[pc,#0xc]`,
  `svc #6` на +0x10; GDB-RSP брейки на svc-сайты, лог кода+аргументов.
  Первый прогон: **40 761 попадание / 40 с** (один горячий сайт бут-цикла,
  r0=0, r1=0xc29b7fd8). **НАХОДКА: family-match имя tk_del_por для
  0x10036000 ОПРОВЕРГНУТО** (hot-цикл бута, argc=2 vs офиц. 1, звонящий
  int_register_helper) → переименовано в нейтральное tk_svc_0x80430200;
  family-match имён tk_* — осторожно, сверять с журналами.
- Инструменты E:-независимы: import_ghidra.py/build_symbols.py берут
  локальный типизированный экспорт (fallback E:).
- Регрессия: check_tree **47 065/0**, src_check **14/14**, selftest PASS,
  QEMU PASS, cc-check strict 45.0% / relaxed 65.6%.

Обновление 2026-11-07, типизированный пере-экспорт ЗАВЕРШЁН (полный цикл на C:):
- **57/57 сигнатур tk_* применены ДО декомпиляции** (официальный ABI из
  tron-forum syscall.h): kernel/syscalls в дереве читается
  `int tk_cre_tsk(T_CTSK * pk_ctsk)`, `int tk_wai_flg(int flgid, uint waiptn,
  uint wfmode, uint * p_flgptn, int tmout)`; **2692 имён** в телах.
- **Структуры**: 5 адресных (Z50BufferPoolEntry ПЕРЕНЕСЁН на правильную
  таблицу 0x1136a958) + Z50SensorModeRecord (0x50: h@0x18/w@0x38 [К блоб])
  как определение. **functions: 47 065** (+13 от сигнатур), missing src: 0.
- Чинились API Ghidra 12.2 (локальные скрипты tools/ghidra-server/, контрольная
  компиляция javac перед прогоном): FunctionDefinitionDataType(String),
  ParameterDefinitionImpl(String,DataType,Program,SourceType),
  Function.FunctionUpdateType (вложенный!), setReturnType+replaceParameters.
- **new export → вся цепочка на нём**: callgraph 191 726 рёбер (96.7%,
  49 179/50 880), MESSAGES/BOOT-SEQUENCE регенерированы, data_decls 48 336,
  `firmware/include/tk_defs.h` (16 форвард-типов T-Kernel, генерится
  gen_type_seed.py, включён в all_protos.h).
- **libc-переопределения** (import_ghidra KNOWN_SIGS + патч protos):
  memcpy 0x10172fb4 / memcpy_arm 0x1017306c — 3 аргумента (декомпилятор
  приписывал мусорный r4), bzero/malloc/free.
- **cc-check на новом дереве: strict 47.4% / relaxed 65.6%** (было 49.8/73.0
  на старом). Понижение — ЦЕНА честных ABI: официальные типы возврата
  (ER=int, void) строже старых def_sig; «invalid use of void» (~111/400) —
  обёртки фактически возвращают r0 (код ошибки svc), формально void по
  T-Kernel. Не артефакт дерева, а разборчивость метрики.
- Регрессия: selftest 19/19, mem-diff 62/62, diff-funcs **352/352**
  (imp_tiles 64 + stage_dims_prepare 288), QEMU PASS, check_tree **47 065/0**,
  src_check 13/13.
- Инцидент: диск E: отсоединился → Ghidra 12.2+JDK 25 переустановлены на C:
  (%USERPROFILE%/.toolchain/reverse), reexport_typed.py/repair_callgraph.py
  берут локальный экспорт/тулчейн с fallback на E:. REA CLI (morluto/rea,
  обёртка-MCP над готовыми Ghidra/IDA) опробован — v6.8.0 работает
  (Node 24.14 ниже заявленного минимума, но запускается); в критический путь
  не входит — наш полный декомпилят и дифф-харнесс уже локальные.

Обновление 2026-11-07, Этап 3 (курированная механика, Unicorn-диффы):
- **stage_dims_prepare 288/288 байт-в-байт** против оригинала 0x100cb018
  (двухрежимный cc-check-реестр diff-funcs обобщён: imp_tiles 64/64 + dims 288;
  итого 352 кейса). NB: сборка EG-RECON — ARM, оригиналы — Thumb (флаги ISA
  раздельные в реестре).
- **firmware/src +2 файла (src_check 12/12)**:
  - `drivers/resizer_stage.c` — диспетчер ступени 0x100c9254: гейт
    T1[+8]==T2[+0x6e], выбор T1/T2 по дескрипторам площадей {limit, base},
    стабы 0x100e3f36/44, enable 0x20069f00 (биты 0/4); mux_box_setter
    0x102c237c (ctx+0x4a0..4ac, валидация n≤0x40/n2≤0x10);
  - `services/imp_job.c` — протокол IMP-задач: acquire 0x100e211a /
    run 0x100e1718 / wait 0x100e1512; сообщения **0x42180810 acquire /
    0x42180804 start / 0x42180803 done / 0x42180806 abort / 0x4218080b fatal**
    [S] (2 новых id в verified.json); флаг-объекты 0xc1d8811c/0xc1d88288,
    маски 0xc0/0x110/0x120, биты 0x01/0x10 норма / 0x80 ошибка / 0x100
    idle-ack; **диспетчер статуса 0x101165e0 вскрыт полностью**: маска
    FUN_10116eca → таблица обработчиков RAM 0xc1806690..b8
    (биты 0/1/2|3/4/5/6/7/9/10/11/28) — механизм «невидимых» косвенных вызовов.
- Регрессия: selftest 19/19, mem-diff 62/62, diff-funcs 352/352, QEMU PASS.
- Среда: диск E: отсоединился → Ghidra 12.2 + JDK 25 переустановлены на C:
  (.toolchain/reverse), скрипты Гидры восстановлены локально
  (tools/ghidra-server/: Z50TypeSeed с фиксами Ghidra 12.2 API —
  FunctionDefinitionDataType(name), ParameterDefinitionImpl(name,type,comment);
  Z50FullExport переписан, формат совместим с import_ghidra.py);
  reexport_typed.py: toolchain()/script_dir() с fallback, маркер import-done
  (анализ 616 с сохранён, сид применяется в -process).

Обновление 2026-11-07, Этапы 1–2 плана «Понять и возобновить» (карта вызовов + данные):
- **КАРТА ВЫЗОВОВ ГОТОВА**: `tools/repair_callgraph.py` → `build/callgraph.json`:
  **191 725 рёбер** на 50 866 функций (Ghidra 47 052 ∪ атлас 41 394), покрытие
  **96.7%**. Классы доверия: static 241 569 bl/blx + 11 986 tail-b.w,
  **fp 2 800** (адрес функции взят как данные — кандидаты косвенных вызовов),
  irq/runtime — факты. Прорыв data-driven: **int_register_helper 0x101aeea6
  (INTID, dispatcher)** — 35 регистраций прерываний (IRQ 49–64, 101, 110, 114,
  132/133, 186–191, 227/228, 230/233/236, 247/248); **task_create_helper
  0x10172c6a** — 34 задачи с резолвом входа (&LAB_xxx). Документы:
  [`docs/BOOT-SEQUENCE.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/boot-sequence.md) (задачи+IRQ), [`docs/MESSAGES.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/messages.md) (489 id 0x41xxxxxx
  с кандидатами отправителей/ждущих). tk-имена: **57/61** обёрток
  (family-matching по code>>16 — у Nikon младшее поле расходится с офспекой).
- **ИНТЕГРАЦИЯ В ДЕРЕВО**: 99 `_MODULE.md` получили секцию «Вызовы (callgraph)»
  (кто зовёт/зовёт с классом доверия); `INDEX.csv` +колонки
  callers/callees_resolved; `apply_callgraph.py` вызывается из import_ghidra.py.
- **CC-CHECK: 30% → strict 49.8% / relaxed 73.0%** (выборка 500, seed 42):
  - `tools/gen_data_protos.py`: **48 342 extern-декларации данных** (word 27 575,
    _DAT_-алиасы 19 083, массивы 971, typedef-касты 713); per-file инъекция в
    cc_check через `build/data_decls.json` (main/cast/object варианты);
  - cc_check теперь ДВУХРЕЖИМНЫЙ: strict = прототипы как есть; relaxed = те же
    прототипы с `()` (тип возврата сохранён) — расхождение 23.2% файлов =
    рассинхрон числа аргументов декомпилятора (артефакт, не дефект файлов);
  - чинятся в КОПИИ текста (дерево не тронуто): sub-поля `local._0_2_`,
    `&LAB_x` → `(void*)&&LAB_x`, метки без определения → дамми-объекты,
    thunk-прототипы → unprototyped (1735 шт.).
- Регрессия: `check_tree` 47 052/0 после всех патчей дерева.

Обновление 2026-11-07, камерная сессия S108 (live USB, сборка подтверждена ROM-окнами):
- **СЕНСОРНЫЙ БЛОБ СНЯТ ПОЛНОСТЬЮ [К]** (без NOR-дампа и новых прошивок!):
  24 записи режимов (валидация 11/13 против [К S22]; открытия: реальные режимы —
  нечётные записи, чётные — заглушки; 22/23: высота 124 ✓, ширина вне записи) +
  **все 8 блоков blob2** (LE16 595–611 = [К S46]; req6≡req7). Артефакты:
  emulator/hardware-evidence/camera/s112-sensor-blob/ (+ANALYSIS-RU.md).
  → Реконструкция программирования сенсора полная: QEMU-модель T2 может
  загружать реальные режимы и калибровки — главный недостающий блок Я4 закрыт.
- **П1: imp-deep снят** (idle + ВО ВРЕМЯ дистанционной 4K-записи; USB-запись
  кнопкой не нужна — 0x920A/0x920B): diff 83 (imp0) / 181 (imp1 — dual активен);
  подтверждено [К]: stride 6000, слоты 0x82800000, 2268 строк, out 3446/5600,
  тайлы 736/736/720; глубокая зона +0x400..7ff: прямоугольники выхода +0x400/0x40c
  (механика S88), пары буферов 0xf2../0xf3.. — сырьё для поиска финального
  масштабатора (сверка с шаблонами 0x11dc*). Отчёт: s112-imp-deep-diff.json.
- **П4: механика бага найдена [К]**: гейт ОТКРЫТ в playback; при проигрывании
  wide-клипа ВСЕ регистры ресайзера = 0xE900000 (сигнатура стопора S43),
  IMPы выключены → дисплей показывает мусор буферов (зелень/фиолет [П]).
  Плеер гонит 3280-кадр через превью-путь. Отчёт: s112-p4-playback-probe.json.
- Инфраструктура: z50_debug.py + профиль imp-deep + полная calibration;
  сценарий восстановления после FEE0-зависаний (post_hang + retry) — отработан.

Обновление 2026-11-07, Фаза 2 (типизация Гидры):
- **Локальный типизированный переэкспорт выполнен**: Ghidra 12.2 + JDK 25
  (E:/new/.toolchain/reverse), пайплайн tools/reexport_typed.py
  (Z50FullSeed: scatter-RAM + 31 327 входов → Z50TypeSeed: **2688 имён функций
  + 35 данных + 5 структур** → анализ → декомпиляция 47 052);
  дерево пересобрано из build/ghidra-typed/out4/export (--export-dir).
- Результат в дереве: вызовы читаются реальными именами (tk_chg_pri,
  imp_run, sensor_*, ...), модуль kernel/syscalls подписан официальными
  именами T-Kernel. Файлы: firmware/auto/**/10036444_tk_sta_tsk.c и т.п.
- **cc-check: 30.0%** (база 29.0%). Честный разбор: имена не влияют на
  компиляцию (FUN_xxx — валидный идентификатор); главный блокер — отсутствие
  ДЕКЛАРАЦИЙ данных: DAT_xxx в телах нигде не объявлен. Следующий рычаг
  (зафиксирован): tools/gen_data_protos.py — генератор extern-деклараций
  всех ссылаемых DAT_/UNK_ из существующего экспорта (скаляр/массив по
  шаблону использования) + включение в cc_check-стаб; затем — типизация
  data-xref'ов атласа (127k литералов) в Z50TypeSeed ДО анализа.
- Уроки пайплайна (для воспроизводимости): скриптам Гидры — абсолютные пути
  и Gson (regex по json ненадёжен); ContextChangeException при смене TMode
  на проанализированном коде гасить; Z50FullExport требует ДВА аргумента
  (work, threads) и пишет в work/export; Ghidra возвращает 0 при ошибке
  скрипта — контролировать лог.

Обновление 2026-11-07 (сессия «карта пробелов и путь к полной прошивке»):
- **verified-метки: 168 → 322** (+128 из atlas.json эмулятора, +27 имён ядра tk_*
  по официальной спеке T-Kernel 2.0 `tkfncd.h` — 32/61 svc-обёрток сопоставлены);
- **курированный слой: 10 файлов, 10/10 собираются**; дифф-эквивалентность с
  оригиналом: memcpy 31/31, bzero↔memset 31/31, **imp_tiles_compute 64/64** (вкл.
  открытие: оригинал пишет только младший байт out[4]);
- **selftest образа: 19/19** (добавлены тайловые примеры 4000/3446/1866 [К S88]);
- **resizer_gen**: законы T2 подтверждены на 39/39 извлечённых записях (0 нарушений,
  15 gap экстракции); генератор каркасов новых шагов [СИНТЕТИКА];
- **дорожная карта полноты**: [docs/ROADMAP-FULL-FIRMWARE.md](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/roadmap-full-firmware.md) (ярусы Я1–Я4);
- **камерные сценарии и спеки сборок**: docs/CAMERA-PLAYBOOK-RU.md,
  [docs/CAMERA-BUILD-SPECS.md](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/camera-build-specs.md) (FEE7 NOR-дамп, П1, П7, П4, SVC);
- **инфраструктура типизации**: tools/gen_type_seed.py + E:/new/tools/ghidra-server/
  Z50TypeSeed.java + tools/reexport_typed.py (Ghidra 12.2 + JDK 25 в
  E:/new/.toolchain/reverse) — переэкспорт с типами/именами до анализа.

Дата: 2026-11-06. Источник данных: экспорт Гидры `E:/new/reports/ghidra-full/export`
(47 052 функции), карта верифицированных меток блюпринта S0–S111, RTTI-имена,
`tkernel-svc-wrappers.json`, `open-gate-symbols.json`.

## Что сделано

0. **ДОКАЗАТЕЛЬСТВО РАБОТОСПОСОБНОСТИ (2026-11-06):** образ `build/EG-RECON.BIN`,
   собранный только из исходников (ARM GCC 15.2.1, ни байта стока), исполнен
   нативной QEMU-моделью проекта Nikon: checkpoint_reached=true, самотесты
   **16/16 PASS** (GDB-RSP чтение recon_results); дифференциальная
   эквивалентность memcpy/bzero с оригинальным EG — **62/62 PASS** (Unicorn).
   Подробности: [docs/PROOF-OF-WORKING.md](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/proof-of-working.md); разбор упущений: [docs/GAPS-AND-ANSWERS.md](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/gaps-and-answers.md).

1. **Карта символов** (`symbols/symbols.json`, 2 647 записей):
   - 225 верифицированных адресов (блюпринт: ядро, libc, кэш, сенсор, TG/RAW,
     ресайзер, IMP, кодер, муксер, PTP, capture FSM, дисплей, геометрия);
   - 2 372 RTTI-имени (классы UEFI/сервисов: `CaptureStateControlService`,
     `SettingDataService`, `NetworkApplicationService`, `SdDriver`,
     `IpcuDriver`, `I2cDriver`, `wlanapi`, `wfa`, …);
   - 50 svc-обёрток T-Kernel по кодам услуг;
   - 22 RAM-объекта, 36 регистров, 13 сообщений.

2. **Дерево** (`firmware/auto/`): все 47 052 функции разложены по 125 модулям;
   сквозные переименования FUN_/DAT_/PTR_ по карте символов; шапка у каждого
   файла: адрес, размер, модуль, имя, доказательство, сигнатура, callers/callees,
   исходный путь. Индекс: `firmware/INDEX.csv`. Оглавления: `_MODULE.md` в каждом
   модуле. Прототипы: `firmware/protos/`.

3. **Заголовки** (`firmware/include/`): типы Гидры, карта MMIO (GIC, сенсор ch8,
   capture/SDES/TG/RAW, ресайзер, out-channel, IMP0/1, кодер, LUT, блок 0x2016),
   T-Kernel API + T_CTSK/T_CFLG, сообщения, режимы сенсора (request types 0–9,
   modes 0–23), таблицы ресайзера T1/T2, пулы буферов, PTP (94FD/FE/FF,
   суб-команды 0x1c), RAM-объекты/scratch.

4. **Курированный слой** (`firmware/src/`, 9 файлов, собирается чисто):
   tk_syscalls, mem, fileapi, sensor_mode, resizer, ptp_debug, movie_rec,
   capture_fsm, boot. Каждая реконструкция помечена классом доказательности;
   места, где контракт не восстановлен, помечены [ГИПОТЕЗА]/TODO явно.

5. **Проверки**:
   - `tools/check_tree.py` — структурная проверка: 47 052 файла, 0 проблем;
   - `tools/src_check.py` — курированные модули собираются gcc чисто (9/9);
   - `tools/cc_check.py` — компиляционная выборка auto-дерева (см. раздел ниже).

6. **Платформа**: `firmware/platform/linker.ld` — целевая карта памяти EG
   (0x10020000, код-регионы, данные, RAM), `make elf` — попытка линка курированных
   модулей при наличии arm-none-eabi-gcc.

### Замечания по прототипам

- Сигнатуры в `functions.jsonl` ненадёжны (часто дефолтные `undefined FUN_x(void)`),
  поэтому прототипы для cc-проверок берутся из строки ОПРЕДЕЛЕНИЯ в самом
  декомпиляте (`def_sig`) — они гарантированно совпадают с телами.
- Имена, совпадающие с ключевыми словами C (пример: RTTI-имя `default`),
  переименовываются в `_default` по всему тексту (в телах и сигнатурах);
  замена безопасна: локальные переменные не могут быть ключевыми словами.
- `thunk_FUN_<target>` (по одному на место вызова) получают уникальные имена
  `thunk_<own>_FUN_<target>`; ссылки в чужих файлах — на канонический
  (минимальный собственный адрес).

### Итог проверок (2026-11-06)

- `tools/check_tree.py`: **47 052 / 47 052 файлов — 0 структурных проблем**.
- `tools/src_check.py`: **курированные модули 9/9 собираются чисто** (gcc, -Wall).
- `tools/cc_check.py` (выборка 300 файлов, gcc -fsyntax-only, gnu89,
  все прототипы): **29.0% собираются целиком**. Остальные — два известных
  класса артефактов декомпиляции:
  1) нетипизированные `DAT_*`/`UNK_*` ссылки — типы данных Гидра держит в своей
     БД, а не в экспорте C (лечится экспортом datatypes из Ghidra);
  2) несоответствие числа аргументов вызова определению — артефакт декомпилятора.
  Это метрика целостности, а не «готовность к линковке».

## Честные ограничения (НЕ врать себе)

- **Пересборка образа из C невозможна**: декомпилированный C не сохраняет
  литеральные пулы, порядок функций, выравнивание, tail-call'ы и данные.
  «Полная рабочая прошивка» на сегодня = Путь B (бинарный базис + патч-слой);
  скрипты сборки — в `emulator/tools/build_*.py`, базис — `z50-eg-stock.bin`
  (sha256 `57e834fa…`).
- **Чего нет в EG** (и не появится из Гидры): ядро T-Kernel (вне EG),
  сенсорный драйвер-блоб и калибровки (NOR), аппаратные IP (H.264/ISP/TG —
  только регистровые контракты), SPS/VUI-шаблоны, NVRAM, ранний бут.
- **«Мёртвый» код**: Гидра не отличает живой код от мёртвого (пример:
  команда 0x11 @0x2017f850 — полный корректный C, но никогда не вызывался).
  Перед использованием проверять вызываемость.
- **Неизвестные имена**: 44 677 функций остались `FUN_*` — это честно;
  переименование = правка `symbols/verified.json` (+ `make symbols import`).
- **cc-проверка auto-дерева** ограничена: Гидра хранит типы данных в своей БД;
  в экспорте DAT_-символы нетипизированы. Компиляционная проверка даёт оценку
  доли синтаксически целостных файлов, а не «готовность к линковке».

## Как продолжать (порядок работ)

1. Имена: брать из отчётов сессий (reports/server-research, work_match) и
   добавлять в `symbols/verified.json` с классом доказательности.
2. Курировать по одному модулю: читать `_MODULE.md` модуля, выносить контракт
   в `firmware/src/`, отмечать [ГИПОТЕЗА] отдельно от [К]/[Q]/[U]/[S].
3. Для реально изменяемой прошивки — только через патч-слой (Путь B);
   курированные модули использовать как спецификацию патчей.
4. Верификационная пирамида: Unicorn-блок → QEMU-нативно → photo_safety_probe
   → камера (только пользователь).
