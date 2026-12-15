# X2. Linux на других камерах на Milbeaut и в mainline: драйверы-ускорители и приёмы, которых нет у нашего Z50

Дата: 2026-12-06. Репозитории: [`Z:\proshivka\mv10\sources\`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md). Метод: только локальные исходники, только чтение.
Статусы: [из исходников] — прочитано в файлах; [из документации репо] — README/заметки самих репо; [оценка] — мой вывод из прочитанного; [гипотеза] — требует проверки.

Наш контекст (для сравнения): Nikon Z50, EXPEED 6 = Socionext Milbeaut M-10V/SC2000A, 2×Cortex-A7 @400 МГц без FPU/NEON/L2; наш Linux 4.19, DTS bring-up содержит только память/GIC/timer (`Z:\proshivka\линукс\z50-bringup.dts:1-33`). GEVG, H.264-кодек (0x24070000), LCH (0x20144000), HDMI, звук, DMA не используются. Прежние итоги: [`Z:\proshivka\isledovania\2026-12-04-VIDEO-PLAYBACK-ITOGI-RU.md`](../../2026-12-04-VIDEO-PLAYBACK-ITOGI-RU.md) (разделы D1/D2/D4).

---

## 0. Коротко — главные выводы

1. **Linux-драйвера GEVG нет нигде** среди проверенных деревьев (mainline-набор, BSP 4.4.15 SC2000, GoPro GP2 4.19.124, Ricoh GR III 4.4.15, GR IV 5.15.182, RTOS-исходники ca7_rtos): grep по `gevg|g2d` в `drivers`, `include`, `dts` — 0 вхождений Milbeaut [из исходников]. Имя «GEVG» в этих деревьях вообще не встречается.
2. Но **лучший из доступных источников карт регистров дисплейного блока — RTOS-исходники** `m10v_mono/ca7_rtos`: Socionext оставила в открытом виде полные I/O-заголовки подсистемы JDS, включая GR-каналы (0x2890_2000+): GRIDT/GRIPO/GRSCCTL(скейлер)/GRSA/GRBSL(блендинг)/GRAREN и т.д. [из исходников]. Это не Linux-драйвер, но это документация того же блока, что наш LCH/GR на 0x2014xxxx.
3. **DMA: mainline dmaengine-драйвер XDMAC с поддержкой memcpy существует** (`linux-mainline-milbeaut/milbeaut-xdmac.c`, GPL-2.0, compatible `socionext,milbeaut-m10v-xdmac`) — это готовый путь «копировать кадры без CPU» [из исходников]. В mainline-DTSI узла XDMAC нет (адрес нужно брать из реверса Z50); в вендорских деревьях есть 4 варианта (xdmac/hdmac × mb8ac0300/m10v).
4. **SMP: включение второго A7 на Milbeaut описано в mainline** (`platsmp.c`): запись адреса `secondary_startup` в SRAM@0x0+0xf100·(cpu·4) и wakeup-IPI; у вендоров 4.4.15/4.19 это работает в продукте (GoPro: `nr_cpus=4 maxcpus=1`) [из исходников]. Наш DTS пока single-CPU и использует `cpu@0`, тогда как у SC2000A affinity `0xf00..0xf03` — расхождение, кандидаты в правки.
5. **Кадры Linux↔RTOS у всех ходят физическими адресами через IPCU без копирования**: `mlb_ipcu_fb.c` (GR III/BSP), `ipcublk` (rootfs GoPro с `/dev/ipcublk`), `ipcu_stream/cif_stream` (RTSP-сервер M10V, `data_address` + `phys`) [из исходников].
6. **Продуктовая практика Ricoh: Linux без fbdev** (`# CONFIG_FB=y` закомментирован в GR III defconfig; в GR IV fbdev выпилен вовсе) — дисплей всегда у RTOS; Linux-fb (mlb_ipcu_fb) включался только для HDMI [из исходников + 2026-12-04:645-668]. Т.е. «готового продуктового fb-пути на M10V» не существует — есть только шаблоны.
7. DOOM на GR III — это патч RTOS-прошивки, рисующий **CPU-блитом RGBA8888 в RTOS-буфер 720×480 в DDR** (физадрес из дескриптора, диапазон 0x40000000–0xC0000000) — без 2D-ускорителя и без Linux [из исходников: tools/gr3_doom.c:177-201].
8. «Ухищрения-ускорители» вне Milbeaut, проверенные для контраста: Sony A7M4 — GPL-дамп ядра 4.9.337 с драйвером крипто-акселератора `elpspacc` (driver/export/userspace) [из исходников]; Hasselblad X2DII — фикс кривого вендорского USB-gadget **runtime-kprobe-модулями** (uvc_ssp_guard/uvc_iso_recover) [из документации репо]; Sigma fp — реверс кодека с картой регистров 0xC0700000–0xC0730000, «HEVC mode 8 форсится, но записи нет — в прошивке нет HEVC-муксинга» [из документации репо].
9. Наша экономия CPU честнее всего строится из: XDMAC-memcpy (перенос копий на DMA) + второй A7 по mainline-SMP + GR/LCH-слой дисплея с pan/vsync (шаблоны `mlb_ipcu_fb.c`/`disp8m-fb.c`) + приём кадров от RTOS по IPCU-физадресам. Это все компоненты, которые реально существуют в исходниках.

---

## 1. Карта: камера/чип → ядро → где драйверы → кто рисует/декодирует

| Камера/продукт | Чип | Ядро Linux | Драйверы дисплея/2D/DMA/кодека в дереве | Кто рисует/декодирует |
|---|---|---|---|---|
| Nikon Z50 (наш) | SC2000A (M-10V) | 4.19 (наш сбор) | нет ни одного (DTS bring-up: только GIC/timer/memory, `z50-bringup.dts:1-33`) | пока всё CPU |
| Ricoh GR III / IIIx | SC2000 | 4.4.15, Yocto Poky 2.2 (сервисы camctld/sysmgrd/netmgrd/bled/webapid/usbd/mtpd) | fbdev-файлы в дереве есть (`mlb_ipcu_fb.c` 3508 строк, `socionext/disp8m-*`), но `# CONFIG_FB=y`, `# CONFIG_MEDIA_SUPPORT=y` закомментированы (`milbeaut_ricoh_GRIII_HM_defconfig:197-199,212`); DMADEVICES=y (:260), CMA 16 МБ (:120-121) | RTOS; Linux-fb только для HDMI (fb_gr10, буфер 0xA962C000) [2026-12-04:666-731] |
| Ricoh GR IV | SC2000 | 5.15.182 | drivers = block/clk/dma/i2c/mmc/net/pinctrl/reset/snihotplug/spi/tty/usb; **drivers/dma содержит все 4 milbeaut DMA-драйвера**; fbdev/media выплачены | RTOS [2026-12-04:665-672] + ls `ricoh-imaging_oss/GRIV_121/linux-5.15.182/drivers/dma/` [из исходников] |
| GoPro HERO8-10 (GP2) | Socionext (KARINE EVB, 4×A53) | 4.19.124 (`hypoxic_GP2-linux-4.19.124`) | `CONFIG_FB=y`, `CONFIG_DMADEVICES=y`, `CONFIG_UBIFS_FS=y`, `VIDEO_VIVID=m`, SMP/PREEMPT/THUMB2/NEON=y; DTS: hdmac0 0x1e100000 IRQ124+, hdmac1 0x1e110000 IRQ132+; медиа-кодека нет | RTOS (видео), Linux — сеть/USB/хранение [2026-12-04:601] |
| GoPro HERO6/7 Black, GP1 | SC2000A | 4.4.15 BSP = `m10v_mono/linux-bsp/linux-4.4.15` | полный вендорский набор: `disp8m-fb.c`, `mlb_ipcu_fb.c`, `f_hdmi_tx14.c`, dma ×4, `drivers/sniipcu/`, `mailbox/f_ipcu.c`, `block/ipcu.c` (ipcublk), clk-m8m, reset-exstop, pm_domains | RTOS; Linux обслуживает сеть/USB; rootfs у HERO10 с `/dev/ipcublk` [GITHUB-M10V-...-RU.md:56,163-167] |
| Mainline Linux | SC2000A | 5.x/6.x | **только 10 файлов**: clk, xdmac, hdmac, usio, sdhci, platsmp, timer, dtsi/evb — дисплея/2D/кодека в mainline нет [из исходников: ls `linux-mainline-milbeaut/`] | — |
| Sony ZV-E10 | BIONZ (не Milbeaut) | GPL-дамп: `src/linux-kernel.tar.gz`, в распакованном — только `drivers/{udif,usb}` | Sony UDI-фреймворк (bdev/cdev/device/driver/io/irq/malloc/proc) [из исходников: ls] | RTOS |
| Sony ILCE-7M4 | BIONZ | 4.9.337 (Makefile) | есть `elpspacc` — драйвер крипто-акселератора + export + userspace [из исходников: ls] | RTOS |
| Sigma fp / fp L | не Milbeaut | нет ядра | fp-codec-lab: `codec-driver-map/regmap-C0700000-C0730000.txt`, cineform/hevc-test | RTOS; кодек реверсится [из документации репо] |
| Leica M11 | не Milbeaut | нет ядра | notes: JPEG color-pipeline, hash-chain, updater | RTOS [из документации репо] |
| Fujifilm (fujihack) | не Milbeaut | нет ядра | патчи прошивки + Graphics/POSIX API поверх RTOS API, GPL-3.0 | RTOS [из документации репо] |
| Hasselblad X1D/X2D | i.MX6Q / Android-eagle (не Milbeaut) | 3.14.28 / 5.4.123-rt59 | USB на внешнем FX3 (X1D); UVC-gadget чинят kprobe-модулями (X2DII) | Linux GUI (Weston/Qt) — но не Milbeaut [GITHUB-HASSELBLAD-...-RU.md:9-14,67] |

Замечание про GP2: `CONFIG_NEON=y, CONFIG_KERNEL_MODE_NEON=y` в `hypoxic_GP2-linux-4.19.124/arch/arm/configs/milbeaut_m10v_defconfig` [из исходников] — потому что GP2-чип это A53 (dmesg HERO10: Cortex-A53 0x410fd034, GICv3 [GITHUB-M10V-...-RU.md:163]). **NEON-приёмы GoPro на наш A7 непереносимы** — это принципиальная разница «совсем другой CPU», несмотря на одно семейство драйверов.

---

## 2. 2D/GEVG: что есть и чего нет

### 2.1 Поиск Linux-драйвера GEVG

Проверено `git grep`/`grep` по паттернам `gevg|GCD_2D|g2d`:
- `m10v_mono/linux-bsp/linux-4.4.15` (drivers, include, dts): 0 вхождений [из исходников];
- `hypoxic_GP2-linux-4.19.124`: единственные вхождения `g2d` — в чужих DTS (at91sam9263, exynos4/5, atlas7, s5pv210 — их собственные g2d-блоки), Milbeaut-файлов нет [из исходников];
- `ricoh-imaging_oss` (GRIII 4.4.15 + GRIV 5.15.182): 0 вхождений [из исходников];
- `linux-mainline-milbeaut` (10 файлов): нет ни gevg, ни g2d, ни дисплея [из исходников];
- `m10v_mono/ca7_rtos` (RTOS T-Kernel): `gevg` — 0; `*2d*` даёт только JDS-файлы (`_jdsela2d.h`, `_jdsxh2d.h`, `jdsela2d.c`) [из исходников].

Вывод: [оценка] 2D-ускоритель M-10V в этих деревьях не имеет ни Linux-драйвера, ни RTOS-драйвера с этим именем. Прежняя формулировка «в чипе есть 2D-векторный GPU, но регистр его запуска не найден» (2026-12-04:17) остаётся в силе; новых улик о GEVG этот раунд не добавил — добавил соседние блоки (ниже).

### 2.2 RTOS-заголовки JDS — самый полный доступный источник карт регистров дисплея/GR

`m10v_mono/ca7_rtos/target/cpu_tkernel/basefw/MILB_API/MILB_Header/` (copyright Socionext 2015; SPDX-тегов в заголовках нет [из исходников]):

Семейство файлов `include/Image/` (полный листинг [из исходников]):
- дисплей-топ: `_jdsdisp_top.h`, `_jdsdisp_tbl.h`, `__jdsdisp_dbg.h`, `__jdsdisp_dcore.h(+_tbl)`, `__jdsdisp_dsi.h`, `__jdsdisp_hdmi.h`, `__jdsdisp_grch.h` (GR-канал), `__jdsdisp_lch.h(+_tbl)` (L-канал = наш LCH), `__jdsmxic_tbl.h` (MXIC — шина/коммутатор);
- конвертеры/память дисплея: `_jdsb2r_f2e.h` + `__jdsb2r_f2e_sram.h` (block-to-raster), `_jdsr2y_f2e.h` + `__jdsr2y_f2e_sram.h` (RGB→YUV), `_jdsela2d.h` (early-access cache), `_jdsrdma.h` + `__jdsrdma_core_reg.h` + `__jdsrdma_top_reg.h` (read-DMA дисплейного пути);
- захваты/ISP: `_jdsiip4b.h` (+ram/lut/pixfmttbl), `_jdscnr1a.h` (+ofl/otf/cspr), `_jdsraw3a.h`, `_jdsshdr.h`, `_jdsltm1a_*` (LTM), `_jdsimg.h`, `_jdsme.h`, `_jdsfpt.h(+ahb)`, `_f_jpg7c_wrap1a.h` (JPEG JPG7C!), `_f_hdmitx2p0_lp.h`, `_f_mipidsi11tx_lp.h`, `_jmlbmh2a.h`, `_sdramc.h`.

Ключевое — **GRCH (Graphics Renderer CHannel), база SC2000 0x2890_2000** (`__jdsdisp_grch.h`, только имена/оффсеты [из исходников]):
`GRRST 0x2000, GRTRG 0x2100 (trigger), GRRPGCTL 0x2110, GRIDT 0x2200 (формат входа), GRTISIZE 0x2204, GRTDSTA 0x2208, GRIPO 0x2210 (порядок байт/плоскостей), GRSCCTL 0x2214 (скейлер), GRERCV 0x2218 (expand), GRISIZE 0x2400, GRSA0 0x2440, GRSA 0x2480 (старт-адрес), GRASA 0x24C0 (alpha), GRHGA 0x2500, GRAHGA 0x2540, GRDSTA 0x2580, GRAREN 0x25C0 (area enable), GRBSL 0x25C4 (blend level), GRBLINK 0x25E0 (blend link), GRBINIT 0x2600`.
Это ровно тот набор, которым Linux-драйвер `mlb_ipcu_fb.c` программирует GR-канал (GRSA/IPO/TRIG, RGBA8888=0, RGBA4444=2, 10 area, аппаратный expand, R2Y/YCAL/CBCAL) [2026-12-04:645,589,726] — т.е. заголовки RTOS и Linux-драйвер описывают один и тот же блок, и они согласуются между собой.

Соответствие адресов: SC2000 JDS живёт в 0x288B–0x2890_xxxx, у Z50 тот же блок виден в 0x2014xxxx (GRIDT/GRIPO/GRY2R совпадали на 0x20146xxx [2026-12-04:590]; наш LCH 0x20144000). Сдвиг по образцу GIC: SC2000 0x1d001000 → Z50 0x04301000 (контекст задачи; в mainline dtsi `milbeaut-m10v.dtsi:60-66`). [оценка] множитель сдвига не выводился — для каждого блока базу сверять на живой камере.

### 2.3 XCH/XH2D и ELA2D — соседние блоки дисплея (кандидаты «недостающего 2D»)

- `_jdsxh2d.h` — блок **JDSXH2D @ 0x288C_0000**: `SR 0x0 (status), XCHICE 0x4 (enable XE0/XE1), XCHICF 0x8 ( XF0/XF1), XTRG0/1 0xC/0x50 (trigger), XDTYPE0/1 0x14/0x58 (тип данных), XMD0/1 0x18/0x5C (режим)...` [из исходников, первые 40 строк]. В RTOS-API есть файл `Project/Image/src/jdsxch.c` (11 строк) и `jdsela2d.c` [из исходников: ls]. Назначение по имени — 2-канальный «кросс-коммутатор» путей дисплея (xe/xf enable + trigger + data type × 2 канала). [гипотеза] Это НЕ GEVG (2D-вектор), но это единственный «2D»-именованный блок в дисплейном семействе — при реверсе GEVG стоит стартовать с соседей 0x288B–0x288C_xxxx.
- `_jdsela2d.h` — **ELA @ 0x288B_0000**: `EARCACHE 0x0, EAWCACHE 0x4 (read/write early-access cache, поля по 4 бита ×3), EARPROT 0x8 (3×3-битная протекция)` [из исходников] — кэш дисплейного пути с protection-регистром; для нашего вывода 720×480 полезен как «разгон полосы DDR» и как образец того, что дисплейный блок сам тянет память через RDMA (`__jdsrdma_core_reg.h`).

---

## 3. Дисплей: fbdev-драйверы и что перенимать

Ничего нового сверх D2 не нашлось, но статусы подтверждены по первоисточникам:

1. `mlb_ipcu_fb.c` (3439/3508 строк, GPL, Socionext/Linaro) — единственный **продуктово-живой** fbdev на SC2000A-классе: compatible `socionext,sni-gr`; GR-канал DCORE (TRIG 0x200, VCYC 0x308, OHSIZE 0x32C, R2Y 0x490, YCAL 0x4B0, CBCAL 0x4BC, CLIP); кадры приходят от RTOS по IPCU-mailbox с полем `input_image_ph_address` (физадрес!); IFMT_RGBA8888=0 / IFMT_RGBA4444=2 (строки 104-105); 10 аппаратных area-спрайтов; аппаратный expand-скейлинг; FBIOSWITCH_GR_SETTING [2026-12-04:645,589,726].
   Но в GR III продуктовый defconfig его выключает вместе с FB (строки 212, 197-199 `milbeaut_ricoh_GRIII_HM_defconfig`) [из исходников]. Включался он только на HDMI GR0 (fb_gr10, фиксированный буфер 0xA962C000 в DTS) [2026-12-04:731].
2. `disp8m-fb.c` (1310 строк, GPL-2.0, `drivers/video/fbdev/socionext/`) — классический fbdev M8M/MB86S7x: 3 fb — OSD0/OSD1 = ARGB8888/XRGB8888, MAIN = **YVYU** (строки 78-91); `pan_display` + completion по vsync [2026-12-04:646]. Это готовый каркас для нашего случая: **MAIN-слой = YYUV-видео (наш LCH 0x20144000), OSD = ARGB8888 (наш UI)**. Рядом `disp8m-dpi.c` (223, DPI-панель), `fdb.c` (479, helper), `f_hdmi_tx14.c` (1367, HDMI TX) [2026-12-04:648-649].
3. DRM для Milbeaut в mainline отсутствует (в `linux-mainline-milbeaut` нет ни одного display-файла; в `linux-mainline-analogs` DRM-аналоги — только чужие: `exynos_drm_fimd.c` «окна + выбор интерфейса + теневые регистры», `dw-mipi-dsi.c` «тот же IP, что 0x2014C000 в Z50») [из исходников: `linux-mainline-analogs-8d7fe988/SOURCES.md:18-19`].
4. RTOS-путь дисплея — `Project/Image/src/jdsdisp3a.c` (+ `jdsxch.c`, `jdsrdma.c`, `jdsb2r_f2e.c`, `jdsr2y_f2e.c`) в ca7_rtos [из исходников: ls]. Читать его как «эталонную последовательность инициализации» при отладке нашего fb.

Перенимаемое для вывода RGBA и видео-слоя: модель «3 fb + pan + vsync-completion» из `disp8m-fb.c`; формат-таблицу (RGBA8888/RGBA4444/YVYU) и GR-канал с area/blend (GRBSL/GRAREN/GRBLINK) из `mlb_ipcu_fb.c` + `__jdsdisp_grch.h`; приём кадров от RTOS — IPCU-mailbox с физадресом (см. §5.3).

---

## 4. DMA: dmaengine-драйверы Milbeaut

Найдены 4 вендорских/мейнлайновых драйвера [из исходников]:
- `drivers/dma/` в `m10v_mono/linux-bsp/linux-4.4.15`: `mb86s7x_hdmac.c`, `mb8ac0300-hdmac.c`, `mb8ac0300-xdmac.c`, `milbeaut-xdmac.c` [из исходников: ls];
- `hypoxic_GP2-linux-4.19.124/drivers/dma/`: `milbeaut-xdmac.c`, `milbeaut_hdmac.c` [из исходников: ls];
- `ricoh-imaging_oss/GRIV_121/linux-5.15.182/drivers/dma/`: те же 4 файла [из исходников: ls];
- `linux-mainline-milbeaut/`: `milbeaut-xdmac.c` (420 строк), `milbeaut-hdmac.c` (582 строки) [из исходников].

### 4.1 XDMAC = memcpy-контроллер (наш главный кандидат)

`linux-mainline-milbeaut/milbeaut-xdmac.c` (GPL-2.0, Linaro/Socionext 2019) [из исходников]:
- возможности: **только DMA_MEMCPY** (`dma_cap_set(DMA_MEMCPY, ...)` :331), ширины 1/2/4/8 байт (:56-59);
- глобальный регистр `XDACS 0x00`, бит 28 `XE` = engine enable (:22,35,292-308);
- канал = база + `chan_id*0x30` (:284): `XDTBC 0x10` = длина-1, `XDSSA 0x14` = src-физадрес, `XDDSA 0x18` = dst, `XDSAC 0x1C`/`XDDAC 0x20` = burst (SBS/SBL поля, дефолт 3/15 :36-44), `XDDES 0x28` = запуск (CE bit28, SE 24, TF 23-20=1, EI/TI прерывания :46-51,146), `XDDSD 0x30` = статус (IS_NORMAL=0x8 :53-54, ack по IRQ :168-169);
- compatible `socionext,milbeaut-m10v-xdmac` (:404), IRQ на канал через `platform_get_irq` (:270-283).

Применимость к Z50: драйвер самодостаточный, виртуально-дма-фреймворк; **не хватает только узла DTS с базой/IRQ XDMAC нашего чипа** — в mainline dtsi его нет, а в GP2-дереве узла XDMAC тоже нет (в 4.19 dtsi живёт только hdmac). [гипотеза] базу XDMAC на Z50 нужно снять у живой прошивки/SDK (D1-стиль CODECSNAP); драйвер можно подключить сразу после этого.

### 4.2 HDMAC = периферийный slave-DMA (IDREQ)

- M10V-узлы (4.19, `hypoxic_GP2-linux-4.19.124/arch/arm/boot/dts/`): `hdmac1 @0x1e110000, compatible socionext,milbeaut-m10v-hdmac, IRQ 132,133,...` (`milbeaut-m10v.dtsi:119-144`), USIO-uart потребляет `dmas = <&hdmac1 22>, <&hdmac1 21>` (:142-143); `hdmac0 @0x1e100000, IRQ 124,125,...` (`milbeaut-m10v-evb-vbd.dts:185-190`) [из исходников].
- MB86S27 (4.4.15, `mb86s27-SDwrite.dtsi`): `hdmac0 @0x2b050000` (USB), `hdmac1 @0x2c020000` (audio IDREQ), `hdmac2 @0x2c030000` (USIO IDREQ), compatibles `socionext,mb8ac0300-hdmac`/`socionext,mb86s7x_hdmac` (:1170-1223) [из исходников].
- Вывод: [оценка] HDMAC — для UART/audio/USB-потоков, не для копирования кадров; memcpy-работу должен нести XDMAC.

---

## 5. Ухищрения загрузки и производительности

### 5.1 SMP на M-10V (mainline, GPL-2.0)

`linux-mainline-milbeaut/platsmp.c` [из исходников]:
- boot secondary: в SRAM (`socionext,milbeaut-smp-sram`) пишется `__pa_symbol(secondary_startup)` по смещению `cpu*4`, затем `arch_send_wakeup_ipi_mask` (:23-44);
- init: SRAM ищется по compatible, в 4 слота пишется `KERNEL_UNBOOT_FLAG=0x12345678` (:19, 46-66);
- hotplug: `cpu_die` (GIC down, v7 exit coherency flush, wfi) / `cpu_kill` (сброс флага) (:68-87);
- CPU-номера = MPIDR affinity 0..3, но в DTS регистры ядер `0xf00,0xf01,0xf02,0xf03` (`milbeaut-m10v.dtsi:17-37`) [из исходников].
- PM: `PM_SUSPEND_STANDBY` (wfi) и `PM_SUSPEND_MEM` (cpu_suspend + phys_reset(cpu_resume)) (:99-146).

Для нас: (а) включение второго A7 @400 МГц = ~2× на конверсию кадров; (б) **расхождение нашего DTS**: у нас `cpu@0` и `reg=<0>` (`z50-bringup.dts:19`), у SC2000A affinity `0xf00+` — при включении SMP приводить к вендорскому виду. [гипотеза] значения `0xf00..0xf03` валидны и для Z50 (тот же кристалл SC2000A, но на нашей плате SAPP может уже крутить core1 под RTOS — проверять `mpidr` живьём).
- Практика GoPro: `nr_cpus=4 maxcpus=1` — SMP-ядро с одним активным CPU (dmesg HERO10 [GITHUB-M10V-...-RU.md:163]) — образец «компилируем SMP, включаем по одному».

### 5.2 Память/rootfs/файловая система

- GR III: `CONFIG_DMA_CMA=y`, `CONFIG_CMA_SIZE_MBYTES=16` (`milbeaut_ricoh_GRIII_HM_defconfig:120-121`) [из исходников] — CMA-пул 16 МБ для DMA-буферов; готовый паттерн для наших кадров/кодека.
- GR IV: Linux выделяют **160 МБ из 2 ГБ** (0x40000000–0x43000000 + 0x44f00000–0x4bf00000), RTOS живёт на 0x53000000 [2026-12-04:672, radium-wang docs] — образец «маленький Linux в углу DDR».
- GoPro: rootfs = `/dev/ipcublk` (ext4 ro поверх IPCU-virtblk к RTOS) + UBIFS=y [GITHUB-M10V-...-RU.md:56,163-167; GP2 defconfig UBIFS]. Для Z50 аналог — если захотим грузиться без SD, хранилище может быть у RTOS, а Linux читает через IPCU-блок-девайс (`drivers/block/ipcu.c`).

### 5.3 Обмен кадрами Linux↔RTOS без копирования (готовые шаблоны)

- **IPCU-mailbox + физадрес**: `mlb_ipcu_fb.c` получает от RTOS сообщение с `input_image_ph_address` и отдаёт адрес прямо в GR-канал дисплея [2026-12-04:645,726]. Zero-copy в чистом виде.
- **IPCU-stream для видео**: `killsmm_m10v_multimedia_server/include/cif_stream.h` — дескрипторы кадров с `data_address` и флагом `phys` (:174-179); сервер тянет H264 от RTOS и раздаёт RTSP/JPEG, работая с буферами RTOS по физадресам [из исходников + GITHUB-M10V-...-RU.md:93-94].
- **userspace-API**: `include/uapi/linux/ipcu_userland.h` (m10v_mono) + `libcmfwk.so`/`libshmem_manager.so` на GR III (IPCU/mmap/shmem) [GITHUB-M10V-...-RU.md:94; gr3x-fw-hack docs/system.md:26-27].
- Для нашей задачи «RTOS декодирует H.264 → Linux показывает»: LCH-слой может сканировать физадрес, который RTOS положил в IPCU-очередь; копий нет вовсе.

### 5.4 Оживление периферии (для нашего fb/LCH/DMA)

Трёхступенчатая схема из BSP (подробно разобрана ранее [GITHUB-M10V-...-RU.md:79-88]): (1) 2-битные клок-поля CLKSTOP (запись 2=run), (2) снять RAM_PD-бит (EXS+0x40: bit5 NETSEC, bit6 USB2, bit7 USB30, bit10 eMMC), (3) glue-регистры. Для дисплея: `disp8m-fb.c`/`fdb.c` содержат клоковую подготовку вендорного fb-драйвера — при отладке нашего LCH разбирать её по образцу. PM-домены (`mach-milbeaut/pm_domains.c`, домены USB/SD/HDMI/...) — если в нашем 4.19 их нет, периферия может остаться в power-down после SAPP.

### 5.5 Бутлоадер Stubby (mb8ac0300/mb86s7x/GP1) — приёмы

`stubby-1.60.1` [из документации репо + ls]:
- «small, selfcontained… fully-featured configuration is <36KB», прямая загрузка Linux, DTB + runtime-fdt правки, initramfs, stateless-порядок boot-источников (README);
- RSA-проверка `boot/kernel+dtb.sig` (README.crypto, `CONFIG_RSA_SIGNATURE`);
- splash: платформа даёт `board_start_video()`, generic compressed-BMP `CONFIG_DRIVER_BMPRLE8` (README.splash) — пример «логотип до Linux» через прямой fb в бутлоадере;
- blobs `RS_MILBCM0.bin`, конфиги `SD-GP1` [из исходников: ls].
У нас бут — SAPP, поэтому stubby полезен только идеями (минимальный DTB-патчер, splash).

### 5.6 Практики не-Milbeaut, применимые методологически

- **Hasselblad X2DII**: кривой вендорский USB-gadget чинят загружаемыми модулями с kprobe (`uvc_ssp_guard` на `usb_add_function+0xe8`, `uvc_iso_recover` против -EXDEV), без пересборки ядра [GITHUB-HASSELBLAD-...-RU.md:67] — образец runtime-фикса вендорского кода; для нашего 4.19 — проверить CONFIG_KPROBES/KHEADERS.
- **DOOM на GR III** (Nielk74): PureDOOM вшит в RTOS-прошивку `fwdc239b.bin`; кадр — CPU-блит 640×480→720×480 в RTOS-буфер: дескриптор `b+8` = физадрес, `b+0x18` = размеры (720/736×480), формат 5 = RGBA-байты, проверка диапазона 0x40000000–0xC0000000 (`tools/gr3_doom.c:177-201`) [из исходников]. Ценность для нас: подтверждение, что экранный буфер GR III = линейный RGBA8888 720×480 в DDR, и паттерн «дескриптор с физадресом».
- **Sony A7M4**: полный GPL-дамп ядра 4.9.337 с **драйвером аппаратного крипто-ускорителя elpspacc** (driver/export/userspace) [из исходников: ls] — пример того, как вендор камеры открывает драйвер «не-картинного» ускорителя, в отличие от Milbeaut-вендоров.
- **Sigma fp** (charlatanshost_fp-codec-lab): реверс кодека — regmap 0xC0700000–0xC0730000, «Mode 8 (HEVC) форсится патчем, запись фейлится — в прошивке нет HEVC-муксинга», входное кольцо энкодера смэплено [из документации репо: README-таблица статусов] — прямая параллель нашей D1-методологии по 0x24070000.
- **Fujihack**: Graphics/POSIX/IO-API над RTOS API, модельные заголовки, GPL-3.0 [из документации репо] — шаблон «как рисовать в камере без Linux».
- **Leica M11** (matnetik): только notes по JPEG-pipeline/контейнеру .FW [из документации репо] — к дисплею/DMA отношения не имеет.

---

## 6. Таблица «что перенять → файл → применимость к нашему Linux»

| # | Что перенять | Файл/источник | Лицензия | Применимость к Z50 |
|---|---|---|---|---|
| 1 | dmaengine memcpy (кадры/конверсия) | `linux-mainline-milbeaut/milbeaut-xdmac.c` (420 строк) | GPL-2.0 | Высокая: compatible `socionext,milbeaut-m10v-xdmac` — наш чип; не хватает базы/IRQ узла — снять с живой Z50 [оценка]. Копирование блоков кадра уйдёт с CPU |
| 2 | SMP-метод для 2×A7 | `linux-mainline-milbeaut/platsmp.c` + `milbeaut-m10v.dtsi:13-37,93-103` | GPL-2.0 | Высокая: нужен узел SRAM@0x0 (smp-sram@f100) и cpu-regs 0xf00/0xf01; проверить, не держит ли SAPP core1. CPU-reg в нашем dts (`cpu@0`) поправить |
| 3 | Регистровая карта GR/LCH/DCORE/RDMA/R2Y | `m10v_mono/ca7_rtos/.../MILB_Header/include/Image/__jdsdisp_*.h`, `_jdsrdma*.h`, `_jdsb2r_f2e.h`, `_jdsr2y_f2e.h` | Copyright Socionext 2015, SPDX нет — считать проприетарной справкой | Справочная: базы SC2000 0x288B–0x2890xxxx пересчитать на наш 0x2014xxxx; сверять имена регистров (GRIDT/GRIPO совпадали [2026-12-04:590]) |
| 4 | fbdev-каркас: 3 слоя, pan, vsync-completion, YYUV MAIN + ARGB OSD | `drivers/video/fbdev/socionext/disp8m-fb.c` (m10v_mono 4.4.15; строки 78-91 форматы) | GPL-2.0 | Высокая как шаблон API; регистры — M8M/mb86s27, сверять с нашими 0x20146xxx |
| 5 | GR-канал: RGBA/area/expand/blend + IPCU-кадры | `drivers/video/fbdev/mlb_ipcu_fb.c` (m10v_mono/GR III) | GPL (Socionext/Linaro) | Высокая: тот же блок, что наш GR на SC2000A; вход — физадрес от RTOS = наш будущий видео-слой |
| 6 | CMA-пул для кадров | `milbeaut_ricoh_GRIII_HM_defconfig:120-121` | GPL (конфиг) | Прямая: CONFIG_DMA_CMA=y, 16 МБ (или больше под 720×480×4 × N) |
| 7 | Rootfs через RTOS (ipcublk) | `drivers/block/ipcu.c`, `drivers/sniipcu/`, `mailbox/f_ipcu.c`, uapi [`ipcu_userland.h`](../../2026-11-24-socionext-lcd/a1-github/extracts/ipcu_userland.h) (m10v_mono) | GPL | Средняя: нужно, если решим хранить данные у RTOS; иначе не трогать |
| 8 | Клок/питание: CLKSTOP(2=run)/RAM_PD/pm_domains | `drivers/clk/clk-m8m.c`, `drivers/reset/reset-exstop.c`, `arch/arm/mach-milbeaut/pm_domains.c` (m10v_mono) [GITHUB-M10V-...-RU.md:39-42,79-88] | GPL | Высокая методологически: то же трёхступенчатое оживление для LCH/HDMI/USB на Z50 (наши окна 0x0428xxxx) |
| 9 | Runtime-фикс вендорского драйвера kprobe-модулем | scanfsec `hasselblad-x-unleashed` (uvc_ssp_guard/uvc_iso_recover) [GITHUB-HASSELBLAD-...-RU.md:67] | см. репо | Средняя: шаблон для нашего 4.19 без пересборки (проверить KPROBES) |
| 10 | Splash до Linux (не критично) | `stubby-1.60.1` README.splash (`board_start_video`, BMPRLE8) | GPL | Низкая (у нас SAPP) |
| 11 | Крипто-ускоритель как класс | Sony A7M4 `elpspacc/driver/src` | GPL-дамп Sony | Низкая (другое железо), но прецедент «драйвер ускорителя в GPL-дампе камеры» |
| 12 | NEON/THUMB2-оптимизации | GP2 defconfig | GPL | **Неприменимо** — у нас A7 без NEON [из исходников defconfig + A53 dmesg] |

---

## 7. Расхождения с нашим деревом (конкретные правки)

По `z50-bringup.dts:1-33` против прочитанных деревьев:
1. `cpu@0 { reg = <0> }` — у SC2000A affinity `0xf00..0xf03` (`milbeaut-m10v.dtsi:17-37`) [из исходников]; при включении SMP — использовать `cpu@f00`/`cpu@f01` и `enable-method = "socionext,milbeaut-m10v-smp"` + узел SRAM@0x0 c `smp-sram@f100` (dtsi:93-103).
2. GIC: наш 0x04301000 vs mainline/vendor 0x1d001000 — известное расхождение (контекст задачи; dtsi:60-66). Не трогать без живой проверки.
3. Timer: наш `clock-frequency=48000000` vs mainline SC2000A `40000000` (dtsi:49) и GP2 dmesg «arch timer 24 МГц» [GITHUB-M10V-...-RU.md:169]. Три разных значения в семействе — проверить на живой камере [гипотеза].
4. Отсутствуют узлы, которые вендоры всегда описывают для tty/хранилища: USIO-uart 0x1e700010 IRQ141/149 (dtsi:82-89), reload-timer 0x1e000050 IRQ91 (dtsi:75-80), clk-ccu 0x1d021000 (dtsi:68-73). Для bring-up консоли/SD пригодятся.

---

## 8. Список проверенного (репозитории, папки, шаблоны)

Ядра/BSP/RTOS:
- `linux-mainline-milbeaut/` — весь набор (10 файлов, прочитаны dtsi/xdmac/platsmp полностью);
- `linux-mainline-analogs-8d7fe988/` — SOURCES.md + состав (файлы-аналоги mainline);
- `m10v_mono/linux-bsp/linux-4.4.15` — ls drivers/dma, grep gevg/g2d/xdmac/hdmac по dts (mb86s27-SDwrite.dtsi:1170-1223 и др.);
- `m10v_mono/ca7_rtos/target/cpu_tkernel/basefw/MILB_API/MILB_Header/` — ls include/Image (полный), чтение `_jdsela2d.h`, `_jdsxh2d.h`, `__jdsdisp_grch.h`, ls Project/Image/src; jdsxch.c = 11 строк;
- `hypoxic_GP2-linux-4.19.124` — ls drivers/dma, dts-файлы milbeaut-* (grep xdmac/hdmac), defconfig `milbeaut_m10v_defconfig` (SMP/PREEMPT/THUMB2/NEON/FB/MEDIA/DMADEVICES/UBIFS/CPU_FREQ), grep gevg/g2d;
- `ricoh-imaging_oss` — ls (GRIII_221/GRIV_121), GRIII defconfig (FB/MEDIA/DMA_CMA строки), ls GRIV drivers и drivers/dma, grep gevg;
- [2026-12-04, без перечитывания] `mlb_ipcu_fb.c`, `disp8m-fb.c`, GR III dts/HDMI-fb, GR IV memory map — по разделам D2 (:599-741).

Userspace/прошивочные хаки:
- `Nielk74_ricoh-gr3-doom` — README + `tools/gr3_doom.c` (полностью :160-215, fb-механика :177-201);
- `gr3x-fw-hack` — README + `docs/system.md` (полностью);
- `nils-fl_RicohGR` — README (состав: AF-study, SD-setups, firmware mod);
- `aa2246740_projectricoh` — ls (docs/firmware/research/tools, не углублялся);
- `radium-wang_ricoh-gr4-firmware-analysis-and-feature-expansion` — ls docs (shutdown-image, debug-mode, USB factory path — по заголовкам);
- `sony-zve10-gpl-2.02` — ls (src/linux-kernel.tar.gz; drivers = udif/usb), ls udif;
- `zve10-2026-11-22` — ls (набор zve10-qemu/RE-репо);
- `DavidBuchanan314_--_Sony-ILCE-7M4-Linux` — Makefile ядра (4.9.337), ls drivers, ls elpspacc;
- `fujihack_fujihack` — ls + README;
- `gueipul_--_sigma-fp-l-opengate-cinemod` — ls (README не читал);
- `charlatanshost_fp-codec-lab` — ls + README (таблица статусов), ls codec-driver-map (regmap-C0700000-C0730000.txt);
- `stubby-1.60.1` — ls + README/README.crypto/README.splash;
- `matnetik_m11-firmware-notes` — ls + README + ls docs;
- `killsmm_m10v_multimedia_server` — ls include, grep phys/pitch в cif_stream.h/ipcu_stream.h;
- обзорные заметки владельца: `GITHUB-M10V-ARMV7-2026-11-22-RU.md`, `GITHUB-HASSELBLAD-SJCAM-2026-11-22-RU.md` (прочитаны полностью); прежний отчёт [`2026-12-04-VIDEO-PLAYBACK-ITOGI-RU.md`](../../2026-12-04-VIDEO-PLAYBACK-ITOGI-RU.md) — по заголовкам и grep-цитатам (строки 17-194, 583-741).

Шаблоны/паттерны, проверенные на отсутствие: GEVG в 5 деревьях (см. §2.1); XDMAC-узел в DTS M10V 4.19 (нет — только hdmac); fb/DRM в mainline-наборе (нет).

---

## 9. Что не найдено / честно

- Linux-драйвер или RTOS-исходник именно GEVG — не найден ни в одном проверенном дереве; имя не встречается вовсе (перечень проверенного — §8). Единственный «2D»-след в дисплейном семействе — XCH/XH2D 0x288C0000 с 2-канальными enable/trigger [из исходников], назначение не доказано [гипотеза].
- База/IRQ XDMAC на Z50 — не найдена (в M10V-деревьях узла XDMAC нет в DTS); [оценка] снять только живьём.
- Продуктового Linux-пути дисплея на M10V не существует: у GR III/GP2/GR IV дисплей всегда за RTOS; все fb-файлы — либо шаблоны (disp8m), либо включённый только для HDMI IPCU-fb.
- RTOS-функции `jdsdisp3a.c` не перечислены (grep по файлу упёрся в таймаут сетевого диска) — при следующем раунде стоит прочитать его последовательность инициализации.
- `gueipul_--_sigma-fp-l-opengate-cinemod` и `aa2246740_projectricoh` — просмотрены только оглавления; содержимое не анализировалось.
- Звук, USB, ISP-тракты (`jdsiip4b`) в этом раунде не разбирались (вне скоупа X2, кроме упоминаний).
