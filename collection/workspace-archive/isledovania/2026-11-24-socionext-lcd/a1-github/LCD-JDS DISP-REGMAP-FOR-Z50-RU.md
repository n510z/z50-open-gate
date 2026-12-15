# Контроллер дисплея Milbeaut («JDS DISP», compatible `socionext,jdsdisp2b`) — карта регистров для Z50

Составлено 2026-11-24 (A1). Дополнение (раздел 8) — проверка по модели z7-qemu: ревизия EXPEED 6 = M-10V; +0x100 у OUT = режим IFS, а не триггер; есть OSD1 (0x20147000) и блок управления выходом 0x2014C000+. Источники — открытый код Socionext/Linaro, который уже лежит у нас
(`mv10\sources\m10v_mono\linux-bsp\linux-4.4.15\`, копии нужных файлов — в `a1-github\extracts\`):

| Файл | Поколение | Что даёт |
|---|---|---|
| `include/video/disp8m-fb.h` (extracts) | **M-8M** (MB86S27), Linaro 2015 | полный список регистров MAIN / OUT / OSD0 / OSD1 и таблиц AHB |
| `drivers/video/fbdev/socionext/disp8m-fb.c` | M-8M | **готовая Linux-последовательность программирования контроллера напрямую** (без RTOS) |
| `drivers/video/fbdev/mlb_ipcu_fb.c` + [`mlb_fb.h`](extracts/mlb_fb.h), [`mlb_fb_disp.h`](extracts/mlb_fb_disp.h) (extracts) | **M-10V** (SC2000A), Socionext 2017–2019 | те же блоки под именами DCORE/GR, ревизия регистров M-10V (альфа-плоскость), протокол «Linux просит RTOS через IPCU записать регистры» |
| `arch/arm/boot/dts/mb86s27.dtsi`, `sc2000.dtsi` | M-8M / M-10V | узлы Device Tree: адреса, клоки, прерывания |

Это **не документация Nikon**; совпадение с Z50 показано ниже по адресам из `docs\46` и проверяется
только чтением регистров. Ничего из этого на камере не выполнялось.

## 1. Топология: у Z50 стандартный Milbeaut-DISP

| Блок (M-8M) | Блок (M-10V) | Роль | M-8M (MB86S27) | M-10V (SC2000 EVB) | **Z50 (док 46)** |
|---|---|---|---|---|---|
| MAIN | (видеослой) | видеоплоскость: Y- и C-адреса, масштабатор, DRE | +0x0000 | — | **0x20144000** (Y = +0x210, UV = +0x220) |
| OUT | DCORE | задатчик таймингов + выход на панель/HDMI | +0x1000 | 0x28905000 (LCD), 0x28901000 (HDMI) | **0x20145000** (тайминги +0x308/+0x30C) |
| OSD0 | GR0 | графическая плоскость 0 (до 10 областей, скейлер, альфа) | +0x2000 | 0x28906000 | **0x20146000** (формат +0x200, адрес +0x440, альфа +0x4C0) |
| OSD1 | GR1 | графическая плоскость 1 | +0x3000 | 0x28907000 | **0x20147000 — предположение** (не проверялось) |
| AHB-таблицы | — | гамма/DRE-таблицы (через отдельную шину) | 0x24000000 (0x10000) | — | кандидат — область 0x20148000…0x2014FFFF (не доказано) |
| DPI (videophy) | — | регистры параллельного RGB-выхода («jdsdisp2b-dpi») | 0x20000000 (0x8000) | — | неизвестно |

Признаки совпадения (из `docs\46`): Y-адрес видеослоя в +0x210 и UV в +0x220 = `LYSA0`/`LCSA0`;
«+0x100 = старт(1)/стоп(2), при работе читается 3» = `LTRG` (START=1, FRAME_STOP=2, NOP=3);
0x20145200 = 0x11 = `OUT_TRG`: START + бит 4 `TGKMD`; 0x2014530C = 0x35A = 858 = `HCYC`;
UI-плоскость: формат +0x200 = `GRIDT`, адрес +0x440 = `GRSA0`, альфа +0x4C0 = `GRASA` — **это раскладка M-10V**
(в M-8M на +0x4C0 сидит stride `GRHGA`). Второй экземпляр 0x20140000 (MAIN 0x20140000 / OUT 0x20141000 /
OSD0 0x20142000 / OSD1 0x20143000) на ЖК не работает — какой выход он обслуживает, неизвестно.

## 2. Что нужно контроллеру (из Device Tree M-8M, `mb86s27.dtsi`)

```
fb0: crtc@fb0 { compatible = "socionext,jdsdisp2b";
  reg = <0x200f0000 0x8000>, <0x24000000 0x10000>; reg-names = "apb","ahb";
  interrupts = <0 76 4>, <0 77 4>;            /* "DISP-LCD", "DISP-HDMI" */
  clocks = <&lcdclk_gated>, <&hifclk_gated>, <&dispax>, <&dispah>, <&dispap>, <&clk4_d8>, <&vclki>;
  clock-names = "clk1".."clk7"; power-domains = <&power 7>; };
videophy0: dpi@fb0 { compatible = "socionext,jdsdisp2b-dpi"; reg = <0x20000000 0x8000>; clocks = <&lcdclk_gated>; };
```

Клокы дисплея — **пять гейтов**: `LCDCK` (пиксельный), `HIFCK` (тактирует высокоскоростный интерфейс вывода: у M-8M им питаются и DPI, и HDMI TX — `clocks = <&hifclk_gated>…`;
это поправка к пометке «HIFCK (USB HIF!)» в `docs\37` §10.2), `DISPAX` (AXI-мастера чтения буферов), `DISPAH`, `DISPAP`.
У M-10V все они в `CLKSTOP3: LCDCK, HIFCK, DISP*` (`m10v_ca7_rtos\...\Top\_chiptop.h`, `sc2000-clk.h`: bLCDCK, bDISPAP, bDISPAH, bDISPAX). Если буферы не читаются — смотреть `DISPAX`, а не только `LCDCK`.
Прерывание VSYNC доступно Linux (в драйвере — `request_irq` с `IRQF_TRIGGER_RISING`).

## 3. Последовательность включения из Linux (перевод `_disp8m_fb_set_timings` + `_disp8m_fb_raster_timing_reconfig`, M-8M)

1. Удерживать в сбросе: `MAIN_LRST=1`, `OUT_RESET=1`, `OSD0_GRRST=1`, `OSD1_GRRST=1`; `udelay(1)`; `MAIN_LTBLASET=0x333`.
2. **Выбрать выход при сбросе и выключенных клоках**: `OUT_IFS` = 0, затем `1` = DPI (панель) / `2` = HDMI.
3. Отпустить MAIN: `MAIN_LRST=0`, `udelay(1)`.
4. MAIN: `LIDT` = формат (YCbCr422: `(2<<0)|(6<<16)|(3<<20)`), `LISIZE` = h | v<<16, `LYHGA`/`LCHGA` = stride в пикселях, `LHRSZ0/1` = 0/`(1<<0)|(ratio<<8)`, `LDISPEN` (в драйвере MAIN выключен — 0).
5. OSD0 и OSD1 (шаг 0x1000): `GRRST=0`, `udelay(1)`, `GRRPGCTL=1`, `GRIDT` = `(0<<24)|(3<<20)|(6<<16)` (бит 24: 0 = RGBA8888, 1 = YCbCr422), `GRTISIZE` = h | v<<16, `GRISIZE` (область 0), `GRHGA` = stride в байтах, `GRHRSZ0/1`, `GRIPO=0x03000102` (порядок байт RGB888), `GRAREN=BIT(0)` (только область 0), `GRERCV=BIT(0)` (восстановление после AXI-ошибки), `GRALP=0xff`.
6. OUT: отпустить `OUT_RESET=0`, `udelay(1)`; `RPGCTL=BIT(0)` (тени обновляются по VSYNC); `DOMD` = 5 (RGB888, DPI) или `BIT(16)|0x41` (YCbCr422 16 бит, HDMI); `TOCTL`: записать 0, затем BIT(0) (DPI) / BIT(9)|BIT(0) (HDMI); `INTE = BIT(0)|BIT(4)|BIT(5)|BIT(8)|BIT(16)`; `INTC = BIT(1)|BIT(0)`; **`FDOEN = BIT(0)`** (пока — принудительный цвет), `FODATA=0`, `BLANKDT(+0,+4)=0`; `HRFCTL=1`; `CLBHSIZE = hactive/8`, `CLBDT[0..7]` — таблица цветных полос; DPI: `DOCTL0 = (2<<0)|(0<<4)|(1<<8)|(2<<12)|(0<<16)|(1<<20)`, `DOCTL1 = BIT(8)`, `DOCTL2=0`.
7. Тайминги: `POLSEL` (бит 4 = инверсия HSYNC, бит 0 = инверсия VSYNC; биты 12/8 — полярность DE), `VCYC` (бит 31 = чересстрочка; [15:0] = всего строк на поле), `OVSIZE` = активные строки, `OVPW` = BIT(16) | длина VSYNC (в строках), `VBLK` = ((vsync+back)<<8) | (vsync+back), `VDLY=0`, `HCYC` = hactive + front + sync + back, `OHSIZE` = hactive, `HPW` = длина HSYNC, `HBLK` = hsync + back porch (16 ≤ HBLK ≤ HCYC − hactive − 8), `HDLY=0`, `TSL` = 0 (прогрессив).
8. Клоки: `clk1` (LCD) = пиксельная частота, `clk2` (HIF) — та же; для 74,5 МГц / 27 МГц родитель переключается на `clk5`/`clk6`.
9. `RPGEN = BIT(0)` (загрузить тени на следующем VSYNC) → `OSD0_GRTRG = 1` (START) → **последним** `OUT_TRG = 1` (START).
10. В обработчике VSYNC (`INTF` бит 16, сброс — записью прочитанного): `FDOEN = 0` — принудительный цвет снимается, идёт изображение; там же выполняется отложённая смена буфера (pan).

Порядок в M-10V (`mlb_ipcu_fb.c`, `initialize_disp`): сначала должен быть запущен DCORE (`DCORE+0x200` бит 0 = 1, иначе «DISP's Dcore has not valid»); затем GR: `GRTRG=0` → опрос до чтения 2 (≤33 мс) → `GRRST=1` → `GRRST=0` → `GRIDT`, `GRTISIZE`, `GRTDSTA`, `GRIPO=0x03020100`, `GRISIZE[0..9]`, адреса `GRSA0[..]`/`GRSA[..]`/`GRASA[..]`, `GRDSTA[0..9]`, `GRRSZ0=1` (билинейно), `GRRSZ1/2` (H/V), `GRRSZ3=0`, `GRAREN`, `GRTRG=gri_trg`. Смена буфера: `GRSCCTL` = номер банка области 0, `GRSA` остальных областей, `GRAREN`.

## 4. Диагностические возможности, которые даёт карта (предложения, не выполнены)

* **Принудительный цвет и цветные полосы — аппаратные.** `FDOEN=1` + `FODATA` выдаёт на шину панели сплошной цвет независимо от слоёв и их DMA; `CLBDT` — полосы. Если на панели появляется цвет, а изображение — нет, то питание панели, RGB-шина и тайминги живы, а отказ — в чтении буферов (клок `DISPAX`, адреса/stride). Это делит задачу «только подсветка» на две независимые проверки. (На GR IV для этого же есть заводская команда `Screen_DisplayTestPattern`.)
* **Регистры ошибок**: `OUT_INTF` (0x20145214): бит 16 = VSYNC, бит 0 = ошибка передачи MAIN, бит 4 = OSD0, бит 5 = OSD1, бит 8 = AXI MAIN, бит 12 = AXI OSD0; `OUT_AXISTS` (0x20145218). Чтение под Linux после replay показывает, читаются ли буферы слоёв вообще. Бит 16 должен «дышать»/сбрасываться, если задатчик таймингов идёт.
* **VSYNC-прерывание** (`OUT_INTC/INTE/INTF`) — готовый тактовый сигнал кадра для Linux (переключение буферов без разрывов).
* **OSD1 (0x20147000?)** — вторая независимая графическая плоскость: кандидата на оверлей Linux поверх стоковой картинки RTOS в AMP-схеме.
* **Аппаратные сетки и рамки**: `G*` (framing guides) и `FF*` (рамки AF) рисуются самим контроллером — не надо рисовать линии в буфере.
* **M-10V-схема «RTOS владеет регистрами»**: `t_ipcu_command` (заголовок `command_num:8, block_no:8 (0 HDMI / 1 LCD), gr_no:8`, команды `{size:8, code:8, данные…}`, коды GRTISIZE=1 … GRIDT=13, GRRST=14, GRIPO=15; буфер и каналы IPCU заданы в DT узле `fb_common {reg, ipcu_unit, ipcu_ch[2]}`). Адреса буферов Linux узнаёт из общей с RTOS памяти (DT `socionext, shared-commem`, свойства `lcd-osd-gr0-frame-addr` и т. п.). Для Z50 в схеме AMP это готовый контракт «дисплейным железом рулит T-Kernel, Linux только передаёт кадры» — если пойти путём «запуск Linux из приложения на стоке» (док 46 §8.1).

## 5. Таблица регистров (адреса Z50 — для OSD0-расклада; смещения M-8M)

Ниже: смещение внутри блока — по `disp8m-fb.h`; для блоков OUT и OSD **сверяйте со смещениями M-10V** (различия перечислены после таблицы).

| Блок | Регистр | Смещ. | Z50 OSD0-расклад | Z50 OSD1 (предпол.) | Что делает (по disp8m-fb.c / mlb_ipcu_fb.c) |
|---|---|---|---|---|---|
| MAIN | LRST | 0x000 | 0x20144000 | — | сброс: 1 = держать, 0 = работать |
| MAIN | LTRG | 0x100 | 0x20144100 | — | trigger: 0=FORCED_STOP, 1=START, 2=FRAME_STOP, 3=NOP (idle reads 3) |
| MAIN | LRPGCTL | 0x110 | 0x20144110 | — | shadow-update timing: 0=SOF, 1=VSYNC |
| MAIN | LIDT | 0x200 | 0x20144200 | — | input data format |
| MAIN | LISIZE | 0x204 | 0x20144204 | — | input image size (h в младших, v<<16) |
| MAIN | LYSA0 | 0x210 | 0x20144210 | — |  |
| MAIN | LYSA1 | 0x214 | 0x20144214 | — |  |
| MAIN | LYSA2 | 0x218 | 0x20144218 | — |  |
| MAIN | LYSA3 | 0x21C | 0x2014421C | — |  |
| MAIN | LCSA0 | 0x220 | 0x20144220 | — |  |
| MAIN | LCSA1 | 0x224 | 0x20144224 | — |  |
| MAIN | LCSA2 | 0x228 | 0x20144228 | — |  |
| MAIN | LCSA3 | 0x22C | 0x2014422C | — |  |
| MAIN | LYHGA | 0x240 | 0x20144240 | — | Y line stride (px) |
| MAIN | LCHGA | 0x250 | 0x20144250 | — | C line stride (px) |
| MAIN | LIBCTL | 0x260 | 0x20144260 | — |  |
| MAIN | LERCV | 0x264 | 0x20144264 | — |  |
| MAIN | LHRSZ0 | 0x300 | 0x20144300 | — |  |
| MAIN | LHRSZ1 | 0x304 | 0x20144304 | — |  |
| MAIN | LVRSZ | 0x308 | 0x20144308 | — |  |
| MAIN | LYWTH | 0x310 | 0x20144310 | — |  |
| MAIN | LYWHS0 | 0x318 | 0x20144318 | — |  |
| MAIN | LYWHS1 | 0x31C | 0x2014431C | — |  |
| MAIN | LYWLS0 | 0x320 | 0x20144320 | — |  |
| MAIN | LYWLS1 | 0x324 | 0x20144324 | — |  |
| MAIN | LBLTMR | 0x328 | 0x20144328 | — |  |
| MAIN | LDRECTL | 0x330 | 0x20144330 | — |  |
| MAIN | LDREYCAL | 0x334 | 0x20144334 | — |  |
| MAIN | LDRECBCAL | 0x338 | 0x20144338 | — |  |
| MAIN | LDRECRCAL | 0x33C | 0x2014433C | — |  |
| MAIN | LY2R0 | 0x340 | 0x20144340 | — |  |
| MAIN | LY2R1 | 0x344 | 0x20144344 | — |  |
| MAIN | LY2R2 | 0x348 | 0x20144348 | — |  |
| MAIN | LTBLASET | 0x350 | 0x20144350 | — | table set (driver writes 0x333) |
| MAIN | LCC0 | 0x360 | 0x20144360 | — |  |
| MAIN | LCC1 | 0x364 | 0x20144364 | — |  |
| MAIN | LCC2 | 0x368 | 0x20144368 | — |  |
| MAIN | LTCYCAL | 0x370 | 0x20144370 | — |  |
| MAIN | LTCCTL | 0x374 | 0x20144374 | — |  |
| MAIN | LDISPEN | 0x380 | 0x20144380 | — | layer display enable (1 = on) |
| MAIN | LDSTA | 0x400 | 0x20144400 | — | layer status |
| MAIN | LREVDISP | 0x404 | 0x20144404 | — |  |
| OUT | RESET | 0x000 | 0x20145000 | — | сброс: 1 = держать, 0 = работать |
| OUT | IFS | 0x100 | 0x20145100 | — | output head select: 0 none, 1 = DPI (panel), 2 = HDMI; set only in reset + clocks off |
| OUT | TRG | 0x200 | 0x20145200 | — | trigger bits [1:0] = 1 START; bit4 = TGKMD (Z50 stock writes 0x11, reads 0x13) |
| OUT | TOCTL | 0x204 | 0x20145204 | — | clock/data routing enable: bit0 DPI, bit9 + bit0 HDMI |
| OUT | INTC | 0x208 | 0x20145208 | — | IRQ enable: BIT1 + BIT0 = vsync both fields |
| OUT | INTE | 0x210 | 0x20145210 | — | error IRQ enable: BIT0 vsync, BIT4 OSD0 xfer err, BIT5 OSD1 xfer err, BIT8 MAIN AXI err, BIT12 OSD0 AXI err |
| OUT | INTF | 0x214 | 0x20145214 | — | IRQ status (write-1-to-clear), same bits + BIT16 = VSYNC |
| OUT | AXISTS | 0x218 | 0x20145218 | — | AXI error status: MAIN low, OSD0 >>16 &3 |
| OUT | RPGCTL | 0x220 | 0x20145220 | — | bit0 = allow shadow update on VSYNC |
| OUT | RPGEN | 0x224 | 0x20145224 | — | bit0 = load shadows on next VSYNC |
| OUT | POLSEL | 0x300 | 0x20145300 | — | sync polarity: bit4 = !HSYNC_HIGH, bit0 = !VSYNC_HIGH; bits 12/8 = H/V DE polarity (0 = positive) |
| OUT | TSL | 0x304 | 0x20145304 | — | interlace flag (0 = progressive) |
| OUT | VCYC | 0x308 | 0x20145308 | — | bit31 interlace; total lines per field (low) and +fields-1 (high) |
| OUT | HCYC | 0x30C | 0x2014530C | — | total px per line (hactive*clk_per_px + front + sync + back); Z50 = 0x35A = 858 |
| OUT | OVPW | 0x310 | 0x20145310 | — | VSYNC width; bit16 = counted in lines |
| OUT | HPW | 0x314 | 0x20145314 | — | HSYNC width |
| OUT | VBLK | 0x318 | 0x20145318 | — | x |
| OUT | HBLK | 0x31C | 0x2014531C | — | H blanking = hsync + back porch (16 <= hblk <= hcyc - hactive - 8) |
| OUT | VDLY | 0x320 | 0x20145320 | — | VSYNC holdoff (0) |
| OUT | HDLY | 0x324 | 0x20145324 | — | HSYNC holdoff (0) |
| OUT | OVSIZE | 0x328 | 0x20145328 | — | active lines (14 bit) |
| OUT | OHSIZE | 0x32C | 0x2014532C | — | active px per line; Z50 = 720 |
| OUT | VRFCTL | 0x330 | 0x20145330 | — |  |
| OUT | HRFCTL | 0x338 | 0x20145338 | — |  |
| OUT | DOMD | 0x400 | 0x20145400 | — | data output mode: 5 = RGB888 (DPI); HDMI = BIT16 + 0x41 (YCbCr422 16-bit) |
| OUT | FDOEN | 0x410 | 0x20145410 | — | bit0 = force output colour (FODATA) until first VSYNC |
| OUT | FODATA | 0x414 | 0x20145414 | — | forced output colour |
| OUT | BLANKDT | 0x420 | 0x20145420 | — | blanking data |
| OUT | CLBHSIZE | 0x430 | 0x20145430 | — | colour-bar width = hactive/8 |
| OUT | CLBDT | 0x440 | 0x20145440 | — | colour-bar table (8 x RGB) |
| OUT | BLDCTL | 0x480 | 0x20145480 | — | blanking control |
| OUT | R2RCTL | 0x488 | 0x20145488 | — |  |
| OUT | R2Y0 | 0x490 | 0x20145490 | — |  |
| OUT | R2Y1 | 0x494 | 0x20145494 | — |  |
| OUT | R2Y2 | 0x498 | 0x20145498 | — |  |
| OUT | YCTL | 0x49C | 0x2014549C | — |  |
| OUT | YCAL | 0x4A0 | 0x201454A0 | — |  |
| OUT | YCLIP | 0x4A4 | 0x201454A4 | — |  |
| OUT | CBCAL | 0x4A8 | 0x201454A8 | — |  |
| OUT | CBCLIP | 0x4AC | 0x201454AC | — |  |
| OUT | CRCAL | 0x4B0 | 0x201454B0 | — |  |
| OUT | CRCLIP | 0x4B4 | 0x201454B4 | — |  |
| OUT | DOCTL0 | 0x4C0 | 0x201454C0 | — | output byte order per component (odd/even line) |
| OUT | DOCTL1 | 0x4C4 | 0x201454C4 | — | output control 1 (DPI: BIT8) |
| OUT | DOCTL2 | 0x4C8 | 0x201454C8 | — | 1 = issue colour difference |
| OUT | TRSCODE0 | 0x4D0 | 0x201454D0 | — | transparent (chroma key) code 0 |
| OUT | TRSCODE1 | 0x4D4 | 0x201454D4 | — | transparent (chroma key) code 1 |
| OUT | GHDSTA | 0x500 | 0x20145500 | — | grid H start |
| OUT | GVDSTA | 0x504 | 0x20145504 | — | grid V start |
| OUT | GLENGTH | 0x508 | 0x20145508 | — | grid length |
| OUT | GWIDTH | 0x50C | 0x2014550C | — | grid width |
| OUT | GITVL | 0x510 | 0x20145510 | — | grid interval |
| OUT | GNUM | 0x514 | 0x20145514 | — | grid count |
| OUT | GDCTL | 0x518 | 0x20145518 | — | grid control |
| OUT | GDISPEN | 0x520 | 0x20145520 | — | hardware grid (framing guides) enable |
| OUT | FFDSTA | 0x600 | 0x20145600 | — | face frame position (41 x) |
| OUT | FFSIZE | 0x640 | 0x20145640 | — | face frame size (41 x) |
| OUT | FFWIDTH | 0x680 | 0x20145680 | — | face frame line width (41 x) |
| OUT | FFCLR | 0x6C0 | 0x201456C0 | — | face frame colour (41 x) |
| OUT | FFDISPEN | 0x700 | 0x20145700 | — | face-frame (AF box) display enable |

Адреса в столбце «OSD1» — предположение о базе 0x20147000. Полосы ошибок: `AXISTS` описан только у OUT (0x218).

## 6. Отличия ревизий M-8M → M-10V (по `mlb_ipcu_fb.c`)

| Блок | M-8M ([`disp8m-fb.h`](extracts/disp8m-fb.h)) | M-10V (`mlb_ipcu_fb.c`) |
|---|---|---|
| OUT | `TOCTL` 0x204, `INTC` 0x208, `INTE` 0x210, `INTF` 0x214, `AXISTS` 0x218 | `TGKST` 0x204, `TOCTL` 0x208, `INTC` 0x20C, `INTE` 0x210, `INTF` 0x214 |
| OUT | `HBLK`; `YCTL` 0x49C, `YCAL` 0x4A0 … `CRCLIP` 0x4B4, `DOCTL0-2` 0x4C0–0x4C8, `TRSCODE0/1` 0x4D0/0x4D4 | `HBLB` (то же 0x31C); + `HABLK` 0x340; `YCAL` 0x4B0 … `CRCLIP` 0x4C8, `DOCT0-2` 0x4D0–0x4D8, `TRSCODE` 0x4E0/0x4E4 |
| OUT | сетка 0x500–0x520 (`GHDSTA…GDCTL`, `GDISPEN`); рамки AF 0x600–0x700 | сетка `GRID` 0x600, `GDISPEN` 0x620; рамки AF 0x800–0xC08 (`FACEPOS`, `FACESIZE`, `FACEWIDTH`, `FACEFCLR` по 41 записи, `FFDISPEN`, `FFDO`) |
| OSD | `GRSA0` 0x440, `GRSA` 0x480, `GRHGA` 0x4C0, `GRDSTA` 0x500, `GRAREN` 0x540, `GRHRSZ0/1` 0x610/0x614, `GRVRSZ` 0x618, `GRALP` 0x680 | `GRSA0` 0x440, `GRSA` 0x480, **`GRASA` 0x4C0 (адрес альфа-плоскости)**, `GRHGA` 0x500, **`GRAHGA` 0x540**, `GRDSTA` 0x580, `GRAREN` 0x5C0, `GRRSZ0-3` 0x810–0x81C |

Сырой список M-10V (из `mlb_ipcu_fb.c`): TRG=0x100, IDT=0x200, TISIZE=0x204, TDSTA=0x208, IPO=0x210, SCCTL=0x214, ISIZE=0x400, SA0=0x440, SA=0x480, ASA=0x4C0, HGA=0x500, AHGA=0x540, DSTA=0x580, AREN=0x5C0, RSZ0=0x810, RSZ1=0x814, RSZ2=0x818, RSZ3=0x81C

**К какой ревизии ближе Z50.** UI-плоскость Z50 держит адрес цвета в +0x440 и адрес альфы в +0x4C0 — это M-10V (`GRASA`).
Для MAIN совпадение полное (`LYSA0`/`LCSA0`). Для OUT обе ревизии совпадают в `TRG`, `VCYC`, `HCYC`, `POLSEL`, `DOMD`,
`FDOEN/FODATA`, `CLB*`; расходятся `TOCTL`/`INTC` (0x204/0x208 против 0x208/0x20C) и вторая половина таблицы (после 0x340).
Различить можно по стоковому снимку `линукс\usbtrace\runs\lcd-probe-20261123\stock-lcdsnap\LCDSNAP.TXT`: в стоке прерывания
разрешены, значит `INTC` ненулевой — где он стоит, та и ревизия.

## 7. Что это меняет для задачи «экран под Linux»

1. Есть **именованная карта** регистров 0x20144000–0x20147FFF и понимание, что 0x20145000 — это `OUT` (задатчик таймингов
   и выход), 0x20144000 — `MAIN` (видео), 0x20146000 — `OSD0` (графика).
2. Есть эталонный **порядок включения из Linux** (раздел 3): сбросы → выбор выхода → форматы → OUT → тени → запуск OSD → запуск OUT;
   VSYNC-прерывание снимает принудительный цвет. С ним можно сверить `replay-10-noise-start.txt` (1069 команд).
3. Появились два дешёвых **разделительных опыта**: принудительный цвет (`FDOEN`/`FODATA`) и чтение `INTF`/`AXISTS`.
4. Для AMP-варианта — готовый контракт «Linux → IPCU → RTOS программирует GR» и способ узнавать адреса буферов из общей памяти.

Ограничения: карта взята из открытого кода других поколений; блок 0x2014C000 (в стоке +0 = ASCII «*031») в ней не объяснён;
параллельный RGB-выход (DPI/videophy; у M-8M это 0x20000000) и его настройки для Z50 не найдены; инициализация панели по SPI
(док 46 §3.2) к этому контроллеру отношения не имеет. Всё выше — статический анализ, на камере не проверялось.

## 8. Дополнение (позже в тот же день): проверка карты по независимой модели `WonderLantern_z7-qemu` (EXPEED 6, Z7 C 3.80)

`mv10\sources\WonderLantern_z7-qemu\qemu\nikon-z7-lab.c` (строки ≈2464–2680 и таблица ≈2837–2845) моделирует ту же область
0x20140000–0x2014BFFF как **два экземпляра по 0x4000 с одинаковой раскладкой** (смещение = адрес − 0x20140000, остаток от 0x4000).
Маски допустимых бит и роли регистров там — **ревизия M-10V**, а не M-8M:

| Смещение в экземпляре | Регистр (M-10V) | Z50 (экземпляр 2) | Маска / роль по z7-qemu | Функция прошивки Z7 |
|---|---|---|---|---|
| 0x000 / 0x1000 / 0x2000 / 0x3000 | сбросы LRST / OUT_RESET / GRRST / GRRST(OSD1) | 0x20144000 / 5000 / 6000 / **0x20147000** | 0 = работа | — |
| 0x100, 0x2100, 0x3100 | LTRG, GRTRG, GRTRG | 0x20144100, 0x20146100, 0x20147100 | маска `0x13` (биты 1:0 + бит 4) | — |
| **0x1100** | **OUT_IFS — режим/выбор интерфейса** | **0x20145100** | значения 0…3 («mode»), чтение 3 | `0x102410D4` (конфигурация), `0x10241004` (чтение) |
| **0x1200** | OUT_TRG | **0x20145200** | маска `0x13`; Z50 сток пишет 0x11, читает 0x13; в Z7II читалось 0x12 = «paused» | — |
| 0x1210 / 0x1214 | OUT_INTE / OUT_INTF | 0x20145210 / 0x20145214 | маска прерывания (запись) / статус write-1-to-clear | `z7_display_irq_update` |
| 0x1204, 0x1208, 0x120C | TGKST, TOCTL, … | 0x20145204… | `0x301`; `0x10243532/40` | |
| 0x1300, 0x1304, 0x1308, 0x130C, 0x1310 | POLSEL, TSL, VCYC, HCYC, OVPW | 0x20145300… | `0x11111`; 16 бит; 16 бит; 16 бит; `0x103FF` | |
| 0x1314…0x1338 | HPW, VBLK, HBLB, VDLY, HDLY, OVSIZE, OHSIZE, VRFCTL, … | 0x20145314… | 16 бит; 0/1 | |
| 0x1340 | HABLK | 0x20145340 | `0xFFF` | `0x10242752` |
| 0x1400 | DOMD | 0x20145400 | `0x030100FF` — «10241DC4: output conversion and timing» | |
| 0x1420 / 0x1424 | BLANKDT | 0x20145420 / 24 | два полуслова / 16 бит | `0x1024270A`; сеттер/геттер «packed tuple» банка 1 — `0x1046D3C6/0x1046D3EE` (Z7II) |
| **0x1480** | DOCT-порядок компонент | 0x20145480 | `0x3333` — «output component order» | `0x1024209C` |
| 0x14B0–0x14C8 | YCAL, YCLIP, CBCAL, CBCLIP, CRCAL, CRCLIP | 0x201454B0… | «additional output conversion geometry» | `0x1024246A` |
| **0x14D0 / 0x14D4 / 0x14D8** | DOCT0 / DOCT1 / DOCT2 | 0x201454D0… | `0x333333` / `0x7711` / `0x30131` — «шесть селекторов компонент, enables, byte remapping» | `0x1024255E` |
| 0x14E0 / 0x14E4 | TRSCODE / TRSCODE1 | 0x201454E0 / E4 | код прозрачности (chroma key) | |
| 0x1490–0x14A8, 0x14F0–0x1508 | R2Y, Y2R | 0x20145490…, 0x201454F0… | «три строки упакованных коэффициентов» | `0x1024151E`, ROM `0x106159F4` |
| 0x1600–0x1618 | GRID (GHDSTA, GVDSTA, GLENGTH, GWIDTH, GITVL, GNUM) | 0x20145600… | «output crop/scaling rectangle» | `0x10242186` |
| 0x1510 | TBLASET | 0x20145510 | `0x606` | |
| 0x200 / 0x204 | LIDT / LISIZE | 0x20144200 / 204 | `0x37F0311F` — «source dimensions, pixel format and crop» / `0x3FFFFFFF` | `0x10241706` |
| 0x210–0x21C, 0x220–0x22C | LYSA0–3, LCSA0–3 | 0x20144210… | «четыре адреса на плоскость» | `0x10241698` |
| 0x240 / 0x250 | LYHGA / LCHGA | 0x20144240 / 250 | 16 бит (stride) | |
| 0x260 | LIBCTL | 0x20144260 | `0x30300` | `0x102416CC` |
| 0x400, 0x404, 0x408, 0x40C | LDSTA, LREVDISP… | 0x20144400… | `0xFF`, `0x1F001F1F`, `0x1F1F`, `0xFF` | `0x10241970` |
| 0x410, 0x414, 0x418, 0x41C, 0x420, 0x424, 0x430 | DRE/преобразование | 0x20144410… | `0x301` («optional correction enable» `0x10241A0E`), `0xFF01FF`, `0xFF00FF`, —, —, 16 бит | `0x10241890` |
| 0x4A0–0x4B8, 0x4D0–0x4E8 | матрицы MAIN | 0x201444A0…, 0x201444D0… | «три строки» | |
| 0x4C0, 0x4F0, 0x500 | — | 0x201444C0, 4F0, 500 | `0x606`; `0xFF` «lookup-table controls» `0x10243348`; `0xFF` | |
| 0x2200 / 0x3200 | GRIDT | 0x20146200 / **0x20147200** | `0x137F0017` — «source format and geometry»; **значение Z50 0x30006 укладывается** | `0x10242A2C` |
| 0x2204, 0x2208 | GRTISIZE, GRTDSTA | 0x20146204 / 208 | `0x3FFFFFFF` | |
| 0x2210 | GRIPO | 0x20146210 | `0x03030303` | |
| 0x2214 / 0x2218 | GRSCCTL / GRERCV | 0x20146214 / 218 | `0x30300` / 0–1 | |
| 0x2400–0x2428 | GRISIZE (10 областей) | 0x20146400… | `0x3FFFFFFF` | `0x102427CE/0x10242924` |
| **0x2440–0x244C** | GRSA0 (4 банка) | **0x20146440** | «четыре адреса» | `0x10241698` |
| 0x2480–0x24A4 | GRSA (области 1–9) | 0x20146480… | полный | |
| **0x24C0–0x24E8** | GRASA (адреса альфа-плоскости) | **0x201464C0** | полный | |
| 0x2500–0x2528 | GRHGA | 0x20146500… | 16 бит (stride, байт) | `0x102414A4/C8` |
| 0x2540–0x2568 | GRAHGA | 0x20146540… | 16 бит | |
| 0x2580–0x25A8 | GRDSTA | 0x20146580… | `0x3FFFFFFF` | |
| **0x25C0** | GRAREN | **0x201465C0** | `0x3FF` (10 областей) | |
| 0x25C4, 0x2600, 0x2604, 0x25E0–0x25F4 | GRBSL и др. | 0x201465C4… | `0x3FF`; `0x3FF`; 3; `0x3F3F3F3F` | |
| 0x2810 / 0x2814 / 0x2818 | GRRSZ0 / 1 / 2 | 0x20146810… | `0xFF` / `0x1F001F1F` / `0x1F1F` — «format conversion» | `0x10242B9E` |
| 0x2840–0x284C, 0x2880 | матрица OSD и пр. | 0x20146840… | 24 бита | |

**Выводы, которые меняют разделы 1, 6 и 7**

1. **Ревизия EXPEED 6 = M-10V** (GRSA0 0x440 + GRASA 0x4C0 + GRHGA 0x500 + GRAHGA 0x540 + GRDSTA 0x580 + GRAREN 0x5C0; INTE/INTF 0x210/0x214). Раздел 5 для блоков OUT и OSD читайте по столбцу «M-10V» из раздела 6.
2. **У блока 0x20145000 регистр +0x100 — это режим `IFS` (0…3), а не «старт/стоп»**; триггер — `+0x200`. В доке 46 §3.1 это место стоит поправить: чтение 3 от `0x20145100` — значение режима, а не признак «работает».
3. **OSD1 существует и лежит в 0x20147000** (в модели два «overlay components» — для OSD1 те же смещения +0x1000). Это свободная вторая графическая плоскость.
4. **За экземплярами есть ещё блоки управления выходом**: `0x2014C0A0` — «enable/disable» (функции `0x102436F0/FC`), `0x2014D100` — «configuration hold, write then clear after delay» и `0x2014D200` — «configuration under hold» (`0x102434CC/DE/F0`), `0x2014E000` (`0x10241074…88`). Загадочный из доки 46 блок 0x2014C000 (+0 = «*031») — по модели это **блок включения/конфигурации внешнего выхода**, то есть кандидат на причину «только подсветка»: если его регистры под Linux отличаются от стока или их надо переинициализировать после старта, контроллер при правильных регистрах слоёв ничего не выдаст на шину. Сверьте `0x2014C0A0`, `0x2014D100`, `0x2014D200`, `0x2014E000` со снимком стока.
5. Каждому регистру в модели сопоставлена функция прошивки Z7 (столбец справа) — это готовые «имена» для поиска аналогов в EG1630 2.60 (Z50).
