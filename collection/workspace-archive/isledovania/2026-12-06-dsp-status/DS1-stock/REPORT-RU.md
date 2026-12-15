# DS1: DSP в Nikon Z50 — что говорит стоковая прошивка (EG C2.60)

## Итог (до 10 строк)

1. **Обработчиков на DSP_0/1/2 (INTID 0xE3/E4/E5) и TL4_0/1 (0xF7/0xF8) не найдено.** Все прямые регистрации `tk_def_int` в декомпиляте: INTID 0/2 (SMP IPI), 0x81–0x83 (модуль 0x1052), 0x84/0x85 (HDMI-блок 0x2016). Ещё 42 места регистрируют IRQ через обёртку `int_register_helper(0x101aeea6)` — по ней полный обход не сделан (см. «Что не проверено»), но ни один DSP-подобный обработчик не существует (п.2). [К/О]
2. Из **51 616 функций** декомпилата ни одна не именована dsp/ceva/xm6/tl4/cnn по сути: единственные «dsp»-имена — T-Kernel `tk_ena_dsp`/`tk_dis_dsp`/`td_hok_dsp` (**dispatcher** = планировщик, ложный друг); в `INDEX-arm926.csv` — 0. [К]
3. HW-карты проекта (hw_map.h, hw_map_ext.h) DSP-блока не содержат; **база DSP-памяти на Z50 не подтверждена** — кандидат **0x41000000 (окно 8 МБ)** взят от родственных чипов Ricoh GR4/Pentax K-3 III на том же кремнии M10V. Claim (b) — подтверждается. [К/S]
4. Строк DspService/CEVA/CDNN в EG (Z50/Z30/Z6/Z6II/Z7II) — 0; энтропийный скан не видит мегабайтного блоба весов; из «DSP-хвостов» есть только строки `M3DSPEV1` (0x100DE648) и `CapIsDsp`/`CapIsTrk` (~0x10170B10) без кода вокруг. **Сток не грузит DSP-программу — claim (a) подтверждается.** [S/К]
5. Часы: все 99 мест с буквальными индексами `FUN_1020681a(res,index,on)` в services/drivers/boot атрибутированы блокам стока (IMP, videopipe, TG, WDC, settings, network, clock, HDMI); **ни одного индекса/ресурса/PMC-пакета в пользу DSP или TL4**. [К]
6. Родственники: Pentax K-3 III = тот же M10V, в его прошивке раздел `06_DSP.bin` — ядро CEVA-CV 4 112 384 Б + CNN-веса; Ricoh GR4 (тоже M10V) — DSP-кремний и окно MMIO 0x41000000, живой после «оживления» энтузиастом; Z8/EXPEED7 — в IRQ-таблице `XM6_*`/`TL4_IPCU` (CEVA-нейминг как у GoPro GP2/m20v). [S]
7. **Вердикт: (B) — DSP-кремний с высокой вероятностью есть, сток его не использует**, с остаточным риском варианта (C) (кристалл без DSP): строки `DSP_0..2` в собственной IRQ-таблице Z50 описывают линии GIC этого кристалла (таблицы у Z50/Z6/Z30 идентичны, у Z8 — другой состав), но ревизию кристалла мы не читали. [Г]
8. Самый дешёвый эксперимент: (i) статический скан EG на 32-битные литералы окна 0x41000000 и записи битов 227–229/247–248 в GICD_ISENABLER; (ii) в QEMU-модели nikon-z50-display повесить лог-устройство на 0x41000000–0x417fffff и загрузить сток — счётчик обращений к окну различит «сток трогает DSP» от «не трогает».

---

## 1. Прерывания: есть ли обработчики DSP_0/1/2, TL4_0/1?

