# Контроллер дисплея Milbeaut («JDS DISP», compatible `socionext,jdsdisp2b`) — карта регистров для Z50

Составлено 2026-11-24 (A1). Источники — открытый код Socionext/Linaro, который уже лежит у нас
(`mv10\sources\m10v_mono\linux-bsp\linux-4.4.15\`, копии нужных файлов — в `a1-github\extracts\`):

| Файл | Поколение | Что даёт |
|---|---|---|
| `include/video/disp8m-fb.h` (extracts) | **M-8M** (MB86S27), Linaro 2015 | полный список регистров MAIN / OUT / OSD0 / OSD1 и таблиц AHB |
| `drivers/video/fbdev/socionext/disp8m-fb.c` | M-8M | **готовая Linux-последовательность программирования контроллера напрямую** (без RTOS) |
| `drivers/video/fbdev/mlb_ipcu_fb.c` + [`mlb_fb.h`](../extracts/mlb_fb.h), [`mlb_fb_disp.h`](../extracts/mlb_fb_disp.h) (extracts) | **M-10V** (SC2000A), Socionext 2017–2019 | те же блоки под именами DCORE/GR, ревизия регистров M-10V (альфа-плоскость), протокол «Linux просит RTOS через IPCU записать регистры» |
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

