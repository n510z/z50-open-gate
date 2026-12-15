# X1: Как устроен Linux в прошивках GoPro (GP1/GP2/GP3) и что у них есть, а у нас (Nikon Z50 / M-10V) нет

Дата: 2026-12-06. Задача X1 (повторный запуск после сбоя). Метод: разбор ТОЛЬКО локальных исходников и логов из [`Z:/proshivka/mv10/sources/`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md) (git ls-files, точечные grep по файлам, чтение логов). Сеть не использовалась; сборки не запускались; в [`mv10`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace) ничего не писалось.

Обозначение статусов: **[из исходников]** — файл:строка в локальном репо; **[из документации репо]** — README/notes; **[оценка]** — наш вывод из совокупности; **[гипотеза]** — требует проверки.

---

## 0. Резюме (главное за 10 пунктов)

1. GP1 (HERO6/7/8/Max/9) = Socionext **SC2000A** — подтверждено логом камеры: `Machine model: Socionext SC2000A EVB w/ RTOS VBD` [из исходников, hypoxic_gopro-HERO7/dmesg:7]. Наш EXPEED 6 = M-10V/SC2000A — **тот же класс чипа**, что у GoPro HERO6–9.
2. GP2 (HERO10–13, MAX2) = Milbeaut **m20v / sc2006**, ARM64, 4×Cortex-A53 — подтверждено деревом ядра `arch/arm64/boot/dts/socionext/milbeaut-m20v.dtsi` (root compatible `socionext,sc2006`, четыре узла `arm,cortex-a53`, GICv3, PSCI) [из исходников] и упоминанием `milbeaut-m20v-pmc-pinctrl` в карте памяти HERO10 [из исходников, GoPro-Research/HERO10/memorymap.txt:52].
3. Ключевое архитектурное отличие от нас: **у GoPro Linux — вспомогательная ОС на 1 ядре, а весь медиа-конвейер (сенсор, ISP, H.265/H.264, дисплей, 2D) живёт в RTOS на остальных ядрах**. Linux-деревья GP1/GP2 вообще НЕ содержат драйверов дисплея/DRM/fbdev/GEVG/видеокодека (проверено ls-files и compatible-узлами DTS, см. §3.3, §5).
4. Быстрый старт у GoPro существует и виден в логах: `csc_handle_quick_start_mode`, `standby_was_syshiber`, `standby_was_wifihiber`, `from standby = 1` в бут-логе RTOS HERO7 [из исходников, hypoxic_gopro-HERO7/rtos_boot] + `Lineo Warp!! module loaded` на Linux-стороне [из исходников, kmsg]. Механизм «RAM в self-refresh» точным текстом локально НЕ найден — помечено как [гипотеза] с частичным подтверждением.
5. Rootfs GP2 = **squashfs LZ4 (128K блок)** + Yocto userland; root GP1 = romfs/MTD-устройство `/dev/nandblk`, init = **finit** (быстрый init) [из исходников].
6. Обмен Linux↔RTOS на всём M10V-семействе — **IPCU** (mailbox): у HERO10 rootfs вообще лежит на `/dev/ipcublk` (виртуальный блочный диск поверх IPCU, RTOS владеет eMMC) [из исходников, dmesg HERO10 + drivers/block/ipcu.c].
7. Прямого драйвера GEVG (наш блок 0x20180000) в ядрах GoPro НЕТ: имя-файловый поиск — 0, и полный текстовый git grep «gevg» по drivers/include/arch дерева 4.19.124 — 0 совпадений (фоновая задача завершилась после черновика). Зато найден Linux-драйвер периферии XM6-DSP: `drivers/snidsp/sni_dsp_drv_karine.c` (+ `sni_dsp_reg_karine.h`) — тот самый «sni-dsp-peri-driver 1d000000.xm6_peri» из dmesg HERO10. Шаблон «списков команд» для GEVG в этих репо не найден; искать в RTOS-репо (tkernel/m10v_ca7_rtos) или mainline — отдельной задачей.
8. Что переносимо нам прямо: DMA-драйверы (`milbeaut-xdmac.c`, `milbeaut_hdmac.c`, `m20v-hdmac`), IPCU-mailbox + ipcu_vblk, клок-контроллер karine/ccu, EXSTOP/RAM_PD-механика включения периферии (из BSP 4.4.15 SC2000), схема «кадр уходит в зарезервированную память без копий» (ipcu555-framed-source), squashfs-LZ4 rootfs, finit.
9. Что НЕ применимо/чужое: их медиа-архитектура целиком (у нас нет их RTOS-бинарей), Warp-модуль (завязан на их RTOS/загрузчик), Qualcomm/Ambarella ветки GoPro.
10. Практический вывод для Z50: GoPro не даёт нам готового кода для GEVG/дисплея — наоборот, она показывает, что Socionext такие блоки отдаёт RTOS. Но DMA/IPCU/клоки/EXSTOP-включение — прямые исходники-референсы того же SoC-семейства, которых нам не хватает.

---

## 1. Какие SoC в каких моделях GoPro [из документации репо + из исходников]

Таблица из `Z:/proshivka/mv10/sources/GoPro-Research/README.md:31-66` (база данных камер, поддерживаемая автором):