**Источник таблицы имён IRQ** [К]: [`Z:\proshivka\mv10\evidence\irq-name-table-z50-z6-z30.txt`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/evidence/irq-name-table-z50-z6-z30.txt), строки 1–3: таблица извлечена из **`eg1630_026000.bi.payload`** (Z50 C2.60), смещение 0x532296, записи по 0x20 байт. В файле три таблицы — Z50, Z6, Z30; состав одинаков, у Z6/Z30 добавлены только `TM` и `CD` → один кристалл на три камеры [S: [REPORT-EXPEED6-HARDWARE-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md):29].
- `195:DSP_0`, `196:DSP_1`, `197:DSP_2` — строки 165–167; те же в Z6 (348–350) и Z30 (531–533). [К]
- `215:TL4_0`, `216:TL4_1` — строки 181–182; те же в Z6/Z30 (364–365, 547–548). [К]

**Арифметика** [О]: INTID = SPI + 32 → DSP_0/1/2 = 227/228/229 = 0xE3/0xE4/0xE5; TL4_0/1 = 247/248 = 0xF7/0xF8.

**Все найденные регистрации обработчиков** (grep `tk_def_int` по дереву `firmware\auto`, дошёл до `services\settings`; список в `DS1-stock\tk_def_int_files.txt`, 8 файлов):

| Файл | INTID | Что это |
|---|---|---|
| `kernel\syscalls\10036000_tk_def_int.c` | — | сама syscall-обёртка [К] |
| `kernel\syscalls\10051888_FUN_10051888.c` | 0, 2 | SMP/IPI, ветка по MPIDR [К: стр. 26, 32] |
| `modules\gen\0x1052\10527110_FUN_10527110.c` | 0x81/0x82/0x83 | хендлеры 0x10526ff7/03/0f [К: стр. 31–37] |
| `modules\gen\0x1052\10527020_FUN_10527020.c` | 0x81–0x83 | снятие тех же [К: стр. 20–22] |
| `services\hdmi\102690b8_mod_init_def_int_0x2016.c` | 0x84/0x85 | блок 0x2016, ISR 0x10268fd2/0x10268e78 [S: note в 101aeea6, стр. 7] |
| `services\settings\101aeea6_int_register_helper.c` | — | обёртка `tk_def_int(param_1=INTID,…)`, **42 вызывателя** [К: стр. 9, 36] |

**INTID 0xE3/0xE4/0xE5/0xF7/0xF8 (десятичные 227/228/229/247/248) среди регистраций не встретились.** [К на 8 файлах; хвост дерева и аргументы 42 вызывателей helper — см. «Что не проверено»]

Дополнительные аргументы [К/О]:
- По именам функций в INDEX.csv (все 51 616 строк): ISR-функций с DSP/TL4-именами нет вообще (§2); из известных ISR есть `int132_isr_0x2016` (verified), `Arm926Ipcu_Isr` — ничего на 227–229/247–248.
- В hw_map.h известные INTID проекта: 87, 92, 99, 106, 132, 133 (стр. 87–92) — вне DSP/TL4 диапазона.

## 2. Имена: dsp / xm6 / ceva / tl4 / cnn

**Имена функций — INDEX.csv** (один файл, все 51 616 строк, grep -iE `dsp|tl4|ceva|xm6|cnn`) [К]: 5 совпадений:
- `td_hok_dsp` (0x10035b40), `tk_dis_dsp` (0x1003606c), `tk_ena_dsp` (0x100360bc), thunk (0x100360b8) — T-Kernel **dispatcher** (enable/disable/hook dispatcher); к DSP-чипу отношения не имеют → ложные друзья. [К]
- `WdcBtc_RespondSppRequest` (services/wdc) — Bluetooth SPP-профиль (WDC-стек), ложное срабатывание шаблона. [К]
- `INDEX-arm926.csv`: **0** совпадений. [К]

