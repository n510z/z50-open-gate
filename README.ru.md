# z50-open-gate — Open Gate 3840×2560 и видео-LUT для Nikon Z50

[English version](README.md)

<!-- quick-start -->
**RU**  На Nikon Z50 режим Open Gate сохраняет кадр 3840×2560 с пропорциями 3:2. Здесь собраны результаты съёмок и инструменты для подбора цвета. [Посмотреть режимы в видео](https://youtu.be/uACvmyoeXV8?t=189).

**EN**  Open Gate captures 3840×2560 video at a 3:2 aspect ratio on the Nikon Z50. Explore camera tests and colour tools. [See the modes in action](https://youtu.be/uACvmyoeXV8?t=189).

## Проверка на ПК · Check on your PC

| Русский | English |
|---|---|
| Проверьте [геометрию кадра](tools/og-coverage/README.ru.md) по пяти замерам и обработайте LUT EMBER. Понадобятся Python 3.12 и NumPy. | Check [frame geometry](tools/og-coverage/README.md) from five recorded measurements and fit the EMBER LUT with Python 3.12 and NumPy. |
| `EMBER-PASS` означает, что совпали цветовая матрица и контрольные значения ошибок на 35 937 точках. | `EMBER-PASS` confirms the RGB matrix and reference error ranges across 35,937 samples. |

**Code → Download ZIP** · Распакуйте проект и откройте PowerShell в папке с [reproduce.py](reproduce.py). / Extract the project and open PowerShell in the folder containing [reproduce.py](reproduce.py).

```powershell
py -3.12 -m pip install numpy
py -3.12 -B reproduce.py
```

**RU**  **Сборка прошивки.** Скачайте [z50-sd-mods](https://github.com/n510z/z50-sd-mods) и откройте его папку. Для XZ нужен ваш пакет Nikon C2.60. [Подгонка LUT и экспорт NKC](docs/cube-fit.ru.md) описывают, где потребуется таблица LUTLAB.

**EN**  **Firmware.** Use [z50-sd-mods](https://github.com/n510z/z50-sd-mods) with your Nikon C2.60 package to build XZ. See [LUT fitting and NKC export](docs/cube-fit.md) for the LUTLAB table requirement.

**RU** · [Режимы Open Gate](GUIDE.ru.md) · [Сборка](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.ru.md) · [Карта и меню](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.ru.md) · [Подгонка LUT](docs/cube-fit.ru.md)

**EN** · [Open Gate modes](GUIDE.md) · [Build](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.md) · [Card and menus](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.md) · [LUT fitting](docs/cube-fit.md)

[Опыты по теме / Related tests (reports in Russian)](collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.ru.md) · [Все 12 серий / All 12 series](collection/workspace-archive/isledovania/README.ru.md)

<!-- /quick-start -->

[С чего начать](GUIDE.ru.md) · [Прошивка, приложения и LUT](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md) · [Скачать Linux](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2) · [Все проекты](collection/README.ru.md)

[![Nikon Z50 в работе — Open Gate, LUT, приложения и Linux](images/nikon-z50-open-gate-youtube.jpg)](https://youtu.be/uACvmyoeXV8)

**[Смотреть на YouTube — Nikon Z50 в работе — Open Gate, LUT, приложения и Linux](https://youtu.be/uACvmyoeXV8)**

[03:09 Профили Open Gate](https://youtu.be/uACvmyoeXV8?t=189) · [04:08 Сравнение с 16:9](https://youtu.be/uACvmyoeXV8?t=248) · [04:24 LUT для видео и фото](https://youtu.be/uACvmyoeXV8?t=264)

> **[Поддержать проект](https://donatr.ee/zondst/)** · Разработка заняла почти два месяца. Ваша поддержка поможет продолжить исследования Nikon Z50, тестировать новые функции на камере и выпускать обновления.

Результаты исследования прошивки **Nikon Z50** (EXPEED 6, 2× Cortex-A7) в двух направлениях:

1. **Open Gate** — видеозапись 3840×2560 (3:2, квадратный пиксель) на штатной камере: живые правки ОЗУ
   по USB (проверено на камере) и загрузочные EG-модули прошивки, проверенные в QEMU.
2. **Видео-LUT** — система тон- и цветокоррекции видеотракта: перехваты таблиц IMP, формат NKC2,
   приложение LUTLAB на камере, конвертер `.cube` на ПК, log-кривые.

[CAM] Ранние опыты по USB проводились на C2.60. Позже на изменённой WV получили 663 декодированных кадра 4096×2304. На XR из меню записали 171 кадр 3216×2160. [UNI] В XZ доступны OG25 и OG30. См. [замеры](GUIDE.ru.md) и [историю записи](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.ru.md).

> ⚠️ **Безопасность.** Живые записи в ОЗУ работающей камеры и прошивка изменённых модулей могут
> убить камеру. Одна такая запись в таблицу видеорежимов убила Z5 (чужой проект). Прочитайте
> [docs/safety.ru.md](docs/safety.ru.md) перед любым повторением. Всё, что здесь описано, вы делаете
> на свой риск.

## Кадры с экрана Nikon Z50

Откройте **SD Add-ons → OG Video Profiles**. В ролике выбран режим 3840×2560 25p. [Инструкция и результаты испытаний](GUIDE.ru.md).

| Профили 25p и 30p | Запись OG 2560 25P |
| --- | --- |
| [![Профили 25p и 30p](images/demo-og-menu.jpg)](https://youtu.be/uACvmyoeXV8?t=190) | [![Запись OG 2560 25P](images/demo-og-rec.jpg)](https://youtu.be/uACvmyoeXV8?t=207) |

## Статус: проверено / только эмулятор / гипотеза

| Статус | Что |
|---|---|
| **ПРОВЕРЕНО НА КАМЕРЕ** | Open Gate 3840×2560 @ 23,976p и 25p живыми правками по USB; без полосы PDAF (`--start 26 --ch 2640`) и без шума внизу (`--pyr 660`); кодер принимает ≥2688 строк; предел кодера ≈1,28–1,31 млн макроблоков/с; ранние попытки шире 3840 срывались до изменения раскладки; карта только UHS-I; битрейты 180/150 и 200/168→177 реальных; хук кривых `0x100e271e` доходит до экрана и файла; NKC-кривые и log-кривые LUTLAB 2.8 |
| **ТОЛЬКО QEMU/СТЕНД** | EG-модули K1 (29,97p) и K1b (23,976p) — грузятся в QEMU, **на камеру не прошивались**; зависание модуля `og-rows-c` из-за N=12 в строках 20/21 (поймано эмулятором); LUTLAB v28 — стенд 86/86, на камере не запускалась; флаг «12 бит внутри» `ctx+0x964` — Unicorn |
| **ГИПОТЕЗА** | механизм зависания от N=12; причина ранних отказов выше 3840; перенумерация строк в `mode_row_copy` как способ дойти до строк 20–23; LUT дисплея через `0x2014a000` (адрес регистра включения не найден) |

Легенда статусов (метки доказательности в документах):

| Метка | Значение |
|---|---|
| `[CAM]` | подтверждено на физической камере (журналы, файлы, снимки) |
| `[QEMU]` | исполнено реальным кодом прошивки в QEMU |
| `[UNI]` | исполнено на стенде Unicorn / хост-стенде с заглушками сервисов |
| `[STATIC]` | выведено из байтов образа / дизассемблирования / декомпиляции — без исполнения |
| `[CALC]` | наш расчёт / симуляция |
| `[EXT]` | заявление авторов чужих проектов (их слова, здесь не проверялось) |
| `[HYP]` | гипотеза, не проверено |
| `[DOC]` | написано в описании внешнего проекта или документа |
| `[CODE]` | прочитано в коде или файлах внешнего проекта |
| `[EMU]` | только модель: Unicorn / QEMU / стенд |

## Структура репозитория

| Путь | Что |
|---|---|
| [docs/open-gate-recipe.ru.md](docs/open-gate-recipe.ru.md) | рабочий рецепт Open Gate по USB (проверено на камере) |
| [docs/open-gate-limits.ru.md](docs/open-gate-limits.ru.md) | все измеренные пределы тракта и таблица кандидатов K1…K7 |
| [docs/pdaf-row-limit-dossier.ru.md](docs/pdaf-row-limit-dossier.ru.md) | досье: где задан предел исправления PDAF-строк ISP — атлас, регистры `0x2006B300`, пробы на камере, проверка и снятие H2 |
| [docs/mode-table-patch.ru.md](docs/mode-table-patch.ru.md) | таблица видеорежимов `0x106459CC`, селектор, модули K1/K1b, правила вшивания |
| [docs/encoder-limits.ru.md](docs/encoder-limits.ru.md) | кодер H.264 `0x24070000`: драйвер, живой сеанс, лесенка размеров, битрейт/GOP |
| [docs/lut-hooks.ru.md](docs/lut-hooks.ru.md) | где живут кривые и цвет видеотракта (IMP0, `imp_config`), формат NKC2 |
| [docs/lut-from-zero.ru.md](docs/lut-from-zero.ru.md) | «LUT с нуля»: почему «Монохром» остаётся ч/б и как это лечится |
| [docs/lutlab-app.ru.md](docs/lutlab-app.ru.md) | приложение LUTLAB на камере: меню, версии 2.8/v28, стенд, безопасный первый запуск |
| [docs/cube-fit.ru.md](docs/cube-fit.ru.md) | ПК-конвертер `.cube` → NKC2 и урок «число узлов = размер LUT» |
| [docs/log-and-screen.ru.md](docs/log-and-screen.ru.md) | log-кривые (LOG8/10/12) и «экран проявленный — файл в лог» |
| [docs/bitdepth-12bit.ru.md](docs/bitdepth-12bit.ru.md) | живая ветка «12 бит внутри → 8 на карту» (`ctx+0x964`) |
| [docs/video-pipeline-cross-model.ru.md](docs/video-pipeline-cross-model.ru.md) | Z6/Z8/Z9/Zf/Z50II: 4:2:2, 10 бит, HEVC — что переносимо на Z50 |
| [docs/safety.ru.md](docs/safety.ru.md) | правила безопасности и сводная таблица доказательств |
| [docs/gallery-raw.ru.md](docs/gallery-raw.ru.md) | галерея необработанных кадров по экспериментам: ENCTEST, сетка/расчёска, PDAF-рябь, полный сенсор, превью и ЖК при записи |
| [docs/archive/](docs/archive/README.ru.md) | архив исходных отчётов исследований: дословные русские оригиналы и полные английские переводы (адреса, журналы экспериментов, пробы) |
| [patches/](patches/README.ru.md) | побайтовые диффы K1/K1b (`.diff.json`), сборщики и контрольные суммы; сами файлы модулей — активы релиза |
| [release/](release/README.ru.md) | активы GitHub-релиза: файлы модулей K1/K1b (имена, размеры, SHA-256, установка), скрипт сборки |
| [apps/lutlab/](apps/lutlab/README.ru.md) | исходники приложения LUTLAB (2.8 — рабочая, v28 — исправленная) |
| [tools/](tools/README.ru.md) | ПК-инструменты: конвертер LUT, живые правки по USB, сборщики экспериментальных модулей и анализ клипов. Исторические исследовательские скрипты (серия 2026-11…12-06); каждый сборщик правит собственный декодированный штатный модуль владельца, файлы прошивки в дерево не входят |
| [tools/sessions/](tools/sessions/README.ru.md) | 231 сборщик/анализатор экспериментов S13…S144 (октябрь–ноябрь 2026): `build_open_gate_sNN*` (97), `build_diag_sNN*` (25), `verify_*`, лаборатории анализа |
| [tools/z50_usb/](tools/z50_usb/README.ru.md) | 52 USB-хелпера живых инструментов: транспорт WPD/PTP, сеансы записи, read-only дампы регистров, анализ сетки/полос, карта кнопок |
| [tools/live/](tools/live/README.ru.md) | 47 живых инструментов USB-канала: каскад [`c2.py`](tools/live/c2.py), раскладка S149, PDAF-пробы, scout-скрипты, постобработка [`analysis/`](tools/live/analysis/) |
| [tools/round2/](tools/round2/README.ru.md) | 64 скрипта серии 2026-12-03/04 (b1…b7): статика/Unicorn/QEMU геометрии open gate, подгонка LUT, отладка LUTLAB v28, «12 бит внутри» |
| [lut/](lut/README.ru.md) | готовые NKC-файлы для камеры (14 штук, какие класть) |
| [images/](images) | скриншоты и схемы (все встроены в документы) |

## Коротко: как это работает

**Open Gate (живой рецепт, проверен на камере).** Камере по USB задаётся: окно сенсора со строки 26
(таблица правок сенсора, защёлка `OGT1` в `0xD0395EC0`), выбор видеорежима D0A0 7→1, затем правки
раскладки памяти и тракта ([`c2.py`](tools/live/c2.py)): обрезка ISP 2640 строки, пирамида шумоподавления 660/330,
выход IMP 3984×2656, кодер 3840×2560, опорный кадр в `0xF236B000`:

```
live_layout.py                                   # раскладка памяти S149 без прошивки
OGT1 -> 0xD0395EC0, D0A0: 7 -> 1                 # выбор Open Gate по USB
c2.py b --ref1 0xF236B000 --d0a0 2 --start 26 --ch 2640 --pyr 660    # 24p
                                              (--d0a0 1 для 25p)
```

Поле зрения — ~99 % высоты и ~99 % ширины матрицы. Это **не пиксель-в-пиксель**: чтение идёт с
прореживанием 7/5 в буфер 4000 столбцов (3976 настоящих, ~71 % линейного разрешения матрицы).
Правки живут до выключения камеры; флеш не пишется.

### Результат в кадрах

![Полный кадр сенсора без полос, сборка S131](images/og-full-sensor-frame-s131.png)
*S131, DSC_0161 (4K30 3216×2160), кадр полного сенсора: плоская стена, полос нет; по замеру сессии
пики колонок 0,03–0,05 % против 3,4–3,6 % у S128 [CAM].*

![Диагностика PDAF-ряби: усиление модуляции ×30](images/og-pdaf-band-x30.png)
*S125, DSC_0138, диагностика (только для анализа): полоса 20–40 строк с усилением модуляции ×30 —
остаточная рябь периода 7,14 строки видна как регулярные горизонтальные полосы [CALC].*

![Кадр ENCTEST-2: цветовой сдвиг и плоскость UV внизу](images/encoder-enctest-2688-rows.jpg)
*ENCTEST-2, DSC_0224: сильный цветовой сдвиг всего кадра (оранжевая заливка); внизу — зелёная
плоскость UV, которую кодер прочитал как яркость за краем кадра [CAM].*

![ColorChecker: сверху LUT ARCTIC, снизу подобранная модель](images/lut-arctic-colorchecker.png)
*Прогон ARCTIC (33³): верх — LUT, низ — модель «кривые + матрица» [CALC].*

Полная галерея кадров по экспериментам — [docs/gallery-raw.ru.md](docs/gallery-raw.ru.md).

**Видео-LUT.** Тон-таблицы видеотракта лежат в ОЗУ и грузятся функцией `0x100e271e`
(6 таблиц × 103 слова, 205 узлов, **линейный 15-битный домен**, до упаковки NV12 8 бит), цвет —
функцией `0x100e279a` (матрица CSC `0x20380b00…b10`, единица 512). Приложение LUTLAB подменяет и
кривые, и матрицу; файл LUT — NKC2 (1272 байта: 3 кривые + матрица 3×3). LUTLAB использует три кривые и матрицу. По этим опытам нельзя установить наличие отдельного аппаратного блока 3D LUT. Более поздний тракт D4P описан в [замерах XZ](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.ru.md).

## Соседние репозитории

Полный контекст — в коллекции:

- [z50-firmware-re](https://github.com/n510z/z50-firmware-re/blob/main/README.ru.md) — разбор прошивки, контейнер, CRC-конвейер;
- [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator/blob/main/README.ru.md) — эмулятор, boot-тесты модулей;
- [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.ru.md) — спасение от «кирпича»;
- [z50-linux](https://github.com/n510z/z50-linux/blob/main/README.ru.md) — Linux на камере;
- [z50-apps-menu](https://github.com/n510z/z50-apps-menu/blob/main/README.ru.md) — меню-движок и запуск NKA с карты;
- [z50-h264-codec](https://github.com/n510z/z50-h264-codec/blob/main/README.ru.md) — протокол кодера;
- [z50-cpu-perf](https://github.com/n510z/z50-cpu-perf/blob/main/README.ru.md) — производительность CPU;
- [z50-ghidra](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/README.ru.md) — Ghidra: все зависимости и как всё искалось;
- [nikon-research-landscape](collection/nikon-research-landscape/README.ru.md) — обзор чужих проектов.
- [z50-firmware-reconstruction](https://github.com/n510z/z50-firmware-reconstruction/blob/main/README.ru.md) — реконструкция модуля EG на читаемом C по проверенным контрактам, карта символов с классами доказательности, образ EG-RECON с самотестами

Методология open gate и дисциплина «патч как данные» (JSON с ожидаемыми байтами) во многом выросли
из публичных проектов Sony **WonderLantern / ArcaneLantern** (open gate 5.7K на a7IV/a7SIII/fx30) —
спасибо им; у нас перенос на другую платформу (EXPEED 6) и свои пределы.

## Благодарности

Проекты Sony **WonderLantern / ArcaneLantern** (источник идеи open gate и дисциплины «патч как
данные»), публичные цветовые данные DNG (darktable/rawspeed `cameras.xml`) под матрицей HASSEY и
опорные пары Sharma для проверки CIEDE2000.

## Лицензия и права

Репозиторий публикуется под свободной лицензией **GNU GPL v3.0 или новее**
(`GPL-3.0-or-later`); текст лицензии — файл [LICENSE](LICENSE) в корне репозитория.
Лицензия покрывает собственные материалы: документацию, досье и стенды, патчи и
диффы, LUT-файлы в [`lut/`](lut/) (наша генерация: кривые из наших формул и открытых
данных DNG), снимки экрана и кадры камеры. Файлы без собственного SPDX-заголовка
покрыты лицензией репозитория.

- Исходники с шапкой `SPDX-License-Identifier: GPL-3.0-or-later` (207 файлов) сохраняют её
  (`.c`/`.h`, большая часть Python-инструментов и стендов); заголовок совпадает с
  лицензией репозитория.

Файлы, несущие другую лицензию, сохраняют её и не переквалифицируются:

| Файлы | Лицензия | Происхождение |
| --- | --- | --- |
| [`tools/sessions/build_nor_partitions.py`](tools/sessions/build_nor_partitions.py), [`tools/sessions/fps_timing_analysis.py`](tools/sessions/fps_timing_analysis.py),
[`tools/sessions/fps_timing_cross_mode.py`](tools/sessions/fps_timing_cross_mode.py), [`tools/sessions/pack_s111_changes.py`](tools/sessions/pack_s111_changes.py),
[`tools/z50_usb/emu_camera.py`](tools/z50_usb/emu_camera.py) | GPL-2.0-or-later | собственные файлы этого репозитория, заголовки сохранены |

- **Бинарников штатной прошивки Nikon в дереве нет.** Загрузочные модули K1/K1b — штатный код Nikon
  (сток C2.60 + 28 изменённых байтов); в дерево они не включены, а распространяются активами
  GitHub-релиза ([release/README.ru.md](release/README.ru.md)); © Nikon Corporation остаётся за
  Nikon.
- Кадры и иллюстрации исследования (включая кадры, на которых виден интерьер комнаты)
  опубликованы под лицензией репозитория по решению сопровождающих проекта от 2026-12-06.

При повторном использовании материалов необходимо указывать этот репозиторий,
а также оригинальные репозитории и проекты, перечисленные в разделе «Благодарности».

## Первоисточники

Рабочее окружение: серия исследований 2026-11…12-04 ([`Z:\proshivka\emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16),
[`Z:\proshivka\isledovania\2026-12-03-round2-lut-opengate\`](collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.ru.md)) — извлечённые образы прошивки, эмулятор,
рабочие папки сборки и тестов; ничего из этого не входит в репозиторий. Детали по каждому документу —
в разделах «Первоисточники» в их конце.

## Обновление 16.12.2026

Что добавлено после 07.12 и где лежит — [UPDATE-2026-12-16.ru.md](UPDATE-2026-12-16.ru.md). Сводка по всей коллекции — [../GAPS-AUDIT.ru.md](collection/GAPS-AUDIT.ru.md).

## Инструкции и каталог документов (16.12.2026)

[GUIDE.ru.md](GUIDE.ru.md) — как снимать Open Gate; [DOCS-INDEX.ru.md](DOCS-INDEX.ru.md) — все документы по темам.