| Модель | Кодовое имя | Процессор | Сенсор | Комментарий |
|---|---|---|---|---|
| HERO6 (24) | Chopes | Socionext GP1 | IMX277 | 1 ГБ DDR |
| HERO7 Black (30) | Tavarua | Socionext GP1 | IMX277 | 2 ГБ DDR |
| HERO7 Silver (33) / White (32) | Badger / Boomer | Qualcomm APQ8053-Pro/Lite | IMX458 | не Socionext |
| HERO8 (50) | JBay | Socionext GP1 | IMX277 | |
| Max (51) | Coconuts | Socionext GP1 | IMX577 | |
| HERO9 (55) | Boilers | Socionext GP1 | IMX677 | |
| HERO10 (57) | Kongs | Socionext GP2 | IMX677 | dmesg: «Socionext KARINE EVB» |
| HERO11 Black/Mini (58/60) | Sultans / Pismo | Socionext GP2 | IMX677L | |
| HERO12 (62) | Red Bluff | Socionext GP2 | IMX677L | |
| HERO13 (65), MAX 2 (64) | Shipstern, Pebbles | Socionext GP2 | IMX677(L) | |
| HERO (2024) (66), HERO Lit | Fraction, Lit_Fraction | Ambarella H22 | IMX688 | не Socionext |
| MISSION1 (69/71) | Sandbar / Sandbar_Lite | **Socionext GP3 (TPK)** | IMX06A | «tpk» = кодовое имя EVB в DTB |

GP1 = SC2000A: `hypoxic_gopro-HERO7/dmesg:7` «Machine model: Socionext SC2000A EVB w/ RTOS VBD»; повтор в `h6vsh7compare:23`. **[из исходников]**

GP2 = m20v (sc2006): `hypoxic_GP2-linux-4.19.124/arch/arm64/boot/dts/socionext/milbeaut-m20v.dtsi` — root `compatible = "socionext,sc2006"`; `milbeaut-karine.dtsi` — `compatible = "socionext,karine"` (karine = платформа HERO10, совпадает с dmesg HERO10 «Socionext KARINE EVB» из заметки владельца). **[из исходников]**

GP3: DTB `socionext,milbeaut-tpk-evb` внутри прошивки MISSION1 — `23202_goprofw/docs/05-boot-chain.md:9,15` **[из исходников, разбор чужой прошивки]**. GP3 = тот же Milbeaut-класс (ARM64 + RTOS/DSP).

Отношение к нашему Z50: EXPEED 6 = SC2000A/M-10V = **прямой родственник GP1** (HERO6–9). Все репо GP1 (ядро 4.4.15 SC2000 BSP) для нас первичны; GP2 (m20v, ARM64) — «старший брат» с теми же принципами, но другими ядрами и адресами.

---

## 2. Организация Linux у GoPro

### 2.1 HERO7 (GP1): репо `hypoxic_gopro-HERO7` (логи с реальной камеры)

- Ядро: `Linux version 4.4.15 ... #1 SMP PREEMPT Thu Jun 7 2018, gcc 4.9.2` [из исходников, dmesg:4]. Та же версия, что вендорный BSP SC2000 (`m10v_mono/linux-bsp/linux-4.4.15`, см. заметку владельца GITHUB-M10V-ARMV7-2026-11-22-RU.md) — GoPro брала BSP Socionext **[оценка на основе совпадения версии]**.
- CPU: `ARMv7 Processor [410fc075] revision 5` = **Cortex-A7 r5p5** [dmesg:5]; VFP «implementor 41 architecture 2 part 30 variant 7» [dmesg:63].
- Частоты: `AVS value:0x0F, CM0/CA7 frequency at 100MHz/600MHz, DDR memory size:2GB` (Tavarua/HERO7); Chopes/HERO6 — те же частоты, 1 ГБ [из исходников, h6vsh7compare:2,7]. CM0 = Cortex-M0 супервизор @100 МГц.
- AMP-распределение: CONFIG_SMP=y, CONFIG_NR_CPUS=4 [config], но в рантайме: `RCU restricting CPUs from NR_CPUS=4 to nr_cpu_ids=1` [dmesg:37], `Brought up 1 CPUs` [dmesg:59], `MCPM boot on cpu_3 cluster_15` [dmesg:58]. **Linux работает на ОДНОМ ядре из четырёх; остальные — RTOS.** Точная формулировка «3 ядра T-Kernel» локальным текстом не найдена; идентификация RTOS не завершена (см. §6.3) — само AMP-разделение 1+3 подтверждено, имя RTOS — [гипотеза].
- RTOS-конвейер (таски RTOS, снятые `t rtos task`, [из исходников, rtos_tasks:5-80]): CACHE0/1/2, PMU0/1/2, **H265SRCN** (H.265-кодирование), CAP_CTRL, **R2Y_INT** (RGB→YUV-конверсия), **CNR_OTF** (шумодав on-the-fly), LTM_INT/MAP/LTM, SEN_INT/SEN_VD/SEN_HD/SEN_IF0..3 (сенсор и его интерфейсы), SRO1/2, B2B1/2 (buffer-to-buffer), PAS_*, **SEQ_VW0..24** (viewfinder-очереди), **wqDisp** (RTOS workqueue дисплея), wqReal0 (`systemwq_realtime`), HDMI_DT, BASEFW. Т.е. ВЕСЬ видеотракт — RTOS-таски на A7-ядрах.
- Загрузка/init: `init=/sbin/finit root=/dev/nandblk rootwait ro console=ttyUSI0,115200n8 console=/dev/tty1` [cmdline:1]. finit = Fast-Init (быстрый init-демон), rootfs — с MTD/NAND-устройства, read-only.
- Память: lowmem всего 82 МБ из 2 ГБ (`lowmem : 0x80000000 - 0x85200000 (82 MB)`) [dmesg:28] — Linux-зона крошечная, остальная DDR принадлежит RTOS [из исходников].
- Доступ Linux→RTOS: `gp1dropper` — «rewrites memory in the rtos from linux for code execution in the rtos»; `gp1info` — загрузка кода в RTOS-память и исполнение с MCR-чтением регистров GP1 [из документации репо, GoPro-Research/README.md:86-92]. Из самой камеры: `busybox devmem 0x28828240` [h6vsh7compare:13].
- Консоли RTOS: команды `t ...` (t frw, t api, t c disp, t rtos task, t dbg) — rtos_cheatsheat HERO10 [из исходников].

