# TASK-ATLAS — задачи и IRQ-регистрации стока EG (2026-11-08)

Источник: build/callgraph.json (tasks=34, irq_registrations=35; статический
анализ tk_cre_tsk/tk_def_int сайтов). Имена задач — из вызовов FUN_101730f4
(реестр имён) рядом с созданием. ctsk — указатель T_CTSK (RAM-константа или
стек). Всё [S]; имена [S+реестр].

## Задачи (34 регистрации, 33 уникальных входа)

| вход | имя (реестр) | модуль | создатель | ctsk |
|---|---|---|---|---|
| 0x102f9874 | AM926EF | ? | boot | 0xc1d493f8 |
| 0x102fba3c | PTPIP | ? | boot | &DAT_c1816b58 |
| 0x102fcfec | PTPPOS | ? | boot | &DAT_c1816d20 |
| 0x102fe552 | PTPSIC | ? | boot | &DAT_c1816f04 |
| 0x1017f580 | — | lib | lib | 0xc238c568 |
| 0x101dc034 | — | ? | drivers/gpio | 0xc215ec00 |
| 0x1011003c | — | drivers/imp | drivers/imp | param_1 |
| 0x100db476 | AudSvEv1 | drivers/tg | drivers/tg | 0xc1d49448 |
| 0x1008fe9a | — | ? | drivers/tg | 0xc1d498c8 |
| 0x10053766 | PKGB1 | ? | kernel/syscalls | 0xc208c540 |
| 0x10172e14 | — | ? | kernel/tk-glue | param_1 |
| 0x102b0510 | — | ? | lib/efiutils | &DAT_c18d9e70 |
| 0x102e2740 | PTPCMD | ? | lib/fileapi | &DAT_c18e96cc |
| 0x102e416a | WDCble | ? | lib/fileapi | 0xc296328c |
| 0x102e64c0 | WDCbtcE | lib/fileapi | lib/fileapi | 0xc296369c |
| 0x102e7328 | WDCwdcES | ? | lib/fileapi | 0xc2963948 |
| 0x102e9cf4 | WDCwifEC | ? | lib/fileapi | 0xc2964110 |
| 0x102ed140 | GuiObEv1 | ? | lib/fileapi | 0xc1f9dee0 |
| 0x101935d0 | — | modules/gen/0x1019 | modules/gen/0x1019 | 0xc2188840 |
| 0x104a8488 | GuiDeEv1 | ? | modules/gen/0x104a | 0xc207c4b4 |
| 0x1051fc66 | — | modules/gen/0x1051 | modules/gen/0x1051 | &DAT_c1d36a50 |
| 0x101c1e5c | — | ? | services/audio | 0xc1902b70 |
| 0x10208c8a | — | services/capture | services/capture | param_1 |
| 0x1021499a | TPISFLG | ? | services/clock | 0xc1f94e68 |
| 0x102516a2 | DisSvD00 | services/hdmi | services/hdmi | 0xc1d53768 |
| 0x1026c9b8 | FILSVEV3 | services/hdmi | services/hdmi | 0xc1d6d570 |
| 0x1038fa86 | — | services/playback | services/playback | 0xc1f13608 |
| 0x10354f78 | GuiAfEv1 | services/ptp | services/ptp | 0xc1f9b258 |
| 0x1018befc | — | ? | services/settings | param_1 |
| 0x1018c0da | IPUDREV1 | services/settings | services/settings | 0xc1d3565c |
| 0x101ee980 | — | services/settings | services/settings | param_1 |
| 0x1032baf2 | — | ? | services/storage | 0xc29250c8 |
| 0x1030a2e4 | WT_DE | ? | services/storage | &DAT_c18faba0 |
| 0x10172e14 | — (дубль) | ? | services/videopipe | param_1 |

## IRQ-регистрации (35 tk_def_int)

| INTID | регистратор | диспетчер | модуль |
|---|---|---|---|
| 186 | FUN_10055594 | FUN_1005558c | kernel/syscalls |
| 187 | FUN_10055594 | FUN_10055584 | kernel/syscalls |
| 188 | FUN_10055594 | FUN_1005557c | kernel/syscalls |
| 189 | FUN_10055594 | FUN_10055574 | kernel/syscalls |
| 190 | FUN_10055594 | FUN_1005556e | kernel/syscalls |
| 191 | FUN_10055594 | FUN_10055508 | kernel/syscalls |
| 110 | FUN_102bed3c | FUN_102bed12 | lib/efiutils |
| 114 | FUN_105285e6 | FUN_105285d4 | modules/gen/0x1052 |
| 132 | mod_init_def_int_0x2016 | int132_dispatcher_0x2016 | services/hdmi |
| 133 | mod_init_def_int_0x2016 | int133_dispatcher_0x2016 | services/hdmi |
| 230 | FUN_1026adfe | FUN_1026acca | services/hdmi |
| 233 | FUN_1026adfe | FUN_1026ab82 | services/hdmi |
| 110 | thunk_FUN_102bed3c | FUN_102bed12 | services/movie |
| 236 | FUN_10368f98 | FUN_10368e8a | services/ptp |
| 101 | FUN_1018c220 | FUN_1018c1c0 | services/settings |
| 49 | FUN_101bc096 | FUN_101bc090 | services/system |
| 50 | FUN_101bc096 | FUN_101bc08a | services/system |
| 51 | FUN_101bc096 | FUN_101bc084 | services/system |
| 52 | FUN_101bc096 | FUN_101bc07e | services/system |
| 53 | FUN_101bc096 | FUN_101bc078 | services/system |
| 54 | FUN_101bc096 | FUN_101bc072 | services/system |
| 55 | FUN_101bc096 | FUN_101bc06c | services/system |
| 56 | FUN_101bc096 | FUN_101bc066 | services/system |
| 57 | FUN_101bc096 | FUN_101bc060 | services/system |
| 58 | FUN_101bc096 | FUN_101bc05a | services/system |
| 59 | FUN_101bc096 | FUN_101bc054 | services/system |
| 60 | FUN_101bc096 | FUN_101bc04e | services/system |
| 61 | FUN_101bc096 | FUN_101bc048 | services/system |
| 62 | FUN_101bc096 | FUN_101bc042 | services/system |
| 63 | FUN_101bc096 | FUN_101bc03c | services/system |
| 64 | FUN_101bc096 | FUN_101bc036 | services/system |
| 227 | FUN_101bc096 | FUN_101bc030 | services/system |
| 228 | FUN_101bc096 | FUN_101bc02a | services/system |
| 247 | FUN_101bc096 | FUN_101bc024 | services/system |
| 248 | FUN_101bc096 | FUN_101bc01e | services/system |

## Семантика (по имени + модулю) [С-гипотеза]

- PTPIP/PTPPOS/PTPSIC/PTPCMD — PTP-стек (services/ptp, 3427 файлов)
- DisSvD00 — дисплей-сервис HDMI (профиль EDID; см. AGENTS.md S110)
- FILSVEV3 — файловое сохранение (services/hdmi-обёртка файлов)
- GuiAfEv1/GuiObEv1/GuiDeEv1 — GUI-события (AF/объект/дисплей)
- AudSvEv1 — аудио-сервис (drivers/tg)
- WDCble/WDCbtcE/WDCwdcES/WDCwifEC — Wireless (BLE/BTC/Wi-Fi)
- IPUDREV1 — settings IP-обновление
- AM926EF — ранний boot-агент (первая задача бута)
- PKGB1/TPISFLG/WT_DE — пакеты/PI-флаги/wait-диспетчер

IRQ от drivers/imp: []