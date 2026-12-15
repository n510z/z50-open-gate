# A2-эмулятор: «картинка на входе → видеофайл на выходе» — ИТОГОВЫЙ ОТЧЁТ

Дата: 2026-11-24. Файл дописывается по шагам; версия помечена ниже.

**ВЕРСИЯ: v4 — ОТЧЁТ ЗАВЕРШЁН (после двух возобновлений по лимиту).**

Коротко, что доказано исполнением: (1) «настоящий QEMU → `gui-latest.ppm` → `emurec.py` → MP4» работает — 613 и
186 кадров, 720×480, но это экран, не видеотракт; (2) `mkscene.py` — 13/13; (3) регистры конфигурации кодера Z50
сняты в Unicorn; (4) модель регистра статуса — 45/45 на хосте; (5) `mp4build.py` — 5/5. **Сквозного пути
«картинка → кодер прошивки → MOV на карте» нет ни на одном уровне**; ближайший — план E.2.

## Статус артефактов (итог, v4)

| Артефакт | Запускался? | Результат |
|---|---|---|
| `src\mkscene.py` | ДА (selftest + сборка) | 13/13; сцена 41 753 600 Б за 0.69 с; см. G.1 |
| `src\emu_watch.py` — прогон 1 `out\emu\watch-boot-report.json` (с `Z50_LCD_SCANOUT_TEST=1`) | ДА | эмулятор: `completed`, 20 кадров PPM, питание 4 к 15 с, OSD к 25 с, стенка 175 с. **Рекордер убит мною по таймауту → `watch-boot.mp4` БЕЗ `moov`, не декодируется (262 192 Б) — битый, не удаляю.** Экран: развёрнут на 180°, диалог «Error. Turn camera off and then on again.», мигающий «Err». См. G.4 |
| `src\emu_watch.py` — контроль `out\emu\control-noscanout-report.json` (БЕЗ scanout-теста) | ДА | `completed`, 5 кадров PPM; **`gui-latest.ppm` пишется и без флага**; экран нормальной ориентации, без диалога (4800 не-чёрных пикселей), совпадает с эталоном S167 |
| `src\emu_watch.py` — прогон 2 `out\emu\watch-lcd-default-report.json` (штатный режим + REC на 68,4 с) | ДА | `completed`, 19 кадров PPM, стенка 143,7 с; клавиша REC: `edge true, press_copied true, release_copied true`. **Рекордер закрылся сам: `watch-lcd-default.mp4` — 613 кадров, 0 нечитаемых, 720×480, 20 к/с, 30,65 с, 135 175 Б; декодируется PyAV: h264 High, yuv420p, 613 кадров.** См. G.4 |
| `src\emu_watch.py` — прогон 3 `out\emu\watch-lcd-v3-report.json` (штатный режим + REC на 65,7 с, emurec v3 `--idle 20 --segment 10`) | ДА | `completed`, 18 кадров PPM, стенка 135,3 с; **9 частей `watch-lcd-v3-part001…009.mp4`, все читаются, 186 кадров**, 720×480, 9,30 с при 20 к/с. См. G.4 |
| [`src\find_calls.py`](../src/find_calls.py) (сканер Thumb-BL на numpy) | ДА | сверен с capstone на окне сериализатора: 46/46, 0 расхождений. См. G.5 |
| `out\enc\encoder-lab.json` — стенд проекта `encoder_geometry_lab.py` (Unicorn, стоковый EG) | ДА | 89 записей в блок 0x24070000, таблица регистров — см. G.2 |
| [`src\encmodel.h`](../src/encmodel.h) + [`src\encmodel_test.c`](../src/encmodel_test.c) — модель регистра статуса кодера 0x24070000 (У3, прототип 1) | ДА (хост, gcc 16.2 MSYS2, `-Wall -Wextra -Werror`) | **PASS: 45 checks, 0 failed**; заглушки не читают RAM и не кодируют. См. G.6 |
| [`src\mp4build.py`](../src/mp4build.py) — файл с заданной геометрией + проверка (У3, прототип 2) | ДА (PyAV/libx264) | **5 сценариев, все проверки проходят**: 3840×2560 High@51 без обрезки; 3240×2160 3:2; pasp 56:65; 1920×1080 High@41; контроль с полосами. См. G.7 |
| Патч-копия модели QEMU + diff | НЕТ | не сделано — план в E.2 |
| B.6 (z7 / z7ii / z62 — есть ли модель кодека) | ДА (точечный поиск) | ни в одном нет: 0 из 5, 0 из 79, 0 из 30 файлов. См. B.6 |

Все пути `emulator\…` ниже = `Z:\proshivka\emulator\emulator\…`, `docs\…` = `Z:\proshivka\emulator\docs\…`,
если не сказано иначе. Сокращение `v6-models.h` = [`emulator\qemu\nikon-z50-v6-models.h`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/qemu/nikon-z50-v6-models.h),
`frame-device.h` = [`emulator\qemu\nikon-z50-frame-device.h`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/qemu/nikon-z50-frame-device.h), `display.c` = [`emulator\qemu\nikon-z50-display.c`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/qemu/nikon-z50-display.c).

Метки доказательности, которые я использую:
- **[Исполнено]** — я запускал код и видел результат (числа приведены).
- **[Прочитано]** — утверждение взято из исходника/документа проекта; строка указана; сам не исполнял.
- **[План]** — не сделано и не проверено.

---

## A. Наш эмулятор: как идёт кадр и где он останавливается

### A.1 Как сейчас подаётся «картинка с сенсора»

Источников пикселей несколько, все — подмены (настоящего сенсора в модели нет):

| # | Источник | Где включается | Что это | Доказательство |
|---|---|---|---|---|
| И1 | Синтетический трапециевидный Bayer | всегда, когда работает frame-device без сцены | не картинка, а 4 линейных «пилы» по фазам Байера (`512+…`, `1024+…`, `640+…`, `&0x7ff` → `&0x0fff`); строки вне окна сенсора — нули | [Прочитано] `v6-models.h:730-759` (`z50_v6_synthesize_bayer_line`), вызов `frame-device.h:97-101` |
| И2 | **Файл сцены** `Z50_FRAME_SCENE` | `frame-device.h:245-255` (`z50_frame_init`) | ровно 5600×3728, LE16, 41 735 680 байт; строка берётся из файла, сцена центрируется в координатах считывания (`left=((5600-w)/2)&~1`, `top=((3728-h)/2)&~1`); **один статичный кадр на весь прогон** | [Прочитано] `frame-device.h:85-96` |
| И3 | Обвязка Python, строящая файл сцены | `session_z50.py:90-97` (`--frame-image`), `live_camera.py:23`, `boot_health.py:107` | фото → RGGB LE16 5600×3728, sRGB→линейное 12 бит; «CFA phase is hypothetical» | [Прочитано] `sensor_source.py:12-42` (`image_source`), `:34-35` (фазы), `:31-33` (LUT) |
| И4 | Наследованный ingress | `Z50_RAW_NATIVE0_TEST` (`sensor_source.py:66-76`) | 2780×932 LE16; «Его формат и аппаратный протокол Z50 **не подтверждены**» | [Прочитано] `README-RU.md:159-165` |
| И5 | `--preview-pattern` (`Z50_PREVIEW_PATTERN=1`) | `display.c:3424-3448` | анимированные цветные полосы пишутся прямо в NV16-буферы ЖК: «bypasses the sensor/ISP … never writes GUI buffers. It does not signal RAW capture or proprietary ISP completion» | [Прочитано] `display.c:3421-3423` |

`--lens-ack` (`Z50_EXMCU_LENS_ACK=1`, `display.c:1244-1296`) — это **не** источник картинки:
модель подтверждает только стартовые команды объектива 1/2 по каналу 13 («Acknowledgment means
transport completion, not lens motion or focus», `display.c:1264-1266`).

### A.2 Путь кадра в модели (сенсор → … → карта)

```
сенсор (SPI ch8, пакеты 0x81)                    v6-models.h:443-499 ; окно из рег. 0x0000 :413-419
  → регистры TG 0x20061200..0x290                  v6-models.h:704-711
  → регистры RAW 0x20068508/0C, 0x20069808/3C/50..6C   v6-models.h:713-728
  → RAW DMA в слот гостевой RAM + IRQ              frame-device.h:88-113   (z50_frame_transfer :51)
  → ресайзер T1/T2 (0x20069D00..0xEEC)             v6-models.h:762-779 (регистры), :1131 (run_frame)
      → packed RAW12 в слоты 0x20069A50..           frame-device.h:126-132
      → дамп resizer.raw12 (ОДИН раз, только со сценой)   frame-device.h:133-140
  → IMP0/IMP1 (0x20380000/0x203C0000)              ТОЛЬКО регистры и счётчики, пикселей нет
                                                    v6-models.h:1412-1513 ; done-биты лишь при
                                                    Z50_IMP_COMPLETION_BRIDGE=1  frame-device.h:147-156
  → «цепочка закрытия» (бухгалтерия)               frame-device.h:161-172 ; v6-models.h:1551-1660
  → вход кодера (пул YUV 0x2e)                     НЕ МОДЕЛИРУЕТСЯ
  → кодер H.264 (0x24070000)                       ТОЛЬКО чтение записанного (см. A.3)
  → контейнер MOV / файл на карте                  пишет прошивка; файла в прогоне не получено
```

Реально работающая часть (по документации стенда, сам не гонял): sensor packet → RAW DMA →
ресайзер: «В QEMU S54 передаёт 5600×3728 → 4000×2268 с различными кадрами» — `docs/EMULATOR-V11-README-RU.md:75-78`;
`native_pipeline_probe.py:54-56` включает `Z50_SENSOR_MODEL/Z50_FRAME_MODEL/Z50_RESIZER_MODEL`
и кадр 100 мс. Что не сделано — дословно из `docs/FIRMWARE-AND-EMULATOR-RU.md:11-12`:
«Полная обработка пикселей, очереди IMPMIPU и запуск job 0x100e215c/0x100e1718 ещё не воспроизведены»,
«Сквозная запись в эмуляторе пока отсутствует».

### A.3 Что моделирует кодер: реально кодирует или заглушка

**Заглушка, и она сама так себя называет.**

- `v6-models.h:1371-1373` (комментарий в коде): *«Codec register protocol and DMA destination are not
  established. The v8 byte generator was not H.264 and its successful completion/IRQ was fabricated.
  Keep opt-in readback for investigation; never assert encoded data or completion.»*
