# live/ — живые инструменты USB-канала (open gate, PDAF, scout-скрипты)

[English version](README.md)

Предыдущий уровень: [README.ru.md](../README.ru.md)

47 файлов (31 в корне папки + 16 в [`analysis/`](analysis/)) — живые инструменты отладочного USB-канала Z50,
которыми получен рабочий рецепт Open Gate и досье PDAF-строк: каскад правок тракта `c2.py` поверх
раскладки памяти S149, транспорт `livecore.py`, профили тракта, read-only scout-скрипты разведки
ОЗУ (пулы, регионы, ISP-блоки) и [`analysis/`](analysis/) — постобработка клипов (шов PDAF-строк, шум,
вертикальная регистрация). Работают только с камерой на отладочной USB-прошивке (S148-USBW / S70R);
**на штатной прошивке транспорт не поднимается**. Флеш камеры не пишется никогда.

Результаты: [docs/open-gate-recipe.ru.md](../../docs/open-gate-recipe.ru.md) (живой рецепт —
`live_layout.py`, `c2.py`), [docs/open-gate-limits.ru.md](../../docs/open-gate-limits.ru.md)
(пределы тракта, `ring_test.py`, `og_geometry.py`),
[docs/pdaf-row-limit-dossier.ru.md](../../docs/pdaf-row-limit-dossier.ru.md) (`pdaf_*`,
`analysis/seam*`, `pdaf_rowfix.py`), [docs/gallery-raw.ru.md](../../docs/gallery-raw.ru.md)
(кадры по экспериментам), [docs/safety.ru.md](../../docs/safety.ru.md) (правила).

Примечание: точная копия `analysis/scaler_cases.py` удалена при подготовке репозитория — файл
живёт в [tools/round2/b4a-og-unicorn/src/](../round2/b4a-og-unicorn/src) (его импортирует
`scaler_width_lab.py`).

## Файлы в корне папки (31)

| Файл | Что |
|---|---|
| [`livecore.py`](livecore.py) | транспорт Z50 LIVE: WPD-камера, чтение/запись слов, псевдонимы физических адресов, замеры |
| [`live_layout.py`](live_layout.py) | раскладка памяти S149 без прошивки (перенос пула `0x1B` = 2×3984×2688×2, кольцо 40) — первый шаг рецепта OG |
| [`c2.py`](c2.py) | каскад C2 поверх S149: высокая геометрия `c2.py b --ref1 0xF236B000 --d0a0 2 --start 26 --ch 2640 --pyr 660`; `restore` — откат |
| [`profiles.py`](profiles.py) | профили каскада из реальных байтов образа (S144 + сток C2.60), проверка перед применением |
| [`og_geometry.py`](og_geometry.py) | офлайн-калькулятор геометрии высоких рецептов OG (без камеры) |
| [`z50_live.py`](z50_live.py) | ранний вариант «Z50 LIVE» (S148-USBW на S144): правка и замер ISP/IMP/кодера по USB |
| [`ring_test.py`](ring_test.py) | живой тест: входное кольцо кодера из пула `0x2D` (N = immediate билдера) |
| [`s149_check.py`](s149_check.py) | камерная проверка S149-MEM, read-only кроме обычной съёмки |
| [`pdaf_start.py`](pdaf_start.py) | живой тест закона PDAF-строк: сдвиг старта окна сенсора OG и обычная съёмка |
| [`pdaf_range_probe.py`](pdaf_range_probe.py) | read-only пробник: откуда берётся вертикальный диапазон коррекции PDAF-строк |
| [`pdaf_fields.py`](pdaf_fields.py) | ограниченные входы для хука копирования структур PdAf S101/S144 |
| [`pdaf_register_audit.py`](pdaf_register_audit.py) | офлайн-разбор сохранённых снимков B300; камеру не трогает |
| [`scout_alias.py`](scout_alias.py) | read-only: записываемый алиас добавленной страницы заглушек 0x11e13xxx |
| [`scout_c2.py`](scout_c2.py) / [`scout_c2b.py`](scout_c2b.py) | read-only разведка для каскада c2: контекст кодера, блоки IMP0/IMP1, юнит 0x2020, канал 2 ресайзера |
| [`scout_clk.py`](scout_clk.py) | read-only: есть ли в блоке TOP страница CLKSEL/PLLCONT, как у M10V, на 0x2B201000? |
| [`scout_free.py`](scout_free.py) | read-only: поиск RAM, не записанной с загрузки (заполнение 0x55 с редкими сбоями) |
| [`scout_img.py`](scout_img.py) | read-only: какие части области изображения (пул 0x2D 30×26 MB, 0x2E, 0x26) пишет видеорежим |
| [`scout_mem.py`](scout_mem.py) | read-only: используются ли пул 0x30 (0xF4575C00, 4 МиБ) и cfg+0x08 (0xF4975C00) при 4K-съёмке |
| [`scout_pool.py`](scout_pool.py) | read-only: объекты пулов Nikon (таблица 0xC1D89768, шаг 0x5C) для заданных пулов |
| [`scout_pool2d.py`](scout_pool2d.py) / [`scout_pool2d_raw.py`](scout_pool2d_raw.py) | read-only: куски переменного пула 0x2D (аллокатор 0x101ABDD8) и его сырой заголовок со 31 классом размера |
| [`scout_region.py`](scout_region.py) | read-only: менеджер регионов (создание 0x1019083E / удаление 0x1019091E, таблица 0xC1F20934) |
| [`scout_sro.py`](scout_sro.py) / [`scout_sro_rec.py`](scout_sro_rec.py) | read-only: ISP-блок 0x20068000..0x2006A000 в превью и во время обычной съёмки (дифф со стоком) |
| [`pools_mode.py`](pools_mode.py) | раскладка пулов одного режима, как её строит 0x1012177A (общая таблица 0x11369B48) |
| [`pools_static.py`](pools_static.py) | статическая таблица пулов образа S144: записи {bytes, slot, ?, base, attr, desc} по 24 байта |
| [`test_c2b.py`](test_c2b.py) | стенд каскада b: реальный код S144 в Unicorn |
| [`test_live.py`](test_live.py) | стенд Z50 LIVE: реальный хук S144 в Unicorn с PRM1-страницами профилей |
| [`test_pdaf_fields.py`](test_pdaf_fields.py) | исполнение реального хука S144 и писателя регистров; пиксели ISP не эмулируются |
| [`test_record_cleanup.py`](test_record_cleanup.py) | инъекция сбоя: неудачное чтение при записи обязано разоружать патчи до остановки |

