| Блок | Регистр | Смещ. | Z50 OSD0-расклад | Z50 OSD1 (предпол.) | Что делает (по disp8m-fb.c / mlb_ipcu_fb.c) |
|---|---|---|---|---|---|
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

M-10V (mlb_ipcu_fb.c) GR offsets: TRG=0x100, IDT=0x200, TISIZE=0x204, TDSTA=0x208, IPO=0x210, SCCTL=0x214, ISIZE=0x400, SA0=0x440, SA=0x480, ASA=0x4C0, HGA=0x500, AHGA=0x540, DSTA=0x580, AREN=0x5C0, RSZ0=0x810, RSZ1=0x814, RSZ2=0x818, RSZ3=0x81C

M-10V DCORE offsets: RESET=0x00, IFS=0x100, TRIG=0x200, TGKST=0x204, TOCTL=0x208, INTC=0x20C, INTE=0x210, INTF=0x214, RPGCTL=0x220, RPGEN=0x224, POLSEL=0x300, TSL=0x304, VCYC=0x308, HCYC=0x30C, OVPW=0x310, HPW=0x314, VBLK=0x318, HBLB=0x31C, VDLY=0x320, HDLY=0x324, OVSIZE=0x328, OHSIZE=0x32C, VRFCTL=0x330, HRFCTL=0x338, HABLK=0x340, DOMD=0x400, FDOEN=0x410, FODATA=0x414, BLANKDT=0x420, CLBHSIZE=0x430, CLBDT=0x440, BLDCTL=0x480, R2Y=0x490, YCAL=0x4B0, YCLIP=0x4B8, CBCAL=0x4BC, CBCLIP=0x4C0, CRCAL=0x4C4, CRCLIP=0x4C8, DOCT0=0x4D0, DOCT1=0x4D4, DOCT2=0x4D8, TRSCODE=0x4E0, TRSCODE1=0x4E4, Y2R=0x4F0, TBLASET=0x510, GRID=0x600, GDISPEN=0x620, FACEPOS=0x800, FACESIZE=0x900, FACEWIDTH=0xA00, FACEFCLR=0xB00, FFDISPEN=0xC00, FFDO=0xC08