- `z50_v6_h264_synthesize_access_unit` (`v6-models.h:1374-1382`) — все аргументы `(void)`, `return 0`.
- `z50_v6_h264_access` (`v6-models.h:1384-1410`): запись → сохранить слово и напечатать
  `Z50_H264_UNMODELED … encoded=0 hypothesis=1`; чтение → вернуть записанное; статус `0x240704f0/0x4f4` → 0.
  Единственная «логика» — на записи в `0x24070e00` (0x8000|W) взводится бухгалтерия «цепочки закрытия» (`:1397-1405`).
- `z50_v6_encoder_set_geometry` (`v6-models.h:1536-1549`) пишет `0x24070e00 = 0x8000|W` и
  `0x24070c80` = число макроблоков; в журнале `bitstream_encoded=0`.
- Второй, разведочный регистровый файл — `display.c:387-416` под `Z50_H264_TRACE=1`; баннер
  `Z50_H264_TRACE_MODEL base=0x24070000 size=0x10000 retains_writes=1 encodes=0 discovery_only=1` (`display.c:404`).
- Заголовок Т5 в шапке файла (`v6-models.h:40`) всё ещё обещает «bitstream output» — это **не** реализовано.

Итог: выходного битстрима нет; IRQ кодера нет; DMA кодера нет; тактирование/сброс кодера не моделируются.

### A.4 Что происходит, когда прошивка начинает запись

Три разных входа в запись, ни один не даёт файла:

| Вход | Доходит до | Где встаёт | Доказательство |
|---|---|---|---|
| Кнопка REC штатным путём MCU (`rec_ui_probe.py`) | начальный экран видео нарисован, маска запрета **0x4000** (как на камере) | старт **отклонён** прошивкой: «значок REC перечёркнут, время "--m--s", внизу мигает "Err"». На карте прошивка сама создала `NIKON001.DSC`, `/DCIM`, `/NIKON/Z_50` — и ничего больше | [Прочитано] `Z:\proshivka\emulator\S167-STATUS-RU.md:44-53` |
| Прямая подача запроса в задачу MOVS_RM из отладчика (`record_probe.py`) | проверка старта принята → контейнер открыт → параметры кодера 144/120 или 180/150 Мбит/с → **стадия 2 «идёт запись»** | с таймером кадров: «прошивка остаётся в записи и ждёт кадров. … Кадров нет, поток не кодируется, MOV не пишется»; без трассы — останов на `Z50_LAB_UNMODELED read 0x240704f0 pc=0x102bed0c` | [Прочитано] `README-RU.md:256-275`, `:348-375`, `:419-420` |
| Через модуль рекордера (`--via recorder`) | маска запрета `0x801 → 0x810` после починки карты | остались биты `0x10` и `0x800`: «MOV не записан» | [Прочитано] `README-RU.md:543-546` |

Что видно на кодере в стадии 2 за 25 с — всего 20 обращений (`README-RU.md:390-394`):
чтение `+0x4f0`, запись `+0xc00 = 0x800`, `+0xc24 = 0x1ffeb0`, `+0x4fc = 0`, затем битовая установка
`+0x4f0: 0 → 8 → 0xa → 0xb → 0xf` — «похоже на включение тактирования и сброса подблоков, а не на ядро кодека».
Дальше прошивка опрашивает **`0x2016c010` (байт, бит 1) ×614, pc `0x1026931e`** — «назначение бита 1
(готовность кадра или данных?) не подтверждено» (`README-RU.md:410-413`).

Файлов NCD / MOV / MP4 / N-RAW в прогоне эмулятора нет ни в одном отчёте, который я читал.
Про SD-карту: SDHCI + драйвер SD + FAT в QEMU работают (прошивка сама пишет файлы, `README-RU.md:519-541`),
но «Это отдельно от успешного монтирования FAT и записи MOV» (`README-RU.md:153-157`).

### A.5 Блокирующие звенья (список, файл:строка)

| # | Звено | Файл:строка | Суть |
|---|---|---|---|
| Б1 | Автономный Live View не стартует → тракт захвата не настроен прошивкой | `README-RU.md:414-417`, `:705-714` | «тракт захвата (TG, матрица, RAW DMA, банки ISP) в QEMU не запущен»; без этого `Z50_RAW_INGRESS`/frame-device дают 0 передач |
| Б2 | Frame-device отдаёт кадры только при явной конфигурации | `frame-device.h:12-18` (`z50_frame_running`), `:60-61`, `:205-207` | нужно: модель + включённые гейты + настроенные сенсор/TG + известный период кадра, иначе `sensor_or_tg_unconfigured` / `cadence_unknown` |
| Б3 | Период кадра не выводится из TG | `frame-device.h:188-200` | «an unconfigured stream must not silently become 29.97 fps»; берётся `Z50_FRAME_PERIOD_NS` или таймер 10 гостя |
| Б4 | IMP0/IMP1: пиксельная обработка не реализована | `v6-models.h:1425-1426`, `:1460-1463`, `:1515-1517` | «Pixel transform is NOT modeled»; done-биты — только явный эксперимент `Z50_IMP_COMPLETION_BRIDGE=1` |
| Б5 | Финальный скейлер и вход кодера (пул YUV 0x2e) не моделируются | `v6-models.h:1533-1534`; `docs/AGENTS.md:1676-1679` | «The final ISP crop after IMP … is NOT applied here»; пул 0x2e = «the live encoder-input YUV pool [K]» на камере, в модели его никто не заполняет |
| Б6 | Кодер 0x24070000: нет протокола регистров, DMA, IRQ, битстрима | `v6-models.h:1371-1410`; `display.c:387-416` | см. A.3 |
| Б7 | Статус кодера `0x240704f0` = 0; тактирование/сброс (`+0x4f0`) не моделируются | `v6-models.h:1407`; `README-RU.md:390-394` | прошивка ждёт статус |
| Б8 | Прерывание `H264DINT` / события `ENCEVENT_H264BUFFER0/1_ENCODED` не моделируются | `README-RU.md:928-945` | «нужно найти MMIO и IRQ H.264-блока Z50: обработчик задачи H264DINT, регистры драйвера H264Driver и сервис кодека» |
| Б9 | Опрос `0x2016c010` бит 1 — модель с гипотезой | `v6-models.h:90-128`, `:1800-2000` (T10); `README-RU.md:410-413` | «bit1_semantics_unverified» |
| Б10 | Кнопка REC отклоняется до сервиса записи | `S167-STATUS-RU.md:55-59` | причина не найдена (кандидаты: расчёт оставшегося времени, данные объектива, «Err») |
| Б11 | Разрешение карты зависит от модели MCU | `README-RU.md:561-577` | событие `0x12` модулю CARD даёт `Z50_EXMCU_SYSTEM=1` со статусом «fields=zero hypothesis=1» |
| Б12 | Задача рекордера не создаётся при загрузке | `README-RU.md:251-254` | «Задача модуля рекордера … в QEMU не создана, поэтому запрос подаётся напрямую в MOVS_RM» |
| Б13 | Кадровый таймер кодировщика (канал 10) тактируется только гипотезой | `README-RU.md:354-365` | нужен `--timer-hz 50000000` (`Z50_TIMER_CLOCK0_HZ`), печатается `Z50_TIMER_HYPOTHESIS` |

Порядок барьеров, который ставит сам проект (`README-RU.md:627-636`, «Что нужно для MOV в эмуляторе»):
1) готовность карты; 2) ядро H.264 — «регистры ядра пока не найдены, 0x24070000 — только тактирование и сброс»;
3) источник кадров; 4) кодирование x264 на хосте и выдача буферов 0/1 с прерыванием.

### A.6 Как получить кадры из эмулятора наружу

| Способ | Что даёт | Где | Ограничение |
|---|---|---|---|
| В1 | `gui-latest.ppm` — кадр ЖК 720×480 (камера-раскладка: оверлей + живая вставка NV12) | `display.c:3298-3372`, запись `:3350-3363`; нужен `Z50_LCD_SCANOUT_TEST=1` (`display.c:3382`) и `Z50_FRAME_DIR` (обвязка ставит всегда, `session_z50.py:76`) | файл **перезаписывается** на каждом scanout; на Z: бывают `OSError 22`, нужен локальный диск; это экран, а не видеотракт |
| В2 | `resizer.raw12` — выход ресайзера (packed RAW12, напр. 4000×2268, stride 6000) | `frame-device.h:133-140` | один раз за прогон, только с файлом сцены; без второй фиксации в модели последовательность не снять |
| В3 | чтение гостевой RAM через gdbstub | `session.remote.memory(addr, n)` — `frame_dma_probe.py:103` | произвольные адреса (слоты RAW/ресайзера/пула кодера) — вручную по логу `Z50_FRAME_DMA … raw=0x… output=0x…` |
| В4 | счётчики и адреса DMA в журнале | `devices.log`: `Z50_FRAME_DMA seq=… raw=0x… output=0x…` (`frame-device.h:178-182`) | диагностика, не пиксели |

---

## B. Чужие эмуляторы: как у них устроена запись

### B.1 RdWing — z63patch (Z6III, EXPEED 7) и z8-qemu

**Что утверждает автор (дословно):**
- `RdWing_z63patch\README.md:50`: «Selection, live view and AF work; **a short 3:2 test clip has the correct size
  information**».
- `README.md:51`: «the emulator can't record ProRes»; `docs\features\prores-grades.md:31`: «The emulator can't produce
  ProRes files yet, not even with stock firmware at HQ, so no recorded file has been checked.»
- `README.md:52`: «**Test recordings set Nikon's encoder to the chosen bitrate** (checked at 100% and 60%)»;
  `docs\features\h265-quality.md:31`: «Recordings at 100% and 60%, with Nikon's encoder set to the chosen bitrate and
  every file decoding cleanly»; и тут же `:37-38`: «Real output bitrates and picture quality on a camera» — неизвестны.
- `README.md:140`: «All screenshots come from the emulator. **The colour bars are its stand-in for the image sensor.**»
- `docs\features\open-gate.md:55-61`: «A short 6K 3:2 test clip with **6048x4032 size information in the file**»;
  «**The emulator stands in for the image sensor and the RAW encoder, so it can't judge the picture itself.**»;
  «Whether the real sensor and RAW encoder accept full-height readout at video frame rates … only a camera can answer it.»