### 2.2 HERO10/11 (GP2): репо `hypoxic_GP2-linux-4.19.124` (ядро) + логи GoPro-Research

- Ядро 4.19.124 [Makefile:4-5]. Дерево: `arch/arm64/` — GP2 = **ARM64**. DTS: `milbeaut-karine-vbd*.dts` (vbd, vbd4gb, vbd8gb, + `-ble-linux` варианты), `milbeaut-karine.dtsi`, `milbeaut-m20v.dtsi`, `milbeaut-m20v-ref.dts/ref2.dts`, `milbeaut-m20v-gpio.h`, плюс `karine-rtos.h` [git ls-files, из исходников]. Имя «vbd» = вариант с RTOS VBD (rootfs через ipcublk), «ble» — BLE-вариант [оценка по именам].
- Defconfigs: `arch/arm64/configs/milbeaut_karine_vbd_defconfig`, `..._vbd_gpdev_defconfig`, `..._vbd_gprel_defconfig` (gpdev/gprel = GoPro dev/release варианты [оценка по именам]), `milbeaut_m20v_defconfig` [git ls-files].
- karine_vbd_defconfig vs gpdev: у vbd есть `CONFIG_SMP=y`, `CONFIG_NEON=y`, `CONFIG_CPUFREQ_DT=y`, `CONFIG_PM_RUNTIME=y`, `VIDEO_VIVID_MAX_DEVS=64`; у gpdev: `CONFIG_PREEMPT=y`, `CONFIG_IPCU_VBLK=y` и **НЕТ SMP** (одно- CPU) [diff defconfig, из исходников]. Т.е. даже в ARM64-поколении выпускались сборки Linux на 1 ядро.
- ARM32-поддерево того же ядра содержит `arch/arm/boot/dts/milbeaut-m10v.dtsi` с root `compatible = "socionext,sc2000a"`, узлами `arm,cortex-a7-gic`, `socionext,milbeaut-m10v-ccu`, `milbeaut-timer`, `milbeaut-usio-uart`, `milbeaut-m10v-pinctrl`, `milbeaut-m10v-reset`, `socionext,f_usb30dr_fp_m10v` + `snps,dwc3`, `milbeaut-m10v-hdmac`, `milbeaut-spi`, `timer64`, `sdhci-3.0/4.0`, `exsint-m10v`, `mmio-sram` + `milbeaut-smp-sram`, `socionext,ipcu-device` ×2, `mlb01-pcie` [из исходников, grep compatible] — то есть **в том же дереве 4.19 есть и наша SC2000A (m10v)**.
- Defconfig ARM32: `milbeaut_m10v_defconfig` (ARCH_MILBEAUT_M10V, SMP, PREEMPT, THUMB2, HIGHMEM, **CMA 16 МБ**, PM_RUNTIME, PM_DEBUG, FB=y, **IPCU_FS**, BLK_DEV_RAM) и `milbeaut_m10v_vbd_defconfig` (добавляет PCI/PCIE_MILBEAUT_HOST/MSI, RT_GROUP_SCHED, TASK_XACCT; hostname «mlbel»; без MEMCG/CHECKPOINT_RESTORE) [из исходников].
- dmesg HERO10 (GoPro-Research/HERO10/dmesg.txt, процитирован в заметке владельца): `nr_cpus=4 maxcpus=1`, `root=/dev/ipcublk rootwait ro` (ext4 через IPCU-virtblk — **rootfs физически обслуживает RTOS**), `dwc3-milbeaut 1ba60000.usb31: dr_mode is Peripheral`, `mlb-usio-uart e700030.usio_uart: ttyUSI3 12500000`, `sdhci-milbeaut 19830000.mmc0` (SDIO WiFi 1SDR104), `sni_ipcu_mb_init ... ret=-22`, `sni-ipcu-driver c853000.snrtos2: probe failed -22` (потом ретраи), `sni-dsp-peri-driver 1d000000.xm6_peri: failed to request dma-controller` — **xm6-периферия DSP на 0x1D000000**; GICv3, boot EL2, CPU 0x410fd034 = Cortex-A53. lsmod: единственный модуль `dwc3_milbeaut` [из исходников, lsmod.txt].
- Карта памяти HERO10 [из исходников, memorymap.txt]: xdmac 0x0c840000/0x0c850000; ipcu 0x0c851000..0x0c853000 (`c853000.snrtos2` — канал к RTOS); GICv3 0x0d0e0000; pinctrl 0x0d151000; **ccu 0x0d152000** (+0x2204 «MW_Custom_EMMC_Start_Clock»); **cpuswitch 0x0d154344**; **`dff b000 milbeaut-m20v-pmc-pinctrl`**; updown-таймеры 0x0e000000..; karine-i2c ×5 0x0e005000..; hdmac ×4 0x0e100000..; usio-uart ×5 0x0e700000.. (ttyUSI1/3 — консоль); spi ×4 0x0f000000..; efuse 0x09000000 (ключ/mac, механизм доступа через 0x09000100); SMP-SRAM 0xf100; BootROM 0x08000000; Supervisor 0x08200000.
- RTOS-DTS камеры (Kongs MP.dts — декомпилированное дерево **RTOS**, не Linux: `banzai_dt_format_version`, `target,cpu = "armv8"`, `target,suspendible = <1>`) [из исходников, dts/Kongs MP.dts:7-13]: узлы device_type: cpk_i2c/spi/uart/adc_ctrl, PMIC act9150/act88760, дисплеи st7701s/st7796h, тач ft3308, IMU bmi260, **`loris`** и **`loris_hemicuda`** (loris = HAL/фреймворк RTOS GoPro [оценка]), `img_sensor_imx677`, `takumi_gv380s` (объектив), halnames: FRONT_LCD_*, LCD_DSI_RST, audio_awe/avshv/btstack и т.д. Дисплейные структуры RTOS HERO11: `IO_DISP.COMMON[0].LCH.LTRG`, `IO_DISP.COMMON[0].DCORE.TRG`, `IO_DISP.COMMON[0].GRCH[0].GRTRG`, `GRCH[1]` (два graphics-канала), DisplayPort-настройки [из исходников, «t c disp.txt»].

