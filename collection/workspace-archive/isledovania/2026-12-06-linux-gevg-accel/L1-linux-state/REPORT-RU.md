# L1. Состояние «как есть»: Linux на Nikon Z50 и все наработки (на 6 декабря 2026)

**Объект:** Nikon Z50 (первое поколение), штатная прошивка EG C2.60, SoC EXPEED 6 = Socionext Milbeaut M-10V/SC2000A (2×Cortex-A7, без NEON/VFP на камере — «VFP support v0.3: not present» в журнале, см. ниже; без L2), 2 ГиБ DDR, SD-карта, дисплей 720×480.
**Предмет:** наше дерево [`Z:\proshivka\линукс`](../../../linux-r1-r102/) (загрузчик SAPP → ядро 6.1.176 → Go-приложение → Xvfb + JWM), последние комплекты r102 и линейки H.264 от 5–6 декабря.

**Базовые пути в ссылках (ниже пишутся коротко):**
- `[дерево]` = [`Z:/proshivka/линукс`](../../../linux-r1-r102/)
- `[r102]` = [`Z:/proshivka/линукс/out/linux-r102`](../../../linux-r1-r102/out/linux-r102/)
- `[runs]` = [`Z:/proshivka/линукс/out/camera-runs`](../../../linux-r1-r102/out/camera-runs/)
- `[coord]` = [`Z:/proshivka/isledovania/2026-12-04-perf-overclock/COORD-SUMMARY-RU.md`](../../2026-12-04-perf-overclock/COORD-SUMMARY-RU.md)

**Пометки:** [проверено] — прочитано в логах/дампов камеры; [из исходников] — прочитано в коде/конфигах дерева; [оценка] — арифметика поверх прочитанного; [гипотеза] — предположение, требует проверки. «Не найдено» всегда означает «в том, что я проверил» (список проверенного — в конце).

---

## 1. Цепочка загрузки по шагам, с таймингами

### 1.1 Состав комплектов на карте

Комплект r102 (`[r102]`, листинг каталога + `[r102]/manifest.json`):

| Файл карты | Размер, байт | Роль | Ссылка |
|---|---|---|---|
| SAPP.BIN | 448 | загрузчик SAPP (читает FAT, запускает стадию) | `[r102]/manifest.json:108-114`, листинг `[r102]` |
| LNXSTG.BIN | 8408 | ARM-стадия: читает Z50LINUX/{zImage,board.dtb,initramfs.cpio.gz}, CRC32 каждого, затем вход в ядро | [дерево]/linux_stage.py:22-90; CRC-цикл 61-68 |
| BOOTLOG.BIN / KERNLOG.BIN | 512 / 262144 | журнал загрузчика / текстовый журнал ядра на карте (кольцо секторов) | `[r102]/manifest.json:116-123`; [README.md](../../../../../README.md):76 |
| ZIMAGE | 6 618 036 | несжатый Image ядра 6.1.176 (прямой вход ARM, `card_kernel_format: Image`) | `[r102]/manifest.json:91-92,124-127` |
| Z50.DTB | 3145 | дерево устройств (bootargs, резервации, h264-pool) | `[r102]/release/board.dts:9` |
| INITRD.GZ | 11 089 460 | initramfs cpio.gz: Go-`/init`, busybox, wpa_supplicant, прошивки brcm, метаданные слоёв | [дерево]/build_lcd_release.py:134-237 |
| DESK93.SFS | 215 404 544 | базовый слой рабочего стола (squashfs, копия для картридера) | `[r102]/manifest.json:136-139` |
| M22A9C5A.000…004 | 4×16 777 216 + 16 654 336 = 83 763 200 | медиа-слой (VLC/настройки), нарезка по 16 МиБ с префиксом `M<первые7hex sha256>` | [дерево]/build_lcd_release.py:364-371; `[r102]/manifest.json:144-163` |
| YT101.ZIP | 9 268 563 | библиотека CPython 3.11 для YouTube-скриптов | `[r102]/manifest.json:140-143`; build_lcd_release.py:404 |

Адреса загрузки: zImage → 0x80008000, DTB → 0xa8000000, initramfs → 0xa8100000 (`[r102]/manifest.json:102-106`). Профиль DDR — `sapp2` (2 CPU, окно 0xa0000000+0x40000000, ядро 1 переключает DDR на 2 ГиБ до входа) — release.py:12-19, `[r102]/manifest.json:8,90-92`.

### 1.2 Пошаговая хронология

Полного журнала холодной загрузки r102 с камеры в дереве не нашлось (см. §9); хронология с таймингами взята из свежего журнала камеры r99 — `[runs]/r99-live-timing-73285116-….txt` (журнал `/run/z50-log/Z50LINUX/boot-….log`, читанный через USB-консоль), плюс разметка стадий по исходникам. Тайминги r102 отличаются только составом тестов декодера (см. §5).

