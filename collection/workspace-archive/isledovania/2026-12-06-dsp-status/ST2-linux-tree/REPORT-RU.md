# ST2: дерево `линукс\`, кит r102, GEVG и десктоп — статус на вечер 2026-12-06

## Сводка
- С момента аудита (день 2026-12-06) в дереве правились ТОЛЬКО файлы H.264/GEVG-трека: `kernel\z50_h264_regs.c/.h`, `z50_h264_platform.c`, `test_z50_h264_regs.py`, `build_h264_memory_probe.py`, тесты; десктоп-код не тронут (последняя правка 12-05 05:43).
- Кит r102 (`out\linux-r102`, имя `linux-r102-early-desktop`) остаётся новейшим полным китом; выпускной набор не пересобирался после 12-05 05:43.
- На карте теперь ядро с драйвером `z50-h264`: заменены LNXSTG.BIN, SAPP.BIN, Z50.DTB, ZIMAGE; INITRD.GZ бит-в-бит равен r102, DESK93.SFS и M22A9C5A.* — r102. Последняя подтверждённая загрузка — сборка `first-picture` (boot 857fbbba, 19:22): получен первый реальный декодированный кадр H.264. Сборка `sequence8` (19:29) на камере записью пока не подтверждена.
- GEVG (`z50_gevg_submit.c/.h`): существует, в ядро камеры не компилируется, Go не использует; 12-06 добавлены QEMU-тесты `z50_gevg_submit`.
- Видео в Go: есть видео-плоскость NV16 384x256 под X (unix-сокет `/run/z50-control/video`), источник кадров — программный GStreamer (`lcd_video.py`); аппаратный декодер к плоскости ещё НЕ подключён.
- Рекомендации аудита по UI: клик-задержки 5/15 — не начато; XDamage-прямоугольники — не начато (есть смежный scan-budget); таймеры стоимости кадра — есть; X до медиа-слоя, mount до verify, медиа одним файлом, ядро -O2/PREEMPT/250 Гц — не начато.

## a. Проверка утверждений аудита

### 1. Кит r102 — новейший; ядро 6.1.176; bootargs — ДЕРЖИТСЯ
- `out\linux-r102` — максимальный номер среди `out\linux-rNNN` (r1…r102, новее нет) [К].
- `out\linux-r102\release\manifest.json:5`: `kernel_revision: linux-6.1.176.tar.xz sha256 aa19772d…`; имя кита `linux-r102-early-desktop` [К].
- `out\linux-r102\release\board.dts:9`: bootargs содержат `loglevel=3`, `z50.testcpus=2`, `z50_stages.sd_handover_ms=3000` [К].
- Файлы кита датированы 2026-12-05 05:43 (ZIMAGE, DESK93.SFS 215 МБ, INITRD.GZ, M22A9C5A.000-.004 по 16 МиБ, YT101.ZIP 9.3 МБ, prepare-card.ps1) [К].

### 2. kernel.config r102 — ДЕРЖИТСЯ, без изменений
`out\linux-r102\release\kernel.config` (mtime 12-04 14:44): `CONFIG_PREEMPT_NONE=y` (+`# CONFIG_PREEMPT_VOLUNTARY is not set`), `CONFIG_CC_OPTIMIZE_FOR_SIZE=y` (+`# CONFIG_CC_OPTIMIZE_FOR_PERFORMANCE is not set`), `CONFIG_HZ_100=y` (+`# CONFIG_HZ_250 is not set`), `# CONFIG_THUMB2_KERNEL is not set`, `CONFIG_NEON=y`, `# CONFIG_DMADEVICES is not set`, `# CONFIG_PERF_EVENTS is not set`, `CONFIG_SQUASHFS=y` c `SQUASHFS_ZLIB=y`, `SQUASHFS_XZ=y`, других компрессоров нет [К].

