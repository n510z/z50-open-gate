# TKERNEL2-MANUAL — справочник по T-Kernel 2.0 / SMP T-Kernel для программирования и отладки Z50

Дата: 2026-11-10. Это главный документ по ОС камеры. Он сводит в одно место:
официальные исходники T-Kernel 2.02.00 (`third_party/tkernel_2`), спецификации
TRON Forum (скачаны в `third_party/tron_forum`, см. §15), T2EX и факты,
снятые с образа Z50 ([`TKERNEL-Z50-SVC-MAP-RU.md`](TKERNEL-Z50-SVC-MAP-RU.md)).

Дополнен 2026-11-13: разобрана вся библиотека `third_party/tron_forum` (300
текстов PDF, список — `third_party/tron_forum/COVERAGE-2026-11-12.md`). Добавлены
§16 (правила SMP), §17 (как писать приложения: что работает, что нет) и §18
(уроки из курсов, release notes и смежных спецификаций).

Дополнительные классы в §16–§18: **[Q]** — исполнено в QEMU на настоящем ядре
прошивки; **[U]** — наш код исполнен в Unicorn; **[?]** — не известно.

Классы доказательств, как во всём дереве: **[Б]** байты образа · **[К]** камера ·
**[S]** статика декомпилята · **[Spec]** официальная спецификация/заголовок ·
**[Г]** гипотеза.

> **Правило №1.** Семантику вызовов берите из спецификаций. **Номера**
> системных вызовов, раскладку структур и адреса берите только из
> [`TKERNEL-Z50-SVC-MAP-RU.md`](TKERNEL-Z50-SVC-MAP-RU.md). Ядро Z50 нумерует вызовы не так, как T-Kernel 2.0.

---

## Содержание

1. Что за ядро в Z50
2. Архитектура T-Kernel и порядок старта
3. Типы, ошибки, атрибуты, структуры (с раскладкой Z50)
4. Механизм системного вызова на ARM
5. T-Kernel/OS: справочник вызовов по группам
6. Обработчики прерываний и исключений
7. T-Kernel/SM: устройства, драйверы, память, кэш, подсистемы
8. T-Kernel/DS: отладочная поддержка
9. T-Monitor
10. T2EX: сеть, файлы, загрузка программ, календарь
11. Встроенный в Z50 отладчик Nikon «DebugTool»
12. Рецепты для Z50
13. Грабли и правила безопасности
14. Пробелы: что ещё не известно
15. Каталог документации (что скачано и где)
16. Правила SMP для своего кода
17. Как писать приложения для Z50: что работает, что нет
18. Уроки из курсов, release notes и смежных спецификаций

---

## 1. Что за ядро в Z50

| факт | значение | класс |
|---|---|---|
| Строка версии | `SMP T-Kernel Version 1.00.01` @ `0x10052f49` | [Б] |
| Конфигурация | текст SYSCONF вшит @ `0x10552080` (533 байта), читается из `0x10038a7c` | [Б] |
| Линия | **SMP T-Kernel 1.00.01** (TEF021-S002) + вызовы `_u` из T-Kernel 2.0 | [Б]+[Spec] |
| Ядер CPU | 2 (`TSysPrNum 2`, `TKerPrNum 2`), Cortex-A | [Б] |
| ABI вызовов | как у T-Kernel 2.0 для ARM: `svc #6`, код в `ip`, `r4` = 5-й аргумент | [Б]+[К] |
| Нумерация | **своя**: правило −6 (см. SVC-MAP) | [Б]+[К] |

### 1.1 Настоящий SYSCONF Z50 (из образа) и что он значит

| ключ | Z50 | эталон em1d | смысл |
|---|---|---|---|
| `TSysPrNum` / `TKerPrNum` | 2 / 2 | — | процессоров в системе / под ядром (SMP) |
| `TMaxTskId` | 512 | 150 | максимум ID задач |
| `TMaxSemId` | 768 | 100 | семафоров |
| `TMaxFlgId` | 512 | 100 | флагов событий |
| `TMaxMbxId` | 256 | 20 | почтовых ящиков |
| `TMaxMtxId` | 768 | 100 | мьютексов |
| `TMaxMbfId` | 20 | 20 | буферов сообщений |
| `TMaxPorId` | 50 | 50 | портов рандеву |
| `TMaxMpfId` / `TMaxMplId` | 20 / 20 | 10 / 10 | пулов фикс./перем. размера |
| `TMaxDomId` | 100 | — | **доменов (SMP)** |
| `TMaxCycId` / `TMaxAlmId` | 64 / 128 | 20 / 40 | циклических обработчиков / будильников |
| `TMaxResId` / `TMaxSsyId` / `TMaxSsyPri` | 60 / 50 / 16 | то же | групп ресурсов / подсистем / приоритетов подсистем |
| `TSysStkSz` | 2048 | 2048 | системный стек задачи по умолчанию |
| `TSVCLimit` | **3** | 1 | с какого уровня защиты можно звать системные вызовы: 3 = из любого, включая user-mode |
| `TOAPLimit` | 0 | — | уровень защиты доступа к объектам (SMP) |
| `TTimPeriod` | **1** | 10 | **тик таймера 1 мс** (тайм-ауты в мс точны до тика) |
| `TMaxRegDev/OpnDev/ReqDev` | 32/64/64 | то же | менеджер устройств T-Kernel/SM |
| `TDEvtMbfSz` | 1024 64 | то же | буфер событий устройств |
| `TEV_MsgEvt/MsgBrk/GDI/FFLock` | 1/2/3/4 | то же | номера событий задач, занятые системой: свои `tk_sig_tev` — только 5..8 |
| `TRealMemEnd` | 0xFFFFFFFF | 0x40000000 | конец RAM для менеджера сегментов (MMU-пространств нет) |
| `TSmpcallIpiIrq` / `Level` | 1 / 0 | — | SGI №1 = межпроцессорный вызов (IPI) ядра |
| `TAbt/Und/Irq/FiqStkSz` | 64/64/512/128 | то же | стеки режимов исключений |
| `TMaxExcpHdr` | 10 | — | обработчиков исключений |
| `TInitTskPri` | 250 | — | приоритет начальной задачи |

Следствия для своего кода:
- Объектов много (512 задач), но ID выдаёт ядро, а не вы. Не используйте
  фиксированные ID.
- Имена объектов (`TA_ONAME`) **уникальны**. Повторное создание задачи с тем же
  именем вернёт `E_ONAME` (`0xffbb0000`), см. урок S26. Либо удаляйте объект, либо
  давайте уникальное имя.
- Тик 1 мс: `tk_dly_tsk(33)` даёт ~30 кадров/с; минимальная задержка 1 мс.

---

## 2. Архитектура T-Kernel и порядок старта

Ядро состоит из трёх частей [Spec, TEF020-S001]:
- **T-Kernel/OS**: задачи, синхронизация, связь, память, время, прерывания.
- **T-Kernel/SM** (System Manager): менеджер устройств, системная память,
  сегменты/кэш, подсистемы, библиотечные функции.
- **T-Kernel/DS** (Debugger Support): ссылки на объекты и хуки для отладчика.

Ниже ядра лежит **T-Monitor**: загрузчик, отладочная консоль и диспетчер
векторов. Выше лежат **T2EX** (расширение: сеть, ФС, загрузка программ) и
приложения.

### 2.1 Эталонный порядок старта (tef_em1d) [Spec, `doc/en/tkernel-startup.html`]

```
Reset → T-Monitor: resetinit, загрузка ядра (диск либо rominfo.kernel)
  → _start (icrt0.S) → main (sysinit_main.c)
     → init_system: init_device, init_subsystems, init_segmgr, init_memmgr, init_Imalloc
     → t_kernel_main (tkstart.c):
          cpu_initialize, tkdev_initialize,
          task/semaphore/eventflag/mailbox/messagebuffer/rendezvous/mutex/
          memorypool/fix_memorypool/cyclic/alarm/subsystem/resource_group/timer_initialize,
          init_task_startup → создаёт начальную задачу
  → init_task:
       start_system: start_segmgr, start_memmgr, SystemManager (T-Kernel/SM),
                     _InitLibtk, start_device (драйверы), start_subsystem
       init_task_main: userinit (если rominfo.userinit), usermain()
  → возврат из usermain = останов системы
```

После старта T-Monitor используется только для `tm_exit`, `tm_monitor`
(аварийный вход), `tm_putstring`/`tm_putchar` (отладочная консоль) и
маршрутизации исключений.

### 2.2 Как это выглядит в Z50

- Вход образа EG — `0x10020000`. Ядро и обёртки лежат в `0x10035a00–0x10053000`,
  см. [BOOT-SEQUENCE.md](BOOT-SEQUENCE.md).
- Аналог `usermain`: 34 задачи создаются при буте через `task_create_helper`
  `0x10172c6a` ([TASK-ATLAS.md](TASK-ATLAS.md)). Первая — `AM926EF`.
- Драйверы Nikon **не** регистрируются через `tk_def_dev`: в образе нет ни
  одного `svc #6` с подсистемой DEVICE (8) [Б]. Модули работают напрямую через
  MMIO, `tk_def_int` и свои очереди сообщений.
- T2EX нет: ни строк `SoMaxSocket`/`FiFAT`/`FsMaxFile`, ни `svc` подсистем
  12/14/15/18 [Б]. Файловая система `A:` у Nikon своя
  ([LOADER-AND-APPS-RU.md](LOADER-AND-APPS-RU.md)).

---

## 3. Типы, ошибки, атрибуты, структуры

### 3.1 Базовые типы [Spec, `include/basic.h`, `tk/typedef.h`]

| тип | C | смысл |
|---|---|---|
| `B/H/W/D` | int8/16/32/64 | знаковые |
| `UB/UH/UW/UD` | uint8/16/32/64 | беззнаковые |
| `INT/UINT` | int/unsigned (32) | |
| `ID` | INT | ID объекта (>0), либо ошибка (<0) |
| `ER` | INT | код ошибки (`E_OK`=0, <0 — ошибка) |
| `ATR` | UW | атрибуты |
| `PRI` | INT | приоритет, 1 (высший) … 140 |
| `TMO` | W | тайм-аут в мс: `TMO_POL`=0, `TMO_FEVR`=−1 |
| `TMO_U` / `RELTIM_U` / `SYSTIM_U` | D / UD / D | то же в мкс (T-Kernel 2.0) |
| `RELTIM` | UW | относительное время, мс |
| `SYSTIM` | {W hi; UW lo} | системное время, мс, 64 бит |
| `FP` | `void (*)()` | указатель на функцию |
| `BOOL` | INT | TRUE/FALSE |
| `VP` | `void*` | |

### 3.2 Коды ошибок `ER = ERCD(mer, ser) = (mer<<16) | (ser & 0xffff)`

| имя | mer | hex (ser=0) | когда |
|---|---|---|---|
| `E_OK` | 0 | 0x00000000 | успех |
| `E_SYS` | −5 | 0xfffb0000 | системная ошибка |
| `E_NOCOP` | −6 | 0xfffa0000 | сопроцессор недоступен |
| `E_NOSPT` | −9 | 0xfff70000 | не поддерживается |
| `E_RSFN` | −10 | 0xfff60000 | **неизвестный код функции** (неверный svc-номер) |
| `E_RSATR` | −11 | 0xfff50000 | зарезервированный атрибут |
| `E_PAR` | −17 | 0xffef0000 | ошибка параметра |
| `E_ID` | −18 | 0xffee0000 | неверный ID |
| `E_CTX` | −25 | 0xffe70000 | неверный контекст (например, ждать из обработчика) |
| `E_MACV` | −26 | 0xffe60000 | нет доступа к памяти |
| `E_OACV` | −27 | 0xffe50000 | нет доступа к объекту |
| `E_ILUSE` | −28 | 0xffe40000 | неверное использование вызова |
| `E_NOMEM` | −33 | 0xffdf0000 | нет памяти |
| `E_LIMIT` | −34 | 0xffde0000 | превышен лимит (кончились ID) |
| `E_OBJ` | −41 | 0xffd70000 | неверное состояние объекта |
| `E_NOEXS` | −42 | 0xffd60000 | объект не существует |
| `E_QOVR` | −43 | 0xffd50000 | переполнение очереди/вложенности |
| `E_RLWAI` | −49 | 0xffcf0000 | ожидание снято `tk_rel_wai` |
| `E_TMOUT` | −50 | 0xffce0000 | тайм-аут / поллинг не удался |
| `E_DLT` | −51 | 0xffcd0000 | объект ожидания удалён |
| `E_DISWAI` | −52 | 0xffcc0000 | ожидание запрещено |
| `E_IO` | −57 | 0xffc70000 | ошибка ввода-вывода |
| `E_NOMDA` | −58 | 0xffc60000 | нет носителя |
| `E_BUSY` | −65 | 0xffbf0000 | занято |
| `E_ABORT` | −66 | 0xffbe0000 | прервано |
| `E_RONLY` | −67 | 0xffbd0000 | защита от записи |
| **SMP:** `E_DOMAIN` | −68 | 0xffbc0000 | ошибка домена |
| **SMP:** `E_ONAME` | −69 | **0xffbb0000** | имя объекта уже занято [К S26] |
| **SMP:** `E_DACV` | −70 | 0xffba0000 | нарушение защиты доступа |
| **SMP:** `E_IPC` / `E_IPCA` / `E_IPCS` | −71/−72/−73 | 0xffb9/b8/b70000 | ошибки межпроцессорного обмена |

Примеры из образа: `FUN_10038a14` возвращает `0xfff70000` (E_NOSPT),
`0xffef0000` (E_PAR), `0xffd70000` (E_OBJ) [S].

### 3.3 Структура создания задачи — раскладка **Z50 (SMP)**

`T_CTSK` в Z50 — версия SMP T-Kernel (TEF021-S002 §4.1, подтверждено хелпером
`0x10172c6a` [S]):

| смещение | поле | тип | Z50-хелпер кладёт | смысл |
|---|---|---|---|---|
| +0x00 | `exinf` | void* | указатель на объект-обёртку | придёт задаче в `r1` |
| +0x04 | `tskatr` | ATR | `0x01` или `0x41`, плюс `0x20000` | `TA_HLNG` (1) \| `TA_ONAME` (0x40) \| `TA_ASSPRC` (0x20000) |
| +0x08 | `task` | FP | `0x10172c60` (трамплин Nikon) | адрес входа; бит0=1 → Thumb |
| +0x0c | `itskpri` | PRI | из дескриптора | начальный приоритет |
| +0x10 | `stksz` | INT | из дескриптора (часто 0x2000) | стек задачи |
| +0x14 | `sstksz` | INT | 0 | системный стек (0 → `TSysStkSz`) |
| +0x18 | `stkptr` | void* | 0 | свой стек (только с `TA_USERSTACK`) |
| +0x1c | `uatb` | void* | 0 | MMU-пространство (не используется) |
| +0x20 | `lsid` | INT | 0 | |
| +0x24 | `resid` | ID | 0 | группа ресурсов |
| +0x28 | `domid` | ID | (не пишется) | домен; действует только с `TA_DOMID` |
| +0x2c | `assprc` | UW | 1 или 2 | **маска ядер CPU**: 1 = CPU0, 2 = CPU1, 3 = оба |
| +0x30 | `oname[8]` | UB | имя (≤ 8 символов) | имя объекта, уникальное |
| = 0x38 | размер | | | |