| Шаг | Что происходит | Тайминг/цитата | Ссылка |
|---|---|---|---|
| 1 | Boot ROM камеры читает FAT, запускает SAPP.BIN | SAPP 448 байт; чтение карты — сам ROM (дамп-адреса 0x9a1c/0xdf48) | [README.md](../../../../../README.md):76 [из исходников] |
| 2 | SAPP грузит LNXSTG.BIN и оставляет в DDR «службу меток»: почтовый ящик 0xA0001000 (magic 0x5A00005A), вход 0xA0002040; код/данные стадии — по адресам манифеста | — | z50-stage-led.patch:73-87; linux_stage.py:1-9 [из исходников] |
| 3 | LNXSTG: `read_exact` zImage → 0x80008000, board.dtb → 0xa8000000, initramfs → 0xa8100000, CRC32 каждого файла, `finish_io`, `cpsid if`, `bx` в zImage | адреса и проверки в ассемблерной генерации | linux_stage.py:61-68 [из исходников] |
| 4 | Распаковщик zImage пишет метки 0x11/0x12/0x13/0x14 на карту через службу (или мигает диодом 0x04282020, если MMU/кэши ещё выключены); оба маркера активны только при CBAR=0x04300000 | метки в head.S | z50-stage-led.patch:13-43, 64-120 [из исходников] |
| 5 | Ядро: `stage=kernel.enter` → `arch-ready` → `irq-init-returned` → `time-init-returned` (патч kernel-stages) | на камере все четыре в KERNLOG.BIN | kernel-stages.patch:7,10,18,26; [README.md](../../../../../README.md):72 [из исходников] |
| 6 | `/init` (Go): монтирует devtmpfs/proc/sysfs, запускает LCD-реплей, LED, журнал на карту, рабочий стол, модули, BT-ядро, acceptance, USB-консоль | `stage=filesystems.ready` | main_linux.go:545-586 [из исходников] |
| 7 | LCD-реплей: отключается legacy `lcd_mode=0`, затем `/init lcd-init` повторяет 1082 poke из lcd_sequence.txt (2 мс пауза между записями), инициализирует зарезервированный фреймбуфер 0xdfc00000 (YYUV + A8) | `z50-init: stage=lcd.scanout-ready format=YYUV size=720x480` — сразу после `filesystems.ready` (до 7-й секунды от init) | lcd_linux.go:30-64,118-222; [runs]/r99-live-timing:5-8 [проверено+из исходников] |
| 8 | Рабочий стол: `startXDesktop` ждёт слои на карте (опрос раз в 1 с), читает DESK93.SFS | `stage=desktop.base-open elapsed=1.021120374s` (после появления слоя) | xdesktop_linux.go:356-400; [runs]/r99-live-timing:16 [проверено] |
| 9 | SD отдаётся ядру: параметр `z50_stages.sd_handover_ms` (теперь 3000, раньше 20000), затем PIO-консоль карты останавливается, вступает sdhci-milbeaut, журнал синхронизируется | `stage=sd.journal-attached`, `stage=sd.kernel-log-synced` | z50-sd-handover-time.patch:7-21; [runs]/r99-live-timing:15,17 [проверено+из исходников] |
| 10 | Проверка базового слоя: 215,4 МБ, sha256 по блокам 1 МиБ (2 воркера) | `stage=desktop.image-verified elapsed=47.650442163s` → ≈ 4,5 МБ/с | xdesktop_linux.go:401-428; [runs]/r99-live-timing:24; [оценка] |
| 11 | Медиа-слой: сборка M22A9C5A.000–.004 в RAM-файл с проверкой каждого 1 МиБ | `stage=desktop.media-ready elapsed=1m9.221925143s` (Δ≈21,6 с на 83,8 МБ ≈ 3,9 МБ/с) | xdesktop_linux.go:439-456; [runs]/r99-live-timing:25; [оценка] |
| 12 | Монтирование обоих слоёв (loop + overlay через /etc/z50-desktop/mount.sh) | `stage=desktop.mount-ready elapsed=1m13.115931951s` | xdesktop_linux.go:457-461; [runs]/r99-live-timing:26 [проверено] |
| 13 | desktop-session: pivot_root/chroot, setpriv uid 1000, dbus-run-session → session.sh; Xvfb 720x480x24 → jwm → input.py (damage + pointer) → ожидание `wm-ready`+`input-ready` | `stage=desktop.x11-ready elapsed=1m55.818262119s` | xdesktop_linux.go:212-233,480-544; [runs]/r99-live-timing:27 [проверено] |
| 14 | Первое окно/первый кадр: сплэш с обоями рисуется сразу после display.open, до готовности X | `stage=display.first-frame desktop-splash` | main_linux.go:412-432; [runs]/r99-live-timing:14,21 [проверено] |

Итого по r99: от входа в `/init` (6-я секунда от «нуля», часы ещё на epoch) до готового X — ~110 с; из них ~47 с — чтение+проверка базового слоя, ~22 с — медиа-слой, ~4 с — монтирование, ~43 с — старт Xvfb/JWM/XFCE. [проверено+оценка]

Для сравнения, полный QEMU-журнал того же дерева r102: `[runs]/r102-home.log` (ядро 6.1.176, `stage=desktop.x11-ready elapsed=1m7.165s` — строка 144) — это прогон на стенде (`Machine model: linux,dummy-virt`, строка 6), не камера. [проверено]

Установка комплектов на карту идёт через USB-консоль без извлечения карты: `bt_console.py upload` → файлы `*.new` на `/run/z50-log` → `activate` → выключение/включение камеры. Цитата: `saved /run/z50-log/INITRD.GZ.new 11089460 bytes sha256 bbc0b8ad…` → `activated SAPP.BIN, INITRD.GZ, Z50.DTB, LNXSTG.BIN; power-cycle the camera` → `Verified all five boot files on the camera card` ([runs]/r102-usb-install.txt:26-30). [проверено]

---

## 2. Ядро

- **Версия:** Linux 6.1.176, SMP, собрано arm-none-eabi-gcc 16.1.0 (Alpine); ревизия фиксируется в манифесте по sha256 тарбола (`[r102]/manifest.json:9`; `[runs]/r102-home.log:2`). [проверено]
- **Конфиг** — `make allnoconfig KCONFIG_ALLCONFIG=z50-sapp.config` ([README.md](../../../../../README.md):76; z50-sapp.config:1). Ключевые опции ([дерево]/kernel/z50-sapp.config; фактическая сборка r102 — `[r102]/release/kernel.config`):

