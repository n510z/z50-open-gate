# AI-NAVIGATION — как ориентироваться в дереве 47k за минуты, а не часы

Дата: 2026-11-09. Для ИИ и человека: дерево `firewere/firmware/auto/` — это **не
собранная программа**, а 51 615 отдельных функций, разложенных по 73 модулям (на 2026-11-12, run3l).
Ниже — как в нём быстро находить нужное, не читая всё подряд.

---

## 1. Главная идея структуры

Один файл = одна функция. Имя файла: `<addr>_<name>.c`. Адрес — это и есть
«координата» в образе: смещение в файле = `addr − 0x10020000`. Модуль (каталог)
определяется по адресу (микро-диапазоны → префикс → генерика) — см.
[TREE-MAP.md](TREE-MAP.md).

**НЕ** пытайтесь «собрать» дерево целиком — оно не линкуется (нет типов данных,
литеральных пулов, порядка). Собирается только `firmware/src/` (курированный,
19 файлов) и образ `firmware/image/` (EG-RECON). Дерево `auto/` — это
**индексированная база для чтения и поиска**, как Гидра, но в виде файлов.

**Два процессора — два дерева (с 2026-11-09):**
- `firmware/auto/` + `protos/` + `INDEX.csv` — главный CPU (Cortex-A, T-Kernel),
  адреса образа EG 0x10020000+ и scatter-RAM; 37 539 функций.
- `firmware/auto-arm926/` + `protos-arm926/` + `INDEX-arm926.csv` — прошивка
  второго процессора ARM926, которую главный CPU копирует из EG 0x119ec030 в
  0xc1000000 (задача 0x102f9874). Адреса — пространства ARM926 (0xc1xxxxxx),
  смещение в EG = `addr − 0xc1000000 + 0x119ec030`. Модули названы по строкам
  драйверов: `arm926/drv/*`, `bt/*`, `net/*`, `wlan/*`, `ipcu/*`…; за кодом
  (0xc110c000+) — груз для чипа Wi-Fi/BT BCM43455, в дерево не входит.
  Обмен с главным CPU — IPCU ([ARM926-RU.md](ARM926-RU.md) §8, `build/ipcu-map.md`); API Wi-Fi/BT
  `CAM_*` — 115 команд сервиса 2 (§8.2, `build/cam-api.md`; на главном CPU — `Arm926Cam_*`).
  См. [ARM926-RU.md](ARM926-RU.md). Проверки: `Z50_TREE=arm926`.

---

## 2. Точки входа для поиска (в порядке скорости)

1. **`firmware/INDEX.csv`** — весь индекс одной таблицей:
   `addr,module,file,name,origin,evidence,size,callers,callees,status,signature,callers_resolved,callees_resolved`.
   Фильтр по имени/модулю/доказательству — самый быстрый способ найти функцию.
   Пример: `Select-String INDEX.csv -Pattern '102924fa'`.
2. **`symbols/verified.json`** — 349 функций + 22 RAM-объекта + 36 регистров + 15
   сообщений + 3 PTP-опа с КЛАССОМ доказательности и заметкой. Это «что мы точно
   знаем». Если функция здесь — ей можно верить (с оговоркой класса).
3. **`symbols/symbols.json`** — слитая карта (2800+: verified + RTTI + svc-обёртки).
4. **`<module>/_MODULE.md`** — оглавление модуля: таблица адрес→имя→callers +
   секция «Вызовы (callgraph)». Читать ПЕРЕД тем, как лезть в отдельные файлы модуля.
5. **`build/callgraph.json`** — 191 725 рёбер (кто кого зовёт), классы доверия
   (static bl/blx, fp-кандидаты, irq, runtime).
6. **`docs/` карты по темам** (см. §4) — если ищете не функцию, а механизм.

