"""r42: z50-stages.c = r41 + wait for the USB cable (PHY status 0x2aa31108 bit 4) before CSFTRST, the event
address test and the dwc3 controller. Exact replacements, each must match once."""
import hashlib
import sys
from pathlib import Path

SRC = Path(r'Z:\proshivka\линукс\kernel\src\arch\arm\mach-milbeaut\z50-stages.c')
OUT = Path(sys.argv[1])
R41_SHA = '0b20b852feea1ec205f1cde4fc5221b53a1f0df0b2f83c74fa853fe635978a19'

text = SRC.read_text(encoding='utf-8')
assert hashlib.sha256(SRC.read_bytes()).hexdigest() == R41_SHA, 'z50-stages.c is not the r41 source'

WAIT = '''/* r42 (doc mv10/docs/41 section 10.6): 0x2aa31108 is a PHY status the firmware never writes; bit 4 is set
 * without the cable (stock USBCLK 1: 0x50, GEVNTADR 0 like SAPP) and clear with it (stock USB up: 0x40).
 * r41 tested the event address at 52 s with 0x50 and the cable came later (0x40 at 120 s, GEVNTADR still 0).
 * Stock initialises the USB core only after the cable: wait for it before CSFTRST, the address test and dwc3. */
static int cable_wait = 600;	/* seconds; 0 = do not wait */
module_param(cable_wait, int, 0644);

static void z50_usb_wait_cable(void __iomem *core, void __iomem *phy)
{
	u32 st = readl(phy + 0x88), limit = cable_wait > 0 ? cable_wait * 10 : 0, t;

	Z50_USB_STEP("r42: PHY status 0x2aa31108 %#x (bit 4 set = no cable) DSTS %#x; waiting up to %u s for the USB cable",
		     st, readl(core + 0x70c), limit / 10);
	for (t = 0; (st & BIT(4)) && t < limit; t++) {
		msleep(100);
		st = readl(phy + 0x88);
		if (t % 100 == 99)
			pr_notice("z50: usb: r42: no cable after %u s: 0x2aa31108 %#x DSTS %#x\\n",
				  (t + 1) / 10, st, readl(core + 0x70c));
	}
	msleep(500);
	Z50_USB_STEP("r42: %s after %u.%u s: 0x2aa31108 %#x DSTS %#x GEVNTADR %#x:%#x",
		     st & BIT(4) ? "NO CABLE, going on" : "cable present", t / 10, t % 10,
		     readl(phy + 0x88), readl(core + 0x70c), readl(core + 0x404), readl(core + 0x400));
	z50_usb_ramtest(core, "r42 after cable");
}

'''

EDITS = [
    ('/* r40: removed TG probe: run39 ended on its unrelated powered-off MMIO read. */\n',
     '/* r40: removed TG probe: run39 ended on its unrelated powered-off MMIO read. */\n\n' + WAIT),
    ('\t\tZ50_USB_STEP("no DWC3 ID, USB stays off");\n\t\treturn 0;\n\t}\n\tz50_usb_r29(core, glue, phy);\n',
     '\t\tZ50_USB_STEP("no DWC3 ID, USB stays off");\n\t\treturn 0;\n\t}\n'
     '\tz50_usb_wait_cable(core, phy);\n\tz50_usb_r29(core, glue, phy);\n'),
]
for old, new in EDITS:
    n = text.count(old)
    assert n == 1, f'{n} matches for {old[:60]!r}'
    text = text.replace(old, new)
OUT.write_text(text, encoding='utf-8', newline='\n')
print('r42 source', hashlib.sha256(OUT.read_bytes()).hexdigest())