| Опция | Значение | Строка | Комментарий |
|---|---|---|---|
| CONFIG_PREEMPT_NONE | y (в release-конфиге r102, строки 100-101) | — | вытеснения нет [из исходников] |
| CONFIG_HZ_100 | y (release kernel.config:388, HZ_FIXED=0:387) | — | 100 Гц [из исходников] |
| CONFIG_CC_OPTIMIZE_FOR_SIZE | y (z50-sapp.config:24; release kernel.config:167) | — | -Os [из исходников] |
| CONFIG_NEON / VFPv3 | y (z50-sapp.config:17-18; release kernel.config:453-455) | — | на камере VFP/NEON физически отсутствуют («VFP support v0.3: not present», [runs]/r102-home.log:53) [проверено] |
| CONFIG_THUMB2_KERNEL | в выборке опций release-конфига не встретился | — | ARM-режим [из исходников] |
| CONFIG_KERNEL_GZIP | y (z50-sapp.config:23; release kernel.config:37) | — | сжатие zImage; initramfs — gzip на стороне сборки (build_lcd_release.py:237) |
| CONFIG_LOG_BUF_SHIFT | 17 (z50-sapp.config:27; release kernel.config:131) | — | 128 КиБ кольцевого буфера |
| CONFIG_SMP / NR_CPUS=2 / HIGHMEM | y (z50-sapp.config:10-13; release kernel.config:370,383,403) | — | 2×A7, HighMem до 2 ГиБ |
| CONFIG_MODULES | n (z50-sapp.config:82) | — | всё встроенное; модулей нет |
| USB gadget serial | USB_G_SERIAL=y + U_SERIAL_CONSOLE (z50-sapp.config:89-94) | — | /dev/ttyGS0 |
| SDHCI Milbeaut, FAT/exFAT, BT (H4/USIO), BRCMFMAC SDIO | y (z50-sapp.config:69-81,97-101; z50-wifi.config; release kernel.config:1110-1112,1564) | — | встроенные |
| loglevel | bootargs r102: `loglevel=3 printk.devkmsg=on …` (`[r102]/release/board.dts:9`); базовый bringup-dts по-прежнему loglevel=7 (z50-bringup.dts:9) | — | понижен по рекомендации от 4.12 [проверено] |

- **Патчи ядра (все применяются при сборке, копируются в `[r102]/release/` — листинг):**
  - `milbeaut-smp-bounds.patch` — границы SMP-инициализации M10V ([README.md](../../../../../README.md):32; манифест `[r102]/manifest.json:10`). [из исходников]
  - `kernel-stages.patch` — метки `kernel.enter / arch-ready / irq-init-returned / time-init-returned` в init/main.c (kernel-stages.patch:1-29). [из исходников]
  - `z50-stage-led.patch` (854 строки) — метки распаковщика 0x11–0x14 (`z50_card_mark` через службу SAPP, `z50_mark_phys` миганием диода 0x04282020, защита по CBAR=0x04300000), фиксмапы FIX_Z50_SD/FIX_Z50_GATE, PIO-консоль ядра на карту, `z50_sd_handover`, регистрация фиксированных клоков, pgdump (z50-stage-led.patch:13-120; [README.md](../../../../../README.md):76; [coord]:81 — pgdump печатает 23 страницы системных окон через 100 с). [из исходников]
  - `z50-sd-handover-time.patch` — `msleep(20000)` заменён на параметр `sd_handover_ms` (module_param, clamp 1000…60000 мс, по умолчанию 20000): z50-sd-handover-time.patch:9-17. DT r102 задаёт 3000 (`[r102]/release/board.dts:9`). [из исходников]
  - `z50-wifi-sdhci.patch` — для `nikon,z50-wifi-sdio`: пропуск настройки тюнинга, пересчёт BCLK (МГц вместо MLB_CAL_BCLKFREQ), сохранение CD/WP-override по каналу C2.60, фиксированная сигнализация 1,8 В (z50-wifi-sdhci.patch:8-64). [из исходников]

---

## 3. Go-приложение (`/init`)

### 3.1 Что происходит при старте

PID 1 монтирует devtmpfs/proc/sysfs (main_linux.go:546-553), далее в порядке: `startCameraLCD()` (556), `initLED` (557), журнал на карту `j.mountLogCard` (558), при наличии обоев — флаг `xStarting` и горутина `startXDesktop` (559-567), `loadBootModules` (569), `logBluetoothCore` (571), `acceptance()` (572), `usbShell()` — консоль на ttyGS0 (573), дочерний `usb-recovery` (574-582), затем главный цикл `gui()` (585-586). [из исходников]

CLI-подкоманды того же бинарника: `desktop-session`, `usb-recovery`, `radio-stage`, `panel-touch`, `radio-image-check`, `exmcu-rx`, `lcd-mode FORMAT`, `lcd-init`, `peek/poke` (main_linux.go:485-544). [из исходников]

### 3.2 Вывод на LCD

- Определение камеры — по `/proc/device-tree/compatible` содержит `nikon,z50` (lcd_linux.go:25-28). [из исходников]
- Инициализация: `/init lcd-init` мапит /dev/mem, заливает окно 0xdfc00000 (4 МиБ, reserved/no-map в DT): YYUV-нейтраль (0,0,128,128), плоскость A8 на +0x180000 = 255, видеокопия +0x200000 = 16, NV16-хрома +0x280000 = 128 (lcd_linux.go:134-152); затем строка за строкой повторяет **lcd_sequence.txt — ровно 1082 строки `poke`** (1093 строки файла: `grep -c "^poke" lcd_sequence.txt` = 1082) с паузой 2 мс; на записи 0x2c0a0900 ждёт завершения SPI-передачи (0x2c0a0914), на 0x04287010 — завершения питания TG (lcd_linux.go:153-200); дважды чистит и ловит флаг «повторяющегося кадра» 0x20145214 (lcd_linux.go:204-212); печает `lcd-init PASS: repeating frame flag, YYUV scanout in reserved DDR`. [из исходников; PASS на камере — [runs]/h264-core-60908bd3-confirmed.txt:14-27]
- Рабочий буфер: `openCameraScreen` мапит те же 0xdfc00000, экран 720×480, stride 1440, 2 байта/пиксель (lcd_linux.go:224-238). До готовности lcd-init открытие экрана возвращает ошибку «camera display initialization pending» (lcd_linux.go:225-227). [из исходников]
- **`lcd-mode rgba`** (и yyuv/rgb565/signed): `cameraLCDMode` пишет 10 регистров — для rgba: формат 0x30000, порядок байтов 0x03000102, stride 2880 (lcd_diagnostic_linux.go:85-134); переключение формата из GUI автоматически вызывает `/init lcd-mode` (lcd_diagnostic_linux.go:75-81). Для yyuv пять записей повторяются с паузой 200 мс — без этого первый коммит остаётся чёрным (lcd_diagnostic_linux.go:121-133). Матрица GRY2R (0x20146840-48) при этом не трогается — она настроена под YYUV. [из исходников]
- Диагностические шаблоны: `/run/lcd-mode FORMAT PATTERN`, PATTERN = ui/bars/black/gray/white/reference (lcd_diagnostic_linux.go:17-46; debugshell: `write /run/lcd-mode rgba bars`). [из исходников]