### 2.3 GP3 (MISSION1, разбор прошивки `23202_goprofw`)

- Контейнер GPRO 257.6 МБ, разделы [из исходников, data/partitions.csv]: p1 = ARM64 stage-1 104 КБ (plaintext), p2 = **RTOS/ISP firmware — единственный AES-шифрованный (entropy 8.00)**, p3 = Linux kernel Image, p4 = **squashfs rootfs (LZ4, 128K)**, p5 = DTB (`socionext,milbeaut-tpk-evb`), p6 = resource pack (звуки/panel/AI-лицензия).
- Цепочка: SoC ROM (ключ в OTP) → p1 → (p3+p5+p2); подпись каждого образа 96 Б (размер P-384, «疑似 ECDSA») [05-boot-chain.md:6-27].
- Вывод автора: «SoC — Socionext Milbeaut, ARM-сторона под Linux, видеоконвейер — на своём RTOS/DSP»; «ограничение 8K60 не в Linux и не в конфигах, а в зашифрованном RTOS-образе p2» [README.md + 05-boot-chain.md] [из документации репо, разбор бинарной прошивки].

### 2.4 Вывод: модель «Linux как пассажир»

Во всех трёх поколениях Linux у GoPro: 1 CPU (maxcpus=1 / nr_cpu_ids=1), маленькое окно памяти, rootfs через RTOS (nandblk/ipcublk), дисплей/кодек/сенсор — не у Linux. Это осознанная схема Socionext/GoPro: реалтайм-конвейер под RTOS на соседних ядрах, Linux — для сети/USB/файловой системы. Наш Z50-проект — противоположная модель (Linux владеет всем), поэтому прямое копирование «как у GoPro» невозможно без их RTOS; но отдельные компоненты (см. §5) переносимы.

---

## 3. Аппаратное ускорение в их деревьях

### 3.1 Что есть в Linux-деревьях (драйверы, совместимые с M10V-семейством) [из исходников]

| Блок | Драйвер в 4.19.124 | Драйвер в 4.4.15 BSP (m10v_mono) | Комментарий |
|---|---|---|---|
| DMA | `drivers/dma/milbeaut-xdmac.c`, `drivers/dma/milbeaut_hdmac.c` (+ в dtsi `m20v-hdmac` ×4, `m10v-hdmac`; в HERO10 map — 4 контроллера hdmac 0x0e100000..) | `milbeaut-xdmac.c`, `mb8ac0300-*`, `mb86s7x_hdmac.c` | Прямой референс для нашего неиспользуемого DMA-контроллера |
| IPCU (mailbox A7↔CM0/RTOS) | `drivers/block/ipcu.c` (ipcublk), binding `Documentation/devicetree/bindings/sniipcu/socionext,ipcu-device.txt`, узлы `socionext,ipcu-device` ×2 | `drivers/sniipcu/`, `drivers/mailbox/f_ipcu.c|snrtos_ipcu.c|ipcu_client.c`, uapi `include/uapi/linux/ipcu_userland.h` | Rootfs HERO10 = /dev/ipcublk |
| Клоки | `drivers/clk/clk-milbeaut.c`, **`drivers/clk/clk-milbeaut-karine.c`**; dtsi `milbeaut-m10v-ccu`, `milbeaut-m20v-2-ccu`, `milbeaut-karine-ccu` | `clk-m8m.c` (CLKSEL/CLKSTOP/CLKSTOPS/CLKSTOPC, PLLCNT), `clk-mlb01.c` | Карта «каких клоков касаться» |
| Reset/питание | `milbeaut-m10v-reset`, `milbeaut-m20v-reset`, `milbeaut-karine-reset`; файлы `drivers/reset/reset-milbeaut-karine.c`, `drivers/pinctrl/pinctrl-milbeaut-karine.c` | `drivers/reset/reset-exstop.c` (EXS 0x1B110000: SOFTRESET 0x0C, RAM_PD 0x40, CLKSTOP-паттерн «2=run»), `mach-milbeaut/pm_domains.c` | Чек-лист оживления периферии (наш CLKSTOP 0x04280078+) |
| XM6-DSP периферия | `drivers/snidsp/sni_dsp_drv_karine.c|.h`, `sni_dsp_reg_karine.h` (karine = GP2) | — | Единственный в дереве «мост» к DSP-блоку: включает периферию 0x1D000000.xm6_peri (dmesg HERO10), но не кодирует сам |
| USB3 | `drivers/usb/dwc3/dwc3-milbeaut.c` (glue: CKCTL 0x0/RCTL 0x4/RFC_CTL 0x10/JT_ADJ bit16 OVRCUR_EN + PHY-блок >0x24) | `dwc3-sn.c`, compatible `socionext,usb3mlb01,f_usb30dr_fp`, RAM_PD bit7 USB30 @0x1B110040 | Наш «код 43» — см. заметку владельца |
| SD/eMMC | `milbeaut-m10v-sdhci-3.0/4.0` в dtsi | `sdhci_f_emmc50.c`, `sdhci_f_sdh30.c` | dmesg HERO10 «sdhci-milbeaut» |
| UART/SPI/I2C | `milbeaut-usio-uart` ×8 (m20v), `milbeaut-spi`, `m20v-i2c`, `dw-i3c` | `usio.c`, `spi-sn-usio.c`, `i2c-sni2c.c` и др. | |
| Таймеры | `milbeaut-timer`, `milbeaut-updown-counter` ×6, timer64 | `milbeaut-timer.c` | arch timer 24/27/40 МГц |
| NOC | `drivers/bus/milbeaut_noc.c` | — | Network-on-chip монитор |
| PCIe | `socionext,milbeaut-pcie-rc` + `snps,dw-pcie` (m20v), `mlb01-pcie` (m10v), `PCIE_MILBEAUT_HOST` в vbd-defconfig | `mlb_m10v_pci_customer.c`, `pcie-sn-*.c` | |
| SRAM для SMP | `mmio-sram` + `socionext,milbeaut-smp-sram` (m10v dtsi), SMP-SRAM 0xf100 на HERO10 | — | Тритрампа запуска вторичных ядер |