### 3. Десктоп-код — частично ИЗМЕНИЛОСЬ против формулировок аудита
- `main_linux.go:401-408`: НЕ фиксированные 25 fps, а адаптивный интервал X-рендера: 1/15 с по умолчанию; 1/25 с при активном XDamage или в течение 400 мс после ввода; 1/6 с при простое >1 с. Потолок 25 fps сохранён [К].
- `xdesktop_linux.go`: XDamage — по-прежнему счётчик поколений, не прямоугольники: `needsScan` (стр. 86-102, чтение 4-байтового счётчика + дебаунс 350 мс); источник — `src-desktop\input.py:13-48` (watch_damage, mmap `damage`) [К]. НОВОЕ против аудита: построчный скан с бюджетом `scanBudget` (10 мс на камере: `main_linux.go:393`, `xdesktop_linux.go:113-122`) и усечение неизменённых 32-байтовых блоков по краям строки (`xdesktop_linux.go:130-138`) — эволюция «полнострочного сравнения», но не rect-driven [К]. `encodeXRows`/`copyLCDRect` используются (`xdesktop_linux.go:145-147`) [К].
- Верификация базового слоя ДО монтирования — держится: `xdesktop_linux.go:401-428` (суперблок + полный sha256 или поблочная проверка по 1 МиБ), монтирование на стр. 457-460 [К].
- Медиа-слой собирается в RAM до старта X — держится: `xdesktop_linux.go:438-456` (`assembleDesktop` медиа → mount.sh → `desktop-session` на стр. 480, X стартует внутри сессии) [К].
- `src-desktop\input.py:79-80`: XTest-задержки 12 и 65 мс — без изменений [К].
- `src-desktop\session.sh`: Xvfb с `-fbdir` (стр. 7), `jwm -f` (18), два `python3 input.py` (20-21, один с `--damage`), xfsettingsd/xfconf (22-32) — без изменений [К]. НОВОЕ: маркеры готовности `wm-ready` (jwmrc:2) и `input-ready` (input.py:72), их ожидание в `xdesktop_linux.go:512-531` [К].
- `lcd_linux.go:189`: `time.Sleep(2 * time.Millisecond)` между poke — точно строка 189, без изменений [К]. НОВОЕ в файле: инициализация NV16-плоскостей Y 0x200000+/UV 0x280000+ (стр. 148-152) [К].
- `build_lcd_release.py:364-371`: медиа-слой режется на части по 16 МиБ (`M<hash7>.NNN`) — держится [К]; стр. 248-249: «Hardware is YYUV, not RGB565» + удаление framebuffer-узла из DTS — держится [К].

### 4. GEVG — держится, с прогрессом в тестах
- `kernel\z50_gevg_submit.c` (1266 Б, 12-05 21:08) и `.h` (696 Б) существуют; `.c` — `z50_gevg_submit()`: две командные очереди (порты 0x10d0/0x10e0), запись 0x1214/0x1298 [К].
- В ядро камеры НЕ компилируется: `kernel\buildvm\h264-probe.sh:20-23` кладёт в `drivers/soc/` только `z50_h264_platform.c`, `z50_h264_regs.c/.h` и добавляет `obj-y` только для них [К].
- Go не использует: `grep -l gevg *.go` в корне дерева — пусто [К].
- НОВОЕ С АУДИТА: `kernel\test_z50_h264_regs.py` (12-06 19:06, 26 КБ) собирает `z50_h264_regs.c` + `z50_gevg_submit.c` в тестовое QEMU-ядро и вызывает `z50_gevg_submit` (стр. 345, 472, 476) — примитив GEVG покрыт QEMU-тестом, в продуктовое ядро не входит [К].
- `lcd-mode rgba` существует: `lcd_diagnostic_linux.go:85-135` (`cameraLCDMode`, case `rgba` стр. 94-95: format 0x30000, stride 2880) [К].
- Итог по GEVG: 2D-блок на стадии «проверенный примитив + тесты в QEMU»; platform-драйвера и userspace-потребителя нет [О].

