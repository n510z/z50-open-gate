# round2/ — серия исследований 2026-12-03/04 (b1…b7)

[English version](README.md)

Предыдущий уровень: [README.ru.md](../README.ru.md)

64 файла в восьми под-папках — серия исследований от 2026-12-03/04: восемь под-исследований
(b1…b7) вокруг двух тем — «open gate выше 2640 строк» (статика, Unicorn, QEMU) и «цвет/тон
видеотракта» (LUT-хуки, подгонка `.cube`, LUTLAB v28, «12 бит внутри»). Скрипты правят
**декодированный штатный модуль прошивки самого владельца** или читают его байты; файлы прошивки в
репозиторий не входят. Итоги серии описаны в документах [`docs/`](../../docs/) (см. таблицу).

## Под-исследования

| Папка | Файлов | Что | Результаты описаны в |
|---|---|---|---|
| [b1-sony-deep/](b1-sony-deep) | 1 | сводка design-JSON проекта ArcaneLantern (Sony open gate): счётчики по видам, примеры сайтов — источник методологии | контекст: [docs/open-gate-recipe.ru.md](../../docs/open-gate-recipe.ru.md) |
| [b2-nikon-deep/](b2-nikon-deep) | 1 | перенос адресов/сигнатур Z fc / Z30 / Z5 / Z7II на наш образ EG1630 (Z50 C2.60) | [docs/video-pipeline-cross-model.ru.md](../../docs/video-pipeline-cross-model.ru.md) |
| [b3-lut-static/](b3-lut-static) | 7 | статика LUT-хуков: xref, MOVW+MOVT, литералы, исполнение родной `FUN_100e279a` в Unicorn, фрагмент [`lutlab_v28_base.c`](b3-lut-static/src/lutlab_v28_base.c) | [docs/lut-hooks.ru.md](../../docs/lut-hooks.ru.md), [docs/lut-from-zero.ru.md](../../docs/lut-from-zero.ru.md) |
| [b4a-og-unicorn/](b4a-og-unicorn) | 14 | геометрия «open gate выше 2640» на Unicorn: контракт-проверки потребителей высоты, таблица режимов 0x106459CC, селектор строки, финальный скейлер 0x10127C8E, кандидаты OG | [docs/open-gate-limits.ru.md](../../docs/open-gate-limits.ru.md), [docs/mode-table-patch.ru.md](../../docs/mode-table-patch.ru.md), [docs/pdaf-row-limit-dossier.ru.md](../../docs/pdaf-row-limit-dossier.ru.md) |
| [b4q-og-qemu/](b4q-og-qemu) | 4 | прогоны open gate в QEMU: сцена Байера из фото, карточки геометрии, кадры ЖК, драйвер прогонов | [docs/mode-table-patch.ru.md](../../docs/mode-table-patch.ru.md) (загрузка K1/K1b), [docs/open-gate-limits.ru.md](../../docs/open-gate-limits.ru.md) (зависание `og-rows-c` от N=12) |
| [b5-lut-fit/](b5-lut-fit) | 7 | подгонка `.cube` → кривые + матрица NKC2: версии v1/v2, оценка на плотной выборке, «сколько узлов под размер LUT», серый базлайн, экран-таблицы LOG | [docs/cube-fit.ru.md](../../docs/cube-fit.ru.md), [docs/log-and-screen.ru.md](../../docs/log-and-screen.ru.md); рабочая копия — [tools/cube-fit/](../cube-fit) |
| [b6-lutlab-v28/](b6-lutlab-v28) | 25 | отладка LUTLAB v28 на стенде Unicorn: хуки `imp_config`, зависание сессии 3b, курсор, дампы пунктов меню; [`probe/`](b6-lutlab-v28/probe/) — диагностические сборки NKA и их исходники | [docs/lutlab-app.ru.md](../../docs/lutlab-app.ru.md), [docs/lut-from-zero.ru.md](../../docs/lut-from-zero.ru.md) |
| [b7-bitdepth/](b7-bitdepth) | 5 | флаг «12 бит внутри» `ctx+0x964`: BL-вызовы, дифф шаблонного ОЗУ между прогонами флага 0/1, Unicorn-прогон построителя задания 0x16, ориентиры Z6 II | [docs/bitdepth-12bit.ru.md](../../docs/bitdepth-12bit.ru.md) |

Полный список с размерами, датами, первыми комментариями и импортами — [FILES.tsv](FILES.tsv).
Структура: `b1`, `b2`, `b3`, `b4a`, `b4q`, `b5`, `b7` держат скрипты в `src/`; `b6` — плоско, с
под-папкой `probe/` (16 файлов: сборщики и патчеры диагностических пробников `probe28.nka` /
`probe_v28.nka`, их C-исходники `lutlab_probe28.c` / `lutlab_probe_v28.c`).

## Как запускать

- Интерпретатор: Python 3 (разработано на 3.12), запуск `python -I -B -X utf8 <script.py>` (для
  `src/`-папок — из их папки).
- pip-зависимости: unicorn, capstone, numpy, Pillow (PIL).
- Workspace-only зависимости (не входят в репозиторий): `pyramid_contract`, `z50_native`,
  `build_z50`, `verify_video_v2`, `og_geometry` (копия есть в [tools/live/](../live)),
  `hasselblad` (копия есть в [tools/cube-fit/](../cube-fit)), `build_nka`, `boot_health`,
  `session_z50`, `z50_input`, `record_probe`; скрипты B4q запускают эмулятор из проекта
  z50-qemu-emulator (тоже не входит). Скрипты B4a импортируют `s125_scaler_probe` из
  [tools/sessions/](../sessions) (путь в импорте рассчитан на рабочее окружение — поправьте его
  на свою копию репозитория).
- **`USERPATH`: 30 скриптов** несут жёсткие пути рабочей станции — перед запуском отредактируйте
  пути в шапке скрипта. По под-папкам: b4a — 6, b4q — 3, b6 — 20 (из них `probe/` — 13), b7 — 1.
- **`FWREF`: 2 скрипта** (`b4a/find_videotables.py`, `b4q/emu_watch.py`) ждут файл образа/модуля
  прошивки; сами файлы прошивки не распространяются — нужен свой декодированный EG C2.60.

## Честный статус

Исторические исследовательские скрипты серии 2026-12-03/04: сохранены как запись того, как был
получен каждый результат; не сопровождаются. По меткам репозитория: B3/B5 — статика и стенд
(`[STATIC]`, `[UNI]`); B4a — стенд Unicorn (`[UNI]`/`[STATIC]`), кандидаты геометрий позже
проверялись живьём ([docs/open-gate-limits.ru.md](../../docs/open-gate-limits.ru.md)); B4q —
исполнение кода прошивки в QEMU (`[QEMU]`), на камеру не прошивалось; B6 — стенд 86/86, на камере
не запускалась (`[UNI]`); B7 — Unicorn (`[UNI]`). Рабочий конвертер — `b5/cube_fit_v2.py`, его
сопровождаемая копия живёт в [tools/cube-fit/](../cube-fit).

## Первоисточники

- workspace: [`isledovania/2026-12-03-round2-lut-opengate`](../../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.ru.md) (рабочие папки серии),
  файлы датированы 2026-12-03…2026-12-04 по [FILES.tsv](FILES.tsv).
