# TKERNEL-Z50-SVC-MAP — истинная карта системных вызовов ядра Z50 (C2.60)

Дата: 2026-11-10. Источник: прямой скан стокового образа
`emulator/firmware/extracted/z50-eg-stock.bin` (все ARM-инструкции `svc #N`, код из
литерала `ldr ip,[pc,#..]`) + официальные заголовки `third_party/tkernel_2/include`.
Генератор таблиц: `tools/tk_svc_map.py` (перезапускаемый, ничего не правит в дереве).

Классы доказательств: **[Б]** байты образа · **[К]** проверено на камере ·
**[S]** статика декомпилята · **[Г]** гипотеза.

---

## 1. Главный вывод: нумерация ядра Z50 ≠ нумерации T-Kernel 2.0

До этого документа обёртки `svc #6` в дереве именовались по правилу
«`fn` из кода = номер из `tkfncd.h`». Это верно только для `fn ≤ 0x0d`.
Для всего остального верно **правило −6**:

```
fn(Z50) = fn(T-Kernel 2.0) − 6      для fn(Z50) ≥ 0x1b
fn(Z50) = fn(T-Kernel 2.0)          для fn(Z50) ≤ 0x0d
```

То есть в таблице ядра Nikon между номерами 0x0e и 0x1a **вырезано шесть
системных вызовов**, а всё, что выше, съехало на шесть позиций вниз.
Из 62 обёрток `svc #6` в дереве **46 носят чужое имя** (отмечены ✏ в таблице 1).

### Четыре независимых доказательства

1. **argc [Б].** Байт `argc` в коде (`0x80NNAA00`) у 50 из 50 «сдвинутых» обёрток
   совпадает с официальным числом аргументов функции `fn+6` и у 20 из них **не
   совпадает** с функцией `fn` (пример: `0x80300500` — пять аргументов; в
   официальной таблице fn 0x30 = `tk_unl_mtx` с одним, а fn 0x36 = `tk_wai_flg`
   с пятью).
2. **Алфавит линковки [Б].** Обёртки лежат в образе в алфавитном порядке своих
   настоящих имён (так их кладёт `libsvc`): `chg_pri, chg_slt, clr_flg, cre_alm,
   cre_cyc, cre_flg, cre_mbx, cre_mpf, cre_mpl, cre_mtx, cre_sem, cre_tsk, def_int,
   del_cyc, del_tsk, dis_dsp, dly_tsk, ena_dsp, ext_tsk, …, unl_mtx, wai_flg,
   wai_sem, wup_tsk`. Со старыми именами порядок рассыпается; с правилом −6 он
   идеален на всех трёх группах (0x10035e48…, 0x100521f4…, и td_* — см. табл. 2).
3. **Клей-функции [S].** `0x10173180` (клей `nk_evf_set`) зовёт `0x10036338`
   (`0x802e0200` → set_flg по правилу −6); `0x101731ca` (клей `nk_evf_twait_or`)
   передаёт `0x10036504` пять аргументов (`0x80300500` → wai_flg); `0x10173186` зовёт
   `0x10035e98` с **инвертированной** маской `~ptn` — это сигнатура
   `tk_clr_flg(flgid, clrptn)` (`0x802f0200` → clr_flg).
4. **Камера [К].** Сессия S27: задержка задачи работает через `0x10036094`
   (код `0x80520100`). По официальной таблице 0x52 = `tk_get_mpf` (3 аргумента),
   по правилу −6 = 0x58 `tk_dly_tsk` (1 аргумент) — что и наблюдалось.
   Заодно объясняется «горячий» `0x10036000` (`0x80430200`, 40 761 вызов за бут из
   `int_register_helper`): это **`tk_def_int`**, а не `tk_del_por`.

### Какие шесть вызовов вырезаны [Г]

В зоне 0x0e–0x1a в образе есть только одна обёртка: `0x100362c0`, код
`0x80170200` (2 аргумента), по алфавиту стоит между `ref_sys` и `rel_mpf`.

- **Гипотеза A (предпочтительная):** вырезан блок исключений задач — шесть
  подряд идущих вызовов 0x18–0x1d (`tk_def_tex, tk_ena_tex, tk_dis_tex,
  tk_ras_tex, tk_end_tex, tk_ref_tex`). Тогда `0x100362c0` = **`tk_ref_tsk`**
  (имя в дереве верное). Косвенно за A: в образе нет ни одного `svc #10`
  (`SWI_RETTEX`, возврат из обработчика исключения задачи), хотя `svc #4/6/7/9`
  есть.
- **Гипотеза B:** вырезаны `tk_get_tsp/set_tsp/get_rid/set_rid/get_cpr/set_cpr`
  (нет MMU-пространств задач и сопроцессорных регистров). Тогда `0x100362c0` =
  `tk_ref_tex`.

**Решено 2026-11-10 в пользу A [S, дизассемблер]:** у всех четырёх вызовов
`0x100362c0` буфер рассчитан на `T_RTSK`, а не на `T_RTEX` (8 Б). `0x101b9032/42/74` передают
стек кадра `sub sp,#0x34`; `0x101d967a` передаёт `0xc1d44890`, а сразу после него
`td_ref_dsname(…, 0, 0xc1d44890+0x30)` кладёт имя задачи **за** 0x30-байтной
записью (`T_RTSK` T-Kernel 2.0 = 12 слов = 0x30). Значит `0x100362c0` =
**`tk_ref_tsk`**, а вырезан блок исключений задач `0x18–0x1d` (в образе нет и
`svc #10` RETTEX).

### Происхождение ядра — SMP T-Kernel [доказано спецификацией]

Сверка с официальной спецификацией **SMP T-Kernel 1.00.01** (TEF021-S002, лежит в
`third_party/tron_forum/pdf/up_2015_03_TEF021-S002-01.00.01_ja.pdf`, текст —
`third_party/tron_forum/txt/…S002….txt`, стр. ~50):