- `docs\features\nraw-quality.md:32-34`: «Emulator recordings at all four tiers, with each file closing correctly and the
  camera returning to standby»; «The emulator stands in for the RAW encoder, so picture quality can't be judged.»

**Механика (по исходникам публичного z8-qemu, клон в `a2-emulator\ext\RdWing_z8-qemu`, коммит d50b07d):**

1. *Сенсор.* `tools\make_cmos.py` (21 строка): 8 цветных полос × вертикальный рамп яркости (`:8-12`),
   гамма sRGB → линейное (`:16`), RGGB 12 бит 640×480 для live view или 14 бит 8256×5504 для съёмки,
   заголовок `NZ9RAW1` (`:14`, `:18-19`).
2. *Кодек Nikon не исполняется.* Вместо него — «Authored functional Wave5-compatible HEVC/AVC device» на
   `0x16010000` (`qemu\nikon-z8-wave5.h:1-9`): *«The compatible 5210 identity is an explicit virtual profile, not
   measured Nikon silicon. Original microcode execution is required by default and is not available. Explicit
   diagnostic mode: actual input RAM -> x265 -> actual output RAM.»*
3. *Протокол — как у настоящих Wave5*: INIT(1) `:638-668` (DMA кода проверяется, но исполнение микрокода
   отсутствует: «original VPU instruction core unavailable» `:659-664`); CREATE(8) `:672-689`; SET_PARAM(0x200)
   `:690-727` (размер, частота, глубина, crop, GOP, level/tier); SET_FB(0x80) `:728-732`; **ENC_PIC(0x100)** `:733-787`;
   QUERY(0x4000) `:788-849` (версия `0x574c3556`/`0x5210`, требования, результаты кадра).
4. *Кадр забирается из гостевой RAM*: `wave5_snapshot` `:252-337` читает плоскости Y/U/V по адресам из регистров
   источника (0x148/0x14C/0x150, шаг 0x154, формат 0x158), распаковывает 8/10 бит, NV12/NV21/planar.
5. *Кодирует хост*: `wave5_encode_worker` `:206-217` → `wl_hevc_picture` (`qemu\nikon-wave5-codec.h:179-234`),
   x265 `ultrafast`+`zerolatency` (`:49`), без B-кадров (`:60`), **`p->rc.rfConstant = 18`** (`:72`); x264 — то же
   (`:96`, `:108`, `:116`), crop поверхностей через `crop_rect` (`:101-104`).
6. *Битстрим кладётся в гостевую RAM*, пишутся длины заголовков AUD/VPS/SPS/PPS (`wave5_report` `:191-204`),
   ставятся регистры результата и поднимается IRQ (`wave5_tick` `:219-250`, `wave5_complete(w,1U<<8)` `:240`).
   Ошибка кодера — «a failed command, never a zero-byte successful picture» (`:241-248`).
7. *Контейнер и файл пишет прошивка* на виртуальную карту exFAT/NVMe; хост лишь создаёт образ карты и извлекает
   файл после остановки: «After the owned emulator has stopped, inspect and extract the actual guest file»
   (`docs\capture.md:35-37`, инструменты `tools\extract_card_file.py`, `inspect_card_volume.py`, `virtual_recording_card.py`).
8. *Проверки записи* — отдельные явные флаги: `--experimental-shared221 --experimental-boundary-inputs
   --experimental-sensor-source-clock --experimental-yuv-channels --experimental-movie-selector16
   --experimental-movie-selector10` (`tools\movie_inputs.py:1-38`; «Declared recording-preparation
   selector10=index1; … not factory coefficients»), затем `--replay` сценария кнопок и разбор карты.

**Что из этого важно для нас:**
- Контейнер собирает **прошивка**; эмулятор подменяет только VPU. Это в точности наш уровень «У3».
- Битрейт в публичной модели **не используется** (фиксированный CRF 18) → фраза «encoder set to the chosen bitrate»
  может означать только проверку параметров, которые прошивка **передала** кодеру, а не битрейт файла.
  Проверить нельзя: эмулятор Z6III закрыт (`docs\z63-backport.md:3-6` — «private RdWing/z63-qemu … repository access required»).
- Open gate у них проверен только как **размерная информация в файле** (N-RAW), не как картинка.
- `docs\z63-backport.md:184-186` (Z8): «Movie input is functional 4,140×2,344 Bayer with a simplified 1920×1080
  ISP output. **A 2160p30 UI label does not establish 4K recording.**»; `:247-249`: «Encoded recording … remain open».

**Как патч правит запись** (`RdWing_z63patch\native\arm_time\groups\open_gate_rec.c`): пост-фиксы на вызовах
штатных функций (`:14-20`), правят только то, что штатная функция уже записала, и только если там штатное значение
данного пути: заголовок NRAW (кодированные строки, `:55-66`), высота NCTG `:153-170`, proxy main-size `:172-186`,
crop tag `:188-208`, proxy SPS `:210-228`. Битрейт H.265: `native\h265_quality.c:17-28` — `row[7]` умножается на
100/60/45/30/20 %.

### B.2 abaeyens qemu-expeed (Z6II, EXPEED 6) — **самый близкий к нам**

`Z:\proshivka\mv10\sources\abaeyens_qemu-expeed`, коммит 0d8476d. Статус автора `README.md:51`:
«video recording | **partially, file has empty frames**»; `:46` «video live view | partially, has flickering».

**Там есть модель кодера H.264 для того же блока `0x24070000`** — `qemu\expeed6_h264.c` (519 строк):
`/* The Expeed 6 H.264 encoder at 0x24070000 … register file, interrupt side and the access units it writes */` (`:1-4`).

Регистры по этой модели (`:15-24`, `:247-352`):

| Регистр | Роль по abaeyens | Наша трасса Z50 (README-RU.md:390-394) | Совпадает? |
|---|---|---|---|
| `0x4f0` | не описан | чтение; биты 0→8→0xa→0xb→0xf | у нас «тактирование/сброс» |
| `0x438/0x43c` | индекс / адрес входной плоскости (64 записи, пары Y/C) | — | проверить по драйверу Z50 |
| `0x470/0x474` (`0x490`) | адреса банков 0/1 битстрима | — | — |
| `0x494/0x49c` | размеры банков | — | — |
| `0x4b0/0x4b4`, `0x4c4/0x4c8` | кольцо дескрипторов NAL (адреса, размеры) | — | — |
| `0xc00` | **команда** (0x2000 = конец) | запись `0x800` | тот же регистр, другое значение |
| `0xc24` | **маска прерываний** | запись `0x1ffeb0` | да, похоже на маску |
| `0xc28` | статус | — | — |
| `0xc30` | подтверждение статуса (W1C) | — | — |
| `0x454` | пуск (1) / стоп (2) | — | — |
| `0x4fc` | бит 0x1000 → статус конца 0x8000 | запись 0 | тот же регистр |
| `0x440` | бит 0 = старт последовательности | — | — |
| `0xe10` | GOP | — | — |
| `0x4ac` | смещение в банке на конце | — | — |
| `0xea4` | число NAL | — | — |
| GIC IRQ | 110 | у нас «H264DINT», номер не найден | — |

Кодирует **не x264, а собственный писатель битстрима**: SPS High@4.0 1920×1080 (`:140-167`), PPS (`:169-187`),
IDR = макроблоки **I_PCM** (сырые 16×16 из входной плоскости, `:213-231`), P-кадры = `mb_skip_run` на весь кадр
(`:208-211`), т.е. «повтор предыдущего». Если входные адреса не зарегистрированы — кадры пустые (`:302-309`).
Отсюда и «file has empty frames».

Как туда попадают кадры: MIPU `0x20380000` (`qemu\expeed6_mipu.c:1-2` — тот же адрес, что наш IMP0) выполняет
«job» из регистров → плоскости Y/C (`expeed6_mipu.c:237-250`); IIP выдаёт выход только в зарегистрированные
плоскости кодера (`expeed6_iip.c:124` `only_enc`). Сцена — из NEF через `scripts\fe_raw.py` → `EXPEED_SCENE`;
запись включается `REC=1` → `EXPEED_H264=fe EXPEED_H264_ENCODE=1` (`scripts\emu\run_emulator.sh:97-101`).

**Оговорка (обязательно):** модель abaeyens сделана по прошивке **Z6II** (EG1850), а не Z50 (EG1630).
Совпадение базового адреса и роли `0xc24`/`0xc00`/`0x4fc` — сильная подсказка, но **не доказательство** для Z50:
каждый регистр надо сверить с драйвером Z50 (`0x102bec../0x102bed..`), лучше исполнением.

### B.3 WonderLantern

- `WonderLantern_z8-qemu` — тот же код, что форк RdWing (README одинаковые), т.е. Wave5-подмена кодека
  (`qemu\nikon-z8-wave5.h`, `nikon-wave5-codec.h`); RAW/JPEG/PCIe-NVMe — от Z9.
- `WonderLantern_z30-qemu` (наш upstream): «Physical CMOS protocols, proprietary Nikon ISP, AF/PDAF and
  **photo/movie recording are outside the supported scope**» (`README.md:18`). Что есть: «RAW browser mode
  transfers generated or user-supplied synthetic Bayer input through the functional ISP into original LCD scanout»
  (`README.md:15`); размеры входов `raw_lcd.py --raw 1884×1330 LE-u16 (pitch 3776) --ingress 1398×932 packed12
  (pitch 2112)` (`README.md:76`); кадр ЖК — `gui-latest.ppm` → PNG (`wonder-lantern-z30\docs\ui-qemu.md:196`).
- `wonder-lantern-z30\docs\sensor-readout-locating.md:7-16`: режим считывания Z30 — в модуле EX (Cortex-M), не в EG.

### B.4 cqkking Ricoh GR IV «4K mod» (Milbeaut SC2000a / M10V)

Эмулятора там **нет**. Проверка — статические наборы на бинарнике + съёмка на настоящей камере:
«All 8 automated verification suites pass with 100% integrity» (`cqkking_ricoh-gr4-4k-mod\docs\FEAT_4K_VIDEO.md:245-272`:
топология DTB, jump table, MovieRecordTable, дескрипторы ресайзера, VDI-аллокатор, diff патча, VUI, `colr`).
Unicorn/эмулятора в документах этого репозитория я не нашёл.