### 3.3 Путь пикселей от X до экрана

1. **Источник пикселей — файл Xvfb, не XShm/XGetImage.** Xvfb запускается с `-fbdir $XDG_RUNTIME_DIR`, поэтому его экран лежит файлом `Xvfb_screen0` (XWD-формат); Go мапит его read-only и парсит заголовок: 32bpp, ZPixmap, маски R=0xff0000 G=0xff00 B=0xff, stride ≥ 720×4 (xdesktop_linux.go:497-507, 50-76). То есть «подхват» кадров — прямое чтение framebuffer-файла Xvfb через mmap. [из исходников]
2. **Сигнал перерисовки — XDamage-счётчик.** Python-процесс `input.py --damage` ловит XDamage-события и пишет 4-байтовый счётчик-поколение в файл `/damage` (input.py:9-53); Go сравнивает поколение и, кроме того, раз в 350 мс делает полный проход (защита от «остановленного наблюдателя») (xdesktop_linux.go:84-102). [из исходников]
3. **Сравнение кадров.** Каждая строка 720×4 байт сравнивается с предыдущим кадром (`previous`); неизменённые строки пропускаются, у изменённых строк обрезаются неизменные 32-байтные блоки с обоих концов с сохранением выравнивания по парам пикселей (xdesktop_linux.go:113-139). Проход ограничен бюджетом 10 мс за тик: после каждых 8 строк проверяется таймер, недосканированная строка продолжается на следующем тике (xdesktop_linux.go:119-121; бюджет включается при живой камере — main_linux.go:391-394). [из исходников]
4. **BGRA→YYUV.** Конверсия — прямо из байтов Xvfb в построчный буфер-«staging row» `s.row`, без полного RGBA-зеркала: `encodeXRows` (lcd_pixels.go:61-79) → `lcdYCbCrPair` (полнодиапазонный BT.601, бит-в-бит совпадающий с color.RGBToYCbCr + усреднение хромы по паре, lcd_pixels.go:12-54); слово YYUV: `y0 | y1<<8 | cb<<16 | cr<<16`… (фактически `y0|y1<<8|cb<<16|cr<<24`, lcd_pixels.go:74). Повторяющиеся пары используют предыдущее слово (lcd_pixels.go:64-69). Затем `copyLCDRect` копирует готовые строки из staging в mmap scanout (menu_render_linux.go:28-33; вызов — xdesktop_linux.go:141-148). Формат scanout подтверждён камерой: «The stock GRIPO=0x02000301 selects bytes Y0,Y1,Cb,Cr» (lcd_pixels.go:9-11). [из исходников]
5. **Курсор.** Быстрый путь не хранит полное RGBA-зеркало: `f.rgba` обновляется только внутри прямоугольника курсора из живых байтов Xvfb (`syncXCursor`, xdesktop_linux.go:196-210), стрелка рисуется в RAM и в scanout короткими строками (`drawCameraCursor`, menu_render_linux.go:72-86); при уходе курсора предыдущий прямоугольник восстанавливается из staging-строки (xdesktop_linux.go:169-171). [из исходников]
6. **Частота кадров.** Тик 60 Гц; X-рендер троттлится: 15 к/с в простое, 25 к/с при damage или 400 мс после ввода, 6 к/с если damage не было дольше секунды (main_linux.go:401-409). Счётчики: `perf` → `frames=… cursor_frames=… last_cursor_us=… max_cursor_us=…` (menu_render_linux.go:114-137); на камере r99: `frames=319 cursor_frames=247 last_cursor_us=179518 max_cursor_us=192045` — т.е. кадр с курсором 179–192 мс ([runs]/r99-live-timing:34-35) — «слайдшоу» по-прежнему. [проверено]
7. **Ввод в X.** Псевдо-файл `/pointer` (FIFO): Go пишет строки `move X Y` / `click X Y` / `tab X Y` (xdesktop_linux.go:78-82), `input.py` их читает и вызывает XTestFakeMotionEvent/XTestFakeButtonEvent; задержки между press и release — **по-прежнему 12 и 65 мс** (desktop/input.py:79-80). [из исходников]
8. **Нативное меню (без X).** Три вкладки System/Input/Bluetooth рисуются в RGBA и кодируются `encodeMenuRect` в YYUV кэш-строку с частичным обновлением (menu_render_linux.go:139-211; ui.go:128-145). [из исходников]
9. **Видео-слой.** X-клиенты могут стримить кадры NV16 720×480 (691 200 байт) в unix-сокет `/run/z50-control/video`; пакет отображается только если X-стол виден и A8-плоскость непрозрачна (video_plane_linux.go:18-79; main_linux.go:257-259). [из исходников]

---

## 4. Рабочий стол