| наблюдение в Z50 | SMP T-Kernel (TEF021-S002) | T-Kernel 2.0 |
|---|---|---|
| `T_CTSK`: после `resid` (+0x24) два слова, имя на +0x30 | `… resid; ID domid; UW assprc; UB oname[8]` → +0x28 / +0x2c / +0x30 ✔ | `UB dsname[8]` на +0x28 ✘ |
| `tskatr |= 0x20000` и слово +0x2c = 1 или 2 (хелпер `0x10172c6a`) | `TA_ASSPRC = 0x00020000`, `assprc` = маска процессоров `TP_PRC1|TP_PRC2` ✔ | нет ✘ |
| атрибут `0x40` + уникальное имя | `TA_ONAME = 0x40` «имя объекта, повтор → ошибка» ✔ | `TA_DSNAME = 0x40` (только для отладчика, повторы разрешены) |
| ошибка `0xffbb0000` при повторном создании (S26) | **`E_ONAME = ERCD(-69,0)` = `0xffbb0000`** ✔ | кода −69 нет ✘ |
| функции `_u` (мкс), `td_*_u` | нет | есть |

Дополнительно в SMP T-Kernel определены `E_DOMAIN −68 (0xffbc0000)`,
`E_DACV −70 (0xffba0000, нарушение защиты доступа)`, `E_IPC −71`, `E_IPCA −72`,
`E_IPCS −73` (ошибки межпроцессорного обмена) — встретив эти коды в дампах,
читать их так. Там же: `tk_cre_dom/tk_del_dom/tk_ref_dom` (домены),
`tk_fnd_xxx` (поиск ID объекта по имени `oname`), `tk_get_prc` (номер ядра CPU).

**Итог:** ядро Z50 — **SMP T-Kernel**, дополненное API T-Kernel 2.0 (`_u`),
т. е. линия «MP T-Kernel / T-Kernel 2.0 SMP» коммерческого поставщика (вероятно
eSOL eT-Kernel Multi-Core Edition — [Г]). Спецификация SMP T-Kernel прямо говорит,
что **числовые коды функций — «実装定義» (определяются реализацией)** (§3.2.5), поэтому
сдвиг на 6 — выбор поставщика, а не ошибка. Семантику каждого вызова брать из
SMP-спеки (она полнее 2.0 в части имён/доменов/процессоров), структуры
`T_Cxxx` — с полями `domid/assprc/oname[8]` (см. [TKERNEL2-MANUAL-RU.md](TKERNEL2-MANUAL-RU.md) §3.3).

Шесть вырезанных номеров спецификацией не объясняются (в SMP T-Kernel оба
кандидатных блока — исключения задач и `get/set_tsp/rid/cpr` — присутствуют);
по вызывающим (см. выше) вырезаны исключения задач — гипотеза A.

Доменные/поисковые вызовы SMP (`tk_cre_dom`, `tk_fnd_*`, `tk_get_prc`) в EG
**обёрток не имеют** — либо их нет в сборке, либо они вызываются только из
ядра. Если понадобится найти задачу по имени — это кандидат на поиск в
ядерной части (0x1003xxxx–0x1005xxxx) по коду `svc #6` с `fn ≥ 0x85`.
---

## 2. Что ещё нашлось в образе

| находка | адреса | значение для отладки |
|---|---|---|
| **35 обёрток T-Kernel/DS** (`svc #9`) | `0x10035af8`–`0x10035e30` | В сборке есть `td_lst_*`, `td_ref_*`, `td_*_que`, `td_get_reg`, `td_inf_tsk`, `td_ref_dsname` и — главное — **`td_hok_svc` (0x10035b74), `td_hok_dsp` (0x10035b40), `td_hok_int` (0x10035b5c)**. Это закрывает вопрос CAM-SVC из CAMERA-PLAYBOOK («есть ли td_hok_svc в сборке»): обёртка есть. Реализована ли сторона ядра — проверять вызовом (вернёт `E_RSFN`/`E_NOSPT`, если нет). |
| **T-Monitor** (`svc #4`) | `0x10052180`–`0x100521bc` | `tm_monitor 0x10052180` (0), `tm_putchar 0x10052194` (2), `tm_putstring 0x100521a8` (4), `tm_exit 0x100521bc` (9) — шаг обёрток 0x14. `FUN_100521a8`, который декомпилятор «видит» внутри `tk_cre_tsk`, — это `tm_putstring` из аварийной ветки ядра (склейка функций Ghidra); пара «putstring → exit» — останов по фатальной ошибке (`FUN_10038a14`). Куда уходит вывод на Z50 — не проверено. |
| **console_out** (расш. SVC, CONSIO) | `0x100521d0`, код `0x00210301` | Совпал с официальным `CONSIO_CONSOLE_OUT_FN` — консольная подсистема T-Kernel на месте. Единственный вызов — задача консоли ядра `0x1003a910` (см. ниже). |
| **Консоль ядра** (ARM, до 2026-11-10 вне дерева) | `0x1003a80c` запись, `0x1003a910` задача, `0x1003a9a4` запуск, `0x1003aa70` останов | Запуск: `tk_cre_mbf{exinf, mbfatr 0x80, bufsz 0x1800, maxmsz 0x100}`, `tk_cre_tsk{TA_HLNG, pri 6, stksz 0x200}`, `tk_sta_tsk(id, 1)`. Запись: `tk_snd_mbf(mbf, buf, n, 0)`, если задача жива, иначе посимвольно `tm_putchar`; ожидание опустошения — `tk_dly_tsk(100)` + `tk_ref_mbf` (до 50 раз). Задача: `tk_rcv_mbf(mbf, buf, TMO_FEVR)` → `console_out(port, buf, n+1)`, при ошибке — `tm_putchar`; выход `tk_exd_tsk`. Останов — `tk_del_mbf`. [S] |
| **_GetKernelCommonArea** (расш. SVC, SYSTEM) | `0x10052efc`, код `0x10000109` | Совпал с официальным. Возвращает `CommArea*` — общую область ядра. |
| **Кэш** (расш. SVC, SEG_SVC=17) | `0x10035aac` (`0x010a0411`), `0x10035ad4` (`0x010b0211`, из Thumb через `0x10035ad0`) | **Используются** [S]: `seg_svc_010a(addr, len, mode, 2)` — 3 вызова в модуле 0x1052 (mode 2 перед чтением DMA-буфера, 1 перед отдачей = `CC_INVALIDATE`/`CC_FLUSH`); `seg_svc_010b(3, 2)` — весь кэш, из `lib/cache 0x101db008/044`, если диапазон > 0x45000. Официальные 0x010a/0x010b (`FlushMemCache`/`SetCacheMode`, argc 3) не совпадают по числу аргументов. |
| `tk_ret_int` (`svc #7`) | `0x10038db8`, `0x10039638`, `0x10052808` | Выходы из обработчиков прерываний, написанных на ассемблере (`TA_ASM`). |
| нет `svc #8`, `#10`, `#11` в EG | — | Диспетчер (`SWI_DISPATCH`) вызывается только из ядра; исключений задач и «процессов» нет. |

