# B5 «LUT + open gate» — промежуточный журнал (агент B5, раунд 2, 2026-12-03/04)

Рабочее место: `C:\tmp\z50-r2\work\b5\` (локально), результаты дублируются сюда (`src/`, `out/`).

## Шаг 0. Подготовка

- Папки созданы; прочитан код тракта: `lutlab2.c` (`lut_stub` 137–182, `colour_apply` 217–253,
  `nkc_load` 610, `cube_convert` 626–687), `lut_core.h` (полностью), `make_luts.py`, `lut_builtin.h`,
  [`docs/11-LUT-LOG-PLUGINS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/11-LUT-LOG-PLUGINS-RU.md) разделы 12, 14, 20, 21.
- Модель зафиксирована: 205-узловые кривые на линейном 15-битном входе, выход 0..29271 (TOP = код 255
  файла, захват `LUTLAB.BIN` скопирован локально); NKC2 = 1272 байта; матрица в железо идёт как
  `C = K·M·K⁻¹` (BT.709, K из `colour_yc`), 1024 = 1.0, предел ±2047.
- Входные данные: штатная кривая из `evidence/camera/lutlab/LUTLAB.BIN`; матрицы камер из
  `darktable-org/rawspeed` `data/cameras.xml` (ветка develop; файла `src/external/adobe_coeff.c` в
  darktable больше нет — данные переехали в rawspeed): Nikon Z 50, Hasselblad X1D / X1D II 50C
  (одинаково), X2D 100C / X2D II (одинаково); 907X 50C = сенсор X1D II, 907X & CFV 100C = сенсор X2D,
  отдельных строк в XML нет.
- Реальные .cube найдены и скопированы локально: 6 из `haotiandi1011-lgtm_1dlut-z30-filters/samples`
  (4 3D 17³ + 2 1D 65) и 7 из `apps/lutlab/LUT` (6 3D 33³ + 1 1D 256).

## Шаг 1. cube_fit.py и тесты — готово

- `src/cube_fit.py`: парсер .cube (1D/3D, DOMAIN_*), модель `LUT ≈ M·(f_R, f_G, f_B)` (суммы строк M = 1),
  итеративный подбор (точный НК для M через ККН 4×4 ↔ совместный ЛНМ всех трёх кривых, `numpy.linalg.lstsq`,
  якоря серой оси, регуляризация к тождественной кривой), CIEDE2000 на numpy (сверен с 34 опорными парами
  Sharma 2005, макс. отклонение 4.9e-5 на округлённых до 4 знаков значениях), метрики по решётке
  (медиана/p95/max + нейтраль/кожа/небо/зелень/насыщенные), PNG (ColorChecker 24 + градиенты), запись NKC2,
  отчёт JSON. 1D LUT → кривые напрямую, матрица тождество.
- `src/test_cube_fit.py`: 30 проверок, все проходят (`out/test-log.txt`): тождественный LUT — ошибка 0
  (1.7e-10), насыщенность восстанавливается матрицей точно (|dM| = 3e-17), серый LUT — кривыми точно,
  монохром NOIR — кривыми+матрицей (остаток до 5.3 dE00 — принципиально: тон стоит ДО матрицы,
  T(luma) ≠ luma(T)), круговой пуск NKC2 (упаковка ↔ парсер-порт `nkc_valid/nkc_unpack/nkc_colour`),
  камерные таблицы `f(stock(x))·TOP`, порядок 3D (r быстрее всех), `C = K·M·K⁻¹`.

## Шаг 2. Реальные LUT — готово

Метрики в `out/*-report.json`, PNG `out/*-colorchecker.png`, `out/*-gradient.png`, NKC2 `out/*.NKC`.
Сравнение «как камера сейчас» (серая ось без матрицы) против новой модели — `out/grey-baseline-table.txt`:
для 3D LUT медиана dE00 падает с 21–35 до 0.07–1.05.

## Шаг 3. Кросс-камерная матрица Nikon → Hasselblad — готово

`src/hasselblad.py` + `input/cameras.xml` (rawspeed, develop). Матрицы Z 50, X1D/X1D II, X2D/X2D II
(907X = сенсоры X1D II / X2D, отдельных строк нет). M = CM_Hass·inv(CM_Nikon), нормировка по серому.
Nikon→X2D int16 (1024 = 1.0): [[926,116,-18],[31,943,50],[44,3,977]], c[6] = [0.1,0,0.9,0,-0.1,0.9] —
влезает в 12 бит. Кросс-проверка: второй независимый источник X2D II найден в
`PacoZhou1_--_Open-Hasselblad/research/prores-raw-20261013/prr_color.py` (DNG-стлик) — расхождение
кросс-матриц до 0.059/элемент (~6%), зафиксировано в `out/hasselblad-matrix.json`
(`x2dii_cross_check`). Jimmy6Smiles и Soptik1290 репозитории: цветовых данных/кривых нет (ls/чтение).

## Шаг 4. 14→8 бит и встроенные файлы HASSEY — готово

`src/curves_14to8.py`. EV-таблица и полосность — в REPORT, `out/tones-14to8-report.json`,
PNG `out/tones-curves.png`, `out/tones-gradient.png`. Серые: STOCK 143, LOG10 194, LOG12 204
(сходится с докой), HASSEY 118. HASSEY = tanh-S-кривая по log2 экспозиции (носок 0.03, серый ~47%,
плечо до клипа) + матрица Nikon→X2D. Сгенерированы: `out/lut_builtin_hasselblad.h`,
`out/hasselblad_addon_make_luts.py`, `out/HASSEY.NKC` (проверен обратным чтением).

## Шаг 5. «Экран проявленный, файл в лог» — готово

`src/screen_log_lut.py` + `out/screen-log-tables.json`: 33 точки для 0x2014a000 в шкалах 0..255 и
0..1023, таблица 256 u8, симуляция PNG (`out/screen-log10-simulation.png`, `...log12...`):
экран с таблицей = штатный вид, dE00 мед 0.00 (max 0.40 LOG10 / 0.64 LOG12); без таблицы 14.6–21.7.
Интерполяция 33 точек против 256: макс. 2.25 кода (LOG10), 1.00 (LOG12).

## Итог

[`REPORT-RU.md`](REPORT-RU.md) написан, все артефакты (67 файлов out/, 6 скриптов src/) скопированы на Z:.
Существующие файлы проекта не перезаписывались.