## analysis/ — постобработка клипов (16)

| Файл | Что |
|---|---|
| [`pdaf_rowfix.py`](analysis/pdaf_rowfix.py) | удаление фиксированной PDAF-полосы из клипов OG (постобработка, без камеры) |
| [`seam.py`](analysis/seam.py) … [`seam5.py`](analysis/seam5.py) | поиск хрома-шва PDAF-строк: разрыв по строкам, дисбаланс U слева/справа, профиль по столбцам, сигнатура по всему кадру |
| [`seamcrop.py`](analysis/seamcrop.py) | обрезка шва в клипе |
| [`band_noise.py`](analysis/band_noise.py) | временной шум яркости по полосам строк и счёт ярких пятен (статичная сцена) |
| [`noise.py`](analysis/noise.py) | построчный шум Y/U/V в полосах 20 строк: меняется ли что-то у конца пирамиды шумоподавления |
| [`botcrop.py`](analysis/botcrop.py) | нижняя полоса первого кадра (3×400 столбцов, ×3) и средние последних строк |
| [`vreg.py`](analysis/vreg.py) | вертикальная регистрация стокового 4K-кадра с OG-кадром той же сцены |
| [`cmpscan.py`](analysis/cmpscan.py) | все Thumb-инструкции с данным immediate (cmp/sub/mov/movw…) в области кода |
| [`dis2.py`](analysis/dis2.py) | дизассемблирование S148 по адресу/счёту; отметка байтов, отличных от стока |
| [`impdump.py`](analysis/impdump.py) | дамп блока IMP (параметры — в шапке) |
| [`repsnap.py`](analysis/repsnap.py) | повторный снимок по списку адресов |
| [`srodiff.py`](analysis/srodiff.py) | дифф ISP-блока между двумя сохранёнными снимками |

## Как запускать

- Интерпретатор: Python 3 (разработано на 3.12), запуск `python -I -B -X utf8 <script.py>`.
- pip-зависимости: unicorn (стенды `test_*`), numpy, Pillow, av (analysis/), comtypes (транспорт).
- Workspace-only зависимости (не входят в репозиторий): `build_s149` (сборка S149 из стокового
  образа; импортируют `live_layout.py`, `s149_check.py`), `z50_ptp` и `encprobe` (транспорт;
  переменная `Z50_EMU_TOOLS` указывает на папку инструментов эмулятора), `z50_enctest2`
  (`z50_live.py`); извлечённый стоковый EG-образ — переменные `Z50_EG_STOCK` / `Z50_EG_S144`.
- Камера: отладочная USB-прошивка (S148-USBW / S70R). Живые правки — только по правилам
  [docs/safety.ru.md](../../docs/safety.ru.md); таблицу S96 вне старта записи не взводить.
- **`USERPATH`: 4 скрипта** несут жёсткие пути рабочей станции — отредактируйте пути в шапке:
  `pools_mode.py`, `pools_static.py`, [`analysis/cmpscan.py`](analysis/cmpscan.py), [`analysis/dis2.py`](analysis/dis2.py).
- **`FWREF`: 4 скрипта** (те же `pools_mode.py`, `pools_static.py`, [`analysis/cmpscan.py`](analysis/cmpscan.py),
  [`analysis/dis2.py`](analysis/dis2.py)) читают байты образа/модуля прошивки; сами файлы прошивки не распространяются.

## Честный статус

Исторические исследовательские скрипты (2026-11-15…12-06): сохранены как запись того, как был
получен живой рецепт OG (проверено на камере, `[CAM]`) и собрано досье PDAF-строк (`[CAM]` +
`[STATIC]`); не сопровождаются. Стенды `test_*` исполнены в Unicorn (`[UNI]`). `pdaf_range_probe.py`
не запускался. [`analysis/impdump.py`](analysis/impdump.py), `repsnap.py`, `srodiff.py` не имеют первого комментария в
`FILES.tsv` (короткие утилиты, параметры в шапках).

## Первоисточники

- workspace: [`emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) (транспорт, сборщик S149, образы), файлы датированы
  2026-11-15…2026-12-06 по [FILES.tsv](FILES.tsv).
