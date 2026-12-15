# S229a. Sony ZV-E10, ZV-E1 и две физические записи Nikon Z50

15 декабря 2026. Дополнение к [обзору S212](12-SONY-ZVE10-RU.md). Изучены открытые исходники и отчёты, локальные снимки проектов и сохранённые файлы Nikon. Скачанный код не запускался. Для этого сопоставления не делал операций с камерой.

**Решение по частотам.** Ускорение процессора, памяти или сенсора Z50 по данным Sony не обосновано. В первой ZV-E10 у двух тестировщиков отказ возник уже на первом изменении тайминга. Рабочий пример 4224×2816 AVC принадлежит ZV-E1, где изменены распределение памяти и режим кодирования. Способ перенести этот режим на WI Z50 не установлен.

## Чем отличаются платформы

Производители указывают [BIONZ X для ZV-E10](https://sony.mediaroom.com/2021-07-27-Sony-Electronics-Introduces-the-New-Interchangeable-Lens-Vlog-Camera-ZV-E10-for-Vloggers-and-Video-Creators) и [EXPEED 6 для Nikon Z50](https://www.nikonusa.com/press-room/nikon-z-50). Для первой ZV-E10 2.03 определён [CXD90045, ASTRA](https://github.com/cokeenet/zve10-qemu/blob/f54e8b9f2fcebe867b001d5a2e7da6e5fee5f790/docs/GEN1_SYSTEM_STRUCTURE.md#L1-L20). Различия CXD90045 и CXD90057 видны в [обзоре платформ Sony](https://github.com/ma1co/OpenMemories-Docs/blob/master/hardware.rst). Общая архитектура ARM не устанавливает совместимость конвейера. Для Nikon применимы измерения WI, для Sony отдельно прослеживаются FE, DFE, CamCore, кодер и мультиплексор. Сопоставления регистров Sony с FRECT/SL Nikon по смещениям, разрядности, сбросу и прерываниям нет.

В локальном GPL 2.02 (`../mv10/sources/sony-zve10-gpl-2.02/src/linux-kernel/arch/arm/mach-cxd900x0/clock.c#L198-L208`) функция `clk_set_rate` только возвращает ноль. Это наблюдение относится к данному файлу. Оно ничего не доказывает о других драйверах или настройках сопроцессора. Повышение битрейта, сокращение периода строки и изменение частоты ядра кодера надо измерять по отдельности.

## Первая ZV-E10

* [ArcaneLantern, Kit 1](https://github.com/ArcaneLantern/zve10-open-gate-test/blob/e7255371b05d43a500448475b9567a6caf45b5ba/README.md#L3-L37) разделяет время строки и высоту чтения. В `test1` время строки сокращено на 8 % при прежних 3396 строках. Вторым шагом добавляются строки до 3708. Пара `test3/test4` проверяет 15 % и 4020 строк. Выход остаётся UHD 3840×2160 с изменёнными пропорциями изображения.
* **Новые данные относительно главы 12.** README говорит об эмуляции. После публикации появились [тест 10 декабря](https://github.com/ArcaneLantern/zve10-open-gate-test/issues/1) и [тест 11 декабря](https://github.com/ArcaneLantern/zve10-open-gate-test/issues/2) на ZV-E10 2.03. В первом штатный режим работал, уже на `test1` и `test2` были мерцание и цветные полосы. Во втором сообщены сбой, перезапуск и отказ испытаний 1, 2 и 4. Ни один из этих отчётов не подтверждает 4100+.
* В ZVE10-Plugin название «5.1K/4.1K» относится к [окну 5064×3376 либо 4140×2760](https://github.com/nolan2628/ZVE10-Plugin/blob/07512df60e9c1f2a5ef437fa505661b7800c5eef/include/zvp_opengate.h#L39-L45). [Выбор режима](https://github.com/nolan2628/ZVE10-Plugin/blob/07512df60e9c1f2a5ef437fa505661b7800c5eef/src/zvp_opengate.c#L128-L137) включает только [четыре изменения пропорций ExlHelper](https://github.com/nolan2628/ZVE10-Plugin/blob/07512df60e9c1f2a5ef437fa505661b7800c5eef/src/zvp_opengate.c#L40-L57). В этой группе нет установки ширины кодируемого кадра 4100+. [Вопрос владельца №35](https://github.com/nolan2628/ZVE10-Plugin/issues/35) отдельно указывает на неизменное поле зрения.
* OpenGate Studio на ZV-E10 [отдельно изменяет выход, описатели, профили и комбинации режимов](https://github.com/jeromykovatana/opengate-studio/blob/edc620e8473d335d0dec5bce418898ef1d443690/src/zve10_203/gen_zve10_packs.py#L110-L172). В [физической паре C1340/C1339](https://github.com/jeromykovatana/opengate-studio/issues/1) 16 изменений в записи геометрии DFE остались в памяти, но оба файла имели 3840×2160, 16:9, время считывания в метаданных 40,461 мс и визуально одинаковое поле. Ограничение названо в [матрице проекта](https://github.com/jeromykovatana/opengate-studio/blob/edc620e8473d335d0dec5bce418898ef1d443690/README.md#L85).
* Для близкой Sony a6400 [AlphaPrism связывает заворот нижней части изображения](https://github.com/AlphaPrism-dev/prism-research/blob/475d1fb3384a9ee57b8efc64e042c1422a447ead/docs/OPEN_GATE_RESEARCH_HANDOFF.md#L27-L33) с оставшимся вертикальным шагом на 3376 вместо 4000 строк. У Z50 следует сравнивать все углы сетки с реальными границами входного кадра. Полезно проверить отдельно координаты семплирования, вычисленный размер сетки, область записи SL и видимую часть внутри неё. Из результатов Sony нельзя вывести значения коэффициентов Nikon.

## Что дало 4224×2816 у другой Sony

[На одной PAL ZV-E1 2.02](https://github.com/ArcaneLantern/zve1-open-gate-test/blob/6eb9a7e1662010cc68c02211e54166577d806102/README.md#L7-L16) авторы сообщают об успешном H.264 4:2:2 10 бит 25p. Из исходных 4240×2832 взят центр 4224×2816 с отступом восемь пикселей от каждой стороны. У Sony два блока масштабирования с требованием кратности 32 на часть ширины. [В описании профиля](https://github.com/ArcaneLantern/zve1-open-gate-test/blob/6eb9a7e1662010cc68c02211e54166577d806102/windows/tools/modding/designs/ogfile4224_zv_v1.json#L35-L45) выбраны два ядра кодера, как в штатных режимах выше 249 млн пикселей/с, [1408 строк на первое ядро и AVC Level 6](https://github.com/ArcaneLantern/zve1-open-gate-test/blob/6eb9a7e1662010cc68c02211e54166577d806102/windows/tools/modding/designs/ogfile4224_zv_v1.json#L2430-L2490). Из этого не следует наличие такой же пары ядер у EXPEED 6. На Sony при ширине более 4096 выявлено отдельное ограничение воспроизведения, хотя запись и декодирование на ПК возможны.

Ключевой результат относится к границам буферов. В одном варианте HD-разметка выходила за предел блока на 884 736 байт. В другом один из девяти кадров получал полосу снизу. От начала одной плоскости до конца её блока оставалось 14 057 472 байта при потребности 14 868 480. Авторы изменили расположение плоскостей. В [проверке геометрии](https://github.com/ArcaneLantern/zve1-open-gate-test/blob/6eb9a7e1662010cc68c02211e54166577d806102/contrib/zv-e1/pal4224/verify_libs.py#L229-L262) сравниваются сразу размер каждой плоскости, место до края её блока и число пригодных плоскостей. Формат 1,25 байта/пиксель и минимум восемь относятся только к этому примеру.

[У ZV-E10 II](https://github.com/ArcaneLantern/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/README.md#L90-L115) файл 5760×3840 получается увеличением изображения после входа 4336×2438. Так же у Nikon с неизменным [окном Guard 3988×2656](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s229-evidence/guard72/during.json) переход к выходу 4224×2816 потребует масштабирования. Для прироста реальной детализации следует отдельно подтвердить более широкий вход.

## Сравнение с Nikon

Для AVC использованы [пределы FFmpeg по Annex A](https://github.com/FFmpeg/FFmpeg/blob/28c10b376faf66b214fffc8c3d0ca6745db58580/libavcodec/h264_levels.c#L41-L43). Число макроблоков в прогрессивном кадре равно произведению ширины и высоты, каждую из которых делят на 16 и округляют вверх.

| Выход при 25p | Мпикс/с | Макроблоков/кадр | Макроблоков/с |
|---|---:|---:|---:|
| 3840×2160 | 207,360 | 32 400 | 810 000 |
| 3840×2560 | 245,760 | 38 400 | 960 000 |
| 3968×2560 | 253,952 | 39 680 | 992 000 |
| 3936×2624 | 258,202 | 40 344 | 1 008 600 |
| 4224×2816 | 297,370 | 46 464 | 1 161 600 |

По ffprobe DSC_0044 (`../emulator/reports/s229-evidence/guard72/camera.mov`) даёт AVC Level 5.1, 3840×2560, 25/1, 150 кадров. Уже превышено ограничение MaxFS 36 864 уровня 5.1/5.2. Guard укладывается в MaxMBPS 983 040 уровня 5.1, а 3968×2560 превышает его на 8960. Однако [S210 на 3936×2624](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s210-evidence/mid/stop-state.json) успел продвинуть счётчик до 30 при нулевой очереди на STOP. По одному пределу стандарта или значению из таблицы Sony диагностировать невозможность аппаратного кодирования нельзя.

### Что отличает замеры REC

Сопоставлены шесть журналов с полем `events.iip.pattern` до STOP. [Функция чтения флагов](../../tools/s174-tools/s214_stop.py#L12-L46) разыменовывает объект RTOS через его ID. Это снимки разных стадий с последовательным опросом.

| Журнал | Замеров | Глубина списка IIP | Значение флагов |
|---|---:|---:|---|
| [Guard 72 повтор](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s229-evidence/guard72-repeat/record.jsonl) | 14 | 6 | 0x20000000 |
| [3968c](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s229-evidence/3968c/record.jsonl) | 3 | 6 → 26 → 24 | 0x20000000 → 0x21000000 → 0x21000000 |
| [3984p](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s228-evidence/3984p-2/record.jsonl) | 7 | 17–64 | 0x21000000 |
| [4096p](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s228-evidence/4096p/record.jsonl) | 2 | 17–23 | 0x21000000 |
| [s4320](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s228-evidence/s4320/record.jsonl) | 1 | 15 | 0x21000000 |
| [4176 S214](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s214-evidence/take25/record.jsonl) | 1 | 20 | 0x65600000 |

Во всех 13 отсчётах при глубине 15–64 установлен бит 0x01000000. Во всех 15 отсчётах при глубине 6 он снят. Значения глубины между 6 и 15 здесь отсутствуют. Нельзя из этой выборки устанавливать порог.

Для исходного WI SHA-256 `11e4ec2479de6061ac94127063c8c6be94179c89a8d85e17549bec7c0fddd180` проверено статически в Thumb по базе 0x10020000.

1. Функция 0x100AB644 прибавляет к r0 константу 0xBDE7FBDF и сравнивает результат с 0x2C60. При входном r0=0x42183081 и младшем бите r1=1 ветка 0x100AB696…0x100AB6B2 увеличивает 0xC18908C8 и вызывает 0x10173180 с 0xC2333228 и масками 0x01000000, затем 0x40000000.
2. Участок 0x100B1FA4…0x100B1FE6 при остатке >1 и слове [r6+0x13C] ≠1 уменьшает счётчик без ожидания. В другой ветке вызывается 0x101731CA с маской 0x81000000 и аргументом 1000, затем 0x10173186 для очистки 0x01000000 и уменьшается тот же счётчик. Предшествующий выбор ветвей зависит от задания.
3. Бит сообщает об активности входных событий. Его присутствие не идентифицирует ошибку, конкретное устройство или причину очереди. [S182](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/S182-STATUS-RU.md) отдельно связывает остатки с пропуском заданий. Ценно сопоставить 0xC18908C8 и 0xC18908D4 с глубиной и выходом AVC на одном временном интервале. [В QEMU уже есть оба поля](../../tools/s174-tools/s174_trace.py#L46-L58). В [S180](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/S180-STATUS-RU.md) оба счётчика в Live View были нулевые. Из флага восстановить точное число событий нельзя.

### Покадровая проверка полос

По мотивам [диагностики Sony](https://github.com/ArcaneLantern/zve1-open-gate-test/blob/6eb9a7e1662010cc68c02211e54166577d806102/contrib/zv-e1/pal4224/check_clip_bands.py#L1-L6) отдельно проверил все кадры обоих физических MOV Nikon. Для каждого положения полосы вычислен контраст в плоскостях Y, U и V вдоль обеих осей. Сравнение проводится во времени с медианой этой же полосы. Всплеском считается отклонение более 8 + 10 MAD, где MAD есть медиана абсолютных отклонений. Размер полосы по яркости 16 пикселей, по цветности 8. Это эвристика поиска мелькающих дефектов. Движение может давать ложные срабатывания. Постоянную полосу или обрезку поля такой тест способен пропустить.

| MOV | Кадров | Различных SHA-256 прореженной Y | Шаг PTS | Повреждены по декодеру | Макс. отклонение | Кадров с выбросом |
|---|---:|---:|---|---:|---:|---:|
| DSC_0044 (`../emulator/reports/s229-evidence/guard72/camera.mov`) | 150 | 150 | 1/25 c | 0 | 1,403 | 0 |
| DSC_0045 (`../emulator/reports/s229-evidence/guard72-repeat/camera.mov`) | 99 | 99 | 1/25 c | 0 | 2,653 | 0 |

Контроль алгоритма на 45 синтетических кадрах. В каждой плоскости фон 120, нижние 160 строк Y и 80 U/V на каждом девятом кадре заполнены равномерным шумом 0…255, NumPy default_rng(229). Обнаружены ровно 4, 13, 22, 31, 40 при нумерации от нуля. Различие хешей подтверждает различие декодированных изображений, независимость всех экспозиций требует отдельной динамической мишени.

Повтор проверки выполняется в PyAV 19.1.0 и NumPy 2.5.5 с двумя путями к MOV в аргументах. Код рассчитан на 8-битный планарный 4:2:0 и стороны кадра, кратные 16.

```python
import av, numpy as np, hashlib, sys
for path in sys.argv[1:]:
    rows, digests, times, broken = [], set(), [], 0
    with av.open(path) as clip:
        stream = clip.streams.video[0]
        stream.codec_context.thread_count = 2
        for frame in clip.decode(video=0):
            times.append(frame.pts * frame.time_base)
            broken += frame.is_corrupt
            levels = []
            for i, p in enumerate(frame.planes):
                a = np.ndarray((p.height, p.width), np.uint8, buffer=p, strides=(p.line_size, 1))
                if i == 0:
                    digests.add(hashlib.sha256(a[::4, ::4].tobytes()).digest())
                for b in (a, a.T):
                    step = 8 if i == 0 else 4
                    strip = b[:, ::step].astype(np.int16)
                    contrast = np.abs(np.diff(strip, axis=1)).mean(axis=1)
                    band = 16 if i == 0 else 8
                    levels.extend(contrast.reshape(-1, band).mean(axis=1))
            rows.append(levels)
    matrix = np.array(rows)
    d = np.abs(matrix - np.median(matrix, axis=0))
    threshold = 8 + 10 * np.median(d, axis=0)
    print(path, len(times), len(digests), broken, set(np.diff(times)), round(float(d.max()), 3),
          np.where((d > threshold).any(axis=1))[0].tolist())
```

## Охват локальных материалов

Проверены списки файлов и целевые совпадения по Open Gate, размерам, частотам, кодированию и сенсору в архиве 22 ноября (`../mv10/sources/zve10-2026-11-22`) и локальных каталогах ZV-E10, BIONZ X, AlphaPrism, OpenGate Studio, Sony Open Gate Lab. В архиве учтены проекты chocotan, cokeenet, Markus-web, две папки dino2048, ivica00, jaluma, две папки nolan2628, qn06142, XiaoQAQ10086, ye-rm. Поиск в текущих версиях включал также ZVE10-Plugin, Looks, Custom LUT, Mods, Symbols и отдельные репозитории по ZV-E10 II. GPL Sony проверен выборочно по драйверу тактирования. Подробно изучены фрагменты кода и отчёты, на которые даны ссылки. Это целевой обзор, не построчный аудит всех деревьев. В архиве встречаются дубликаты и планы без аппаратного подтверждения. Например, архивные заметки о сенсоре (`../mv10/sources/AlphaPrism-dev_prism-research/research/zve10/docs/archive/sessions/OPENGATE_FINDINGS.md#L5-L9`) сами оговаривают отсутствие проверки 4K этим опытом. Ни машинный код, ни адреса, ни настройки частот Sony в Nikon не переносились.