Дескриптор задачи Nikon (вход хелпера `param_3`): `+0` u8 ядро (0 = любое,
1, 2), `+4` приоритет, `+8` размер стека, `+0xc` ?, `+0x10` имя, `+0x1a` u16
сюда пишется полученный ID задачи [S]. Тот же байт ядра читает DebugTool (§11).

Остальные `T_Cxxx` в SMP T-Kernel устроены так же: `exinf, xxxatr, …`, затем
`domid` и `oname[8]` вместо `dsname[8]` из T-Kernel 2.0 (атрибут `TA_ONAME =
0x40` на месте `TA_DSNAME`). Раскладки по английской спецификации SMP T-Kernel
(`pdf_extra/TEF021-S002-01.00.00_en.pdf`, строки txt указаны) и сверка с местами
создания в образе (пробел G4 закрыт 2026-11-10):

| пакет | поля (смещение) | размер | сверка в Z50 |
|---|---|---|---|
| `T_CSEM` (l.4786) | exinf 0, sematr 4, isemcnt 8, maxsem 0xc, domid 0x10, oname 0x14 | 0x1c | **[S]** хелпер `0x10172d60`: sematr 0x81 (0xc1 с именем), isemcnt 0, maxsem 1, имя на +0x14 |
| `T_CFLG` (l.5116) | exinf 0, flgatr 4, iflgptn 8, domid 0xc, oname 0x10 | 0x18 | **[S]** `nk_evf_create 0x10173136` |
| `T_CMBX` (l.5578) | exinf 0, mbxatr 4, domid 8, oname 0xc | 0x14 | [Spec] |
| `T_CMTX` (l.6002) | exinf 0, mtxatr 4, ceilpri 8, domid 0xc, oname 0x10 | 0x18 | **[S]** хелперы `0x10172e9c` (mtxatr 2 = TA_INHERIT, 0x42 с именем), `0x10172ede` |
| `T_CMBF` (l.6373) | exinf 0, mbfatr 4, bufsz 8, maxmsz 0xc, domid 0x10, oname 0x14 | 0x1c | [Spec] |
| `T_CMPF` (l.7618) | exinf 0, mpfatr 4, mpfcnt 8, blfsz 0xc, domid 0x10, oname 0x14 | 0x1c | [Spec] |
| `T_CMPL` (l.7978) | exinf 0, mplatr 4, mplsz 8, domid 0xc, oname 0x10 | 0x18 | [Spec] |

Структуры с проверкой размера — в `firmware/include/tk/tkernel.h`. `T_RTSK` и
`T_RSEM` в SMP не изменились (без domid/oname). Хелперы Nikon `0x10172d60/e9c/ede`
пишут поле domid не трогая (TA_DOMID не ставят), имя копируют `FUN_101b11de`.

### 3.4 Атрибуты (общие для T-Kernel 2.0 и SMP) [Spec]

| константа | значение | где |
|---|---|---|
| `TA_ASM` / `TA_HLNG` | 0 / 1 | задачи и обработчики: ассемблер / C |
| `TA_SSTKSZ` | 2 | задать `sstksz` |
| `TA_USERSTACK` | 4 | свой стек `stkptr` |
| `TA_RESID` | 0x10 | задать группу ресурсов |
| `TA_ONAME` (SMP) / `TA_DSNAME` (2.0) | 0x40 | имя объекта |
| `TA_RNG0..3` | 0x000/0x100/0x200/0x300 | уровень защиты (0 = SVC-режим) |
| `TA_ASSPRC` (SMP) | 0x20000 | задать `assprc` |
| `TA_TFIFO` / `TA_TPRI` | 0 / 1 | очередь ожидания: FIFO / по приоритету |
| `TA_CNT` | 2 | семафор: приоритет задаче с меньшим запросом |
| `TA_WSGL` / `TA_WMUL` | 0 / 8 | флаг: одна / много ожидающих |
| `TA_MFIFO` / `TA_MPRI` | 0 / 2 | ящик: сообщения FIFO / по приоритету |
| `TA_INHERIT` / `TA_CEILING` | 2 / 3 | мьютекс: наследование / потолок приоритета |
| `TA_NODISWAI` | 0x80 | запрет снятия ожидания `tk_dis_wai` |
| `TA_STA` / `TA_PHS` | 2 / 4 | циклический обработчик: стартовать сразу / сохранять фазу |
| `TWF_ANDW` / `TWF_ORW` | 0 / 1 | ожидание флага: все биты / любой |
| `TWF_CLR` / `TWF_BITCLR` | 0x10 / 0x20 | после ожидания очистить всё / только совпавшие биты |

Состояния задачи `tskstat`: `TTS_RUN 1, RDY 2, WAI 4, SUS 8, WAS 0xc, DMT 0x10`.
Причины ожидания `tskwait`: `TTW_SLP 1, DLY 2, SEM 4, FLG 8, MBX 0x40, MTX 0x80,
SMBF 0x100, RMBF 0x200, CAL 0x400, ACP 0x800, RDV 0x1000, MPF 0x2000,
MPL 0x4000, EV1..8 0x10000..0x800000`. Состояние системы `sysstat`:
`TSS_TSK 0, DDSP 1, DINT 2, INDP 4, QTSK 8`.

Полные определения: `third_party/tkernel_2/include/tk/syscall.h`, `tk/errno.h`,
`tk/dbgspt.h`, `tk/devmgr.h`.

---

## 4. Механизм системного вызова на ARM

Номера `svc` [Spec, `sysdef_depend.h` + `impl-tef_em1d.txt` §2.8]:

| `svc #` | назначение | есть в EG Z50 [Б] |
|---|---|---|
| 4 | T-Monitor (`tm_*`) | да, 4 обёртки |
| 6 | T-Kernel/OS (код < 0) и расширенный SVC подсистем (код ≥ 0) | да, 62 обёртки |
| 7 | `tk_ret_int` (выход из обработчика `TA_ASM`) | да, 3 места |
| 8 | диспетчер (только ядро) | нет |
| 9 | T-Kernel/DS (`td_*`) | да, 35 обёрток |
| 10 | возврат из обработчика исключения задачи | нет |
| 11 | убить процесс (Extension) | нет |

### 4.1 T-Kernel/OS (`svc #6`, код < 0)

```
r0..r3 = аргументы 1..4
r4     = адрес 5-го аргумента (5-й и далее лежат на стеке вызывающего)
ip     = код функции 0x80000000 | fn<<16 | argc<<8
svc #6
r0     = результат (ID или ER)
```
Каноническая обёртка (так выглядят все 62 обёртки Z50) [Spec, impl §4.4]:
```asm
tk_xxx: stmfd sp!, {r4}          @ сохранить r4
        add   r4, sp, #4         @ r4 -> 5-й аргумент на стеке вызывающего
        stmfd sp!, {lr}
        ldr   ip, =FUNCTION_CODE
        svc   #6
        ldmfd sp!, {lr}
        ldmfd sp!, {r4}
        bx    lr
```
- **lr_svc затирается `svc`.** Вызывать из SVC-режима можно только с сохранённым
  `lr` (обёртка это делает). Из IRQ/ABT/UND-режима напрямую нельзя: сначала
  `ENTER_SVC_MODE` или ручное сохранение `R14_svc`.
- Регистры сохраняются по правилам C (AAPCS): `r0–r3`, `ip` портятся.
- Урок EG-RECON v2: при самодельной обёртке без `push {lr}` возврат уходит в
  ядро. Используйте `push {r4,lr}; add r4,sp,#8; …; pop {r4,pc}`
  (`firmware/image/tk_wrappers.S`).

### 4.2 Расширенный SVC (`svc #6`, код ≥ 0)

Код `fn<<16 | nparams<<8 | ssid`: младший байт — ID подсистемы; при вызове
аргументы складываются в пакет, адрес которого кладётся в `r0`:
```asm
zxxx:   stmfd sp!, {r0-r3}       @ пакет аргументов на стеке
        mov   r0, sp
        stmfd sp!, {lr}
        ldr   ip, =FUNCTION_CODE
        svc   #6
        ldmfd sp!, {lr}
        add   sp, sp, #16
        bx    lr
```
ID подсистем [Spec, `sys/ssid.h`, T2EX `ssid.h`]: CONSIO 1, SERIAL 5, DEVICE 8,
SYSTEM 9, MM 11, FS 12, PM 14, DT 15, SM 16, SEG 17, NET 18, H8IO 25.
В Z50 найдены только CONSIO (`console_out`), SYSTEM (`_GetKernelCommonArea`)
и SEG (кэш) — см. SVC-MAP §2.

### 4.3 T-Kernel/DS (`svc #9`) и T-Monitor (`svc #4`)

Оба — до 4 аргументов в `r0–r3`, код в `ip`, без `r4`:
```asm
td_xxx: stmfd sp!, {lr};  ldr ip, =TDFN_XXX;  svc #9;  ldmfd sp!, {lr};  bx lr
tm_xxx: stmfd sp!, {lr};  ldr ip, =fno;       svc #4;  ldmfd sp!, {lr};  bx lr
```
Нумерация DS в Z50 **совпадает** с официальной `tdfncd.h`.

### 4.4 Как вызвать ядро из своего кода на Z50

1. Проще всего — через обёртку стока: `blx 0x10036094` (`tk_dly_tsk`). Обёртки —
   ARM-код (адрес с битом0 = 0), из Thumb вызываются `blx`.
2. Свой `svc`: взять код **из таблицы Z50** ([`TKERNEL-Z50-SVC-MAP-RU.md`](TKERNEL-Z50-SVC-MAP-RU.md)), а не
   из `tkfncd.h`. Пример: `tk_wai_flg` в Z50 = `0x80300500`, в T-Kernel 2.0 —
   `0x80360500`. Под стоковым ядром последний код означает `tk_ref_mbx`.

---

## 5. T-Kernel/OS: справочник вызовов

Формат: прототип [Spec] · адрес обёртки Z50 [Б] · заметки. «—» — обёртки в EG
нет: вызов, возможно, есть в ядре, но его код неизвестен. Полный список кодов —
в SVC-MAP.

### 5.1 Задачи

| прототип | Z50 | заметки |
|---|---|---|
| `ID tk_cre_tsk(CONST T_CTSK *pk_ctsk)` | `0x10035fdc` [К] | задача создаётся в DORMANT; см. §3.3 |
| `ER tk_del_tsk(ID tskid)` | `0x10036048` | только DORMANT |
| `ER tk_sta_tsk(ID tskid, INT stacd)` | `0x10036444` [К] | `stacd` → `r0` задачи |
| `void tk_ext_tsk(void)` | `0x100360e4` [К] | выход в DORMANT; **обязателен**, `return` из задачи запрещён |
| `void tk_exd_tsk(void)` | `0x1005223c` [К] | выход и удаление (освобождает имя) |
| `ER tk_ter_tsk(ID tskid)` | `0x100364b8` | принудительно завершить другую задачу; ресурсы не освобождаются |
| `ER tk_dis_dsp(void)` / `tk_ena_dsp` | `0x1003606c` / `0x100360bc` | запрет/разрешение диспетчеризации (на SMP — только на своём ядре) |
| `ER tk_chg_pri(ID tskid, PRI tskpri)` | `0x10035e48` | `TPRI_INI`=0 — вернуть исходный |
| `ER tk_chg_slt(ID tskid, RELTIM slicetime)` | `0x10035e70` | квант времени (0 = без квантования) |
| `ER tk_rot_rdq(PRI tskpri)` | — | ротация очереди готовых |
| `ER tk_rel_wai(ID tskid)` | — | снять ожидание → `E_RLWAI` |
| `ID tk_get_tid(void)` | `0x1003619c` | свой ID |
| `ER tk_ref_tsk(ID tskid, T_RTSK *pk_rtsk)` | `0x100362c0` [Г: A] | `tskid`=0 — себя; `T_RTSK` 0x30 байт |
| `ER tk_inf_tsk(ID, T_ITSK*, BOOL clr)` | — | время CPU задачи (есть DS-вариант `td_inf_tsk`) |
| `ER tk_get_reg/tk_set_reg(ID, T_REGS*, T_EIT*, T_CREGS*)` | — | регистры задачи (есть `td_get_reg`) |
| `ER tk_sus_tsk/tk_rsm_tsk/tk_frsm_tsk(ID)` | обёрток нет; коды `0x80180100` / `0x80190100` [Q] | приостановка (SUSPEND). Коды выведены из нумерации ядра и проверены в QEMU (`reports/s139/sus-probe-r2.json`); свои обёртки — [`emulator/tools/nka/exclusive.h`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/tools/nka/exclusive.h). На камере ими пользуются «Змейка без камеры» и эмулятор NES [К, со слов владельца 2026-11-12]. Ограничения — §17.5, §18.1 |
| `ER tk_slp_tsk(TMO tmout)` | `0x100363a8` | заснуть до `tk_wup_tsk` |
| `ER tk_wup_tsk(ID tskid)` | `0x10036550` | разбудить (запросы копятся) |
| `INT tk_can_wup(ID tskid)` | — | сбросить накопленные пробуждения |
| `ER tk_dly_tsk(RELTIM dlytim)` | `0x10036094` [К] | задержка в мс (тик 1 мс) |
| `ER tk_sig_tev(ID, INT tskevt)` / `INT tk_wai_tev(INT waiptn, TMO)` | — | события задачи 1..8 (1–4 заняты системой) |
| `ER tk_dis_wai(ID, UINT waitmask)` / `tk_ena_wai(ID)` | — | запрет причин ожидания |

Форма задачи [Spec, impl §4.6]:
```c
void task(INT stacd, void *exinf);   /* r0 = stacd, r1 = exinf */
```
Начальное состояние: прерывания разрешены, режим по `TA_RNGn` (RNG0 → SVC,
RNG1–2 → SYS, RNG3 → USR), Thumb, если бит0 адреса = 1.

### 5.2 Семафоры, флаги событий, мьютексы

