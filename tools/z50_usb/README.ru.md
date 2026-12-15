# z50_usb/ — USB-хелперы живых инструментов Z50

[English version](README.md)

Предыдущий уровень: [README.ru.md](../README.ru.md)

52 файла — хост-сторона отладочного USB-канала Nikon Z50, которой пользуются живые инструменты
[live/](../live/README.ru.md) и сеансы серии S ([sessions/](../sessions/README.ru.md)): транспорт
WPD/PTP (`z50_ptp.py`), сеансы записи по USB, read-only дампы регистров и задач через отладчик S70R,
анализ сетки/полос на записанных клипах, скан карты кнопок через ExMCU-лог. Всё работает только с
камерой на отладочной USB-прошивке (S148-USBW / S70R); **на штатной прошивке транспорт не
поднимается**. Результаты, полученные этими скриптами:
[docs/open-gate-recipe.ru.md](../../docs/open-gate-recipe.ru.md),
[docs/encoder-limits.ru.md](../../docs/encoder-limits.ru.md) (живой сеанс кодера),
[docs/pdaf-row-limit-dossier.ru.md](../../docs/pdaf-row-limit-dossier.ru.md) (пробы на камере),
[docs/gallery-raw.ru.md](../../docs/gallery-raw.ru.md) (сетка/расчёска, PDAF-рябь).

## Таблица файлов (по группам имён)

| Группа | Кол-во | Что | Примеры |
|---|---|---|---|
| транспорт и съёмка | 6 | WPD/PTP-транспорт Windows, USB-зонд, запись клипа по USB, скачивание объектов, ограниченный замер видео | [`z50_ptp.py`](z50_ptp.py), [`z50_probe.py`](z50_probe.py), [`z50_record_capture.py`](z50_record_capture.py), [`z50_sequence_capture.py`](z50_sequence_capture.py), [`z50_fetch_object.py`](z50_fetch_object.py), [`z50_record_test.py`](z50_record_test.py) |
| живые параметры и замеры (S84–S108, S101) | 11 | USB-параметры видеотракта, подмена фильтра ресайзера, серии клипов по настройкам сенсора/фильтра/битрейта/вариантов кадра, прямоугольник дисплея, preview T2 | [`z50_params.py`](z50_params.py), [`z50_filter_sweep.py`](z50_filter_sweep.py), [`z50_sensor_sweep.py`](z50_sensor_sweep.py), [`z50_grid_sweep.py`](z50_grid_sweep.py), [`z50_rect_probe.py`](z50_rect_probe.py), [`z50_preview_compare.py`](z50_preview_compare.py) |
| дампы регистров и задач | 11 | read-only дампы IMP0/IMP1, MMIO-скан, живой сеанс кодера, снимки T-Kernel задач, журнал P4, состояние/watch загрузчика NKA, монитор P0, восстановление после зависания | [`z50_imp_wide.py`](z50_imp_wide.py), [`z50_encoder_capture.py`](z50_encoder_capture.py), [`z50_task_snapshot.py`](z50_task_snapshot.py), [`z50_nka_watch.py`](z50_nka_watch.py), [`z50_p0_monitor.py`](z50_p0_monitor.py) |
| сеансы S117/S122 | 2 | пробник зависания S117 (состояние во время фриза), полный сеанс S122 (съёмка + замер сетки) | [`z117_hang_probe.py`](z117_hang_probe.py), [`z122_session.py`](z122_session.py) |
| таймлайны S132–S143 | 10 | read-only таймлайны LCD/звука/задач вокруг старта-остановки записи и воспроизведения, снятие клипа-still S143, разблокировка приложения | [`s139_stop_timeline.py`](s139_stop_timeline.py), [`s141_audio_state.py`](s141_audio_state.py), [`s143_still.py`](s143_still.py), [`s141_unlock.py`](s141_unlock.py) |
| карта кнопок (ExMCU) | 4 | широкий скан RAM на состояния кнопок и декод кадров семейства 2 из лога | [`keymap_scan.py`](keymap_scan.py), [`rx_decode.py`](rx_decode.py), [`rx_wait.py`](rx_wait.py), [`rx_body.py`](rx_body.py) |
| анализ клипов и стенд | 8 | анатомия сетки 27.9 строк, вертикальный профиль, полоса мусора в LV, 2D-FFT, примеры картинок, сравнение снимков, EmuCamera (транспорт для стенда) | [`grid_anatomy.py`](grid_anatomy.py), [`fft2d.py`](fft2d.py), [`lv_band.py`](lv_band.py), [`emu_camera.py`](emu_camera.py), [`compare_record_capture.py`](compare_record_capture.py) |

Полный список с размерами, датами, первыми комментариями и импортами — [FILES.tsv](FILES.tsv).

## Как запускать

- Интерпретатор: Python 3 (разработано на 3.12), запуск `python -I -B -X utf8 <script.py>`.
- pip-зависимости: `comtypes` (транспорт WPD, только Windows), numpy, Pillow, av.
- Workspace-only зависимости (не входят в репозиторий): `z50_debug` (клиент read-only отладчика
  S70R — сам отладчик собирается [`../sessions/build_usb_debug_s70r.py`](../sessions/build_usb_debug_s70r.py)), `z50_firmware_identity`;
  `z50_preview_compare.py` и `z50_rect_probe.py` импортируют `build_open_gate_s106` из
  [`../sessions/`](../sessions/). `emu_camera.py` — транспорт для `tools/z50_usb DebugClient` стенда эмулятора.
- **`USERPATH`: 1 скрипт** (`z122_session.py`) несёт жёсткие пути рабочей станции — отредактируйте
  пути в шапке перед запуском.
- **`FWREF`: 7 скриптов** ссылаются на образ/модуль прошивки (`z50_params.py`, `z50_filter_override.py`,
  `z50_filter_sweep.py`, `z50_grid_sweep.py`, `z50_s101_sweep.py`, `z50_sensor_sweep.py`,
  `z50_variant_test.py`); сами файлы прошивки не распространяются.
- Камера нужна с отладочной USB-прошивкой (S148-USBW / S70R); всё read-only, кроме явных команд
  записи/параметров. Правила безопасности — [docs/safety.ru.md](../../docs/safety.ru.md).

## Честный статус

Исторические исследовательские скрипты серии S (ноябрь 2026): сохранены как запись того, как были
получены камерные результаты (сетка/расчёска, пределы кодера, PDAF-пробы, карта кнопок); не
сопровождаются. `s137_timeline.py` не имеет первого комментария в `FILES.tsv`; по имени — read-only таймлайн
LCD для S137 (не проверено). Метки доказательности у описанных результатов — `[CAM]`.

## Первоисточники

- workspace: [`emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) (инструменты эмулятора), файлы датированы 2026-11-05…2026-11-14
  по [FILES.tsv](FILES.tsv).
