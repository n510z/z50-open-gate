# sessions/ — сборщики экспериментальных EG-модулей серии S (октябрь–ноябрь 2026)

[English version](README.md)

Предыдущий уровень: [README.ru.md](../README.ru.md)

231 файл — рабочие скрипты серии экспериментов S13…S144 по открытому затвору и видеотракту Z50
(октябрь–ноябрь 2026). Каждый `build_open_gate_sNN*.py` собирает свой экспериментальный EG-модуль,
правя **декодированный штатный модуль прошивки самого владельца** (файлы прошивки в репозиторий не
входят): сенсорное окно, ресайзеры T1/T2, окна IMP, кодер H.264, меню кадра. Диагностические сборки
`build_diag_sNN*.py` добавляют логгеры на SD-карту; `verify_*` проверяют логику сборок в Unicorn и
нативно; лаборатории (`video_profiles_lab.py`, `z50_native.py`, `z50_keycodec.py`) — офлайн-анализ.
Итоги серии: [docs/open-gate-limits.ru.md](../../docs/open-gate-limits.ru.md) (пределы тракта,
кандидаты K1…K7), [docs/mode-table-patch.ru.md](../../docs/mode-table-patch.ru.md) (таблица
видеорежимов, модули K1/K1b), [docs/open-gate-recipe.ru.md](../../docs/open-gate-recipe.ru.md)
(живой рецепт), [docs/encoder-limits.ru.md](../../docs/encoder-limits.ru.md) (кодер),
[docs/pdaf-row-limit-dossier.ru.md](../../docs/pdaf-row-limit-dossier.ru.md) (предел PDAF-строк),
[docs/gallery-raw.ru.md](../../docs/gallery-raw.ru.md) (галерея кадров по экспериментам).

## Таблица файлов (по группам имён)

| Группа | Кол-во | Что | Примеры |
|---|---|---|---|
| `build_open_gate_sNN*.py` | 97 | сборщик экспериментального модуля сессии SNN: правки декодированного штатного EG (сенсорное окно, ресайзеры, IMP, кодер, меню, загрузчик NKA) | [`build_open_gate_s97.py`](build_open_gate_s97.py) (окно сенсора со строки 26), [`build_open_gate_s107.py`](build_open_gate_s107.py) (вшитый preview OG), [`build_open_gate_s144.py`](build_open_gate_s144.py) |
| `build_diag_sNN*.py` | 25 | диагностические сборки: логгеры состояния записи/пулов/сенсора/регистров на SD-карту | [`build_diag_s20.py`](build_diag_s20.py), [`build_diag_s47.py`](build_diag_s47.py) (журнал sensor serial), [`build_diag_s56.py`](build_diag_s56.py) (дамп регистров кодера) |
| `read_diag_sNN*.py` | 12 | декодеры журналов диагностических сборок с карты | [`read_diag_s28.py`](read_diag_s28.py) (временные ряды пулов), [`read_diag_s48.py`](read_diag_s48.py) |
| `build_usb_debug_sNN*.py` | 2 | USB-отладчики: S69-dbg (сервисные чтения PTP) и S70R (read-only отладчик — основа живого транспорта) | [`build_usb_debug_s70r.py`](build_usb_debug_s70r.py) |
| `build_video_vN.py` | 5 | ранние видео-сборки v3…v8: битрейты 4K/FHD, меню «Качество записи» | [`build_video_v5.py`](build_video_v5.py) |
| `verify_*.py` | 14 | проверки сборок: исполнение в Unicorn, нативные регрессии, сверка меню/меток | [`verify_video_v5.py`](verify_video_v5.py), [`verify_z50.py`](verify_z50.py), [`verify_open_gate.py`](verify_open_gate.py) |
| `s125_*.py` | 6 | сеанс S125: базовая съёмка, пробники скейлера/дисплея, замер сетки | [`s125_scaler_probe.py`](s125_scaler_probe.py), [`s125_grid_measure.py`](s125_grid_measure.py) |
| `read_*.py` (журналы живых сессий) | 5 | декодеры RAM-журналов S77/S82/S90–S92 и отчётов захвата | [`read_s82_log.py`](read_s82_log.py), [`read_frame_journal.py`](read_frame_journal.py) |
| `analyze_*`, `audit_*`, `compare_*` | 8 | офлайн-анализ captures и сравнение снимков регистров | [`analyze_movie_frames.py`](analyze_movie_frames.py), [`compare_imp_blocks.py`](compare_imp_blocks.py) |
| статический анализ EG | 24 | атлас/запросы образа, дампы таблиц ресайзеров и сервисов, поиск констант, SVD, гомологи Z6/Z7, поиск заголовка | [`eg_atlas.py`](eg_atlas.py), [`eg_query.py`](eg_query.py), [`dump_t1_records.py`](dump_t1_records.py), [`make_z50_svd.py`](make_z50_svd.py), [`find_homologs_z7.py`](find_homologs_z7.py) |
| сборка NKA/NOR/HID | 3 | [`build_nka.py`](build_nka.py) (NKA1-приложения, arm-none-eabi-gcc), [`build_hidh926.py`](build_hidh926.py), [`build_nor_partitions.py`](build_nor_partitions.py) (NOR для QEMU) | [`build_nka.py`](build_nka.py) |
| инфраструктура сборок | 3 | бисекция S14, контракт полноты вшивки, фиксация провенанса | [`build_s14_split.py`](build_s14_split.py), [`check_bake_coverage.py`](check_bake_coverage.py), [`collect_evidence.py`](collect_evidence.py) |
| прочие утилиты | 27 | частота кадров по журналам S47/S48, подгонка сетки, FOV, восстановление пропорций клипа (desqueeze), упаковка комплектов, `h264_sps`, модель фильтра ресайзера, extract_z6/z7 (референс), Unicorn-пробники заголовка, PowerShell сервера Ghidra, `z50_keycodec`/`z50_msgscan`/`z50_native`, `video_profiles_lab` | [`fps_timing_analysis.py`](fps_timing_analysis.py), [`grid_precise_fit.py`](grid_precise_fit.py), [`pack_release.py`](pack_release.py), [`resizer_filter_model.py`](resizer_filter_model.py) |