Лицензии: ядро 4.19.124 — GPL-2.0 (COPYING в корне), файлы Socionext — GPL (drivers in-tree). BSP 4.4.15 — тоже GPL in-tree. Использование кода в нашем GPL-ядре 6.1 допустимо с сохранением лицензии **[оценка]**.

### 3.2 Чего в Linux-деревьях GoPro НЕТ [из исходников]

- **Дисплей/DRM/FB для Milbeaut**: в 4.19.124 `drivers/video/fbdev/` и `drivers/gpu/drm/` не содержат socionext/milbeaut (проверено ls + ls-files — пусто). DTS karine/m20v не описывают ни одного дисплея/DSI/DP-контроллера. Дисплейные регистры (IO_DISP.LCH/DCORE/GRCH) доступны только из RTOS-консоли [«t c disp.txt»].
- **GEVG / 2D-движок**: ни одного файла с именем gevg в дереве (git ls-files | grep gevg → 0), и полнотекстовый git grep «gevg» по drivers/include/arch → **0 совпадений**; g2d — только exynos upstream-копии. m20v.dtsi/karine.dtsi не описывают 2D. Вывод: **GEVG у GoPro принадлежит RTOS-миру, Linux-драйвера не существует в этих репо** [из исходников].
- **DSP/видеокодек**: периферия XM6-DSP имеет в дереве Linux-драйвер `drivers/snidsp/sni_dsp_drv_karine.c`, `sni_dsp_drv_karine.h`, `sni_dsp_reg_karine.h` — это тот «sni-dsp-peri-driver 1d000000.xm6_peri», что в dmesg HERO10 даёт «failed to request dma-controller» (т.е. Linux умеет включать/ресетить периферию DSP, но кодек-конвейер — не его). Само кодирование — RTOS: H265SRCN — RTOS-таск [rtos_tasks:11]. Файлов vcodec/decoder-драйверов в дереве нет.
- **Захват сенсора/ISP**: в Linux-DTS отсутствуют viif/isp-узлы; сенсор описан в RTOS-DTS (`img_sensor_imx677`) [Kongs MP.dts].

### 3.3 Значение для нашего GEVG-плана

Утверждение «у GoPro есть GEVG-драйвер в Linux» — **ложно** [из исходников]. GEVG (0x20180000, IRQ 97-99) у нас не задействован, и референса его Linux-драйвера в GoPro-репо нет. Кандидаты на поиск шаблона списков команд: RTOS-репо того же семейства (`tkernel`, `tron-forum_*`, `m10v_ca7_rtos` — вне этого задания X1), или поиск по другим папкам [`Z:/proshivka/mv10/sources`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md) (например, `soralis0912_MB8AC031-CFW`, `linux-mainline-milbeaut`) — отдельная задача. **[оценка]**

---

## 4. Ухищрения GoPro, которых у нас нет

