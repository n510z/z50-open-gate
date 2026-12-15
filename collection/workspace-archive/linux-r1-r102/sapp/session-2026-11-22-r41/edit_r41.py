"""r41: z50-stages.c = r40 + RAM_PD bit 6 only (USBTRACE3 camera run 2). Exact replacements, each must match once."""
import hashlib
import sys
from pathlib import Path

SRC = Path(r'Z:\proshivka\линукс\kernel\src\arch\arm\mach-milbeaut\z50-stages.c')
OUT = Path(sys.argv[1])
R40_SHA = 'cce31cbca01b79ccdf8e5b75a13a696d789a3dee7273d5590fe71855181a7abc'
NL = chr(92) + 'n'

text = SRC.read_text(encoding='utf-8')
assert hashlib.sha256(SRC.read_bytes()).hexdigest() == R40_SHA, 'z50-stages.c is not the r40 source'

EDITS = [
    ('static int rampd; /* r40: default off; full RAM_PD clear hung r29/r36. */\n'
     'module_param(rampd, int, 0644);\n',
     'static int rampd; /* r40: default off; full RAM_PD clear hung r29/r36. */\n'
     'module_param(rampd, int, 0644);\n'
     '/* r41: USBTRACE3 camera run 2 (usbtrace/camera-runs/run2-usbtrace3-*): stock clears RAM_PD bits one by one at\n'
     ' * boot and does not touch them at USB init (0x58 = 0x20000000, 0x5c = 0, GEVNTADR powered). Every bit SAPP leaves\n'
     ' * set belongs to a non-USB block except bit 6, which EG FUN_104e1808 clears after 0x04280024 = 1 and one tick.\n'
     ' * Only that bit, read-modify-write as EG 0x101d95d2; rampd6=0 on the command line turns it off. */\n'
     'static int rampd6 = 1;\n'
     'module_param(rampd6, int, 0644);\n'),
    ('static void z50_usb_rampd(void)\n{\n',
     'static void z50_usb_rampd6(void __iomem *pd)\n'
     '{\n'
     '\tvoid __iomem *cs = ioremap(0x04280000, 0x100);\n'
     '\tu32 v;\n'
     '\n'
     '\tif (!cs)\n'
     '\t\treturn;\n'
     '\tv = readl(cs + 0x24);\n'
     '\tZ50_USB_STEP("r41: RAM_PD 0x58 %#x 0x5c %#x, 0x04280024 %#x; next: 0x04280024 = 1 (EG FUN_104e1808)",\n'
     '\t\t     readl(pd + 0x58), readl(pd + 0x5c), v);\n'
     '\tif (v != 1) {\n'
     '\t\twritel(1, cs + 0x24);\n'
     '\t\tdsb(sy);\n'
     '\t}\n'
     '\tmdelay(2);\n'
     '\tZ50_USB_STEP("r41: 0x04280024 %#x; next: clear RAM_PD 0x58 bit 6 only", readl(cs + 0x24));\n'
     '\twritel(readl(pd + 0x58) & ~BIT(6), pd + 0x58);\n'
     '\tdsb(sy);\n'
     '\tudelay(100);\n'
     '\tmdelay(5);\n'
     '\tZ50_USB_STEP("r41: RAM_PD now 0x58 %#x 0x5c %#x", readl(pd + 0x58), readl(pd + 0x5c));\n'
     '\tiounmap(cs);\n'
     '}\n'
     '\n'
     'static void z50_usb_rampd(void)\n{\n'),
    ('\t\tZ50_USB_STEP("r25: RAM_PD 0x04281058 %#x 0x0428105c %#x left alone (rampd=0)", a, b);\n'
     '\t\tiounmap(pd);\n',
     '\t\tZ50_USB_STEP("r25: RAM_PD 0x04281058 %#x 0x0428105c %#x left alone (rampd=0)", a, b);\n'
     '\t\tif (rampd6)\n'
     '\t\t\tz50_usb_rampd6(pd);\n'
     '\t\tiounmap(pd);\n'),
    ('\tz50_usb_ramtest(core, "r40 before driver");\n',
     '\tz50_usb_ramtest(core, "r40 before driver");\n'
     '\tZ50_USB_STEP("r41 before driver: RAM_PD 0x58 %#x 0x5c %#x GEVNTADR %#x:%#x",\n'
     '\t\t     readl(pd_r41 + 0x58), readl(pd_r41 + 0x5c), readl(core + 0x404), readl(core + 0x400));\n'),
    ('\tpin = z50_map(0x0428101c);\n',
     '\tpin = z50_map(0x0428101c);\n'
     '\tpd_r41 = z50_map(0x04281000);\n'),
    ('\tif (!glue || !rst || !phy || !core || !exiu || !pin) {\n',
     '\tif (!glue || !rst || !phy || !core || !exiu || !pin || !pd_r41) {\n'),
    ('\tvoid __iomem *glue, *rst, *phy, *core, *exiu, *pin;\n',
     '\tvoid __iomem *glue, *rst, *phy, *core, *exiu, *pin, *pd_r41;\n'),
]
for old, new in EDITS:
    n = text.count(old)
    assert n == 1, f'{n} matches for {old[:60]!r}'
    text = text.replace(old, new)
assert NL not in ''.join(new for _, new in EDITS)   # no C escapes were needed
OUT.write_text(text, encoding='utf-8', newline='\n')
print('r41 source', hashlib.sha256(OUT.read_bytes()).hexdigest())