| прототип | Z50 |
|---|---|
| `ID tk_cre_sem(CONST T_CSEM*)` · `ER tk_del_sem(ID)` | `0x10035fb8` · `0x10052b68` |
| `ER tk_sig_sem(ID semid, INT cnt)` · `ER tk_wai_sem(ID, INT cnt, TMO)` | `0x10036384` · `0x1003652c` |
| `ER tk_ref_sem(ID, T_RSEM*)` | — (есть `td_ref_sem 0x10035de8`) |
| `ID tk_cre_flg(CONST T_CFLG*)` · `ER tk_del_flg(ID)` | `0x10035f04` · `0x10052f20` |
| `ER tk_set_flg(ID flgid, UINT setptn)` | `0x10036338` (клей Nikon `0x10173180`) |
| `ER tk_clr_flg(ID flgid, UINT clrptn)` — **оставляет** биты маски (`flg &= clrptn`) | `0x10035e98` (клей `0x10173186` передаёт `~ptn`) |
| `ER tk_wai_flg(ID, UINT waiptn, UINT wfmode, UINT *p_flgptn, TMO)` | `0x10036504` (клей `0x101731ca`) |
| `ER tk_ref_flg(ID, T_RFLG*)` | — (`td_ref_flg 0x10035d58`) |
| `ID tk_cre_mtx(CONST T_CMTX*)` · `ER tk_del_mtx(ID)` | `0x10035f94` · — |
| `ER tk_loc_mtx(ID, TMO)` · `ER tk_unl_mtx(ID)` | `0x100361e8` · `0x100364e0` |

**Клей Nikon `nk_evf_*`** (`0x10173136–0x10173284`, Thumb) принимает не ID, а
**указатель на объект** `NK_EVF { ID id; char name[8]; }` (`tk/tkernel.h`). Свой
код, работающий с флагами стока, может звать клей с тем же указателем, что и сток:

| клей | эквивалент |
|---|---|
| `nk_evf_create(evf, iflgptn, fifo, name)` `0x10173136` | `tk_cre_flg` с `TA_WMUL`, `TA_TFIFO`/`TA_TPRI`, `TA_ONAME` |
| `nk_evf_set(evf, ptn)` `0x10173180` | `tk_set_flg(evf->id, ptn)` |
| `nk_evf_clr(evf, ptn)` `0x10173186` | `tk_clr_flg(evf->id, ~ptn)` — сбросить биты `ptn` |
| `nk_evf_[t]wait_{or,and}[_clr](evf, ptn, p_flgptn[, tmo])` `0x1017318e…0x10173266` | `tk_wai_flg` с `TWF_ORW`/`TWF_ANDW` [`\|TWF_BITCLR`]; без `t` — `TMO_FEVR`, возврат 1; с `t` — возврат 1 при `E_OK`, иначе 0 |

До 2026-11-10 в дереве `0x10173180/86/ca` назывались `tk_set_flg/tk_set_evt/tk_wai_flg`.

### 5.3 Почтовые ящики, буферы сообщений, рандеву

| прототип | Z50 |
|---|---|
| `ID tk_cre_mbx(CONST T_CMBX*)` · `ER tk_del_mbx(ID)` | `0x10035f28` · — |
| `ER tk_snd_mbx(ID, T_MSG *pk_msg)` | `0x100363d0` — сообщение передаётся **указателем**; первые 4 байта (`T_MSG`, 8 с приоритетом) — служебные, их пишет ядро |
| `ER tk_rcv_mbx(ID, T_MSG **ppk_msg, TMO)` | `0x1003620c` |
| `ER tk_ref_mbx(ID, T_RMBX*)` | `0x10036230` |
| `ID tk_cre_mbf(CONST T_CMBF*)` · `ER tk_del_mbf(ID)` | `0x100521f4` · `0x10052218` |
| `ER tk_snd_mbf(ID, CONST void *msg, INT msgsz, TMO)` | `0x100522a8` — сообщение **копируется** |
| `INT tk_rcv_mbf(ID, void *msg, TMO)` → длина | `0x10052260` |
| `ER tk_ref_mbf(ID, T_RMBF*)` | `0x10052284` |
| рандеву `tk_cre_por/cal_por/acp_por/fwd_por/rpl_rdv/ref_por/del_por` | — (в EG нет обёрток) |

### 5.4 Пулы памяти

| прототип | Z50 |
|---|---|
| `ID tk_cre_mpl(CONST T_CMPL*)` · `ER tk_del_mpl(ID)` | `0x10035f70` · — |
| `ER tk_get_mpl(ID, INT blksz, void **p_blk, TMO)` · `ER tk_rel_mpl(ID, void *blk)` | `0x10036150` · `0x10036310` |
| `ER tk_ref_mpl(ID, T_RMPL*)` | `0x10036278` |
| `ID tk_cre_mpf(CONST T_CMPF*)` · `ER tk_del_mpf(ID)` | `0x10035f4c` · — |
| `ER tk_get_mpf(ID, void **p_blf, TMO)` · `ER tk_rel_mpf(ID, void *blf)` | `0x1003612c` · `0x100362e8` |
| `ER tk_ref_mpf(ID, T_RMPF*)` | `0x10036254` |
| `INT tk_get_cfn(CONST UB *name, INT *val, INT max)` (`0x807d0300`, SYSCONF) | `0x10036108` [S] — все 10 вызовов читают `TMax*Id`; функций `_u` в ядре, по-видимому, нет |

На практике Nikon выделяет память своим `malloc`/`free` (`app_api.h`), а не
пулами ядра.

### 5.5 Время, циклические обработчики и будильники

| прототип | Z50 |
|---|---|
| `ER tk_set_tim(CONST SYSTIM*)` · `ER tk_get_tim(SYSTIM*)` · `ER tk_get_otm(SYSTIM*)` | `0x1003635c` · `0x100361c0` · `0x10036174` |
| `ID tk_cre_cyc(CONST T_CCYC*)` · `ER tk_del_cyc(ID)` | `0x10035ee0` · `0x10036024` |
| `ER tk_sta_cyc(ID)` · `ER tk_stp_cyc(ID)` | `0x1003641c` · `0x10036494` |
| `ID tk_cre_alm(CONST T_CALM*)` · `ER tk_sta_alm(ID, RELTIM)` · `ER tk_stp_alm(ID)` | `0x10035ebc` · `0x100363f4` · `0x1003646c` |

`tk_get_otm` — время с момента старта ядра (не меняется `tk_set_tim`). Это
лучшая метка для своих замеров. Обработчики `cyc/alm` выполняются в
независимом от задач контексте: ждать нельзя (`E_CTX`), разрешены только
неблокирующие вызовы (`tk_set_flg`, `tk_wup_tsk`, `tk_sig_sem`,
`tk_snd_mbx`…).

### 5.6 Система и подсистемы

| прототип | Z50 |
|---|---|
| `ER tk_ref_sys(T_RSYS*)` | `0x1003629c` |
| `ER tk_ref_ver(T_RVER*)` | — |
| `ER tk_def_int(UINT dintno, CONST T_DINT*)` | `0x10036000` (вызывается в цикле бута 40 761 раз) |
| `ER tk_def_ssy(ID, CONST T_DSSY*)`, `tk_sta_ssy/cln_ssy/evt_ssy/ref_ssy`, `tk_cre_res/del_res/get_res` | — |
| SMP: `tk_cre_dom/del_dom/ref_dom`, `tk_fnd_xxx(domid, oname)` (ID по имени), `tk_get_prc()` (номер ядра) | — (только в ядре, если есть) |

---

## 6. Обработчики прерываний и исключений [Spec, impl-tef_em1d §2.11, §4.5]

```c
typedef struct t_dint { ATR intatr; FP inthdr; } T_DINT;
ER tk_def_int(UINT dintno, CONST T_DINT *pk_dint);   /* pk_dint = NULL — удалить */
```

**`TA_HLNG` (на C):** `void inthdr(UINT dintno, void *sp)`. Ядро переводит CPU в
SVC-режим; на входе `I=1`, `A=1`. Возврат — обычный `return`, ядро само
выполнит отложенную диспетчеризацию. Внутри можно звать только неблокирующие
вызовы.

**`TA_ASM`:** адрес кладётся прямо в таблицу векторов. Флаг
«независимой части» (`taskindp`) ядро **не** выставляет: нужно сделать
`taskindp++` / `taskindp--` самому (при запрещённых прерываниях). Выход —
`svc #7` (`tk_ret_int`) со стеком `[R14_svc, ip, lr, SPSR]` либо макрос
`INT_RETURN` без диспетчеризации.

**FIQ:** вне ОС. Никаких вызовов ядра, `TA_HLNG` нельзя.

Управление контроллером (T-Kernel не трогает контроллер сам — это делает
обработчик) [Spec, `syslib_depend.h`]:
```c
UINT disint(void);  UINT enaint(UINT intsts);        /* DI(x) / EI(x) — CPSR.I,A */
void SetIntMode(INTVEC, UINT mode);   /* IM_ENA 1, IM_DIS 0, IM_LEVEL 0x200, IM_EDGE 0, IM_HI 0, IM_LOW 0x100, IM_BOTH 0x400 */
void EnableInt(INTVEC); void DisableInt(INTVEC); void ClearInt(INTVEC); BOOL CheckInt(INTVEC);
```

**Z50:** контроллер — GIC (SPI-номер = INTID). Шаблон стока: `модуль_init →
tk_def_int(INTID, dispatcher)`; диспетчер читает cause-регистр блока и
вызывает ISR, ISR делает `tk_set_flg`, а задача ждёт флаг
([TASK-ATLAS.md](TASK-ATLAS.md), 35 регистраций). Порт EG-RECON v2: таймер
CNTP — PPI 29; IPI ядра — SGI 1 (`TSmpcallIpiIrq`).

---

## 7. T-Kernel/SM

### 7.1 Менеджер устройств [Spec, `tk/devmgr.h`; TEF040-S216 — стандартные драйверы]

Со стороны приложения (расширенный SVC, подсистема DEVICE = 8):
```c
ID tk_opn_dev(CONST UB *devnm, UINT omode);      /* TD_READ 1, TD_WRITE 2, TD_UPDATE 3, TD_EXCL 0x100 */
ER tk_cls_dev(ID dd, UINT option);
ER tk_srea_dev(ID dd, W start, void *buf, W size, W *asize);    /* синхронно */
ER tk_swri_dev(ID dd, W start, CONST void *buf, W size, W *asize);
ID tk_rea_dev / tk_wri_dev(..., TMO);  ID tk_wai_dev(ID dd, ID reqid, W *asize, ER *ioer, TMO);
ID tk_ref_dev(CONST UB *devnm, T_RDEV*);  INT tk_lst_dev(T_LDEV*, INT start, INT ndev);
```
`start` ≥ 0 — номер блока данных, `start` < 0 — атрибут устройства
(`TDN_EVENT −1`, `TDN_DISKINFO −2`, `TDN_DISPSPEC −3`…).

Со стороны драйвера:
```c
ID tk_def_dev(CONST UB *devnm, CONST T_DDEV *ddev, T_IDEV *idev);
/* T_DDEV: exinf, drvatr, devatr, nsub, blksz, openfn, closefn, execfn, waitfn, abortfn, eventfn */
ER  openfn (ID devid, UINT omode, void *exinf);
ER  closefn(ID devid, UINT option, void *exinf);
ER  execfn (T_DEVREQ *req, TMO tmout, void *exinf);
INT waitfn (T_DEVREQ *req, INT nreq, TMO tmout, void *exinf);
ER  abortfn(ID tskid, T_DEVREQ *req, INT nreq, void *exinf);
INT eventfn(INT evttyp, void *evtinf, void *exinf);   /* TDV_SUSPEND −1, TDV_RESUME −2 */
```
Готовые прослойки (`lib/libdrvif`):
- **SDI** (`device/sdrvif.h`): синхронный драйвер, `read/write` выполняются в
  контексте вызывающего. `SDefDevice(&SDefDev, &idev, &sdi)`. Пример — драйвер
  часов `driver/tef_em1d/clk` (`"CLOCK"`).
- **GDI** (`device/gdrvif.h`): очередь запросов и задача драйвера:
  `GDefDevice`, цикл `GDI_Accept(&req, DRP_NORMREQ, tmo)` → обработка →
  `GDI_Reply`. Пример — сетевой драйвер T2EX `"Neta"`.

Точка входа драйвера: `ER XxxDrv(INT ac, UB *av[])` — `ac ≥ 0` старт, `ac < 0` стоп.

**Z50:** менеджер устройств не используется прошивкой (§2.2). Регистрировать
свой драйвер через `tk_def_dev` можно только если подсистема DEVICE в ядре
вообще есть. Проверка: код `0x00010208` (`tk_opn_dev`) — вернёт `E_RSFN`, если
подсистемы нет. Не проверено.

### 7.2 Память, конфигурация, блокировки [Spec, `tk/sysmgr.h`, `tk/util.h`]

```c
void *Vmalloc(size_t) / Vcalloc / Vrealloc / Vfree;   /* память задачи (может свопиться в MMU-системах) */
void *Kmalloc(size_t) / Kcalloc / Krealloc / Kfree;   /* резидентная память ядра */
ER   tk_get_smb(void **addr, INT nblk, UINT attr);  ER tk_rel_smb(void*);   /* системные страницы */
INT  tk_get_cfn(CONST UB *name, INT *val, INT max);   /* число из SYSCONF по имени */
INT  tk_get_cfs(CONST UB *name, UB *buf, INT max);    /* строка из SYSCONF */
ER   CreateLock(FastLock*, CONST UB *name); void Lock(FastLock*); void Unlock(FastLock*);  /* быстрые мьютексы */
ER   CreateMLock / MLock(lock, no) / MUnlock;          /* 32 независимых блокировки в одной */
void WaitUsec(UINT us); void WaitNsec(UINT ns);        /* активное ожидание */
```
В Z50 `tk_get_cfn`-подобный парсер читает текст SYSCONF @ `0x10552080` из
`0x10038a7c` [Б]; публичная точка вызова не найдена.

### 7.3 Кэш и адреса [Spec, `tk/sysext.h`]

```c
ER  FlushMemCache(void *laddr, INT len, UINT mode);   /* TCM_ICACHE 1, TCM_DCACHE 2 */
INT SetCacheMode(void *addr, INT len, UINT mode);     /* CM_OFF 1, CM_WB 2, CM_WT 3 */
INT ControlCache(void *addr, INT len, UINT mode);     /* CC_FLUSH 1, CC_INVALIDATE 2 */
INT CnvPhysicalAddr(CONST void *vaddr, INT len, void **paddr);
ER  MapMemory(CONST void *paddr, INT len, UINT attr, void **laddr);
```
Z50: две SEG-обёртки **используются** (до 2026-11-10 G6 ошибочно считал их
мёртвыми) [S, дизассемблер]:

| обёртка | код | вызовы | аргументы |
|---|---|---|---|
| `seg_svc_010a` `0x10035aac` | `0x010a0411` | `0x1052840e`, `0x1052843e`, `0x105284f8` (модуль 0x1052, копирование DMA-буфера) | `(addr, len, mode, 2)`: mode 2 перед чтением буфера, 1 перед отдачей — как `CC_INVALIDATE`/`CC_FLUSH` у `ControlCache` |
| `seg_svc_010b` `0x10035ad4` (из Thumb — переходник `0x10035ad0`) | `0x010b0211` | `lib/cache` `0x101db008`, `0x101db044` (хвостом `b.w`) | `(3, 2)` — операция над всем кэшем, когда диапазон > 0x45000 Б; меньше — построчно `mcr p15,0,rX,c7,c10,1` + `dsb` |

