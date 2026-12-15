# MESSAGES — каталог сообщений/событий EG Z50

Источники: константы 0x41xxxxxx в коде (movw/литералы, [S]) +
корреляция с обёртками отправки/ожидания (tk_set_flg/sig_sem/wup_tsk/snd_mbx/
snd_mbf, nk_evf_set vs tk_wai_flg/wai_sem/slp_tsk/rcv_mbx/rcv_mbf, nk_evf_*wait*;
адреса — symbols/tkernel/z50-svc.json, правило −6) + факты блюпринта [Q]/[К]. «senders/waiters» —
функции, у которых есть И ссылка на id, И вызов обёртки (кандидаты).

| id | смысл | сайтов | ссылается | шлёт (канд.) | ждёт (канд.) |
|---|---|---|---|---|---|
| 0x410028f1 |  | 2 | FUN_11b03d5c | — | — |
| 0x4100f06f | svc: services/network [С] | 1 | FUN_104d0f04 | — | —  |
| 0x4100fb01 | drv: drivers/gpio [С] | 1 | FUN_101d4296 | — | —  |
| 0x4104c0ea |  | 1 | FUN_11b03d5c | — | — |
| 0x41050001 | svc: services/hdmi [С] | 5 | FUN_10266504, storage_event_task_create | — | —  |
| 0x41050410 | gen: modules/gen/0x1052 [С] | 1 | FUN_10528452 | — | —  |
| 0x41050801 | ptp: services/ptp [С] | 1 | FUN_1036beac | — | —  |
| 0x41050802 | svc: services/hdmi [С] | 2 | int132_isr_0x2016, int133_dispatcher_0x2016 | int132_isr_0x2016 | —  |
| 0x41060401 | drv: drivers/tg/drivers/imp [С] | 2 | FUN_100dec72, FUN_10110174 | — | —  |
| 0x41060c02 | drv: drivers/gpio/services/capture [С] | 4 | FUN_1008ec26, FUN_101d9c22, FUN_101d9d02 | — | —  |
| 0x41061002 | set: services/settings [С] | 1 | FUN_1018d5fe | — | —  |
| 0x41061003 | set: services/settings [С] | 2 | FUN_1018c5dc | — | —  |
| 0x41061401 | set: services/settings [С] | 1 | FUN_1018dce6 | — | —  |
| 0x41061402 | set: services/settings [С] | 1 | FUN_1018dce6 | — | —  |
| 0x41061501 | set: services/settings [С] | 1 | FUN_1018d6c8 | — | —  |
| 0x41061c01 | vp: drivers/videopipe [С] | 1 | FUN_1011385c | — | —  |
| 0x41062001 | svc: services/clock [С] | 2 | FUN_1021a248, FUN_1021b37e | — | —  |
| 0x41062401 | vp: drivers/videopipe/services/audio [С] | 2 | FUN_10113c38, FUN_101cb1c0 | — | —  |
| 0x41062801 | cap: services/capture/services/imp [С] | 2 | FUN_1008f662, FUN_100e2d64 | — | —  |
| 0x41062c01 | core: core/runtime/drivers/videopipe [С] | 2 | FUN_100e3194, FUN_1011414e | — | —  |
| 0x41063001 | core: core/runtime/drivers/videopipe [С] | 2 | FUN_100e363c, FUN_1011493c | — | —  |
| 0x4107f3ca | svc: services/hdmi [С] | 1 | FUN_102684f8 | — | —  |
| 0x41082803 | vp: drivers/videopipe [С] | 4 | FUN_101169bc | — | —  |
| 0x41082804 | vp: drivers/videopipe [С] | 1 | FUN_101169bc | — | —  |
| 0x41090001 |  | 1 | FUN_119ee4b8 | — | — |
| 0x41090c02 | vp: drivers/videopipe [С] | 3 | FUN_10117000 | — | —  |
| 0x41091004 | sensor: drivers/sensor [С] | 1 | FUN_101092e4 | FUN_101092e4 | —  |
| 0x41091005 | drv: drivers/tg [С] | 5 | FUN_100d8946 | — | —  |
| 0x410a0001 | gen: modules/gen/0x1033 [С] | 1 | FUN_103302f2 | — | —  |
| 0x410a0c01 |  | 1 | FUN_11a02e48 | — | — |
| 0x410a0c02 |  | 1 | FUN_11a02e48 | — | — |
| 0x410a0c03 |  | 1 | FUN_11a02e48 | — | — |
| 0x410a0d01 |  | 1 | FUN_11a02e48 | — | — |
| 0x410a0d02 |  | 1 | FUN_11a02e48 | — | — |
| 0x410a0d03 |  | 1 | FUN_11a02e48 | — | — |
| 0x410a0f2b |  | 1 | I2cDriver_c_11a028d8 | — | — |
| 0x410a1006 |  | 6 | FUN_102a8f86 | FUN_102a8f86 | — |
| 0x410b00f0 |  | 1 | FUN_11b00cee | — | — |
| 0x410b0132 |  | 1 | FUN_11b75f88 | — | — |
| 0x410b0c03 | kern: kernel/syscalls [С] | 3 | FUN_10055440 | FUN_10055440 | —  |
| 0x410b0d03 | kern: kernel/syscalls [С] | 3 | FUN_10055440 | FUN_10055440 | —  |
| 0x410b0f2b | drv: drivers/tg [С] | 1 | FUN_100d784e | — | —  |
| 0x410b1500 | drv: drivers/tg [С] | 2 | FUN_100d7998 | — | —  |
| 0x410b1c01 | kern: kernel/syscalls [С] | 3 | FUN_1005ba48 | — | —  |
| 0x410b2001 |  | 1 | thunk_FUN_10068e42 | thunk_FUN_10068e42 | — |
| 0x410b2401 | vp: drivers/videopipe/services/settings [С] | 3 | FUN_1011902a, FUN_101190dc, FUN_1018e62e | FUN_1011902a, FUN_101190dc | FUN_101190dc  |
| 0x410b26df | svc: services/audio [С] | 1 | FUN_101c2b52 | — | —  |
| 0x410c0801 | kern: kernel/syscalls [С] | 1 | FUN_10055bbc | — | FUN_10055bbc  |
| 0x410c1c01 | svc: services/system [С] | 8 | FUN_101bc440 | — | —  |
| 0x410ceb11 | svc: services/clock [С] | 1 | FUN_1021828e | — | —  |
| 0x410d510e |  | 1 | FUN_11b75f88 | — | — |
| 0x410df240 |  | 2 | FUN_11b39b50, FUN_11bbf8e8 | — | — |
| 0x4117f240 |  | 2 | FUN_11b45d80, FUN_11bcbb18 | — | — |
| 0x411dc28f | set: services/settings [С] | 1 | FUN_10186236 | — | —  |
| 0x411ef364 | gen: modules/gen/0x1023 [С] | 1 | FUN_102315ae | — | —  |
| 0x41200000 | gen: modules/gen/0x104e/core/runtime [С] | 3 | FUN_100e5f50, FUN_104e885e, FUN_104e9462 | — | —  |
| 0x41204341 |  | 1 | FUN_11aae9de | — | — |
| 0x412401b5 | gen: modules/gen/0x103f [С] | 1 | FUN_103f7608 | — | —  |
| 0x4127f2af | cap: services/capture [С] | 1 | FUN_1020f26c | — | —  |
| 0x412e8480 | set: services/settings [С] | 19 | FUN_101a7b78, FUN_11ae1bfc, FUN_11ae759e, FUN_11ae7cc2, FUN_11ae7eb0… | thunk_FUN_1003619c | thunk_FUN_1003619c  |
| 0x412f4541 |  | 1 | FUN_119e8494 | — | — |
| 0x412fe640 |  | 1 | FUN_1055a6fe | — | — |
| 0x412fff1e |  | 1 | FUN_11aefd8c | — | — |
| 0x413921fb | storage: services/storage [С] | 1 | FUN_10247674 | — | —  |
| 0x413d3935 | ptp: services/ptp [С] | 1 | FUN_10362ee4 | — | —  |
| 0x414218f3 | gen: modules/gen/0x1019 [С] | 1 | FUN_1019615c | — | —  |
| 0x41430000 | svc: services/ui [С] | 2 | FUN_10552060 | — | —  |
| 0x41432021 |  | 4 | FUN_11a0c534, FUN_11a178ca, FUN_11a1f480, FUN_11a231c0 | — | — |
| 0x41434745 |  | 1 | thunk_FUN_11a7f13c | — | — |
| 0x41434944 |  | 1 | FUN_11a1943c | — | — |
| 0x41434c45 | cap: services/capture [С] | 1 | FUN_100ab3b8 | FUN_100ab3b8 | —  |
| 0x41434e49 |  | 2 | FUN_119e8494 | — | — |
| 0x4145445f |  | 1 | thunk_FUN_11a7f13c | — | — |
| 0x41465f53 |  | 1 | FUN_11a7d538 | — | — |
| 0x4147454c |  | 1 | FUN_11a178ca | — | — |
| 0x41484344 |  | 2 | FUN_11a19052, FUN_11a7d538 | — | — |
| 0x41484345 |  | 1 | FUN_11a1943c | — | — |
| 0x414a02bf | gen: modules/gen/0x103c [С] | 1 | FUN_103cec6c | — | —  |
| 0x414d0156 |  | 2 | FUN_11b75f88 | — | — |
| 0x414d193a | gen: modules/gen/0x1044 [С] | 1 | FUN_10442fca | — | —  |
| 0x414d2000 |  | 1 | FUN_11b75f88 | — | — |
| 0x414d4e55 |  | 1 | thunk_FUN_11a7f13c | — | — |
| 0x414eb852 | gen: modules/gen/0x104f [С] | 1 | FUN_104fe0ca | — | —  |
| 0x41501959 |  | 1 | FUN_1041f9f2 | — | — |
| 0x4150575f |  | 1 | thunk_FUN_11a7f13c | — | — |
| 0x41505f51 | gen: modules/gen/0x1052 [С] | 1 | FUN_1052c850 | — | —  |
| 0x41505f54 | gen: modules/gen/0x1052 [С] | 1 | FUN_1052c850 | — | —  |
| 0x415219b6 | svc: services/clock [С] | 5 | FUN_10217f56 | — | —  |
| 0x41524148 |  | 2 | FUN_11a34608, FUN_11a7d538 | — | — |
| 0x41524800 | svc: services/clock [С] | 1 | FUN_10217de4 | — | —  |
| 0x41525452 |  | 1 | FUN_119e8494 | — | — |
| 0x4153000c | svc: services/muxer [С] | 1 | mux_veneer2 | — | —  |
| 0x41544144 |  | 1 | FUN_11a347c0 | — | — |
| 0x4154534b |  | 1 | FUN_11a8f882 | — | — |
| 0x4154535f |  | 3 | FUN_11a7f17c | — | — |
| 0x4155203a |  | 1 | FUN_11a10594 | — | — |
| 0x41564e49 |  | 1 | thunk_FUN_11a11cd8 | — | — |
| 0x41599b1f | svc: services/ui [С] | 1 | FUN_10533f1c | — | —  |
| 0x415f4350 |  | 1 | thunk_FUN_11a7f13c | — | — |
| 0x415f4544 |  | 3 | FUN_11a7d538, thunk_FUN_11a7f13c | — | — |
| 0x415f454c |  | 1 | FUN_11a7d538 | — | — |
| 0x415f4646 |  | 1 | FUN_11a7d538 | — | — |
| 0x415f474e |  | 1 | FUN_11a18f00 | — | — |
| 0x415f5353 |  | 1 | FUN_11a7d538 | — | — |
| 0x415f5449 |  | 2 | FUN_11a18f00, FUN_11a7d538 | — | — |
| 0x415f6449 |  | 1 | FUN_119e8494 | — | — |
| 0x41615252 | svc: services/hdmi [С] | 3 | FUN_102534da, FUN_10253be2, FUN_10262e8c | — | —  |
| 0x41646578 |  | 2 | FUN_1055ffc0 | — | — |
| 0x4164f880 | gen: modules/gen/0x1012 [С] | 1 | FUN_10120152 | — | —  |
| 0x41656d76 |  | 1 | FUN_10553c4c | — | — |
| 0x416b726f | svc: services/network [С] | 1 | FUN_104d29b4 | — | —  |
| 0x41756776 |  | 1 | FUN_1055ffc0 | — | — |
| 0x41911b43 | lib: lib [С] | 1 | FUN_101768b6 | — | —  |
| 0x41b8aa3b | sensor: drivers/sensor [С] | 1 | FUN_1010f9f4 | — | —  |
| 0x41b8b000 | sensor: drivers/sensor [С] | 1 | FUN_1010f9f4 | — | —  |
| 0x41cdcd65 | drv: drivers/gpio [С] | 6 | FUN_101df16c | — | —  |
| 0x41dfffff | svc: services/playback/modules/gen/0x1048 [С] | 12 | FUN_10484548, FUN_104bd53e, FUN_104bd96e, FUN_104bef08, FUN_104bef6a… | — | —  |
| 0x41e00000 | svc: services/clock [С] | 1 | FUN_102117a0 | — | —  |
| 0x41f0e8bd | sensor: drivers/sensor/services/ptp [С] | 5 | FUN_1010f9f4, FUN_1033ba28, FUN_1041adbc, FUN_1051c942, FUN_11b68474 | — | —  |
| 0x41f0e92d | set: services/settings/drivers/videopipe [С] | 14 | FUN_1011840c, FUN_101a0900, FUN_101a78e4, FUN_101e7a5e, FUN_1022c788… | — | —  |
| 0x41f3e92d |  | 2 | FUN_11b3ede8, FUN_11bc4b80 | — | — |
| 0x41fce92d | ptp: services/ptp [С] | 2 | FUN_10326726, FUN_104100b0 | — | —  |
| 0x4200219c |  | 1 | thunk_FUN_11aef484 | — | — |
| 0x42003a50 |  | 1 | FUN_11b75f88 | — | — |
| 0x4200f06f | gen: modules/gen/0x1009/services/clock [С] | 2 | FUN_1009354a, FUN_10217540 | — | —  |
| 0x4200f44f |  | 2 | FUN_11b3d8d0, FUN_11bc3668 | — | — |
| 0x4200f502 | cap: services/capture [С] | 1 | FUN_100a3c22 | — | —  |
| 0x4200f640 | kern: kernel/syscalls [С] | 1 | FUN_1005f390 | — | —  |
| 0x42010001 | disp: services/display [С] | 3 | FUN_1045c390, FUN_1045c442, FUN_1045c4a8 | — | FUN_1045c390, FUN_1045c442, FUN_1045c4a8  |
| 0x42010004 | disp: services/display [С] | 1 | FUN_1045c806 | — | FUN_1045c806  |
| 0x42010011 | disp: services/display [С] | 3 | FUN_1045c946, FUN_1045c98e, FUN_1045ca68 | — | FUN_1045c946, FUN_1045c98e, FUN_1045ca68  |
| 0x42010013 | disp: services/display [С] | 1 | FUN_1045cf9c | — | FUN_1045cf9c  |
| 0x42010014 | disp: services/display [С] | 4 | FUN_1045d1b4, FUN_1045d348, FUN_1045d468, FUN_1045d4fc | — | FUN_1045d1b4, FUN_1045d348, FUN_1045d468, FUN_1045d4fc  |
| 0x42010015 | disp: services/display [С] | 1 | FUN_1045d69a | — | FUN_1045d69a  |
| 0x42010019 | disp: services/display [С] | 1 | FUN_1045e9d2 | — | FUN_1045e9d2  |
| 0x4201001a | disp: services/display [С] | 1 | FUN_1045e0d4 | — | FUN_1045e0d4  |
| 0x4201001c | disp: services/display [С] | 5 | FUN_1045b166, FUN_1045eeb6, FUN_1045f162 | — | FUN_1045eeb6, FUN_1045f162  |
| 0x42010031 | disp: services/display [С] | 4 | FUN_1045f23e, FUN_1045f2f0, FUN_1045f4cc, FUN_1045f558 | — | —  |
| 0x42010035 | disp: services/display [С] | 4 | FUN_1045fe0a, FUN_1045fed6, FUN_1045ffac, FUN_1045ffe4 | — | —  |
| 0x42010039 | svc: services/ui [С] | 3 | FUN_104600fc, FUN_104602a6, FUN_10460604 | — | —  |
| 0x4201003d | svc: services/ui [С] | 2 | FUN_104608d4, FUN_10460908 | — | —  |
| 0x42020000 | set: services/settings [С] | 1 | FUN_101e97ea | — | —  |
| 0x4202a05f | svc: services/playback [С] | 1 | FUN_104bd96e | — | —  |
| 0x42030001 | cap: services/capture [С] | 10 | FUN_101f30f6 | — | —  |
| 0x42030041 | cap: services/capture [С] | 2 | FUN_101f30f6 | — | —  |
| 0x4203071c |  | 1 | FUN_11b75f88 | — | — |
| 0x42040101 | lib: lib [С] | 9 | FUN_10173af0, FUN_10173b80, FUN_10173c04, FUN_10173c70, FUN_10173cde… | — | FUN_10173af0, FUN_10173b80, FUN_10173c04, FUN_10173c70  |
| 0x42040102 | cap: services/capture [С] | 16 | FUN_100751c8, FUN_10075314, FUN_10075392, FUN_10075494, FUN_10075510… | FUN_10075392 | —  |
| 0x42040107 | cap: services/capture [С] | 8 | FUN_10074e26 | — | —  |
| 0x42040108 | drv: drivers/tg/services/capture [С] | 28 | FUN_100749de, FUN_100dd162, FUN_100dd808, FUN_100dd818, FUN_100dd82a | — | —  |
| 0x42040109 | lib: lib [С] | 5 | FUN_10173ee8, FUN_10173f40, FUN_10173f90, FUN_10173fd0, FUN_1017402a | — | FUN_10173ee8, FUN_10173f40, FUN_10173fd0, FUN_1017402a  |
| 0x4204010f | cap: services/capture [С] | 1 | FUN_100a9bde | — | FUN_100a9bde  |
| 0x42040114 | drv: drivers/tg [С] | 5 | FUN_100dc3ba | — | —  |
| 0x42040115 | drv: drivers/tg [С] | 2 | FUN_100dcfa6 | — | —  |
| 0x42040123 | cap: services/capture [С] | 3 | FUN_10074658, FUN_1007468e, FUN_100747fc | FUN_1007468e, FUN_100747fc | FUN_10074658  |
| 0x42040124 | drv: drivers/tg [С] | 2 | FUN_100dbcc6, FUN_100dbcea | — | —  |
| 0x42040501 | gen: modules/gen/0x1009 [С] | 5 | FUN_1008ff60, FUN_10090132 | — | —  |
| 0x42040702 | drv: drivers/tg [С] | 8 | FUN_100dbdfe, FUN_100dbe54, FUN_100dbece, FUN_100dbf62, FUN_100dbf94… | — | FUN_100dbdfe, FUN_100dbe54, FUN_100dbece, FUN_100dbf62  |
| 0x42040703 | drv: drivers/tg [С] | 13 | FUN_100dafce, FUN_100db432 | — | —  |
| 0x4204070e | drv: drivers/tg [С] | 1 | FUN_100db688 | — | —  |
| 0x42040720 | drv: drivers/tg [С] | 1 | FUN_100dade0 | — | —  |
| 0x42040902 | drv: drivers/tg [С] | 8 | FUN_100dbdcc, FUN_100dbe9c, FUN_100dbf00, FUN_100dbf30, FUN_100dbfc6… | — | FUN_100dbdcc, FUN_100dbe9c, FUN_100dbf00, FUN_100dbf30  |
| 0x42040903 | drv: drivers/tg [С] | 15 | FUN_100db73c | — | —  |
| 0x42040908 | drv: drivers/tg [С] | 7 | FUN_100dc188, FUN_100dc1c4, FUN_100dc20c, FUN_100dc26e, FUN_100dc2a0… | — | FUN_100dc188, FUN_100dc1c4, FUN_100dc20c, FUN_100dc26e  |
| 0x42040a02 | cap: services/capture/services/storage [С] | 5 | FUN_1008fe04, FUN_1008fe6e, FUN_10240200 | — | FUN_1008fe6e  |
| 0x42050200 | set: services/settings/services/system [С] | 2 | FUN_101ae7ae, FUN_101b0abc | — | —  |
| 0x42051000 | set: services/settings [С] | 1 | FUN_101afeec | — | —  |
| 0x42051200 | svc: services/system [С] | 1 | FUN_101b0520 | — | —  |
| 0x42051201 | svc: services/system [С] | 1 | FUN_101b08fe | — | —  |
| 0x42060000 | svc: services/playback [С] | 12 | FUN_1038f0a4 | — | —  |
| 0x42060001 | ptp: services/ptp [С] | 2 | FUN_10365d1e, FUN_10365eba | — | —  |
| 0x42060002 | storage: services/storage [С] | 8 | FUN_10249c8e, FUN_1024cb38, FUN_1024ccf8 | FUN_1024ccf8 | —  |
| 0x42060004 | storage: services/storage [С] | 3 | FUN_10249c8e | — | —  |
| 0x42060005 | gen: modules/gen/0x1033/services/storage [С] | 6 | FUN_1024a34e, FUN_10332bb0, FUN_10332e74, FUN_10332ec0, filesystem_start | — | —  |
| 0x42060006 | gen: modules/gen/0x1033 [С] | 3 | FUN_103329d4, FUN_10332a2e, FUN_10332ab8 | — | —  |
| 0x42060014 | storage: services/storage [С] | 2 | FUN_10249562 | — | —  |
| 0x42060016 | storage: services/storage/services/hdmi [С] | 2 | FUN_1024dbfc, FUN_102526ac | FUN_1024dbfc | FUN_102526ac  |
| 0x4206001e | storage: services/storage [С] | 3 | FUN_1024db5a, FUN_1024dbfc | FUN_1024dbfc | —  |
| 0x4206001f |  | 1 | thunk_FUN_103717d8 | — | — |
| 0x42060200 | storage: services/storage [С] | 3 | FUN_1024dbfc, FUN_102aedd8 | FUN_1024dbfc | —  |
| 0x42061001 | ptp: services/ptp [С] | 1 | FUN_10365d1e | — | —  |
| 0x42061005 | gen: modules/gen/0x1033 [С] | 2 | FUN_10332bb0, FUN_10332ec0 | — | —  |
| 0x42061006 | gen: modules/gen/0x1033/services/playback [С] | 14 | FUN_103329d4, FUN_10332a2e, FUN_10332ab8, FUN_10332bb0, FUN_1038f0a4 | — | —  |
| 0x42061007 | ptp: services/ptp [С] | 2 | FUN_1036bd16, FUN_1036bf0e | — | —  |
| 0x4206101f | ptp: services/ptp [С] | 1 | FUN_1036e294 | — | —  |
| 0x42061100 | ptp: services/ptp [С] | 1 | FUN_1036fa16 | FUN_1036fa16 | —  |
| 0x42061200 | storage: services/storage/services/display [С] | 3 | FUN_10240200, FUN_103703b4 | — | —  |
| 0x42062006 | gen: modules/gen/0x1033/services/playback [С] | 14 | FUN_103329d4, FUN_10332a2e, FUN_10332ab8, FUN_10332bb0, FUN_1038f0a4 | — | —  |
| 0x42062009 | storage: services/storage [С] | 1 | FUN_10249562 | — | —  |
| 0x42062010 | gen: modules/gen/0x1033 [С] | 2 | FUN_10332e74, FUN_10332ec0 | — | —  |
| 0x4206201f | storage: services/storage [С] | 3 | FUN_1024dbfc, thunk_FUN_103717d8 | FUN_1024dbfc | —  |
| 0x42063000 | storage: services/storage [С] | 1 | FUN_1024c5c0 | — | —  |
| 0x42063002 | storage: services/storage [С] | 1 | FUN_102497dc | FUN_102497dc | —  |
| 0x42063004 | svc: services/playback [С] | 1 | FUN_1039209c | — | —  |
| 0x42064001 | ptp: services/ptp [С] | 5 | FUN_1036f01a | — | —  |
| 0x42064003 | svc: services/playback [С] | 1 | FUN_1039209c | — | —  |
| 0x42065000 | storage: services/storage [С] | 1 | FUN_1024c5c0 | — | —  |
| 0x42066000 | storage: services/storage [С] | 4 | FUN_1024c63e, FUN_1024d448, FUN_1024d9b6, FUN_1024dbfc | FUN_1024dbfc | —  |
| 0x42067002 |  | 2 | FUN_10252534 | — | — |
| 0x420a0001 | svc: services/clock [С] | 5 | FUN_1021aeca, FUN_1021af08, FUN_1021b0a0, FUN_1021b0c4 | — | —  |
| 0x420c0001 | storage: services/storage/services/movie [С] | 3 | FUN_10277096, FUN_102937e6 | FUN_102937e6 | —  |
| 0x420c0002 | movie: services/movie [С] | 3 | FUN_102932c2, FUN_102934c8 | — | —  |
| 0x420c0003 | storage: services/storage [С] | 3 | FUN_10277096 | — | —  |
| 0x420c0011 | gen: modules/gen/0x1051 [С] | 4 | FUN_10518c34 | FUN_10518c34 | —  |
| 0x420c0081 | lib: lib/fileapi [С] | 1 | FUN_10292e8e | — | —  |
| 0x420c0082 | movie: services/movie [С] | 2 | FUN_102937e6, FUN_102939f0 | FUN_102937e6 | —  |
| 0x420c0092 | gen: modules/gen/0x104f [С] | 1 | FUN_104f1600 | FUN_104f1600 | —  |
| 0x420cf20d | gen: modules/gen/0x104c [С] | 1 | FUN_104c036e | — | —  |
| 0x420d0013 | drv: drivers/gpio [С] | 5 | FUN_101d9bca, FUN_101d9bd6, FUN_101d9c22 | — | —  |
| 0x420e0001 | drv: drivers/gpio [С] | 3 | FUN_101da412, FUN_101daa52 | — | —  |
| 0x420f0004 | boot: boot [С] | 4 | FUN_102f9e54, FUN_102f9f4a, FUN_102fa012 | — | —  |
| 0x420f000a | svc: services/playback [С] | 1 | FUN_104b5452 | — | —  |
| 0x420f000c | svc: services/playback [С] | 1 | FUN_104b5452 | — | —  |
| 0x420f003c | boot: boot [С] | 16 | FUN_102f9b10, FUN_102f9bae, FUN_102f9d48, FUN_102f9d82, FUN_102f9e18… | — | FUN_102fe3fe  |
| 0x420f003f | boot: boot [С] | 1 | FUN_102f9c8a | — | —  |
| 0x42100001 | svc: services/clock [С] | 3 | FUN_1021aa64, FUN_1021ac8e, FUN_1021ad46 | — | —  |
| 0x42100002 | svc: services/clock [С] | 2 | FUN_1021aa64 | — | —  |
| 0x42110001 | svc: services/playback [С] | 3 | FUN_104bc7ec, FUN_104bcbfe | FUN_104bc7ec | FUN_104bcbfe  |
| 0x42170401 | vp: drivers/videopipe [С] | 2 | FUN_101188f4, FUN_10118938 | FUN_101188f4 | —  |
| 0x42170402 | vp: drivers/videopipe [С] | 1 | FUN_101190dc | FUN_101190dc | FUN_101190dc  |
| 0x42171402 | kern: kernel/syscalls [С] | 9 | FUN_1005850e | — | —  |
| 0x42180405 | drv: drivers/tg [С] | 10 | FUN_100deb4a, FUN_100deb7e, FUN_100dec72, FUN_100dedc6, FUN_100deec6 | — | —  |
| 0x42180411 | cap: services/capture [С] | 1 | FUN_100ac108 | FUN_100ac108 | —  |
| 0x42180431 | cap: services/capture [С] | 1 | FUN_100bb1de | — | —  |
| 0x42180802 | IMP job | 2 | FUN_100bd932, FUN_100bd990 | — | — |
| 0x42180804 | imp: старт обработки [К: imp_job.c] | 1 | FUN_100ac108 | FUN_100ac108 | —  |
| 0x42180806 | IMP job | 18 | FUN_100e14aa, FUN_100e1f4e, imp_acquire, imp_run, imp_wait | — | — |
| 0x42180c01 | drv: drivers/gpio [С] | 5 | FUN_101da100, FUN_101da128, FUN_101da36c, FUN_101da380 | FUN_101da380 | —  |
| 0x42180c04 | core: core/runtime [С] | 2 | FUN_100e53d4, FUN_100e5446 | FUN_100e53d4 | FUN_100e5446  |
| 0x42180c41 | core: core/runtime [С] | 1 | FUN_100e53d4 | FUN_100e53d4 | —  |
| 0x42180c84 | drv: drivers/gpio [С] | 11 | FUN_101d9c22, FUN_101d9d02, FUN_101d9e34, FUN_101da02a | — | —  |
| 0x42181405 | svc: services/clock [С] | 11 | FUN_1021b0c4, FUN_1021b3ec, FUN_1021b4d0, FUN_1021b546, FUN_1021b632 | — | —  |
| 0x42181801 | svc: services/playback/services/capture [С] | 3 | FUN_100a9eba, FUN_10389126, FUN_103892b0 | — | —  |
| 0x42181802 | cap: services/capture/services/ui [С] | 3 | FUN_102091c8, FUN_102093a0, FUN_10460a04 | — | FUN_10460a04  |
| 0x42181803 | gen: modules/gen/0x1031 [С] | 1 | FUN_1031e88c | FUN_1031e88c | —  |
| 0x42181805 | cap: services/capture [С] | 7 | FUN_10208d9e, FUN_10208dda, FUN_10208f4a, FUN_102090ec, FUN_10209174 | — | —  |
| 0x42181c01 | cap: services/capture [С] | 1 | FUN_100a9eba | — | —  |
| 0x42181c05 | kern: kernel/tk-glue/lib [С] | 7 | FUN_101732ba, FUN_1017340a, FUN_101735da, nk_evf_twait_and_clr | — | nk_evf_twait_and_clr  |
| 0x42182001 | cap: services/capture [С] | 1 | FUN_100ab144 | — | —  |
| 0x42182033 | cap: services/capture [С] | 1 | FUN_100ac108 | FUN_100ac108 | —  |
| 0x42182035 | core: core/runtime [С] | 10 | FUN_100e3194, FUN_100e3276, FUN_100e34d2, FUN_100e35d2 | — | —  |
| 0x42182411 | core: core/runtime [С] | 1 | FUN_100e317c | — | —  |
| 0x42182412 | imp: services/imp/core/runtime [С] | 5 | FUN_100e2d18, FUN_100e2d64, FUN_100e30a0 | — | —  |
| 0x42182801 | cap: services/capture [С] | 1 | FUN_100c5392 | — | —  |
| 0x42182833 | imp: services/imp [С] | 2 | FUN_100e2d18 | — | —  |
| 0x42182835 | imp: services/imp [С] | 8 | FUN_100e28a2, FUN_100e28e2, FUN_100e2a12, FUN_100e2bec | — | —  |
| 0x42182c22 | svc: services/audio [С] | 10 | FUN_101cadd8, FUN_101cb070 | — | —  |
| 0x42182c84 | svc: services/audio [С] | 8 | FUN_101cb1c0, FUN_101cb2d0, FUN_101cb358, FUN_101cb384, FUN_101cb3ae… | — | —  |
| 0x42183008 | drv: drivers/gpio/services/hdmi [С] | 2 | FUN_101d4fcc, FUN_102599fe | — | FUN_101d4fcc, FUN_102599fe  |
| 0x42183009 | drv: drivers/gpio/modules/gen/0x1012 [С] | 38 | FUN_1012c0d6, FUN_1012c2a0, FUN_101d329c, FUN_101d4c5c, FUN_101d60f4… | — | FUN_101d329c, FUN_101d4c5c, FUN_101d60f4, FUN_101d6b00  |
| 0x4218300c | gen: modules/gen/0x1022 [С] | 4 | FUN_1022b4b6, FUN_1022f1e2 | — | —  |
| 0x4218300d | cap: services/capture [С] | 19 | FUN_101f009e, FUN_101f0314 | — | —  |
| 0x42183081 | gen: modules/gen/0x1012 [С] | 2 | FUN_1012e0ce, FUN_1012e36e | — | —  |
| 0x42183082 | cap: services/capture/drivers/lens [С] | 4 | FUN_100ac982, FUN_100e131c, FUN_1013001e | FUN_100ac982 | —  |
| 0x42183084 | gen: modules/gen/0x1012 [С] | 1 | FUN_1012fcfa | — | —  |
| 0x42183088 | drv: drivers/tg [С] | 8 | FUN_100def20, FUN_100df06e, FUN_100df112 | — | —  |
| 0x421830e4 | gen: modules/gen/0x1019 [С] | 4 | FUN_10190242 | — | FUN_10190242  |
| 0x421830e5 | vp: drivers/videopipe [С] | 2 | FUN_101194a0 | FUN_101194a0 | —  |
| 0x421830f3 |  | 2 | FUN_1018fe2e | — | FUN_1018fe2e |
| 0x42183414 | core: core/runtime-stubs [С] | 1 | FUN_100e3a9a | — | —  |
| 0x42183418 | core: core/runtime/core/runtime-stubs [С] | 5 | FUN_100e35d2, FUN_100e363c, FUN_100e3954 | — | —  |
| 0x4219ea4f | gen: modules/gen/0x1031 [С] | 1 | FUN_1031eba4 | — | —  |
| 0x421ceb42 | svc: services/clock [С] | 1 | FUN_1021828e | — | —  |
| 0x421ff361 | storage: services/storage [С] | 2 | FUN_10285a1e, FUN_10287f20 | — | —  |
| 0x4230e028 | sensor: drivers/sensor [С] | 1 | FUN_1010f9f4 | — | —  |
| 0x4238aa3b | sensor: drivers/sensor [С] | 1 | FUN_1010f9f4 | — | —  |
| 0x4238b000 | sensor: drivers/sensor [С] | 1 | FUN_1010f9f4 | — | —  |
| 0x4240f412 |  | 2 | FUN_11b37364, FUN_11bbd0fc | — | — |
| 0x4240f44f |  | 2 | FUN_11b430f0, FUN_11bc8e88 | — | — |
| 0x424350c0 |  | 2 | FUN_11b189b8, FUN_11b9d5d0 | — | — |
| 0x42444459 |  | 1 | FUN_11a7d538 | — | — |
| 0x4248033a |  | 1 | FUN_11b75f88 | — | — |
| 0x425f6449 |  | 1 | FUN_119e8494 | — | — |
| 0x42652ee0 | gen: modules/gen/0x104e [С] | 1 | FUN_104eacee | — | —  |
| 0x42676e69 |  | 1 | FUN_119e8494 | — | — |
| 0x426dda00 | gen: modules/gen/0x1050 [С] | 1 | FUN_10505c2a | — | —  |
| 0x426e040f |  | 1 | FUN_104e02c2 | — | — |
| 0x42700000 | set: services/settings [С] | 2 | FUN_10186100 | — | —  |
| 0x42746365 |  | 1 | FUN_119e8494 | — | — |
| 0x4276da00 | drv: drivers/shutter [С] | 1 | FUN_100f65d0 | — | —  |
| 0x4280f44f |  | 2 | FUN_11b38d24, FUN_11bbeabc | — | — |
| 0x42810849 | svc: services/system [С] | 1 | FUN_101b16dc | — | —  |
| 0x42813096 | gen: modules/gen/0x1019 [С] | 1 | FUN_10196934 | — | —  |
| 0x428168e1 | disp: services/display [С] | 1 | FUN_103e579e | — | —  |
| 0x42817839 |  | 1 | FUN_11b06222 | — | — |
| 0x4281b109 | ptp: services/ptp [С] | 1 | FUN_10355a50 | — | —  |
| 0x42838a13 |  | 1 | FUN_11a5cf2c | — | — |
| 0x428403c0 |  | 2 | FUN_11a7f17c | — | — |
| 0x42844875 | lib: lib/efiutils [С] | 1 | String_c_102b6b5e | — | —  |
| 0x4284684c | lib: lib/efiutils [С] | 2 | FUN_102b1704 | — | —  |
| 0x4284b13f | gen: modules/gen/0x1050 [С] | 1 | FUN_10505fa0 | — | —  |
| 0x42851c6d | boot: boot [С] | 1 | FUN_102f0d1a | — | —  |
| 0x42861c76 |  | 1 | FUN_11ae3228 | — | — |
| 0x42861e40 | drv: drivers/gpio [С] | 1 | FUN_101d9c22 | — | —  |
| 0x4286f240 |  | 1 | FUN_11afc7fe | — | — |
| 0x42871c60 | disp: services/display [С] | 1 | FUN_103e9fb2 | — | —  |
| 0x4287ff7b | svc: services/lifeshare [С] | 1 | FUN_102d2d1c | — | —  |
| 0x4288100a | svc: services/audio [С] | 1 | FUN_101c6cf6 | — | —  |
| 0x42881024 |  | 1 | FUN_1014fd5e | — | — |
| 0x4288490e | ptp: services/ptp [С] | 1 | FUN_10326e1a | — | FUN_10326e1a  |
| 0x42886821 | svc: services/hdmi [С] | 1 | FUN_1025e01a | — | —  |
| 0x42889002 | gen: modules/gen/0x103c [С] | 1 | FUN_103ca5fe | — | —  |
| 0x428a2b54 | core: core/runtime [С] | 1 | FUN_100e9a18 | — | —  |
| 0x428a311c |  | 1 | FUN_11a551e2 | — | — |
| 0x428a8842 |  | 1 | wfa_wmmps_c_11ae2288 | — | — |
| 0x428b0300 | gen: modules/gen/0x1022 [С] | 1 | FUN_102265ac | — | —  |
| 0x428b68eb | svc: services/hdmi [С] | 1 | FUN_102646a0 | — | —  |
| 0x428c6914 | drv: drivers/shutter [С] | 1 | FUN_100f3a54 | — | —  |
| 0x428ce008 |  | 1 | FUN_100a0b38 | — | — |
| 0x42900112 |  | 2 | FUN_11b62884, FUN_11be87d8 | — | — |
| 0x42901a81 |  | 1 | FUN_11a1928c | — | — |
| 0x42912031 | gen: modules/gen/0x1049 [С] | 1 | FUN_104937ee | — | —  |
| 0x42932000 | svc: services/lifeshare [С] | 1 | FUN_102d33d4 | — | —  |
| 0x42933004 |  | 2 | FUN_11b62e4c, FUN_11be8da0 | — | — |
| 0x42933017 | gen: modules/gen/0x1009 [С] | 1 | FUN_1009e098 | — | —  |
| 0x4293c010 | gen: modules/gen/0x1052 [С] | 2 | FUN_10524486 | — | —  |
| 0x42943700 | storage: services/storage [С] | 1 | FUN_1024b3aa | — | —  |
| 0x4295681a |  | 2 | FUN_11b278e2, FUN_11bad6ae | — | — |
| 0x4298e004 | set: services/settings [С] | 1 | FUN_10188ee2 | — | —  |
| 0x42996ae1 | cap: services/capture [С] | 1 | FUN_100a2980 | — | —  |
| 0x429a37ca |  | 2 | FUN_11b36880, FUN_11bbc618 | — | — |
| 0x429a4b01 | ptp: services/ptp [С] | 1 | FUN_10365128 | — | —  |
| 0x429a7044 | gen: modules/gen/0x104e [С] | 1 | FUN_104ed754 | — | —  |
| 0x429a79a8 | gen: modules/gen/0x1033 [С] | 1 | FUN_10339be6 | — | —  |
| 0x429a8e5b |  | 2 | FUN_11b32594, FUN_11bb8350 | — | — |
| 0x429a9200 | gen: modules/gen/0x1048 [С] | 1 | FUN_1048604c | — | —  |
| 0x429c0310 | gen: modules/gen/0x104e [С] | 2 | FUN_104efc70, FUN_104efd1c | — | —  |
| 0x42a03471 |  | 1 | FUN_11a4c3b6 | — | — |
| 0x42a30000 | set: services/settings [С] | 1 | FUN_10186236 | — | —  |
| 0x42a86830 | svc: services/network [С] | 1 | FUN_104dfab0 | — | —  |
| 0x42a8b2c0 | cap: services/capture/modules/gen/0x104a [С] | 2 | FUN_100a26f0, FUN_104ac408 | — | —  |
| 0x42a8f841 | svc: services/playback [С] | 1 | FUN_104b83c2 | — | —  |
| 0x42ac1900 | gen: modules/gen/0x1050 [С] | 1 | FUN_10508be4 | — | —  |
| 0x42ae1c76 |  | 1 | FUN_11a8c432 | — | — |
| 0x42af1cbf | gen: modules/gen/0x1022 [С] | 1 | FUN_1022628a | — | —  |
| 0x42b00000 |  | 1 | FUN_102aedd8 | — | — |
| 0x42b06ba8 | cap: services/capture [С] | 1 | FrontEndService_c_1007a204 | — | —  |
| 0x42b0fb1a | vp: drivers/videopipe [С] | 1 | FUN_1011de40 | — | —  |
| 0x42b41c64 | gen: modules/gen/0x103f [С] | 1 | FUN_103f913c | — | —  |
| 0x42b91035 | disp: services/display [С] | 1 | FUN_103e946e | — | —  |
| 0x42bcb224 | set: services/settings [С] | 1 | FUN_101ee52c | — | —  |
| 0x42bdf827 |  | 1 | FUN_11a16e1a | — | — |
| 0x42be07f9 | svc: services/playback [С] | 1 | FUN_104b83c2 | — | —  |
| 0x42c80000 | disp: services/display/services/settings [С] | 6 | FUN_10186100, FUN_103718ae, FUN_1045d038, FUN_1045d710, FUN_1045e266… | — | —  |
| 0x42c86900 | svc: services/clock [С] | 1 | FUN_1021b0c4 | — | —  |
| 0x42eb0478 |  | 1 | FUN_11b06cde | — | — |
| 0x42fe0000 | gen: modules/gen/0x104e/modules/gen/0x1050 [С] | 2 | FUN_104e6000, FUN_105055de | — | —  |
| 0x43010002 | cap: services/capture [С] | 4 | FUN_101f2e18 | — | —  |
| 0x43010004 | cap: services/capture [С] | 3 | FUN_101f2e18 | — | —  |
| 0x43012010 |  | 1 | FUN_11a71488 | — | — |
| 0x43020001 | core: core/buffers [С] | 4 | FUN_100e4c88, FUN_100e4d3a, FUN_100e4e16, buffer_registry_query | — | —  |
| 0x43040100 | svc: services/hdmi [С] | 7 | record_start_gate | — | —  |
| 0x43040107 | svc: services/hdmi [С] | 1 | FUN_1026cfc0 | — | —  |
| 0x43040108 | svc: services/hdmi [С] | 1 | record_start_gate | — | —  |
| 0x43040200 | cap: services/capture/services/storage [С] | 2 | FUN_1020a482, FUN_10276902 | — | —  |
| 0x43040300 | gen: modules/gen/0x104f [С] | 4 | FUN_104f5782 | — | —  |
| 0x43040304 | gen: modules/gen/0x104f [С] | 16 | FUN_104f5782, FUN_104f5b6c | — | —  |
| 0x4304030a | svc: services/playback [С] | 1 | FUN_1039fd3e | FUN_1039fd3e | —  |
| 0x43040403 | gen: modules/gen/0x104f [С] | 1 | FUN_104f5eae | — | —  |
| 0x43060001 |  | 1 | FUN_10294682 | — | — |
| 0x43060002 | movie: services/movie [С] | 6 | FUN_10293d1e, FUN_10294682 | — | —  |
| 0x43060010 | svc: services/muxer [С] | 9 | FUN_102c077c | — | —  |
| 0x43060020 | gen: modules/gen/0x104f [С] | 1 | FUN_104f1810 | FUN_104f1810 | —  |
| 0x4306f005 |  | 1 | FUN_11b00504 | — | — |
| 0x43080002 | gen: modules/gen/0x1009 [С] | 3 | FUN_10090824, FUN_100909a6 | — | —  |
| 0x43080003 | gen: modules/gen/0x1009 [С] | 1 | FUN_10090d56 | — | —  |
| 0x43080509 |  | 1 | FUN_11a21e62 | — | — |
| 0x43082110 | storage: services/storage [С] | 1 | FUN_10245b44 | — | —  |
| 0x43088b20 | svc: services/hdmi [С] | 1 | FUN_10266f7e | — | —  |
| 0x43089100 |  | 1 | FUN_11b0072a | — | — |
| 0x43090001 | svc: services/audio [С] | 9 | FUN_101c382a | — | —  |
| 0x43090011 | kern: kernel/syscalls [С] | 8 | FUN_100588fc | FUN_100588fc | —  |
| 0x4309e9d0 | gen: modules/gen/0x1023 [С] | 1 | FUN_10237e92 | — | —  |
| 0x430a0001 | svc: services/hdmi [С] | 1 | FUN_1025462c | — | —  |
| 0x430c0001 | cap: services/capture [С] | 2 | FUN_101f368e | — | —  |
| 0x430c0002 | storage: services/storage [С] | 3 | FUN_102415e0, FUN_10241c2c, FUN_10349a0e | — | —  |
| 0x430c0003 | kern: kernel/syscalls [С] | 1 | conv_e5c6 | — | —  |
| 0x430c6bf5 | svc: services/playback [С] | 1 | FUN_104bef6a | — | —  |
| 0x430d0002 | svc: services/clock [С] | 6 | FUN_1021c184, FUN_1021c784 | — | —  |
| 0x430d0003 | svc: services/clock [С] | 4 | FUN_1021c184 | — | —  |
| 0x430d0004 | svc: services/clock [С] | 1 | FUN_1021c49e | — | —  |
| 0x430e0003 | svc: services/playback [С] | 2 | FUN_1038efb4, FUN_1038f9a0 | — | FUN_1038f9a0  |
| 0x430e0004 | svc: services/playback [С] | 4 | FUN_10392cd8, FUN_10392dae | — | FUN_10392dae  |
| 0x430e004f |  | 1 | FUN_11b75f88 | — | — |
| 0x430e0052 |  | 2 | FUN_11b75f88 | — | — |
| 0x430e0054 |  | 1 | FUN_11b75f88 | — | — |
| 0x430f0001 | svc: services/clock [С] | 5 | FUN_10212872, FUN_10213196 | FUN_10212872 | —  |
| 0x43100001 |  | 1 | FUN_100e513e | — | — |
| 0x431012cf | gen: modules/gen/0x1050 [С] | 1 | FUN_105063d6 | — | —  |
| 0x43110212 |  | 1 | FUN_11a96e68 | — | — |
| 0x43117802 | lib: lib/efiutils [С] | 1 | String_c_102b8804 | — | —  |
| 0x43120000 | boot: boot [С] | 3 | FUN_102fe6e8 | — | —  |
| 0x43120002 | boot: boot [С] | 33 | FUN_102fc000, FUN_102fc274, FUN_102fc342, FUN_102fc48a, FUN_102fc8b4… | — | —  |
| 0x43120003 | boot: boot [С] | 36 | FUN_102fc000, FUN_102fc274, FUN_102fc8b4, FUN_102fd9f6, FUN_102fdbea… | — | —  |
| 0x43120004 | boot: boot [С] | 11 | FUN_102fd408, FUN_102fdbea, FUN_102fde46, FUN_102fdfba, FUN_102fe6e8… | — | —  |
| 0x43120005 | boot: boot [С] | 8 | FUN_102fc000, FUN_102fe028, FUN_102fe2f8, FUN_102fe368 | — | —  |
| 0x43120007 | boot: boot/services/wdc [С] | 12 | FUN_102ebd6c, FUN_102fd144, FUN_102fe6e8 | — | —  |
| 0x4312000b | svc: services/lifeshare [С] | 1 | FUN_102c7fd8 | — | —  |
| 0x4312000c | boot: boot [С] | 11 | FUN_102fba86, FUN_102fbd0a, FUN_102fc8b4, FUN_102fceca | — | —  |
| 0x4312000d | boot: boot [С] | 4 | FUN_102fbf06, FUN_102fc274 | — | —  |
| 0x43120011 | storage: services/storage [С] | 3 | FUN_1030d714, FUN_1030d848, FUN_1030d880 | — | —  |
| 0x43120012 | boot: boot/lib/fileapi [С] | 18 | FUN_102e2774, FUN_102fcf84, FUN_102fcfb6, FUN_102fe93c, FUN_102ff1c8… | — | —  |
| 0x43120015 | boot: boot [С] | 2 | FUN_102ff53c | — | —  |
| 0x43120019 | storage: services/storage [С] | 1 | FUN_1030d53c | — | —  |
| 0x43130101 | gen: modules/gen/0x1052 [С] | 1 | FUN_1052fbb8 | — | —  |
| 0x43130201 | gen: modules/gen/0x1052 [С] | 2 | FUN_1052fc1c | — | —  |
| 0x43132210 | gen: modules/gen/0x1052 [С] | 4 | FUN_1052fc1c, FUN_1052fc84 | — | —  |
| 0x43132220 | svc: services/hdmi [С] | 27 | FUN_10250232 | — | —  |
| 0x43140001 | svc: services/audio [С] | 1 | AudioApplicationServiceMovieRec_c_101cf43c | — | AudioApplicationServiceMovieRec_c_101cf43c  |
| 0x43140003 | cap: services/capture/services/audio [С] | 17 | AudioApplicationServiceMovieRec_c_101cf43c, FUN_10072a84, FUN_10072acc, FUN_10072b14, FUN_10072ba2… | — | AudioApplicationServiceMovieRec_c_101cf43c, FUN_10072a84, FUN_10072acc, FUN_10072b14  |
| 0x43140005 | svc: services/audio [С] | 1 | FUN_101cfdec | — | FUN_101cfdec  |
| 0x43140007 | svc: services/audio/lib [С] | 16 | FUN_101743d6, FUN_101cf11a, FUN_101cf212, FUN_101cf282 | FUN_101cf11a | FUN_101cf212, FUN_101cf282  |
| 0x43140008 | lib: lib [С] | 2 | FUN_10173cde, FUN_10173e2a | — | FUN_10173cde, FUN_10173e2a  |
| 0x43140015 | core: core/runtime/services/clock [С] | 13 | FUN_100e5b40, FUN_102130ea | — | FUN_102130ea  |
| 0x43140016 | svc: services/clock [С] | 1 | FUN_10212b9c | — | —  |
| 0x43140017 | svc: services/clock [С] | 2 | FUN_1021793c, FUN_102179e8 | FUN_1021793c | FUN_1021793c, FUN_102179e8  |
| 0x43140028 | svc: services/clock [С] | 4 | FUN_10212872, FUN_102129d6, FUN_10212b9c | FUN_10212872 | FUN_102129d6  |
| 0x43140029 | svc: services/clock [С] | 3 | FUN_102143f2, FUN_1021449e, FUN_102144e4 | FUN_102143f2 | FUN_102143f2  |
| 0x4314002a | svc: services/clock [С] | 1 | FUN_1021355c | — | FUN_1021355c  |
| 0x4314002b | core: core/runtime [С] | 4 | FUN_100e598c | — | —  |
| 0x4314002c | lib: lib [С] | 1 | FUN_10173f40 | — | FUN_10173f40  |
| 0x43160001 | gen: modules/gen/0x1009/services/settings [С] | 2 | FUN_10097102, FUN_101acbbc | — | —  |
| 0x43180002 | gen: modules/gen/0x1023 [С] | 3 | FUN_1023ea20 | — | —  |
| 0x43184308 | lib: lib/fileapi [С] | 1 | FUN_102ef588 | — | —  |
| 0x43186e74 |  | 1 | FUN_104e02c2 | — | — |
| 0x43190001 | svc: services/clock [С] | 5 | FUN_1021b834, FUN_1021ba76 | — | —  |
| 0x43192010 | gen: modules/gen/0x1052 [С] | 1 | FUN_105227a4 | — | —  |
| 0x43205046 |  | 1 | FUN_11bdea5e | — | — |
| 0x43205353 |  | 1 | FUN_119e4014 | — | — |
| 0x4320646e |  | 1 | app_common_uartif_NC_c_11ae33d6 | — | — |
| 0x43340000 | disp: services/display/services/settings [С] | 5 | FUN_10186236, FUN_10250fdc, FUN_1045d710, FUN_1045e266, FUN_104ec18e | — | —  |
| 0x43400000 | svc: services/clock [С] | 1 | FUN_102117a0 | — | —  |
| 0x43415f43 |  | 1 | FUN_11a7d538 | — | — |
| 0x43415f44 |  | 1 | FUN_11a7d538 | — | — |
| 0x43415f45 |  | 2 | FUN_11a19052, FUN_11a7d538 | — | — |
| 0x43415f47 |  | 1 | FUN_11a7d538 | — | — |
| 0x43415f52 |  | 1 | FUN_11a2b52c | — | — |
| 0x43418a22 |  | 1 | FUN_11a741d4 | — | — |
| 0x43419900 |  | 1 | FUN_11a06554 | — | — |
| 0x43425246 |  | 1 | FUN_119ee1a4 | — | — |
| 0x4343414e |  | 1 | FUN_11a2b52c | — | — |
| 0x4343415f |  | 6 | FUN_11a18f00, FUN_11a1943c, FUN_11a7d538, thunk_FUN_11a7f13c | — | — |
| 0x43454a42 |  | 1 | FUN_11a7d538 | — | — |
| 0x43454a45 |  | 1 | FUN_11a2b52c | — | — |
| 0x43455053 |  | 1 | FUN_1052cbe4 | — | — |
| 0x43455220 |  | 1 | FUN_11ae1e10 | — | — |
| 0x4345535f |  | 2 | FUN_11a2b52c | — | — |
| 0x4348210a |  | 1 | FUN_11a89128 | — | — |
| 0x434823fd |  | 1 | FUN_11a72c46 | — | — |
| 0x4349444e |  | 1 | FUN_11a347c0 | — | — |
| 0x434a1d12 | gen: modules/gen/0x1050 [С] | 1 | FUN_105091ee | — | —  |
| 0x434b0400 |  | 1 | FUN_11b75f88 | — | — |
| 0x434e4143 |  | 2 | FUN_11a7d538, thunk_FUN_11a7f13c | — | — |
| 0x434f544f |  | 1 | FUN_11a7d538 | — | — |
| 0x43505053 |  | 1 | FUN_11a7d538 | — | — |
| 0x43507820 |  | 1 | FUN_11a41284 | — | — |
| 0x43534944 |  | 1 | FUN_11a7d538 | — | — |
| 0x43535953 |  | 1 | FUN_11e059cc | — | — |
| 0x43544547 |  | 1 | thunk_FUN_11a7f13c | — | — |
| 0x43591112 |  | 1 | FUN_104a7162 | — | — |
| 0x43594649 |  | 1 | FUN_11a7d538 | — | — |
| 0x435a2364 |  | 1 | FUN_11aff2f4 | — | — |
| 0x435f3055 | svc: services/ui [С] | 1 | FUN_10552060 | — | —  |
| 0x435f4553 |  | 1 | FUN_11a34608 | — | — |
| 0x435f5443 |  | 2 | FUN_11a34608 | — | — |
| 0x43611000 | gen: modules/gen/0x1019 [С] | 1 | FUN_10199e2c | — | —  |
| 0x43613175 |  | 2 | FUN_1055bb48, FUN_1055d868 | — | — |
| 0x43637474 |  | 1 | FUN_11a20794 | — | — |
| 0x436c6765 |  | 1 | FUN_1055ffc0 | — | — |
| 0x436e0c08 |  | 1 | FUN_104dffd4 | — | — |
| 0x43755020 | drv: drivers/shutter [С] | 1 | FUN_100f17f0 | — | —  |
| 0x43756776 |  | 2 | FUN_1055ffc0 | — | — |
| 0x437e7602 | svc: services/ui [С] | 1 | FUN_10533ec8 | — | —  |
| 0x437f0000 | gen: modules/gen/0x1050/modules/gen/0x104f [С] | 12 | FUN_104ffc98, FUN_10504862, FUN_10504896, FUN_10504c90, FUN_10504f32… | — | —  |
| 0x43814970 | vp: drivers/videopipe [С] | 1 | FUN_10118c4c | — | FUN_10118c4c  |
| 0x4388207f |  | 1 | FUN_11aafa4e | — | — |
| 0x43978000 | svc: services/hdmi [С] | 1 | FUN_10250fdc | — | —  |
| 0x43a0ccfc |  | 2 | FUN_11affb28, FUN_11affe76 | — | — |
| 0x43a8b150 | ptp: services/ptp [С] | 1 | FUN_1041ef48 | — | —  |
| 0x43b40000 | gen: modules/gen/0x104e [С] | 1 | FUN_104ecf70 | — | —  |
| 0x43b68000 | set: services/settings [С] | 1 | FUN_10186236 | — | —  |
| 0x43c02000 |  | 2 | FUN_11a99730, FUN_11ae80bc | — | — |
| 0x43c02004 |  | 1 | FUN_11a8986e | — | — |
| 0x43c9bf3c | svc: services/clock [С] | 1 | FUN_1021828e | — | —  |
| 0x43ce0000 | svc: services/hdmi [С] | 1 | FUN_10250fdc | — | —  |
| 0x43db43da |  | 1 | FUN_11bfbdb8 | — | — |
| 0x43f00000 | svc: services/clock [С] | 2 | FUN_102117a0 | — | —  |
| 0x43f0e8bd | gen: modules/gen/0x1047 [С] | 1 | FUN_1047d018 | — | —  |
| 0x43f1e92d | lib: lib/efiutils [С] | 1 | DevicePathFromText_c_102bb442 | — | —  |

## Диспетчеры сообщений

- `0x100793a1` — диспетчер завершения (кодер/миньки) [Q]
- `0x100799be` — отправка 0x419000c на переход 4->5 [S]
- `0x101165e0` — диспетчер бэкенда статуса (0x41082800, status[8]) [Q]

## Объекты-события (T-Kernel) [S]
- `0xc1d36c40` — флаг блока 0x2016 (IRQ 132/133)
- `0xc1d53788` — флаг DisSvD00 (HDMI hotplug/EDID)
- `0xc255903c` — bit 0x20 <- msg 0x4190006
- IMPMIPU0/1 handles: `0xc1d8811c` / `0xc1d88288`