Всего в образе 108 ARM-сайтов `svc`, все — в области ядра `0x10035a00–0x10053000`
(два выброса `0x11ab8af4`, `0x11af02d4` лежат в библиотечном блоке 0x11ab–0x11bf и
не разобраны). Thumb-`svc` не искались.

---

## 3. Последствия для дерева (что переименовать) — ВЫПОЛНЕНО 2026-11-10

1. ✔ `symbols/verified.json`, `symbols/symbols.json`: все имена слоя ядра заново
   выставлены `tools/name_tkernel_svcs.py` (переписан: скан образа + правило −6 +
   доказанные исключения; карта `symbols/tkernel/z50-svc.json`). Переименовано 53,
   добавлено 67 (обёртки td_*/tm_*/расш. SVC, клей, переходники).
2. ✔ Сигнатуры: `tools/gen_type_seed.py` берёт прототипы `tk_*` (syscall.h),
   `td_*` (dbgspt.h), `tm_*` (tmonitor.h), `tk_get_cfn` (sysmgr.h) и сигнатуры клея —
   109 сигнатур; ARM-входы всех 100 обёрток добавлены в `build/arm_entries.txt`
   (раньше Гидра не создавала `tk_set_flg 0x10036338`, `td_hok_int`, `console_out`,
   `_GetKernelCommonArea`, `seg_svc_010b`). Ре-экспорт Гидры run3d → дерево
   переимпортировано (см. RECONSTRUCTION-STATUS 2026-11-10).
