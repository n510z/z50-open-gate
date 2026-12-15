# DS2: DSP в вендорских исходниках Milbeaut и подключение DSP к Linux

## Резюме
1. Linux-драйвер DSP (XM6/Ceva) существует в локальных деревьях только у GoPro GP2 (Linux 4.19.124, M20V/Karine): `drivers/snidsp/`, 13 файлов, CONFIG_SNI_DSP; ядро DSP — **Ceva XM6** (`cevaxm6_gpout`), рядом CNN-ускоритель [S: uapi/dsp_userland.h:126-134].
2. Архитектура GoPro: `/dev/xm6_peri` (ioctl: клоки SRAM, сбросы ядра/периферии, NMI/VINT, AXI QOS, аллокации, DMA-загрузка TCM) + `/dev/dsp_ipcu0..3` (mailbox IPCU, 9-словные сообщения, ack/recv IRQ) [S].
3. Claim (a) подтверждается для всех проверенных деревьев (BSP 4.4.15, RTOS, mainline-фрагменты, Ricoh GR III). Claim (b) **ложен**: в RTOS SC2000 (`m10v_ca7_rtos`) есть полное управление DSP — клоки DSPCK/DSPAX (CLKSTOP1), выбор 400/266/200/100 МГц (CLKSEL8.DSPCLK), сброс (CRRRS.DSPSR) [S: top.c:46-60,1693-1707,2055-2077].
4. Адреса для SC2000 взяты из `MILB_Header/include/Top/_chiptop.h`: CLKSEL8@0x1D02101C, CLKSTOP1@0x1D021054, CRRRS@0x1D021090; блок TOP в sc2000.dtsi описан как `socionext,mlb01-clk-regs` @0x1d021000/0x4000 [S].
5. `sc2000.dtsi` найден (m10v_mono/linux-bsp, 1127 строк): узлов dsp/xm6/tl4/cnn НЕТ; есть IPCU для RTOS (`socionext,ipcu-device` @0x1c251000/0x1c252000) [S].
6. Для Z50 не хватает: базового адреса XM6-блока, TCM-окон, назначения IRQ DSP_0/1/2 (SPI 195-197), IPCU-адреса DSP, прошивки XM6 и toolchain Ceva; расхождение баз TOP (0x0428xxxx у Z50 по h264-драйверу vs 0x1D021000 у SC2000 EVB) требует сверки [Г].
7. TL4 в RTOS-заголовках — регистры FPT-блока image-обработки (`FPTFQCTL4` @0x288D_xxxx), связи с DSP не показано [S].

## 1. Драйвер `drivers/snidsp/` в дереве GoPro (все 13 файлов прочитаны полностью)

### 1.1 Kconfig/Makefile/сборка
- `Kconfig:1-4`: `menuconfig SNI_DSP` bool "SNI DSP Hardware Support", help "XM6/CNN Peripheral driver."
- `Makefile:3-8`: всегда `sni_dsp_ipcu_drv.o + sni_dsp_ipcu_parts.o + sni_dsp_ipcu_comm.o`; платформа: `CONFIG_ARCH_MILBEAUT_KARINE=y` → `sni_dsp_drv_karine.o`, иначе `sni_dsp_drv_m20v.o`.
- Включено: `CONFIG_SNI_DSP=y` в `milbeaut_karine_vbd_defconfig:402`, `milbeaut_karine_vbd_gpdev_defconfig:265`, `milbeaut_karine_vbd_gprel_defconfig:265`, `milbeaut_m20v_defconfig:421`; `CONFIG_ARCH_MILBEAUT_KARINE` определён в `arch/arm64/Kconfig.platforms:129` [S].
- Зависимости: dmaengine-канал по DT-имени `"your_xdmac"` (`dma_request_chan`, karine.c:559; в m20v только при is-xm6==1, ошибка → -ENODEV, m20v.c:1084-1091) — нужен XDMAC (`dmas = <&arm_xdmac1 0>`); IPCU-часть самодостаточна (маппит mailbox-блок сама, без drivers/mailbox). Заголовки: `<linux/dsp_userland.h>` (uapi), `<linux/sni_dsp_ipcu_userland.h>` (uapi), `<linux/sni_dsp_ipcu_parts.h>`, `<linux/shared_mem.h>`, `<trace/events/dsp_ipcu.h>` — все в дереве [S].