Смысл 4-го аргумента (всегда 2) не установлен; официальные номера 0x010a/0x010b
(`FlushMemCache`/`SetCacheMode`, argc 3) к Z50 не подходят. Для своего кода
надёжнее прямая последовательность `dsb; mcr p15,0,rX,c7,c5,0; dsb; isb` (I-cache)
и `cache_clean_invalidate` из `app_api.h`.

### 7.4 Подсистемы (расширенные SVC) [Spec]

```c
typedef struct { ATR ssyatr; PRI ssypri; FP svchdr, breakfn, startupfn, cleanupfn, eventfn; INT resblksz; } T_DSSY;
ER tk_def_ssy(ID ssid, CONST T_DSSY*);              /* NULL — удалить */
INT svchdr(void *pk_para, FN fncd);                 /* пакет аргументов + код функции */
```
Так можно добавить в ядро свой «системный вызов». На Z50 обёртки `tk_def_ssy`
нет, поэтому код неизвестен — не применять.

---

## 8. T-Kernel/DS — отладочная поддержка [Spec, `tk/dbgspt.h`]

В Z50 есть **35 обёрток DS** (`svc #9`), нумерация официальная (SVC-MAP, табл. 2).
Это готовый инструмент для отладки своих патчей.

| задача | вызов | Z50 |
|---|---|---|
| список всех задач | `INT td_lst_tsk(ID list[], INT nent)` → число | `0x10035c94` |
| состояние задачи + **адрес входа и стеки** | `ER td_ref_tsk(ID, TD_RTSK*)` (0x44 байта: …, `task`, `stksz`, `sstksz`, `istack`, `isstack`) | `0x10035e18` |
| время CPU задачи | `ER td_inf_tsk(ID, TD_ITSK*, BOOL clr)` | `0x10035b8c` |
| регистры задачи | `ER td_get_reg(ID, T_REGS*, T_EIT*, T_CREGS*)` | `0x10035b28` |
| имя объекта | `ER td_ref_dsname(UINT type, ID, UB *name)` (`TN_TSK 1, SEM 2, FLG 3, MBX 4, MBF 5, POR 6, MTX 7, MPL 8, MPF 9, CYC 10, ALM 11`) | `0x10035d40` |
| состояние объектов | `td_ref_sem/flg/mbx/mtx/mbf/mpf/mpl/cyc/alm/sys` | `0x10035de8`… |
| кто ждёт объект | `td_sem_que/flg_que/mbx_que/mtx_que/mpf_que/mpl_que(ID, ID list[], INT)` | `0x10035e30`… |
| списки объектов | `td_lst_sem/flg/mbx/mtx/mbf/por/mpf/mpl/cyc/alm` | `0x10035c7c`… |
| **трассировка вызовов** | `ER td_hok_svc(CONST TD_HSVC{FP enter; FP leave;}*)` | `0x10035b74` |
| трассировка переключений задач | `ER td_hok_dsp(CONST TD_HDSP{FP exec; FP stop;}*)` | `0x10035b40` |
| трассировка прерываний | `ER td_hok_int(CONST TD_HINT{FP enter; FP leave;}*)` | `0x10035b5c` |

Прототипы хуков [Spec, TEF021-S002 «td_hok_svc», стр. ~430]:
```c
void *enter(FN fncd, TD_CALINF *calinf, ...);   /* fncd = код вызова; далее аргументы; для расш. SVC — VP pk_para */
                                                /* TD_CALINF на ARM: { void *ssp; void *r11; } (impl §4.9) */
void  leave(FN fncd, INT ret, void *exinf);     /* exinf — то, что вернул enter */
void  exec(ID tskid, INT lsid);  void stop(ID tskid, INT lsid, UINT tskstat);
void  enter(UINT dintno); void leave(UINT dintno);
```
Хуки работают в контексте вызова: никаких вызовов ядра, только запись в
кольцевой буфер. Хуки глобальные; передача `NULL` их снимает. На SMP хук
`enter` вызывается на обоих ядрах, буфер нужно защищать атомарно (`ldrex/strex`).

Ограничения: `TD_HSVC` и прочие — отладочные. Включена ли их реализация в
ядре Z50, неизвестно; проверка — вызвать `td_hok_dsp` и посмотреть код
возврата (`E_OK` или `E_NOSPT`/`E_RSFN`). Это закрывает опыт CAM-SVC.

---

## 9. T-Monitor [Spec, `tm/tmonitor.h`, impl-tef_em1d §3]

| fno | вызов | в Z50 |
|---|---|---|
| 0 | `void tm_monitor(void)` — войти в монитор | `0x10052180` |
| 1 | `INT tm_getchar(INT wait)` | — |
| 2 | `INT tm_putchar(INT c)` | `0x10052194` |
| 3 | `INT tm_getline(UB *buff)` | — |
| 4 | `INT tm_putstring(const UB *buff)` | `0x100521a8` |
| 5 | `INT tm_command(const UB *buff)` | — |
| 6–8 | `tm_readdisk/tm_writedisk/tm_infodisk` | — |
| 9 | `void tm_exit(INT mode)` — останов/сброс системы | `0x100521bc` |
| 255 | `INT tm_extsvc(INT fno, INT p1, INT p2, INT p3)` | — |

Команды монитора (на T-Engine, через RS-232): `D/DB/DH/DW` дамп, `M` правка,
`F` заполнение, `SC` поиск, `CMP`, `MOV`, `IB/IH/IW`, `OB/OH/OW` порты, `DA`
дизассемблер, `R` регистры, `B/BC` точки останова, `G` запуск, `S/N` шаг,
`BTR` обратная трасса, `LO` загрузка (S-формат, XMODEM), `RD/WD/ID/BD` диск,
`KILL`, `WROM`, `FLLO`, `H`.

Источник на английском: T-Monitor Specification 1.00.00
(`pdf_extra/TEF020-S002-01.00.00_en.pdf`; команды — txt l.255-300, функции —
l.915-1145, загрузка §5 — l.1151). По спеке `tm_putchar/tm_putstring` пишут «на
отладочную консоль», LF раскрывается в CR+LF, Ctrl-C прерывает вывод (возврат −1);
номера функций `tm_extsvc` зависят от реализации. Японская редакция 1.00.01
(`pdf/th_specifications_ja_TEF020-S002-01.00.01_ja.pdf`) на минорную версию новее.
SMP-спека прямо говорит: «T-Monitor is not part of T-Kernel» (TEF021-S002 l.498).

**Z50:** в ядре есть своя консоль поверх буфера сообщений (`0x1003a80c/910/9a4/a70`,
до 2026-11-10 отсутствовала в дереве): задача приоритета 6 читает `tk_rcv_mbf` и
выводит через `console_out` (CONSIO), а до её запуска и при ошибке текст идёт
посимвольно в `tm_putchar` (подробно — SVC-MAP, таблица «прочие механизмы»).

Монитор есть, но куда идёт `tm_putstring`, неизвестно (UART на плате?).
Ядро на фатальных ошибках делает `tm_putstring(сообщение)` (`FUN_100521a8`), затем
`tm_exit` (`FUN_100521bc`); пример — `FUN_10038a14`. Декомпилятор показывает
вызовы `FUN_100521a8` внутри «обёрток» (например, в `tk_cre_tsk`): это ошибка
разметки границ функций (Ghidra склеила обёртку с соседним кодом ядра), а не
логика обёртки.

---

## 10. T2EX — расширение T-Kernel 2.0 (справочно; в Z50 отсутствует)

Исходники: github.com/tron-forum/t2ex (T-License 2.x; сетевой стек BSD — под BSD).
Описание: `third_party/tron_forum/pdf_extra/github/t2ex_doc_en_t2ex-guide.txt`,
`…impl-t2exl.txt`. Подключается копированием `t2ex_source` поверх
`tkernel_source` и сборкой в `kernel/sysmain/build_t2ex/tef_em1d`.
Инициализация в `usermain`: `dt_main(0,0); pm_main(0,0); fs_main(0,0);
so_main(0,0); libc_stdio_init();`.

Факты из документов T2EX (добавлено 2026-11-13, `pdf_extra/github/`):
- T2EX требует T-Kernel **2.02.00 или новее** и ставится поверх неизменённого
  кода ядра (`t2ex_doc_ja_t2ex-guide.txt` l.83-91). К ядру Z50 (SMP 1.00.01) он
  не подходит.
- Диспетчер T2EX при переключении задач выполняет `clrex`, чтобы `ldrex/strex`
  работали корректно (`t2ex_doc_en_impl-t2exl.txt` l.39-43). Делает ли это
  диспетчер Z50, не проверено [Г] — см. §16.3.
- Настройки MMU задаёт T-Monitor при старте, менять их после этого нельзя
  (там же, l.85-87; значения `SCTLR.AFE=1, TRE=1, PRRR=0x000a8aa4,
  NMRR=0x44e048e0` — l.89-99, для эталонной платы, не для Z50).
- Все функции T2EX потокобезопасны; защита памяти работает без виртуальной
  памяти (`txt/up_2015_11_t2EX-t2_111214.txt` l.17-21).
- T2EX останавливается сразу после выхода из `appl_main`
  (`t2ex_doc_en_Ver2.01.00.txt` l.53).

### 10.1 Сеть (`so_*`, подсистема NET = 18)

BSD-подобный стек IPv4 TCP/UDP/raw. Ошибки возвращаются как отрицательный
`ER`, не через `errno`.
```c
int so_socket(int domain, int type, int protocol);      /* AF_INET 2; SOCK_STREAM 1, DGRAM 2, RAW 3 */
ER  so_bind(int sd, const struct sockaddr*, socklen_t); ER so_listen(int sd, int backlog);
int so_accept(int sd, struct sockaddr*, socklen_t*);    ER so_connect(int sd, const struct sockaddr*, socklen_t);
int so_read/so_write(int sd, void*, size_t);  int so_recv/so_send(int sd, void*, size_t, int flags);
int so_recvfrom/so_sendto(..., struct sockaddr*, socklen_t);  ER so_close(int); ER so_shutdown(int, int how);
int so_select(int nfds, fd_set*, fd_set*, fd_set*, struct timeval*);  /* + _ms(TMO), _us(TMO_U) */
ER  so_getsockopt/so_setsockopt(int sd, int level, int opt, void*, socklen_t*);
int so_getaddrinfo(const char *node, const char *serv, const struct addrinfo *hints,
                   struct addrinfo **res, void *buf, size_t bufsz, struct timeval *tmo);
ER  so_ifattach(const char *devnm);   /* привязать сетевой драйвер, напр. "Neta" */
int so_resctl(int cmd, void *buf, size_t);   /* DNS: SO_RES_ADD_SERVER 5, ADD_DOMAIN 9, ADD_TABLE 1 */
int so_rtlist(...);  int so_getifaddrs(...);  ER so_break(ID tskid);  /* прервать блокирующий вызов */
```
Код функции = `fn<<16 | nargs<<8 | 18`, например `so_socket` = `0x00160312`.
DHCP в стеке нет: `dhclient.c` — пример поверх BPF. Сетевой драйвер — GDI с
атрибутами `DN_NETEVENT −100, DN_NETRESET −103, DN_NETADDR −105 (MAC),
DN_NETDEVINFO −110, DN_NETSTINFO −111, DN_NETRXBUF −113, DN_NETRXBUFSZ −114,
DN_NETMCASTLIST −115`; запись блока 0 = отправка кадра; `IFC_WLAN = 16`.

**Z50:** сеть Wi-Fi/BT живёт на отдельном процессоре ARM926 (BCM43455) и
управляется через IPCU ([ARM926-RU.md](ARM926-RU.md)), а не через T2EX. Для
своего сетевого кода нужен драйвер поверх IPCU, а не `so_*`.

### 10.2 Файлы (`fs_*`, FS = 12)

```c
int fs_open(const char *path, int oflag, ...);  /* O_RDONLY 0, O_WRONLY 1, O_RDWR 2, O_APPEND 8, O_CREAT 0x200, O_TRUNC 0x400 */
int fs_read/fs_write(int fd, void*, size_t);  off_t fs_lseek(int, off_t, int);  ER fs_close(int);
ER  fs_stat/fs_fstat, fs_mkdir, fs_rmdir, fs_rename, fs_unlink, fs_sync, fs_getdents, fs_statvfs;
ER  fs_attach(const char *devnm, const char *connm, const char *fimpnm, int flags, void *info);
```
FAT12/16/32 + LFN встроены (`FIMP_FAT`). **Z50:** не используется; у Nikon свой
API `A:\…` поверх контекста из 12 слов (`+0` путь, `+4` режим, `+8` хэндл):

| действие | адрес | класс |
|---|---|---|
| задать путь `file_path(ctx, "A:\\…")` | `0x102e3642` | [К] S20 |
| открыть `file_open(ctx, mode, 0)`; успех = `0x04390080` | `0x102e3646` | запись `0x301` [К]; чтение `0` [К] (так загрузчик S138 читает приложение); `0x101` в QEMU — отказ |
| **читать через контекст** `(ctx, buf, len, &got)` | **`0x102e37b8`** | [Q] + [К] — проверенный путь чтения |
| писать `file_write(handle, buf, len, &put)` | `0x102924fa` | [К] S20 |
| закрыть `file_close(ctx)` | `0x102e36d2` | [К] S20 |
| низкоуровневое чтение по хэндлу (опкод 8) | `0x102924ca` | [S] — напрямую не использовать, брать `0x102e37b8` |

Готовые помощники: `z50_open_read`, `z50_read` в [`emulator/tools/nka/z50.h`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/tools/nka/z50.h)
(читают порциями по 16 КБ в память из `malloc`). Правила чтения — §17.4.

### 10.3 Загрузка программ (`pm_*`, PM = 14) и календарь (`dt_*`, DT = 15)

```c
ID pm_load(const struct pm *prog, UINT attr, pm_entry_t **entry);  /* PM_FILE 1 / PM_PTR 2; перемещаемый ELF */
ID pm_loadspg(const struct pm *prog, INT ac, UB *av[]);           /* системная программа (драйвер/подсистема) */
ER pm_status(ID, struct pm_stat*);  ER pm_unload(ID);
typedef int pm_entry_t(BOOL startup, void *arg);
ER dt_localtime(time_t, const struct tzinfo*, struct tm*); dt_mktime; dt_strftime; dt_gmtime; dt_tzset;
```
Идея `pm_load` (перемещаемый ELF + точка входа `entry(startup, arg)`) — образец
для нашего формата NKA1 ([LOADER-AND-APPS-RU.md](LOADER-AND-APPS-RU.md)).
Подход тот же: загрузить, применить релокации, сбросить кэш, вызвать `entry`.
Загрузчик NKA1 реализован и работает на камере с S138 — см. §17.

---