- **X-сервер:** Xvfb `:0`, `-screen 0 720x480x24 -fbdir $XDG_RUNTIME_DIR -nocursor -nolisten tcp -s 0 -noreset` ([r102]/src-desktop/session.sh:7). [из исходников]
- **WM:** JWM (`jwm -f /opt/z50/jwmrc`, session.sh:18); при наличии XFCE — дополнительно xfsettingsd (session.sh:22-24); раскладка `setxkbmap -rules evdev -model pc105 -layout us` (session.sh:25). На QEMU-скриншоте r102 видны окна JWM, xfsettingsd, xfce4-settings-manager ([runs]/r102-home.log:141-200). [проверено]
- **Сессия:** pivot_root из initramfs невозможен, поэтому overlay переносится `MS_MOVE`, chroot в `/run/z50-x/root`, `setpriv --reuid=1000` → `dbus-run-session -- session.sh` (xdesktop_linux.go:212-233). [из исходников]
- **Слои squashfs:** базовый слой — DESK93.SFS с карты (или сборка в `/run` из частей `X<hash>.000…` по 16 МиБ с проверкой каждого 1 МиБ по sha256-индексу, вшитому в initramfs — assembleDesktop/verifyDesktopBlocks, xdesktop_linux.go:238-354); медиа-слой — части `M<hash>.000…`, тот же механизм (xdesktop_linux.go:439-456). Монтирование — `sh /etc/z50-desktop/mount.sh <base> [media]` через busybox (xdesktop_linux.go:457-461). [из исходников]
- **Сколько читается с SD при загрузке:** базовый слой 215,4 МБ + медиа-слой 83,8 МБ = **299,2 МБ** обязательного чтения (r102; [оценка] по манифесту). Замеры r99: image-verified 47,65 с ≈ 4,5 МБ/с; медиа Δ21,6 с ≈ 3,9 МБ/с; при этом прямой O_DIRECT-замер `perf sd` показывает `direct SD read: 16777216 bytes in 1.489516749s, 10999 KiB/s` ([runs]/r99-live-timing:36-37). Расхождение «4,5 против 11 МБ/с» я объяснить из прочитанного не могу — см. §9. [проверено+оценка]
- **Что такое DESK93.SFS:** squashfs-слой рабочего стола (Debian armel userland: Xvfb, JWM, XFCE-настройки, браузер/YouTube-скрипты, VLC в медиа-слое); имя наследуется от комплекта r93-desktop-webkit (build_lcd_release.py:346-353). В card_root лежит полной копией для картридера, на камере читается частями и собирается в RAM (xdesktop_linux.go:235-237). [из исходников]
- **Часы:** при старте с epoch время выставляется по времени создания squashfs до первого NTP (xdesktop_linux.go:429-437). [из исходников]

---

## 5. H.264: состояние на 6 декабря

**Файлы в дереве** ([дерево]/kernel/):

| Файл | Назначение | Статус |
|---|---|---|
| z50_h264_regs.h (76 строк) | Интерфейс декодера C2.60: патч коэффициентов, подача потока, ACK прерываний, конфигурация сессии (банки 3840×2160 NV12), reset с задержкой, тактирование через общий CLKSTOP 0x04280080, ресурсные линии 0x04281000, PD1 submit/ack, `z50_codec_take_frame` (z50_h264_regs.h:33-76) | [из исходников] |
| z50_h264_regs.c (304 строки) | Реализация операций из .h | [из исходников] |
| z50_gevg_submit.c/.h | Подача команд в два канала GEVG: списки ≤64 КиБ, выравнивание 8, запись режима в 0x1214 и «звонка» в порты 0x10d0+16i (z50_gevg_submit.c:16-39) — т.е. вопрос о doorbell GEVG из [coord]:61 закрыт на уровне кода | [из исходников]; на камере декодом не подтверждено |
| z50_h264_platform.c (435 строки) | Платформенный драйвер `nikon,z50-h264`: резерв-пул DMA из DT, sysfs `dma_probe`/`test_4k`/`test_core`/`test_pd1`; раскладка: слэб 128 МиБ (2×64 МиБ входных банков) + слэб 128 МиБ (8 кадров 3840×2160 NV12 + 2 рабочих по 12 МиБ) + слэб 64 МиБ (5 кадров), проверка CPU-маппингов обоих концов каждого банка (z50_h264_platform.c:16-28,52-120) | [из исходников] |
| kernel/h264_memory_check.py | Проверка резервации декодера на живой камере без MMIO (шапка) | [из исходников] |
| kernel/h264_reference.py | Генерация эталонного IDR и проверка видимых байтов дампа декодера (шапка) | [из исходников] |
| kernel/test_z50_h264_regs.py | Сравнение скомпилированных операций с кодом C2.60 на симулируемом MMIO (Unicorn) (шапка) | [из исходников] |
| kernel/test_h264_pool_arm.py | Загрузка декодерного ядра на QEMU virt и прогон DMA-аллокатора (шапка) | [из исходников] |
| kernel/test_h264_power_usb.py | Один цикл PD1 на загруженной камере после LCD (через bt_console) (шапка) | [из исходников] |
| kernel/build_h264_memory_probe.py | Сборка R102 SD-файлов для теста DMA-резервации декодера (шапка) | [из исходников] |

**Комплекты в `out/` (по датам файлов):**

| Комплект | Дата | Состав | Назначение |
|---|---|---|---|
| h264-linux-memory-probe | 5.12 22:36 | только SAPP/LNXSTG/Z50.DTB (+board.dts) | бут-файлы для проверки резервации h264-dma-pool ([coord]-период) |
| h264-linux-platform-probe | 5.12 23:32-23:34 | полный набор (INITRD/ZIMAGE/…) + qemu-pool-test.log | платформенный драйвер, только probe |
| h264-linux-pd1 | 6.12 14:05-14:06 | полный набор + qemu-pool-test.log | цикл PD1 |
| h264-linux-core | 6.12 17:32-17:33 | полный набор + qemu-pool-test.log + usb-install.json | ядро с test_core (полный цикл ядра декодера) |

**Замеры и результаты на камере (свежие, [проверено]):**