### 1.2 karine vs m20v: устройство и ioctl
Обе части — platform-driver compatible `"socionext,dsp-peri-device"`, driver.name `"sni-dsp-peri-driver"`, misc-устройство `/dev/xm6_peri` [S: karine.c:550,581-595; m20v.c:1071-1123]. Все ioctl (magic 0x77, NR 1..31; CNN magic 0x78, NR 61..69; параметр `T_DSP_PARAM{core,val}` — uapi/dsp_userland.h:47-95,155-158):

**Karine (1 ядро XM6)** [S: karine.c:26-487]:
- SRAM-питание: `AUTOCTL_SRAM`→DSPCTRL0.ACSL, `SLP_SRAM`→.SLP, `SD_SRAM`→.SD (авто/сон/выключение SRAM) [69-89];
- `DIV_CTL`→DSPCTRL1.DIV — делитель (uapi:106-107: 0=1/2, 1=1/1);
- сбросы: `RESET_CORE`→DSPCTRLSR1.CORESR, `GET_CORERST`, `RESET_PERI`→DSPCTRLSR0.SR [98-120];
- `CTL_MCI`→DSPCTRL2.MCI — только при ядре в сбросе [122-137]; `CTL_EXTWAIT`→DSPCTRL3.EXTW;
- прерывания в DSP: `REQ_NMI`→INTCTRL0.NMI, `REQ_VINT`→.VINT (повтор — EFAULT), `GET_INTSTAT`, `VINT_ADDR` — вектор VINT [146-204];
- питание (PSU): `SW_LPMODE`→PSUCTRL0.LPREQ (light sleep), `CTL_RECOV`→.RECOV при PSUMON0.CORIDLE==1, `GET_PSUMON` (LPACK/LPACT/DSPIDLE/CORIDLE), `GET_DSPMON` (GVI/JTST/DEBUG/COREWAIT/MMIINT) [206-282];
- AXI: `SW_AXICTL`→AXISEL.AXISEL, `CTL_AXI`→EDP/EPP R/W {CACHE,PROT,QOS} [284-324];
- память: `MEM_ALLOC/FREE` — dma_alloc_coherent (маска 64-bit, GFP_DMA) [327-372]; `IO_REMAP` — ioremap произвольного физадреса пользователю (!), `IO_UNMAP` — пустой [374-400]; `COPY_U2K/K2U` — copy_*_user с произвольным "kernel"-адресом (отладочная дверь) [403-435];
- **загрузка кода**: `COPY_K2TCM` — dmaengine memcpy (device_prep_dma_memcpy) на физадрес назначения, callback ставит флаг, busy-wait `while(dma_flag==0){}` [437-477]; закомментированные `D_XM6_DTCM_ADDR`, `src 0xAC908000`, `size 0x80000` [455-460].
Качество кода отладочное (busy-wait, глобальный `g_io_dsp_mem`), но функционально полный цикл: питание → сброс → загрузка TCM → старт.