## 11. Встроенный в Z50 отладчик Nikon «DebugTool» [Б+S]

В модуле `services/settings` найден диагностический инструмент Nikon,
построенный на T-Kernel/DS:

| функция | адрес | что делает |
|---|---|---|
| Task Monitor | `FUN_101ab474` (callers 0 — вызывается по указателю) | обходит ID задач, для каждой вызывает `td_ref_tsk` (`0x10035e18`) и `td_inf_tsk` (`0x10035b8c`), печатает `"name" ID= Core= Pri= Rate=xx.xx` (% CPU), группируя по ядру 1/2/SMP |
| строка задачи | `FUN_101ab3fc` | `td_ref_dsname` (`0x10035d40`) → имя, деление времени → проценты |
| Time Measure | `FUN_101ab2e4` (+ `…_End`) | до 20 именованных замеров (Max/Min/Ave) |
| запись в файл | `FUN_101ab5ae`, `FUN_101ab5ec` → `FUN_101ab968` | `A:\DEBUG.BIN`, `%s\DEBUG%03u.BIN`, `%s\DEBUG%03u.%s` |
| печать | `FUN_101aaffe` | printf-подобный вывод DebugTool (куда — не проверено) |

Это подтверждает три вещи:
1. Нумерация `svc #9` в таблице SVC-MAP верна (код Nikon зовёт DS по нашим адресам).
2. Реализация DS в ядре Z50 **включена**: иначе инструмент не имел бы смысла [Г, сильная].
3. Байт `+0x10` дескриптора задачи Nikon = ядро (0 = SMP/любое, 1, 2).

Использование: вызвать `FUN_101ab474` из своей задачи (как делает S27-логгер)
и перенаправить `FUN_101aaffe` в файл. Получится **готовый «top» для камеры**:
загрузка CPU по задачам. Аргументы `FUN_101ab474(p1,p2,p3)` пока не разобраны;
`FUN_101ab23a` вызывается в начале и в конце (старт/стоп окна измерения).
Дальнейший шаг — найти таблицу, где лежит указатель на `0x101ab475`.

---

## 12. Рецепты для Z50

### 12.1 Своя задача (проверено S27 на камере)

```c
/* адреса — стока C2.60, см. TKERNEL-Z50-SVC-MAP-RU.md */
typedef int (*cre_tsk_t)(const void *ctsk);
typedef int (*sta_tsk_t)(int tskid, int stacd);
typedef int (*dly_tsk_t)(unsigned ms);
typedef void (*exd_tsk_t)(void);

struct smp_ctsk {                  /* SMP T-Kernel T_CTSK, 0x38 байт */
    void *exinf; unsigned tskatr; void (*task)(int, void *); int itskpri;
    int stksz, sstksz; void *stkptr, *uatb; int lsid, resid, domid;
    unsigned assprc; char oname[8];
};

static void my_task(int stacd, void *exinf)
{
    for (int i = 0; i < 100 && !stop_requested(); i++) {
        do_work();
        ((dly_tsk_t)0x10036094)(33);       /* tk_dly_tsk, мс */
    }
    ((exd_tsk_t)0x1005223c)();             /* tk_exd_tsk: выйти и удалить (имя освобождается) */
}

int start_my_task(void)
{
    struct smp_ctsk c = {0};
    c.tskatr  = 0x01 | 0x40;               /* TA_HLNG | TA_ONAME */
    c.task    = my_task;                   /* Thumb-функция: бит0=1 ставит компилятор */
    c.itskpri = 120;                       /* ниже сервисов стока; не выше 100 без нужды */
    c.stksz   = 0x2000;
    memcpy(c.oname, "MYAPP\0\0", 8);       /* уникальное! иначе E_ONAME 0xffbb0000 */
    int id = ((cre_tsk_t)0x10035fdc)(&c);
    if (id < 0) return id;
    return ((sta_tsk_t)0x10036444)(id, 0);
}
```
Проще и надёжнее использовать хелпер стока `task_create_helper` (`0x10172c6a`)
с дескриптором Nikon (§3.3). Так сделана S27-задача
([EMU-EXPERIMENTS-RU.md](EMU-EXPERIMENTS-RU.md)).

### 12.2 Синхронизация со стоком через флаг события

```c
UINT ptn;
ER er = tk_wai_flg(flgid, 0x2, TWF_ORW | TWF_BITCLR, &ptn, 3000);   /* 0x10036504 */
if (er == E_TMOUT) { /* 3 с без события */ }
```
Чужие флаги **не очищать** `TWF_CLR`: сток ждёт эти биты. Для подсматривания
используйте `td_ref_flg` (`0x10035d58`), он ничего не меняет.

### 12.3 Снимок всех задач (для лога)

```c
ID ids[512]; int n = td_lst_tsk(ids, 512);          /* 0x10035c94 */
for (int i = 0; i < n; i++) {
    TD_RTSK r; UB name[8];
    if (td_ref_tsk(ids[i], &r) == E_OK) {           /* 0x10035e18 */
        td_ref_dsname(1 /*TN_TSK*/, ids[i], name);  /* 0x10035d40 */
        log("%3d %.8s pri=%d st=%x wait=%x wid=%d entry=%p\n",
            ids[i], name, r.tskpri, r.tskstat, r.tskwait, r.wid, r.task);
    }
}
```
`TD_RTSK` в SMP T-Kernel может содержать дополнительные поля (домен,
процессор). Буфер брать с запасом (≥ 0x80 байт) [Г].

### 12.4 Трассировка системных вызовов (замена QEMU-журнала на камере)

```c
static volatile unsigned ring[1024]; static volatile unsigned head;
static void *hk_enter(int fncd, void *calinf, ...) {
    unsigned i = __atomic_fetch_add(&head, 1, __ATOMIC_RELAXED) & 1023;
    ring[i] = fncd; return 0;
}
static void hk_leave(int fncd, int ret, void *exinf) {}
static const struct { void *enter, *leave; } hs = { hk_enter, hk_leave };
td_hok_svc(&hs);     /* 0x10035b74; потом td_hok_svc(NULL) */
```
Без вызовов ядра, без printf внутри хука. Короткая сессия, затем снять.
Риск: по пирамиде — сначала QEMU (EG-RECON v2 поддерживает `td_hok_*`, если
включён DS).

### 12.5 Обработчик прерывания своего блока

```c
static void my_isr(UINT dintno, void *sp) { clear_cause(); tk_set_flg(myflg, 1); }
T_DINT d = { 1 /*TA_HLNG*/, (FP)my_isr };
tk_def_int(INTID, &d);   /* 0x10036000. ВНИМАНИЕ: перезапишет обработчик стока, если INTID занят */
```
Перед этим посмотрите в TASK-ATLAS, занят ли INTID: 35 регистраций стока
перечислены там.

---

## 13. Грабли и правила безопасности

1. **Номера вызовов Z50 ≠ T-Kernel 2.0** (правило −6). Неверный код почти
   всегда попадает в **другой существующий** вызов, а не возвращает `E_RSFN`.
2. **Из задачи нельзя `return`**: только `tk_ext_tsk`/`tk_exd_tsk` (урок
   EG-RECON v2: возврат прыгает по мусорному `lr`).
3. **Имена уникальны** (`E_ONAME`). `tk_ext_tsk` оставляет задачу (и имя) за
   собой, `tk_exd_tsk` освобождает их.
4. **SMP:** две задачи вашего кода могут идти одновременно на двух ядрах.
   `tk_dis_dsp` и запрет прерываний не дают взаимоисключения между ядрами.
   Используйте мьютекс/семафор ядра или `ldrex/strex`.
5. **Кэш:** после записи кода в RAM — clean D-cache + invalidate I-cache на
   **обоих** ядрах (или запуск через задачу, привязанную `assprc` к ядру, где
   сделан сброс).
6. **Приоритеты:** число меньше — приоритет выше. Своё — 120…140, иначе можно
   голодом остановить сервисы стока (watchdog/кирпич). Не крутить циклы без
   `tk_dly_tsk`.
7. **Контекст обработчика:** в `cyc/alm/int`-обработчиках только неблокирующие
   вызовы; ожидание → `E_CTX`.
8. **lr_svc:** `svc` из SVC-режима без сохранения `lr` ломает возврат (урок
   EG-RECON v2, `tk_wrappers.S`).
9. **Не трогать** NVRAM, блоки `0x2016/0x2017/0x202c`, F001/F02E и фото-путь
   ([LOADER-AND-APPS-RU.md](LOADER-AND-APPS-RU.md) §2).
10. **`tm_exit`** = выключение/сброс камеры. Не вызывать «для проверки».
    Что именно он делает на Z50, не известно: в QEMU вызов не возвращается,
    на камере не пробовали (§17.6).
11. **Запрет прерываний не даёт атомарности на SMP**: второе ядро продолжает
    работать (§16.2).
12. **`tk_dis_dsp` не вложенный**: один `tk_ena_dsp` снимает запрет, сколько бы
    раз ни вызывали `tk_dis_dsp`. Ждущий вызов при запрете → `E_CTX` (§16.2).
13. **`tk_sus_tsk`/`tk_ter_tsk` на чужую задачу** могут остановить её посреди
    выделения памяти и привести к взаимной блокировке (§18.1). Допустимо только
    так, как в §17.5.
14. **При выходе задачи ядро освобождает только мьютексы.** Семафоры, блоки
    памяти, файлы и `malloc` освобождать самому (§18.1).
15. **Пробуждения копятся**: `tk_wup_tsk` для неспящей задачи запоминается, и
    следующий `tk_slp_tsk` вернётся сразу. `tk_wup_tsk` не будит саму себя (§18.2).
16. **Тайм-аут 1 мс срабатывает на втором тике**, то есть через 1–2 мс; при
    `E_TMOUT` состояние объектов не меняется (§18.2).
17. **Коды ошибок μITRON `E_NOID`, `E_WBLK`, `E_BOVR` в T-Kernel не определены**;
    −34 здесь `E_LIMIT` (§18.5).
18. **Данные с карты читать только в память из `malloc`** и после
    `cache_clean_inval`; экран читает память мимо кэша — после рисования
    `cache_clean` (§17.4).
19. **Область прошивки `0x10020000…` для процессора только для чтения**: запись
    туда вызывает Data abort [Q] (`emulator/guest_store_probe.py`).

---

## 14. Пробелы: что ещё не известно

| # | вопрос | как закрыть |
|---|---|---|
| ~~G1~~ | **закрыт 2026-11-10 [S]:** вырезаны исключения задач (гипотеза A), `0x100362c0` = `tk_ref_tsk` — у всех 4 вызовов буфер 0x30–0x34 Б (`T_RTSK`), за ним имя задачи на +0x30 | SVC-MAP §1 |
| ~~G2~~ | **закрыт 2026-11-10 [S]:** `0x10036108` = `tk_get_cfn` (ни `get_mpf_u`, ни `sta_alm_u`): 10 вызовов `("TMax*Id", &val, 3)` | SVC-MAP §6 |
| G3 | коды вызовов **без обёрток в EG** (`tk_rel_wai`, `tk_sus_tsk`, `tk_ref_ver`, `tk_def_ssy`, `tk_get_prc`, `tk_fnd_*`…). Спеки кодов не дают: «specific values for the function code … are implementation-defined» (TEF021-S002 l.2384; то же TEF020-S001 l.1756), так что правило −6 остаётся эмпирическим. Зато известен состав: в SMP **нет** всех `_u`-вызовов T-Kernel 2.0 и `tk_ref_idv`, **есть** `tk_cre/del/ref_dom`, `tk_get_kdm`, `tk_get_prc`, `tk_fnd_*`, `tk_dmi_*` (l.9213-10036) | в ядре `0x1003xxxx` найти таблицу `_svctbl` (массив указателей) и сопоставить с телами |
| ~~G4~~ | **закрыт 2026-11-10 [Spec+S]:** раскладки `T_Cxxx` по англ. SMP-спеке (§3.3); `T_CFLG`, `T_CSEM`, `T_CMTX` сверены по местам создания (`0x10173136`, `0x10172d60`, `0x10172e9c/ede`) | §3.3 |
| G5 | `TD_RTSK` SMP: **по спеке** 17 полей = 0x44 Б (T_RTSK + `task, stksz, sstksz, istack, isstack`, без domid/oname; TEF021-S002 l.13458) [Spec]; осталось сверить, не дописала ли реализация поля | дизассемблировать `FUN_101ab474` (размер буфера `local_74`) |
| G6 | **исправлено 2026-11-10 (ночь):** прежний вывод «SEG-обёртки не используются» был неверен — поиск не учитывал `blx` в ARM и `b.w` в переходник. `seg_svc_010a(addr, len, mode, 2)` — 3 вызова, `seg_svc_010b(3, 2)` — 2 (через `0x10035ad0`); сигнатуры заведены в Гидру (§7.3). Открыто: смысл 4-го аргумента | QEMU: перехват `svc #6` с кодом `0x010a0411` |
| G7 | куда выводят `tm_putstring` и `FUN_101aaffe` (спека T-Monitor: «на отладочную консоль», физический порт не задан) | QEMU: перехват `svc #4`; на камере — ничего не видно без UART |
| G8 | есть ли подсистема DEVICE в ядре | `svc #6` с кодом `0x00010208` → `E_RSFN`? (QEMU с ядром стока) |
| G9 | вызов DebugTool Task Monitor (`0x101ab474`): аргументы и таблица-владелец | поиск указателя `0x101ab475` в данных |

Документы-источники, которых **нет** локально: документация eSOL eT-Kernel;
слайды UID910-W001-110324 (нет снимка в Wayback). Английские спецификации
(SMP T-Kernel, T-Kernel 2.0, T-Monitor и др.) скачаны 2026-11-10 из Web Archive.

---

## 15. Каталог документации

Корень: `third_party/tron_forum/`. Подробные описания — в `SITE-CATALOG.md`
(структура сайта, номера документов, URL), `TXT-INDEX.md` (каждый PDF: страниц,
начало текста). Текст всех PDF — в `txt/` (искать `rg`).

**Самое полезное для Z50 (по убыванию):**