Два урока, напрямую про нашу задачу:
- `RELEASE_NOTES_v1.5.5.md:11-19`: «videos were recorded at nominal 3072×1728 in QuickTime metadata, but …
  **no significant improvement in fine optical resolving power**» — сенсор оставался в биннинге 1080p,
  тракт просто растягивал. Метаданные ≠ реальные детали (то же, что наш S59/S60).
- `RELEASE_NOTES_v1.5.4.md:11-20`: зависание на старте записи из-за рассогласования таблицы макроблоков VPU
  и подменённого блока диспетчеризации — «two-point pipeline collision».

(Расхождение, которое я не разрешал: план a2b §3.1 называет GR IV «не тот кремний»; сам cqkking пишет
«Socionext SC2000a (Milbeaut M10V)» — семья та же (Milbeaut), экземпляр другой. Не проверял.)

### B.5 Прочие (кратко, для полноты)

- `LuoStickmin_D850-QEMU\README.en.md:28`: «Out of scope: CMOS/ISP/storage/UI emulation»; D780 `README.md:106`
  «不渲染 framebuffer»; D750 `README.en.md:75` «LCD scanout/dump pipeline ✅ … → PPM», `:255` «**host-written test
  card**, not firmware UI». Никакой записи видео.
- `bionz-x-research` (Sony a6400): `README.md:119-120` — «Sensor feeder unwired», USB DWC3 — opt-in, только EP0.

**B.6. Есть ли модель кодека/записи в остальных эмуляторах источников** [Прочитано, точечный поиск]

Поиск по словам `h264|hevc|wave5|x264|x265` (по границе слова) по файлам моделей:

