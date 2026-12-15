# EXTERNAL-RESEARCH — что найдено в сообществе для Z50 EG (2026-11-07)

Полный конспект исследования GitHub-проектов (агент, 67 запросов). Ключевое:

## Прямые аналоги платформы (EXPEED 6 / T-Kernel, base 0x10020000)

1. **WonderLantern/z30-qemu** — https://github.com/WonderLantern/z30-qemu
   Z30 C1.20: **initial MAIN PC = 0x10020000 — тот же базовый адрес EG**.
   QEMU machine overlay (`nikon-z30`), «assisted emulation» (хост вызывает
   оригинальные функции прошивки в task-чекпоинтах, синтетические SPI-ответы),
   GDB :12330, `tools/rom_xrefs.py`/`stock_disasm.py` (Capstone), acceptance-
   тесты (tests/verify.py, icount shift3/shift6). → почти готовый стенд для
   сравнения с нашим nikon-z50-display; можно заимствовать приёмы.

2. **youyli03/z5mod** — https://github.com/youyli03/z5mod (Z5, EXPEED 6)
   `docs/abi.md`: svc-вызовы из ARM-состояния, код в `ip`, `svc #6`, формат
   `0x80<service><argc>00` — совпадает с нашим tkfncd.h-анализом. Уроки AAPCS
   (r0-r3/ip clobber через svc), два heap'а, pump/raw task паттерн, icache
   flush `dsb; mcr p15,0,rX,c7,c5,0; dsb; isb`, загрузчик .Z5M.

3. **PuzzleFF/zfc-patchkit** — https://github.com/PuzzleFF/zfc-patchkit
   (Z fc, EXPEED 6): **главная прошивка = модуль `eg` → CRC16** (XOR-таблицы
   кэшируются в tables.json) → `EG198581.BIN` на SD → штатное меню обновления.
   **Тот же EG*.BIN-формат, что у Z50!** Патчи как JSON-спеки
   {offset, expected, replacement} + 5 предохранителей + verify_release.
   Конкретные адреса в eg (Z fc): битрейты 0x10717144, slow-mo 0x102A0470,
   zebras CBZ→NOP 0x101765DE.

4. **ijigen/fpSup** — https://github.com/ijigen/fpSup (SIGMA fp, «TK-OS» =
   T-Kernel 2.0 — сервис-номера совпали с tkfncd.h численно)
   - `research/rtos/notes/TASK_ABI_VERIFIED.md`: дескриптор задачи
     (+0 exinf, +4 tskatr 0x361, +8 task, +12 itskpri, +16 stksz, +20 dsname[8]);
     TCB = 0x34 байта; syscall: старшие 16 бит = номер функции, биты 8-15 = argc.
   - Градация заметок **CONFIRMED/ASSUMED** — образец для наших [К]/[Q]/[U]/[S].
   - `.claude/skills/fp-unicorn-emulation/SKILL.md`: Unicorn-харнесс с
     fail-loudly стаббами (3 правила стаббинга + мутационная проверка).
   - Дерево research/<topic>/notes+captures + INDEX.md, прошивка НЕ коммитится.

## Официальные исходники T-Kernel
- **tron-forum/tkernel_2** — https://github.com/tron-forum/tkernel_2:
  `include/sys/svc/tkfncd.h` (коды TFN_* — уже используем),
  `include/tk/syscall.h` + `sysdef.h` (структуры T_CTSK/T_RTSK/T_FLG/T_MBX —
  для PRE-analysis структур), `tdfncd.h` (TD-коды — для 4 оставшихся обёрток).
- Спека функций: tron.org T-Kernel 2.0 OS Functions HTML.

## Методика «декомпилят не линкуется»
- Ghidra issue #236 — канонический разбор. Ни один публичный проект НЕ
  пересобирает камерную прошивку целиком из декомпилированного C; живые
  практики: (а) патчи (zfc-patchkit), (б) модули поверх хуков (z5mod, ML),
  (в) эмуляция (FirmWire, WonderLantern, fpSup). Наша стратегия
  (патч-слой + source-прошивка как спецификация) — подтверждена сообществом.
- Matching-decomp инструменты: asm-differ, decomp.me, m2c; N64Recomp (static
  recomp с файлом символов+реллокаций).
- **clearbluejar/ghidrecomp** — `--cppexport` генерит .h с декларациями
  (наш gen_data_protos.py делает то же для данных).

## Ghidra: косвенные вызовы
- Function ID база из T-Kernel исходников → автонейминг tk_*.
- Дискуссия #7188 (форсировать разыменование FP); jumptables #657/#6189;
  практикум improvingDiscompilationAndDecompilation.pdf; FOX (HNS) — скрипт
  починки xref от динамических указателей.

## Прочее
- **FirmWire/ShannonLoader** — Ghidra-плагин для RTOS-бинарей:
  ShannonRename.py (массовое переименование по БД), **ShannonTaskList.py
  (восстановление списка задач RTOS)**, ScatterloadEntry.java.
- **FujiHack** — `etc/unicorn/` готовый харнесс, models.json per-model адреса,
  `src/portable/sym.c` символьная таблица в рантайме.
- **norton-fw-key-tool (WonderLantern)** — legacy XOR-схема Nikon поддерживает
  Z50 (`Z_50_0260.bin`); Zf/Z5II/Z50II/Z6III/ZR — новая схема.
- Nikon Hacker мёртв (сайт/форум не работают) — эпоха бинарных патчей.

## ТОП-действия для нас
1. Сверить z30-qemu machine-оверлей с нашим nikon-z50-display (приёмы, SPI).
2. Из tron-forum/tkernel_2 взять `syscall.h`/`sysdef.h` → структуры в
   gen_type_seed.py (Этап 2, PRE-analysis).
3. Перенять у zfc-patchkit механику CRC16 eg-модуля (для сборки Путь B).
4. tdfncd.h для 4 оставшихся tk-обёрток.