1. **Быстрый старт/гибернация**: бут-лог RTOS HERO7: `csc_handle_quick_start_mode` [rtos_boot], `frw_power_boot_reason_init_early: standby_was_wifihiber 0. standby_was_syshiber 0.` [rtos_boot], `BOOT REASON: UNKNOWN (22), from standby = 1 (pre-boot src state = ibat), standby was wifi hibernate = 0` [rtos_boot]. Плюс `drv_dbmd4_exit_hibernation` (гибернация аудио-DSP) [rtos_boot]. Linux-сторона: `Lineo Warp!! module loaded` [kmsg: 0.325439, messages]. В BSP 4.4.15 есть `CONFIG_PM_WARP` suspend/resume-хуки (dwc3-sn.c; см. заметку владельца). Итог: механизм быстрого старта существует и двухуровневый (RTOS-гибернация + Linux-Warp). Конкретика «RAM в self-refresh» локальным текстом не подтверждена — **[гипотеза]**, проверка: rpmsg/warp-исходники BSP, rtos_boot-дампы, `memmap working`.
2. **AMP с крошечным Linux**: Linux на 1 ядре, 82 МБ lowmem из 2 ГБ, rootfs обслуживает RTOS (nandblk/ipcublk). У нас Linux многозадачный на обоих ядрах — этот приём нам не нужен, но объясняет, почему у них CPU остаётся на дисплей-конверсию.
3. **RGB→YUV не на CPU**: у GoPro R2Y_INT/CNR_OTF/LTM — RTOS-таски (аппаратный ISP-конвейер). Наша боль «BGRA→YYUV на CPU» у них решена железом ISP + отдельными тасками. Переносимый аналог для нас — GEVG/дисплей-блок или NEON-нет (у нас нет NEON) → только аппаратный блок или DMA-оптимизация [оценка].
4. **CPUFreq/AVS**: CONFIG_CPU_FREQ=y, default **ondemand** (HERO7 config), CPUFREQ_DT=y (karine_vbd); AVS-значение в бут-логе (0x0F/0x0E) — адаптивное напряжение SoC при старте [h6vsh7compare]. У нас cpufreq на 6.1 доступен [оценка].
5. **Тайминг ядра**: HZ_100 + PREEMPT + THUMB2 (HERO7 config; milbeaut_m10v_defconfig). SLAB вместо SLUB. romfs/MTD rootfs GP1; squashfs-LZ4 rootfs GP2 [partitions.csv].
6. **init=finit**: быстрый init-демон вместо sysvinit [cmdline:1]. У нас Xvfb-десктоп стартует медленно — finit или аналог сократит бут [оценка].
7. **Межпроцессный буфер без копий**: ipcublk (block-over-IPCU), ipcu555_framed_source (кадры RTOS→Linux через IPCU с ready/ack, SENDID 6 / ACKID 7 [ipcu_stream.h:6-7]) — паттерн «кадр живёт в разделяемой физической памяти, Linux получает указатель». Прямо наш случай «кадр в зарезервированном буфере дисплея» [оценка].
8. **Кодеки как RTOS-сервис**: MOV_H265_TIMELAPSE, MOV_H264_0/1_*, LOW_LATENCY_EN/LOW_LATENCY_LINE, SLICE_INTERRUPT_EN, AUTO_FRAMING — параметры конвейера, которые Linux просто выставляет RTOS через IPCU-регистры [ipcu_stream.h:9-90]. Аналог: наш H.264-блок 0x24070000, когда драйвер будет готов, лучше оборачивать в похожий «сервер-сервис» [гипотеза/оценка].
9. **Безопасность бута**: stubby (SD-bootloader mb8ac0300/mb86s7x, <36 КБ, DTB+initramfs, RSA/SHA256, vfat/ext2/romfs, папка SD-GP1) — даёт загрузку GP1 с SD [stubby-1.60.1/README]. У нас SAPP-загрузка уже есть; stubby полезен как независимый путь загрузки Linux на SC2000A [оценка].
10. **Root по HTTP-команде (GP2)**: `GET /gp/gpCamera?cmd=SC&p=%02` выполняет `scheduled_capture.sh` с SD от root (HERO8..13/MAX2, проверено на HERO11) [ADCDS_gopro-root/README.md] — паттерн «карточный payload» уже знаком нам по заметке Hasselblad; к Linux Z50 применим как способ доставки скриптов [оценка].

---

## 5. Таблица переносимости на наш Linux (Nikon Z50, M-10V, 6.1)

| Приём/драйвер у них | Файл (доказательство) | Что даёт | Применимость: тот же SoC? адреса? лицензия? |
|---|---|---|---|
| xDMAC/HDMAC DMA | hypoxic_GP2-linux-4.19.124/drivers/dma/milbeaut-xdmac.c, milbeaut_hdmac.c | Готовый DMA-драйвер для M10V-семейства | **Да, тот же SoC-класс** (GP1=SC2000A=наш). Базы: xdmac 0x0c84/0x0c85 (GP2), у m10v — свои в dtsi; сверить с нашими. GPL — ок. Прямой кандидат для оживления нашего DMA-контроллера |
| IPCU mailbox + ipcublk | drivers/block/ipcu.c; dtsi `socionext,ipcu-device`; uapi ipcu_userland.h (BSP 4.4) | Канал A7↔CM0/RTOS и блочное устройство поверх него | Да (у нас CM0-супервизор тоже есть). Если RTOS Z50 жив — это способ делить eMMC/кадры. Шаблон для обмена с нашим Go-приложением [оценка] |
| EXSTOP/RAM_PD/CLKSTOP «оживление» периферии | BSP 4.4.15: reset-exstop.c, dwc3-sn.c, pm_domains.c (см. заметку владельца) | 3-ступенчатый чек-лист включения любого блока (клок 2=run → RAM_PD-бит → glue) | Да: у нас те же механизмы со смещёнными базами (0x0428xxxx). Пригодится и для GEVG 0x20180000: перед первым доступом снять RAM_PD-бит и включить клок региона [гипотеза — проверить, есть ли RAM_PD-бит GEVG] |
| dwc3-milbeaut glue + PHY | dwc3-milbeaut.c (4.19), dwc3-sn.c (4.4) | Наш «код 43»: последовательность CKCTL→RFC_CTL→RCTL, JT_ADJ over-current, RAM_PD bit7 | Да, DWC3 v2.90a тот же. Уже отражено в плане usb43-fix |
| clk-karine / ccu | drivers/clk/clk-milbeaut-karine.c; dtsi ccu 0x0d152000 (HERO10 map) | Карта клок-регистров семейства | Частично: у Z50 своя база CCU; паттерн «2=run» общий |
| smp-sram | dtsi `socionext,milbeaut-smp-sram`; SMP-SRAM 0xf100 | Тритрампа запуска вторичных ядер | У нас 2 ядра A7 оба Linux — не нужно, но полезно для понимания MCPM [оценка] |
| milbeaut-usio-uart / spi / i2c / sdhci | dtsi m10v/m20v/karine | Референсы вендорных драйверов тех же IP-блоков | Да — у нас usio-консоль уже есть в 6.1; остальное — сверка при портировании |
| finit | cmdline HERO7 | Быстрый init | Применимо концептуально (шаблон) |
| squashfs-LZ4 rootfs | partitions.csv (GP2) | Сжатая RO-rootfs: меньше чтения SD | Применимо к нашему rootfs на SD [оценка] |
| HZ_100+PREEMPT+THUMB2+SLAB | config HERO7, milbeaut_m10v_defconfig | Профиль ядра low-power ARMv7 | Применимо к нашему 6.1 |
| Warp (быстрый старт) | kmsg «Lineo Warp!!», CONFIG_PM_WARP (BSP) | Resume из гибернации | Требует их RTOS/загрузчик; нам — только как источник идей (suspend-to-RAM с самоподъёмом) [гипотеза] |
| IO_DISP.LCH/DCORE/GRCH | «t c disp.txt» HERO11 | Регистровая модель дисплей-блока RTOS | НЕ прямо (адреса GP2 RTOS-мира), но объясняет слои (GRCH0/1 = наши RGBA/video-слои) [оценка] |
| GEVG Linux-драйвер | — отсутствует | — | Неприменимо: у GoPro его нет; искать шаблон в RTOS/mainline репо |