Инструмент-ускоритель на стороне эмулятора: [`emulator/tools/eg_query.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/tools/eg_query.py)
(`func|callers|callees|xref|const|str|dis`) по SQLite-атласу `reports/eg-atlas/` —
быстрее ручных grep по 47k файлам.

---

## 3. Классы доказательности (всегда проверять перед использованием)

| Метка | Значение | Можно ли патчить по ней |
|---|---|---|
| **[К]** | подтверждено на камере | да |
| **[Q]** | исполнено нативно в QEMU | да, с оговоркой |
| **[U]** | исполнено в Unicorn | да, для блока кода |
| **[S]** | статика (байты/декомпилят) | кандидат, сверять |
| **[ГИПОТЕЗА]/[М]** | непроверено / только модель | НЕ подавать как рабочее |

«Мёртвый» код Гидра не отличает от живого (пример `0x2017f850`) — перед правкой
проверять вызываемость по callgraph и трассе.

---

## 4. Карта документов (куда смотреть по задаче)

| Задача | Документ |
|---|---|
| Границы проекта, что невозможно | [`README.md`](../../../README.md), [`docs/RECONSTRUCTION-STATUS.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/reconstruction-status.md) |
| Пробелы + план улучшения | [`docs/GAPS-AND-IMPROVEMENT-PLAN-RU.md`](GAPS-AND-IMPROVEMENT-PLAN-RU.md) (новый), [`docs/ROADMAP-FULL-FIRMWARE.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/roadmap-full-firmware.md) |
| Карта адрес→модуль | [`docs/TREE-MAP.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/tree-map.md) |
| MMIO-регистры | `include/hw/hw_map.h` + `hw/hw_map_ext.h` (новый: LCD/оверлей/MCU/IMP) |
| Задачи и прерывания стока | [`docs/TASK-ATLAS.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/task-atlas.md), [`docs/BOOT-SEQUENCE.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/boot-sequence.md) |
| Сообщения (0x41/0x42) | [`docs/MESSAGES.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/messages.md) |
| Писатели T1/T2/ресайзер | [`docs/WRITERS-MAP.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/writers-map.md), [`docs/PIPELINE-TRACES.md`](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/pipeline-traces.md) |
| Кнопки/MCU/ввод | `include/fw/exmcu.h` (новый) |
| ОС камеры: вызовы ядра, SMP, грабли | [`docs/TKERNEL2-MANUAL-RU.md`](TKERNEL2-MANUAL-RU.md) (§16 SMP, §18 уроки курсов), [`docs/TKERNEL-Z50-SVC-MAP-RU.md`](TKERNEL-Z50-SVC-MAP-RU.md) |
| **Как писать приложения: что работает, что нет** | [`docs/TKERNEL2-MANUAL-RU.md`](TKERNEL2-MANUAL-RU.md) §17, [`emulator/docs/research/APPS-PLATFORM-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/research/APPS-PLATFORM-RU.md) |
| Библиотека TRON Forum (300 PDF, что прочитано) | `third_party/tron_forum/COVERAGE-2026-11-12.md`, [`README.md`](../../../README.md) там же |
| Загрузчик + Змейка (исходный проект) | [`docs/LOADER-AND-APPS-RU.md`](LOADER-AND-APPS-RU.md), `include/fw/app_api.h` |
| Опыты эмулятора + адреса | [`docs/EMU-EXPERIMENTS-RU.md`](EMU-EXPERIMENTS-RU.md) (новый) |
| open gate 3:2 | [`emulator/docs/TZ-S121-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/TZ-S121-RU.md), память `z50-open-gate-s122-facts` |
| Полная хронология сборок S0–S122 | [`emulator/docs/AGENTS.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/AGENTS.md) (190 КБ — искать по `Sxx`) |

---

## 5. Рабочие команды (среда уже описана в EMU-EXPERIMENTS §0)

```powershell
# верификация всей реконструкции (восстановлена в этой сессии)
$env:Z50_EMU_ROOT='Z:\proshivka\emulator'
$env:Z50_MSYS_BIN='%USERPROFILE%\Desktop\emulator\.toolchain\msys64\mingw64\bin'
python tools\build_image.py          # собрать EG-RECON из исходников
python tools\verify_recon.py selftest # Unicorn 19/19
python tools\verify_recon.py diff      # memcpy/bzero дифф
python tools\verify_recon.py diff-funcs # 2692 кейса
python tools\qemu_recon_evidence.py    # QEMU boot 16/16
python tools\src_check.py              # курированные модули (19/19)
python tools\test_snake_host.py        # ядро змейки
python tools\check_tree.py             # структура 47k
python tools\stats.py                  # статистика
```

Пути больше НЕ захардкожены: `tools/paths.py` сам находит `../emulator` (или env
`Z50_EMU_ROOT`) и рабочий gcc (env `Z50_MSYS_BIN`). Если скрипт жалуется на путь —
это регрессия, чинить в `paths.py`, а не в скрипте.

---

## 6. Правило для будущих правок дерева
- Новое имя функции → `symbols/verified.json` (+ класс) → `make symbols import` —
  переразложит дерево и `INDEX.csv`.
- Новый курированный модуль → `firmware/src/<module>.c` + тест в
  `firmware/image/selftest.c`, `[ГИПОТЕЗА]` отдельно от `[К/Q/U/S]`.
- Реально изменяемая прошивка — только через патч-слой (путь B, `emulator/tools/build_*`).
