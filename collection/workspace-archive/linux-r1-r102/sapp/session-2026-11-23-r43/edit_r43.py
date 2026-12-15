"""r43: z50-stages.c = r42 with cable_wait 0 + rewrite of the dwc3 event buffer address while the link runs.
Exact replacements, each must match once. The dwc3 side (core.c stores evt->dma/len) is dwc3-z50-r43.py."""
import hashlib
import sys
from pathlib import Path

SRC = Path(r'Z:\proshivka\линукс\kernel\src\arch\arm\mach-milbeaut\z50-stages.c')
OUT = Path(sys.argv[1])
R42_SHA = '4d6ffd3f63532bee39b145f89dbbe6b62dc9350829cf9ad3026c3ff80d255c78'

text = SRC.read_text(encoding='utf-8')
assert hashlib.sha256(SRC.read_bytes()).hexdigest() == R42_SHA, 'z50-stages.c is not the r42 source'

LOOP_OLD = '''		for (t = 0; t <= 120; t += t < 20 ? 1 : 5) {
			pr_notice("z50: usb: t+%us: DSTS %#x DCTL %#x GEVNTCOUNT %#x GEVNTSIZ %#x irq %d count %u kicks %u\\n",
				  t, readl(core + 0x70c), readl(core + 0x704), readl(core + 0x40c), readl(core + 0x408),
				  virq, virq > 0 ? kstat_irqs_usr(virq) : 0, usb_kicks);
'''
LOOP_NEW = '''		unsigned int rewrites = 0;
		bool held = false;

		for (t = 0; t <= 240; t += t < 60 ? 1 : 5) {
			u32 st = readl(phy + 0x88), adr = readl(core + 0x400);

			/* r43: link running (0x2aa31108 bit 4 clear, 0x40 as stock with USB up) and no event address */
			if (!(st & BIT(4)) && !adr && z50_dwc3_ev_pa && rewrites < 20) {
				writel(z50_dwc3_ev_pa, core + 0x400);
				writel(0, core + 0x404);
				rewrites++;
				adr = readl(core + 0x400);
				pr_notice("z50: usb: r43 rewrite %u at t+%us: GEVNTADR <- %#x reads %#x:%#x SIZ %#x GEVNTCOUNT %#x DSTS %#x\\n",
					  rewrites, t, z50_dwc3_ev_pa, readl(core + 0x404), adr, readl(core + 0x408),
					  readl(core + 0x40c), readl(core + 0x70c));
			}
			if (adr && !held) {
				held = true;
				pr_notice("z50: usb: r43 GEVNTADR HOLDS %#x at t+%us (0x2aa31108 %#x, rewrites %u)\\n",
					  adr, t, st, rewrites);
			}
			pr_notice("z50: usb: t+%us: DSTS %#x DCTL %#x GEVNTCOUNT %#x GEVNTSIZ %#x ADR %#x phy %#x irq %d count %u kicks %u\\n",
				  t, readl(core + 0x70c), readl(core + 0x704), readl(core + 0x40c), readl(core + 0x408), adr, st,
				  virq, virq > 0 ? kstat_irqs_usr(virq) : 0, usb_kicks);
'''
LOOP_SLEEP_OLD = '''			msleep(t < 20 ? 1000 : 5000);
'''
LOOP_SLEEP_NEW = '''			msleep(t < 60 ? 1000 : 5000);
'''
GLOBALS = '''/* r43: the dwc3 event buffer (drivers/usb/dwc3/core.c dwc3_event_buffers_setup stores it; z50 patch) */
u32 z50_dwc3_ev_pa, z50_dwc3_ev_len;

'''
EDITS = [
    ('static int cable_wait = 600;\t/* seconds; 0 = do not wait */\n',
     '/* r43: 0 - r42 waited 350 s with the cable in and bit 4 stayed set (run42): it is not a cable flag */\n'
     'static int cable_wait;\t\t/* seconds; 0 = do not wait */\n'),
    ('#define Z50_USB_SPI\t236\n', GLOBALS + '#define Z50_USB_SPI\t236\n'),
    (LOOP_OLD, LOOP_NEW),
    (LOOP_SLEEP_OLD, LOOP_SLEEP_NEW),
]
for old, new in EDITS:
    n = text.count(old)
    assert n == 1, f'{n} matches for {old[:60]!r}'
    text = text.replace(old, new)
OUT.write_text(text, encoding='utf-8', newline='\n')
print('r43 source', hashlib.sha256(OUT.read_bytes()).hexdigest())