Что неприменимо целиком: их медиа-архитектура (нет RTOS-бинарей), Qualcomm/Ambarella-модели, MFI/MCU-часть, RTOS-подпись/OTP.

---

## 6. Список проверенного (чтобы «нигде нет» читалось корректно)

### 6.1 Репозитории и папки (что именно смотрено)

- `hypoxic_GP2-linux-4.19.124`: Makefile (4.19.124); ls arch/arm/configs + arch/arm64/configs (milbeaut_m10v_defconfig, milbeaut_m10v_vbd_defconfig, milbeaut_karine_vbd_defconfig, _gpdev_, _gprel_, milbeaut_m20v_defconfig); ls arch/arm/boot/dts (milbeaut-m10v-*); git ls-files drivers (clk karine, dma, ipcu, bus/noc, timer); git ls-files по шаблонам gevg|g2d|ovif|deve|vcodec|xm6|m20v|karine|loris|deint|ipcu|warp; grep compatible milbeaut-m10v.dtsi, milbeaut-m20v.dtsi, milbeaut-karine.dtsi; diff karine_vbd vs gpdev defconfig. **Полнотекстовый git grep завершился уже после записи черновика — результаты учтены в финале**: `gevg` → 0 совпадений по drivers/include/arch; `m20v` → только Documentation-биндинги (clock/hdmac/i2c/timer64/misctop/sdhci/noc/pci/pinctrl/reset/dwc3-milbeaut), `Documentation/driver-api/clk-m10v.rst` и DTS (Makefile, karine.dtsi, m20v-ref.dts); ls-files karine дополнительно нашёл `drivers/snidsp/sni_dsp_drv_karine.{c,h}` + `sni_dsp_reg_karine.h`, `drivers/pinctrl/pinctrl-milbeaut-karine.c`, `drivers/reset/reset-milbeaut-karine.c`, `include/dt-bindings/{clock,reset}/milbeaut,karine-*.h`. fbdev/media socionext — пусто, staging/gpu — только upstream exynos g2d.
- `hypoxic_gopro-HERO7`: [README.md](../../../../../README.md); cmdline; notes; memmap working; h6vsh7compare; config (grep ключевых CONFIG); dmesg (строки 1-100); rtos_tasks (1-80); grep -ai warp|hibernat|self-refresh|standby по rtos_boot/messages/kmsg/firmware_update.txt; список файлов и device-tree/ (h6, h7 — не открыты).
- `GoPro-Research`: [README.md](../../../../../README.md) (весь); листинги HERO6/HERO10/HERO11; HERO10/dts/Kongs MP.dts (compatible-обход, halname-обход; заголовок); HERO10/lsmod.txt; HERO10/memorymap.txt (1-90); HERO10/rtos_cheatsheat.txt (1-100); HERO11 «t c disp.txt» (первые 20 строк). НЕ открыты: HERO10/linux_config.txt (grep не дал — вероятно, другой формат), dev.txt, fdisk.txt, mount.txt, ps.txt, «rtos socionext FJ commands...», dmesg HERO11, ida/, HERO6/emmc_partition, папки HERO8/HERO9/Max/tools.
- `killsmm_m10v_multimedia_server`: README (1 строка, кит.); ls include/src; include/ipcu_stream.h (1-90).
- `killsmm_m10v_qt_host_controller`: только листинг (файлы .pro/.cpp) — HTTP-контроллер, деталей не требовалось.
- `zhaoo_m10v`: только листинг; по заметке владельца — веб-верстак прошивок GR III (не ядро).
- `stubby-1.60.1`: README (первые 30 строк); листинг (SD/, SD-GP1/, SD-ES3/, RS_MILBCM0.bin, src/, configs/).
- `hypoxic_m16c-interface`: README (первые 25 строк); ls host/ adapter/. ВАЖНО: это программатор **Renesas M16C** (суб-MCU, timing-атака на PIN бутлоадера), НЕ Milbeaut — к Linux-теме отношения не имеет, включён по имени.
- `gopro_OpenGoPro`: README (первые 12 строк) — это BLE/USB/HTTP API-спеки, без прошивочных исходников.
- `KonradIT_gopro-firmware-archive`: README — архив ссылок на официальные прошивки (данные-файлы; в этом задании не разбирались).
- `23202_goprofw`: README (полный), ls docs/tools/data, grep по docs, docs/05-boot-chain.md (весь), data/partitions.csv (весь). НЕ открыты: 01/02/03/04/06/07-документы (rootfs-детали, 8k60-цепочка, attack-surface).
- `ADCDS_gopro-root`: README (первые 12 строк) — root через HTTP `cmd=SC`; docs/payloads не открывались.
- Дополнительно по заметке владельца (проверено в предыдущем раунде, файлы локально): m10v_mono/linux-bsp/linux-4.4.15 (SC2000 BSP: dwc3-sn.c, reset-exstop.c, pm_domains.c, clk-m8m.c, ipcu, disp8m-fb и пр.), GoPro-Research/HERO10/dmesg.txt.

