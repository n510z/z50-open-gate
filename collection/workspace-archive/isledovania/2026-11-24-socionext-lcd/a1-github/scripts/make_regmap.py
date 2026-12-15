#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Z50 display-controller register cross-reference from open Milbeaut DISP drivers.
usage: make_regmap.py DISP8M_H MLB_IPCU_FB_C MLB_FB_H OUT_MD"""
import re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
h8, ipc, fbh, out = sys.argv[1:5]
txt = open(h8, encoding="utf-8", errors="replace").read()
# Z50 block bases (doc 46): MAIN(video) 0x20144000, OUT 0x20145000, OSD0(UI) 0x20146000, OSD1 = guess
Z = {"MAIN": 0x20144000, "OUT": 0x20145000, "OSD0": 0x20146000, "OSD1": 0x20147000}
SUB = {"LTRG": "trigger: 0=FORCED_STOP, 1=START, 2=FRAME_STOP, 3=NOP (idle reads 3)", "LRPGCTL": "shadow-update timing: 0=SOF, 1=VSYNC",
       "LIDT": "input data format", "LISIZE": "input image size (h в младших, v<<16)", "LYHGA": "Y line stride (px)", "LCHGA": "C line stride (px)",
       "LDISPEN": "layer display enable (1 = on)", "LDSTA": "layer status", "RESET": "0 = run, 1 = hold in reset", "IFS": "output head select: 0 none, 1 = DPI (panel), 2 = HDMI; set only in reset + clocks off",
       "TRG": "trigger bits [1:0] = 1 START; bit4 = TGKMD (Z50 stock writes 0x11, reads 0x13)", "RPGCTL": "bit0 = allow shadow update on VSYNC", "RPGEN": "bit0 = load shadows on next VSYNC",
       "POLSEL": "sync polarity: bit4 = !HSYNC_HIGH, bit0 = !VSYNC_HIGH; bits 12/8 = H/V DE polarity (0 = positive)", "VCYC": "bit31 interlace; total lines per field (low) and +fields-1 (high)",
       "OVSIZE": "active lines (14 bit)", "OVPW": "VSYNC width; bit16 = counted in lines", "VBLK": "V blanking: [15:8] vsync+backporch(+1 interlaced), [7:0] vsync+backporch", "VDLY": "VSYNC holdoff (0)",
       "HCYC": "total px per line (hactive*clk_per_px + front + sync + back); Z50 = 0x35A = 858", "OHSIZE": "active px per line; Z50 = 720", "HPW": "HSYNC width", "VBLK ": "x", "HBLK": "H blanking = hsync + back porch (16 <= hblk <= hcyc - hactive - 8)", "HDLY": "HSYNC holdoff (0)",
       "TSL": "interlace flag (0 = progressive)", "DOMD": "data output mode: 5 = RGB888 (DPI); HDMI = BIT16 + 0x41 (YCbCr422 16-bit)", "FDOEN": "bit0 = force output colour (FODATA) until first VSYNC", "FODATA": "forced output colour",
       "BLANKDT": "blanking data", "CLBHSIZE": "colour-bar width = hactive/8", "CLBDT": "colour-bar table (8 x RGB)", "BLDCTL": "blanking control", "DOCTL0": "output byte order per component (odd/even line)", "DOCTL1": "output control 1 (DPI: BIT8)", "DOCTL2": "1 = issue colour difference", "TOCTL": "clock/data routing enable: bit0 DPI, bit9 + bit0 HDMI",
       "INTC": "IRQ enable: BIT1 + BIT0 = vsync both fields", "INTE": "error IRQ enable: BIT0 vsync, BIT4 OSD0 xfer err, BIT5 OSD1 xfer err, BIT8 MAIN AXI err, BIT12 OSD0 AXI err", "INTF": "IRQ status (write-1-to-clear), same bits + BIT16 = VSYNC", "AXISTS": "AXI error status: MAIN low, OSD0 >>16 &3",
       "GDISPEN": "hardware grid (framing guides) enable", "GHDSTA": "grid H start", "GVDSTA": "grid V start", "GLENGTH": "grid length", "GWIDTH": "grid width", "GITVL": "grid interval", "GNUM": "grid count", "GDCTL": "grid control",
       "FFDISPEN": "face-frame (AF box) display enable", "FFDSTA": "face frame position (41 x)", "FFSIZE": "face frame size (41 x)", "FFWIDTH": "face frame line width (41 x)", "FFCLR": "face frame colour (41 x)",
       "TRSCODE0": "transparent (chroma key) code 0", "TRSCODE1": "transparent (chroma key) code 1",
       "GRRST": "0 = run, 1 = soft reset", "GRTRG": "trigger: write 0 then poll until reads 2, configure, write START", "GRRPGCTL": "bit0 RPG timing", "GRIDT": "input format (Z50 UI: 0x30006)", "GRTISIZE": "input area size (h в младших, v<<16)", "GRTDSTA": "start position on screen",
       "GRIPO": "input pixel byte order (M-8M 0x03000102, M-10V 0x03020100)", "GRSCCTL": "bank index for area 0 (multi-buffer)", "GRERCV": "bit0 = AXI error recovery enable", "GRISIZE": "per-area input size (area0..9)", "GRSA0": "area0 surface address, bank0.. (Z50 UI colour plane)",
       "GRSA": "area1..9 surface address", "GRASA": "area alpha-plane address (M-10V; Z50 UI alpha plane)", "GRHGA": "stride in bytes", "GRAHGA": "alpha stride (M-10V)", "GRDSTA": "per-area display position", "GRAREN": "area enable bitmask", "GRALP": "alpha level (0xff)", "GRBSL": "?", "GRBLINK": "blink",
       "GRRSZ0": "bit0 = bilinear enable", "GRRSZ1": "horizontal resize", "GRRSZ2": "vertical resize", "GRRSZ3": "? (0)", "LTBLASET": "table set (driver writes 0x333)", "GRTBLASET": "OSD table set"}
def sub(name):
    for k in sorted(SUB, key=len, reverse=True):
        if name.startswith(k) or name == k.strip():
            return SUB[k]
    return ""
rows = []
for m in re.finditer(r"DISP8M_APB_(MAIN|OUT|OSD0)_(\w+?)_OFS\s*=\s*DISP8M_APB_\1_OFS\s*\+\s*(0x[0-9a-fA-F]+)", txt):
    blk, name, off = m.group(1), m.group(2), int(m.group(3), 16)
    rows.append((blk, name, off))
print("| Блок | Регистр | Смещ. | Z50 OSD0-расклад | Z50 OSD1 (предпол.) | Что делает (по disp8m-fb.c / mlb_ipcu_fb.c) |")
print("|---|---|---|---|---|---|")
seen = set()
for blk, name, off in rows:
    if (blk, name) in seen: continue
    seen.add((blk, name))
    a0 = "0x%08X" % (Z[blk] + off)
    a1 = "0x%08X" % (Z[blk.replace("OSD0", "OSD1")] + off) if blk == "OSD0" else "—"
    print("| %s | %s | 0x%03X | %s | %s | %s |" % (blk, name, off, a0, a1, sub(name)))
print()
print("M-10V (mlb_ipcu_fb.c) GR offsets:", end=" ")
ipc_txt = open(ipc, encoding="utf-8", errors="replace").read()
g = re.findall(r"#define\s+DISP_GR(\w+?)_OFFSET\s+\(?(0x[0-9A-Fa-f]+)", ipc_txt)
print(", ".join("%s=0x%s" % (n, o[2:].upper()) for n, o in g))
print()
print("M-10V DCORE offsets:", end=" ")
d = re.findall(r"#define\s+DISP_DCORE_(\w+?)_OFFSET\s+\(?(0x[0-9A-Fa-f]+)", ipc_txt)
print(", ".join("%s=0x%s" % (n, o[2:].upper()) for n, o in d))
