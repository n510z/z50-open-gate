# Передача работы следующему агенту · коллекция github2 (16.12.2026)

[English](AGENT-HANDOFF.md) · карта для людей — [DOCS-MAP.ru.md](DOCS-MAP.ru.md) · хронология — [TIMELINE.ru.md](TIMELINE.ru.md)

**YA · кандидат для раннего входа в Picture Control**. [Сборка и отчёты](https://github.com/n510z/z50-sd-mods/blob/main/experiments/ya-isp/README.ru.md) · [комплект YA](releases/firmware/EG1630YA-candidate/README.ru.md). Проверен в Unicorn. Команда `latest` по-прежнему собирает XZ.

**XZ · 16 декабря 2026**. Два режима записи Open Gate и 17 общих LUT. [CAM] Предыдущие серии JPEG и MOV на XZ. [UNI] Итоговые таблицы ZC3 и CAL VIDEO V5. 38 образов из патчей и 34 сборки из исходников совпали с оригиналами побайтно.

[Запись и PLAY](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.ru.md) · [Замеры JPEG и MOV](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.ru.md) · [Меню и тесты CAL](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.ru.md)

Следующий номер отчёта — 36. Пример регистрации ниже исторический. Имя XN уже занято. Сохраняйте проверенный выпуск и обновляйте kit.sha256.json только после новой независимой проверки.

Этот файл для агента, который продолжит работу: что здесь лежит, что доказано, **куда класть новые сборки и
исследования** и какими командами всё проверять. Читайте целиком перед первым изменением.

---

## 1. Сводка состояния на 16.12.2026

**Что это.** [`Z:\proshivka\github2`](./) — коллекция репозиториев исследований Nikon Z50 (EXPEED 6 / Milbeaut M10V, прошивка
C2.60). Её собрали из [`Z:\proshivka\github`](./) (состояние 07.12) и рабочей папки [`Z:\proshivka`](README.ru.md) (результаты по 16.12).
Каждая папка `z50-*` — будущий отдельный репозиторий GitHub. `releases/` — вложения GitHub Release, а не дерево git.

**Метки достоверности** (обязательны в каждом новом документе и таблице):
`[CAM]` — на камере · `[QEMU]` — реальная прошивка в эмуляторе · `[UNI]` — стенд Unicorn · `[STATIC]` — дизассемблирование ·
`[HYP]` — гипотеза. Результат эмулятора не равен результату камеры, их нельзя смешивать.

| Направление | Состояние | Главное |
|---|---|---|
| **XZ** | 38 образов из патчей и 34 сборки из исходников совпали с оригиналами побайтно. | **XZ · 16 декабря 2026**. Два режима записи Open Gate и 17 общих LUT. [CAM] Предыдущие серии JPEG и MOV на XZ. [UNI] Итоговые таблицы ZC3 и CAL VIDEO V5. |
| **Open Gate** | [CAM] XR · DSC_0078. XM · USB · DSC_0071 | [UNI] XZ · 3840×2560 / 3216×2160 |
| **Linux** | 33B.2 + RETRO3. В исходном ZIP девять файлов. Для чистой карты нужны ещё DESK3D.SFS и MEDIA3D.SFS. [Проверить 11 файлов](https://github.com/n510z/z50-linux/blob/main/README.ru.md). | `[CAM]` [SNES со звуком](https://github.com/n510z/z50-linux/blob/main/research-2026-12/linux3/docs/31-HANDOFF-Z50-LINUX-AUDIO-CPU-RU.md) работал на v32 с временным процессом pcm33 в ОЗУ. Первый запуск штатного для v32 звука прервался с `status=4`. На карте 33B.2 + RETRO3 есть NES, SNES и Sega. Тест RETRO3 в QEMU с приёмником PCM не проверяет динамик камеры. |
| **Эмулятор** | QEMU 10.2.4 + модели Z50, сборка под Windows | загрузка, меню, запись MOV, LUT; см. [z50-qemu-emulator/GUIDE.ru.md](https://github.com/n510z/z50-qemu-emulator/blob/main/GUIDE.ru.md) |
| **Инструмент сборки z50fw** | [`z50-sd-mods/tools/z50fw/z50fw.py`](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/z50fw.py) | сам получает ключ из `Z_50_0260.bin`; все сборки восстанавливаются из стока побайтно; своя версия одной командой |

**Что доказано по сборке прошивки** (16.12, [REBUILD-REPORT](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/REBUILD-REPORT.md)):
- 27 сборок из стока патчами совпали с 37 образами `EG1630*.BIN` на диске и с 49 образами внутри ZIP;
- 23 оригинальных сборщика WP…XM в чистом дереве совпали побайтно;
- ключ, восстановленный из одного `Z_50_0260.bin`, проверен независимым дешифратором nikon-fw-key-tool;
- сборка карты из папок `builds/` совпала с опубликованным `XM-card.zip`: 47 из 47 файлов.

**Открытые вопросы** — [GAPS-AUDIT.ru.md, §4](GAPS-AUDIT.ru.md#4-что-остаётся-открытым-на-16122026), дорожная карта —
[project-state-2026-12-16/14-Z50-ROADMAP-RU.md](project-state-2026-12-16/14-Z50-ROADMAP-RU.md).

---

## 2. Жёсткие правила

1. **Никогда не класть в git-деревья**: стоковую прошивку Nikon и её модули (`Z_50_*.bin`, `eg1630_*.bi`,
   `z50-eg-stock*`), папку `z50-sd-mods/tools/z50fw/.cache/`, `key.json`, дампы флеша, проекты Ghidra, ROM игр,
   `Z50LINUX\` (Wi-Fi, BT, личное), видео и RAW владельца. Производные `EG1630*.BIN` — **только** в `releases/`
   (вложения Release). В дереве публикуются патчи `*.z50p.json` (только наши байты) и рецепты.
2. Не ставить статус `[CAM]` без отчёта с камеры (номер дубля, журнал, фото экрана). «Собрано и загрузилось в QEMU» — это `[QEMU]`.
3. Каждый документ пишется **на русском**, имя заканчивается на `-RU.md` или `.ru.md`. Пользовательские инструкции
   (`GUIDE`, `FIRMWARE-BUILD`, `README`, `DOCS-MAP`, этот файл) — парами RU + EN.
4. Не переименовывать и не перемещать существующие файлы: на них ссылаются README, каталоги и TIMELINE.
   Если переместить всё же нужно, после этого обязателен `tools/check_links.py`.
5. Личные данные владельца (почта, имя, серийный номер камеры, SSID) в документы не попадают.
6. На диске `Z:` (общая папка VMware) инструмент Edit падает с `ENOENT fchmod`. Файл пишется целиком (Write) или
   правится скриптом Python. Для долгих сборок работайте на локальном диске (`C:`).

---

## 3. Карта коллекции: что где лежит

| Папка | Содержимое | Куда класть новое |
|---|---|---|
| [`z50-sd-mods/`](https://github.com/n510z/z50-sd-mods) | ветка SD-дополнений и LUT: исходники сборок, инструмент z50fw, документы | см. `4 и `5 |
| `z50-sd-mods/builds/sd-menu-<x>/` | исходники одной сборки: `build*.py`, `*.c`, `*.inc`, тесты, `README-RU.md`, `report/` | новая сборка = новая папка, **без** `*.BIN` и `*.zip`, кроме входных файлов, которые читают сборщики |
| [`z50-sd-mods/tools/z50fw/`](https://github.com/n510z/z50-sd-mods/tree/main/tools/z50fw) | `z50fw.py`, `patches/chain.json` + `*.z50p.json`, `recipes/` | новый узел в цепочке добавляет `z50fw.py add` (`4) |
| [`z50-sd-mods/docs/`](https://github.com/n510z/z50-sd-mods/tree/main/docs) | передачи и результаты на камере по SD/LUT (`NN-Z50-…-RU.md`) | новые передачи по SD-меню, LUT, цвету |
| [`z50-open-gate/docs/dec2026/`](../docs/dec2026/) | Open Gate: камера, пределы, OG30, передачи | новые отчёты Open Gate |
| `z50-open-gate/tools/s<NNN>-tools/` | скрипты серий S172…S174 (`s228_wide.py` и др.) | новая серия = новая папка `s<NNN>-tools` с [`README.ru.md`](README.ru.md) |
| [`z50-qemu-emulator/workspace-2026-12-16/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) | снимок рабочей папки эмулятора: отчёты `S###-*.md`, [`docs/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/docs), [`tools/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/tools), [`emulator/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/emulator) | новые этапы: `S<номер>-<тема>-RU.md`; при большом обновлении — новый снимок `workspace-<дата>` |
| [`z50-qemu-emulator/patches/`](https://github.com/n510z/z50-qemu-emulator/tree/main/patches) | оверлеи QEMU и модели устройств | изменения моделей: новая папка `models-<дата>` |
| [`z50-linux/`](https://github.com/n510z/z50-linux) | [`src-linux4-stageB2`](https://github.com/n510z/z50-linux/tree/main/src-linux4-stageB2) (актуальные исходники), [`src-linux4-v32`](https://github.com/n510z/z50-linux/tree/main/src-linux4-v32), [`docs/`](https://github.com/n510z/z50-linux/tree/main/docs) + [`docs/dec2026/`](https://github.com/n510z/z50-linux/tree/main/docs/dec2026), [`research-2026-12/`](https://github.com/n510z/z50-linux/tree/main/research-2026-12) | исходники — в соответствующую `src-*`; передачи — [`docs/dec2026/`](https://github.com/n510z/z50-linux/tree/main/docs/dec2026); журналы и прогоны — [`research-2026-12/`](https://github.com/n510z/z50-linux/tree/main/research-2026-12) |
| [`z50-firmware-re/mv10-workspace/`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace) | USB-пульт, live-инструменты, fwpatch, документы mv10 ([`docs/`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs)) | реверс железа, USB/PTP, память, кодер |
| [`z50-firmware-reconstruction/`](https://github.com/n510z/z50-firmware-reconstruction) | читаемая реконструкция EG на C, [`include/`](https://github.com/n510z/z50-firmware-reconstruction/tree/main/include), [`src/`](https://github.com/n510z/z50-firmware-reconstruction/tree/main/src) (их использует `build_nka.py`) | новые восстановленные функции и заголовки |
| [`z50-ghidra/`](https://github.com/n510z/z50-firmware-re/tree/main/z50-ghidra) | конвейер декомпиляции, индекс функций | новые карты символов |
| [`z50-sapp/docs/`](https://github.com/n510z/z50-sapp/tree/main/docs) | SAPP, спасение, запретные операции | всё про восстановление и опасные операции |
| [`z50-apps-menu/`](https://github.com/n510z/z50-apps-menu), [`z50-h264-codec/`](https://github.com/n510z/z50-h264-codec), [`z50-cpu-perf/`](https://github.com/n510z/z50-cpu-perf) | приложения NKA, кодек H.264, CPU | по теме |
| [`nikon-research-landscape/`](nikon-research-landscape/) | обзор внешних проектов | новые внешние источники |
| `project-state-YYYY-MM-DD/` | снимок общего состояния (память экспериментов, этапы S1…, дорожная карта) | при крупной вехе — новый снимок с новой датой, старый не трогать |
| [`workspace-archive/`](workspace-archive/) | старые слои рабочей папки | неразобранное старое; новое сюда не класть |
| `releases/firmware/EG1630<x>/` | образ, манифест, `release.json`, `<x>-card.zip`, `<x>-update.zip`, `README-RU.md`, `report/` | каждая выпущенная сборка (`4.4) |
| `releases/linux/updates/NN-<имя>-from-<база>/` | пакеты обновления Linux с README и откатом | новый пакет — следующий номер `NN` |
| [`releases/luts-and-sd-addons/`](releases/luts-and-sd-addons/), [`releases/emulator-windows/`](releases/emulator-windows/) | наборы дополнений карты и сборка эмулятора | новые наборы — отдельной папкой с датой |
| [`tools/`](tools/) | сборка коллекции и проверки (`6) | — |

**Нумерация документов** `NN-Z50-<ТЕМА>-RU.md` общая для `z50-open-gate/docs/dec2026`, `z50-sd-mods/docs` и
`z50-linux/docs/dec2026` (источник — [`Z:\proshivka\open+lut`](https://github.com/n510z/z50-sd-mods/tree/main/docs)). Последний номер на 16.12 — **35**, следующий — **36**.

---

## 4. Новая сборка прошивки (например, XN): пошагово

Ниже `G = Z:\proshivka\github2`, рабочая папка автора сборки — [`Z:\proshivka\open+lut\sd-menu-xn\`](https://github.com/n510z/z50-sd-mods/tree/main/builds/sd-menu-xn).

### 4.1 Исходники
Скопируйте [`open+lut\sd-menu-xn\`](https://github.com/n510z/z50-sd-mods/tree/main/builds/sd-menu-xn) → `G\z50-sd-mods\builds\sd-menu-xn\` без `out\*.BIN`, `*.zip` и `card-backup\`.
Отчёты (`report\*.json`) и `README-RU.md` сборки копируйте. Повторный запуск `tools\assemble-github2.ps1` делает это сам:
он перебирает все `open+lut\sd-menu*`.

### 4.2 Регистрация в цепочке (одна команда, проверка встроена)
```powershell
cd G\z50-sd-mods\tools\z50fw
py z50fw.py add XN Z:\proshivka\open+lut\sd-menu-xn\out\EG1630XN.BIN --parent XM `
   --note "что изменено; статус камеры" `
   --workspace open+lut/sd-menu-xn/out/EG1630XN.BIN --builder sd-menu-xn/build_xn.py `
   --package D:\nikon\Z_50_0260.bin
```
- `--parent auto` (по умолчанию) выбирает ближайшую известную сборку и печатает кандидатов. Если сборщик читает
  конкретного родителя, укажите его явно.
- Команда пишет `patches/XN.z50p.json` и узел в `chain.json`, пересобирает XN из стока через новый узел и сохраняет только
  при побайтном совпадении. Тот же образ под другим именем она отклонит.
- Если имя уже занято (вторая ревизия), используйте суффикс, как у `XH-R2`: `add XN-R2 … --file EG1630XN.BIN`.

### 4.3 Проверка исходников (сборщик даёт тот же образ)
```powershell
py z50fw.py workspace --package D:\nikon\Z_50_0260.bin --gcc-bin <xpack-gcc-15.2.1-1.1>\bin -o C:\z50ws
py z50fw.py verify --ws C:\z50ws                 # все сборщики; ожидается "N / N builders byte-identical"
py z50fw.py verify --ws C:\z50ws --only XN       # только новая
```
Если новому сборщику нужны файлы вне `builds/` (как XF и s174-tools, WP…WW и `Z50-MOD-card.zip`), добавьте их в
коллекцию и в `cmd_workspace` (`z50fw.py`), затем повторите проверку. Результат допишите таблицей в
[REBUILD-REPORT.md](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/REBUILD-REPORT.md).

### 4.4 Релиз
1. `G\releases\firmware\EG1630XN\`: `EG1630XN.BIN`, `EG1630XN.json` (манифест сборщика), `release.json`
   (`revision`, `camera_verified`, `crc16`, `files` {имя: sha256}, `archives`), `XN-card.zip` (ровно один BIN +
   дополнения), `XN-update.zip` (обновление с предыдущей), `README-RU.md`, `report\`.
   Архив карты можно собрать так: `py z50fw.py card <BIN> --addons ..\..\..\releases\firmware\EG1630XM-latest\XM-card.zip --file <новые файлы> -o XN-card.zip`.
2. Старые папки не переименовывать (`EG1630XM-latest` остаётся как есть). «Последнюю» сборку отмечайте в таблицах README.
3. `py tools\release_sha.py` — переписывает `releases\firmware\SHA256.txt`.
4. Шаги 1 и 3 делает одна команда: `py tools\new_release.py firmware XN --bin … --card XN-card.zip --update … --manifest … --parent XM --title "…"`.

### 4.5 Документы (все пары RU + EN, где они есть)
| Файл | Что добавить |
|---|---|
| [`z50-sd-mods/README.ru.md`](https://github.com/n510z/z50-sd-mods/blob/main/README.ru.md) · [EN](https://github.com/n510z/z50-sd-mods/blob/main/README.md), раздел «Сборки ветки» | строка: сборка, дата, что изменено, статус с меткой |
| [`releases/README.ru.md`](releases/README.ru.md) · [EN](releases/README.md), раздел [`firmware/`](releases/firmware/) | строка с папкой релиза и статусом |
| [`z50-sd-mods/GUIDE.ru.md`](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.ru.md) · [EN, §1](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.md#1-which-build-as-of-2026-12-16) «Какую сборку выбрать» | только если меняется рекомендация (новая сборка проверена на камере или найден дефект) |
| [`z50-open-gate/GUIDE.ru.md`](../GUIDE.ru.md) · [EN](../GUIDE.md), таблица режимов | только при новых фактах Open Gate с меткой |
| [`TIMELINE.ru.md`](TIMELINE.ru.md) · [EN](TIMELINE.md) | строка: дата, событие, результат, направление, метка, ссылка |
| [`GAPS-AUDIT.ru.md`](GAPS-AUDIT.ru.md) · [EN, §4](GAPS-AUDIT.md#4-open-as-of-dec-16) | закрытые и новые открытые вопросы |
| передача работы `NN-Z50-…-RU.md` | в [`z50-sd-mods/docs/`](https://github.com/n510z/z50-sd-mods/tree/main/docs) или [`z50-open-gate/docs/dec2026/`](../docs/dec2026/) (следующий номер) |

### 4.6 Когда владелец проверил сборку на камере
Обновите статус в README («Сборки ветки»), `release.json` (`camera_verified: true`), `note` узла в `chain.json`
(`add XN … --force` с тем же образом или правка JSON), TIMELINE и GUIDE. Укажите дубль и условия: режим, длительность,
карта, батарея.

---

## 4а. Другие направления: эмулятор, Linux, Open Gate, LUT, приложения

Заготовки: шаблоны — [templates/](templates/README.md); `tools/new_doc.py` создаёт документ с очередным номером в нужной
папке; `tools/new_release.py` раскладывает релиз с контрольными суммами и README. Каталоги уже знают будущие номера:
этапы S231+ и документы №33+ попадают в разделы «новые» без правки правил.

### Эмулятор (QEMU)
| Шаг | Как |
|---|---|
| исходники моделей | [`Z:\proshivka\emulator\emulator\qemu`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/emulator/qemu) и `models` → `z50-qemu-emulator/patches/qemu-overlay-<дата>` и `models-<дата>` (новая дата, старые папки не трогать) |
| Python-код, инструменты, журналы | новый снимок `z50-qemu-emulator/workspace-<дата>` при крупном обновлении (в [`tools/assemble-github2.ps1`](tools/assemble-github2.ps1) поменять дату в `$em`), мелкое — в текущий снимок |
| сборка | [`prepare_z50.py`](workspace-archive/from-c-desktop/emulator/emulator/prepare_z50.py) → `rebuild_fast.py` (MSYS2 в `C:\msys64`), подробно — [`z50-qemu-emulator/docs/build.ru.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/build.ru.md) |
| отчёт этапа | `py tools/new_doc.py stage "<тема>"` → `S240-…-RU.md`, `S241-…` |
| проверка | сток (`z50fw.py extract`), WO и последняя сборка: загрузка до экрана съёмки, MENU, запись MOV |
| релиз Windows | скопировать новую сборку в [`releases/emulator-windows/`](releases/emulator-windows/) (`emulator\.build\build\qemu-system-arm.exe` + DLL, `*.py`, `qemu\`, `models\`, `run-live-camera.ps1`) → `py tools/new_release.py emulator --stages "S240–S24x"` → заполнить запись в `CHANGES-RU.md`, дату в README; новые ключи — в таблицу `z50-qemu-emulator/GUIDE` |
| правило | результат эмулятора всегда `[QEMU]`; в отчёте раздел «Ограничения модели» обязателен |

### Linux
| Шаг | Как |
|---|---|
| исходники | [`Z:\proshivka\linux4-stageB2`](https://github.com/n510z/z50-linux/tree/main/src-linux4-stageB2) → [`z50-linux/src-linux4-stageB2`](https://github.com/n510z/z50-linux/tree/main/src-linux4-stageB2) (без `kit`, `py`, `runs`, `output`, `updates`); новая крупная линия — `z50-linux/src-<имя>` |
| набор сборки (`kit`, `py`) | `releases/linux/build-kit-<имя>/` |
| пакет обновления | `py tools/new_release.py linux-update <ИМЯ> --base <БАЗА> --zip <пакет.zip> --sources <исходники.zip> --log QEMU-*.log` → `releases/linux/updates/07-<ИМЯ>-from-<БАЗА>/` (`SHA256.txt`, `archives.sha256`, `Verify.ps1`, README); заполнить «Что нового» |
| полная карта | новая папка `releases/linux/Z50-Linux-<ВЕРСИЯ>-FULL/` по образцу `Z50-Linux-33B2-RETRO3-FULL` (card ZIP, `SHA256.txt`, `ZIP-SHA256.txt`, README-RU, notes); обновить список файлов и команду проверки в `z50-linux/GUIDE` `1–2 |
| испытание на камере | `py tools/new_doc.py camera-test "<версия>" --area linux`; затем статусы в `z50-linux/GUIDE` `4 |
| передача | `py tools/new_doc.py handoff "<тема>" --area linux`; журналы прогонов — `z50-linux/research-2026-12/<тема>/` |

### Open Gate
- Новый режим или результат: `new_doc.py camera-test … --area open-gate` (камера) или `handoff` (анализ). Единственная сводная
  таблица статусов режимов — [`z50-open-gate/GUIDE.ru.md`](../GUIDE.ru.md) · [EN](../GUIDE.md); обновлять её и TIMELINE.
- Новая серия скриптов — `z50-open-gate/tools/s<NNN>-tools/` с [`README.ru.md`](README.ru.md) (каталог подхватывает любую папку `s<цифра>…`).
- Профили режимов и битрейт в меню — строки `mode|…` / `rate|…` в `MOD01.Z50`; выпускать как набор дополнений.
- Результат через USB не переносить на меню без отдельного испытания (так было с 3840×2560).

### LUT и дополнения карты
- Исходные `.cube` → `releases/luts-and-sd-addons/cube-sources/`; упаковка `pack_cube.py X.cube X.Z3D`.
- Набор: `py tools/new_release.py addons <ИМЯ> --src <папка> --builds "WP…XN"` (CFG и BIN отбрасываются).
- Новый тип файла или команда `MODxx.Z50` — дописать таблицу в `z50-sd-mods/GUIDE` и `builds/sd-menu-mod/API-RU`.

### Приложения NKA и игры
- Исходники приложений — `z50-apps-menu/` или папка сборки, которая их поставляет; собранные `.NKA` — в набор дополнений.
- ROM коммерческих игр не класть никогда; собственные `.NES`-программы (как `SCROLL.NES`) — можно.

### Реверс и реконструкция
- Функции, адреса, структуры — `z50-firmware-re/mv10-workspace/docs/`, `z50-ghidra/`; восстановленный C — `z50-firmware-reconstruction/`.
- `z50-firmware-reconstruction/include` и `src` компилируются в сборщиках прошивки (`build_nka.py`): после правок там
  обязательно `z50fw.py workspace` + `verify` (все сборщики должны остаться N / N).

### Задел: следующие шаги (из [GAPS-AUDIT](GAPS-AUDIT.ru.md) `4)
| Направление | Что сделать дальше | Как оформить |
|---|---|---|
| прошивка | проверить XZ в длинных дублях, нижние строки OG30, PLAY и видеотест V5 | `camera-test --area sd-mods`, новая сборка по `4 |
| Open Gate | очередь IIP в 4096×2560; 10-минутные дубли 4096×2304; замер охвата матрицы; автономная прошивка Open Gate | `camera-test --area open-gate`, серия `s<NNN>-tools` |
| Linux | 33B.2 + RETRO3 на камеру; звук через HDMAC1-DMA; ALSA; полная скорость SNES со звуком | `camera-test --area linux`, `linux-update` |
| эмулятор | модель звука (сейчас тишина); тайминги IIP по данным камеры | `new_doc.py stage`, `new_release.py emulator` |

---

## 5. Куда класть исследования

| Тип материала | Место | Имя |
|---|---|---|
| отчёт этапа эмулятора | [`z50-qemu-emulator/workspace-2026-12-16/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) | `S<NNN>-<ТЕМА>-RU.md` |
| результат на камере, Open Gate | [`z50-open-gate/docs/dec2026/`](../docs/dec2026/) | `NN-Z50-<ТЕМА>-RU.md` |
| SD-меню, LUT, цвет, дополнения | [`z50-sd-mods/docs/`](https://github.com/n510z/z50-sd-mods/tree/main/docs) (общее) или `builds/sd-menu-<x>/README-RU.md` (про одну сборку) | `NN-Z50-…-RU.md` |
| формат и API дополнений | [`z50-sd-mods/builds/sd-menu-mod/`](https://github.com/n510z/z50-sd-mods/tree/main/builds/sd-menu-mod) (`API-RU`, `LIBRARY-RU`) | — |
| Linux: передача, звук, железо | [`z50-linux/docs/dec2026/`](https://github.com/n510z/z50-linux/tree/main/docs/dec2026) | `NN-Z50-…-RU.md` |
| Linux: журналы прогонов, логи | `z50-linux/research-2026-12/<тема>/` | — |
| Linux: пакет обновления | `releases/linux/updates/NN-<ИМЯ>-from-<БАЗА>/` + `README-RU.md`, `SHA256.txt`, откат | — |
| реверс железа, память, кодер, USB/PTP | [`z50-firmware-re/mv10-workspace/docs/`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs) | `NN-<ТЕМА>.md` по нумерации mv10 |
| восстановленный код EG | [`z50-firmware-reconstruction/`](https://github.com/n510z/z50-firmware-reconstruction) | — |
| спасение камеры, опасные операции | [`z50-sapp/docs/`](https://github.com/n510z/z50-sapp/tree/main/docs) | `.ru.md` + `.md` |
| внешние проекты и камеры | [`nikon-research-landscape/`](nikon-research-landscape/) | — |
| общий снимок состояния | `project-state-<дата>/` (новая папка) | `00-INDEX…`, `10-…MEMORY`, `11-…STAGES`, `14-…ROADMAP` |
| скрипты серии экспериментов | `z50-open-gate/tools/s<NNN>-tools/` или `builds/sd-menu-<x>/` | с [`README.ru.md`](README.ru.md) |

После добавления документов:
```powershell
cd Z:\proshivka\github2
py tools\gen_docs_index.py      # пересобрать DOCS-INDEX всех репозиториев
py tools\check_links.py         # 0 битых ссылок
```
`gen_docs_index.py` раскладывает файлы по разделам **первым совпавшим регулярным выражением пути**. Сейчас
правила покрывают этапы эмулятора до S230 и сборки до XM. Для S231+ или новой темы добавьте правило в список
нужного репозитория, иначе файл попадёт в последний раздел. Новую папку-источник добавьте в первый аргумент `build(...)`.

**Картинки.** Кадр или график кладите рядом с отчётом (`images/` репозитория или папка `*-evidence`), без лиц и личных данных. Лучшие добавляйте в [`GALLERY.ru.md`](../GALLERY.ru.md) + [`GALLERY.md`](../GALLERY.md) своего репозитория: пункт с меткой (`[CAM]`/`[QEMU]`/`[STATIC]`), ``…` width="640">` и подпись — что видно и чем доказано. `py tools/check_links.py` проверяет и `<img src>`.

---

## 6. Инструменты коллекции

| Команда | Что делает |
|---|---|
| `z50-sd-mods/tools/z50fw/z50fw.py make RECIPE --package Z_50_0260.bin` | своя версия + архив карты одной командой (ключ автоматически) |
| `… z50fw.py build NAME\|all` / `info` / `diff` / `apply` / `card` / `fixcrc` | сборка опубликованных версий, проверка, патчи, карта |
| `… z50fw.py add NAME IMAGE --parent --note --workspace --builder` | регистрация новой сборки (`4.2) |
| `… z50fw.py workspace` + `verify --ws` | дерево для оригинальных сборщиков и их проверка (`4.3) |
| `… z50fw.py new NAME --base XM` | шаблон рецепта |
| [`tools/gen_docs_index.py`](tools/gen_docs_index.py) | каталоги [`DOCS-INDEX.ru.md`](../DOCS-INDEX.ru.md) · [EN](../DOCS-INDEX.md) |
| `tools/check_links.py [файлы]` | проверка относительных ссылок |
| `tools/release_sha.py [папка] [--check]` | `SHA256.txt` папки релизов |
| [`tools/assemble-github2.ps1`](tools/assemble-github2.ps1) | повторная сборка коллекции из [`Z:\proshivka`](README.ru.md) (только добавляет и обновляет); список документов Open Gate в ней фиксированный (`$ogDocs`) — новые номера допишите туда |
| [`tools/assemble-releases.ps1`](tools/assemble-releases.ps1) | раскладка релизов |

Окружение: Windows, `py -3.12`; нужны `keystone-engine`, `capstone`, `unicorn`, `pyelftools`, `numpy`, `pillow`
(для сборщиков) и xPack arm-none-eabi-gcc 15.2.1-1.1 (для C-частей). `z50fw.py` без сборщиков работает на чистом Python 3.10+.

---

## 7. Ключевые факты для работы с прошивкой

- Пакет `Z_50_0260.bin`: SHA-256 `69745c9e8f3156e936918e62a4a1fad18e7078e9ea3b95d8b8e08144b1542e49`;
  сток EG `eg1630_026000.bi`: 31 404 090 Б, SHA-256 `57e834fac8f921c18c99abe0b1469edbaca71cb1957794bb9f138bd223d30fc1`.
- Адрес = смещение + `0x10020000`; последние 2 байта — CRC-16/XMODEM big-endian (`crc_hqx(весь образ, 0) == 0`);
  новый код дописывается в конец образа.
- Установка: ровно один `EG1630*.BIN` в корне карты → MENU → SETUP → Firmware version, батарея ≥ 30 %.
- XM: SHA-256 `9da748669619739b16141a605440eafe347a97f2c7fe10807ffc58f145cb6373`, 31 457 010 Б.
- Битрейт и профили Open Gate меняются **без прошивки**: строки `rate|…` и `mode|…` в `MOD01.Z50`
  (средний 60–150 Мбит/с, пик ≤ 180).
- Дерево сборок и родители — `z50fw.py` / [FIRMWARE-BUILD.ru.md, §3](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.ru.md#3-шаг-1--стоковый-eg-и-любая-опубликованная-сборка).
- USB-отладка: какая сборка что умеет, как добавить свою PTP-подкоманду — [USB-DEBUG.ru.md](https://github.com/n510z/z50-sd-mods/blob/main/USB-DEBUG.ru.md); адреса слотов и место для кода — `z50fw.py info <BIN>`.

---

## 8. Контрольный список перед завершением работы

- [ ] новые исходники в `builds/sd-menu-<x>/`, без BIN и ZIP;
- [ ] `z50fw.py add` выполнен, `verify --ws` показал N / N, REBUILD-REPORT дополнен;
- [ ] релиз в `releases/firmware/EG1630<x>/`, `release_sha.py` выполнен;
- [ ] строки в README «Сборки ветки», `releases/README`, TIMELINE (RU + EN), при необходимости в GUIDE и GAPS-AUDIT;
- [ ] документы исследований в своих папках и с метками достоверности;
- [ ] `gen_docs_index.py` и `check_links.py` (0 битых);
- [ ] в дереве нет стоковой прошивки, `.cache`, `key.json`, ROM, личных данных:
      `Get-ChildItem -Recurse -Include Z_50_*.bin,eg1630_*.bi,key.json,z50-eg-stock* -Force`.