### 6.2 Шаблоны поиска, по которым «нашлось/не нашлось»

- Имена файлов: `gevg|g2d|ovif|deve|vcodec|xm6|m20v|karine|loris|deint|ipcu|warp` в GP2-дереве (git ls-files); `gevg|m20v` (git grep, фоном); `socionext|milbeaut|m10v` в drivers/video, drivers/gpu/drm, drivers/media, drivers/staging.
- DTS-узлы: grep `compatible = ` по milbeaut-m10v.dtsi / milbeaut-m20v.dtsi / milbeaut-karine.dtsi / «Kongs MP.dts».
- Логи: grep `warp|hibernat|self.?refresh|standby|quick.?start` (rtos_boot, messages, kmsg, firmware_update.txt HERO7); grep `gevg|g2d|vcodec|h264|deve|ovi|disp|viif|isp|codec|dsp|xm6|ipcu|fb` (HERO11 linux_iomem.txt — совпадений 0; формат файла остался неясен).
- Конфиги: grep `CONFIG_(SMP|NR_CPUS|PREEMPT|HZ_|THUMB2|NEON|VFP|CPU_FREQ|FB|DRM|...)` по config HERO7 и linux_config.txt HERO10.

### 6.3 Что осталось непроверенным (честно)

1. Текстовый grep «gevg» ограничен путями drivers/include/arch; за их пределами (fs, net, sound, tools, samples) строки gevg формально не проверены (имя-файловый поиск по всему дереву — 0). «gevg нигде в содержимом ядра» не утверждается, утверждается «нет драйвера/узла/упоминания в коде драйверов, include и arch».
2. Идентификация RTOS GoPro как T-Kernel: в логах имя RTOS не встретилось (есть «loris»-фреймворк в RTOS-DTS, таски rtos_tasks). Локальные T-Kernel-репо (tkernel, tron-forum_*, m10v_ca7_rtos) в этом задании не сверялись — отмечено как отдельная задача.
3. fdt/ и device-tree/ HERO7 (h6/h7) — распечатки FDT GP1, могут содержать адреса блоков GP1 (в т.ч. нашего класса 0x20180000) — не открыты.
4. HERO10 linux_config.txt (формат неясен), dev.txt, fdisk.txt, mount.txt; HERO8/9/Max-папки; tools/GP2.
5. 23202_goprofw docs 01-04, 06, 07 (детали rootfs, 8k60, attack-surface, todo).
6. Механизм Warp/self-refresh — точные исходники не найдены (кандидаты: BSP 4.4 kernel/power, rpmsg; rtos_boot-дампы).
7.karine_vbd_gprel_defconfig и -ble-linux DTS-варианты — не сравнивались.
8. Приоритет-2 репо открыты только на уровне README (см. 6.1).

---

## 7. Ответы на контрольные вопросы задания (сводка)

1. **SoC/модели/ядра**: GP1=SC2000A (HERO6-9/Max) [dmesg:7]; GP2=sc2006/m20v, 4×A53 ARM64 [milbeaut-m20v.dtsi]; GP3=milbeaut-tpk-evb [partitions.csv]. Ядра Linux: 4.4.15 (GP1) и 4.19.124 (GP2). GP1 = наш класс чипа (M-10V/SC2000A).
2. **Организация**: 1 CPU под Linux из 4; rootfs через RTOS (nandblk/ipcublk); init=finit; squashfs-LZ4 (GP2)/romfs-MTD (GP1); модули почти нет (только dwc3_milbeaut); AMP-обмен через IPCU; media — в RTOS (см. §2).
3. **Ускорение**: в Linux-деревьях — только DMA/IPCU/клоки/USB/SD; дисплея, DRM, GEVG, кодеков в Linux НЕТ; они в RTOS (§3). Адреса ускорителей GoPro (xm6 0x1D000000, IO_DISP RTOS) лежат в RTOS-мире и не совпадают с нашими задачами напрямую, кроме DMA/IPCU.
4. **Ухищрения**: quick-start/syshiber/wifihiber + Lineo Warp; AVS; ondemand; HZ_100+PREEMPT+THUMB2; finit; слои дисплея GRCH0/1; IPCU-буферы без копий; rootfs-LZ4 (§4).
5. **Переносимость**: прямо — DMA-драйверы, IPCU, EXSTOP/RAM_PD-чек-лист (в т.ч. для оживления GEVG), dwc3-glue; шаблоном — finit, squashfs-LZ4, cpufreq, IPCU-кадры; неприменимо — их RTOS-медиа-архитектура и Warp как код (§5).
6. **Проверенное** — §6.

*Отчёт подготовлен агентом X1 (повторный запуск) 2026-12-06; все пути локальные, сеть не использовалась; [`Z:\proshivka\mv10`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace) не изменялся.*