| документ | файл | язык |
|---|---|---|
| **SMP T-Kernel спецификация 1.00.01** (TEF021-S002) — ядро Z50 | `pdf/up_2015_03_TEF021-S002-01.00.01_ja.pdf` (325 стр.) | ja |
| **SMP T-Kernel Specification 1.00.00** (TEF021-S002) — пакеты, td_*, SYSCONF | `pdf_extra/TEF021-S002-01.00.00_en.pdf` | **en** |
| SMP T-Kernel **Standard Extension** 1.00.00 (TEF021-S004; вызовы `tkse_*`, не ядро) | `pdf_extra/TEF021-S004-01.00.00_en.pdf`, `pdf/th_specifications_ja_TEF021-S004-01.00.00_ja.pdf` | en, ja |
| **T-Kernel 2.0 спецификация 2.01.00** (TEF020-S001) | `pdf/th_specifications_TEF020-S001-02.01.00_ja.pdf` (533 стр.), `pdf_extra/TEF020-S001-02.01.00_en.pdf` | ja, **en** |
| **T-Monitor Specification 1.00.00** (TEF020-S002) | `pdf_extra/TEF020-S002-01.00.00_en.pdf` (ja 1.00.01 — `pdf/th_specifications_ja_TEF020-S002-01.00.01_ja.pdf`) | **en**, ja |
| переход μITRON 4.0 → (μ)T-Kernel (TEF022-W001): соответствие вызовов, коды ошибок | `pdf/th_specifications_ja_TEF022-W001-01.00.00_ja.pdf` | ja |
| T-Kernel Standard Extension 1.00.02 (TEF020-S006), T2EX 2.00.00 (TEF020-S009) | `pdf_extra/TEF020-S006-01.00.02_en.pdf`, `pdf_extra/TEF020-S009-02.00.00_en.pdf` | **en** |
| T-Kernel 1.00.01 спецификация | `pdf/th_specifications_ja_TEF020-S001-01.00.01_ja.pdf` | ja |
| AMP T-Kernel (TEF021-S001/S003) | `pdf/up_2015_03_TEF021-S001-01.00.01_ja.pdf` | ja |
| реализация tef_em1d (ARM: svc, векторы, стек, обработчики) | `third_party/tkernel_2/doc/en/impl-tef_em1d.txt` | **en** |
| порядок старта, дерево исходников | `third_party/tkernel_2/doc/en/tkernel-startup.html`, `tkernel-source.html` | **en** |
| стандартные драйверы T-Engine (TEF040-S216) | `pdf_extra/TEF040-S216-01.00.01_en.pdf` | **en** |
| интерфейсная библиотека драйверов SDI/GDI (TEF040-S215) | `pdf/th_specifications_ja_TEF040-S215-01.00.00_ja.pdf` | ja |
| T2EX: руководство и реализация | `pdf_extra/github/t2ex_doc_en_t2ex-guide.txt`, `…impl-t2exl.txt` | **en** |
| курс «T-Kernel 2.0 入門» (222 стр., с примерами) | `pdf/up_2016_09_TEF071-W003-160910_02.pdf` | ja |
| курс «T-Kernel 入門» | `pdf/up_2016_09_TEF071-W003-160520_01.pdf`, `up_2019_05_TEF071-W003-190515_01.pdf` | ja |
| курс **«MP T-Kernel 入門»** (многоядерность) | `pdf/up_2016_09_TEF071-W003-160520_03.pdf` | ja |
| μITRON 4.0 спецификация | `pdf/th_specifications_ja_TEF024-S001-04.03.03_ja.pdf`, `pdf_extra/TEF024-S001-04.03.00_en.pdf` | ja, **en** |
| μT-Kernel 2.0 спецификация (коды ошибок §8.2) | `pdf/th_specifications_TEF020-S004-02.00.02_ja.pdf`, `pdf_extra/TEF020-S004-02.00.02_en.pdf` | ja, **en** |
| T-Format (3) правила имён C (TEF040-S103) | `pdf_extra/TEF040-S103-01.01.01_en.pdf` | **en** |
| TRON Safe Kernel WG (безопасность ядра) | `pdf/up_2015_03_TEF028-W001-01.00.00_en.pdf` | **en** |
| T-License 2.1/2.2 | `pdf/up_2020_03_TEF000-219-200401.pdf` | ja |
| исходники T-Kernel 2.02.00 + порт z50a15 | `third_party/tkernel_2/` | — |

Докачка 2026-11-10: tron.org на всё отвечает 429, поэтому файлы взяты из Web
Archive по реальным снимкам (`tools/tron_fetch_wayback.py`: CDX-запрос → `<ts>id_/`),
93 из 94; журнал `_wayback_log.tsv`. Не нашлось только
`th_en_US_UID910-W001-110324.pdf` (слайды uID, не нужны). Сортировка новых
файлов — `tron_forum/README.md`, раздел «Сортировка 2026-11-10».

### 15.1 Полное покрытие библиотеки (2026-11-12/13)

Все 300 текстов из `txt/` и `pdf_extra/` разобраны: 86 уже были использованы в
этом мануале, README или SITE-CATALOG; остальные 214 прочитаны и размечены
субагентами Haiku, ключевые строки перепроверены вручную. Построчный список —
`third_party/tron_forum/COVERAGE-2026-11-12.md`.

| класс | файлов из 214 | что это | нужно ли для Z50 |
|---|---|---|---|
| ORG | 69 | пресс-релизы, лицензии, членство, листовки | нет |
| UID | 41 | ucode, метки, uID | нет |
| KERNEL | 31 | release notes T-Kernel 2.0 и T2EX, спецификация μT-Kernel 3.0, порт на FM3, статьи TRONWARE | да — вошло в §10, §18 |
| ITRON | 23 | μITRON 4.0, поправки, TCP/IP API | только для сравнения (§18.5) |
| HW | 18 | платы T-Engine, слайды ST/Renesas/NXP/Infineon | нет |
| COURSE | 15 | анонсы курсов, вебинары micro:bit | правил ядра нет |
| OTHER | 11 | Java (T-JV, JTRON, TENeT) | нет |
| DRIVER | 3 | аудиодрайвер T-Engine (TEF040-S213), руководство PDIC | справочно (§18.6) |
| UNREADABLE | 3 | шрифт без Unicode-карты | — |

Дополнительно к таблице «Самое полезное» использованы:

| документ | файл | где в мануале |
|---|---|---|
| курс «μT-Kernel 入門» (RX62N, с примерами кода) | `txt/up_2018_04_TEF071-W003-171121_02.txt` | §18.1–§18.3 |
| курс «ITRON 中級» (разбиение на задачи) | `txt/up_2016_09_TEF071-W003-161026_01.txt` | §18.1, §18.3 |
| курс «μITRON 入門» | `txt/up_2015_03_TEF071-W003-160519_02.txt` (дубликат — `up_2016_09_…160519_02`) | §18.1, §18.3 |
| release notes T-Kernel 2.00.01–2.02.00 | `pdf_extra/github/tkernel_2_doc_en_Ver2.0*.txt` (японские `_ja_` — дубликаты) | §18.4 |
| release notes μT-Kernel 1.01.00/1.01.01 | `txt/download_image_data_releasenote_utk_TEF020-W012-01.00.0{2,4}.txt` | §18.4 |
| спецификация μT-Kernel 3.0 (en, 2019) | `txt/up_2015_03_utk3_30000_191211_en.txt` (`_ja` — дубликат) | §18.2 |
| порт μT-Kernel на FM3 (Cortex-M3) | `txt/up_2023_04_TEF020-W025-01.01.03_en.txt` | §18.5; к Z50 не применять |

Дубликаты по содержанию: японские и английские пары `impl-tef_em1d`,
`impl-t2exl`, `Ver2.0x`; вводные курсы `160824_01`, `160910_01`, `161109_01`,
`161203_01`, `170125_01` (один курс); вебинары micro:bit 2024/2025/2026.

Связанные документы дерева: [TKERNEL-Z50-SVC-MAP-RU.md](TKERNEL-Z50-SVC-MAP-RU.md),
[LOADER-AND-APPS-RU.md](LOADER-AND-APPS-RU.md), [TASK-ATLAS.md](TASK-ATLAS.md),
[BOOT-SEQUENCE.md](BOOT-SEQUENCE.md), [EMU-EXPERIMENTS-RU.md](EMU-EXPERIMENTS-RU.md),
[ARM926-RU.md](ARM926-RU.md), [EXTERNAL-RESEARCH-2026-11-07.md](EXTERNAL-RESEARCH-2026-11-07.md).

---

## 16. Правила SMP для своего кода

Источники: SMP T-Kernel Specification 1.00.00
(`third_party/tron_forum/txt/TEF021-S002-01.00.00_en.txt`, ниже «S002 l.N» —
номера строк этого файла) и курс «MP T-Kernel 入門»
(`txt/up_2016_09_TEF071-W003-160520_03.txt`, ниже «MP l.N»). Всё в этом
разделе — [Spec], если не помечено иначе.

### 16.1 Чем SMP отличается от одноядерного T-Kernel

- Задачи и обработчики на разных ядрах выполняются **буквально одновременно**.
  В состоянии RUN находится до двух задач (по числу ядер); задача с более
  низким приоритетом может работать, пока работает более приоритетная
  (S002 l.605-614).
- Задачи и другие обработчики продолжают выполняться, пока работает обработчик
  прерывания. На одном ядре такого не бывает (S002 l.616-619).
- Программа для одного ядра может неявно полагаться на приоритеты как на
  средство взаимного исключения. На SMP это «в принципе не работает»: нужны
  явные вызовы синхронизации (S002 l.625-641). Курс формулирует то же жёстче:
  обычная программа T-Kernel на SMP, скорее всего, не заработает без правок
  (MP l.169-174).
- Порядок выполнения зависит и от приоритетов, и от числа ядер. Код с явной
  синхронизацией переносим между системами с разным числом ядер (S002 l.638-641,
  672-674).
- Планирование — по приоритету, без квантов времени: менее приоритетная готовая
  задача получает ядро, только когда нет более приоритетной (S002 l.1199-1207).
- Приложению не нужно знать, на каком ядре оно выполняется; номера ядер
  начинаются с 1 (S002 l.576-581).

### 16.2 Запрет диспетчеризации и запрет прерываний

| факт | источник |
|---|---|
| `tk_dis_dsp` запрещает переключение задач **только на своём ядре**. Внешние прерывания остаются разрешены: задачу может вытеснить обработчик, но не другая задача | S002 l.9951-9954 |
| Ядро с запретом исключается из планирования: задача остаётся на нём, другие задачи на этом ядре не выполняются. Второе ядро работает как обычно | S002 l.9957-9962, 9980-9983 |
| Ждущий вызов (`tk_slp_tsk`, `tk_wai_sem`, `tk_dly_tsk`…) при запрете возвращает `E_CTX` | S002 l.9963-9964 |
| Вложенности нет: сколько бы раз ни вызвали `tk_dis_dsp`, один `tk_ena_dsp` снимает запрет. Вложенность ведёт сам программист | S002 l.9967-9969 |
| Нельзя завершать задачу (`tk_ext_tsk`) при запрете диспетчеризации или прерываний | S002 l.9973-9976 |
| **Запрет прерываний не даёт атомарности**: другое ядро не останавливается | MP l.401-403 |
| Нерезидентную память нельзя трогать при запрете диспетчеризации/прерываний и из обработчиков (в Z50 вся память резидентная, MMU-пространств нет) | S002 l.1868-1870 |
| `td_*` можно звать из обработчиков и при запретах; прерывания они сами не разрешают | S002 l.13288-13295 |

Вызовы, которые обязаны работать из обработчика и при запрете диспетчеризации
(не возвращают `E_CTX`) (S002 l.2314-2340): `tk_sta_tsk`, `tk_wup_tsk`,
`tk_rel_wai`, `tk_sus_tsk`, `tk_sig_sem`, `tk_set_flg`, `tk_rot_rdq`,
`tk_get_tid`, `tk_sta_cyc`, `tk_stp_cyc`, `tk_sta_alm`, `tk_stp_alm`,
`tk_ref_tsk`, `tk_ref_cyc`, `tk_ref_alm`, `tk_get_prc`, `tk_ref_sys`,
`tk_ret_int`; при запрете диспетчеризации также `tk_fwd_por`, `tk_rpl_rdv`.
Про остальные вызовы спецификация ничего не гарантирует — считать, что нельзя.

### 16.3 Чем защищать общие данные

| средство | когда | замечания |
|---|---|---|
| мьютекс `tk_loc_mtx`/`tk_unl_mtx` (`TA_INHERIT` или `TA_CEILING`) | общие данные между задачами | основное средство; наследование приоритета защищает от инверсии (S002 l.5890-5893). Освобождает только владелец; при выходе задачи снимается автоматически |
| семафор `tk_wai_sem`/`tk_sig_sem` | счётные ресурсы, сигнал от обработчика | работает, но медленнее атомарных операций и неприменим там, где нельзя ждать (MP l.378-381) |
| атомарные операции (`__atomic_*` GCC → `ldrex/strex`) | счётчики, флаги, индексы кольцевых буферов | быстро, можно в обработчиках (MP l.335-342, 424-426). Делает ли диспетчер Z50 `clrex`, не проверено [Г]; пара `ldrex/strex` должна стоять рядом, без вызовов ядра между ними |
| спинлок | только системный код (драйверы) | активное ожидание; держать как можно короче; приложения «обычно не используют» (S002 l.12785-12801, MP l.450-456). Функции спинлока в образе Z50 не искали [?] |
| `tk_dis_dsp` | **не средство исключения на SMP** | защищает только от задач своего ядра |
| запрет прерываний | **не средство исключения на SMP** | см. §16.2 |

Порядок памяти: на некоторых процессорах обращения к памяти переупорядочиваются;
синхронизации «через память» без барьеров доверять нельзя (MP l.508-527).
Примитивы ядра и `__atomic_*` барьеры ставят сами.

### 16.4 Привязка задачи к ядру (`TA_ASSPRC`, поле `assprc`)

- Без привязки задача может выполняться на любом ядре; ядро гарантирует только
  то, что задача, остающаяся в RUN, не переедет — и эта гарантия пропадает, как
  только в системе есть привязанные задачи (S002 l.1216-1222).
- Привязанная задача выполняется только на указанных ядрах (S002 l.1263-1267).
- Две задачи, привязанные к одному ядру, дают **инверсию приоритетов**: вторая
  по приоритету ждёт в READY, а менее приоритетные работают на свободном ядре
  (S002 l.1339-1347, рис. 7). Привязка новой задачи может переставить по ядрам
  чужие задачи (S002 l.1360-1371, рис. 8).
- Курс: привязка — инструмент, а не правило по умолчанию; она снижает
  производительность и переносимость (MP l.674-681).
- `tk_get_prc` возвращает номер ядра на момент вызова; к возврату задача может
  оказаться на другом ядре, если она не привязана и диспетчеризация не
  запрещена (S002 l.10051-10057).
- Циклические обработчики и будильники выполняются ровно на одном ядре; если
  ядро не задано — на усмотрение реализации (S002 l.8592-8605, 8941-8954).

**Z50** [S]: хелпер стока `0x10172c6a` всегда ставит `TA_ASSPRC` и пишет
`assprc` 1 или 2 (§3.3), то есть Nikon привязывает свои задачи к ядрам. Своя
задача без привязки (`assprc = 3` или без `TA_ASSPRC`) допустима, но тогда
сброс кэша кода нужен на обоих ядрах (§13 п.5).

### 16.5 Обработчики на SMP

- Отложенная диспетчеризация не действует между ядрами: задача, разбуженная
  обработчиком через `tk_wup_tsk`, **сразу** начинает выполняться на другом
  ядре, пока обработчик ещё работает (S002 l.1689-1694). Следствие: к моменту
  пробуждения все данные для задачи должны быть уже записаны.