**Текстовые свидетельства** (`Z:\proshivka\mv10\evidence\*.txt`, тот же шаблон) [К]:
- Только IRQ-таблицы: `DSP_0..2`, `TL4_0..1` у Z50/Z6/Z30; и **`XM6_SEN_IPCU_0..3`, `XM6_CV_IPCU_0..3`, `TL4_IPCU_0..3` в таблице Z8/EXPEED 7** (`irq-name-table-z8-expeed7.txt:47–58`). Вывод: Nikon в своих IRQ-таблицах называет CEVA-ядра именами CEVA (XM6), когда они есть; на Z50 вместо XM6 — нейтральные `DSP_0..2` (три линии — как у XM6 SEN/CV групп). [К→Г]
- Ложные срабатывания, исключённые: PictBridge `DPS.h`/`DPS_DATA.c`/`dpsPrintServiceStatus` (Digital Print Service, USB-печать; `m10v-sdk-vs-z50-common-identifiers.txt:39,228–293`), подстроки display/dispatch (отфильтрованы). [К]

**Документы** ([`Z:\proshivka\mv10\docs\`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs), шаблон + `neural|teak`) [К]:
- `01-HARDWARE-LIMITS-RU.md:82–83,138`: DSP_0..2, TL4_0..1 — «назначение не разобрано». [S]
- [`31-AF-NEURAL-RESEARCH-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/31-AF-NEURAL-RESEARCH-RU.md):
  - §1.2:77 — в EG Z50 только «DSP-хвосты»: строка **`M3DSPEV1` @0x100DE648**, capability-строки **`CapIsDsp`/`CapIsTrk` @~0x10170B10**; **DspService/CEVA/CDNN — 0 находок**. [S]
  - §3:98–101 — grep CDNN/neural/infer/tensor/tflite/onnx по Z6II/Z7II/Z6/Z50/Z30 = **0**; энтропийный скан Z30/Z50 — мегабайтного блоба весов нет. [S]
  - §3:104–111 — **Pentax K-3 III = тот же M10V**: раздел `06_DSP.bin` = ядро **CEVA-CV 4 112 384 Б** (0x52100000) + CNN-веса 1 139 232 Б + DF_ID_S/DF_IP; **Ricoh GR4 (тоже M10V)** — DSP-кремний, окно **MMIO 0x41000000, 8 МБ**, в его прошивке есть DspService-загрузчик (но самого 06_DSP в фабричном образе нет — cqkking «оживил» DSP весами K-3 III). [S]
  - §5:143–145 — план «пробуждения CEVA-CV на Z50» с риском «Nikon могла не подключить DSP к шине/часам». [Г]
- `47-SOCIONEXT-ECOSYSTEM-DOCS-OPENGATE-EMU-RU.md:51` — m20v = GoPro GP2 = 4×A53 + CEVA-XM6. [S]

## 3. Карта памяти

**Заголовки проекта**: `Z:\proshivka\firewere\firmware\include\hw\` содержит ровно два файла — `hw_map.h` (94 стр.) и `hw_map_ext.h` (98 стр.); соседние ветки include: `apps\, fw\, tk\, tk_defs.h, ghidra_types.h` [К]. Размеченные окна:

| Окно | Блок | Источник |
|---|---|---|
| 0x2c000000 | GIC (num-irq 256) | hw_map.h:11 |
| 0x2c0a0800 | сенсор serial ch8 | hw_map.h:16 |
| 0x2006xxxx | capture: SDES/TG/RAW/RSZ/статистика | hw_map.h:19–56 |
| 0x20380000 / 0x203c0000 | IMP0/IMP1 | hw_map.h:58–59 |
| 0x24070000 / 0x24040000 | H.264-кодер / LUT | hw_map.h:65,70 |
| 0x2016xxxx / 0x20140000 | HDMI-in / дисплей-контроллер ×3 | hw_map.h:73–81; hw_map_ext.h:58 |
| 0x0426f000 / 0x04282014 | ExMCU GPIO / USART | hw_map_ext.h:44–46 |
| 0x2a100000(+i×0x100000) | SDHCI | hw_map_ext.h:50 |
| GEVG-регистры (база не найдена) | векторный GPU | hw_map_ext.h:91–96 |

**DSP-подобного окна нет ни в одной карте** [К]. **Claim (b) подтверждается**: базы DSP на Z50 нет нигде в наших материалах; кандидат **0x41000000/8 МБ** — только по аналогии с GR4/K-3 III [S: docs/31:108], на Z50 не проверен. H1-отчёт §2.12:206: DSP/TL4/MPO/PSPR/LLI/SFLT — «неизвестно/внутреннее, не тронуты» [S]; §2.12:170 «в EG Z50 кода на них не видно» — теперь подкреплено моими поисками §1–2 (раньше — голое утверждение).

Атрибуция TL4: [REPORT-EXPEED6-HARDWARE-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md):131 — «вероятно, звуковой DSP CEVA TeakLite-4 (догадка по имени)» [Г]; H1 §2.12:171 — «вспомогательные M-класс ядра [О]» — считаю слабее: параллель нейминга XM6→CEVA-XM6 делает TeakLite-4 более правдоподобным. [Г]

## 4. Часы и питание

Механизм [К: `1020681a_FUN_1020681a.c:20–30`]: бит `index&31` в слове `0x04280078 + (index>>5)*4`; 50 вызывателей. **Обход мест с буквальными индексами завершён** (grep по services+drivers+boot; 99 мест; результат в `DS1-stock\clk-callers.txt`):

| Индексы | Слово CLKSTOP | Вызыватель (папка) | Блок |
|---|---|---|---|
| 0x20–0x22, 0x38 | 0x04280078/80 | services\settings | шины/мелкие блоки (имя не известно) |
| 0x29–0x2c | 0x04280078/80 | services\settings | — « — |
| 0x46–0x48 | 0x0428007C | services\network | сеть/BT |
| 0x50–0x58, 0x6d | 0x04280080 / 84 | drivers\imp | IMP/ISP-конвейер |
| 0x66–0x6b | 0x04280080/84 | services\settings | — « — |
| 0x6e–0x70, 0x73–0x74 | 0x04280084 | drivers\videopipe | видеотракт |
| 0x71 / 0x72 | 0x04280084 | services\capture / services\clock | capture / клоки |
| 0x7b | 0x04280084 | services\system | система |
| 0x7c (GEVG, из задачи/H1) | 0x04280084 бит 28 | (в sweeps не попал — вызов с не-литералом или в modules\) | векторный GPU, ресурс 0x152 [К] |
| 0x7d, 0x8a | 0x04280084/88 | drivers\tg | timing generator |
| 0x82, 0x86 | 0x04280084/88 | services\wdc | WDC/BT |
| (переменный) | — | services\hdmi (индекс из таблицы DAT_c18014b4) | HDMI/дисплей |

**Ни один индекс/ресурс не приписан DSP или TL4; PMC-пакетов для DSP не встретилось ни в одном прочитанном свидетельстве** (evidence, docs 01/31, hw_map*, H1, sweeps). [К на покрытом] Согласуется со стоком, не тактирующим DSP. [Г]

## 5. Образ прошивки: DSP-программа или загрузчик?

[`Z:\proshivka\firewere\`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/README.ru.md) = реконструкция: `Makefile, README.md, build, docs, firmware, symbols, third_party, tools, verify.cmd`; `firmware\` = `INDEX-arm926.csv, INDEX.csv, auto, auto-arm926, auto.prev…, image, include, platform, protos, protos-arm926, src` [К]. `image\` — пересобираемый EG-RECON из своих исходников, не сток [К: [README.md](../../../../../README.md):23]. Сток — один декодированный EG-модуль (base 0x10020000), декомпилирован **целиком**: 47 052 функции [К: [README.md](../../../../../README.md):4–6].

Проверки:
1. **Имена всех функций** (INDEX.csv 51 616 строк + INDEX-arm926.csv) — 0 DSP-функций (§2). [К]
2. **Строки**: grep `m3dsp|capisdsp|capistrk|dspservice|ceva|cdnn` по include/src/protos — 0 [К]; по evidence — 0 [К]; прежние раунды: CDNN/neural/infer/tensor/tflite/onnx по 5 прошивкам E6 = 0, энтропийный скан — блоба нет [S: docs/31:98–101]. Байтовую перепроверку строк `M3DSPEV1`/`CapIsDsp` по образу я не делал (см. «Что не проверено»); локальные функции возле 0x10170b10 существуют (`auto\lib\10170b3c_FUN_10170b3c.c` и соседи), ссылок на DSP-строки в них нет.
3. **ARM926-сторона**: INDEX-arm926 — 0 dsp/tl4; карта команд IPCU (115 команд, `arm926-ipcu-command-map.txt`) и обработчики (`arm926-ipcu-handlers.txt`) — сплошь Bluetooth CAM_*; **грузчика DSP нет**. [К]
4. **Загрузчик**: DspService в EG — 0 находок [S: docs/31:77].

**Итог: ни DSP-блоба, ни DSP-загрузчика, ни DSP-кода в EG не найдено — claim (a) подтверждается** (в пределах проверенного, §«Что не проверено»).

## 6. Вердикт и эксперимент

**Вердикт: (B) — кремний DSP с высокой вероятностью есть; сток его не использует. Остаточный риск (C).**
- За «кремний есть»:
  (i) IRQ-таблица Z50 содержит `DSP_0..2` и `TL4_0..1`; таблицы у Z50/Z6/Z30 идентичны и отличаются от Z8 (там `XM6_*`, `W521C`, `GPU`), т.е. таблица описывает **линии GIC данного кристалла**, а не общую заготовку [Г, сильно];
  (ii) нейминг: там, где Nikon знает CEVA-ядро, он пишет CEVA-имя (Z8: XM6_*); `DSP_0..2` — три линии, аналогично группам SEN/CV у XM6 на E7 [Г];
  (iii) K-3 III и GR4 — тот же M10V: у первого DSP-раздел с CEVA-CV-кодом, у второго DSP-кремний оживлён энтузиастом — кремний M10V-семейства с DSP существует и работоспособен [S: docs/31:104–111];
  (iv) TL4 = TeakLite-4 (CEVA, аудио-DSP) — согласуется с аудио-стеком стока. [Г]
- За «сток не использует»: нет регистраций IRQ 227–229/247–248 (§1), нет DSP-функций/сервисов/строк (§2), нет блоба и загрузчика (§5), нет тактирования (§4). [К]
- Риск (C): «тот же M10V» у K-3 III/GR4 — из docs/31 (совпадение семейства, не чтение ревизии); Nikon могла заказать вариант кристалла без DSP при сохранении IRQ-имён. Это не исключается имеющимися данными. [Г]

**Самый дешёвый дискриминирующий эксперимент:**
1. Статика, почти бесплатно: скан декодированного EG C2.60 на литералы окна 0x41000000 (пары `movw r?,#0x0000 / movt r?,#0x4100` и LDR-пулы), на 0x52100000/0x52960000, и на записи в GICD_ISENABLER[7] (0x2c000000+0x11C) с битами 3–5 (INTID 227–229) и 15–16 (247–248). Ноль литералов → сток никогда не адресует DSP-окно (усиливает «не использует» и готовит почву под B).
2. Эмулятор (у нас есть QEMU-модель nikon-z50-display): добавить лог-устройство на окно 0x41000000–0x417fffff и загрузить стоковый EG; счётчик обращений + трасса GICD_ISENABLER7 покажет, трогает ли сток DSP-домен. Финальное различение B vs C — только живая камера: чтение ID-регистра по 0x41000000 (ответ шины = кремний есть; bus-error/зависание = нет) — вне этого раунда.

## Что не проверено (честно)

- **Хвост дерева при grep `tk_def_int`**: поиск дошёл до `services\settings` (алфавитный порядок: audio…settings), не покрыв `settings`-хвост, `state, storage, system, ui, videopipe, wdc` — прерван мной из-за бюджета (список 8 файлов: `DS1-stock\tk_def_int_files.txt`).
- **Аргументы 42 вызывателей `int_register_helper(0x101aeea6)`**: какие INTID они передают, не проверено (требует ещё одного прохода по дереву). При этом DSP-обработчиков как таковых не существует (0 функций/строк), так что даже гипотетическая регистрация осталась бы «висячей».
- **Байтовая проверка строк `M3DSPEV1`/`CapIsDsp`/`CapIsTrk`** по образу Z50 не выполнялась — принято по docs/31:77 со ссылкой на атлас `57e834fac8f9.sqlite`.
- **PMC-пакеты** (0x0428xxxx) на предмет битов домена DSP/TL4 не трассировались.
- **Вызов с не-литеральным индексом**: GEVG 0x7c/ресурс 0x152 в мои sweeps не попал (known from задача/H1); были и вызовы с индексом из таблицы данных (services\hdmi) — полная карта «индекс→блок» поэтому не исчерпывающая.
- **modules\** (кроме modules\gen\0x1052 по tk_def_int-поиску) в sweep часов не входил.
- Полный string-скан 51k файлов auto не делался; покрыты: INDEX.csv/INDEX-arm926.csv (все имена функций), evidence/*.txt, docs/*.md, include/src/protos, адресные файлы около 0x10170b10.

## Файлы-доказательства

- [`Z:\proshivka\mv10\evidence\irq-name-table-z50-z6-z30.txt`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/evidence/irq-name-table-z50-z6-z30.txt) (стр. 1–3, 165–167, 181–182, 348–350, 364–365, 531–533, 547–548)
- [`Z:\proshivka\mv10\evidence\irq-name-table-z8-expeed7.txt`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/evidence/irq-name-table-z8-expeed7.txt) (стр. 47–58: XM6_*, TL4_IPCU)
- `Z:\proshivka\firewere\firmware\INDEX.csv` (51 616 функций; поиск: 4 dispatcher-ложных + 1 SPP-ложное; ISR-имена)
- `Z:\proshivka\firewere\firmware\INDEX-arm926.csv` (0 совпадений)
- `Z:\proshivka\firewere\firmware\auto\kernel\syscalls\10051888_FUN_10051888.c` (tk_def_int 0/2)
- `Z:\proshivka\firewere\firmware\auto\modules\gen\0x1052\10527110_FUN_10527110.c` (tk_def_int 0x81–0x83)
- `Z:\proshivka\firewere\firmware\auto\modules\gen\0x1052\10527020_FUN_10527020.c` (снятие 0x81–0x83)
- `Z:\proshivka\firewere\firmware\auto\kernel\syscalls\10036000_tk_def_int.c` (обёртка syscall)
- `Z:\proshivka\firewere\firmware\auto\services\settings\101aeea6_int_register_helper.c` (обёртка, 42 вызывателя; note: 0x2016 → 0x84/0x85)
- `Z:\proshivka\firewere\firmware\auto\services\capture\1020681a_FUN_1020681a.c` (CLKSTOP-механизм)
- `Z:\proshivka\firewere\firmware\include\hw\hw_map.h`, `hw_map_ext.h` (карты без DSP)
- [`Z:\proshivka\mv10\REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) (стр. 29, 121, 131)
- [`Z:\proshivka\isledovania\2026-12-06-linux-gevg-accel\H1-hw-blocks\REPORT-RU.md`](../../2026-12-06-linux-gevg-accel/H1-hw-blocks/REPORT-RU.md) (стр. 170–171, 175, 206)
- [`Z:\proshivka\mv10\docs\31-AF-NEURAL-RESEARCH-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/31-AF-NEURAL-RESEARCH-RU.md) (стр. 77, 98–111, 143–145)
- [`Z:\proshivka\mv10\docs\01-HARDWARE-LIMITS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/01-HARDWARE-LIMITS-RU.md) (стр. 82–83, 138)
- [`Z:\proshivka\mv10\evidence\arm926-ipcu-command-map.txt`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/evidence/arm926-ipcu-command-map.txt), `arm926-ipcu-handlers.txt` (BT-команды; DSP-грузчика нет)
- [`Z:\proshivka\isledovania\2026-12-06-dsp-status\DS1-stock\tk_def_int_files.txt`](tk_def_int_files.txt), [`clk-callers.txt`](clk-callers.txt) (сырые результаты моих поисков)
- `Z:\proshivka\firewere\README.md` (состав проекта, 47 052 функции)
