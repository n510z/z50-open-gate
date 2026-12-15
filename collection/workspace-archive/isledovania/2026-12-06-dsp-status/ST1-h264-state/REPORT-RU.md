# ST1: состояние H.264-декодера Z50 (0x24070000) по файлам на 2026-12-06 19:29

## Сводка (итог)
1. На камере под Linux 6.1.176 аппаратный декодер реально декодирует: первый кадр 3840x2160 тестового клипа HC06TEST.264 выдан дважды за один boot, банк 0, 128 контрольных байт (64 люма + 64 хромы) совпали с эталоном; полный цикл питания/клоков/сброса (флаги 0x0 -> 0xf -> 0x0, PD1 0x3c -> 0x3e -> 0x3c) подтверждён. [К]
2. В работе: декодирование 8 кадров подряд (1 независимый + 7 зависимых) с фиксацией пиксельного образца в момент завершения каждого кадра. Режим `sequence-after-lcd` в драйвере ЕСТЬ, ядро sequence8 собрано (19:29) и прошло QEMU-тест; на камеру НЕ записано и НЕ тестировано — логов камеры после 19:22:57 нет. [К]
3. Следующий шаг: записать kit sequence8 на карту и выполнить `python test_h264_power_usb.py <log> --sequence`. [О]
4. Эталон 8 кадров есть (stock-run07/HC06TEST.JSON: 8 access unit'ов, output_frames 1..8 с sha256 образцов); проверка порядка/таймингов реализована в test_h264_power_usb.py:verify_sequence. [К/S]
5. Прошивочные знания: HC09-трейс 187 замеров / 24.54 c, 135 уникальных сигнатур кадров совпали с DSC_0002.MOV; 4096 байт patch RAM совпали с блоком C2.60 по адресу 0x11D14474; таблица из 34 коэффициентов зашита в драйвер. [К]
6. Для настоящего плеера осталось: многопоточно-надёжный V4L2-слой (сейчас только sysfs-тесты), вывод NV12 в видеослой дисплея, звук, обработка таймаутов без ребута. [S]

## 1. Хронология камерных логов 2026-12-06 (out/camera-runs/)
| Время | boot_id (сокр.) | Что тестировалось | Результат | Файл |
|---|---|---|---|---|
| 10:15 | a1f250a2 | DMA-pool 4K: `write test_4k 1` -> `layout_4k=verified`; dump dmesg | ok | h264-usb-20261206-101513.txt:21-25 |
| 10:17 | a1f250a2 | Базовые клоки 0x04280078; инвентаризация карты (ls /run/z50-log, H264TEST) | ok | h264-clock-baseline.txt:3-13 |
| 10:19 | a1f250a2 | "v7 staged": sha256 SNAKE.NKA=67946b0e…; регистры 0x240704f0/c20/d08/4d4/f1c = 0 | ok | h264-v7-staged.txt:3-17 |
| 10:49 | e5a8d3d3 | НОВАЯ загрузка (ребут после утренней установки): /proc/version 6.1.176; sha256 HC06TEST.264=84e9d5c4…, JSON=8bde43e2…; layout_4k=untested | ok | h264-hc06-linux-recheck.txt:3-11 |
| 10:49:54 | e5a8d3d3 | Повтор `test_4k 1` -> verified | ok | h264-hc06-dma-recheck.txt:3-6 |
| 10:56 | e5a8d3d3 | domain1-before: 0x0428700c=0x3c; 0x04280080=0x01ffc1ff | ok | h264-domain1-before.txt:6-9 |
| 10:57 | e5a8d3d3 | v8-linux-before: 0x04281038 (6 слов), sha256 SNAKE.NKA (без изменений) | ok | h264-v8-linux-before.txt:3-13 |
| 11:21 | fca6eb08 | hc07: состояние PM-контроллера 0x04287000=00003110 0 1 3c…; /proc/interrupts БЕЗ строки z50-h264 (опрос, не IRQ); /proc/iomem; help-строка консоли | ok | h264-hc07-linux.txt:6-36 |
| 11:39 | fca6eb08 | pd1-baseline: клоки, повторный `test_4k` -> verified | ok | h264-pd1-baseline.txt:10-13 |
| 17:09 | 820a9536 | `write test_pd1 cycle-after-lcd`; в dmesg 25 строк про PD1 не попало | частичный лог | h264-pd1-820a9536.txt:38-43 |
| 17:10 | 820a9536 | Повтор: `dmesg 256` показал "PD1 cycle verified: 0x3c -> 0x3e -> 0x3c" ДВАЖДЫ (t=310c и 337c) | ok, x2 | h264-pd1-820a9536-confirmed.txt:40-42 |
| 17:10 | 820a9536 | after-pd1: общие регистры сохранены (04281040=dd900900, 04280080=01ffc1ff), sha256 HC06TEST.264 | ok | h264-after-pd1-820a9536.txt:6-11 |
| 17:36 | (host) | Сток-трейсы: stock-run09 (=HC08, НЕудача) и stock-run10 (=HC09, успех) | см. п.3 | out/h264-stock-trace/stock-run0{9,10}/ |
| 17:33 | 820a9536 | Установка core-kit на карту: 5 файлов + SNAKE.NKA, readback sha256 сохранён | ok | h264-linux-core/usb-install.json:2-10 |
| 17:46 | 60908bd3 | `write test_core reset-after-lcd`: flags 0x0 -> 0xf -> 0x0; "codec core verified: PD1, clocks, reset, flags, power-off" (t=197c) | ok | h264-core-60908bd3.txt:43-47 |
| 17:47 | 60908bd3 | Повтор (t=224c) + gevg-baseline (perf frames=3, драйвер z50-h264 в списке) | ok, x2 | h264-core-60908bd3-confirmed.txt:43-47; gevg-baseline-60908bd3.txt:3-20 |
| 18:27 | 877dae21 | НЕУДАЧА: `write test_core first-frame-after-lcd` -> "connection timed out"; dmesg: `first-frame result=-110 events=0x80 count=1 size=0x7743 status=0x0` — декодер ответил 0x80 (SLOT_ACK) и ждал; frame_samples: bank=4294967295, все образцы нули | FAIL -> исправлено новой сборкой | first-frame-877dae21.txt:48-75 |
| 19:22:34 | 857fbbba | УСПЕХ: `first-frame result=0 events=0x880 count=3 size=0xef86 status=0x8`; "picture handshake phase=2 (0=open 1=select 2=submitted)"; flags 0x0 -> 0xf -> 0x0 + power-off; frame_samples: bank=0, size=0xef86, ненулевой образец; `bank -> reference frame: {0: 1}` | ok | first-picture-857fbbba.txt:48-77 |
| 19:22:57 | 857fbbba | Повтор того же теста (t=213c): идентичный результат, банк 0, {0: 1} | ok, x2 | first-picture-857fbbba-repeat.txt:51-77 |
| 19:29 | — | Собран kit sequence8; камера не трогалась | не тестировался | out/h264-linux-sequence8/ |

Примечания к неудачам/фиксам:
- 877dae21 (18:27): единственное событие 0x80 = SLOT_ACK (бит 7), кадровое событие не пришло, таймаут -110 (ETIMEDOUT). В сборке 19:11 стало events=0x880 (SLOT_ACK+FRAME_READY), count=3, status=0x8, result=0. [К]
- Упомянутый владельцем баг сравнения "0x0 vs 0" в файлах не виден (нет git-истории); фикс наблюдается только по разнице поведения 18:27 -> 19:22. [Г]
- 17:09: узкое окно `dmesg 25` не захватило строки PD1 — перезапуск с `dmesg 256` ("confirmed"-файл). [К]
- Строка `/proc/version` ("#1 SMP 2026-11-22T00:00:00Z") статична: она одинакова во всех QEMU-логах и НЕ датирует сборку. [К]

## 2. Проверка пяти утверждений
1. "Всё записано на карту по USB: 5 загрузочных файлов + стоковый SNAKE.NKA, контрольные суммы сверены" — ВЕРНО для установки core-kit 17:33: `usb-install.json` содержит `card_readback_sha256` всех 5 файлов (LNXSTG/SAPP/Z50.DTB/ZIMAGE/INITRD.GZ) + SNAKE.NKA и `boot_id_before_restart=820a9536…`. [К] (Z:\proshivka\линукс\out\h264-linux-core\usb-install.json:2-10). Для kit'ов 18:04 и 19:11 записей об установке в их папках НЕТ (usb-install.json отсутствует) — установка следует из появившихся на камере атрибутов/поведения. [О]
2. "Первый кадр 3840x2160 декодирован дважды; банк 0; 128 байт люма+хромы совпали с эталоном; питание выключалось между прогонами" — ВЕРНО. Два лога одного boot 857fbbba (19:22:34 и 19:22:57), оба: `result=0 … size=0xef86` (0xef86 => 3840x2160: z50_h264_regs.c:299-302), `bank=0`, ненулевой образец 128 байт (64+64 hex), `bank -> reference frame: {0: 1}` — сравнение делает test_h264_power_usb.py:26-29 (sha256 строки-образца ищется в эталоне stock-run07/HC06TEST.JSON → output_ordinal). Питание: каждый прогон завершается "codec local flags: 0x0 -> 0xf -> 0x0" + "codec core verified: … power-off" и сэмплирование выполняется только после подтверждения PD1 power-off (z50_h264_platform.c:458-459, 563-570). [К]
3. "В процессе: 8 кадров; новая версия сохраняет образец при завершении кадра; проверено софт-декодером; неизвестно, собрано/записано/протестировано ли новое ядро" — ПО ЧАСТЯМ: сохранение образца при завершении — в коде есть (platform.c:54-58, 409-419; комментарий "Capture before a subsequent picture can reuse the same output bank" platform.c:490) [S]; эталон 8 кадров существует (HC06TEST.JSON output_frames 1..8 с sample_sha256; проверка порядка/возрастающих таймингов — verify_sequence, test_h264_power_usb.py:32-50) [К]; СОБРАНО — да, папка out/h264-linux-sequence8/ от 19:29, QEMU-тест пройден (Z50_SEQUENCE_IDLE_PASS/Z50_FRAME_STAGING_PASS/Z50_POOL_PASS в qemu-pool-test.log:125-132) [К]; НА КАМЕРУ НЕ ЗАПИСАНО И НЕ ТЕСТИРОВАНО: нет usb-install.json, нет камерного лога после 19:22:57 [К]; "софт-декодер распознал все 8 и отверг переставленный кадр 2" — журнал такого прогона не найден, механизм распознания подтверждён [Г].
4. "HC09: 187 замеров / 24.5 c; 135 уникальных сумконтроль совпали с DSC_0002.MOV; 4096 байт = блок C2.60 по 0x11D14474; 34 коэффициента; HC08 оборвался до кадров" — ВЕРНО: stock-run10/report.json:1-3 (`samples: 187`, `completion: finished`), :563 `span_ms: 24540`; `matching_frames` содержит ровно 135 записей (строки 936-1340, шаг 3 строки) с номерами кадров DSC_0002.MOV (source_sha256 49132593…) [К]; patch_ram: 4096 байт, `matching_mapped_address: 298927220` = 0x11D14474, `matching_firmware_image: "C2.60 eg.bin"`, `stock_coefficients_match_rom: true` (:921-942) [К]; 34 коэффициента — struct z50_codec_patch { u16 coefficients[34]; } (z50_h264_regs.h:15-17) и 34 значения в run_job (z50_h264_platform.c:365-369) [К]; HC08 = stock-run09/report.json: `samples: 32`, `completion: "partial"`, `observed_ring_advances: 0`, пустые pixel_signatures/decoder_setups — кадры не появились [К].
5. "DMA-pool 4K подтверждён; цикл питания/клоков/сброса (флаги 0 -> 15 -> 0) дважды; PD1-цикл дважды" — ВЕРНО: `layout_4k=verified` (h264-usb-20261206-101513.txt:25 и повторно в каждом логе, с 17:09 с `work_banks=2x12MiB`); "codec local flags: 0x0 -> 0xf -> 0x0" в двух файлах (h264-core-60908bd3.txt:46, -confirmed:46); "PD1 cycle verified: 0x3c -> 0x3e -> 0x3c" в двух прогонах (h264-pd1-820a9536-confirmed.txt:41-42). [К]

## 3. Папки out/ (новейшие)
- h264-linux-sequence8/ (19:29, САМАЯ НОВАЯ): INITRD.GZ 11089460, LNXSTG.BIN 8412, SAPP.BIN 448, Z50.DTB 3517, ZIMAGE 6634676, board.dts, manifest.json (sha256 всех 5 карточных файлов: ZIMAGE 3d4a51a3…, INITRD bbc0b8ad…), qemu-pool-test.log (QEMU virt, DMA-pool verified, Z50_SEQUENCE_IDLE_PASS + Z50_FRAME_STAGING_PASS + Z50_POOL_PASS), qemu-zImage.bin 3282032. НЕТ usb-install.json → на карту не записан. [К]
- h264-linux-first-picture/ (19:11): тот же набор, ZIMAGE cf2ea2bd…, qemu-pool-test.log без SEQUENCE-строки (ядро ещё без sequence-режима? нет — есть, но idle-тест тогда не печатал PASS; в логе 19:11 строк Z50_SEQUENCE_IDLE_PASS нет). [К]
- h264-linux-first-frame/ (18:04): ZIMAGE d471ea8e…, QEMU pass. [К]
- h264-linux-core/ (17:32-17:33): ZIMAGE 14a7c520… + usb-install.json (readback подтверждён). [К]
- h264-linux-pd1/ (14:06): ZIMAGE 30361a1a…, DTB 3481 байт. [К]
- h264-stock-trace/stock-run09 = HC08 (неудача, partial, 32 замера), stock-run10 = HC09 (успех, 187 замеров; в папке 23 файла, включая HC09.BIN, H09P0000-0019.BIN и H09TABLE.BIN — источник таблицы для драйвера, test_h264_pool_arm.py:78). stock-run07 = HC06 (создан тестовый клип HC06TEST.264 6939446 байт + HC06TEST.JSON с эталоном). [К]

## 4. Драйвер (kernel/) — что умеет сейчас [S]
Файлы: z50_h264_platform.c (733 строки), z50_h264_regs.c (317), z50_h264_regs.h (81), тесты test_h264_power_usb.py, test_h264_pool_arm.py, test_z50_h264_regs.py (unicorn-симуляция MMIO против кода C2.60: check_clock_gates, check_resource_lines, check_uhd_allocations, check_pd1, check_picture_request, check_reset, check_session; "PASS: reset register sequence for all 16 flag combinations; full single-decoder setup" :357).

Sysfs-атрибуты (platform.c:652-655):
- `dma_probe` (RO): pool=0xa9000000 size=0x14000000 irq=28, work_banks=2x12MiB, layout_4k.
- `test_4k` (WO, "1"): аллокация 128M+128M+64M, 13 банков NV12 (2+8+5 по 12441600 Б) + 2 рабочих банка 12 МиБ + таблица 4 КиБ; запись/чтение тегов на обоих концах каждого банка.
- `test_pd1` (WO, "cycle-after-lcd"): один цикл питания PD1 с проверками состояния (0x04287000 = 3110/0/1/3c, ждёт lcd-init PASS).
- `test_core` (WO): "reset-after-lcd" (ресурсы+клоки+PD1+сброс+флаги, без данных); "first-frame-after-lcd" (1 кадр); "sequence-after-lcd" (8 кадров, job.target=Z50_SEQUENCE_FRAMES, platform.c:590-611); "stage-first-frame" (только подготовка/проверка фикстур).
- `frame_samples` (RO): события, счётчик, последний банк, размер + по 128 байт из каждого из 13 банков.
- `sequence_samples` (RO): `completed=N`, затем на кадр: номер, банк, elapsed_us, 128 байт — сохраняются В МОМЕНТ завершения кадра, до переиспользования банка (platform.c:490-506).

Последовательность регистров (z50_h264_regs.c):
- open/сброс: 0xc00=0x800 → settle 1-2 мс → восстановление битов 8/4/2/1 регистра 0x4f0 по одному (C2.60 0x102bf530) → 0xc24=0x1ffeb0 → 0x4fc=0 (:31-46); локальные флаги 0x4f0 (:48-81).
- клоки: общий регистр CLKSTOP 0x04280080, биты 6..8, с сохранением остальных (C2.60 0x104d63fc/0x104d647a) (:56-65).
- ресурсные линии: контроллер 0x04281000, acquire +0x240 / release +0x140, биты 28/30/31 (:67-73).
- PD1: PM 0x04287000 (submit бит 0x100, поля 0x10/0x1000, ack +4) (сток 0x10117b02/0x10117aa8) (:84-99).
- patch: 0x4b8=table_dma, 0xc00=0x400, ждать 0xc20 бит4; 16 коэфф. в 0xa40, 16 в 0xc40, 1 в 0xce0, 1 в 0xddc (:107-129).
- select slot / submit: select_picture 0xc00=0x1000, 0x464=0, 0x454=1 (C2.60 0x104d5f3e; ждать ACK между вызовами, как RTOS на 0x102bf50e — regs.h:61-62); submit_picture 0xc00=0x4000 (:256-266); старт первого: 0x440=0x7f000000, …, 0x454=2 (C2.60 0x104d5ffc) (:219-254).
- завершение: raw IRQ 0xc28, ack 0xc30; нормализация битов 4..20 (:268-284); take_frame: банк = 0xfc0&31, размер 0xd08 (сток UHD даёт 0xef86), хрома-оффсет 0x4d4, кадр NV12 w*h*3/2 (:286-316).
- Опрос без GIC-обработчика: платформа поллит 0xc28 каждые 50-100 мкс, дедлайн 1000 мс на фазу (platform.c:388-445); закрытие слота по C2.60 0x104d607e (:450-454).
- Фикстуры (platform.c:339-344): /run/z50-log/H09TABLE.BIN (пропустить 20 байт, взять 4096, crc32 0x31d49dfe) и /run/z50-log/H264TEST/HC06TEST.264 (6939446 Б, crc32 0xe0128daf); patch из 34 коэффициентов зашит в коде (platform.c:365-369); "HC09 client option enabled with a zero mask" (:338).

Что сказано как "следующий шаг" в комментариях: проверка DMA-аллокации до запуска задания (platform.c:2) — выполнено; ожидание ACK между select/submit и "timeout требует восстановления, прежде чем буферы можно освободить" (regs.h:46-49); при неопределённом переходе питания держать DMA-слябы до ребута и блокировать повторные тесты (pm_uncertain, platform.c:216-218, 641-643). Прямой фразы "дальше — звук/дисплей" в коде нет;.multi-frame/timing — это и есть sequence-режим, ожидающий камерного теста. [S/О]

Осталось для настоящего плеера (по коду, чего НЕТ): V4L2/dev-интерфейс для userspace (сейчас только sysfs-тесты), планирование 30 к/с и синхронизация (elapsed_us лишь измеряется), вывод NV12 в видеослой дисплея (LCD-сканout живёт в отдельном z50_stages lcd-init), звук (в драйвере отсутствует полностью), обработка декодера как устойчивого сервиса (сейчас тест пересбрасывает декодер и гасит питание после каждого прогона). [S]

## 5. Карта SD и соответствие boot_id ↔ сборка
Карта (ls /run/z50-log, h264-clock-baseline.txt:14-470): 5 загрузочных файлов INITRD.GZ, LNXSTG.BIN, SAPP.BIN, Z50.DTB, ZIMAGE; SNAKE.NKA; папка H264TEST (HC06TEST.264 84e9d5c4…, HC06TEST.JSON 8bde43e2…, h264_feed.py, h264_memory_check.py, input-reference.json, r102-boot-backup); H09TABLE.BIN 74383156… (по sha256 с камеры, first-frame-877dae21.txt:44-47). [К]
- a1f250a2 = kit r102 (предыдущий день; preinstall-хеши: ZIMAGE 3a66bcbb…, INITRD bbc0b8ad…) [К h264-usb-preinstall.txt:3-8]
- e5a8d3d3, fca6eb08 = утренние сборки 6 дек (v7/v8-эпоха); папки сборок не идентифицированы [Г]
- 820a9536 = h264-linux-pd1 (ZIMAGE 30361a1a…) [О — по атрибуту test_pd1 и времени 14:06→17:09]
- 60908bd3 = h264-linux-core (ZIMAGE 14a7c520…) [К — usb-install.json readback]
- 877dae21 = h264-linux-first-frame (ZIMAGE d471ea8e…) [О — атрибут frame_samples]
- 857fbbba = h264-linux-first-picture (ZIMAGE cf2ea2bd…) [О — поведение result=0/банк 0]
- (без boot) sequence8 = ZIMAGE 3d4a51a3… — на камере НЕ был [К]
Нюанс: sha256 SNAKE.NKA менялся в течение дня: 67946b0e… (10:19, 10:57) → 66535273… (readback 17:33). Причина по файлам не видна. [Г]

## 6. Точные команды успешных прогонов (повторяемость)
Хост (управление камерой по USB-консоли /dev/ttyGS0 через bt_console.Console):
- `python kernel/test_h264_power_usb.py <путь-к-новому-логу> --pd1` — цикл PD1.
- `python kernel/test_h264_power_usb.py <лог> --core` — цикл сброса/флагов.
- `python kernel/test_h264_power_usb.py <лог> --frame` — первый кадр + сравнение с эталоном.
- `python kernel/test_h264_power_usb.py <лог> --sequence` — 8 кадров (ещё НЕ выполнялся на камере).
- QEMU-прогон сборки: `python kernel/test_h264_pool_arm.py <kernel>` (пишет qemu-pool-test.log рядом с ядром).
Консоль камеры (что скрипт шлёт, test_h264_power_usb.py:66-118; в логах видно как `z50> …`):
```
cat /proc/sys/kernel/random/boot_id
ls /sys/bus/platform/devices/24070000.video-codec
cat /run/lcd.log                                  # требуется "lcd-init PASS:"
cat /sys/module/z50_stages/parameters/ramfix      # требуется "0"
write /sys/bus/platform/devices/24070000.video-codec/test_4k 1
cat    /sys/bus/platform/devices/24070000.video-codec/dma_probe   # ждать "work_banks=2x12MiB layout_4k=verified"
peek 0x04287000 7                                 # 00003110 00000000 00000001 0000003c 0 3c 3c
peek 0x04281040 1                                 # бит 0xd0000000 должен стоять
peek 0x04280080 1                                 # биты 0x1c0 должны стоять
sha256 /run/z50-log/H09TABLE.BIN                  # 74383156…
sha256 /run/z50-log/H264TEST/HC06TEST.264         # 84e9d5c4…
write /sys/bus/platform/devices/24070000.video-codec/test_core first-frame-after-lcd   # или sequence-after-lcd
dmesg 256                                         # строки "codec"/"PD1"
cat /sys/bus/platform/devices/24070000.video-codec/frame_samples        # + sequence_samples для --sequence
```

## 7. Риски/подводные камни (из комментариев и логов)
- Ждать lcd-init PASS и "чистого" PM-состояния (0x04287000=3110/0/1/3c); LCD-инициализатор владеет тем же контроллером (platform.c:154-156, 204-208). [К/S]
- ramfix должен быть 0 (USB power-domain эксперименты выключены) (test_h264_power_usb.py:78-79). [S]
- Общий регистр CLKSTOP 0x04280080: трогать ТОЛЬКО биты 6-8, сохраняя остальные; перед тестом биты 0x1c0 обязаны стоять (regs.c:56-65; script:88-92). [S]
- Ресурсные линии: все три читаются "1" при остановленном декодере; проверять 0x04281040 & 0xd0000000 (script:88-92; regs.c:67-73). [S]
- boot_id не должен смениться в течение теста (script:93-94, 135-137). [S]
- Хеши фикстур сверяются перед прогоном; H09TABLE.BIN копится со сдвигом 20 байт, 4096 байт (platform.c:339-340). [S]
- Ожидания: settle 1-2 мс после сброса (platform.c:245-248); ACK между select и submit обязателен (regs.h:61-62); таймаут фазы 1000 мс; USB-консоли 120 с на frame-тест; USB-драйвер сыплет десятки setup-пакетов — читать dmesg до следующего MMIO-дампа (script:106-113). [S]
- Между прогонами декодер обесточивается: сэмплировать пиксели только после подтверждения PD1 power-off; при сбое перехода — pm_uncertain: повторные тесты запрещены до ребута, DMA-слябы держать до ребута (platform.c:458-459, 563-580, 641-643). [S]
- Слово после стоковых коэффициентов в таблице — адрес RTOS, не реплиить (regs.h:32-33); драйвер строит собственную table_dma. [S]
- Признак неудачи "декодер ответил 0x80 и ждал": events=0x80 (SLOT_ACK), count=1, result=-110 (18:27-лог). Повторять на исправленном ядре. [К]
- take_frame: индекс банка 0xfc0&31, размер 0xd08; для UHD сток даёт 0xef86 (regs.c:294-302). [S]

## 8. Что не проверено
- sequence8 на камере: НЕ установлен, НЕ тестирован (нет логов после 19:22:57, нет usb-install.json). [К]
- Точный характер фикса 18:27→19:22 ("0x0 vs 0") — в файлах не виден (нет git). [Г]
- Журнал софт-декодерной проверки "8 кадров распознаны, переставленный кадр 2 отвергнут" — не найден; сам механизм (HC06TEST.JSON + verify_sequence) подтверждён. [Г]
- Фактическое содержимое карты СЕЙЧАС: записи об установке kit'ов 18:04/19:11 отсутствуют (принадлежность boot 877dae21/857fbbba этим сборкам — вывод по поведению). [Г]
- Несовпадение хеша SNAKE.NKA 67946b0e… (утро) → 66535273… (17:33 readback) — не объяснено файлами. [Г]
- Тайминги 8 кадров, порядок банков при зависимых кадрах, повторное использование банков — только в коде/QEMU, на железе не измерялись. [К]
- Звук, вывод в видеослой дисплея, V4L2-интерфейс — отсутствуют в коде. [К]

## 9. Файлы-доказательства
- Камерные логи: [`Z:\proshivka\линукс\out\camera-runs\first-picture-857fbbba.txt`](https://github.com/n510z/z50-linux/blob/main/out/camera-runs/first-picture-857fbbba.txt), first-picture-857fbbba-repeat.txt, first-frame-877dae21.txt, h264-core-60908bd3(-confirmed).txt, h264-pd1-820a9536(-confirmed).txt, h264-after-pd1-820a9536.txt, h264-hc06-linux-recheck.txt, h264-hc06-dma-recheck.txt, h264-hc07-linux.txt, h264-pd1-baseline.txt, h264-clock-baseline.txt, h264-v7-staged.txt, h264-domain1-before.txt, h264-v8-linux-before.txt, h264-usb-20261206-101513.txt, gevg-baseline-60908bd3.txt, h264-usb-preinstall.txt
- Сборки: [`Z:\proshivka\линукс\out\h264-linux-sequence8\`](../../../linux-r1-r102/out/h264-linux-sequence8/) (manifest.json, qemu-pool-test.log), \h264-linux-first-picture\, \h264-linux-first-frame\, \h264-linux-core\ (usb-install.json), \h264-linux-pd1\ (manifest.json)
- Сток-трейс: [`Z:\proshivka\линукс\out\h264-stock-trace\stock-run10\report.json`](https://github.com/n510z/z50-linux/blob/main/out/h264-stock-trace/stock-run10/report.json), stock-run10\H09TABLE.BIN, stock-run09\report.json (HC08), stock-run07\HC06TEST.264, stock-run07\HC06TEST.JSON
- Драйвер: [`Z:\proshivka\линукс\kernel\z50_h264_platform.c`](../../../linux-r1-r102/kernel/z50_h264_platform.c), z50_h264_regs.c, z50_h264_regs.h, test_h264_power_usb.py, test_h264_pool_arm.py, test_z50_h264_regs.py, h264_reference.py
- Отчёт: Z:\proshivka\isledovania\2026-12-06-dsp-status\ST1-h264-state\REPORT-RU.md