- Обработчики выполняются на уровне защиты 0 и имеют доступ ко всем объектам
  (S002 l.2111-2113).
- `tk_ref_sys` из обработчика даёт сведения только о своём ядре
  (S002 l.10120-10121). `T_RSYS`: `sysstat`, `runtskid`, `schedtskid`
  (l.10082-10084); `runtskid ≠ schedtskid`, если при запрете диспетчеризации
  разбудили более приоритетную задачу (l.10109-10111).

### 16.6 Домены и имена объектов

- В SMP один домен ядра; объект без `TA_DOMID` создаётся в нём
  (S002 l.1945-1949, 1984-1989, 2760-2763).
- Имена уникальны среди объектов одного типа в одном домене; повтор →
  `E_ONAME` (S002 l.2009-2011, 2638). Найти ID по имени — `tk_fnd_XXX(domid,
  name)` (l.2012-2014); обёрток в образе Z50 нет (G3). Объект без имени по
  имени не находится (MP l.281-295).
- Защита доступа (private/protected/public) задаётся при создании и действует
  только на входящие обращения; с уровня защиты не ниже `TOAPLimit` она не
  действует (S002 l.2026-2113). В Z50 `TOAPLimit = 0` [Б]; по тексту
  спецификации это значит, что защита доступа к объектам не действует ни для
  кого (исполнением не проверено).
- «Защита от вредоносных программ не поддерживается» (S002 l.2072).

### 16.7 Что из этого следует для приложения на Z50

1. Задача приложения и задачи камеры выполняются одновременно на двух ядрах.
   Любые данные, которые читает или пишет сток (слой экрана, очереди, настройки),
   могут измениться между двумя вашими командами.
2. Внутри одного приложения с одной задачей синхронизация не нужна. Как только
   появляется вторая задача или свой обработчик — мьютекс либо `__atomic_*`.
3. Не использовать `tk_dis_dsp` и запрет прерываний как «критическую секцию».
4. В обработчике: сначала записать данные, потом будить задачу.
5. Свою задачу без нужды к ядру не привязывать.

---

## 17. Как писать приложения для Z50: что работает, что нет

Это сводка для того, кто пишет программу (человек или ИИ). Полный справочник —
[`emulator/docs/research/APPS-PLATFORM-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/research/APPS-PLATFORM-RU.md); история сборок —
[`emulator/docs/research/S138-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/research/S138-RU.md), `S139-RU.md`; звук —
[`emulator/docs/research/AUDIO-STACK-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/research/AUDIO-STACK-RU.md). Формат и ABI —
`firmware/include/fw/app_api.h`. Состояние на 2026-11-13.

### 17.1 Схема

```
меню камеры (только видеорежим) → строка «Apps» → nka_menu (наш код в прошивке S138+)
   → задача ядра NKAAPP (приоритет 0x26, стек 16 КБ)
   → читает A:\SNAKE.NKA в кучу, проверяет CRC-16, правит адреса, сбрасывает кэш
   → вызывает вход приложения: int32_t main(const app_api_t *api, uint32_t argc, const char *arg)
   → после возврата память освобождается, задача удаляется
```

Приложение — обычная задача T-Kernel рядом с задачами камеры. Загрузчик прошит
один раз; приложение — файл на карте, меняется без перепрошивки.

### 17.2 Что работает и что нет

| возможность | состояние | класс |
|---|---|---|
| загрузчик NKA1 из меню, запуск файла с карты | работает | [К] S138 |
| «Змейка» поверх интерфейса камеры | работает | [К] S138/S139 |
| «Змейка без камеры» (интерфейс камеры приостановлен) | работает | [К] со слов владельца 2026-11-12, без подробностей |
| эмулятор NES (маппер 0–3, без звука), игра из `A:\GAME.NES` | работает | [К] со слов владельца 2026-11-12; скорость не измерялась |
| `malloc`/`free`, `memcpy`, `bzero`, сброс кэша | работает | [К] |
| `tk_cre_tsk`, `tk_sta_tsk`, `tk_dly_tsk`, `tk_ext_tsk`, `tk_exd_tsk` | работает | [К] S27 |
| запись файла на карту | работает | [К] S20 |
| чтение файла с карты (`0x102e37b8`) | работает | [Q] + [К] |
| кнопки ▲▼◀▶, OK, MENU | работает | [К] |
| кнопки Fn1, Fn2, i, AE-L, ISO, ±, корзина, REC, спуск | биты известны из разборщика стока | [S]; на камере по отдельности не проверены (NES ими управляется) |
| рисование в слой интерфейса 720×480 | работает | [К] |
| часы `z50_ms()` (`tk_get_otm`) | работает | [Q] |
| `tk_sus_tsk`/`tk_rsm_tsk` (остановка интерфейса) | работает | [Q]; на камере — через приложения выше |
| тачскрин (чтение состояния) | читается | [К] по USB; при остановленном интерфейсе — [?] |
| **звук** | **нет** | стек звука разобран статически и по USB, приложение звук не выводит |
| **запуск в фоторежиме** | **нет** | загрузчик работает только при настройке `0x158e == 1` (видео) [U] |
| **выбор из нескольких файлов** | **нет** | имя одно: `A:\SNAKE.NKA`; другое приложение кладут под этим именем |
| **перезапуск камеры при выходе** (`tm_exit`) | **не проверено** | в QEMU вызов не возвращается; на камере не пробовали, нужно согласие владельца |
| сеть, Wi-Fi, Bluetooth | нет | живут на втором процессоре ARM926, API для приложений нет |
| libc, деление 64-битных чисел, плавающая точка через libgcc | нет | сборка с `-nostdlib` |
| свой драйвер через `tk_def_dev` | не проверено | подсистемы DEVICE в образе не видно (§7.1, G8) |

### 17.3 Что приложение получает

**Таблица загрузчика `app_api_t`, версия 1** (прошита; адреса C2.60):

| сервис | адрес | класс |
|---|---|---|
| `malloc(size, 0)`, `free` | `0x10172348`, `0x1017235a` | [К] |
| `memcpy`, `bzero` | `0x10172fb4`, `0x10173018` | [К] |
| `cache_clean_inval`, `cache_clean`, `cache_inval` | `0x101db080`, `0x101db010`, `0x101db04c` | [К] |
| `tk_cre_tsk`, `tk_sta_tsk`, `tk_dly_tsk(ms)`, `tk_ext_tsk`, `tk_exd_tsk` | §5.1 | [К] |
| `file_path`, `file_open`, `file_write`, `file_close` | §10.2 | [К] |
| `buttons` | `0xc25565e8`, три слова | [К] |
| `disp_lcd` | `0x20144000`, регистры контроллера экрана | [К] |
| `touch` | `0xc18171a4` | [К] чтением по USB |
| `stop_request`, `log` | служебные | [U] |

**Заголовок [`emulator/tools/nka/z50.h`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/tools/nka/z50.h)** (прямые адреса C2.60, перепрошивка не
нужна):

| что | как |
|---|---|
| кнопки | `z50_keys(api)` → маска `Z50_UP/DOWN/LEFT/RIGHT/OK/MENU/FN1/FN2/I/AEL/ISO/EXPCOMP/DELETE/REC/SHUTTER_HALF/SHUTTER_FULL` |
| время | `z50_ms()` — миллисекунды от включения |
| чтение файла | `z50_open_read(api, &f, "A:\\…")`, `z50_read(api, &f, buf, len)` |
| экран | `z50_osd(api, &s)` (0 = слой не распознан), `z50_osd_flush`, `z50_yuv_pair(r,g,b)`, `z50_osd_save/restore` |
| остановка интерфейса | `ui_suspend(ids)`, `ui_resume(ids)` из `exclusive.h` |

**Экран.** Приложение рисует в слой интерфейса — тот же, где камера рисует
меню. Адреса плоскостей читаются из регистров при каждом кадре. Цветовая
плоскость: 720×480, 4 байта на **пару** соседних пикселей `[Y0, Y1, U, V]`
(YUV 4:2:2, BT.601), шаг строки 1440 байт. Альфа-плоскость: 1 байт на пиксель,
0 — виден живой вид, 255 — непрозрачно. Живой вид идёт в другой плоскости,
приложение его не трогает.

**Кнопки.** Состояние держится, пока кнопка нажата, — его опрашивают. Таблица
битов — APPS-PLATFORM §5. Кнопка Play в это состояние не попадает (приходит как
смена режима) [К].

### 17.4 Обязательные правила

Делать:

1. **В каждом проходе цикла — `api->tk_dly_tsk(мс)`.** Приоритет задачи
   приложения 0x26 (38) — выше многих задач камеры; цикл без ожидания остановит
   их. Обычный шаг — 33 мс (30 кадров/с) или 16 мс.
2. **Первым делом подождать 300 мс**: обработчик строки меню, запустивший
   приложение, должен вернуться в свою задачу.
3. **Проверить `api->version >= NKA_API_VERSION`** и вернуть ошибку, если нет.
4. **Память — только `api->malloc`**; всё освободить перед выходом. Большие
   массивы — в bss или в куче: стек 16 КБ.
5. **Читать с карты только в память из `malloc`**, перед чтением —
   `cache_clean_inval` на буфер (карта пишет в память мимо кэша процессора).
6. **После рисования — `cache_clean` по записанной области** (`z50_osd_flush`):
   экран читает память мимо кэша.
7. **Выход по MENU и запасной выход по касанию экрана.** Перед выходом
   дождаться отпускания MENU, иначе камера получит это нажатие.
8. **Проверять `*api->stop_request`** и выходить, если загрузчик поставил 1
   (повторный выбор строки меню).
9. **Вернуть экран в исходное состояние**: `z50_osd_save` в начале,
   `z50_osd_restore` в конце.
10. **Заканчивать `return` из `main`** — задачу завершает загрузчик. Если
    приложение создаёт свои задачи, каждая из них заканчивается `tk_exd_tsk`
    (§13 п.2), а имена у них уникальные (§13 п.3).

Не делать:

1. Не писать в область прошивки `0x10020000…` (только чтение, запись → Data
   abort) и в регистры датчика, записи, кодера.
2. Не трогать NVRAM, блоки `0x2016/0x2017/0x202c`, служебные команды
   F001/F02E, путь съёмки фото.
3. Не вызывать `tm_exit`, `tm_monitor`.
4. Не использовать `tk_ter_tsk` и не приостанавливать задачи, кроме шести
   задач интерфейса (§17.5).
5. Не очищать чужие флаги событий (`TWF_CLR`), не занимать чужие мьютексы.
6. Не определять обработчик прерывания на занятый INTID (§12.5).
7. Не брать номера системных вызовов из `tkfncd.h` — только из
   [`TKERNEL-Z50-SVC-MAP-RU.md`](TKERNEL-Z50-SVC-MAP-RU.md) (§13 п.1).
8. Не делить 64-битные числа и не звать функции libc/libgcc: линковка
   `-nostdlib`, только словные релокации.
9. Не полагаться на `tk_dis_dsp` и запрет прерываний как на защиту данных (§16).

### 17.5 Режим «без камеры»: приложение одно владеет экраном и кнопками

Пока задачи интерфейса камеры работают, они перерисовывают слой поверх
приложения и реагируют на кнопки [К]. Чтобы этого не было, приложение
приостанавливает шесть задач интерфейса (имена сняты с камеры по USB):
`APPIDLE`, `APPMENU`, `APPPLAY`, `APPLV`, `APPMSG`, `APPTHUMB`.

Порядок ([`emulator/tools/nka/snake_x.c`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/tools/nka/snake_x.c)):

```
tk_dly_tsk(300)            ← обработчик меню вернулся
прочитать файлы с карты    ← ДО остановки интерфейса
ui_suspend(ids)            ← tk_sus_tsk по шести задачам
z50_osd_save               ← копия слоя (около 1 МБ из malloc)
дождаться отпускания кнопок
… работа …
дождаться отпускания MENU
z50_osd_restore
ui_resume(ids)             ← tk_rsm_tsk в обратном порядке
```

- ID задачи по имени ищет `task_by_name` в таблице задач ядра: указатель
  `0xc18fff98`, ячейки по `0xd8` байт, `+8` ID, `+0xcc` имя [К, чтение по USB].
- Останавливается только интерфейс. Живой вид, датчик, запись, USB продолжают
  работать.
- **Риск по спецификации:** `tk_sus_tsk` может остановить задачу посреди
  выделения памяти, и тогда возможна взаимная блокировка (§18.1). Поэтому
  интерфейс останавливают в спокойный момент (через 300 мс после выбора строки,
  когда меню ничего не делает), файлы читают заранее, а между `ui_suspend` и
  `ui_resume` не вызывают сервисов камеры, которые могут ждать эти задачи.
  На практике приложения работают [К], но гарантии нет.
- Не известно [?]: что камера делает с нажатиями, накопившимися в очередях
  остановленных задач; хватает ли памяти на копию слоя во всех режимах;
  срабатывает ли автоотключение во время игры; работает ли тач при
  остановленном интерфейсе.

### 17.6 Чего нет и что не проверено

- **Звук.** Сигнал камеры — генератор тона из двух высот, для музыки не годится.
  Воспроизведение PCM идёт через тот же поток, что и микрофон (сообщения
  `0x42040105` открыть → `0x42040109` буфер → `0x42040107` старт; параметры
  буфера по адресу `0xc1d497dc`). В режиме съёмки поток занят индикатором уровня
  микрофона. Не известно: протокол дозаправки буфера (событие `0x4314001b`) и
  как остановить и вернуть поток микрофона. Подробности — [AUDIO-STACK-RU.md](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/research/AUDIO-STACK-RU.md).
- **Перезапуск при выходе.** Цепочка ядра `0x1003ac2c` → `0x10038a14`
  (`<< SYSTEM RESTART >>`) → `tm_exit(-1)` найдена статически. Что `tm_exit`
  делает на этой камере, не известно; сторожевой таймер в выпускной прошивке
  отключён. Худший ожидаемый исход пробы — зависание до снятия батареи.
- **Super Mario Bros.** в эмуляторе NES нами не запускался (файла игры нет);
  проверены процессор 6502 против эталона и картинка на собственном тестовом
  картридже.
- **Фоторежим, несколько приложений, меню выбора** — не сделано.

### 17.7 Шаблон приложения

```c
#include <stdint.h>
#include "fw/app_api.h"
#include "z50.h"          /* emulator/tools/nka */
#include "exclusive.h"    /* только если нужен режим «без камеры» */

static int32_t ui[UI_TASK_COUNT];

int32_t my_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    z50_osd_save_t saved;
    (void)argc; (void)arg;
    if (api->version < NKA_API_VERSION) { return -1; }
    api->tk_dly_tsk(300);                               /* обработчик меню вернулся */
    if (!z50_osd(api, &saved.s)) { return -2; }         /* слой экрана не распознан */
    /* здесь: чтение файлов с карты (z50_open_read / z50_read) */
    ui_suspend(ui);
    z50_osd_save(api, &saved);
    for (int i = 0; i < 90 && z50_keys(api); i++) { api->tk_dly_tsk(33); }

    while (!(z50_keys(api) & Z50_MENU) && !*api->stop_request) {
        z50_osd_t s;
        api->tk_dly_tsk(33);                            /* обязательно в каждом проходе */
        if (!z50_osd(api, &s)) { break; }
        /* рисование в s.color (пары [Y0,Y1,U,V]) и s.alpha */
        z50_osd_flush(api, &s);                         /* cache_clean по слою */
    }

    for (int i = 0; i < 60 && (z50_keys(api) & Z50_MENU); i++) { api->tk_dly_tsk(33); }
    z50_osd_restore(api, &saved);
    ui_resume(ui);
    return 0;
}
```

Точные сигнатуры и поля `z50_osd_t` — в `z50.h`. Рабочие образцы:
`snake_main.c` (поверх интерфейса), `snake_x.c` (без камеры), `nes/nes_main.c`
(чтение файла, быстрый вывод кадра), `hello.c` (проверка загрузчика в QEMU),
`sustest.c` (проба вызова ядра в QEMU).

### 17.8 Сборка и порядок проверки

1. Исходник `emulator/tools/nka/<имя>.c`, строка в словаре `APPS` в
   [`emulator/tools/build_nka.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/tools/build_nka.py); сборка `build_nka.py <имя> --output <файл>`
   (arm-none-eabi-gcc, Thumb, адрес 0, образ и bss — не больше 512 КБ каждый).