- `h264-linux-memory-live.txt` (boot 564881aa): `/proc/iomem` показывает резанные окна RAM вокруг пула; `/proc/device-tree/reserved-memory/h264-dma-pool` существует (alignment/alloc-ranges/no-map); на 24070000.video-codec — `waiting_for_supplier` (поставщик ещё не привязан); `/run/z50-log/H264TEST` содержит `h264_feed.py`, `h264_memory_check.py`, `input-reference.json`, `r102-boot-backup` (строки 1-33).
- `h264-platform-r102.txt` (тот же boot): `modalias = of:Nvideo-codecT(null)Cnikon,z50-h264`, `waiting_for_supplier=0`; в `/proc/interrupts` — только arch_timer, mmc0, dwc3 (прерывание декодера ещё не стреляло) (строки 3-21).
- `h264-pd1-*`, `h264-after-pd1-820a9536.txt` (6.12, boot 820a9536) — цикл PD1; не читал содержимое (бюджет), факт проведения — имена файлов. [проверено частично]
- `h264-core-60908bd3-confirmed.txt` (6.12 17:47, boot 60908bd3, самый свежий):
  - `/run/lcd.log` → `lcd-init PASS: repeating frame flag, YYUV scanout in reserved DDR` (строки 14-27);
  - `test_4k` → `pool=0xa9000000 size=0x14000000 … work_banks=2x12MiB layout_4k=verified` (строки 30-33);
  - `test_core reset-after-lcd` → dmesg: `codec local flags: 0x0 -> 0xf -> 0x0`, `codec core verified: PD1, clocks, reset, flags, power-off` (строки 43-47);
  - контроль неизменности LCD/клоков после цикла: `04287000: 00003110 …`, `04281040: dd900900`, `04280080: 01ffc1ff` (строки 48-54).
- `gevg-baseline-60908bd3.txt` (6.12 17:47): базовый лог того же boot — `perf`, список драйверов (включая `z50-h264`), содержимое H264TEST: `HC06TEST.264`, `HC06TEST.JSON` (тестовый поток уже на карте) (строки 3-27).

**Stock-трейс (эталон поведения штатной прошивки):** `out/h264-stock-trace/stock-run10/report.json` — 187 выборок за 24 540 мс, 141 продвижение кольца, фазы client/frame/no_client/unknown с доменными статусами и клок-словами; `decoder_setups`: слот 0, 13 банков, params[0]=8 294 400; **148 кадров** дампа совпали по хешам с кадрами `DSC_0002.MOV` (`matching_frames`); патч-память 4096 Б совпадает с `C2.60 eg.bin` (offset 30360692); `stock_coefficients_match_rom: true`; предупреждений нет. Итого: полный снимок «как штатка декодирует 4K» получен и размечен. [проверено]

**Итог по H.264 на 6.12:** резервируемый DMA-пул 0xa9000000+0x14000000 работает и проверен на камере; платформенный драйвер жив; ядро декодера подтверждает цикл PD1/клоков/reset/flags/power-off после включённого LCD; подача потока (HC06TEST) подготовлена, но подтверждения успешно декодированного кадра под Linux в прочитанных файлах нет. [проверено]

---

## 6. Что работает / что нет под Linux

| Подсистема | Статус | Где видно |
|---|---|---|
| LCD 720×480 YYUV | Работает [проверено] | `lcd-init PASS` — [runs]/h264-core-60908bd3-confirmed.txt:14-27; `display.open width=720` — [runs]/r99-live-timing:14 |
| Сплаш/меню без X, курсор | Работает [проверено] | `stage=display.first-frame desktop-splash` — [runs]/r99-live-timing:21; menu_render_linux.go:139-211 |
| Xvfb+JWM (+XFCE settings) | Работает [проверено] | `desktop.x11-ready elapsed=1m55.8` — [runs]/r99-live-timing:27 |
| Клавиши камеры (EX MCU) | Работают (приёмник событий, опрос 250 мкс) [из исходников] | exmcu_linux.go:701 (`cameraButtonEvents`), 453 (`Sleep(250 * time.Microsecond)`); main_linux.go:218-220 |
| Тач-панель | Воркер `panel-touch` есть; подтверждения в прочитанных логах нет [из исходников/пробел] | main_linux.go:507-513; panel_touch_linux.go:136 |
| USB device (ttyGS0-консоль, recovery, install) | Работает [проверено] | [runs]/r102-usb-install.txt:29-30; [runs]/h264-usb-20261206-101513.txt:70,191; main_linux.go:573-582 |
| Bluetooth (BCM43455, HCI UART, gamepad HID) | Работает [проверено] | [README.md](../../../../../README.md):92-131 (r77–r83); ui.go:154-228; манифест r84 ([r102]/manifest.json:93) |
| Wi-Fi (BCM43455 SDIO) | Код и DT есть; подтверждения перечисления/ассоца в прочитанных логах r99–r102 нет [из исходников/пробел] | wifi_linux.go:41-195; z50-wifi-sdhci.patch; примечания r86/r87 «pending hardware test» — [r102]/manifest.json:94-96 |
| Журнал ядра на карту (PIO SDHCI) + диод | Работает [проверено] | [runs]/r99-live-timing:4-27 (файл boot-*.log с камеры); [README.md](../../../../../README.md):76; z50-stage-led.patch |
| Сенсор-захват (съёмка) | Не реализовано в Linux; в out есть только исследование `input-capture-r1` [оценка] | листинг `[дерево]/out` (input-capture-r1); в дереве нет драйвера сенсора |
| HDMI | Не реализовано; план R5→R6 из [coord] не выполнялся [оценка] | нет hdmi_linux.go в корне дерева (листинг); [coord]:41,195-197 |
| Звук | Не установлен по прочитанному (в медиа-слое есть vlc_smoke.py, но подтверждения звука в логах нет) [пробел] | листинг `[r102]/src-desktop` (vlc_smoke.py) |
| Подсветка/LED | LED-регистр z50led=0x04282020 используется как канал разметки; initLED при старте [из исходников] | release board.dts:9 (z50led); main_linux.go:557; led_linux.go |
| Второе ядро (SMP) | Работает: `smp: Brought up 1 node, 2 CPUs` (QEMU) и `Online CPUs 0-1`, selftest cpu0/cpu1 на камере [проверено] | [runs]/r102-home.log:49; [runs]/r99-live-timing:13,18-20 |

---