## b. Что изменено недавно (mtime >= 2026-12-05 00:00)
Скрипт: [`list_recent.py`](list_recent.py) в этой папке, запуск `python -I list_recent.py <depth:path>…` (depth 0 = только папка, 99 = рекурсия). Полные списки им получены; ниже — суть.

- Верх [`линукс\`](../../../linux-r1-r102/) (9 файлов): `main_linux.go`, `lcd_linux.go`, `xdesktop_linux.go` (12-05 05:41), `build_lcd_release.py` (05:42), `video_plane_linux.go`, `video_plane_pixels.go`, `video_plane_pixels_test.go`, `lcd_sequence.txt` (05:43), `bt_console.py` (12-05 23:34) — всё ДО аудита [К].
- `out\linux-r102\src\` (9): те же Go-файлы + bt_console.py — копии в кит [К].
- `out\linux-r102\src-desktop\` (10): `test_browser_arm.py`, `video_timing.py`, `browser.py`, `pack_youtube.py`, `launch.sh`, `smoke.py`, `lcd_video.py`, `youtube.py`, `jwmrc`, `mount.sh` (12-05) — YouTube/LCD-видео/лаунчеры; `input.py`, `session.sh`, `build-rootfs.sh` НЕ менялись [К].
- `kernel\` (13): `z50_gevg_submit.c/.h`, `h264_reference.py`, `h264_memory_check.py` (12-05 вечер); `buildvm\h264-probe.sh` (12-06 11:45); `build_h264_memory_probe.py` (17:24), `z50_h264_regs.h/.c` (19:05), `test_z50_h264_regs.py` (19:06), `z50_h264_platform.c` (19:25), `test_h264_pool_arm.py` (19:26), `test_h264_power_usb.py` (19:28) [К].
- `kernel\buildvm\`: новее порога только `h264-probe.sh`; `build.sh`, `rebuild.sh`, `post.sh`, `vm.py` — от 11-20 [К].
- Строго ПОСЛЕ аудита (вторая половина 12-06): только H.264/GEVG-трек — перечисленные файлы kernel\ + `out\h264-linux-first-picture` (19:11), `out\h264-linux-sequence8` (19:29), записи в `out\camera-runs` (17:10-19:22) [К].
- Кроме H.264-драйвера другая сессия: собрала и установила на карту новые ядра, вела журнал запусков (`out\camera-runs\first-frame-877dae21.txt`, `first-picture-857fbbba.txt`, `h264-core-60908bd3-confirmed.txt`, `gevg-baseline-60908bd3.txt`), добавила QEMU-тесты регистров/GEVG. Десктоп, UI, bootargs, init-цепочка — без изменений со времени аудита [К].

## c. Сборка и установка H.264-ядра
- Сборка: в QEMU-ВМ (`kernel\buildvm\vm.py`; `h264-probe.sh:2` — «scratch overlay of the VM that produced the R99/R102 kernel»). Дерево `/w/r76-src` (linux-6.1.176), `O=/w/r85-wifi-out` — ТА ЖЕ сборочная ветка/конфиг, что у выпускного ядра: перед патчем проверяется sha256 Image == `3a66bcbb…` (это ровно `direct_kernel.Image_sha256` манифеста r102) (`h264-probe.sh:15`), затем копируются `z50_h264_platform.c`, `z50_h264_regs.c/.h` в `drivers/soc/`, добавляются `obj-y`-строки (20-23), `make zImage` [К].
- Компилируемые источники: только `z50_h264_regs.c/.h` + `z50_h264_platform.c`; `z50_gevg_submit.c` НЕ входит (только в QEMU-тесте) [К].
- Упаковка/установка: хост-скрипт `kernel\build_h264_memory_probe.py` — берёт базовый кит (r102), проверяет ZIMAGE по манифесту, воспроизводит загрузочную цепочку (LNXSTG/SAPP должны совпасть бит-в-бит до замены, стр. 26-28), добавляет в board.dts узел `video-codec@24070000` (compatible `nikon,z50-h264`, irq 78, `memory-region`) и reserved-memory `h264-dma-pool` (0xa9000000, 320 МиБ), пересобирает `Z50.DTB`, `LNXSTG.BIN`, `SAPP.BIN`, кладёт `ZIMAGE` + `INITRD.GZ` [К].
- Продукт: `out\h264-linux-sequence8\manifest.json` и `out\h264-linux-first-picture\manifest.json` — card_root = LNXSTG.BIN (8412), SAPP.BIN (448), Z50.DTB (3517, sha e8905fa0… одинаков в обеих), ZIMAGE (6634676; sha `cf2ea2bd…` у first-picture, `3d4a51a3…` у sequence8 — два разных билда одного размера), INITRD.GZ (sha `bbc0b8ad…` — ПОЛНОСТЬЮ равен initramfs r102, `release\manifest.json:61`) [К].
- Итог для карты: заменены только ядро + DTB + стейджинг (LNXSTG/SAPP/Z50.DTB/ZIMAGE); initramfs и DESK93.SFS/M22A9C5A.* остаются r102 → да, «ядро заменено поверх остального r102» [К]. ZIMAGE 6 634 676 Б против 6 618 036 Б у r102 (+≈16.6 КиБ — два новых объекта) [К,О]. На SD лежит `r102-boot-backup` [К].
- Конфиг: НЕ отличается — то же дерево/конфиг r85-wifi-out; `sequence8\qemu-pool-test.log:2`: `Linux version 6.1.176 … #1 SMP 2026-11-22T00:00:00Z` (тот же KBUILD_TIMESTAMP, что и у release-ветки) [К].
- Испытания: QEMU (`qemu-pool-test.log:116-132`): pool 0x60000000/320 МиБ, `Z50_POOL_PASS`, `Z50_FRAME_STAGING_PASS`, `Z50_SEQUENCE_IDLE_PASS`. Камера: `h264-core-60908bd3-confirmed.txt` (17:47) — `dma_probe pool=0xa9000000 size=0x14000000 … work_banks=2x12MiB`, `codec core verified: PD1, clocks, reset, flags, power-off`; `first-picture-857fbbba.txt` (19:22) — `first-frame result=0 events=0x880 count=3 size=0xef86`, `picture handshake phase=2`, `frame_samples` с ненулевой строкой пикселей в bank 0, `bank -> reference frame: {0: 1}` — первый декодированный кадр [К].

## d. Видео в Go-приложении (PID 1)
- `video_plane_linux.go`: канал `videoPackets` (11-16); `screen.videoPlane(data)` — красит кадр в зарезервированную память сканout, только при видимом X, `alphaOpaque`, режиме `yyuv` (18-27); `videoPlaneServer()` — unix-сокет `/run/z50-control/video`, chown 0:1000 (29-49); `streamPlane()` — читает кадры по `videoBytes`, подтверждает байтом 0x01, пишет `stage=video.plane frames=… elapsed=…` (51-79) [К].
- `video_plane_pixels.go`: `paintVideoPlane` — NV16: Y в 0x200000+, UV в 0x280000+, окно 384x256 в центре 720x480, альфа OSD 0x180000+ очищается/восстанавливается (7-39) [К].
- `main_linux.go`: `case packet := <-videoPackets` в gui() (257-259, показ только при видимом X); при уходе с X — `videoPlane(nil)` (373-375) [К].
- `xdesktop_linux.go:537-543`: `videoPlaneServer()` стартует после готовности X [К].
- Плеера в Go НЕТ: источник кадров — Python в chroot: `src-desktop\lcd_video.py` — GStreamer `avdec_h264 max-threads=2 ! videoscale ! video/x-raw,format=NV16,384x256` → appsink → сокет (37-42, 81-95), GTK-окно плеера (98-148); `youtube.py:93` проверяет сокет для режима LCD [К].
- Аппаратный декодер к плоскости НЕ подключён: ни Go, ни скрипты не показывают его вывод; `desktop\h264_feed.py` (новое, 12-05 21:57, в кит r102 не входит) — упаковщик AVC-потока из Nikon MOV для тестов декодера (access units, bank-подписи, `--camera-test`), не показ [К].
- Итог: рабочее видео сегодня = программный декод + видео-плоскость под X; путь «вывод z50-h264 → видео-слой» ещё не собран [К,О].

## e. Состав кита
- Xvfb + JWM: да — `build-rootfs.sh:8` (xvfb, jwm), `session.sh:7,18` [К].
- VLC в медиа-слое: да — медиа-SFS монтируется как apps-слой (`mount.sh:13-19`), при наличии `usr/bin/vlc` создаются `z50-vlc.desktop` и MIME-ассоциации (mount.sh:72-114), пункт меню jwmrc:5; сборщик требует медиа-слой для YouTube (`build_lcd_release.py:102-103`) [К]. Содержимое SFS по файлам не вскрывалось — [О] по коду сборки/монтирования.
- Wi-Fi/BT прошивки: да — `BCM4345C0.hcd`, `brcmfmac43455-sdio.bin/.txt` в initramfs (`build_lcd_release.py:141-149`), regulatory.db в wifi-tools (стр. 167) [К].
- python3-хелперы: да — `python3-minimal python3-gi` (build-rootfs.sh:8), два процесса `input.py` (session.sh:20-21) [К].
- `build-rootfs.sh` НЕ менялся (mtime 12-04 10:17): xvfb, jwm, xterm, matchbox-keyboard, xdotool, x11-utils, xauth, xfonts-base, fonts-dejavu-core, dbus-x11, libwebkit2gtk-4.1-0, glib-networking, ca-certificates, xkb-data, x11-xkb-utils, python3-minimal, python3-gi, gir1.2-gtk-3.0, gir1.2-webkit2-4.1, squashfs-tools, curl; VLC/прошивок там нет по замыслу (другие слои) [К].
- Добавилось в десктоп-слое (12-05): `youtube.py`, `lcd_video.py`, `pack_youtube.py`, `launch.sh`, обновлённые `browser.py`, `mount.sh` (bind YT101.ZIP, media/Card, VLC-entry), `jwmrc` (YouTube/LCD video) [К].

## f. Рекомендации аудита по UI/boot
- Клик-задержки 5/15 мс — НЕ НАЧАТО: `input.py:79-80` по-прежнему 12/65 мс [К].
- XDamage-прямоугольники — НЕ НАЧАТО как прямоугольники: в рендер передаётся только счётчик (`needsScan`, debounce 350 мс); сделан смежный шаг — scanBudget 10 мс и усечение строк по 32 Б (`xdesktop_linux.go:113-138`), ускоряющие скан, но не rect-driven [К].
- Таймеры стоимости кадра — ЕСТЬ (были и на момент аудита): `recordRender` — `menu_render_linux.go:120`, вызов на каждый кадр `xdesktop_linux.go:190`; консольная команда `perf` — `debugshell_linux.go:124`, на камере показывает `frames / cursor_frames / max_cursor_us` (лог `gevg-baseline-60908bd3.txt:3-4`, 12-06 17:47) [К].
- X до медиа-слоя — НЕ НАЧАТО: медиа собирается и монтируется до запуска desktop-session (`xdesktop_linux.go:438-480`) [К].
- Mount до verify — НЕ НАЧАТО: verify до монтирования (`xdesktop_linux.go:401-428` → mount 457) [К].
- Медиа-слой одним файлом — НЕ НАЧАТО: части по 16 МиБ (`build_lcd_release.py:364-371`; цикл в `assembleDesktop`, `xdesktop_linux.go:254-267`); на карте M22A9C5A.000-.004 [К].
- Ядро -O2 / PREEMPT / 250 Гц — НЕ НАЧАТО: r102-конфиг без изменений (a.2); H.264-ядро собрано с тем же конфигом [К].

## Что не проверено
- `out\h264-linux-first-frame`, `h264-linux-core`, `h264-linux-pd1`, `h264-linux-platform-probe`, `h264-linux-memory-probe`, `h264-stock-trace` — не открывались (только first-picture/sequence8) [Г].
- `out\camera-runs`: просмотрены только имена + 3 файла; остальной журнал (в т.ч. `first-frame-877dae21.txt`) не читался; установка sequence8 на камеру (после 19:22) записью не подтверждена [Г].
- Внутренности DESK93.SFS / M22A9C5A.* (наличие бинарника VLC, библиотек YouTube) не вскрывались [О].
- `desktop\youtube.py`, `browser.py`, `smoke.py`, `focus.py`, `video_timing.py` — читал точечно [Г].
- Папки `nka\`, `sapp\`, `firmware\`, `buildenv\`, `usbtrace\`, `__pycache__` — не осматривались; в `out\` не заходил дальше разрешённых папок (camera-runs — только имена) [Г].
- Расхождение размеров `bt_console.py` (корень 9105 Б, 12-05 23:34) и копии в `src\` (8459 Б) — не сравнивал [Г].
- Прямой `.config` ВМ (`/w/r85-wifi-out/.config`) не читался; вывод о конфиге H.264-ядра — из совпадения sha Image и лога сборки [К,О].

## Файлы-доказательства
- [`Z:\proshivka\линукс\out\linux-r102\release\board.dts`](../../../linux-r1-r102/out/linux-r102/release/board.dts) (стр. 9 — bootargs), `kernel.config`, `manifest.json`, `zImage`, `System.map`
- [`Z:\proshivka\линукс\main_linux.go`](../../../linux-r1-r102/main_linux.go), `xdesktop_linux.go`, `lcd_linux.go`, `lcd_diagnostic_linux.go`, `video_plane_linux.go`, `video_plane_pixels.go`, `build_lcd_release.py`, `menu_render_linux.go` (стр. 120), `debugshell_linux.go` (стр. 124)
- [`Z:\proshivka\линукс\out\linux-r102\src-desktop\input.py`](../../../linux-r1-r102/out/linux-r102/src-desktop/input.py), `session.sh`, `build-rootfs.sh`, `mount.sh`, `launch.sh`, `jwmrc`, `lcd_video.py`, `youtube.py`
- [`Z:\proshivka\линукс\kernel\z50_gevg_submit.c`](../../../linux-r1-r102/kernel/z50_gevg_submit.c), `z50_gevg_submit.h`, `z50_h264_platform.c`, `z50_h264_regs.c/.h`, `test_z50_h264_regs.py`, `build_h264_memory_probe.py`, `buildvm\h264-probe.sh`, `buildvm\build.sh`, `buildvm\rebuild.sh`, `buildvm\post.sh`
- [`Z:\proshivka\линукс\out\h264-linux-sequence8\manifest.json`](../../../linux-r1-r102/out/h264-linux-sequence8/manifest.json), `out\h264-linux-sequence8\qemu-pool-test.log`, `out\h264-linux-first-picture\manifest.json`
- [`Z:\proshivka\линукс\out\camera-runs\first-picture-857fbbba.txt`](https://github.com/n510z/z50-linux/blob/main/out/camera-runs/first-picture-857fbbba.txt), `h264-core-60908bd3-confirmed.txt`, `gevg-baseline-60908bd3.txt`
- [`Z:\proshivka\линукс\desktop\h264_feed.py`](../../../linux-r1-r102/desktop/h264_feed.py)
- Скрипт листинга: [`Z:\proshivka\isledovania\2026-12-06-dsp-status\ST2-linux-tree\list_recent.py`](list_recent.py)