2. Логику без камеры — отдельным файлом и тестом на ПК (как `snake_core.c` и
   `tools/test_snake_host.py`).
3. Приложение целиком — в Unicorn с подставными сервисами
   ([`emulator/test_apps_s140.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/test_apps_s140.py), класс `Machine`).
4. Новый вызов прошивки или ядра — сначала в QEMU на настоящем ядре: проба
   пишет результат в файл на карте (`sustest.c`, `emulator/diag_task_probe.py
   --mounted-sd`; на занятом компьютере — `emulator/slow_host.py K …`).
5. Только после этого — файл на карту под именем `SNAKE.NKA`, видеорежим,
   строка «Apps».

Результат каждого шага помечать классом ([U], [Q], [К]); прохождение теста в
Unicorn не доказывает работу на камере.

---

## 18. Уроки из курсов, release notes и смежных спецификаций

Здесь собрано то, что нашлось в учебных курсах TRON Forum и в заметках к
выпускам. Курсы описывают одноядерные T-Kernel 2.0, μT-Kernel и μITRON; правила
общие для семейства, но перед применением к Z50 сверяйте с §16 (SMP) и с
SVC-MAP. Сокращения файлов (`third_party/tron_forum/txt/`): «μTK» —
`up_2018_04_TEF071-W003-171121_02.txt`; «K2» —
`up_2016_09_TEF071-W003-160910_02.txt`; «K19» —
`up_2019_05_TEF071-W003-190515_01.txt`; «UI» —
`up_2015_03_TEF071-W003-160519_02.txt`; «ИТ» —
`up_2016_09_TEF071-W003-161026_01.txt`; «TEF022» —
`th_specifications_ja_TEF022-W001-01.00.00_ja.txt`; «μTK3» —
`up_2015_03_utk3_30000_191211_en.txt`.

### 18.1 Задачи

- Задача на C заканчивается `tk_ext_tsk` или `tk_exd_tsk`; простой `return`
  недопустим — адрес возврата не определён (μTK l.893-899, K2 l.1786-1794).
- **При завершении задачи ядро не освобождает её ресурсы, кроме мьютексов**:
  семафоры, блоки памяти и прочее освобождает приложение (μTK l.849-851).
- **`tk_ter_tsk` и `tk_sus_tsk` «в принципе использовать нельзя»**: задача
  может быть в переходном состоянии (например, внутри вызова, выделяющего или
  освобождающего память). Принудительное завершение в таком состоянии не
  гарантировано, а приостановка может привести к взаимной блокировке. Вызовы
  предназначены для отладчиков и подобных близких к ОС подсистем (μTK
  l.368-374; то же K2 l.1799-1805). Вместо завершения чужой задачи — `tk_rel_wai`,
  `tk_dis_wai` или флаг «остановись», который задача проверяет сама (K2
  l.1826-1835). Как это учтено у нас — §17.5.
- Запросы приостановки вкладываются: сколько раз вызвали `tk_sus_tsk`, столько
  же нужно `tk_rsm_tsk` (μTK l.1017-1025).
- Переключение задач происходит только по событию, то есть по системному
  вызову. Задача, которая не делает вызовов, не отдаёт процессор (K2 l.458-463).
  Отсюда правило «`tk_dly_tsk` в каждом цикле».
- Одинаковый приоритет — очередь FCFS; задача, вышедшая из ожидания, встаёт в
  конец своей группы (μTK l.249-259, 291-293).
- Задачи делать событийными: ждать, пока нет события. Не дробить на слишком
  мелкие задачи — переключения стоят времени. Обработку с разным ритмом
  разносить по разным задачам (ИТ l.843-859; UI l.2266-2304).
- Приоритеты: сначала всем одинаковый, потом поднимать только критичные;
  фоновым — самый низкий (ИТ l.804-828).

### 18.2 Ожидание и тайм-ауты

- Запросы пробуждения **копятся**: `tk_wup_tsk` для неспящей задачи
  запоминается, и следующий `tk_slp_tsk` не ждёт. Счётчик обнуляется при
  старте задачи (μTK l.1017-1021; μTK3 l.2913-2915). Сбросить —
  `tk_can_wup` (обёртки в Z50 нет).
- `tk_wup_tsk` не может разбудить вызывающую задачу (TEF022 l.3255-3257).
- Для простой задержки — `tk_dly_tsk`, а не `tk_slp_tsk`. `tk_slp_tsk`
  предназначен приложениям; промежуточному коду его использовать не следует:
  пробуждения из разных мест перепутаются (μTK3 l.2921-2935).
- `tk_slp_tsk(tmout ≤ −2)` → `E_PAR` (μTK3 l.2901-2904).
- Тайм-аут: `TMO_POL = 0` — опрос, `TMO_FEVR = −1` — ждать вечно, иначе
  миллисекунды. Тайм-аут не сработает раньше заданного времени; при тике 1 мс
  **тайм-аут 1 мс срабатывает на втором тике** (μTK3 l.1792-1794, 1842-1845).
  В Z50 тик 1 мс (§1.1), значит `tk_dly_tsk(1)` даёт от 1 до 2 мс.
- Вызов, вернувший `E_TMOUT`, не должен менять состояние системы (μTK3
  l.1775-1782).
- Типы `_u` (микросекунды) доступны только при `TK_SUPPORT_USEC` (μTK3
  l.1838-1840); в ядре Z50 вызовов `_u` нет (§14, G3).
- Шаблон «периодическая работа»: циклический обработчик делает `tk_wup_tsk`,
  задача крутит `while (1) { tk_slp_tsk(TMO_FEVR); … }` (μTK l.1078-1082,
  3117-3155).

### 18.3 Синхронизация и обработчики

- Семафор — счётные ресурсы; флаг событий — уведомление битами; почтовый ящик —
  передача **указателя** (после `tk_snd_mbx` отправитель сообщение не трогает);
  буфер сообщений — копия; мьютекс — исключение с защитой от инверсии
  приоритетов (K2 l.768-967; UI l.1151-1154, 2417).
- Мьютекс: `TA_INHERIT` либо `TA_CEILING` (`ceilpri` — наивысший базовый
  приоритет среди пользователей; нарушение → `E_ILUSE`). Освободить может только
  владелец (μTK l.1628-1696). Для защиты данных — мьютекс, а не семафор
  (UI l.2190-2192).
- Взаимная блокировка: ресурсы освобождать в порядке, обратном захвату
  (UI l.2149-2152).
- Семафор с `TA_TFIFO`: первая в очереди задача с большим запросом держит всех
  за собой; `TA_CNT` не означает «сначала меньший запрос» (μTK l.1119-1141).
- Флаг событий: `TA_WSGL` — одна ожидающая задача; освобождается не
  обязательно первая в очереди (μTK l.1271-1293). Передача данных из
  обработчика: `tk_set_flg` в обработчике, `tk_wai_flg(…, TWF_ORW | TWF_CLR, …)`
  в задаче (μTK l.1391-1405). Нулевое значение флагом не передать — добавляют
  смещение (μTK l.2937, 3367-3374).
- Обработчик на C (`TA_HLNG`) **не вызывает `tk_ret_int`** — возврат делает
  ядро (K2 l.1159-1162). Совпадает с §6.
- Обработчик — короткий: только снять причину и подать сигнал задаче. Тяжёлый
  расчёт в обработчике приводил к потере прерываний (ИТ l.889-899; UI
  l.1781-1786). Полезна проверка переполнения: обработано ли предыдущее
  прерывание к приходу следующего.
- Два стиля драйвера: вся работа в обработчике (быстро, но мешает остальным) или
  обработчик будит задачу драйвера (безопаснее, чуть медленнее) (UI l.2919-2930).
- Циклический обработчик: период отсчитывается от создания; `cyctim` не равен
  0; `TA_PHS` сохраняет фазу после `tk_sta_cyc`. Будильник — одноразовый
  (μTK l.2426-2487, 2563-2568).
- Имя объекта для отладчика — до 8 байт (μTK l.907-909); в Z50 это `TA_ONAME`.
- Коды ошибок писать макросами `E_xxx`, а не числами (μTK l.665-670).

### 18.4 Известные ошибки ядер семейства (из заметок к выпускам)

Ядро Z50 — отдельная ветка (SMP 1.00.01), и есть ли в нём эти ошибки, не
проверено [Г]. Список полезен как перечень мест, где не стоит доверять
граничным случаям.

| ошибка в старой версии | источник |
|---|---|
| `tk_get_mpl`/`tk_cre_mpl` с размером `0x7ffffff9…0x7fffffff` завершались успешно (размер округлялся до 0) | T-Kernel 2.01.00, `pdf_extra/github/tkernel_2_doc_en_Ver2.01.00.txt` l.21-33 |
| `tk_opn_dev`/`tk_cls_dev` из нескольких задач без `TDA_OPENREQ` могли вернуться раньше, чем закончилась функция драйвера | там же, l.39-72 |
| `tk_srea_dev`/`tk_swri_dev` оставляли запрос незавершённым при `E_ABORT` или когда другая задача ждёт в `tk_wai_dev` | там же, l.80-90 |
| `tk_ena_dsp` с переключением будил задачу при запрещённых прерываниях | μT-Kernel 1.01.00, `txt/download_image_data_releasenote_utk_TEF020-W012-01.00.02.txt` l.11 |
| `tk_ref_tsk`/`td_ref_tsk` для ждущей задачи возвращали состояние RUN | там же, l.12 |
| `tk_sig_sem` не замечал переполнения счётчика | там же, l.13 |
| сообщение больше буфера оставляло следующих отправителей в очереди | там же, l.14 |
| `tk_ref_mbf` показывал размер следующего сообщения 0 при ждущих отправителях | там же, l.15 |
| `tk_get_mpl` с размером больше пула уходил в ожидание вместо ошибки | там же, l.17 |
| будильники, запущенные на одно время в порядке ALM1, ALM2, срабатывали в обратном | там же, l.18 |
| утечки памяти ядра и блоков пулов переменного размера | μT-Kernel 1.01.01, `…TEF020-W012-01.00.04.txt` l.12-17 |
| `bms_printf` заменён на `tm_printf`/`tm_sprintf`; `BOOL` стал `UINT`; `tkse/` удалён, битовые функции переехали в `libsys` | T-Kernel 2.01.03 и 2.02.00, `tkernel_2_doc_en_Ver2.01.03.txt` l.10, `…Ver2.02.00.txt` l.29-62 |

### 18.5 Отличия от μITRON и других ядер семейства

- В T-Kernel нет статического API: объекты создаются вызовами, ID выдаёт ядро
  (μTK l.157-158; TEF022 l.717-718).
- Задаче передаются и `stacd`, и `exinf` (в μITRON `sta_tsk` подменял `exinf`)
  (TEF022 l.608-622).
- Аналога `act_tsk` с очередью запусков нет: использовать
  `tk_slp_tsk`/`tk_wup_tsk` либо `tk_ext_tsk`/`tk_sta_tsk` (TEF022 l.699-702).
- `E_NOID`, `E_WBLK`, `E_BOVR` в T-Kernel **не определены** (TEF022 l.3143-3145);
  −34 в T-Kernel — `E_LIMIT`. `MERCD`/`SERCD` в μT-Kernel нет.
- Опрос (`TMO_POL`) из обработчика и при запрете диспетчеризации — на
  усмотрение реализации (TEF022 l.2075-2076, 2692-2693).
- μT-Kernel для Cortex-M (порт FM3) — другой мир: только Thumb-2, один режим
  SVC, уровни защиты 1–3 приравнены к 0, нет отдельного стека прерываний
  (`txt/up_2023_04_TEF020-W025-01.01.03_en.txt` l.99-117). К Z50 не применять.
- TRON Safe Kernel (`pdf/up_2015_03_TEF028-W001-01.00.00_en.pdf`) — отдельная
  спецификация с вызовами `ts_`/`tn_`; к Z50 отношения не имеет.
- T-Format (3), правила имён C (TEF040-S103): имя экспортируемого символа
  включает код производителя, части по 2–8 символов `a-z0-9`. Для нашего кода
  не обязательно.

### 18.6 Драйверы и приложения по образцу T-Engine (справочно)

- Образец структуры приложения из статьи TRONWARE 89
  (`txt/th_specifications_ja_TW89_P.23-29.txt` l.84-116, читается частично):
  `usermain()` только запускает начальную задачу приложения; начальная задача
  запускает главную и спит (`tk_slp_tsk(TMO_FEVR)`); главная заканчивается
  `tk_rel_wai(начальная)` и `tk_exd_tsk()`. Добавлять свои системные вызовы
  рекомендуют через расширенный SVC (подсистему).
- Стандартный аудиодрайвер T-Engine (`txt/TEF040-S213-01.00.00_en.txt` l.84-88):
  `tk_opn_dev`, `tk_cls_dev`, `tk_wai_dev`, пары `tk_wri_dev`/`tk_swri_dev` для
  воспроизведения и `tk_rea_dev`/`tk_srea_dev` для записи. В Z50 менеджер
  устройств прошивкой не используется (§7.1), звук идёт через сервисы Nikon
  (§17.6).
- Курсы по μT-Kernel 3.0 BSP2 (2024–2026): занятый опрос блокирует другие
  задачи; уведомление из обработчика в задачу делать средствами ОС
  (`txt/up_2024_06_c5760983d1943ea4980f3e200d420e10.txt` l.398-402).
