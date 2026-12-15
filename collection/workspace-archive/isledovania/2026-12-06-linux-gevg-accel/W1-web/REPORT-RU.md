# W1. Веб-исследование: Linux на фото/видео-камерах, блоки Milbeaut в mainline, быстрый старт на слабом ARM

Дата: 2026-12-06. Метод: только поиск и чтение веб-страниц (WebSearch/WebFetch), без скачиваний.
Наш контекст: Nikon Z50 (EXPEED 6 = Socionext Milbeaut M-10V / SC2000A, 2×Cortex-A7 @400 МГц без NEON/FPU, 2 ГБ DDR, SD 3–5,5 МБ/с), своё ядро Linux 4.19 soft-float, Xvfb-десктоп 720×480, CPU-конвертация BGRA→YYUV (35–50 мс/кадр), загрузка ≈2 мин (86 с чтение 299 МБ squashfs + 29 с холодный старт X). Неиспользуемые блоки: 2D GEVG (2 канала, списки команд), H.264 кодек, видео-слой + RGBA/OSD-слой дисплея со скейлером/блендером, HDMI, DMA.

Статусы: **[из документа]** — первичный источник (документ/код/man); **[статья]** — техническая статья/исследование; **[оценка]** — экстраполяция на наш проект; **[неподтверждено]** — источник не найден.

---

## Тема 1. GoPro и другие камеры: как устроен их Linux

### 1.1. GoPro GP1 = наш SoC (SC2000A / M10v)

Главный результат: камера-аналог «нашего» класса — это GoPro HERO6–HERO9, и её SoC — тот же Milbeaut, что у Z50, только полноценная 4-ядерная версия с NEON и RTOS-обвязкой.

- GoPro GP1 — это «Socionext Milbeaut SC2000A», внутреннее имя **M10v**, 8-е поколение Milbeaut DSC-процессоров; допускаются изменения по заказу GoPro. **[статья]** — https://gethypoxic.com/blogs/technical/socionext-gp1-sc2000a-study
- CPU: **Cortex-M0 Supervisor @100 МГц + четыре Cortex-A7 @600 МГц**; AMP-режим: **3 ядра — RTOS (T-Kernel), 1 ядро — Linux**; LPDDR PoP 1 ГБ (HERO6) или 2 ГБ (HERO7/8/MAX/9); eMMC Samsung 8 ГБ. **[статья]** — та же ссылка.
- Socionext официально анонсировала **совместную разработку GP1 с GoPro** для HERO6 Black (4K60). То, что GP1 «Ambarella» или «полностью свой» — миф: база — Milbeaut. **[из документа]** — https://www.prnewswire.com/news-releases/socionext-collaborates-with-gopro-on-gp1-image-signal-processor-the-magic-behind-hero6-black-300528789.html
- Официальный бриф SC2000 (серия M10V): 8-е поколение Milbeaut, ISP до **1.2 Gpixel/s** (в 3 раза быстрее прошлого поколения), **quad Cortex-A7 @660 МГц**, subLVDS, PCIe Gen2 x2, USB2.0, **встроенные 4K кодек, графику и видеовыход**. **[из документа]** — https://www.eu.socionext.com/assets/files/pr2017055-socionext-m10v.pdf и https://socionextus.com/wp-content/uploads/2017/07/SC2000__SNA-Info_high-res-.pdf (PDF, полный бриф)
- Загрузка HERO6+ (из реверса): BootROM → загрузка `boot.par`/`sdram.par` в CM0 → CM0 инициализирует LPDDR и раскладывает разделы в SDRAM → включает A7 → 4 ядра стартуют bootstrap → ядро 3 (shared mem, GPV, GPIO, клоки, прерывания) → ядра 0–2 — RTOS T-Kernel, ядро 3 — Linux. **[статья]** — https://gethypoxic.com/blogs/technical/socionext-gp1-sc2000a-study
- **Быстрый старт GoPro — это НЕ быстрый Linux, это гибернация «WARP»**: если кнопку не нажали в окно, камера уходит в спячку «clocks are shutdown but RAM stays refreshed» (самоперезаряд DDR, ASV понижается); тёплый старт в течение 8 часов — «Linux quick boot», RTOS грузится полностью; после 8 часов — полное выключение. **[статья]** — та же ссылка. Для нас: это готовый паттерн «проснуться из self-refresh DDR», но требует поддержки со стороны нашего загрузчика/платформы. **[оценка]**
- Внешний супервизор GoPro (HERO8/9) — микроконтроллер ATSAML22G18A («Micronesia»): батареи, PMIC, USB-C, RTC. **[статья]** — та же ссылка.

### 1.2. GoPro GP2 (HERO10/11) = Milbeaut m20v

- «Codename: **Socionext Milbeaut m20v**» — кодовая база осталась примерно той же, что у GP1. **4× Cortex-A53 @800 МГц (оверлок до 1 ГГц)**, NEON/FPU есть (aarch64), **4 ГБ Micron LPDDR PoP**, TSMC 12FFC, **DSP CEVA-XM6**, L2 1024 КБ. **[статья]** — https://gethypoxic.com/blogs/technical/socionext-gopro-gp2-research
- **Две ОС одновременно: Linux на одном ядре, RTOS T-Kernel на остальных трёх**, у каждой свой UART-консоль. **[статья]** — та же ссылка.
- GP2 ввёл **подписанную цепочку загрузки**: BootROM требует подписанный `SD.DAT`/USB-образ (EL3), bootstrap→Linux/RTOS подписаны ECDSA NIST256p, ключи в OTP e-fuse; заголовок «MILBEAUT» + magic 'GPRO'. **[статья]** — та же ссылка.
- Супервизор GP2 — внешний STM32G08 «Moorea» (USB-C PD, watchdog: камера сбрасывается без heartbeat). **[статья]** — та же ссылка.
- eMMC-разметка GP2: bootstrap1/2, EL3, RTOS, Linux @0x50080000, DTB, RootFS, DDR-конфиг, DSP (IMEM/DMEM), калибровки; 4 FAT16-диска по 512 МБ/1 ГБ. Тип rootfs (squashfs?) в статье не назван. **[статья]** — та же ссылка; формат rootfs — **[неподтверждено]**.

### 1.3. Ядро Linux, init, rootfs у GoPro — что известно

