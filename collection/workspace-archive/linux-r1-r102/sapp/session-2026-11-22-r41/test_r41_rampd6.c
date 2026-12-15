#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#define __iomem
#define BIT(n) (1u << (n))
#define dsb(x) ((void)0)
typedef uint32_t u32;
static u32 sys0[64], sys1[64];          /* 0x04280000 and 0x04281000 pages (first 0x100 bytes) */
static struct { u32 pa, v; } wr[16];
static int nwr, nsteps, nmap, nunmap;
static char steps[16][200];
static u32 pa_of(void *p) {
	if ((u32 *)p >= sys0 && (u32 *)p < sys0 + 64) return 0x04280000 + (u32)((char *)p - (char *)sys0);
	if ((u32 *)p >= sys1 && (u32 *)p < sys1 + 64) return 0x04281000 + (u32)((char *)p - (char *)sys1);
	assert(!"access outside the two mapped pages");
	return 0;
}
static u32 readl(void *p) { pa_of(p); return *(u32 *)p; }
static void writel(u32 v, void *p) { wr[nwr].pa = pa_of(p); wr[nwr++].v = v; *(u32 *)p = v; }
static void *ioremap(u32 pa, u32 len) {
	assert(len <= 0x100);
	nmap++;
	return pa == 0x04280000 ? (void *)sys0 : pa == 0x04281000 ? (void *)sys1 : NULL;
}
static void iounmap(void *p) { (void)p; nunmap++; }
static void mdelay(int ms) { (void)ms; }
static void udelay(int us) { (void)us; }
#define Z50_USB_STEP(fmt, ...) do { snprintf(steps[nsteps++], 200, fmt, ##__VA_ARGS__); } while (0)
static int rampd, rampd6 = 1;
static void z50_usb_rampd6(void __iomem *pd)
{
	void __iomem *cs = ioremap(0x04280000, 0x100);
	u32 v;

	if (!cs)
		return;
	v = readl(cs + 0x24);
	Z50_USB_STEP("r41: RAM_PD 0x58 %#x 0x5c %#x, 0x04280024 %#x; next: 0x04280024 = 1 (EG FUN_104e1808)",
		     readl(pd + 0x58), readl(pd + 0x5c), v);
	if (v != 1) {
		writel(1, cs + 0x24);
		dsb(sy);
	}
	mdelay(2);
	Z50_USB_STEP("r41: 0x04280024 %#x; next: clear RAM_PD 0x58 bit 6 only", readl(cs + 0x24));
	writel(readl(pd + 0x58) & ~BIT(6), pd + 0x58);
	dsb(sy);
	udelay(100);
	mdelay(5);
	Z50_USB_STEP("r41: RAM_PD now 0x58 %#x 0x5c %#x", readl(pd + 0x58), readl(pd + 0x5c));
	iounmap(cs);
}

static void z50_usb_rampd(void)
{
	void __iomem *pd = ioremap(0x04281000, 0x100);
	u32 a, b;

	if (!pd)
		return;
	a = readl(pd + 0x58);
	b = readl(pd + 0x5c);
	if (!rampd) {
		Z50_USB_STEP("r25: RAM_PD 0x04281058 %#x 0x0428105c %#x left alone (rampd=0)", a, b);
		if (rampd6)
			z50_usb_rampd6(pd);
		iounmap(pd);
		return;
	}
	Z50_USB_STEP("r25: RAM_PD 0x04281058 %#x 0x0428105c %#x; next: clear both (stock 0 = all SRAM powered)", a, b);
	writel(0, pd + 0x58);
	writel(0, pd + 0x5c);
	dsb(sy);
	udelay(100);
	mdelay(5);
	Z50_USB_STEP("r25: RAM_PD now 0x04281058 %#x 0x0428105c %#x", readl(pd + 0x58), readl(pd + 0x5c));
	iounmap(pd);
}

static void run(int pd_mode, int bit6_mode, u32 v24, u32 v58, u32 v5c) {
	memset(sys0, 0, sizeof sys0); memset(sys1, 0, sizeof sys1);
	nwr = nsteps = nmap = nunmap = 0;
	rampd = pd_mode; rampd6 = bit6_mode;
	sys0[0x24 / 4] = v24; sys1[0x58 / 4] = v58; sys1[0x5c / 4] = v5c;
	z50_usb_rampd();
	assert(nmap == nunmap);
}

int main(void) {
	/* r41 default: SAPP state, 0x04280024 already 1 (r36 loader words): one write, bit 6 only */
	run(0, 1, 1, 0x61c80040, 1);
	assert(nwr == 1 && wr[0].pa == 0x04281058 && wr[0].v == 0x61c80000);
	assert(sys1[0x5c / 4] == 1 && sys0[0x24 / 4] == 1);
	assert(nsteps == 4 && strstr(steps[1], "0x58 0x61c80040") && strstr(steps[2], "bit 6 only") &&
	       strstr(steps[3], "now 0x58 0x61c80000 0x5c 0x1"));
	/* 0x04280024 not 1: written first (EG FUN_104e1808 order), then bit 6 */
	run(0, 1, 0, 0x61c80040, 1);
	assert(nwr == 2 && wr[0].pa == 0x04280024 && wr[0].v == 1 && wr[1].pa == 0x04281058 && wr[1].v == 0x61c80000);
	/* bit 6 already clear: the same value written back, nothing else */
	run(0, 1, 1, 0x20000000, 0);
	assert(nwr == 1 && wr[0].v == 0x20000000);
	/* rampd6=0 on the command line: r40 behaviour, no write at all */
	run(0, 0, 0, 0x61c80040, 1);
	assert(nwr == 0 && nsteps == 1);
	/* old rampd=1 path unchanged (full clear, not used) */
	run(1, 1, 1, 0x61c80040, 1);
	assert(nwr == 2 && wr[0].pa == 0x04281058 && wr[0].v == 0 && wr[1].pa == 0x0428105c && wr[1].v == 0);
	puts("PASS r41 rampd6: only 0x04280024 (when not 1) and RAM_PD 0x58 bit 6; 0x5c untouched; rampd6=0 = r40");
	return 0;
}