| Репозиторий ([`Z:\proshivka\mv10\sources\`](../../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md)) | Файлов моделей | Файлов с кодеком | Что сказано о записи |
|---|---|---|---|
| `WonderLantern_z7-qemu` (`qemu\nikon-z7-lab.c` 168 КБ; `n3therlands_z7-qemu` — те же файлы) | 5 | **0** | `README.md:41`: «Outside the verified scope: … photo/movie recording» |
| `nightglasses_z7ii-qemu` (`hw\nikon\devices\*.c`) | 79 | **0** по `h264/hevc/x264/x265` (1 файл содержит слово encoder/bitstream — не кодек видео) | `README.md:3`: «diagnostic QEMU machine for unchanged Nikon Z7II C1.70 firmware components»; `:174-177`: «movie-input profile … distinct photo/movie startup boundaries» |
| `new-Beginner_nikon-z62-qemu` (= `new-Beginner_nikon-z62-qemu`, `qemu\`) | 30 | **0** | модели контроллера STM32 (`nikon-z72-controller-*`), ЖК, графика |
| `z6-qemu-ref` (`nikon-z6.c`) | 1 | **0** | — |
| `xiaoqingfeng0526_z62-qemu-lab` (патчи QEMU) | — | — | `README.md:74`: «Take a photo, record video, run live view … **No.** The sensor, lens and image accelerator data paths are not modelled; CVP requests are accepted and then never answered» |
| `Fly-beep-256_z62_qemu` | — | по README — таблицы деталей платы | не проверял по коду |

Вывод: на EXPEED 6 модель кодера есть **только у abaeyens** (B.2); на EXPEED 7 «запись» есть у WonderLantern
(z8/z9/zr) и RdWing (форк) через подмену VPU (B.1).

---

## C. Сделанное координатором (не мной; привожу как есть)

[`Z:\proshivka\isledovania\2026-11-24-socionext-lcd\main\emu-video\emurec.py`](../../main/emu-video/emurec.py) — хост-рекордер (PyAV 19.0.2 /
libx264): режимы `--selftest`, `--watch <gui-latest.ppm>`, `--seq`, `--pipe`. Версия v3 (16:19): кадром считается
**содержимое** файла (не mtime+размер), `--idle S` (закончить самому после паузы), `--segment S` (закрывать файл
каждые S секунд), `--frag`, ничего не перезаписывает. Его журналы (читал, сам отдельно не запускал):
`main\emu-video\out\TEST-LOG-RU.txt` (v1: selftest 30/30; watch 25 кадров в симуляции; pipe 10/10;
«NOT tested: against the real QEMU scanout file») и `TEST-LOG-v3-RU.txt` (selftest 30/30 обычный и
фрагментированный; `--idle` 10/10; kill -9 с `--segment`: две части читаются, контроль без сегментов не читается).
Сводка — [`Z:\proshivka\mv10\docs\47-SOCIONEXT-ECOSYSTEM-DOCS-OPENGATE-EMU-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/47-SOCIONEXT-ECOSYSTEM-DOCS-OPENGATE-EMU-RU.md) §7.

Мой вклад поверх него — драйвер `src\emu_watch.py`, который запускает настоящий QEMU и этот рекордер вместе
(раздел G.4): v1 рекордера дала 613 кадров (прогон 2), v3 — 186 кадров в 9 частях (прогон 3). Папку
`main\emu-video` я не менял. [Прочитано + Исполнено через emu_watch.py]

---

## D. Уровни У1–У4: статус

| Уровень | Суть | Статус на v3 |
|---|---|---|
| **У1** | «Внешняя запись»: кадры экрана/фреймбуфера → MP4 на хосте, без модели кодера | **РАБОТАЕТ на настоящем QEMU** (G.4): штатный режим → `gui-latest.ppm` → `emurec.py` → MP4; 613 кадров (v1) и 186 кадров в 9 частях (v3), 720×480, всё читается. Это кадры **экрана**, не видеотракта: сенсор и кодер в этих прогонах не запускались (`frame_dma_transfers 0`) |
| **У2** | «Впрыск кадров»: картинка/RAW на вход сенсора | **Инструмент готов и проверен** — `src\mkscene.py`, 13/13 + сборка с разметкой (G.1). В сам эмулятор сцена в этом раунде **не подавалась**. Видео-вход (последовательность кадров) штатная модель не читает: один файл на весь прогон (`frame-device.h:245-255`) — нужна правка-копия [План] |
| **У3** | Модель кодера «прозрачный проход»: прошивка стартует, хост кодирует, прошивка сама пишет MOV | **Исполнены 4 куска**: таблица регистров Z50 (G.2), сканер вызовов драйвера (G.5), модель регистра статуса + тест 45/45 (G.6), сборщик и «измеритель» файла 5/5 (G.7). **Не сделано**: разбор протокола управления драйвера Z50, подключение модели к QEMU, забор кадра из гостевой RAM, кодирование из модели, файл от прошивки на карте. План — раздел E |
| **У4** | Честная модель H.264/HEVC-регистров | не начинался; за пределами этого раунда |

Промежуточный уровень, который я предлагаю добавить, — **У1.5** (эмулятор отдаёт кадры ресайзера, хост делает
помеченную «заглушку ISP» и кодирует): даёт видео-прогон геометрии open gate раньше У3. См. E.3.

---

## E. Что нужно, чтобы «картинка внутрь → видеофайл наружу» шло через прошивку

### E.1 Как это решено у RdWing (ответ на вопрос «что моделируется вместо кодека и как файл попадает на карту»)

**Вместо кодека Nikon** — «Authored functional Wave5-compatible HEVC/AVC device» на `0x16010000`
(`ext\RdWing_z8-qemu\qemu\nikon-z8-wave5.h:1-9`): модель принимает команды настоящего протокола Wave5
(INIT / CREATE / SET_PARAM / SET_FB / ENC_PIC / QUERY, `:621-860`), на ENC_PIC забирает плоскости YUV из гостевой
RAM (`wave5_snapshot`, `:252-337`), кодирует их x265/x264 на хосте (`nikon-wave5-codec.h:179-234`), кладёт битстрим
обратно в гостевую RAM, заполняет регистры результата и поднимает IRQ (`wave5_tick`, `:219-250`). Микрокод VPU
не исполняется: «Original VPU instruction core unavailable» (`:659-664`); ошибка кодера — отказ, не пустой кадр.
**Драйвер кодека, мультиплексор и файловую систему исполняет сама прошивка** — без изменений.

**Виртуальная карта** (`tools\virtual_recording_card.py`): хост создаёт только ПУСТОЙ образ и ничего на него не кладёт.
`create()` (`:89-140`): на Windows отказывает («Use macOS, Linux or a Linux WSL distribution», `:91`); 128 МиБ «blank»
или 8192 МиБ «exfat» (`:94`); exFAT форматируется штатной утилитой (`:70-78`), правится контрольная сумма boot-области
(`:104-114`), проверяется `fsck -n` (`:115-116`), MBR с типом раздела 7 (`:117-119`), разреженное копирование со
сверкой SHA (`:121-134`); в описании образа прямо стоит `camera_files_supplied=False`,
`physical_card_identity_verified=False` (`:96-98`). `audit()` после выхода QEMU (`:143-173`): «This checks filesystem
integrity, not capture or codec correctness», результат `capture_verified=False, codec_verified=False`.
Файлы извлекает отдельный инструмент после остановки эмулятора (`tools\extract_card_file.py`, `docs\capture.md:35-44`).
**То есть «готовый файл на виртуальной карте» пишет прошивка; эмулятор лишь подключает пустой диск и потом читает.**

Для Z50 аналог уже есть: `create_sd.py` (FAT32 512 МиБ / 4 ГиБ), SDHCI с `snapshot=on`, прошивка сама создаёт файлы
(README-RU.md:519-541: `NIKON001.DSC`, `/DCIM`, `/NIKON/Z_50`); одноразовая копия карты `--sd-writable-copy`
(`:533-541`), список `fat_list.entries`, фиксация `Session.commit_card_snapshot` (`session_z50.py:255-270`).
Недостаёт не карта, а всё, что до неё.

### E.2 План У3 для Z50 — по шагам, с файлами/строками и критериями готовности

| Шаг | Что делать | Где (файл:строка) | Критерий готовности | Статус |
|---|---|---|---|---|
| 1. Протокол драйвера | дизассемблировать 8 мест чтения через обёртку `0x102BF616` и 19 мест read-modify-write через `0x102BF62C` (адреса даёт [`src\find_calls.py`](../src/find_calls.py)): выписать смещения и маски статуса; найти номер прерывания задачи `H264DINT` (имя около `0x11E0C44C`, README-RU.md:934-935); снять трассу блока за запись | `README-RU.md:349-352, 403` (`record_probe.py --timer-hz … --h264-trace`); клей IRQ — `display.c:395` (там стоит 106, не подтверждено; у abaeyens 110 — `expeed6_h264.c:18`) | таблица «регистр → роль» с классом [S]/[QEMU-трасса]; каждое неразобранное — явно unknown | не сделано |
| 2. Модель регистра | подключить [`src\encmodel.h`](../src/encmodel.h) к `z50_v6_h264_access`: чтение → `z50e_read`, запись → `z50e_write` (сохранив строку `Z50_H264_UNMODELED … encoded=0` для неразобранных); IRQ по `z50e_irq_level()` | `v6-models.h:1384-1410`; `display.c:387-398`. Канонический источник — [`emulator\models\nikon-z50-v6-models.h`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/models/nikon-z50-v6-models.h) (генератор [`prepare_z50.py`](../../../../from-c-desktop/emulator/emulator/prepare_z50.py) копирует его в `qemu\`), поэтому правка — только КОПИЯ в `a2-emulator\src\patched\` + diff | хост-тест (есть: `encmodel_test`, 45/45) + прошивка проходит точку `Z50_LAB_UNMODELED read 0x240704f0` (README-RU.md:372) | ядро и тест есть; в модель не встроено, diff не сделан |
| 3. Кадр из гостевой RAM | `pick_frame` в клее: таблица пулов `0xC1F1DBE4` (запись 0x68: [1] base, [2] размер пула, [3] слот, [9]/[10] дескрипторы в работе, [11] счётчик), пул `0x2e` (4K слот `0xFD2000`); чтение `cpu_physical_memory_read` так же, как читает scanout | `Z:\proshivka\emulator\AGENTS.md:151-152, 158-162`; `docs\AGENTS.md:1676-1679`; образец чтения — `display.c:3320-3324`; формат плоскостей сверить с дескрипторами `0x101271C4` и `0x10127B68` (`AGENTS.md:719-720, 774-776`) | кадр из слота совпадает с поданной сценой по контрольной метке. **Сегодня пул никто не заполняет** (Б5) — нужен мост «ресайзер → YUV» с пометкой «заглушка» | не сделано |
| 4. Кодирование на хосте | рабочий поток libx264 (по образцу `wave5_encode_worker`, `nikon-z8-wave5.h:206-217`); битстрим в банки гостя, дескрипторы NAL, статус и IRQ через `z50e_tick`; параметры из регистров: W/H `+0xE00/+0xE04`, GOP `+0xE10`, профиль/уровень `+0xE30/+0xE34`, частота `+0xE0C` (G.2); High-профиль — только с CABAC/8x8 (G.7) | банки и кольцо у Z6II: `+0x470/+0x474/+0x490`, `+0x494/+0x49C`, `+0x4B0…` (`expeed6_h264.c:249-252`); **для Z50 неизвестны — шаг 1** | нет остановок на необработанных регистрах; «закодировано» = «получено кадров»; каждая гипотеза в журнале | не сделано |
| 5. Файл на карте | прошивка сама пишет MOV (MOVFS → FAT → SDHCI); хост после остановки снимает копию карты, извлекает файл и подаёт в `src\mp4build.py verify --plan` | `README-RU.md:205-256` (путь записи), `:519-541` (карта); мультиплексор прошивки — AGENTS.md:640-656 | файл закрыт (есть `moov`), декодируется, поля = плану a2b §7 (измеритель готов — G.7) | не сделано |
| 6. Закрытие файла | цепочка S89–S93: бит 6 статуса ISP → `0x2240` → задание JPEG-превью → событие `0x40` → `moov` | `docs\OPEN-GATE-STATUS-20261104-RU.md:87-96`; в модели это только бухгалтерия — `v6-models.h:1551-1660` | пока задание JPEG не исполняется, честный исход — «файл не закрыт (state=2)», как на камере в S89; **подменять успехом нельзя** | не сделано |

Правило «не превращать неизвестную периферию в заглушку» соблюдается так: у каждого регистра класс
доказательства; неизвестная команда не исполняется; нет кадра — нет ни статуса, ни IRQ; исходы «отклонено /
неизвестно / ошибка эмуляции» раздельно (AGENTS.md:14-17).

### E.3 Что можно получить раньше У3: уровень У1.5

Эмулятор отдаёт кадры **ресайзера** (packed RAW12), хост делает «заглушку ISP» (демозаика + масштаб) и кодирует;
геометрия берётся из регистров прогона (T1/T2 `0x20069D00…EEC`, размер кодера `0x24070E00/E04`). Для этого нужно:
(а) правка-копия `frame-device.h:133-140` — дамп **каждого** кадра, а не одного; (б) последовательность сцен
(`mkscene.py seq`) вместо одного файла (`frame-device.h:245-255`). Выход помечается «host ISP stand-in, не модель
ISP Nikon». Это даёт видео-прогон геометрии open gate (что обрезано, где полосы, где фазовые строки), но **не**
проверяет кодер и мультиплексор прошивки.

### E.4 Решения, которые нужны от владельца проекта

1. Разрешение на правку модели/генератора для шагов 2–4 (или отдельная ветка) — сам я в проект ничего не вносил.
2. Снимок обращений к `0x2407xxxx` с настоящей камеры за запись: блока нет в FEE-белом списке
   ([`docs\AGENTS.md`](../../../../from-c-desktop/emulator/docs/AGENTS.md), S112 «P1 NEGATIVE RESULT»). Без него шаг 1 остаётся статикой.
3. Приоритет: У1.5 (быстро, проверка геометрии) или У3 (долго, честная прошивка).

## F. Лакуны — честно

1. **Бинарник QEMU не равен исходнику оверлея** (provenance: `binary_matches_build_manifest False`,
   `source_matches_build_manifest False`). Все ссылки `display.c:…` — по исходнику; что исполняется в бинарнике,
   я не сверял. Доказанное расхождение: без `Z50_LCD_SCANOUT_TEST` бинарник пишет `gui-latest.ppm`, а в исходнике
   модель без флага выходит сразу.
2. **Сцена в эмулятор не подавалась.** `mkscene.py` проверен только на хосте. Фаза RGGB и начало эффективной
   области (16,8) — гипотезы. Движущегося входа нет: модель читает один файл.
3. **Протокол управления кодером Z50 не разобран**: смысл `+0xC00 = 0x800`, номер прерывания, регистры входного
   буфера YUV, банков битстрима и кольца NAL — неизвестны. Мой сканер вызовов — грубый (наивное отслеживание r0/r1).
4. **`encmodel.h` не подключён к QEMU и не кодирует**; статусы и IRQ — гипотезы из модели Z6II (другая прошивка).
5. **`mp4build.py`** собирает файл libavformat/libx264, а не прошивка Z50; кадры синтетические.
6. **RdWing z63patch**: эмулятор Z6III закрыт; «encoder set to the chosen bitrate» проверить нельзя; в публичной
   модели Wave5 битрейт не используется (фиксированный CRF 18). Open gate у них проверен как размерная информация
   в N-RAW-файле, не как картинка.
7. **Видео с экрана** — 720×480, без живого вида; частота записи — темп изменений файла, не кадров эмулятора.
   С `Z50_LCD_SCANOUT_TEST=1` прошивка показывает диалог ошибки и кадр повёрнут (модель не пассивна).
8. **Числа разметки** (16:9 292…3420, фазовые строки 285+12k, рецепт D 35…3752) взяты из документов проекта, в этом
   раунде с железа не проверялись.
9. **Не сделано**: патч-копии модели и diff; разбор 8 чтений статуса; У4; B.6 по `Fly-beep-256_z62_qemu` и
   `xiaoqingfeng0526_z62-qemu-lab` — только по README.
10. **cqkking**: в документах репозитория Unicorn/эмулятора не нашёл (в задании он упоминался). Расхождение
    «M10V» (cqkking) против «не тот кремний» (a2b §3.1) не разрешал.
11. **Процедура**: два тяжёлых поиска по сетевому диску повисли и были остановлены мной; один запуск эмулятора
    сорвался на старте (моя ошибка с кодировкой `tasklist`), один видеофайл остался без `moov` (моя ошибка:
    рекордер был снят). Ничего не удалялось; в чужих папках не менялось ни байта.
    Проверено в конце работы (`find -maxdepth 1 -newermt "2026-11-24 07:00"`): в `emulator\emulator\__pycache__`,
    `emulator\upstream\z30-qemu\tools\__pycache__`, `emulator\tools\__pycache__`,
    `…\wonder-lantern-z30\src\z30_extensions\__pycache__`, `emulator\hardware-inputs`, `emulator\.local` — 0 изменённых
    записей; новейшее в `.local` — 06:21 (до начала моей работы). `main\emu-video` не трогал.
    В моей папке остался `src\__pycache__\mkscene.cpython-312.pyc` (один раз импортировал свой модуль без `-B`);
    не удалял.
12. **Клон RdWing** лежит в `a2-emulator\ext\RdWing_z8-qemu` (не в [`mv10\sources`](../../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md), как предлагало задание, —
    из-за запрета менять `sources`). Перенести несложно.

---

## H. Как этим пользоваться для open gate и повышенных разрешений

### H.1 Что эмулятор видит из параметров прошивки

| Параметр | Где в эмуляторе | Чем снять | Статус |
|---|---|---|---|
| Размер кодера, макроблоки, GOP, профиль, уровень | `0x24070E00/E04`, `0x24070C80`, `+0xE10`, `+0xE30/E34` | Unicorn: [`emulator\encoder_geometry_lab.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/encoder_geometry_lab.py) на любом EG — сток или патч (G.2); в QEMU: `Z50_H264_TRACE=1` | **работает** (исполнено на стоке) |
| Код частоты | `+0xE0C` | там же | исполнено на двух синтетических кодах (23, 29) |
| Таблица видеорежимов (`0x106459CC`), селектор `0x103542DC` / `0x103543C4` | Unicorn: [`recording_lab.py`](../../../../from-c-desktop/emulator/emulator/recording_lab.py) (README-RU.md:83-109) | — | есть у проекта |
| Окно сенсора (ch8, рег. `0x0000`: старт и число строк), TG `0x2006123C`, RAW `0x2006850C` | модель сенсора печатает `Z50_SENSOR_CH8_PACKET … win_y0= win_rows=` (`v6-models.h:490-494`) | `native_pipeline_probe.py`, `frame_dma_probe.py` | работает с явными фикстурами |
| Ресайзер T1/T2 (`0x20069D00…EEC`), шаг и слоты `0x20069A08…` | выход — `resizer.raw12` (`frame-device.h:133-140`) | a2b §7 | один кадр за прогон |
| Вход кодера — пул `0x2e` (слот `0xFD2000` × 2) | таблица пулов `0xC1F1DBE4` через gdbstub | — | **пул никто не заполняет** (Б5) |
| Битрейт | какой регистр его несёт — не установлено (G.2: `+0xC84` от битрейта не зависит) | — | unknown |
| Мультиплексор: avc1, `colr`/`gama`/`pasp` | записи `0x102C23C4`/`0x102C2506`, `0x102C2700/08` (AGENTS.md:640-656) | Unicorn: `s57_pasp_probe.py` | есть у проекта |

### H.2 Что покажет видео-прогон на каждом уровне

- **У1 — экран (работает сегодня):** меню и индикаторы. Для патченной сборки видно, появилась ли новая строка
  размера кадра, время «[--m--s]», перечёркнутый REC. Геометрию кадра не показывает.
- **У1.5 — кадры ресайзера со сценей-разметкой `mkscene.py`:** покрытие и дефекты геометрии. По истории проекта
  в видео были бы видны: розовая полоса снизу, когда ресайзер берёт строки за данными сенсора (S45, AGENTS.md:483-487);
  магнитный отлив при нечётном старте окна (S49/S50, AGENTS.md:563-569); вертикальные полосы от короткого цикла T1
  (S128: период 23,19 столбца, AGENTS.md:903-905); сетка 27,94 строки от пирамиды (S126, AGENTS.md:126-127);
  потемнение правой кромки (S131, AGENTS.md:906-908); фазовые строки PDAF. С маркерами `pdaf`, `recipeD`,
  `crop169`, `fixlimit` видно, какие строки сенсора попали в кадр, а какие помечены неисправленными — это пункт 5
  плана a2b §7.
- **У2 — параметры кодера патченной сборки:** какая строка таблицы взята, GOP, размер, уровень (пункт 2 плана
  a2b §7) — через `recording_lab.py` и `encoder_geometry_lab.py`; нового инструмента для этого не нужно.
- **У3 — файл:** пункты 1, 6, 7 плана a2b §7 (tkhd/stsd = план, SPS, уровень, pasp, частота, `stsz`, закрытие `moov`,
  декодирование без ошибок, повторов и пропусков) — файл проверяется `src\mp4build.py verify`.

### H.3 Проверка «open gate 3:2: размер кадра = W×H, без чёрных полос»

```
python -I -B -X utf8 src\mp4build.py verify --file <файл.MOV> --plan <план.json> --expect-aspect 3:2 --no-bars
```
Показано на синтетике (G.7): `og-3240x2160-2997.mov` проходит (3:2, полос 0); контроль с полями по бокам —
полосы найдены во всех 12 кадрах. Для 3840×2560 SPS = 240×160 макроблоков без обрезки; для ширины 3240 —
кодируется 3248 с обрезкой 8 пикселей справа.

### H.4 Границы

Результат модели — не доказательство железа (правило проекта, README-AI.md:23-25). «Успех» в эмуляторе не означает,
что камера запишет: в S14–S19 совпадающая конфигурация не предсказала отказ на камере (AGENTS.md:63-69). В этом
раунде ни один уровень не прошёл через кодер прошивки: файлы G.7 собраны libavformat/libx264.

---

## G. Рабочий журнал (дописывается после каждого шага)

### G.1 У2 — `src\mkscene.py`: фото → сцена `Z50_FRAME_SCENE` [Исполнено]

Файл: `a2-emulator\src\mkscene.py`. Режимы: `build` (одно фото → `.le16` 41 735 680 байт + `.json` +
PNG-превью 1/4 + необязательный `--export-raster-png` для штатного `--frame-image`), `seq` (список фото →
`scene-0000.le16…` + `scenes.txt`), `test` (selftest). Параметры: `--pattern RGGB|BGGR|GRBG|GBRG`,
`--fit contain|cover|stretch`, `--origin X,Y` (по умолчанию 16,8 — гипотеза), `--transfer srgb|linear`,
`--gain`, `--border`, `--markers pdaf,fixlimit,crop169,recipeD,grid`.

Команды (тяжёлые файлы — на локальный диск, как велено):

```
python -I -X utf8 src\mkscene.py test  --out-dir %USERPROFILE%\AppData\Local\Temp\a2emu\mkscene-test
python -I -X utf8 src\mkscene.py build --image C:\Windows\Web\Wallpaper\Windows\img0.jpg ^
    --out %USERPROFILE%\AppData\Local\Temp\a2emu\scene\scene-marked.le16 --pattern RGGB ^
    --markers pdaf,crop169,recipeD,fixlimit --check --preview ...\scene-marked-preview.png
```

Результаты:
- selftest **13/13, exit 0** (`out\mkscene\selftest.json`, `selftest.log`):
  - T1 запись/чтение рампы на полном растре: 41 753 600 байт, побайтно равно;
  - T2 little-endian и stride 5600: пиксель (1234, 4321) по смещению `2*(1234*5600+4321)` = 1233 = ожидаемому;
  - T3 фаза Байера для 4 паттернов: мозаика берёт ровно канал своей позиции во всех 4 классах;
  - T4 мозаика → билинейная демозаика на гладком изображении 1392×928: PSNR 39.34 / 39.14 / 39.19 / 39.29 дБ
    (RGGB/BGGR/GRBG/GBRG), порог 30 дБ. Честно: max_abs 129–142 (8-бит шкала) — на резких краях
    цветности билинейная демозаика ошибается, это свойство демозаики, не файла;
  - T5 полная сцена из тестовой таблицы (8 полос) на реальном растре, RGGB и BGGR: файл прочитан обратно,
    все 4 класса позиций совпадают с RGB-растром, рамка = border, **погрешность в центрах всех 8 полос = 0.0**;
    SHA-256 `cb4ef11e…` (RGGB) и `db2faf29…` (BGGR);
  - T6 последовательность из 3 кадров: 3 файла нужного размера с разными SHA-256.
- реальная сборка (`out\mkscene\build-marked.log`): фото 3840×2160 → сцена за **0.69 с**, 41 753 600 байт,
  SHA-256 `56f886ae5ebf…`, `cfa_phase_ok: true` (4/4), `border_ok: true`. Превью: `out\mkscene\scene-marked-preview.png`
  (1400×932) — видны бирюзовая рамка рецепта D, красная рамка 16:9 (строки 292…3420), жёлтые строки PDAF
  (285+12k), чёрное поле вне эффективной области.

О трёх ошибках, найденных при отладке (все — в самом тесте, не в сцене): вырезка с нечётным шагом и вырезка
с чётным шагом ломают фазу Байера (вторая оставляет один класс позиций), кромка вырезки даёт краевые смеси
дополнения. Итоговый тест берёт сплошной блок 64×64 с чётным началом и оценивает внутренность.

Что это даёт и чего не даёт:
- даёт: любой кадр (фото, скриншот, кадр из видео) в формате, который модель уже читает;
- не даёт: **движущегося** входа. `frame-device.h:250` читает файл один раз при старте, `frame_scene` — один
  буфер. Чтобы подать последовательность, нужен патч модели (копия `frame-device.h`: читать N кадров,
  переключать по счётчику `raw_frames_generated`) — [План], дифф не делался;
- гипотезы: фаза RGGB и начало эффективной области (16,8) — не подтверждены железом.

Как подать в эмулятор (штатный путь, без правки модели) [План — не запускал]:

```
set Z50_FRAME_SCENE=%USERPROFILE%\AppData\Local\Temp\a2emu\scene\scene-marked.le16
(обвязка сама ставит Z50_SENSOR_MODEL=1, Z50_FRAME_MODEL=1, Z50_RESIZER_MODEL=1 — session_z50.py:90-97)
```

### G.2 У3 — регистры кодера Z50 по исполнению (Unicorn, стоковый EG C2.60) [Исполнено]

Запускал стенд самого проекта [`emulator\encoder_geometry_lab.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/encoder_geometry_lab.py) (конструктор `0x102aa8b2` → сериализатор
`0x102aac10` → писатель регистра `0x102bed04`, база `0x24070000` из литерала `0x102bee28`), не свою копию:

```
python -I -B -X utf8 -c "import sys, runpy; E=r'Z:\proshivka\emulator\emulator'; sys.path.insert(0, r'Z:\proshivka\emulator\tools'); sys.path.insert(0, E); sys.argv=['encoder_geometry_lab.py','--firmware', r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','--output', r'%USERPROFILE%\AppData\Local\Temp\a2emu\enc\encoder-lab.json']; runpy.run_path(E+r'\encoder_geometry_lab.py', run_name='__main__')"
```
(`-B` — чтобы не писать `__pycache__` в чужие папки.) Exit 0. Результат: `out\enc\encoder-lab.json`.
Область действия стенда (его собственная пометка): «native configuration only; allocator fixtures and
RAM-backed MMIO»; подменены `0x102bf608` (lookup) и `0x1036b60c` (allocator); MMIO в стенде — RAM.
4 сценария: 1920×1080@29 → **level 41** (245 760 МБ/с); 3840×2160@29, 3840×2560@23, 3840×2560@29 →
**level 51** (983 040 МБ/с). profile 100 (High) везде.

Каждый сценарий = **89 записей** по 4 байта, все командой `str` на pc `0x102bed06`, порядок одинаков.
Ненулевые регистры (значения по сценариям):

| Смещение | 1920×1080@29 | 3840×2160@29 | 3840×2560@23 | 3840×2560@29 | Что установлено |
|---|---|---|---|---|---|
| `+0xE00` | 34688 | 36608 | 36608 | 36608 | `0x8000\|W` (0x8C00 / 0x8F00) — ширина кодирования [исполнено + S58] |
| `+0xE04` | 1080 | 2160 | 2560 | 2560 | высота кодирования |
| `+0xE0C` | 29 | 29 | 23 | 29 | код частоты, какой передан конструктору (в стенде синтетический) |
| `+0xE10` | 4111 | 4111 | 4111 | 4111 | `0x100F`: младшие 12 бит = **GOP 15** — совпадает с «GOP 15 (30p)» (README-RU.md:344) |
| `+0xE14` | 15 | 15 | 15 | 15 | неизвестно |
| `+0xE1C`, `+0xE48` | 1024 | 1024 | 1024 | 1024 | неизвестно |
| `+0xE20` | 17578 | 17578 | 17578 | 17578 | неизвестно |
| `+0xE30` | 100 | 100 | 100 | 100 | **profile_idc** (High) |
| `+0xE34` | 41 | 51 | 51 | 51 | **level_idc** |
| `+0xE38` | 32768 | 0 | 0 | 0 | бит 15: только у 1080p здесь; в `reports\encoder-size-ladder.json` также у 4000×2664 и 4480×2984 (>36 864 МБ) — семантика неизвестна |
| `+0xE44` | 4 | 0 | 0 | 0 | там же, неизвестно |
| `+0xE58` | 1 | 1 | 1 | 1 | неизвестно |
| `+0xE68` / `+0xE6C` / `+0xE74` | 14081 / 257 / 3 | то же | то же | то же | неизвестно |
| `+0xE94`, `+0xEA0`, `+0xEA8` | 5900, 256, 1156 | то же | то же | то же | неизвестно |
| `+0xEF8`, `+0xEFC` | 5, 200 | то же | то же | то же | неизвестно |
| `+0xA80`, `+0xA88` / `+0xA84`, `+0xA8C` | 9553 / 2 | то же | то же | то же | неизвестно |
| `+0xD44`, `+0xDC8`, `+0xDCC` | 8200, 84, 170 | то же | то же | то же | неизвестно |
| `+0xC80` | 8100 | 32400 | 38400 | 38400 | **макроблоков на кадр** = (W/16)·(H/16) |
| `+0xC84` | 4100 | 16400 | 20500 | 16400 | производный параметр темпа: зависит от размера И частоты; **не битрейт** (в стенде битрейт одинаков во всех сценариях — 144 Мбит/с) |

Остальные 40–50 записей — нули (диапазоны `+0xD4C…+0xD84`, `+0xEAC…+0xEEC`, `+0x4A0`, `+0xC88` и др.).

**Что это устанавливает, а что нет.**
- Страница `0xE00` — конфигурация последовательности (W, H, fps, GOP, профиль, уровень); `0xC80` — счётчик
  макроблоков. Это совпадает с семейством регистров abaeyens для того же блока у Z6II (`+0xE10` = GOP у него
  читается как `reg & 0xFFF` — ровно наши младшие 12 бит).
- **Не устанавливает**: регистр битрейта; регистры входного буфера YUV; протокол пуск/стоп/статус/IRQ;
  чтение `0x240704f0`. Сериализатор их не пишет — их пишет другой код драйвера.
- Про **входной буфер кодера** известно из документов проекта, не из этого стенда: пул `0x2e` — «the live
  encoder-input YUV pool [K]»: 4K слот `0xFD2000` × 2 (в записи `IN_USE 2`), 1080p слот `0x3F4800`
  (`docs\AGENTS.md:1676-1679`); `0xFD2000` = 3840·2160·2, т.е. 2 байта на пиксель (YUV420/NV12-класс).
  Дескриптор входа кодера строит `0x101271c4`: «+0x22/+0x24 size, stride +0x1e 0xF90, +0x20 0x880, +0x26 0x80»
  (`Z:\proshivka\emulator\AGENTS.md:719-720`) — шаг 3984, 2176 строк с запасом; дескриптор кадра YUV420 строит
  `0x10127b68` («chroma plane = base + W·2160», `AGENTS.md:774-776`). Таблица пулов в RAM: `0xC1F1DBE4`,
  записей по 0x68 (`AGENTS.md:151-152`). Формат плоскостей (NV12 / планарный, порядок U/V) **не подтверждён**.

### G.4 У1 на настоящем QEMU: «кадры экрана эмулятора → emurec.py → MP4» [Исполнено]

Драйвер: `src\emu_watch.py`. Рецепт тот же, что у `boot_health.py` в S167: `z50_input.camera_status_env()` +
`Z50_EXMCU_LENS_ACK=1` + NOR-калибровка (`boot_health.calibration_nor()`) + парные TG (`Z50_TG_PERIODIC_TEST`,
`Z50_TG_PAIRED_TEST`) + карта `emulator\.local\sd-lab.img` в `snapshot=on`. Отличия: все выходы — на локальный
диск (`Z50_SESSION_DIR=%USERPROFILE%\AppData\Local\Temp\a2emu\run\…`), запуск `python -I -B` (без `__pycache__`
в чужих папках), параллельно — рекордер `main\emu-video\emurec.py --watch`.

```
python -I -B -X utf8 src\emu_watch.py --no-scanout --seconds 110 --sample 5 --fps 20 --key rec@60 ^
    --rec-idle 20 --rec-segment 10 --out-mp4 out\emu\watch-lcd-v3.mp4 --report out\emu\watch-lcd-v3-report.json
```

Входы во всех прогонах одни и те же и совпадают с S167: прошивка `Z:\proshivka\mv10\apps\out\usbw\EG1630WO.BIN`
(sha 39cbfe04…), QEMU `emulator\.build\build\qemu-system-arm.exe` (sha f8350433…, 9 984 917 Б). В provenance
каждого прогона: `binary_matches_build_manifest False`, `source_matches_build_manifest False` — бинарник не
удостоверён манифестом сборки (так у проекта и записано: S158, «старый z50-build.json не соответствует текущему
бинарнику/исходникам»). Железа нет, к камере ничего не подключалось.

| Прогон | `Z50_LCD_SCANOUT_TEST` | Рекордер | Итог эмулятора | Итог записи |
|---|---|---|---|---|
| 1 `watch-boot-report.json` | **1** | emurec v1, `--seconds 440`, **снят мной по таймауту** | completed; контрольная точка 5,1 с; питание 4 на 15,1 с; OSD на 25,1 с; 22 пробы; 20 кадров PPM; стенка 175,2 с | **`watch-boot.mp4` НЕ читается** (нет `moov`, 262 192 Б) — битый, оставлен как есть |
| контроль `control-noscanout-report.json` | нет | нет | completed; точка 5,9 с; питание 4 на 26,0 с; OSD на 41,1 с; 5 кадров; стенка 51,0 с | — |
| 2 `watch-lcd-default-report.json` | нет | emurec v1 (`--seconds 135`, закрылся сам) | completed; точка 8,0 с; питание 4 на 28,1 с; OSD на 38,2 с; REC на 68,4 с; 19 кадров; стенка 143,7 с | **`watch-lcd-default.mp4` читается: 613 кадров, 720×480, h264 High, yuv420p, 20 к/с, 30,65 с, 135 175 Б** |
| 3 `watch-lcd-v3-report.json` | нет | **emurec v3**: `--idle 20 --segment 10` | completed; точка 5,4 с; REC на 65,7 с; 18 кадров; стенка 135,3 с | **9 частей `watch-lcd-v3-part001…009.mp4`, все читаются: 186 кадров** (15+34+20+25+19+25+22+19+7), 720×480, 9,30 с при 20 к/с, 0 нечитаемых |

Во всех трёх прогонах `sensor_evidence`: `raw_transfers 0`, `frame_dma_transfers 0`, `timing_events 180`,
`sensor_hardware_validated False`, `encoder_hardware_validated False`. В журнале прогона 1: `Z50_H264` 0,
`Z50_FINISH_CHAIN` 0, `Z50_LAB_UNMODELED` 0. То есть **это кадры экрана, а не видеотракта**: кодер и захват
не запускались ни разу.

**Что видно на записи.** Штатный экран видеосъёмки, нарисованный прошивкой: чёрный фон, «M», перечёркнутый значок
REC, «[--m--s]» (время не посчитано), «0.0», значки батареи, «без объектива». Внизу мигает «Err»: два состояния
экрана различаются ровно 482 пикселями в зоне x 197…241, y 440…469 (прогоны 2 и 3: ~2 изменения в секунду).
Первые кадры чёрные, затем экран прорисовывается (в прогоне 2 не-чёрных пикселей растёт 656 → 5376, с повтором
цикла — похоже на две перерисовки при старте). Нажатие REC (через штатный путь MCU, `z50_input.live_key`:
`edge true, press_copied true, release_copied true`) **не изменило экран** — то же, что S167: «Запись всё равно
не начинается». Запись не показывает живого вида: вставка live view пустая (чёрная).

**Находка: `Z50_LCD_SCANOUT_TEST=1` включать НЕ нужно.** Контроль A/B на одном бинарнике, прошивке и опциях:
- без флага `gui-latest.ppm` пишется **и так** (в журнале 0 строк `Z50_LCD_SCANOUT`), кадр нормальной ориентации,
  без диалога — совпадает с эталоном S167 (`emulator\.local\boot-health-20261123-041617-005780\last-observed.png`);
- с флагом: 223 строки `Z50_LCD_SCANOUT` (печать раз в 30 кадров), кадр **развёрнут на 180°**, и прошивка
  показывает диалог **«Error. Turn camera off and then on again.»** (не-чёрных пикселей ≈17 500 вместо 4800).
  По исходнику `display.c:3364-3365` и `:3494-3495` эта модель ставит бит 16 статуса и подаёт прерывание экрана
  на каждом кадре — она **не пассивный отвод**, а активная модель, меняющая поведение прошивки.
- Попутно: исходник оверлея [`emulator\qemu\nikon-z50-display.c`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/qemu/nikon-z50-display.c) (22.11) и бинарник (20.11) не соответствуют друг
  другу — в исходнике без флага `z50_lcd_present` выходит сразу (`display.c:3382`), а бинарник PPM пишет.
  Все мои ссылки `display.c:…` относятся к исходнику, не к исполнявшемуся бинарнику.

Ограничения этой записи: 720×480 — это экран; частота 20 к/с — темп воспроизведения по числу изменений файла,
не частота кадров эмулятора (стенка: 186 кадров за ~107 с); пропуски между изменениями не видны; чтобы снять
**видеотракт**, нужны кадры из него самого (У2 → ресайзер → У3), а не с экрана.

**Рекомендация по рекордеру** (после обновления emurec.py v3 от 16:19, проверено мной в прогоне 3):
`--idle 20 --segment 10`; рекордер не убивать — у незакрытого MP4 нет `moov` (ошибка прогона 1).

### G.6 У3-прототип 1 — модель регистра статуса кодера `src\encmodel.h` + тест [Исполнено на хосте]

Файлы: `src\encmodel.h` (само ядро, `static inline`, без зависимостей от QEMU — можно включить в модель проекта
так же, как `nikon-z50-v6-models.h`) и `src\encmodel_test.c` (тест с заглушками).

Что в модели, с классом доказательства у каждого регистра:
- конфигурация — **[Z50-исполнено]** (G.2): `+0xE00` = `0x8000|W`, `+0xE04` = H, `+0xC80` = макроблоки,
  `+0xE0C` = код частоты, `+0xE10` = `0x1000|GOP`, `+0xE30` = профиль, `+0xE34` = уровень;
- `+0xC00` — **[Z50-трасса]** пишется `0x800` (смысл неизвестен → модель только «взводится», не кодирует);
  `+0xC24` — пишется `0x1FFEB0` (маска); `+0x4F0` — только хранится; `+0x4FC` — пишется 0;
- `+0xC28` статус, `+0xC30` W1C, `+0x454` пуск/стоп, биты статуса `0x80 / 0x1000 / 0x8000 / 0x10000 / 0x20000`,
  «маска 0 = всё разрешено» — **[Z6II, гипотеза]** (abaeyens `expeed6_h264.c:15-24, 66`);
- забор кадра и кодирование — колбэки `pick_frame` / `encode_frame` (их пишет интегратор: QEMU-клей читает
  плоскости Y/C из гостевой RAM по адресам пула `0x2e`, кодирует libx264 на хосте).

Отказы вместо успеха (правило AGENTS.md:18): нет геометрии → `UNCONFIGURED`; `0xC80 ≠ (W/16)(H/16)` →
`INCONSISTENT`; кадр не той геометрии → не кодируется; нет кадра → **ни статуса, ни IRQ** (только счётчик);
ошибка кодера или 0 байт → `ENCODER` (не «успешный пустой кадр»); неизвестная команда (`0x2000` и любые
другие) → **не выполняется**, счётчик `unknown_commands`; неизвестный регистр → хранится и читается,
`executed=0`. Каждая гипотетическая операция пишется в журнал с `hypothesis=1`.

Сборка и запуск (через оболочку самой MSYS2 — из Git Bash её gcc молча выходит с кодом 1):

```
C:\msys64\usr\bin\bash.exe -lc "cd <локальный каталог с копиями src\encmodel.h и encmodel_test.c> && gcc -std=c11 -Wall -Wextra -Werror -O2 -o encmodel_test.exe encmodel_test.c && ./encmodel_test.exe"
```
gcc 16.2.0 (Rev4, MSYS2). Результат: **`PASS: 45 checks, 0 failed`** (`out\enc\encmodel_test.log`), exit 0.
Покрыто: T1 без конфигурации; T2 конфигурация стенда + трасса → ARMED → RUNNING → кадры → статус/IRQ → ACK;
T3 нет кадра; T4 маска; T5 рассогласование макроблоков; T6/T7 ошибки кодера и 0 байт; T8 чужая геометрия кадра;
T9/T10 неизвестная команда и регистр; T11 конец потока; T12 границы блока и выравнивание; T13 справочно
MaxFS уровня; T14 порядок записей трассы Z50; T15 флаг гипотезы и строки `hypothesis=1`.

Попутный факт (только арифметика, не доказательство): маска `0x1FFEB0`, которую прошивка Z50 пишет в `+0xC24`,
содержит биты 4, 5, 7, 9–20. Все пять гипотетических битов статуса Z6II (7, 12, 15, 16, 17) в неё попадают.

Три ошибки, найденные при отладке, были в тесте, не в модели: «липкий» статус до ACK (оба бита банков
остаются), невыровненное смещение 0x123 (модель и аксессор требуют кратности 4) и не выданные заглушкой кадры.

**Чего тест не доказывает:** заглушки не читают гостевую RAM и не кодируют; модель не подключена к QEMU;
смысл `0x800`, номера прерывания, регистров входного буфера YUV, банков битстрима и кольца NAL — неизвестны.

### G.7 У3-прототип 2 — `src\mp4build.py`: файл с заданной геометрией + независимая проверка [Исполнено]

Что делает: `build` — синтетические кадры (8 полос, рамп, сетка, бегущий маркер, **12-битный штрих-код номера
кадра**) → MOV/MP4 через PyAV/libx264 с заданными W×H, частотой, `level_idc`, `pasp`, контейнером, `moov` перед
`mdat`; рядом пишется JSON-план. `verify` — СВОЙ разбор боксов ISO-BMFF (tkhd, mdhd, stts, stsz, stco, stsd/avc1/
avcC/SPS/pasp) + декодирование PyAV + сверка штрих-кодов (повторы/пропуски) + поиск чёрных полос по кромкам.

```
python -I -B -X utf8 src\mp4build.py selftest --out-dir %USERPROFILE%\AppData\Local\Temp\a2emu\mp4
```
Результат: **`passed: true`, 5 сценариев, exit 0** (`out\mp4\selftest.json`, `selftest.log`, клипы и `*.verify.json` там же):

| Сценарий | tkhd | SPS | pasp | stts / mdhd | stsz = декод. | Байты | Сборка |
|---|---|---|---|---|---|---|---|
| `plan-3840x2560-23976.mov` (план a2b §7) | 3840×2560 | **High (100), level 51, 240×160 МБ, без обрезки** | 1:1 | 24 × 1001 / 24000 | 24 = 24 | 72 141 | 22,4 с |
| `og-3240x2160-2997.mov` (3:2, квадратный пиксель) | 3240×2160 | High@51, 203×135 МБ (кодировано 3248) + crop right 4 → 3240 | 1:1 | 30 × 1001 / 30000 | 30 = 30 | 62 672 | 10,9 с |
| `anamorphic-3840x2160-pasp56x65.mov` (как S57) | 3840×2160 | High@51, 240×135 МБ | **56:65** | 30 × 1001 / 30000 | 30 = 30 | 67 895 | 16,6 с |
| `stock-1920x1080-2997.mp4` | 1920×1080 | High@41, 120×68 МБ (кодировано 1088) + crop bottom 4 | 1:1 | 30 × 1001 / 30000 | 30 = 30 | 33 667 | 3,2 с |
| `control-3x2-with-black-bars.mp4` (контроль) | 3840×2160 | High@51 | 1:1 | 12 × 1001 / 30000 | 12 = 12 | 29 918 | 5,9 с |

В каждом: ошибок декодирования 0, повторов и пропусков нет (штрих-коды 0…N−1 по порядку), размер всех
декодированных кадров одинаков, длительность = кадры / частота, частота из stts равна плану. У `og-3240x2160`
дисплейное отношение = 3:2 (проверка `display_aspect`), чёрных полос 0; в контроле полосы найдены во всех 12 кадрах.
Порядок боксов: MOV `ftyp, moov, wide, mdat`; MP4 `ftyp, moov, free, mdat` — `moov` перед `mdat`, как у камеры
(«ftyp, moov, free filler, mdat», AGENTS.md:648).

Два факта, найденные по ходу (пригодятся для У3):
- **Профиль.** Опция `profile` (и через `stream.options`, и через `codec_context.profile`) на SPS не влияет.
  x264 пишет High (100) только при включённых CABAC и 8x8dct: `ultrafast` → 66 Constrained Baseline,
  `fast`/`veryfast` → 100, `ultrafast + cabac=1 + 8x8dct=1` → 100. У камеры файлы «H.264 High» (README-RU.md:344),
  поэтому по умолчанию взяты `veryfast`. `level=51` применяется всегда (SPS и avcC).
- **Ширина 3240 не кратна 16** → кодируется 3248 с `frame_crop_right_offset = 4`. Критерий плана «SPS без обрезки»
  выполняется ровно для 3840×2560; для 3:2 при 2160 строках без обрезки не бывает.

Найденные при отладке ошибки — в моём же коде: в парсере SPS был пропущен `reserved_zero_2bits` перед
`level_idc`; проверка «без обрезки» верна только для размеров, кратных 16.

**Чего это не доказывает:** кадры синтетические, кодирует libx264 на хосте, а не модель кодера Nikon; контейнер
собирает libavformat, а не прошивка Z50 (её мультиплексор: avc1-записи `0x102c23c4/0x102c2506`, `colr`/`gama`,
AGENTS.md:640-656). Это «эталонный файл» и «измеритель» для будущего У3: файл, собранный прошивкой, надо
прогнать через `mp4build.py verify` с тем же планом.

### G.5 У3 — статический протокол управления драйвера H.264 (сканер BL) [Исполнено, грубо]

`src\find_calls.py` — сканер Thumb-2 `BL` чистой арифметикой numpy (257 366 совпадений по всему образу, из них
182 783 с целью в коде 0x10020000–0x10560000; в данных бывают ложные). Сверка с capstone на окне сериализатора
`0x102AAC10–0x102AB010`: **46/46, расхождений 0** (первая версия сканера была с неверной маской — исправлено).

Таблица обёрток у `0x102BF612` (дизассемблер):

```
102bf612  b.w 0x102bed04   ; reg_write(r0 = смещение, r1 = значение) → str r1,[r0,0x24070000]
102bf616  b.w 0x102bed0a   ; reg_read(r0 = смещение, r1 = куда сохранить)
102bf61a  b.w 0x102bede4   ; ? (аргументы переставлены вариантами ниже)
102bf628  b.w 0x102bede8   ; ?
102bf62c  b.w 0x102bedfe   ; ?
102bf630  b.w 0x102bee0a   ; ?
```

Вызовы обёрток в коде (наивное отслеживание r0/r1 по 14 командам до вызова — **грубо**, не доказательство):
`0x102bf612` (запись) — **123** места, из них 83 с вычисляемым смещением (таблица-сериализатор и
read-modify-write); `0x102bf616` (чтение) — **8** мест (смещения `+0x47C` ×2, `+0x4FC` ×1, остальное
вычисляется); `0x102bf62C` — 19, `0x102bf628` — 5, прочие по 1. Смещения с литой записью: `+0x4B8` = 1024,
`+0xBD4` = 76, `+0xBD8` = 83, `+0xD48` = 0, `+0xEB4/+0xEEC/+0xEF0` = 0 и ряд «значение из регистра».
Сырой список: `%USERPROFILE%\AppData\Local\Temp\a2emu\enc\h264-static-protocol.json`.

Что из этого следует: чтений статуса у драйвера очень мало (8 мест) — протокол опроса короткий, его можно
разобрать вручную по этим 8 местам. Это **следующий шаг** У3, сделан не был.