- Конкретная версия ядра «Linux 4.19.124» на GP2/HERO10 в открытых источниках **не подтверждается**: прямой публикации строки не найдено (запросы: `"4.19.124" GoPro HERO10 OR HERO9 Linux kernel firmware strings`). Проверить можно самостоятельно: `strings HD9X_FW.bin | grep "Linux version"`. **[неподтверждено]**
- GoPro публикует **Open Source Software Notice** по каждой модели и исходники GPL-компонентов (для HERO5 — включая ядро Linux для A9SE7; были споры о GPL-нарушениях). **[из документа]** — https://community.gopro.com/s/article/Open-Source-Software , https://gopro.com/content/dam/help/hero5-black/HERO5-GoPro%20Open%20Source%20Software%20Notice.pdf
- Исследовательский репозиторий по HERO/GP1: **hypoxic/GoPro-Research** (RTOS-код, дампы, логи, MCR-команды к GP1). **[из документа]** — https://github.com/hypoxic/GoPro-Research
- Архив прошивок с историей версий HERO10 Black: **KonradIT/gopro-firmware-archive**. **[из документа]** — https://github.com/KonradIT/gopro-firmware-archive/blob/main/data/HERO10_Black.md
- **Open GoPro** (официальный GitHub `gopro`): BLE-спецификация + HTTP API по Wi-Fi/USB, MIT-лицензия, работает на стоковых прошивках; демонстрации на Python/Swift/C. Это API-слой поверх камеры, не про внутренности Linux. **[из документа]** — https://gopro.github.io/OpenGoPro/docs
- **GoPro Labs** (gopro/labs) — экспериментальная прошивка с управлением по QR-кодам. **[из документа]** — https://gopro.github.io/labs и https://github.com/gopro/labs
- Нецелевой факт: **evilwombat/gopro-linux** — Linux 2.6.x, загружаемый на HERO2/HERO3 (старые SoC, не Milbeaut). **[из документа]** — https://github.com/evilwombat/gopro-linux
- Время загрузки GoPro в секундах в открытых источниках не публикуется (вместо него — механизм WARP-гибернации, п.1.1). **[неподтверждено]**; запросы: «GoPro HERO10 boot time seconds linux».
- Init-система GoPro в открытых источниках не описана. **[неподтверждено]** (запросы по «gopro init systemd busybox firmware»).

### 1.4. Другие камеры на Linux / Milbeaut

- **Ricoh GR III(x)**: работает на **Linux 4.4** (прошивка ~2.2); есть проект-исследование и запуск своих приложений без модификации прошивки. **[статья]** — https://hackaday.io/project/191721-ricoh-griiix-firmware-exploration-and-hacking . Официальные прошивки: https://www.ricoh-imaging.co.jp/english/support/digital/gr3_s.html **[из документа]**. Существует кастом-прошивка «GR Mod» (разблокировка функций через обычное обновление с SD) — Ricoh официально предупреждала о рисках. **[статья]** — https://www.reddit.com/r/ricohGR/comments/1x61286/gr_mod_a_custom_firmware_tool_that_unlocks , https://www.digitalcameraworld.com/tech/firmware/compact-camera-maker-warns-about-unofficial-firmware-that-may-compromise-performance-reliability-or-safety
- **Sigma fp** — на Milbeaut (общее утверждение Wikipedia про распространённость Milbeaut в беззеркалках/компактах); внутренностей Linux не найдено. **[статья]** — https://en.wikipedia.org/wiki/Image_processor ; детали — **[неподтверждено]**.
- **Sony ZV-E10** (BIONZ X): Sony официально **публикует исходники ядра Linux** (`linux-kernel.tar.gz`) на своей OSS-странице для этой модели. **[из документа]** — https://oss.sony.net/Products/Linux/DI/ZV-E10.html . Утверждение про «Linux 3.0.27-rt» точной публикацией не подтверждено — **[неподтверждено]** (запросы: «Sony ZV-E10 Linux 3.0.27 GPL»).
- **Leica M11** (Maestro III): Leica не называет вендора кремния; в сети ходит **спекуляция**, что Maestro III — на базе STM32MP1 (dual Cortex-A35) и что камера работает под Linux; официального подтверждения нет. Ранние Maestro (M9/SL) приписывают Fujitsu Milbeaut, Maestro II (M10) — Ambarella; всё это **[неподтверждено]** (запросы: «Leica Maestro III who manufactures»). Источники обсуждения: https://www.l-camera-forum.com/firmware/leica-m11 , https://downloads.leica-geosystems.com/files/AboutUs/ComplianceStandards/OpenSourceData/oss_VM/oss_VM.html
- Драйверы дисплея/2D у Ricoh/Sigma/Leica публично не описаны — **[неподтверждено]**.

### 1.5. Документация Milbeaut: что найдено и что нет