3. ✔ [`docs/MESSAGES.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/messages.md): `tools/repair_callgraph.py` берёт отправителей/получателей
   из карты (`tk_set_flg/sig_sem/wup_tsk/snd_mbx/snd_mbf, nk_evf_set` против
   `tk_wai_flg/wai_sem/slp_tsk/rcv_mbx/rcv_mbf, nk_evf_*wait*`); раньше там были
   `0x10035fb8` (= `tk_cre_sem`), `0x10036230` (= `tk_ref_mbx`) и буферы сообщений
   `0x10052260/84` (= `tk_rcv_mbf/tk_ref_mbf`). IRQ-регистрации — `tk_def_int
   0x10036000` (было `0x10036278` = `tk_ref_mpl`).
4. `include/tk/tkernel.h`, `include/fw/app_api.h`: адреса `tk_cre_tsk
   0x10035fdc`, `tk_sta_tsk 0x10036444`, `tk_dly_tsk 0x10036094`, `tk_ext_tsk
   0x100360e4`, `tk_exd_tsk 0x1005223c` и клеи `0x10173180/0x101731ca` — **верны**
   (эти и были проверены на камере). `tk_chg_slt 0x10035e70` — верно. Клей
   переименован в `nk_evf_*` (§6), прототипы в tkernel.h исправлены.
5. EG-RECON v2 (ядро, собранное из официальных исходников) использует
   официальную нумерацию и свои обёртки — оно самосогласовано и этим не задето.
   Но **стоковые** функции, вызванные под ядром v2, попадут не в те вызовы:
   для смешанных прогонов таблицу `_svctbl` порта z50a15 нужно переставить по
   правилу −6.

Быстрая шпаргалка «правильных» адресов для своих задач/патчей:

| нужно | адрес обёртки | код |
|---|---|---|
| создать/запустить/удалить задачу | `tk_cre_tsk 0x10035fdc` · `tk_sta_tsk 0x10036444` · `tk_del_tsk 0x10036048` | 0x80010100 · 0x80030200 · 0x80020100 |
| выйти из задачи | `tk_ext_tsk 0x100360e4` · `tk_exd_tsk 0x1005223c` · `tk_ter_tsk 0x100364b8` | 0x80040000 · 0x80050000 · 0x80060100 |
| ждать/спать/будить | `tk_dly_tsk 0x10036094` · `tk_slp_tsk 0x100363a8` · `tk_wup_tsk 0x10036550` | 0x80520100 · 0x801b0100 · 0x801c0100 |
| флаги событий | `tk_cre_flg 0x10035f04` · `tk_set_flg 0x10036338` · `tk_clr_flg 0x10035e98` · `tk_wai_flg 0x10036504` · `tk_del_flg 0x10052f20` | 0x802c0100 · 0x802e0200 · 0x802f0200 · 0x80300500 · 0x802d0100 |
| семафоры | `tk_cre_sem 0x10035fb8` · `tk_sig_sem 0x10036384` · `tk_wai_sem 0x1003652c` · `tk_del_sem 0x10052b68` | 0x80220100 · 0x80240200 · 0x80250300 · 0x80230100 |
| мьютексы | `tk_cre_mtx 0x10035f94` · `tk_loc_mtx 0x100361e8` · `tk_unl_mtx 0x100364e0` | 0x80270100 · 0x80290200 · 0x802a0100 |
| почтовые ящики | `tk_cre_mbx 0x10035f28` · `tk_snd_mbx 0x100363d0` · `tk_rcv_mbx 0x1003620c` · `tk_ref_mbx 0x10036230` | 0x80320100 · 0x80340200 · 0x80350300 · 0x80360200 |
| буферы сообщений | `tk_cre_mbf 0x100521f4` · `tk_snd_mbf 0x100522a8` · `tk_rcv_mbf 0x10052260` · `tk_ref_mbf 0x10052284` · `tk_del_mbf 0x10052218` | 0x80370100 · 0x80390400 · 0x803a0300 · 0x803b0200 · 0x80380100 |
| пулы памяти | `tk_cre_mpl 0x10035f70` · `tk_get_mpl 0x10036150` · `tk_rel_mpl 0x10036310` · `tk_cre_mpf 0x10035f4c` · `tk_get_mpf 0x1003612c` · `tk_rel_mpf 0x100362e8` | 0x80450100 · 0x80470400 · 0x80480200 · 0x804a0100 · 0x804c0300 · 0x804d0200 |
| время | `tk_get_tim 0x100361c0` · `tk_set_tim 0x1003635c` · `tk_get_otm 0x10036174` | 0x80500100 · 0x804f0100 · 0x80510100 |
| циклические/будильники | `tk_cre_cyc 0x10035ee0` · `tk_sta_cyc 0x1003641c` · `tk_stp_cyc 0x10036494` · `tk_del_cyc 0x10036024` · `tk_cre_alm 0x10035ebc` · `tk_sta_alm 0x100363f4` · `tk_stp_alm 0x1003646c` | 0x80530100 · 0x80550100 · 0x80560100 · 0x80540100 · 0x80580100 · 0x805a0200 · 0x805b0100 |
| прерывания | `tk_def_int 0x10036000` | 0x80430200 |
| диспетчеризация | `tk_dis_dsp 0x1003606c` · `tk_ena_dsp 0x100360bc` · `tk_chg_pri 0x10035e48` · `tk_get_tid 0x1003619c` · `tk_ref_sys 0x1003629c` | 0x80070000 · 0x80080000 · 0x80090200 · 0x800d0000 · 0x805e0100 |
| отладка (DS) | `td_lst_tsk 0x10035c94` · `td_ref_tsk 0x10035e18` · `td_get_reg 0x10035b28` · `td_ref_dsname 0x10035d40` · `td_hok_svc 0x10035b74` | svc #9 |

Вызов из своего ARM-кода — через эти обёртки обычным `blx` (AAPCS, r0–r3 +
стек). Обёртки — ARM-код (не Thumb). Напрямую: `ip = код`, для 5+ аргументов
`r4 = адрес пятого аргумента`, `svc #6` — см. [TKERNEL2-MANUAL-RU.md](TKERNEL2-MANUAL-RU.md) §4.

---

## 4. Полные таблицы (сгенерированы из образа)

### Таблица 1. `svc #6` — T-Kernel/OS и расширенные SVC

| обёртка | код в `ip` | fn·argc | имя в дереве (до 2026-11-10) | **истинная функция** | офиц. прототип T-Kernel 2.0 | статус |
|---|---|---|---|---|---|---|
| `0x10035aac` | `0x010a0411` | ext | tk_svc_0x10a0411 | **seg_svc_010a** ✏ | `INT seg_svc_010a(void *addr, INT len, UINT mode, INT 2)` | SEG_SVC(17) fn 0x010a; кэш по диапазону, 3 вызова |
| `0x10035ad4` | `0x010b0211` | ext | — | **seg_svc_010b** ✏ | `INT seg_svc_010b(UINT mode, INT 2)` | SEG_SVC(17) fn 0x010b; весь кэш, 2 вызова через `0x10035ad0` |
| `0x10035e48` | `0x80090200` | 0x09·2 | tk_chg_pri | **tk_chg_pri** | `ER tk_chg_pri( ID tskid, PRI tskpri )` | совпадает с офиц. нумерацией |
| `0x10035e70` | `0x800a0200` | 0x0a·2 | tk_chg_slt | **tk_chg_slt** | `ER tk_chg_slt( ID tskid, RELTIM slicetime )` | совпадает с офиц. нумерацией |
| `0x10035e98` | `0x802f0200` | 0x2f·2 | tk_loc_mtx | **tk_clr_flg** ✏ | `ER tk_clr_flg( ID flgid, UINT clrptn )` | правило −6 |
| `0x10035ebc` | `0x80580100` | 0x58·1 | tk_dly_tsk | **tk_cre_alm** ✏ | `ID tk_cre_alm( CONST T_CALM *pk_calm )` | правило −6 |
| `0x10035ee0` | `0x80530100` | 0x53·1 | tk_rel_mpf | **tk_cre_cyc** ✏ | `ID tk_cre_cyc( CONST T_CCYC *pk_ccyc )` | правило −6 |
| `0x10035f04` | `0x802c0100` | 0x2c·1 | tk_ref_sem | **tk_cre_flg** ✏ | `ID tk_cre_flg( CONST T_CFLG *pk_cflg )` | правило −6 |
| `0x10035f28` | `0x80320100` | 0x32·1 | tk_cre_flg | **tk_cre_mbx** ✏ | `ID tk_cre_mbx( CONST T_CMBX* pk_cmbx )` | правило −6 |
| `0x10035f4c` | `0x804a0100` | 0x4a·1 | tk_ret_int | **tk_cre_mpf** ✏ | `ID tk_cre_mpf( CONST T_CMPF *pk_cmpf )` | правило −6 |
| `0x10035f70` | `0x80450100` | 0x45·1 | tk_acp_por | **tk_cre_mpl** ✏ | `ID tk_cre_mpl( CONST T_CMPL *pk_cmpl )` | правило −6 |
| `0x10035f94` | `0x80270100` | 0x27·1 | tk_ena_wai | **tk_cre_mtx** ✏ | `ID tk_cre_mtx( CONST T_CMTX *pk_cmtx )` | правило −6 |
| `0x10035fb8` | `0x80220100` | 0x22·1 | tk_wup_tsk | **tk_cre_sem** ✏ | `ID tk_cre_sem( CONST T_CSEM *pk_csem )` | правило −6 |
| `0x10035fdc` | `0x80010100` | 0x01·1 | tk_cre_tsk | **tk_cre_tsk** | `ID tk_cre_tsk( CONST T_CTSK *pk_ctsk )` | совпадает с офиц. нумерацией |
| `0x10036000` | `0x80430200` | 0x43·2 | tk_svc_0x80430200 | **tk_def_int** ✏ | `ER tk_def_int( UINT dintno, CONST T_DINT *pk_dint )` | правило −6 |
| `0x10036024` | `0x80540100` | 0x54·1 | tk_ref_mpf | **tk_del_cyc** ✏ | `ER tk_del_cyc( ID cycid )` | правило −6 |
| `0x10036048` | `0x80020100` | 0x02·1 | tk_svc_0x80020100 | **tk_del_tsk** ✏ | `ER tk_del_tsk( ID tskid )` | совпадает с офиц. нумерацией |
| `0x1003606c` | `0x80070000` | 0x07·0 | tk_dis_dsp | **tk_dis_dsp** | `ER tk_dis_dsp( void )` | совпадает с офиц. нумерацией |
| `0x10036094` | `0x80520100` | 0x52·1 | tk_dly_tsk | **tk_dly_tsk** | `ER tk_dly_tsk( RELTIM dlytim )` | правило −6 |
| `0x100360bc` | `0x80080000` | 0x08·0 | tk_ena_dsp | **tk_ena_dsp** | `ER tk_ena_dsp( void )` | совпадает с офиц. нумерацией |
| `0x100360e4` | `0x80040000` | 0x04·0 | tk_ext_tsk | **tk_ext_tsk** | `void tk_ext_tsk( void )` | совпадает с офиц. нумерацией |
| `0x10036108` | `0x807d0300` | 0x7d·3 | tk_get_mpf_u | **tk_get_cfn** ✏ | `INT tk_get_cfn( CONST UB *name, INT *val, INT max )` | исключение из правила −6 [S]: все 10 вызовов (0x10053204…0x1005333a) = `(adr "TMaxTskId"…"TMaxMplId", sp, 3)`, затем `td_lst_*` и `max − n`; по алфавиту — между `ext_tsk` и `get_mpf` ✓ |
| `0x1003612c` | `0x804c0300` | 0x4c·3 | tk_del_mpl | **tk_get_mpf** ✏ | `ER tk_get_mpf( ID mpfid, void **p_blf, TMO tmout )` | правило −6 |
| `0x10036150` | `0x80470400` | 0x47·4 | tk_rpl_rdv | **tk_get_mpl** ✏ | `ER tk_get_mpl( ID mplid, INT blksz, void **p_blk, TMO tmout )` | правило −6 |
| `0x10036174` | `0x80510100` | 0x51·1 | tk_del_mpf | **tk_get_otm** ✏ | `ER tk_get_otm( SYSTIM *pk_tim )` | правило −6 |
| `0x1003619c` | `0x800d0000` | 0x0d·0 | tk_get_tid | **tk_get_tid** | `ID tk_get_tid( void )` | совпадает с офиц. нумерацией |
| `0x100361c0` | `0x80500100` | 0x50·1 | tk_cre_mpf | **tk_get_tim** ✏ | `ER tk_get_tim( SYSTIM *pk_tim )` | правило −6 |
| `0x100361e8` | `0x80290200` | 0x29·2 | tk_del_sem | **tk_loc_mtx** ✏ | `ER tk_loc_mtx( ID mtxid, TMO tmout )` | правило −6 |
| `0x1003620c` | `0x80350300` | 0x35·3 | tk_clr_flg | **tk_rcv_mbx** ✏ | `ER tk_rcv_mbx( ID mbxid, T_MSG **ppk_msg, TMO tmout )` | правило −6 |
| `0x10036230` | `0x80360200` | 0x36·2 | tk_wai_flg | **tk_ref_mbx** ✏ | `ER tk_ref_mbx( ID mbxid, T_RMBX *pk_rmbx )` | правило −6 |
| `0x10036254` | `0x804e0200` | 0x4e·2 | tk_rel_mpl | **tk_ref_mpf** ✏ | `ER tk_ref_mpf( ID mpfid, T_RMPF *pk_rmpf )` | правило −6 |
| `0x10036278` | `0x80490200` | 0x49·2 | tk_def_int | **tk_ref_mpl** ✏ | `ER tk_ref_mpl( ID mplid, T_RMPL *pk_rmpl )` | правило −6 |
| `0x1003629c` | `0x805e0100` | 0x5e·1 | tk_cre_alm | **tk_ref_sys** ✏ | `ER tk_ref_sys( T_RSYS *pk_rsys )` | правило −6 |
| `0x100362c0` | `0x80170200` | 0x17·2 | tk_ref_tsk | **tk_ref_tsk** | `ER tk_ref_tsk( ID tskid, T_RTSK *pk_rtsk )` | зона 0x0e–0x1a: по буферу 0x30–0x34 Б у 4 вызовов — гипотеза A [S] |
| `0x100362e8` | `0x804d0200` | 0x4d·2 | tk_get_mpl | **tk_rel_mpf** ✏ | `ER tk_rel_mpf( ID mpfid, void *blf )` | правило −6 |
| `0x10036310` | `0x80480200` | 0x48·2 | tk_ref_por | **tk_rel_mpl** ✏ | `ER tk_rel_mpl( ID mplid, void *blk )` | правило −6 |
| `0x10036338` | `0x802e0200` | 0x2e·2 | — | **tk_set_flg** ✏ | `ER tk_set_flg( ID flgid, UINT setptn )` | правило −6 |
| `0x1003635c` | `0x804f0100` | 0x4f·1 | tk_ref_mpl | **tk_set_tim** ✏ | `ER tk_set_tim( CONST SYSTIM *pk_tim )` | правило −6 |
| `0x10036384` | `0x80240200` | 0x24·2 | tk_sig_tev | **tk_sig_sem** ✏ | `ER tk_sig_sem( ID semid, INT cnt )` | правило −6 |
| `0x100363a8` | `0x801b0100` | 0x1b·1 | tk_ras_tex | **tk_slp_tsk** ✏ | `ER tk_slp_tsk( TMO tmout )` | правило −6 |
| `0x100363d0` | `0x80340200` | 0x34·2 | tk_set_flg | **tk_snd_mbx** ✏ | `ER tk_snd_mbx( ID mbxid, T_MSG *pk_msg )` | правило −6 |
| `0x100363f4` | `0x805a0200` | 0x5a·2 | tk_del_cyc | **tk_sta_alm** ✏ | `ER tk_sta_alm( ID almid, RELTIM almtim )` | правило −6 |
| `0x1003641c` | `0x80550100` | 0x55·1 | tk_set_tim | **tk_sta_cyc** ✏ | `ER tk_sta_cyc( ID cycid )` | правило −6 |
| `0x10036444` | `0x80030200` | 0x03·2 | tk_sta_tsk | **tk_sta_tsk** | `ER tk_sta_tsk( ID tskid, INT stacd )` | совпадает с офиц. нумерацией |
| `0x1003646c` | `0x805b0100` | 0x5b·1 | tk_sta_cyc | **tk_stp_alm** ✏ | `ER tk_stp_alm( ID almid )` | правило −6 |
| `0x10036494` | `0x80560100` | 0x56·1 | tk_get_tim | **tk_stp_cyc** ✏ | `ER tk_stp_cyc( ID cycid )` | правило −6 |
| `0x100364b8` | `0x80060100` | 0x06·1 | tk_ter_tsk | **tk_ter_tsk** | `ER tk_ter_tsk( ID tskid )` | совпадает с офиц. нумерацией |
| `0x100364e0` | `0x802a0100` | 0x2a·1 | tk_sig_sem | **tk_unl_mtx** ✏ | `ER tk_unl_mtx( ID mtxid )` | правило −6 |
| `0x10036504` | `0x80300500` | 0x30·5 | tk_unl_mtx | **tk_wai_flg** ✏ | `ER tk_wai_flg( ID flgid, UINT waiptn, UINT wfmode, UINT *p_flgptn, TMO tmout )` | правило −6 |
| `0x1003652c` | `0x80250300` | 0x25·3 | tk_wai_tev | **tk_wai_sem** ✏ | `ER tk_wai_sem( ID semid, INT cnt, TMO tmout )` | правило −6 |
| `0x10036550` | `0x801c0100` | 0x1c·1 | tk_end_tex | **tk_wup_tsk** ✏ | `ER tk_wup_tsk( ID tskid )` | правило −6 |
| `0x100521d0` | `0x00210301` | ext | — | **console_out** | `ER console_out(W port, B *buf, UW len)` | CONSIO_SVC(1) fn 0x21 argc 3 — совпадает с офиц. CONSIO_CONSOLE_OUT_FN |
| `0x100521f4` | `0x80370100` | 0x37·1 | tk_ref_flg | **tk_cre_mbf** ✏ | `ID tk_cre_mbf( CONST T_CMBF *pk_cmbf )` | правило −6 |
| `0x10052218` | `0x80380100` | 0x38·1 | tk_cre_mbx | **tk_del_mbf** ✏ | `ER tk_del_mbf( ID mbfid )` | правило −6 |
| `0x1005223c` | `0x80050000` | 0x05·0 | tk_exd_tsk | **tk_exd_tsk** | `void tk_exd_tsk( void )` | совпадает с офиц. нумерацией |
| `0x10052260` | `0x803a0300` | 0x3a·3 | tk_snd_mbx | **tk_rcv_mbf** ✏ | `INT tk_rcv_mbf( ID mbfid, void *msg, TMO tmout )` | правило −6 |
| `0x10052284` | `0x803b0200` | 0x3b·2 | tk_rcv_mbx | **tk_ref_mbf** ✏ | `ER tk_ref_mbf( ID mbfid, T_RMBF *pk_rmbf )` | правило −6 |
| `0x100522a8` | `0x80390400` | 0x39·4 | tk_del_mbx | **tk_snd_mbf** ✏ | `ER tk_snd_mbf( ID mbfid, CONST void *msg, INT msgsz, TMO tmout )` | правило −6 |
| `0x10052b68` | `0x80230100` | 0x23·1 | tk_can_wup | **tk_del_sem** ✏ | `ER tk_del_sem( ID semid )` | правило −6 |
| `0x10052efc` | `0x10000109` | ext | — | **_GetKernelCommonArea** | `ER _GetKernelCommonArea( CommArea **area )` | SYSTEM_SVC(9) fn 0x1000 argc 1 — совпадает с офиц. |
| `0x10052f20` | `0x802d0100` | 0x2d·1 | tk_cre_mtx | **tk_del_flg** ✏ | `ER tk_del_flg( ID flgid )` | правило −6 |

### Таблица 2. `svc #9` — T-Kernel/DS (отладочная поддержка), нумерация официальная

| обёртка | код | имя в дереве | **функция** | прототип |
|---|---|---|---|---|
| `0x10035af8` | `0x80220300` | FUN_10035af8 | **td_flg_que** | `INT td_flg_que( ID flgid, ID list[], INT nent )` |
| `0x10035b10` | `0x801f0200` | FUN_10035b10 | **td_get_otm** | `ER td_get_otm( SYSTIM *tim, UINT *ofs )` |
| `0x10035b28` | `0x801b0400` | FUN_10035b28 | **td_get_reg** | `ER td_get_reg( ID tskid, T_REGS *regs, T_EIT *eit, T_CREGS *cregs )` |
| `0x10035b40` | `0x802c0100` | FUN_10035b40 | **td_hok_dsp** | `ER td_hok_dsp( CONST TD_HDSP *hdsp )` |
| `0x10035b5c` | `0x802d0100` | — | **td_hok_int** | `ER td_hok_int( CONST TD_HINT *hint )` |
| `0x10035b74` | `0x802b0100` | FUN_10035b74 | **td_hok_svc** | `ER td_hok_svc( CONST TD_HSVC *hsvc )` |
| `0x10035b8c` | `0x801a0300` | FUN_10035b8c | **td_inf_tsk** | `ER td_inf_tsk( ID tskid, TD_ITSK *itsk, BOOL clr )` |
| `0x10035ba4` | `0x800b0200` | FUN_10035ba4 | **td_lst_alm** | `INT td_lst_alm( ID list[], INT nent )` |
| `0x10035bbc` | `0x800a0200` | FUN_10035bbc | **td_lst_cyc** | `INT td_lst_cyc( ID list[], INT nent )` |
| `0x10035bd4` | `0x80030200` | FUN_10035bd4 | **td_lst_flg** | `INT td_lst_flg( ID list[], INT nent )` |
| `0x10035bec` | `0x80060200` | FUN_10035bec | **td_lst_mbf** | `INT td_lst_mbf( ID list[], INT nent )` |
| `0x10035c04` | `0x80040200` | FUN_10035c04 | **td_lst_mbx** | `INT td_lst_mbx( ID list[], INT nent )` |
| `0x10035c1c` | `0x80080200` | FUN_10035c1c | **td_lst_mpf** | `INT td_lst_mpf( ID list[], INT nent )` |
| `0x10035c34` | `0x80090200` | FUN_10035c34 | **td_lst_mpl** | `INT td_lst_mpl( ID list[], INT nent )` |
| `0x10035c4c` | `0x80050200` | FUN_10035c4c | **td_lst_mtx** | `INT td_lst_mtx( ID list[], INT nent )` |
| `0x10035c64` | `0x80070200` | FUN_10035c64 | **td_lst_por** | `INT td_lst_por( ID list[], INT nent )` |
| `0x10035c7c` | `0x80020200` | FUN_10035c7c | **td_lst_sem** | `INT td_lst_sem( ID list[], INT nent )` |
| `0x10035c94` | `0x80010200` | FUN_10035c94 | **td_lst_tsk** | `INT td_lst_tsk( ID list[], INT nent )` |
| `0x10035cac` | `0x80230300` | FUN_10035cac | **td_mbx_que** | `INT td_mbx_que( ID mbxid, ID list[], INT nent )` |
| `0x10035cc4` | `0x80290300` | FUN_10035cc4 | **td_mpf_que** | `INT td_mpf_que( ID mpfid, ID list[], INT nent )` |
| `0x10035cdc` | `0x802a0300` | FUN_10035cdc | **td_mpl_que** | `INT td_mpl_que( ID mplid, ID list[], INT nent )` |
| `0x10035cf4` | `0x80240300` | FUN_10035cf4 | **td_mtx_que** | `INT td_mtx_que( ID mtxid, ID list[], INT nent )` |
| `0x10035d0c` | `0x80160200` | FUN_10035d0c | **td_ref_alm** | `ER td_ref_alm( ID almid, TD_RALM *ralm )` |
| `0x10035d24` | `0x80150200` | FUN_10035d24 | **td_ref_cyc** | `ER td_ref_cyc( ID cycid, TD_RCYC *rcyc )` |
| `0x10035d40` | `0x802e0300` | FUN_10035d40 | **td_ref_dsname** | `ER td_ref_dsname( UINT type, ID id, UB *dsname )` |
| `0x10035d58` | `0x800e0200` | FUN_10035d58 | **td_ref_flg** | `ER td_ref_flg( ID flgid, TD_RFLG *rflg )` |
| `0x10035d70` | `0x80110200` | FUN_10035d70 | **td_ref_mbf** | `ER td_ref_mbf( ID mbfid, TD_RMBF *rmbf )` |
| `0x10035d88` | `0x800f0200` | FUN_10035d88 | **td_ref_mbx** | `ER td_ref_mbx( ID mbxid, TD_RMBX *rmbx )` |
| `0x10035da0` | `0x80130200` | FUN_10035da0 | **td_ref_mpf** | `ER td_ref_mpf( ID mpfid, TD_RMPF *rmpf )` |
| `0x10035db8` | `0x80140200` | FUN_10035db8 | **td_ref_mpl** | `ER td_ref_mpl( ID mplid, TD_RMPL *rmpl )` |
| `0x10035dd0` | `0x80100200` | FUN_10035dd0 | **td_ref_mtx** | `ER td_ref_mtx( ID mtxid, TD_RMTX *rmtx )` |
| `0x10035de8` | `0x800d0200` | FUN_10035de8 | **td_ref_sem** | `ER td_ref_sem( ID semid, TD_RSEM *rsem )` |
| `0x10035e00` | `0x801d0100` | FUN_10035e00 | **td_ref_sys** | `ER td_ref_sys( TD_RSYS *rsys )` |
| `0x10035e18` | `0x80180200` | FUN_10035e18 | **td_ref_tsk** | `ER td_ref_tsk( ID tskid, TD_RTSK *rtsk )` |
| `0x10035e30` | `0x80210300` | FUN_10035e30 | **td_sem_que** | `INT td_sem_que( ID semid, ID list[], INT nent )` |

### Таблица 3. `svc #4` — T-Monitor

| место `svc` | номер функции (`ip`) | **функция** | прототип |
|---|---|---|---|
| `0x10052188` | 0 | **tm_monitor** | `void tm_monitor( void )` |
| `0x1005219c` | 2 | **tm_putchar** | `INT tm_putchar( INT c )` |
| `0x100521b0` | 4 | **tm_putstring** | `INT tm_putstring( const UB *buff )` |
| `0x100521c4` | 9 | **tm_exit** | `void tm_exit( INT mode )` |
| `0x11af02d4` | None | **?** | `` |

### Таблица 4. `svc #7` — `tk_ret_int` (выход из обработчика прерывания TA_ASM)

| место `svc` |
|---|
| `0x10038db8` |
| `0x10039638` |
| `0x10052808` |
| `0x11ab8af4` |

---

## 5. Подтверждения из самой прошивки (2026-11-10)

- **Текст SYSCONF ядра** вшит в образ @ `0x10552080` (читается из `0x10038a7c`):
  `TSysPrNum 2, TKerPrNum 2, TMaxTskId 512, TMaxDomId 100, TTimPeriod 1,
  TSVCLimit 3, TInitTskPri 250, TSmpcallIpiIrq 1 …` — разбор в
  [TKERNEL2-MANUAL-RU.md](TKERNEL2-MANUAL-RU.md) §1.1.
- **DebugTool Nikon** (`services/settings`, `FUN_101ab474` Task Monitor) зовёт
  `td_ref_tsk 0x10035e18`, `td_inf_tsk 0x10035b8c`, `td_ref_dsname 0x10035d40` —
  ровно те функции, что даёт таблица 2 → нумерация DS подтверждена кодом Nikon;
  реализация DS в ядре, по всей видимости, включена. См. MANUAL §11.
- Thumb-`svc` с `ldr.w ip` в образе не найдено — все вызовы ядра идут через
  ARM-обёртки из таблиц 1–3.
- T2EX нет (ни строк конфигурации `So*/Fs*/Pm*`, ни кодов подсистем 12/14/15/18);
  подсистемы DEVICE (8) обёрток нет.

---

## 6. Клей Nikon, переходники и SYSCONF-счётчики (2026-11-10) [S, дизассемблер]

**Клей над флагами событий** (Thumb, `0x10173136–0x10173284`). Объект флага Nikon —
`{ ID id; char name[8]; }`, функции берут **указатель** на него. До 2026-11-10 три из
них носили имена системных вызовов (`tk_set_flg`, `tk_set_evt`, `tk_wai_flg` с
5 аргументами) — это ломало и имена, и типы у ~300 вызывающих.

| адрес | имя | что делает |
|---|---|---|
| `0x10173136` | `nk_evf_create(evf, iflgptn, fifo, name)` | `T_CFLG{exinf 0, TA_WMUL \| (fifo==1 ? TA_TFIFO : TA_TPRI) \| (name ? TA_ONAME), iflgptn, —, oname@+0x10}` → `tk_cre_flg`; `evf->id` = результат, имя копируется в `evf->name`. Подтверждает раскладку SMP `T_CFLG` (`oname` на +0x10) |
| `0x10173180` | `nk_evf_set(evf, ptn)` | `tk_set_flg(evf->id, ptn)` (хвостовой `b.w` на переходник `0x10036334`) [U S27] |
| `0x10173186` | `nk_evf_clr(evf, ptn)` | `tk_clr_flg(evf->id, ~ptn)` — **сбросить** биты `ptn` |
| `0x1017318e` / `0x101731ac` | `nk_evf_wait_or[_clr](evf, ptn, p)` | `tk_wai_flg(id, ptn, TWF_ORW[\|TWF_BITCLR], p ?: &tmp, TMO_FEVR)`, возврат 1 |
| `0x101731ca` / `0x101731ea` | `nk_evf_twait_or[_clr](evf, ptn, p, tmo)` | то же с таймаутом; возврат 1 при `E_OK`, иначе 0 |
| `0x1017320a` / `0x10173228` | `nk_evf_wait_and[_clr](evf, ptn, p)` | `TWF_ANDW[\|TWF_BITCLR]`, `TMO_FEVR` |
| `0x10173246` / `0x10173266` | `nk_evf_twait_and[_clr](evf, ptn, p, tmo)` | то же с таймаутом |

**Переходники Thumb→ARM.** Перед 21 обёрткой лежит слово `0x46c04778` = Thumb
`bx pc; nop`: код Thumb делает `b.w` на него и попадает в ARM-обёртку по +4
(`0x10036334 → tk_set_flg 0x10036338`, `0x10035e94 → tk_clr_flg`, …). В дереве они
называются `thunk_<адрес>_<обёртка>` (как прочие танки).

**`tk_get_cfn` вместо `_u`-функции.** `0x10036108` (`0x807d0300`) — не `tk_sta_alm_u`
и не `tk_get_mpf_u`: десять функций `0x10053204…0x1005333a` зовут его как
`tk_get_cfn("TMaxTskId"…"TMaxMplId", &max, 3)`, затем `td_lst_xxx(buf, 1)` и
возвращают `max − n` — «сколько ID объектов свободно». Это исключение из правила −6
(у поставщика `tk_get_cfn` — системный вызов). Вывод для G3: функции `_u` в ядре
Z50, скорее всего, отсутствуют вовсе.

---

Перегенерировать таблицы этого документа и карту имён:

```bash
python -I tools/tk_svc_map.py ../emulator/firmware/extracted/z50-eg-stock.bin third_party/tkernel_2 firmware/auto/kernel build/tk-svc-map.md
```

```bash
python tools/name_tkernel_svcs.py --dry-run
```
