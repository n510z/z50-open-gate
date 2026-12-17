# z50-open-gate — Open Gate 3840×2560 и видео-LUT для Nikon Z50

[English version](README.md)

**[Замеры SENSOR PLUS](sensor-tests/README.ru.md) · [13 тестов ARM и сборка](sensor-tests/ya/README.ru.md) · [Будущие опыты и другие камеры](sensor-tests/NEXT.ru.md) · [Стенд Z30](https://github.com/n510z/z30-open-gate/blob/main/lab/bench30/README-RU.md)**

На Z50 YA два замера совпали по 24 записям режимов и 8 блокам калибровки. Владелец подтвердил штатное завершение SENSOR PLUS. Проверка на ПК без камеры и прошивки — `py -3.12 sensor-tests/compare.py` в Windows или `python3.12 sensor-tests/compare.py` на Mac.

<!-- quick-start -->
## Nikon Z50 C2.60 · Open Gate + LUT · YA

[Скачать сборщик / Download builder](https://github.com/n510z/z50-sd-mods/archive/refs/heads/main.zip) · [Nikon C2.60](https://downloadcenter.nikonimglib.com/en/download/fw/555.html) · [Видео / Video · 03:09](https://youtu.be/uACvmyoeXV8?t=189)

| Русский | English |
| --- | --- |
| **Для сборки скачайте только `z50-sd-mods` по ссылке выше.** Здесь, в `z50-open-gate`, лежат [замеры и инструкция по съёмке](GUIDE.ru.md). | **For the build, download just `z50-sd-mods` using the link above.** This `z50-open-gate` repository hosts [measurements and the shooting guide](GUIDE.md). |
| **YA** — экспериментальная сборка на базе XZ с исправлением ожидания ISP в Picture Control. В комплекте Open Gate **3840×2560 25p** и **3216×2160 30p**, 17 LUT, 10 меню и 10 приложений, включая CAL, Snake и Dendy. [Linux скачивается отдельно](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2). | **YA** builds on XZ and changes how Picture Control waits for the ISP. It includes Open Gate **3840×2560 25p** and **3216×2160 30p**, 17 LUTs, 10 menus and 10 apps including CAL, Snake and Dendy. [Linux is a separate download](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2). |

> **Только для оригинальной Nikon Z50, база C2.60.** Для сборки камера и карта не нужны.
>
> **Автор проекта проверил YA на реальной Nikon Z50.** Прошивка остаётся экспериментальной. При обновлении возможен сбой, после которого камера перестанет загружаться. Если это произошло, сначала прочитайте [руководство по восстановлению Z50 через SAPP](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.ru.md). Восстановление не гарантировано.
>
> **Original Nikon Z50 only, based on C2.60.** You can build without a camera or SD card.
>
> **The project author tested YA on a physical Nikon Z50.** This firmware is still experimental. An update can fail and leave the camera unable to start. If that happens, read the [Z50 SAPP recovery guide](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.md) before attempting recovery. Recovery is not guaranteed.

### 1. Подготовка · Preparation

| Русский | English |
| --- | --- |
| **1.** Установите [Python 3.12](https://www.python.org/downloads/release/python-31210/) для своей системы. На Windows установите также модуль запуска `py`. Git, компилятор и дополнительные пакеты Python для YA не нужны. | **1.** Install [Python 3.12](https://www.python.org/downloads/release/python-31210/) for your system. On Windows include the `py` launcher. Building YA requires no Git, compiler or extra Python packages. |
| **2.** Распакуйте [ZIP сборщика](https://github.com/n510z/z50-sd-mods/archive/refs/heads/main.zip) в «Загрузки». Откройте **`z50-sd-mods-main`**. В ней должны быть `build.py`, `tools` и `experiments`. | **2.** Extract the [builder ZIP](https://github.com/n510z/z50-sd-mods/archive/refs/heads/main.zip) into Downloads. Open **`z50-sd-mods-main`**. Look for `build.py`, `tools` and `experiments`. |
| **3.** Скачайте у [Nikon](https://downloadcenter.nikonimglib.com/en/download/fw/555.html) оригинальный **`Z_50_0260.bin`** и положите его рядом с **`build.py`**. Сборщик создаст локальную копию с изменениями. | **3.** Get the original **`Z_50_0260.bin`** from [Nikon](https://downloadcenter.nikonimglib.com/en/download/fw/555.html). Place it next to **`build.py`**. The builder creates a modified copy locally. |

### 2. Сборка · Build

**Windows · PowerShell**

Откройте папку с `build.py` в Проводнике, введите `powershell` в адресной строке и нажмите Enter.

Open the folder containing `build.py` in File Explorer, type `powershell` in the address bar and press Enter.

```powershell
py -3.12 --version
py -3.12 -I -S -B build.py
```

**macOS · Терминал / Terminal**

Откройте Терминал. Если папка в другом месте, введите `cd` и пробел, перетащите папку из Finder и нажмите Return.

Open Terminal. For a different location, type `cd` and a space, drag the folder from Finder and press Return.

```sh
cd "$HOME/Downloads/z50-sd-mods-main"
python3.12 --version
python3.12 -I -S -B build.py
```

| Русский | English |
| --- | --- |
| Дождитесь **`PASS YA 99/99`**. Сначала собирается XZ, затем YA. Сообщение `PASS YA candidate` — промежуточное. Отдельная команда `z50fw.py latest` выдаёт XZ. | Wait for **`PASS YA 99/99`**. The builder creates XZ first, then YA. `PASS YA candidate` is an intermediate message. The separate `z50fw.py latest` command produces XZ. |
| Если команда Python не найдена, откройте новое окно после установки. На Mac с установщиком Python.org вместо `python3.12` можно указать `/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12`. | If the Python command is missing, open a new terminal after installation. With the Python.org macOS installer, you can replace `python3.12` with `/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12`. |

### 3. Результат · Output

```text
out-YA/
├── SD-card/
│   ├── EG1630YA.BIN
│   └── MODS/
├── EG1630YA.BIN
├── SD-card-SHA256.txt
├── YA-card.zip
└── YA-card.zip.sha256.json
```

| Русский | English |
| --- | --- |
| Откройте **`SD-card`** по пути из строки `Folder`. В комплекте 1 BIN и 98 файлов MODS. `YA-card.zip` содержит тот же комплект. Повторная сборка создаёт `out-YA-2`, затем `out-YA-3` и т. д. | Open **`SD-card`** at the path printed next to `Folder`. It contains one BIN and 98 MODS files. `YA-card.zip` contains the same kit. Repeat builds use `out-YA-2`, then `out-YA-3`, and so on. |
| При ошибке сборки или несовпадении контрольной суммы остановитесь. На Mac и Windows могут отличаться метаданные ZIP. Сравнивайте файлы внутри и SHA-256 самого BIN. | Stop if the build fails or a file hash differs. ZIP metadata can differ between macOS and Windows. Check the files inside and the BIN’s SHA-256. |

**SHA-256 · `EG1630YA.BIN`**

```text
9f2e6e8975db9da71ddf1c17e400897c24821709c1e769c7a0ee1841126ba139
```

<details>
<summary>Проверить вручную · Verify manually</summary>

Подставьте имя своей папки вывода. / Use your actual output directory.

**Windows**

```powershell
(Get-FileHash .\out-YA\SD-card\EG1630YA.BIN -Algorithm SHA256).Hash.ToLower()
```

**macOS**

```sh
(cd out-YA/SD-card && shasum -a 256 -c ../SD-card-SHA256.txt)
shasum -a 256 out-YA/SD-card/EG1630YA.BIN
```

На Mac два запуска отдельного локального комплекта на Python 3.12.7 дали одинаковые 99 файлов. Публичный `build.py` проверен на Windows. Его запуск на macOS ещё требует подтверждения.

Two runs of the separate local kit on macOS with Python 3.12.7 produced 99 identical files. The public `build.py` has been tested on Windows. Its macOS run still needs confirmation.

</details>

### 4. Карта и меню · Card and menus

| Русский | English |
| --- | --- |
| **До установки** прочитайте [инструкцию YA](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md) и [меры предосторожности](docs/safety.ru.md). Сохраните копию карты и настроек на ПК. Для эксперимента подготовьте отдельную чистую карту, отформатированную камерой. | **Before installing**, read the [YA instructions](https://github.com/n510z/z50-sd-mods/blob/main/YA.md) and [precautions](docs/safety.md). Back up the card and settings to your computer. Use a separate empty card formatted by the camera. |
| Скопируйте **содержимое** `SD-card` в корень карты. Проверьте `EG1630YA.BIN` и `MODS/MENU/MOD01.Z50`. В корне должен быть ровно один `EG1630*.BIN`. Замена только MODS оставит прошивку XZ без изменений. | Copy the **contents** of `SD-card` to the card root. Check for `EG1630YA.BIN` and `MODS/MENU/MOD01.Z50`. Keep exactly one `EG1630*.BIN` in the root. Replacing MODS alone leaves XZ firmware unchanged. |
| Если решите установить YA, полностью зарядите батарею и отключите USB. Выберите **MENU → Настройка → Версия прошивки → Обновить**. Не выключайте камеру до завершения. | If you choose to install YA, fully charge the battery and disconnect USB. Select **MENU → Setup → Firmware version → Update**. Leave the camera powered on until the update finishes. |
| В видеорежиме откройте **VIDEO PROFILES**, выберите **OG25** или **OG30**, проверьте размер и частоту перед REC. Для LUT в **i → Picture Control** дождитесь **YA ISP READY** и нажмите OK. MENU отменяет ожидание. | In movie mode open **VIDEO PROFILES**, choose **OG25** or **OG30**, and check the size and frame rate before REC. For LUTs in **i → Picture Control**, wait for **YA ISP READY** and press OK. MENU cancels the wait. |

<details>
<summary>Проверить геометрию и LUT без камеры · Check geometry and LUTs without a camera</summary>

В папке **`z50-open-gate`** с [reproduce.py](reproduce.py) можно проверить пять [замеров кадра](tools/og-coverage/README.ru.md) и [подгонку LUT EMBER](docs/cube-fit.ru.md). Это отдельный тест с NumPy.

In **`z50-open-gate`**, run [reproduce.py](reproduce.py) to check five [frame measurements](tools/og-coverage/README.md) and [fit the EMBER LUT](docs/cube-fit.md). This separate test uses NumPy.

**Windows**

```powershell
py -3.12 -m pip install numpy
py -3.12 -B reproduce.py
```

**macOS**

```sh
python3.12 -m pip install numpy
python3.12 -B reproduce.py
```

Ожидаемые сообщения / Expected messages — `GEOMETRY-PASS`, `EMBER-PASS` (35 937 точек / 35,937 samples).

[Опыты по теме / Related tests (reports in Russian)](collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.ru.md) · [Все 12 серий / All 12 series](collection/workspace-archive/isledovania/README.ru.md)

</details>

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
| [patches/](patches/README.ru.md) | Исторические правки K1/K1b, скрипты и контрольные суммы. Для YA не нужны. |
| [release/](release/README.ru.md) | Описание исторических K1/K1b и сборщик из локальных файлов. |
| [apps/lutlab/](apps/lutlab/README.ru.md) | исходники приложения LUTLAB (2.8 — рабочая, v28 — исправленная) |
| [tools/](tools/README.ru.md) | ПК-инструменты: конвертер LUT, живые правки по USB, сборщики экспериментальных модулей и анализ клипов. Исторические исследовательские скрипты (серия 2026-11…12-06); каждый сборщик правит собственный декодированный штатный модуль владельца, файлы прошивки в дерево не входят |
| [tools/sessions/](tools/sessions/README.ru.md) | 231 сборщик/анализатор экспериментов S13…S144 (октябрь–ноябрь 2026): `build_open_gate_sNN*` (97), `build_diag_sNN*` (25), `verify_*`, лаборатории анализа |
| [tools/z50_usb/](tools/z50_usb/README.ru.md) | 52 USB-хелпера живых инструментов: транспорт WPD/PTP, сеансы записи, read-only дампы регистров, анализ сетки/полос, карта кнопок |
| [tools/live/](tools/live/README.ru.md) | 47 живых инструментов USB-канала: каскад [`c2.py`](tools/live/c2.py), раскладка S149, PDAF-пробы, scout-скрипты, постобработка [`analysis/`](tools/live/analysis/) |
| [tools/round2/](tools/round2/README.ru.md) | 64 скрипта серии 2026-12-03/04 (b1…b7): статика/Unicorn/QEMU геометрии open gate, подгонка LUT, отладка LUTLAB v28, «12 бит внутри» |
| [lut/](lut/README.ru.md) | готовые NKC-файлы для камеры (14 штук, какие класть) |
| [images/](images) | скриншоты и схемы (все встроены в документы) |

## Исследования · ранний способ через USB

Эти команды относятся к старым опытам. Для сборки и установки YA они не нужны.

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

- [z50-sd-mods](https://github.com/n510z/z50-sd-mods) — сборщик YA, меню и дополнения для SD.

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
| [`tools/sessions/build_nor_partitions.py`](tools/sessions/build_nor_partitions.py), [`tools/sessions/fps_timing_analysis.py`](tools/sessions/fps_timing_analysis.py), [`tools/sessions/fps_timing_cross_mode.py`](tools/sessions/fps_timing_cross_mode.py), [`tools/sessions/pack_s111_changes.py`](tools/sessions/pack_s111_changes.py), [`tools/z50_usb/emu_camera.py`](tools/z50_usb/emu_camera.py) | GPL-2.0-or-later | собственные файлы этого репозитория, заголовки сохранены |

- **В репозитории нет штатных образов Nikon.** Ранние модули K1/K1b основаны на C2.60 с изменениями в 28 байтах. [Описание K1/K1b](release/README.ru.md) относится к прежним экспериментам. Права на код Nikon принадлежат Nikon Corporation.
- Кадры и иллюстрации исследования (включая кадры, на которых виден интерьер комнаты)
  опубликованы под лицензией репозитория по решению сопровождающих проекта от 2026-12-06.

При повторном использовании материалов необходимо указывать этот репозиторий,
а также оригинальные репозитории и проекты, перечисленные в разделе «Благодарности».

## Первоисточники

[Архив экспериментов по Open Gate и LUT](collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/README.ru.md) и [материалы эмулятора](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) содержат отчёты и примеры. Извлечённые образы Nikon в репозиторий не входят.

## Обновление 16.12.2026

Что добавлено после 07.12 и где лежит — [UPDATE-2026-12-16.ru.md](UPDATE-2026-12-16.ru.md). Сводка по всей коллекции — [GAPS-AUDIT.ru.md](collection/GAPS-AUDIT.ru.md).

## Инструкции и каталог документов (16.12.2026)

[GUIDE.ru.md](GUIDE.ru.md) — как снимать Open Gate; [DOCS-INDEX.ru.md](DOCS-INDEX.ru.md) — все документы по темам.
