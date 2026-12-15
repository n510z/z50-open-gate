"""r43: drivers/usb/dwc3/core.c - after the z50 event buffer loop, store evt->dma/length for the z50 monitor
(arch/arm/mach-milbeaut/z50-stages.c rewrites GEVNTADR when the link runs). Idempotent."""
import sys

p = sys.argv[1]
c = open(p).read()
old = """			 dwc3_readl(dwc->regs, DWC3_DCTL));
	}
"""
new = """			 dwc3_readl(dwc->regs, DWC3_DCTL));
	}
	{
		/* z50 r43: the monitor in z50-stages.c rewrites the address once the link runs */
		extern u32 z50_dwc3_ev_pa, z50_dwc3_ev_len;

		z50_dwc3_ev_pa = lower_32_bits(evt->dma);
		z50_dwc3_ev_len = evt->length;
	}
"""
if 'z50 r43' not in c:
    assert c.count(old) == 1, c.count(old)
    c = c.replace(old, new)
    open(p, 'w').write(c)
print('dwc3 core r43 ok')