## 7. Устройство сборки и установки

- **Сборка комплекта:** `python build_lcd_release.py --ddr2g --kernel-dir <каталог ядра> --wifi-report … --wifi-tools … --desktop-image … --bluetoothd … --media-image … --youtube-library … out/<имя>` (build_lcd_release.py:395-408). Внутри: Go-кросс-сборка `GOOS=linux GOARCH=arm GOARM=7,softfloat CGO_ENABLED=0` (134), генерация lcd_sequence (122), initramfs cpio.gz (dev/, init, BCM4345C0.hcd из штатного образа, прошивки brcm из WLANID.BIN, soft-float Wi-Fi tools с проверкой ELF, метаданные слоёв image.blocks/image.sha256/media.blocks/…, bluetoothd armel с фиксированным sha256) (137-236, 141-165, 215-223); правка board.dts: initrd-end, `z50_stages.lcd_mode=0`, `z50.logdev`, при «раннем SD»-ядре — `loglevel=3` + `z50_stages.sd_handover_ms=3000` (241-247), удаление ложного simple-framebuffer RGB565 (248-250), 2-ГиБ память 0x80000000+0x80000000 (251-254), UART BT и Wi-Fi SDIO узлы (33-58, 257-259), резервации radio/bt-config/boot-service (262); проверка конфига ядра на все обязательные опции (271-282, 342-350); манифест с регионами и sha256 (266-336); `write_kit` из sapp/build_sapp_linux.py кладёт SAPP.BIN/LNXSTG.BIN/BOOTLOG/KERNLOG (354-355); DESK93.SFS, YT101.ZIP, части M*.000, prepare-card.ps1, копии `src/` и `src-desktop/` (356-390). [из исходников]
- **Загрузочная стадия LNXSTG.BIN:** генерируется linux_stage.py из манифеста (адреса регионов, CRC32 файлов, проверка `zImage`-магии 0x18286f01 и DTB `d00dfeed`, вход `cpsid if` + `bx` в zImage) — linux_stage.py:22-90. Профиль sapp2 = 2 CPU, окно 0xa0000000/0x40000000 (release.py:12-19). [из исходников]
- **Родственная сборка «по измерениям»:** release.py пакует ядро с measurements.json (профили single/smp/full/sapp1/sapp2) на базе z50-bringup.dts — это путь стендовых/приёмочных комплектов (release.py:12-160); z50-bringup.dts — минимальное дерево (chosen, память, GIC 0x04301000, таймер 48 МГц) (z50-bringup.dts:1-33). [из исходников]
- **Установка на карту:** (а) `prepare-card.ps1` — первоначальная заливка FAT-карты из ПК ([r102]/prepare-card.ps1); (б) без извлечения карты — `python bt_console.py install out/<комплект>` ([README.md](../../../../../README.md):105) либо вручную `upload begin/data/end` + `activate`; факт: [runs]/r102-usb-install.txt:1-30. [проверено]
- **Размеры r102:** zImage (Image) 6 618 036 Б, INITRD.GZ 11 089 460 Б, DTB 3 145 Б, DESK93.SFS 215 404 544 Б, медиа 83 763 200 Б, YT101.ZIP 9 268 563 Б ([r102]/manifest.json:107-164). [проверено]

---

## 8. Рекомендации COORD-SUMMARY от 4 декабря → статус в дереве (6 декабря)

Проверял по исходникам дерева и свежим логам; источник рекомендаций — [coord].

| # | Рекомендация | Статус | Ссылка |
|---|---|---|---|
| 1 | `loglevel=7 → 3` | **Реализовано** | build_lcd_release.py:243-247 (подмена при наличии символа `sd_handover_ms`); `[r102]/release/board.dts:9` (`bootargs = "… loglevel=3 …"`); cmdline живой камеры — [runs]/r99-live-timing:2 [проверено] |
| 2 | Задержка SD-хендовера параметром (2-3 с) | **Реализовано** (параметр + 3000 мс в DT) | z50-sd-handover-time.patch:7-21 (module_param, clamp 1000…60000, default 20000); DT `z50_stages.sd_handover_ms=3000` — `[r102]/release/board.dts:9`, build_lcd_release.py:245-247 [проверено] |
| 3 | Поднять такт SD-карты | **Не реализовано** (правок загрузочного SDHCI не найдено; правился только Wi-Fi-контроллер) | в дереве нет патчей к sdhci-milbeaut для 2a100000 (проверены 4 патча kernel/ + release-папка); фактически: слои читаются ≈3,9-4,5 МБ/с, но O_DIRECT уже 10999 КиБ/с — [runs]/r99-live-timing:24-25,37 [проверено] |
| 4 | X раньше медиа-слоя; монтировать до проверки | **Не реализовано** | startXDesktop по-прежнему собирает и монтирует медиа-слой до запуска desktop-session: xdesktop_linux.go:439-481 [из исходников] |
| 5а | Кандидат C1 — быстрый энкодер YYUV | **Реализовано** | lcd_pixels.go:61-79 (`encodeXRows`, пары, переиспользование слова) [из исходников] |
| 5б | C2 — скан без зеркальной RGBA-копии | **Реализовано** (прямой путь Xvfb→YYUV; RGBA-зеркало осталось только у курсора) | xdesktop_linux.go:141-148, 196-210 [из исходников] |
| 5в | C3 — «тихая консоль» | **Реализовано** (это тот же loglevel=3, п.1) | см. п.1 [проверено] |
| 5г | C4 — задержка LCD-реплея | **Не реализовано**: реплей по-прежнему 2 мс на poke (1082 poke ≈ 2,2+ с) | lcd_linux.go:187-189 [из исходников] |
| 5д | Сократить XTest-задержки 12/65 → 5/15 мс | **Не реализовано** (по-прежнему 12 и 65) | desktop/input.py:79-80 [из исходников] |
| 6 | Прямоугольники damage вместо сравнения всего кадра; реже опрашивать кнопки | **Частично**: damage-счётчик XDamage + сравнение строк с обрезкой + бюджет 10 мс реализованы; полный переход на прямоугольники не сделан; кнопки всё ещё 250 мкс | xdesktop_linux.go:84-102,113-139,391-394; desktop/input.py:9-53; exmcu_linux.go:453 [из исходников] |
| 7 | RGBA scan-out (`lcd-mode rgba`) | **Команда есть с r49, по умолчанию не используется; результата на камере в прочитанных логах нет** | lcd_diagnostic_linux.go:85-134; дефолт yyuv/ui — menu_render_linux.go:99-112; grep по логам 5-6.12 упоминаний rgba-эксперимента не дал (проверены r99-live-timing, h264-*, r102-*) [из исходников/пробел] |
| 8 | Ядро: `-O2`, `PREEMPT`, `HZ=250`, `PERF_EVENTS`, `NEON=n` (+Thumb-2 отдельно) | **Не реализовано** в r102 | `[r102]/release/kernel.config:100-101` (PREEMPT_NONE), :388 (HZ_100), :167 (CC_OPTIMIZE_FOR_SIZE), :455 (NEON=y); PERF_EVENTS/THUMB2_KERNEL в выборке не встретились [проверено] |
| 9 | HDMI (R5→R6) | **Не начато** | нет hdmi-файлов в корне дерева (листинг) [из исходников] |