Полный список с размерами, датами, первыми комментариями и импортами — [FILES.tsv](FILES.tsv).

## Как запускать

- Интерпретатор: Python 3 (разработано на 3.12), запуск `python -I -B -X utf8 <script.py>`.
- pip-зависимости (колонка импортов в `FILES.tsv`): numpy, capstone, unicorn, keystone, Pillow (PIL),
  av (PyAV), scipy, comtypes.
- Workspace-only зависимости (не входят в репозиторий): `build_z50`, `build_safe`, `build_video_v2`,
  `build_video_v7`, `z30_extensions`, `recording_lab`, `readout_geometry_lab`, `capture_packet_lab`,
  `isp_selection_lab`, `decrypt_firmware`, `z50_addresses`, `z50_firmware_identity`, `z50_debug`.
  Часть скриптов импортирует модули из соседней папки [`../z50_usb/`](../z50_usb/): `z122_session`, `z50_params`,
  `z50_ptp`. Большинство сборщиков ждут свой извлечённый образ EG C2.60
  (или Z6/Z7 C3.80 для референса).
- **`USERPATH`: 6 скриптов** несут жёсткие пути рабочей станции исследования — перед запуском
  отредактируйте пути в шапке скрипта: `build_nor_partitions.py`, `build_open_gate_s120.py`,
  `build_open_gate_s122.py`, `build_open_gate_s123.py`, `build_open_gate_s124.py`, `z50_msgscan.py`.
- **`FWREF`: 124 скрипта** ссылаются на образ/модуль прошивки; сами файлы прошивки не распространяются.
  Для повторения нужен свой декодированный образ C2.60 (см. репозиторий z50-firmware-re).

## Честный статус

Исторические исследовательские скрипты: сохранены как запись того, как был получен каждый результат
серии S; не сопровождаются. Камерные проверки (`S54`, `S70R`, `S97`, `S119`, `S122`, `S144` и др.)
и стендовые (K1/K1b в QEMU) зафиксированы в документах [`docs/`](../../docs/) с метками `[CAM]` / `[QEMU]` /
`[UNI]` / `[STATIC]`. Сборка `build_diag_s26.py` оставлена сломанной намеренно («HISTORICAL BROKEN»,
см. шапку). `pack_project_backup.py` получил флаг `BAK` за имя — это упаковщик архивов, не мусор.
Прошивку камеры эти скрипты не пишут: каждый сборщик делает новый модуль из декодированного штока
владельца; прошивание модуля — отдельный рискованный шаг (см.
[docs/safety.ru.md](../../docs/safety.ru.md)).

## Первоисточники

- workspace: [`emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) (инструменты эмулятора), файлы датированы 2026-11-05…2026-11-18
  по [FILES.tsv](FILES.tsv).