- Найдено: продуктовые брифы SC2000/M10V (см. 1.1), пресс-релизы Socionext (в т.ч. про 360° камеры: https://www.socionext.com/tw/pr/sn_pr20170719_01e.pdf ). **[из документа]**
- **GEVG** в официальных документах Socionext публично не описан; аббревиатура встречается в основном в реверс-инженерных/сторонних деревьях ядра Milbeaut. **[неподтверждено]**; запросы: `"GEVG" Milbeaut graphics engine Socionext SC2000A M-10v datasheet`, «m10v TRM», «SC2000A datasheet».
- Полный datasheet SC2000A и TRM M-10V публично **не выложены** (только брифы). **[неподтверждено]** — но это прямое следствие отсутствия в поиске; бриф — лучший публичный источник.

### Сводка по теме 1

- Подтверждено: GP1=SC2000A=M10v (тот же Milbeaut-семейство, что у нас), AMP Linux+T-Kernel, быстрый старт через WARP-гибернацию с self-refresh DDR, GP2=m20v (A53), подписанный boot, Socionext соавтор GoPro.
- Оценки: применимость WARP к нашему железу; RTOS-ядро как «быстрая» половина камеры.
- Не найдено: версия ядра GoPro (4.19.124 — не подтверждена), init/rootfs-детали GoPro, официальные доки GEVG, datasheet SC2000A/TRM M-10V, точное ядро ZV-E10.

---

## Тема 2. Milbeaut в mainline и шаблоны драйверов

### 2.1. Что от Milbeaut уже в mainline (всё — авторы Socionext Inc., GPL-2.0)

- **Базовая поддержка SoC**: `CONFIG_ARCH_MILBEAUT_M10V` (`arch/arm`), DTS `milbeaut-m10v-evb.dts`, с **ядра 5.1** (серия патчей «Add basic support for Socionext Milbeaut M10V SoC», февраль 2019; автор отмечал, что на тот момент были драйверы timer, clock, pinctrl, serial). **[из документа]** — https://lkml.iu.edu/hypermail/linux/kernel/1902.3/02441.html , https://www.kernelconfig.io/CONFIG_ARCH_MILBEAUT_M10V ; DTS в FreeBSD-импорте: https://cgit.freebsd.org/src/commit/?id=0db636cb5e9747c177d4fe9ae36c20987819a1b6
- **Клок-контроллер**: `drivers/clk/clk-milbeaut.c` (Copyright 2018 Socionext Inc.), в master-дереве. **[из документа]** — https://github.com/torvalds/linux/blob/master/drivers/clk/clk-milbeaut.c
- **PWM**: «pwm: milbeaut: Add PWM driver support» — мерж в **5.2**. **[из документа]** — https://kernelnewbies.org/Linux_5.2
- **UART**: `CONFIG_SERIAL_MILBEAUT_USIO` (milbeaut-usio), с **5.1**. **[из документа]** — https://www.kernelconfig.io/CONFIG_SERIAL_MILBEAUT_USIO
- **Mailbox**: `drivers/mailbox/` milbeaut-m10v-mailbox упомянут в MAINTAINERS ядра. **[из документа]** — https://www.kernel.org/doc/linux/MAINTAINERS
- **DMA (XDMAC)**: DT-bindings «dt-bindings: milbeaut-m10v-xdmac» (LKML, авг 2019). **[из документа]** — https://lkml.iu.edu/hypermail/linux/kernel/1908.2/subject.html
- `renesas_usbhs` на Milbeaut и Ethernet `netsec` (он от SynQuacer, не Milbeaut) — публично в моих запросах не подтвердились — **[неподтверждено]**.
- **Вывод**: сам вендор вылил в mainline только «скучную» периферию; **драйверов GEVG, дисплея (monitor/OSD layers), H.264 кодека от Milbeaut в mainline НЕТ** — образцы придётся брать у других SoC. **[оценка на основе 2.1]**

### 2.2. Шаблоны драйверов 2D-ускорителей (для своего драйвера GEVG)

- **Samsung Exynos G2D** — `drivers/gpu/drm/exynos/exynos_drm_g2d.c`: userspace кладёт **список команд** (заголовок + наборы команд/регистров + хвост) в GEM-буфер, драйвер валидирует, ставит в очередь `run_cmdlist`, железо исполняет через DMA, по IRQ драйвер отманчив GEM-буферы и сигнализирует юзерспейсу. Это ближайший mainline-образец именно «2D-движка со списками команд». Объём — тысячи строк (крупнейший в exynos). **[из документа]** — https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/exynos/exynos_drm_g2d.c , вводный патч: https://lists.freedesktop.org/archives/dri-devel/2012-April/022140.html , UAPI: `drivers/gpu/drm/exynos/exynos_drm_g2d.h`. Перенимаем: модель «буфер с командным списком + валидация + очередь + IRQ-завершение»; два канала GEVG = две очереди. **[оценка]**
- **STM32 DMA2D (Chrom-ART)** — `drivers/media/platform/stm32/dma2d/` (ядра ~5.9, автор Hugues Fruchet, ST): **memory-to-memory движок пиксельных операций** (заливка, копирование/blit, конвертация форматов ARGB8888/RGB565 и др.), реализован на **V4L2 mem2mem** API. По идеологии это самый близкий аналог «простых» операций GEVG (без списков команд — регистровая подача). **[из документа]** — https://www.kernelconfig.io/CONFIG_VIDEO_STM32_DMA2D , https://cateee.net/lkddb/web-lkddb/VIDEO_STM32_DMA2D.html ; документация железа: ST AN4943/AN5632, https://www.zephray.me/post/stm32_2ddma ; интеграция с LVGL: https://lvgl.io/docs/open/9.4/details/integration/chip_vendors/stm32/dma2d_gpu . Перенимаем: API «заливка/копия/конвертация» как m2m-устройство — наш BGRA→YYUV ложится сюда идеально. **[оценка]**
- **Renesas R-Car DU + VSP1** — образец «дисплей без собственной памяти + аппаратный композитор»: у DU Gen3 нет доступа к памяти; плейны = **RPF** (read pixel formatters) VSP, блендинг — **BRU/BRx**, результат — на DU. Код: `drivers/gpu/drm/renesas/rcar-du/rcar_du_vsp.c|.h`; DT: `vsps = <phandle, channel>`. **[из документа]** — https://codebrowser.dev/linux/linux/drivers/gpu/drm/renesas/rcar-du/rcar_du_vsp.h.html , writeback-серия Laurent Pinchart: https://lwn.net/Articles/783383 . Перенимаем: раскладку «видео-слой + RGBA/OSD-слой + блендер» на DRM-плейны. **[оценка]**

### 2.3. Шаблоны простых DRM-драйверов дисплея (scanout + слои)

- **`drm/mxsfb`** (`CONFIG_DRM_MXSFB`) — i.MX LCDIF: минимальный scanout-драйвер, в новых i.MX8M-вариантах появились overlay-плейны. Хороший «скелет на минимум кода». **[из документа]** — https://cateee.net/lkddb/web-lkddb/DRM_MXSFB.html
- **`drm/stm`** (`CONFIG_DRM_STM`) — STM32 LTDC: несколько конфигурируемых слоёв (base + overlay), у каждого свой фреймбуфер; подробности слоёв — ST AN4861. **[из документа]** — https://www.kernelconfig.io/CONFIG_DRM_STM , https://www.st.com/resource/en/application_note/an4861-introduction-to-lcdtft-display-controller-ltdc-on-stm32-mcus-stmicroelectronics.pdf
- **`drm/atmel-hlcdc`** (`CONFIG_DRM_ATMEL_HLCDC`) — base + overlay плейны, **alpha-блендинг** и CSC на уровне контроллера. **[из документа]** — https://developerhelp.microchip.com/xwiki/bin/view/applications/linux4sam/faq/use-drm-driver , bindings: https://android.googlesource.com/kernel/common.git/+/android-trusty-4.4/Documentation/devicetree/bindings/display/atmel/hlcdc-dc.txt
- **`drm/fsl-dcu`** (`CONFIG_DRM_FSL_DCU`) — многослойный DCU; свежая активность 2024 «Run DRM default client setup». **[из документа]** — https://www.kernelconfig.io/CONFIG_DRM_FSL_DCU , https://codebrowser.dev/linux/linux/drivers/gpu/drm/fsl-dcu/fsl_dcu_drm_drv.c.html , https://lists.freedesktop.org/archives/amd-gfx/2024-September/114266.html
- Для каждого: объём кода порядка 2–5 тыс. строк **[оценка]**; перенимаем: KMS-скелет с плейнами, fbdev-emulation, привязку слоёв Milbeaut-дисплея (video + RGBA/OSD + скейлер + блендер) к DRM-плейнам — тогда CPU вообще не смешивает кадры. **[оценка]**

### 2.4. Шаблоны драйверов H.264 кодека (VPU)

- Ядро API — **V4L2 mem2mem**: stateful-кодеки «буфер→буфер» (`v4l2_m2m_job_finish`, планировщик заданий). **[из документа]** — https://docs.kernel.org/driver-api/media/v4l2-mem2mem.html , https://docs.kernel.org/userspace-api/media/v4l/dev-mem2mem.html , https://codebrowser.dev/linux/linux/drivers/media/v4l2-core/v4l2-mem2mem.c.html
- Образцы: **coda** (Chips&Media, i.MX6, H.264 enc/dec, mainline с ~3.x), **hantro** (Hantro G1/G2, `drivers/media/platform/verisilicon/`, с ~5.x), STM32MPU использует тот же подход coda-семейства (H.264/VP8/JPEG). **[из документа]** — https://wiki.st.com/stm32mpu-ecosystem-v6/wiki/V4L2_video_codec_overview ; обзор для приложений: https://emby.media/learn/articles/hardware-acceleration/interfaces/linux/Hardware-Linux-V4L2-M2M.html ; доклад Bootlin о написании m2m-кодек-драйвера: https://www.youtube.com/watch?v=KRrO9e5UugA
- Перенимаем: обернуть наш H.264-блок в stateful m2m (или сначала просто ioctl-обёртку из userspace через uio/mmap — быстрый путь **[оценка]**).

### 2.5. DMA memcpy offload

- **dmaengine provider API** — регистрация контроллера с возможностями (MEMCPY, memset и т.д.). **[из документа]** — https://www.kernel.org/doc/html/v5.9/driver-api/dmaengine/provider.html
- **async_tx/async_memcpy** — копирование прозрачным вызовом: берёт DMA-канал с `DMA_MEMCPY`, при отсутствии — обычный `memcpy`. **[из документа]** — https://github.com/torvalds/linux/blob/master/crypto/async_tx/async_memcpy.c
- Примеры контроллеров: **pl330** (Zynq), Xilinx **xdma**, i.MX SDMA; тест — `dmatest`. **[из документа]** — https://xilinx-wiki.atlassian.net/wiki/spaces/A/pages/18842220/Zynq+Linux+pl330+DMA , https://community.nxp.com/t5/i-MX-Processors/How-to-use-Linux-dmaengine-via-SDMA-to-do-memory-to-memory-copy/td-p/250690 , https://stackoverflow.com/questions/25521422/dma-memcpy-operation-in-linux
- Перенимаем: драйвер XDMAC Milbeaut как dmaengine-MEMCPY (есть DT-bindings, 2.1) → свободный CPU при больших копиях; но конвертацию форматов лучше в GEVG, не в DMA. **[оценка]**

### Сводка по теме 2

- Подтверждено (mainline): clk/pwm/usio/mailbox/xdmac от Milbeaut (5.1–5.2, Socionext, GPL-2.0); отсутствие Milbeaut 2D/дисплей/кодек драйверов; полные образцы: exynos G2D (командные списки), stm32 DMA2D (m2m blit/fill/convert), R-Car DU+VSP (слои+блендер), mxsfb/stm/atmel/fsl-dcu (scanout+плейны), v4l2-m2m (кодеки), dmaengine/async_tx (memcpy).
- Оценки: архитектура драйвера GEVG (командные списки → G2D-модель), конвертация BGRA→YYUV → DMA2D-модель, слои дисплея → R-Car/LTDC-модель.
- Не найдено: официальная документация GEVG; Milbeaut display/codec код в mainline; подтверждение renesas_usbhs на Milbeaut.

---

## Тема 3. Быстрый старт и плавность UI на слабом ARM без NEON

### 3.1. Rootfs на медленном CPU и медленной карте

- **Squashfs-компрессоры**: поддерживаются gzip, lzo, xz, zstd, lz4, none; выбор = компромисс «размер vs CPU на распаковку». **[из документа]** — https://www.admin-magazine.com/mobile/HPC/Articles/Read-only-File-Compression-with-SquashFS ; влияние на старт: https://forum.snapcraft.io/t/squashfs-performance-effect-on-startup-time
- Практические замеры: Puppy-тесты загрузки SFS: **xz ~42 с против ~33 с** у быстрых форматов, CPU при загрузке с gzip заметно ниже; zstd распаковывается быстрее gzip при сжатии близком к xz. **[статья]** — обсуждение https://github.com/puppylinux-woof-CE/woof-CE/issues/2029 и форум Puppy («XZ, GZIP, LZ4 and ZSTD»), резюме в поиске; точную ссылку на тему форума зафиксировать не удалось — **[неподтверждено]** для URL.
- **Bootlin о компрессии ядра ARM**: «lzo — лучший выбор для минимального времени загрузки»; xz всегда меньше lzma по размеру, но время загрузки хуже. **[статья]** — презентация/блог Bootlin (см. ссылки в 3.2, слайды training boot-time); отдельный URL поста не получен из-за rate-limit поисковика — **[неподтверждено]** для конкретного URL.
- Иллюстративная таблица «размер/чтение/распаковка» (Cortex-A + eMMC): XZ 4.5 МБ→430 мс; Gzip 6.0→190 мс; LZO 7.5→110 мс; LZ4 8.0→85 мс; без сжатия 18 МБ→120 мс. Вывод автора: на медленной шине маленький xz выигрывает, на быстрой — lzo/lz4. **[статья, цифры иллюстративные]** — https://occasio005.gitlab.io/posts/embeddedlinux/optimizing-linux-boot-time-from-power-on-to-application-in-under-2-seconds
- **EROFS vs squashfs**: EROFS (mainline с 5.4) — сжатие **по-файлово** (LZ4/MicroLZMA, позже zstd), **фиксированный размер выходного блока** для почти оптимального случайного доступа; позиционируется для resource-scarce устройств; поддерживает дедупликацию/инкрементальные обновления. Squashfs — блочное сжатие, минимальный размер, но хуже случайное чтение (распаковка целого блока). **[из документа]** — https://docs.kernel.org/6.2/filesystems/erofs.html ; ACM-статья: https://pdfs.semanticscholar.org/edaf/5760e4eeacc8b564cce64224ef17c4e2debd.pdf ; zstd в EROFS: https://www.phoronix.com/forums/forum/software/general-linux-open-source/1462905-zstd-compression-for-erofs-published-better-than-lz4-but-higher-cpu-costs ; обсуждение «fastest boot»: https://unix.stackexchange.com/questions/522750/read-only-filesystem-for-fastest-boot
- **Что нам**: узкое место — чтение SD (86 с ≈ 299 МБ @ ~3,5 МБ/с). Логично: (а) сжать сильнее (xz) только там, где распаковка редкая; (б) «горячие» слои — zstd/lzo (дешёвая распаковка при случайном доступе); (в) уменьшить сам объём (выкинуть ненужные модули/локали); (г) склеить слои в один образ — меньше seek'ов по SD. **[оценка]**; перевод rootfs на EROFS/LZ4 даст лучший случайный доступ при нашей слабой распаковке. **[оценка]**
- **Readahead** при загрузке: классика — OLS 2007 «Readahead: Time-Travel Techniques» (M. Opdenacker, Bootlin). **[из документа]** — https://www.kernel.org/doc/ols/2007/ols2007v2-pages-97-106.pdf

### 3.2. Ядро и загрузчик

- **Тихая консоль**: UART 115200 — «~60 КБ сообщений ≈ 5.2 с» печатного текста; помогает `quiet` + silent console U-Boot; `bootdelay=0/-2`, отключение сканирования USB экономят «well over a second». **[статья]** — https://occasio005.gitlab.io/posts/embeddedlinux/optimizing-linux-boot-time-from-power-on-to-application-in-under-2-seconds
- **`initcall_debug`** + сортировка по времени — найти медленные initcall'ы (PHY autoneg, отсутствующие I2C-устройства, MMC, PCIe, USB-энумерация); «отключить пустые DT-ноды (`status="disabled"`) — часто самый быстрый единичный фикс»; `PROBE_PREFER_ASYNCHRONOUS` / параметр `driver_async_probe=` параллелит пробинг, но init всё равно ждёт — полностью уйти в фон можно модулями. **[статья]** — та же ссылка.
- Базовая методология — **Bootlin boot-time training slides** (измерение, «reading less means booting faster», async/deferred initcalls): https://bootlin.com/doc/training/boot-time/boot-time-slides.pdf **[из документа]**; legacy-оптимизации (async initcalls): https://bootlin.com/doc/legacy/optimizations/embedded_linux_optimizations.pdf **[из документа]**; ELCE 2009: https://bootlin.com/pub/conferences/2009/elce/boot-time.pdf **[из документа]**.
- Пример бюджета (иллюстративно): 14.3 с (BSP из коробки) → 3.2 с (тюнинг) → 1.1 с (Falcon+SPL+минимальный init); наибольшие выигрыши дают консоль/загрузчик/юзерспейс. **[статья]** — gitlab.io ссылка выше.
- **Initramfs**: компрессия по тем же правилам (lz4/lzо быстрее gzip/xz); `rdinit=` vs `init=`; для маленького rootfs — initramfs, для большого — read-only SquashFS/EROFS «напрямую», минуя journal replay ext4. **[статья]** — та же ссылка.
- zboot/XIP на ARMv7 в собранных источниках не раскрыты — **[неподтверждено]** (запросы «kernel zboot XIP arm boot time»).

### 3.3. Графический стек без GPU/NEON

- **Xvfb** — сервер «для тестов/CI»: вся графика в виртуальной памяти, вывода на экран нет; как постоянный дисплей-сервер — избыточен. **[из документа]** — https://en.wikipedia.org/wiki/Xvfb
- **Но Xvfb умеет делиться фреймбуфером без копий**: опции **`-fbdir`** (фреймбуфер в mmap-файлах `Xvfb_screen0`) и **`-shmem`** (SysV shm, ID печатается сервером) → клиент может **mmap'ить фреймбуфер напрямую**. **[из документа]** — man: https://docs.oracle.com/cd/E88353_01/html/E37839/xvfb-1.html
- **MIT-SHM**: `XShmPutImage/XShmGetImage` работают через разделяемую память, минуя сокет; бенчмарк FreeRDP: **XShmPutImage 814 fps против XPutImage**. **[из документа]** — https://github.com/FreeRDP/FreeRDP/issues/6542 ; man: https://www.opennet.ru/man.shtml?topic=XShmGetImage&category=3&russian=3 ; практика захвата: https://stackoverflow.com/questions/75593894/capture-high-res-frame-rate-in-x11
- **Xfbdev (KDrive/TinyX)** — крошечный X-сервер прямо на `/dev/fb` без знания железа; классика embedded (Buildroot, `xserver-xfbdev` в Debian), но в новых X.org поддерживается хуже. Рисует сразу в фреймбуфер — лишний слой «Xvfb в памяти + копирование» исчезает. **[из документа]** — https://www.xfree86.org/current/Xfbdev.1.html , https://www.irif.fr/~jch/software/kdrive.html ; проблемы упаковки: https://unix.stackexchange.com/questions/544630/xfbdev-not-found-after-including-x-tinyx-kdrive-in-buildroot
- **DirectFB мёртв**: сайт проекта исчез (2022), развитие заброшено; SDL-сообщество относит к «dead projects». **[статья]** — https://www.phoronix.com/news/DirectFB-Is-It-Gone , https://github.com/deniskropp/DirectFB/issues/3 , https://discourse.libsdl.org/t/is-anyone-using-directfb/22616
- **Qt Quick без GPU**: `QT_QUICK_BACKEND=software` (QPA `linuxfb`/`wayland`); опыт KDAB на **i.MX6 ULL (Cortex-A7-класс без GPU)** — работает, но CPU-время дорогой. **[из документа]** — https://doc.qt.io/qt-6/embedded-linux.html ; **[статья]** — https://www.kdab.com/qt-quick-without-a-gpu-i-mx6-ull , https://www.toradex.com/blog/running-qt-without-gpu
- **Weston** умеет **pixman-рендер** (CPU) и fbdev-backend — Wayland на GPU-less железе возможен. **[статья]** — https://www.phoronix.com/forums/forum/linux-graphics-x-org-drivers/wayland-display-server/33788-a-software-based-pixman-renderer-for-wayland-s-weston , https://community.nxp.com/t5/i-MX-Processors/How-to-run-Weston-on-IMX8-imx8mqevk-with-Pixman-and-Virtio-GPU/m-p/1088247
- **Go-библиотеки**: прямой fbdev — `github.com/different55/framebuffer` (рисование прямо в fbdev, `fbset` для инфо) и `reiver/go-fbdev`. **[из документа]** — https://pkg.go.dev/github.com/different55/framebuffer , https://github.com/reiver/go-fbdev
- **Ebitengine требует OpenGL/ES** (или Metal), встроенного software-рендерера нет. **[из документа]** — https://ebitengine.org/en/documents/2.10.html , https://github.com/hajimehoshi/ebiten/issues/2486 ; теоретический путь — Mesa softpipe/llvmpipe на fbdev (FOSDEM 2020 «Back to the Linux Framebuffer!»): https://archive.fosdem.org/2020/schedule/event/fbdev/attachments/slides/3595/export/events/attachments/fbdev/slides/3595/fosdem_2020_nicolas_caramelli_linux_framebuffer.pdf — но llvmpipe на A7 **без NEON** будет крайне медленным и в сборке требует LLVM; для нас **не рекомендуется**. **[оценка]**
- **LVGL** (C) имеет готовый fbdev-драйвер (`lv_linux_fbdev_create`) — проверенный вариант embedded GUI. **[из документа]** — https://lvgl.io/docs/open/9.5/integration/embedded_linux/drivers/fbdev
- Свежие низкоуровневые инструменты без DE: Antmicro YAV/FbTerm/GRVL. **[статья]** — https://antmicro.com/blog/2026/07/generating-low-level-graphics-on-linux-with-yav-fbterm-grvl
- **Что нам**: (а) убрать копирование: `Xvfb -fbdir`/`-shmem` + mmap в Go-интерфейсе вместо `XGetImage` — убрать минимум одну-две копии кадра 720×480×4Б ≈ 1,4 МБ на копию; (б) среднесрочно — Xfbdev или прямой fbdev; (в) BGRA→YYUV (35–50 мс) — перенести в GEVG через новый драйвер (Тема 2); (г) блендинг UI-слоёв отдать блоку дисплея (RGBA/OSD+video+скейлер). **[оценка]**

### 3.4. Кэш-предзагрузка, init, память

- **vmtouch** (hoytech) — mmap+`mlock`: держит страницы файлов (бинарей!) в физической памяти; пользователи отмечают ~1 с экономии на старте бинаря; применяется и для «ручного preload» и в научной работе (YOLO — лочит страницы QEMU-бинаря). **[из документа]** — https://github.com/hoytech/vmtouch , https://linux.die.net/man/8/vmtouch ; **[статья]** — https://oxasploits.com/posts/tuneup-executable-access-with-linux-locking-files-memory-with-vmtouch , https://inria.hal.science/hal-02172288v1/document , https://news.ycombinator.com/item?id=13403216
- Встроенный **systemd readahead был удалён** (v209) как неэффективный; современная замена — свои юниты с vmtouch. Об удалении точной ссылки в моих запросах не нашлось — **[неподтверждено]**; замена через vmtouch — **[статья]** (oxasploits).
- **Init**: минимальный init («смонтировать псевдо-ФС + execve») против systemd; «обрезанный systemd может достичь target за сотни мс»; для нас busybox-init или mininit — обычная практика. **[статья]** — gitlab.io; **[оценка]** для busybox.
- **CMA/reserved память** под фреймбуферы/слои дисплея: стандартный приём для DRM-плейнов (dma-buf/CMA-хипы); в наших запросах отдельного исследования не было — **[оценка]** (см. Тема 2, DRM-драйверы требуют contiguous буферов для scanout).

### 3.5. Go-приложение и быстрый старт

- **`-ldflags "-s -w"`** — убрать таблицу символов и DWARF: ~30% меньше, без рантайм-цены. **[статья]** — https://gophercoding.com/reduce-go-binary-size
- **UPX сжимает Go-бинарник ~в 5 раз** (Filippo Valsorda: «compress to ~1/5 size»), **но распаковка происходит при запуске** — старт замедляется, что на слабом ARM нам вредно; плюс ломает часть интроспекции и триггерит антивирусы. Вывод: **не паковать** бинари, которые стартуют при загрузке (squashfs/EROFS уже сжаты — двойное сжатие бессмысленно). **[статья]** — https://words.filippo.io/shrink-your-go-binaries-with-this-one-weird-trick , https://oneuptime.com/blog/post/2026-01-07-go-reduce-binary-size/view , https://dev.to/aryaprakasa/the-trade-offs-of-optimizing-and-compressing-go-binaries-492d , https://sibprogrammer.medium.com/go-binary-optimization-tricks-648673cc64ac ; сборник приёмов: https://github.com/xaionaro/documentation/blob/master/golang/reduce-binary-size.md
- **GOGC/GOMEMLIMIT** — официальный механизм настройки компромисса «CPU GC ↔ память» (go.dev GC guide); при 2 ГБ DDR можно поднять GOGC/GOMEMLIMIT и уменьшить GC-паузы при отрисовке. **[из документа]** — https://go.dev/doc/gc-guide
- Статическая сборка `CGO_ENABLED=0` — без релокаций/динамических зависимостей; «релокации больших C++-приложений могут стоить заметной доли секунды». **[статья]** — gitlab.io; Reddit-обсуждение: https://www.reddit.com/r/golang/comments/1p9trgh/reduce_go_binary_size
- **[оценка]**: (а) разогрев GO-бинаря заранее — vmtouch-юнитом или чтением файла в фоне сразу после монтирования rootfs (параллельно с продолжением загрузки); (б) начать отрисовку стартового экрана до полной инициализации всего UI-кода.

### 3.6. CPU governor и модель preempt

- **PREEMPT_NONE** — вытеснение только по исчерпанию кванта/точкам cond_resched: лучший throughput, худшие хвостовые задержки; **PREEMPT_VOLUNTARY** — + явные точки вытеснения: «золотая середина», типична для десктопа; **PREEMPT (full)** — ядро вытесняемо почти везде: лучшая отзывчивость за небольшой налог на throughput/переключения. **[статья]** — https://lwn.net/Articles/994322 , https://www.baeldung.com/linux/kernel-low-latency-settings , https://www.codeblueprint.co.uk/2019/12/23/linux-preemption-latency-throughput.html , https://ubuntu.com/blog/what-is-real-time-linux-part-iii
- PREEMPT_LAZY — только ядра 6.12+, на нашем 4.19 недоступно. **[статья]** — https://lwn.net/Articles/994322
- **cpufreq**: `performance` локает max частоту (минимальная задержка), `schedutil` — частота по утилизации (дефолт ARM, почти не отстаёт от performance в бенчах), `powersave` — минимум. **[из документа]** — https://www.kernel.org/doc/html/v5.8/admin-guide/pm/cpufreq.html ; **[статья]** — https://www.phoronix.com/news/AmpereOne-CPPC-CPUFreq , https://learn.arm.com/learning-paths/servers-and-cloud-computing/perf-per-watt/compare-governors , https://wiki.archlinux.org/title/CPU_frequency_scaling
- **[оценка]**: если cpufreq-драйвера нет — ядра обычно работают на boot-частоте; если частота занижена — проверить платформенный код/опцию «keep max clock»; модель PREEMPT_VOLUNTARY (или full) в 4.19 улучшит отзывчивость UI-процесса при фоновом I/O; вычислительный конвейер кадров лучше изолировать на отдельном ядре через affinity (у нас их 2).

---

## Итоговая таблица: приём → источник → ожидаемый эффект у нас → что сделать

| # | Приём | Источник | Ожидаемый эффект у нас [оценка] | Что нужно сделать |
|---|-------|----------|----------------------------------|-------------------|
| 1 | Squashfs: zstd/lzo для «горячих» слоёв вместо xz/gzip | admin-magazine; Puppy issue #2029; boot-time-slides Bootlin | -5…-15 с на загрузку при равном объёме: дешевле распаковка при случайном доступе | Пересобрать слои, замерить `time` чтения+распаковки |
| 2 | EROFS вместо squashfs (per-file LZ4/zstd) | docs.kernel.org erofs; ACM-статья | Быстрый случайный доступ при старте X (много мелких чтений) → -5…-10 с | Ядро 4.19: EROFS появился в 5.4 — нужен бэкпорт; иначе остаться на squashfs+lz4 |
| 3 | Уменьшение объёма 299 МБ + склейка слоёв в 1 образ | [оценка]; методология Bootlin «reading less» | Пропорционально: -10 МБ ≈ -3 с чтения при 3,5 МБ/с | Аудит слоёв, один squashfs вместо N |
| 4 | `quiet`, silent U-Boot, `bootdelay=0` | gitlab.io статья | -2…-5 с, если есть UART-вывод/задержки загрузчика | Проверить cmdline и наш загрузчик |
| 5 | `initcall_debug`, пустые DT-ноды off, `driver_async_probe=`, модули | gitlab.io; Bootlin slides | -1…-5 с на ядровой фазе | Прогнать `initcall_debug`, вынести медленные драйверы в модули |
| 6 | WARP-гибернация (self-refresh DDR, «Linux quick boot») | gethypoxic GP1 study | Загрузка «из сна» ≈ секунды вместо 2 мин | Разобраться, есть ли в SoC/нашем загрузчике механизм самоперезарядки DDR; самый большой выигрыш из всех |
| 7 | `Xvfb -fbdir`/`-shmem` + mmap вместо XGetImage | man Xvfb (Oracle); FreeRDP #6542 | Убрать 1–2 копии по 1,4 МБ/кадр → -5…-15 мс/кадр | Правка Go-интерфейса: mmap `Xvfb_screen0`, рисовать/читать напрямую |
| 8 | Xfbdev (KDrive) вместо Xvfb | man Xfbdev; irif.fr kdrive | Ниже overhead X и холодный старт (29 с → заметно меньше) | Собрать kdrive-сервер под наш fb; проверить GLX-зависимости |
| 9 | Драйвер GEVG по модели Exynos G2D (командные списки) | exynos_drm_g2d.c + патч 2012 | BGRA→YYUV 35–50 мс → единицы мс; CADR ускоряется | uio/mmap-прототип из userspace; потом DRM-драйвер с GEM-буферами команд |
| 10 | Конвертация/блит по модели STM32 DMA2D (V4L2 m2m) | CONFIG_VIDEO_STM32_DMA2D; zephray | Быстрый fill/convert без NEON | Тот же прототип; API m2m как у DMA2D |
| 11 | Слои дисплея как DRM-плейны (R-Car DU/VSP, LTDC, atmel-hlcdc) | rcar_du_vsp.c/h; AN4861; Microchip DRM FAQ | CPU перестаёт блендить UI+видео; скейлер/блендер железа | Драйвер «monitor+OSD» с 2–3 плейнами; fbdev-emulation для Go |
| 12 | H.264 блок через V4L2 mem2memb (coda/hantro-модель) | docs.kernel.org v4l2-mem2mem; ST wiki | Аппаратное кодирование превью/записи без CPU | Сначала userspace-обёртка через uio, затем m2m-драйвер |
| 13 | dmaengine MEMCPY offload (XDMAC) | async_memcpy.c; provider docs; dmatest | Свободный CPU при больших копиях/SD-чтении | Драйвер XDMAC (DT-bindings уже в LKML) + `dmatest` |
| 14 | vmtouch-предзагрузка Xvfb/Go-бинарей | github hoytech/vmtouch; oxasploits; YOLO paper | Холодный старт X 29 с → меньше на долю страничных промахов | Юнит «vmtouch -l /usr/bin/Xvfb …» сразу после mount |
| 15 | Readahead/фоновое чтение во время старта | OLS 2007 Opdenacker | Скрыть часть 86 с чтения за параллельной работой | Скрипт `dd if=… of=/dev/null` или fadvise в фоне с нужным порядком |
| 16 | Go: `-s -w`, `CGO_ENABLED=0`, GOMEMLIMIT; БЕЗ UPX | gophercoding; filippo.io; go.dev gc-guide | Быстрее старт, меньше GC-пауз; UPX наоборот замедлил бы | Флаги сборки; выкинуть upx, если есть |
| 17 | PREEMPT_VOLUNTARY (или PREEMPT) в 4.19; affinity по ядрам | LWN 994322; baeldung | Отзывчивее UI при фоновом I/O | Пересобрать ядро; `taskset` для конвейера кадров |
| 18 | Минимальный init (busybox) вместо тяжёлого | gitlab.io | -0,5…-2 с | Аудит init-скриптов |

---

## Что не найдено (и как искал)

- **Официальная документация GEVG**, datasheet SC2000A, TRM M-10V — не найдены; запросы: `"GEVG" Milbeaut graphics engine Socionext SC2000A M-10v datasheet`, «SC2000A datasheet», «m10v TRM», «Socionext Milbeaut GEVG graphics engine». Лучшее публичное — брифы SC2000/M10V + реверс gethypoxic.
- **Версия ядра GoPro 4.19.124** — не подтверждена; запросы: `"4.19.124" GoPro HERO10 OR HERO9 Linux kernel firmware strings`. Способ проверки — `strings` по прошивке из KonradIT-архива.
- **Init-система и формат rootfs GoPro** — не найдены (в GP2-исследовании rootfs-тип не назван).
- **Точное ядро Sony ZV-E10 (3.0.27-rt)** — не подтверждено; есть только официальная страница исходников.
- **Происхождение Leica Maestro III** — только спекуляции (STM32MP1/Ambarella), официальных данных нет.
- **Время загрузки GoPro в секундах** — не найдено; известен лишь механизм WARP.
- **systemd readahead удаление (v209)** — точного URL не найдено (утверждение широко известно, но в этом исследовании без источника).
- Puppy-тема форума и Bootlin-пост про компрессию — URL не зафиксированы из-за rate-limit поисковика (данные взяты из сниппетов поиска; см. п.3.1).

## Все URL

Тема 1:
1. https://gethypoxic.com/blogs/technical/socionext-gopro-gp2-research
2. https://gethypoxic.com/blogs/technical/socionext-gp1-sc2000a-study
3. https://gethypoxic.com/blogs/technical/gopro-hero6-teardown-preliminary
4. https://www.prnewswire.com/news-releases/socionext-collaborates-with-gopro-on-gp1-image-signal-processor-the-magic-behind-hero6-black-300528789.html
5. https://socionextus.com/wp-content/uploads/2017/07/SC2000__SNA-Info_high-res-.pdf
6. https://www.eu.socionext.com/assets/files/pr2017055-socionext-m10v.pdf
7. https://www.eu.socionext.com/nextnews/socionext-introduces-new-milbeaut%C2%AE-image-processor.html
8. https://www.socionext.com/tw/pr/sn_pr20170719_01e.pdf
9. https://github.com/hypoxic/GoPro-Research
10. https://github.com/KonradIT/gopro-firmware-archive/blob/main/data/HERO10_Black.md
11. https://gopro.github.io/OpenGoPro/docs
12. https://gopro.github.io/labs
13. https://github.com/gopro/labs
14. https://community.gopro.com/s/article/Open-Source-Software
15. https://gopro.com/content/dam/help/hero5-black/HERO5-GoPro%20Open%20Source%20Software%20Notice.pdf
16. https://github.com/evilwombat/gopro-linux
17. https://hackaday.io/project/191721-ricoh-griiix-firmware-exploration-and-hacking
18. https://www.ricoh-imaging.co.jp/english/support/digital/gr3_s.html
19. https://www.reddit.com/r/ricohGR/comments/1x61286/gr_mod_a_custom_firmware_tool_that_unlocks
20. https://www.digitalcameraworld.com/tech/firmware/compact-camera-maker-warns-about-unofficial-firmware-that-may-compromise-performance-reliability-or-safety
21. https://en.wikipedia.org/wiki/Image_processor
22. https://en.wikipedia.org/wiki/Milbeaut
23. https://oss.sony.net/Products/Linux/DI/ZV-E10.html
24. https://www.l-camera-forum.com/firmware/leica-m11
25. https://downloads.leica-geosystems.com/files/AboutUs/ComplianceStandards/OpenSourceData/oss_VM/oss_VM.html

Тема 2:
26. https://lkml.iu.edu/hypermail/linux/kernel/1902.3/02441.html
27. https://www.kernelconfig.io/CONFIG_ARCH_MILBEAUT_M10V
28. https://cgit.freebsd.org/src/commit/?id=0db636cb5e9747c177d4fe9ae36c20987819a1b6
29. https://github.com/torvalds/linux/blob/master/drivers/clk/clk-milbeaut.c
30. https://kernelnewbies.org/Linux_5.2
31. https://www.kernelconfig.io/CONFIG_SERIAL_MILBEAUT_USIO
32. https://www.kernel.org/doc/linux/MAINTAINERS
33. https://lkml.iu.edu/hypermail/linux/kernel/1908.2/subject.html
34. https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/exynos/exynos_drm_g2d.c
35. https://lists.freedesktop.org/archives/dri-devel/2012-April/022140.html
36. https://codebrowser.dev/linux/linux/drivers/gpu/drm/exynos
37. https://www.kernelconfig.io/CONFIG_VIDEO_STM32_DMA2D
38. https://cateee.net/lkddb/web-lkddb/VIDEO_STM32_DMA2D.html
39. https://www.zephray.me/post/stm32_2ddma
40. https://lvgl.io/docs/open/9.4/details/integration/chip_vendors/stm32/dma2d_gpu
41. https://codebrowser.dev/linux/linux/drivers/gpu/drm/renesas/rcar-du/rcar_du_vsp.h.html
42. https://lwn.net/Articles/783383
43. https://cateee.net/lkddb/web-lkddb/DRM_MXSFB.html
44. https://www.kernelconfig.io/CONFIG_DRM_STM
45. https://www.st.com/resource/en/application_note/an4861-introduction-to-lcdtft-display-controller-ltdc-on-stm32-mcus-stmicroelectronics.pdf
46. https://developerhelp.microchip.com/xwiki/bin/view/applications/linux4sam/faq/use-drm-driver
47. https://www.kernelconfig.io/CONFIG_DRM_FSL_DCU
48. https://codebrowser.dev/linux/linux/drivers/gpu/drm/fsl-dcu/fsl_dcu_drm_drv.c.html
49. https://lists.freedesktop.org/archives/amd-gfx/2024-September/114266.html
50. https://docs.kernel.org/driver-api/media/v4l2-mem2mem.html
51. https://docs.kernel.org/userspace-api/media/v4l/dev-mem2mem.html
52. https://codebrowser.dev/linux/linux/drivers/media/v4l2-core/v4l2-mem2mem.c.html
53. https://wiki.st.com/stm32mpu-ecosystem-v6/wiki/V4L2_video_codec_overview
54. https://emby.media/learn/articles/hardware-acceleration/interfaces/linux/Hardware-Linux-V4L2-M2M.html
55. https://www.youtube.com/watch?v=KRrO9e5UugA
56. https://www.kernel.org/doc/html/v5.9/driver-api/dmaengine/provider.html
57. https://github.com/torvalds/linux/blob/master/crypto/async_tx/async_memcpy.c
58. https://xilinx-wiki.atlassian.net/wiki/spaces/A/pages/18842220/Zynq+Linux+pl330+DMA
59. https://community.nxp.com/t5/i-MX-Processors/How-to-use-Linux-dmaengine-via-SDMA-to-do-memory-to-memory-copy/td-p/250690
60. https://stackoverflow.com/questions/25521422/dma-memcpy-operation-in-linux
61. https://wiki.st.com/stm32mpu/wiki/Dmaengine_overview

Тема 3:
62. https://bootlin.com/doc/training/boot-time/boot-time-slides.pdf
63. https://bootlin.com/doc/legacy/optimizations/embedded_linux_optimizations.pdf
64. https://bootlin.com/pub/conferences/2009/elce/boot-time.pdf
65. https://www.kernel.org/doc/ols/2007/ols2007v2-pages-97-106.pdf
66. https://occasio005.gitlab.io/posts/embeddedlinux/optimizing-linux-boot-time-from-power-on-to-application-in-under-2-seconds
67. https://www.bitshift-dynamics.com/en/blog/optimizing-embedded-linux-boot-time
68. https://embedded-sbc.com/posts/embedded-linux-boot-time-optimization
69. https://www.admin-magazine.com/mobile/HPC/Articles/Read-only-File-Compression-with-SquashFS
70. https://forum.snapcraft.io/t/add-erofs-filesystem-as-an-alternative-format/33487
71. https://docs.kernel.org/6.2/filesystems/erofs.html
72. https://pdfs.semanticscholar.org/edaf/5760e4eeacc8b564cce64224ef17c4e2debd.pdf
73. https://www.phoronix.com/forums/forum/software/general-linux-open-source/1462905-zstd-compression-for-erofs-published-better-than-lz4-but-higher-cpu-costs
74. https://unix.stackexchange.com/questions/522750/read-only-filesystem-for-fastest-boot
75. https://en.wikipedia.org/wiki/Xvfb
76. https://docs.oracle.com/cd/E88353_01/html/E37839/xvfb-1.html
77. https://www.opennet.ru/man.shtml?topic=XShmGetImage&category=3&russian=3
78. https://github.com/FreeRDP/FreeRDP/issues/6542
79. https://stackoverflow.com/questions/75593894/capture-high-res-frame-rate-in-x11
80. https://www.xfree86.org/current/Xfbdev.1.html
81. https://www.irif.fr/~jch/software/kdrive.html
82. https://unix.stackexchange.com/questions/544630/xfbdev-not-found-after-including-x-tinyx-kdrive-in-buildroot
83. https://www.phoronix.com/news/DirectFB-Is-It-Gone
84. https://github.com/deniskropp/DirectFB/issues/3
85. https://discourse.libsdl.org/t/is-anyone-using-directfb/22616
86. https://doc.qt.io/qt-6/embedded-linux.html
87. https://www.kdab.com/qt-quick-without-a-gpu-i-mx6-ull
88. https://www.toradex.com/blog/running-qt-without-gpu
89. https://www.phoronix.com/forums/forum/linux-graphics-x-org-drivers/wayland-display-server/33788-a-software-based-pixman-renderer-for-wayland-s-weston
90. https://community.nxp.com/t5/i-MX-Processors/How-to-run-Weston-on-IMX8-imx8mqevk-with-Pixman-and-Virtio-GPU/m-p/1088247
91. https://pkg.go.dev/github.com/different55/framebuffer
92. https://github.com/reiver/go-fbdev
93. https://ebitengine.org/en/documents/2.10.html
94. https://github.com/hajimehoshi/ebiten/issues/2486
95. https://archive.fosdem.org/2020/schedule/event/fbdev/attachments/slides/3595/export/events/attachments/fbdev/slides/3595/fosdem_2020_nicolas_caramelli_linux_framebuffer.pdf
96. https://antmicro.com/blog/2026/07/generating-low-level-graphics-on-linux-with-yav-fbterm-grvl
97. https://lvgl.io/docs/open/9.5/integration/embedded_linux/drivers/fbdev
98. https://github.com/hoytech/vmtouch
99. https://linux.die.net/man/8/vmtouch
100. https://oxasploits.com/posts/tuneup-executable-access-with-linux-locking-files-memory-with-vmtouch
101. https://inria.hal.science/hal-02172288v1/document
102. https://news.ycombinator.com/item?id=13403216
103. https://unix.stackexchange.com/questions/618505/pre-caching-large-files
104. https://words.filippo.io/shrink-your-go-binaries-with-this-one-weird-trick
105. https://oneuptime.com/blog/post/2026-01-07-go-reduce-binary-size/view
106. https://dev.to/aryaprakasa/the-trade-offs-of-optimizing-and-compressing-go-binaries-492d
107. https://sibprogrammer.medium.com/go-binary-optimization-tricks-648673cc64ac
108. https://gophercoding.com/reduce-go-binary-size
109. https://github.com/xaionaro/documentation/blob/master/golang/reduce-binary-size.md
110. https://go.dev/doc/gc-guide
111. https://www.reddit.com/r/golang/comments/1p9trgh/reduce_go_binary_size
112. https://stackoverflow.com/questions/3861634/how-to-reduce-go-compiled-file-size
113. https://lwn.net/Articles/994322
114. https://www.baeldung.com/linux/kernel-low-latency-settings
115. https://www.codeblueprint.co.uk/2019/12/23/linux-preemption-latency-throughput.html
116. https://ubuntu.com/blog/what-is-real-time-linux-part-iii
117. https://www.kernel.org/doc/html/v5.8/admin-guide/pm/cpufreq.html
118. https://www.phoronix.com/news/AmpereOne-CPPC-CPUFreq
119. https://learn.arm.com/learning-paths/servers-and-cloud-computing/perf-per-watt/compare-governors
120. https://wiki.archlinux.org/title/CPU_frequency_scaling