Примечание к п.3: имя комплекта r102 — `linux-r102-early-desktop`, где «early» относится к раннему SD-хендоверу (early_sd = наличие символа `sd_handover_ms` в System.map, build_lcd_release.py:243,352-353), а не к порядку X/медиа.

---

## 9. Открытые вопросы и пробелы (что установить не удалось)

1. **Нет полного журнала холодной загрузки r102 с камеры в дереве.** `h264-boot-reservation-kmsg.txt` пуст (0 байт); резервная копия бут-лога лежит на карте (`/run/z50-log/H264TEST/r102-boot-backup`, [runs]/h264-linux-memory-live.txt:33) и в дереве не выгружена. Хронология §1 собрана по r99; для r102 тайминги boot-фазы не подтверждены. Проверено: `ls -t camera-runs | grep r10*`, содержимое перечисленных файлов.
2. **Расхождение скоростей SD:** прямой O_DIRECT 16 МиБ за 1,49 с (≈11 МБ/с) против фактических ≈3,9-4,5 МБ/с при чтении слоёв (r99). Не читан `dmesg 250` из того же файла (за лимитом чтения) — там могут быть подсказки (частота контроллера, ошибки). [проверено/не объяснено]
3. **Wi-Fi на камере:** в прочитанных логах r99–r102 нет ни `wlan0`, ни результата `wifi probe`. Статус «перечисление не подтверждено» (совпадает с пометками r86/r87 в манифесте). Проверено: [runs]/h264-platform-r102.txt (прерывания), [runs]/r99-live-timing, логи h264-*.
4. **RGBA scan-out на железе** так и не проверен (см. §8 п.7) — самый дешёвый незакрытый опыт из [coord].
5. **Декодирование H.264 под Linux:** тестовый поток HC06TEST.264 уже на карте ([runs]/gevg-baseline-60908bd3.txt:21-27), но в прочитанных файлах нет записи об успешном `take_frame`/совпадении пикселей. Логи `h264-pd1-820a9536*.txt`, `h264-v8-linux-before.txt`, `h264-hc07-linux.txt` в этот прогон не читались (бюджет).
6. **Звук, HDMI, захват сенсора** — статусы не установлены (§6); специализированных файлов в корне дерева нет.
7. **GEVG doorbell:** `z50_gevg_submit.c` реализует подачу в порты 0x10d0+16i и слово режима 0x1214 со ссылкой на C2.60 (z50_gevg_submit.c:28-38) — но реальной GEVG-команды на камере в прочитанных логах нет; вопрос «жив ли блок» остаётся открытым.
8. **Прерывание декодера** ни разу не стреляло в прочитанных логах (`/proc/interrupts` без строки кодека, [runs]/h264-platform-r102.txt:9-16) — либо декодер ещё не запускали, либо IRQ-номер/маскирование требуют проверки.
9. **`h264-linux-memory-live.txt` показывает MemTotal 1 718 588 КиБ** при 2-ГиБ профиле (строка 35) — согласуется с резервацией 320 МиБ пула + radio/bt-config, но точную арифметику резерваций из DT этого boot я не читал (Z50.DTB комплекта memory-probe не открывался).
10. **EX MCU:** обработчик семейства 0x11 в прошивке MCU по-прежнему не найден ([README.md](../../../../../README.md):120); диалог идёт через ответы `{6,0}/{5,0}/{8,0}`.

**Что именно проверено (для честных «не найдено»):** корень дерева (листинг), [README.md](../../../../../README.md), main/xdesktop/lcd/lcd_pixels/lcd_diagnostic/menu_render/ui/debugshell/wifi/video_plane .go, release.py, linux_stage.py, build_lcd_release.py, z50-bringup.dts, kernel/{z50-sapp.config, z50-wifi.config, все 4 патча, z50_gevg_submit.*, z50_h264_regs.h, z50_h264_platform.c (первые 120 строк), шапки 6 py-скриптов}, out/linux-r102 (листинг, manifest.json, release/board.dts, release/kernel.config — grep по 30+ опциям, src-desktop/session.sh), out/camera-runs (листинг -t, r102-home.log, r102-usb-install.txt, r99-live-timing (первые 150 строк), h264-core-60908bd3-confirmed.txt, h264-usb-20261206-101513.txt, h264-linux-memory-live.txt, h264-platform-r102.txt, gevg-baseline-60908bd3.txt), out/h264-* (листинги + stock-run10/report.json), lcd_sequence.txt (счётчик poke), desktop/input.py (первые 80 строк), grep по *.go на Sleep. Не читались: kernel/src (по регламенту), http/vlc/youtube/bt-скрипты рабочего стола, часть логов camera-runs до r98, версии v2-v9 stock-trace.