**M20V (2 ядра XM6 + CNN)** [S: m20v.c:27-957]: DT-свойство `is-xm6` (0/1, m20v.c:1006-1012).
- `is-xm6=1` → `xm6_peri`: всё то же, но удвоенное по `core` (поля *0/*1: DSPCTRL0.ACSLPD0/1, CTRLPSVMD0/1, SLPD0/1, SDD0/1; DSPCTRLSR0.SRD0/1; DSPCTRL3.MCI0/1; DSPCTRL4.EXTW0/1; INTCTRL.NMI0/1,VINT0/1; VINT_ADDR0/1; PSUCTRL0.LPREQ0/1,RECOV0/1; PSUMON0/1; DSP0/1_GPIN/GPOUT; DSPMON0/1/2; AXISEL_DSP0/1; EDP0/1-, EPP0/1-AXI*CTL) + новые ioctl: `SW_SRAMCTL` (retention CTRLPSVMD), `TDSEL` (привязка 8 таймеров DSP к ядру), `SET_GPIN`/`GET_GPOUT` (32-бит GPIO DSP), `CTL_GPOUT` (мультиплексор DEBUG_OUT) [81-629];
- `is-xm6=0` → `cnn_peri` (это не DSP, а CNN-ускоритель): `RESET_CORE`→DSPCTRLSR0.SRCNN, `SLP_SRAM`/`SD_SRAM` — последовательное включение/выключение 3 банков CNN SRAM (биты 0x100/0x200/0x400 и 0x1/0x2/0x4 во 2-й reg-области), `RESET_PERI`, `SW_AXICTL`→AXISEL_CNN, `CTL_AXI`→CNNAXIR/WCTL, `REQ_LP`→CNN_CTRL0.CSYSREQ, `GET_STATUS`→CNN_CTRL1.{CSYSACK,CACTIVE,DEBUG_OUT} [633-793]; DMA-канал CNN не нужен [1084-1091];
- probe: 2-я/3-я reg-области для is-xm6==1 маппятся только в закомментированном коде как `g_io_xm6_dtcm`/`g_io_xm6_ptcm` [1027-1053].

### 1.3 Регистровая карта (DSP-блок "JMLDSPM20VH")
- Karine, `struct io_sni_dsp` — база **0x1D00_0000**, размер 0xCC: DSPCTRL0@0x000 (биты 0=ACSL,4=SLP,8=SD), DSPCTRL1@0x004 (DIV), DSPCTRLSR1@0x008 (CORESR), DSPCTRLSR0@0x020 (SR), DSPCTRL2@0x024 (MCI), DSPCTRL3@0x028 (EXTW), INTCTRL0@0x02C (NMI,VINT), COMPSEL@0x030, VINT_ADDR@0x040, PSUCTRL0@0x050 (LPREQ,RECOV), PSUMON0@0x054, DSPMON0@0x060, AXISEL@0x080, EDP/EPP AXI-CTL@0x084..0x093, NPE AXI-CTL@0x09C..0x0A4 [S: sni_dsp_reg_karine.h:254-281].
- M20V: DSPCTRL0@0x000, DSPCTRL2@0x008, DSPCTRLSR0@0x00C, DSPCTRLSR1@0x020, TDSEL@0x024, DSPCTRL3@0x028, DSPCTRL4@0x02C, INTCTRL@0x030, VINT_ADDR0/1@0x040/044, PSUCTRL0@0x050, PSUMON0/1@0x054/058, DSP0/1_GPIN@0x060/064, DSP0/1_GPOUT@0x068/06C, DSPMON0/1/2@0x070-07B, AXISEL@0x080, AXI-CTL@0x084-0AB, CNN_CTRL0/1@0x0C0/0C4, DSP_GPOUT_CTRL@0x0C8 [S: sni_dsp_reg_m20v.h:430-474].
- AXI-порты DSP: EDP (data) и EPP (peripheral), R/W, 4 бита cache + 3 prot + 4 QOS; у m20v ещё CNN R/W и NPE (karine) [S: reg_karine.h:160-231; reg_m20v.h:277-395].

### 1.4 IPCU-часть (sni_dsp_ipcu_*) — транспорт Linux↔DSP
- platform-driver compatible `"socionext,dsp-ipcu-device"`, misc-устройства `/dev/dsp_ipcu0..7` [S: ipcu_drv.c:356-369,388-402]. DT: `dst-mb` (0..7), `src-int-ch` (default dst-mb+8), `dst-int-ch` (default dst-mb), `direction = "send"/"recv"`, 1 IRQ (recv-IRQ или ack-IRQ по direction), reg маппится только у mb==0 (общий блок IPCU), DMA-маска 40 бит [259-369].
- ioctl (magic 0x79, uapi/sni_dsp_ipcu_userland.h:71-79): `OPENCH` (mb_init: request_irq; openmb), `CLOSECH` (free_irq), `SENDMSG` — copy_from_user в статический буфер (IPCU_MAX_LEN=2048 Б), при флаге `FLAG_SEND_NOTIFY=0x80000000` — аппаратная отправка; `RECVMSG` — сон на wait-queue с таймаутом мс (0x7fffffff = без ожидания), пользователю отдаётся IPCU_MAX_DATA*4=36 байт; `RECV_FLASH` — разбудить получателей ("flush"); `ACKSEND` — аппаратный ack [ipcu_drv.c:72-219; ipcu_parts.c:52-158,305-464].
- **Протокол**: большие данные — в общей памяти Linux↔(RTOS/DSP), struct `sni_dsp_ipcu_mb_config` {mb_id, direction, stat_tx/rx, data_size, data_depth=256, offset2dat, rd_idx, wr_idx}, память uncached [parts.h:46-64]; сам mailbox переносит 9 слов `data[9]` (по смыслу — заголовок: команда/указатель/размер; точный формат в userspace, не в ядре) [comm.c:107-108; comm.h:23].
- Регистры IPCU: isr[16], mbadr[16], mailbox[8]{source, mode, send, dest_set/clr/stat, mask_set/clr/stat, ack_set/clr/stat/src, data[9], resv}, mbstat [comm.h:33-62]. Отправка: mbstat-бит свободен → source=BIT(src) → dest_set=BIT(dst) → mode=MANUAL2 → 9 слов → send=1 → wait_for_completion; приём по IRQ: data[9] → dest_clr → wake_up; ack: dest_clr + ack_set [comm.c:54-189]. Режимы: MANUAL1/2, AUTOACK1/2, AUTOCLR (0..4) [comm.c:31-35]. Tracepoints `dsp_ipcu_*` [trace/events/dsp_ipcu.h].

## 2. Device tree (arch/arm64/boot/dts/socionext/)
`milbeaut-karine.dtsi:764-797` (цитата):
```dts
dsp_32bus {
    compatible = "simple-bus";
    ranges = <0x0 0x0 0x0 0xfffffffe>;
    xm6: xm6_peri {
        compatible = "socionext,dsp-peri-device";
        reg = <0x1d000000 0xcc>, <0x1c000000 0x80000>, <0x1c200000 0x10000>;
        dmas = <&arm_xdmac1 0>;
        dma-names = "your_xdmac";
    };
    dsp_ipcu_0 { compatible = "socionext,dsp-ipcu-device";
        reg = <0x1d002000 0x904>; interrupts = <0 92 4>;
        dst-mb = <0>; src-int-ch = <0>; dst-int-ch = <4>; direction = "send"; };
    dsp_ipcu_1 { compatible = "socionext,dsp-ipcu-device";
        interrupts = <0 93 4>;
        dst-mb = <1>; src-int-ch = <4>; dst-int-ch = <1>; direction = "recv"; };
};
```
Окна: 0x1c000000 (512 КБ, DTCM) и 0x1c200000 (64 КБ, PTCM) — по закомментированному коду probe m20v [S: m20v.c:1027-1053].
`milbeaut-m20v.dtsi:903-965`: та же шина; `xm6_peri` `is-xm6=<1>` (та же reg; **закомментированы** clocks `M20V_DSPCLK0_ID, M20V_DSPCLK1_ID, M20V_DSPTIMCLK_ID, M20V_HCLK_DSP_ID`, clock-names "dspclk0","dspclk1","dsptimclk","hclk_dsp") [910-918]; `cnn_peri` `is-xm6=<0>` reg=<0x1d000000 0xcc>,<0x1d04042c 0x4> (clocks M20V_CNNCLK_ID, M20V_ACLK_CNN_ID, M20V_HCLK_DSP_ID закомментированы) [920-926]; 4 узла `dsp_ipcu_0..3` (IRQ SPI 91-94, mb0 send ch0→4 @0x1d001000, mb1 recv ch4→1, mb2 send ch2→5, mb3 recv ch5→3) [928-964].
`milbeaut-karine-vbd.dts:367-377` — плата ставит `status="okay"` узлам xm6/dsp_ipcu_0/1 (и отключает arm_xdmac0/1). Резерваций памяти под DSP в DTS нет; shared memory Linux↔RTOS задаётся заголовком `karine-rtos.h` (SHMEM_TOP_ADDR_VBD=0x40080000; зоны IPCU_BUFFER, TS_READ/WRITE_POINTER, MOVIE_RECORD0_DFS, TERMINAL_IO) [S: karine-rtos.h:2-31].
Сравнение с Z50: в таблице прошивки Z50 есть DSP_0/1/2 (SPI 195-197) и TL4_0/1 (дано координатором); в GoPro mailbox-IRQ — SPI 91-94 [S]. Прямого соответствия нет; [Г] DSP_0/1/2 на Z50 — вероятно, IPCU/NMI-линии DSP, требует реверса.

## 3. Наше поколение (M10V / SC2000)

### 3.1 RTOS SDK (m10v_ca7_rtos; m10v_mono/ca7_rtos — та же структура) — DSP ЕСТЬ
- `fj/system/src/top.c`: `top_get_clock_regi()` — `FJ_TOP_CLOCK_NAME_DSPCK` и `DSPAX` управляются через регистр **CLKSTOP1** (биты `D_DD_TOP_DSPCK_BIT`, `D_DD_TOP_DSPAX_BIT`) [S: top.c:46-60]; `fj_top_set_clock_select_dsp()` — только 400/266/200/100 МГц, пишется поле **DSPCLK в CLKSEL8** (`Dd_Top_Set_CLKSEL8_DSPCLK`) [1693-1707]; сброс DSP: `fj_top_assert/negate_reset_dsp`, `fj_top_get_reset_state_dsp` через `Dd_Top_*_CRRRS_DSPSR` [2055-2077]. Прототипы — `fj/system/include/top.h:117,135-137`.
- Битовые поля и адреса — `MILB_API/MILB_Header/include/Top/_chiptop.h`:
  - **CLKSEL8 @ 0x1D02_101C**: `DSPCLK:3` (биты 2:0), далее SPICLK/AUCLK/APCLK... [S: _chiptop.h:154-172];
  - **CLKSTOP1 @ 0x1D02_1054**: `DSPCK:2` (биты 1:0), `DSPAX:2` (биты 3:2), далее SENCK/SENAX/... (2 бита на домен) [403-424];
  - **CRRRS @ 0x1D02_1090** (union io_chiprst_crrrs): биты RIBSR/HEIPPASYNCSR/HEIPPSYNCSR/HEVDFSR + (ES-зависимо HEPXFSR или HEVENCSR) + **`DSPSR:1`** (≈бит 5), затем `CPU0_SR..CPU3_SR` (биты 8-11) [762-794];
  - ложное совпадение `EMDSPDE` — поле PUDCNT (pull-up/down eMMC), к DSP отношения не имеет [1915-1925].
- DSP-домен подчинён generic-механизму `fj_top_start_clock/stop_clock` (reg+bit) [top.c:46-60,68].
- `MILB_Header/Project/Dsp/` существует, но содержит только пустой Makefile (слот сборки DSP-проекта, CSRC/ASRC пустые) [S: Project/Dsp/Makefile] — т.е. вендор собирал DSP-прошивку отдельным проектом, в SDK его нет.
- MILB_Header обоих RTOS-деревьев: grep -rilE 'xm6|ceva' — 0; файлов *dsp*/tl4/xm6/ceva по имени — 0 [S: поиск 2026-12-06]. "TL4" в RTOS-заголовках — регистры FPT-блока image-конвейера (FPTFQCTL4@0x288D_0020, FPTFTCTL4@0x288D_0050 в `_jdsfpt.h`) [S] — к DSP не относятся.

### 3.2 BSP Linux 4.4.15 (m10v_mono/linux-bsp, SC2000)
- drivers урезанного состава: block, clk, clocksource, dma, i2c, input, mailbox, mmc, net, pci, pinctrl, reset, **sniipcu**, spi, tty, uio, usb, video [S: ls]. DSP-драйвера нет: find по `*dsp*|*ipcu*|*xm6*|*ceva*` в drivers+include дал только IPCU-набор: `drivers/block/ipcu.c`, `drivers/mailbox/{f_ipcu.c,ipcu_client.c,snrtos_ipcu.c}`, `drivers/sniipcu/{sni_ipcu_comm.c,.h,sni_ipcu_drv.c,.h,sni_ipcu_parts.c}`, `drivers/video/fbdev/mlb_ipcu_fb.c`, `include/soc/mlb/ipcu.h`, `include/uapi/linux/{ipcu_userland.h,sni_ipcu_parts.h}` (+ложное musb_dsps.c) [S]. `drivers/sniipcu/` — тот же файловый набор, что GoPro `sni_dsp_ipcu_*`, но без dsp-префикса (транспорт Linux↔RTOS; пофайловый дифф не делал — не проверено).
- **sc2000.dtsi найден**: `m10v_mono/linux-bsp/linux-4.4.15/arch/arm/boot/dts/sc2000.dtsi` (1127 строк; платы mlb01-evb-*.dts включают его). Узлов dsp/xm6/tl4/ceva/cnn — 0 [S: grep -niE 'xm6|tl4|ceva|cnn|[^a-z]dsp[^a-z]' — пусто]. Есть:
  - клок-дерево = наш TOP-блок: `mlb01-clk-tree@ { compatible = "socionext,mlb01-clk-regs"; reg = <0x1d021000 0x4000>; }` [S: sc2000.dtsi:45-47] — тот самый блок 0x1D021000 из _chiptop.h;
  - IPCU для RTOS: `snrtos_ipcu00 { compatible = "socionext,ipcu-device"; reg = <0x1c251000 0x1000>, <0x4fe90000 0x32>; }` и `snrtos_ipcu10 @0x1c252000, <0x4fe90020 0x32>` [S: sc2000.dtsi:716-724].

### 3.3 Прочие деревья (negative results с точными поисками)
- `linux-mainline-milbeaut` — не дерево, а набор фрагментов mainline M10V-порта: `milbeaut-m10v.dtsi`, `milbeaut-m10v-evb.dts`, `clk-milbeaut.c`, `milbeaut-xdmac.c`, `platsmp.c` и др. в корне; grep -niE 'xm6|tl4|[^a-z]dsp[^a-z]' по обоим dts — 0 совпадений [S].
- `ricoh-imaging_oss/GRIII_221/linux-kernel-1.21.2` — ядро Ricoh GR III: из sni-набора есть только `drivers/sniipcu`; `drivers/snidsp` отсутствует; grep 'dsp-peri|dsp-ipcu|xm6' по arch — 0 [S].
- `zhaoo_m10v` — node.js-проект, не kernel; `m10v_mono/app` — приложения (HDMI UI, multimedia server) [S: ls].
- Полный ls [`Z:\proshivka\mv10\sources`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md) (≈200 репо) сделан; других kernel-деревьев Milbeaut по именам видно не было (кроме перечисленных).

## 4. Зачем DSP в GoPro (по коду)
- Kconfig: "XM6/CNN Peripheral driver"; ядро — Ceva XM6: `cevaxm6_gpout[31:0]`, JTAG/OCEM/MMI (Multicore Messaging Interface) в DSPMON [S: Kconfig:3-4; dsp_userland.h:126-187].
- CNN-узел — нейронный ускоритель рядом с 2×XM6; Linux управляет питанием CNN SRAM и его AXI QOS [S: m20v.c:633-793].
- Загрузка: Linux грузит код в TCM по DMA (COPY_K2TCM) и стартует ядро (снятие CORESR+MCI), общение — mailbox IPCU (mb0..mb3, пары send/recv) и 32-бит GPIN/GPOUT [S].
- **Сервисы DSP по коду ядра не названы** — весь прикладной протокол в userspace GoPro, которого в дереве нет. Единственная смысловая константа — `IPCU_CARD_DETECT_COMMAND (0x0001)` [S: sni_dsp_ipcu_userland.h:91]. [Г] Вероятная роль — аналитика сцены/детекция с CNN-помощью; доказательств в kernel-части нет, только косвенные имена.

## 5. Портация на Z50 (Linux 6.1)
- **Управление клоками/сбросом**: точные адреса для SC2000 уже известны из RTOS-заголовков — CLKSEL8@0x1D02101C (DSPCLK 3 бита), CLKSTOP1@0x1D021054 (DSPCK биты 1:0, DSPAX биты 3:2), CRRRS@0x1D021090 (DSPSR ≈ бит 5); семантика 2-битных полей CLKSTOP — как у остальных доменов (`fj_top_start/stop_clock`), значения битов уточнить по dd_top-функциям (не читано). [О]
- Наш h264-драйвер — прямой структурный образец: gates (0x04280078/общий CLKSTOP 0x04280080 с сериализацией), resource-lines 0x04281000, IRQ, reset с settle-колбэком [S: z50_h264_regs.h:19-24,66-76]. `z50_dsp_regs.c/platform.c` по этому образцу + узел в DT — реалистичный план. [О]
- **Расхождение баз**: у SC2000 EVB TOP=0x1D021000, у Z50 по h264-драйверу клоки живут в 0x0428xxxx. [Г] Либо у SC2000A в камере другой мап (как у karine, где XM6-блок 0x1D000000 рядом с шинами), либо 0x0428xxxx — другой контроллер (PMC). Требуется сверка с реверсом Z50; сама логика (CLKSTOP-подобные 2-битные гейты + resource-линии) совпадает по смыслу с RTOS-API.
- **Что брать из GoPro**: (1) последовательность включения DSP: SRAM ACSL/SLP/SD → сброс периферии SR → MCI при сброшенном ядре → снятие CORESR → загрузка TCM → NMI/VINT+VINT_ADDR [S: karine.c]; (2) dmaengine-загрузка или просто memcpy_toio в TCM-окно; (3) IPCU-драйвер — переносим почти как есть (misc+IRQ+9-словный mailbox; для Z50 нужен свой IPCU-адрес и IRQ); (4) DT-шаблон узлов xm6_peri/dsp_ipcuN.
- **Чего не хватает для Z50** (минимум): базовый адрес XM6-регистров (аналог 0x1D000000), окна TCM, адрес IPCU-блока DSP и его IRQ (кандидаты — DSP_0/1/2 SPI 195-197), позиция DSPCK/DSPAX/DSPSR в мапе Z50 (сверка 0x0428xxxx vs 0x1D02xxxx), прошивка XM6 (binary) и toolchain Ceva — в kernel-деревьях их нет [S: searches]; протокол сервисов поверх mailbox (в userspace GoPro).
- Оценка трудоёмкости [О]: клоки+сброс+загрузка — дни (всё по образцам); IPCU — дни (готовый код); предметная работа — реверс мапы Z50 и прошивки DSP.

## Проверка claims
- **(a) GoPro — единственное локальное дерево с Linux DSP-драйвером Milbeaut: ПОДТВЕРЖДЕНО** для проверенного множества: m10v BSP 4.4.15 (find по drivers/include *dsp*,*ipcu*,*xm6*,*ceva*), sc2000.dtsi (grep), mainline-фрагменты (grep dts), Ricoh GR III kernel (ls drivers + grep arch). Не проверены: прочие репо без kernel-деревьев и досмотр m10v_mono/ca7_rtos — см. ниже.
- **(b) Ничего DSP для M10V/SC2000 в локальных SDK/BSP: ЛОЖЕН.** В RTOS `m10v_ca7_rtos` есть полный набор управления DSP (клоки DSPCK/DSPAX + выбор частоты CLKSEL8 100-400 МГц + сброс CRRRS DSPSR) [S: top.c, _chiptop.h]; в BSP Linux драйвера/узлов действительно нет (верная часть утверждения).

## Что не проверено (честный список)
1. Семантика значений 2-битных полей CLKSTOP1 (вкл/выкл/авто) и код `Dd_Top_*` — функции в dd-слое RTOS не читались (поиск dd_top.h по сети снят по таймауту; определения найдены в `_chiptop.h`, но wrapper-значения не смотрены).
2. `m10v_mono/ca7_rtos` — второе RTOS-дерево: `top.c` по тому же пути не найден (ls пуст), структура не досмотрена; grep по его MILB_Header 'xm6|ceva' — 0.
3. Полнота find по всем ~200 репо `sources` (два запуска сняты по таймауту; sc2000.dtsi нашёлся только после прямого ls папки dts).
4. Пофайловое сравнение BSP `drivers/sniipcu/*` с GoPro `sni_dsp_ipcu_*` (имена файлов совпадают, содержимое не сравнивалось).
5. Соответствие DSP_0/1/2 (SPI 195-197) и TL4_0/1 прошивки Z50 конкретным контроллерам — в этих деревьях следов нет; TL4 в RTOS = регистры FPT (image), связь не установлена.
6. DSP firmware binaries и toolchain — не искались (вне kernel-деревьев; искать в дампах прошивок GoPro/Z50).
7. userspace GoPro (протокол IPCU-сервисов) — в дереве отсутствует.

## Файлы-доказательства
- GoPro GP2: `Z:\proshivka\mv10\sources\hypoxic_GP2-linux-4.19.124\drivers\snidsp\` (13 файлов, прочитаны полностью), `include\uapi\linux\dsp_userland.h`, `include\uapi\linux\sni_dsp_ipcu_userland.h`, `include\linux\sni_dsp_ipcu_parts.h`, `include\linux\shared_mem.h`, `include\trace\events\dsp_ipcu.h`, `arch\arm64\boot\dts\socionext\milbeaut-karine.dtsi` (764-797), `milbeaut-m20v.dtsi` (888-975), `milbeaut-karine-vbd.dts` (350-388), `karine-rtos.h`, `arch\arm64\configs\milbeaut_karine_vbd_defconfig:402`, `arch\arm64\Kconfig.platforms:124-129`.
- RTOS SC2000: `Z:\proshivka\mv10\sources\m10v_ca7_rtos\target\cpu_tkernel\basefw\fj\system\src\top.c` (46-60, 1690-1707, 2055-2077), `...\fj\system\include\top.h` (117, 135-137), `...\basefw\MILB_API\MILB_Header\include\Top\_chiptop.h` (154-172, 403-424, 762-794, 1979-2002), `...\MILB_Header\Project\Dsp\Makefile`, `...\MILB_Header\include\Image\_jdsfpt.h` (86, 182).
- BSP SC2000: `Z:\proshivka\mv10\sources\m10v_mono\linux-bsp\linux-4.4.15\arch\arm\boot\dts\sc2000.dtsi` (45-47, 716-724), `...\arch\arm\boot\dts\` (полный ls, 27 файлов), `drivers\` (ls), `drivers\sniipcu\*`, `include\uapi\linux\{ipcu_userland.h,sni_ipcu_parts.h}`.
- Прочее: `Z:\proshivka\mv10\sources\linux-mainline-milbeaut\{milbeaut-m10v.dtsi,milbeaut-m10v-evb.dts}` (negative), `Z:\proshivka\mv10\sources\ricoh-imaging_oss\GRIII_221\linux-kernel-1.21.2\drivers\` (negative), [`Z:\proshivka\линукс\kernel\z50_h264_regs.h`](../../../linux-r1-r102/kernel/z50_h264_regs.h) (только header, по заданию), ls корня [`Z:\proshivka\mv10\sources`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md) (в логе сессии).
