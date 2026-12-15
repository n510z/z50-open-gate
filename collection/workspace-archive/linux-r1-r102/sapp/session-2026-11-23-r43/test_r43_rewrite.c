#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include <stdbool.h>
#define BIT(n) (1u << (n))
typedef uint32_t u32;
static u32 core_mem[0x800 / 4], phy_mem[0x100 / 4];
static char *const core = (char *)core_mem, *const phy = (char *)phy_mem;
#define REG(a) (core_mem[(a) / 4])
static int link_up, ram_alive, nlog, writes_adr;
static char logs[128][300];
u32 z50_dwc3_ev_pa, z50_dwc3_ev_len;
static unsigned int usb_kicks;
static u32 readl(void *p) {
	if ((char *)p == phy + 0x88) return link_up ? 0x40 : 0x50;
	return *(u32 *)p;
}
static void writel(u32 v, void *p) {
	assert((char *)p == core + 0x400 || (char *)p == core + 0x404);   /* only GEVNTADR LO/HI */
	if ((char *)p == core + 0x400) writes_adr++;
	if (ram_alive || v == 0) *(u32 *)p = v;                                     /* dead RAM drops the write */
}
static unsigned int kstat_irqs_usr(int irq) { (void)irq; return 0; }
#define pr_notice(...) do { assert(nlog < 128); snprintf(logs[nlog++], 300, __VA_ARGS__); } while (0)

static void step(unsigned int t, unsigned int *rewrites_p, bool *held_p, int virq) {
	unsigned int rewrites = *rewrites_p;
	bool held = *held_p;
			u32 st = readl(phy + 0x88), adr = readl(core + 0x400);

			/* r43: link running (0x2aa31108 bit 4 clear, 0x40 as stock with USB up) and no event address */
			if (!(st & BIT(4)) && !adr && z50_dwc3_ev_pa && rewrites < 20) {
				writel(z50_dwc3_ev_pa, core + 0x400);
				writel(0, core + 0x404);
				rewrites++;
				adr = readl(core + 0x400);
				pr_notice("z50: usb: r43 rewrite %u at t+%us: GEVNTADR <- %#x reads %#x:%#x SIZ %#x GEVNTCOUNT %#x DSTS %#x\n",
					  rewrites, t, z50_dwc3_ev_pa, readl(core + 0x404), adr, readl(core + 0x408),
					  readl(core + 0x40c), readl(core + 0x70c));
			}
			if (adr && !held) {
				held = true;
				pr_notice("z50: usb: r43 GEVNTADR HOLDS %#x at t+%us (0x2aa31108 %#x, rewrites %u)\n",
					  adr, t, st, rewrites);
			}
			pr_notice("z50: usb: t+%us: DSTS %#x DCTL %#x GEVNTCOUNT %#x GEVNTSIZ %#x ADR %#x phy %#x irq %d count %u kicks %u\n",
				  t, readl(core + 0x70c), readl(core + 0x704), readl(core + 0x40c), readl(core + 0x408), adr, st,
				  virq, virq > 0 ? kstat_irqs_usr(virq) : 0, usb_kicks);
	*rewrites_p = rewrites; *held_p = held;
}

static int count(const char *s) { int n = 0; for (int i = 0; i < nlog; i++) n += strstr(logs[i], s) != NULL; return n; }

static void reset(void) { memset(core_mem, 0, sizeof core_mem); nlog = writes_adr = 0; REG(0x408) = 0x1000; }

int main(void) {
	unsigned int rw; bool held;
	/* link down: nothing written, one t+ line per second */
	reset(); rw = 0; held = false; z50_dwc3_ev_pa = 0xa0936000; link_up = 0; ram_alive = 1;
	for (unsigned t = 0; t < 5; t++) step(t, &rw, &held, 29);
	assert(writes_adr == 0 && rw == 0 && count("t+") == 5);
	/* link up, RAM alive: one rewrite, then HOLDS once, no more writes */
	link_up = 1;
	for (unsigned t = 5; t < 10; t++) step(t, &rw, &held, 29);
	assert(writes_adr == 1 && rw == 1 && REG(0x400) == 0xa0936000 && count("HOLDS 0xa0936000") == 1);
	assert(count("r43 rewrite 1 at t+5s: GEVNTADR <- 0xa0936000 reads ") == 1 && count(":0xa0936000 SIZ") == 1);   /* glibc prints %#x of 0 as 0, printk as 0x0 */
	/* link up, RAM dead: at most 20 rewrites, never HOLDS */
	reset(); rw = 0; held = false; link_up = 1; ram_alive = 0;
	for (unsigned t = 0; t < 60; t++) step(t, &rw, &held, 29);
	assert(rw == 20 && writes_adr == 20 && count("HOLDS") == 0 && count("r43 rewrite 20 ") == 1);
	/* no buffer recorded by dwc3 yet: no write */
	reset(); rw = 0; held = false; z50_dwc3_ev_pa = 0; ram_alive = 1;
	for (unsigned t = 0; t < 3; t++) step(t, &rw, &held, 29);
	assert(writes_adr == 0);
	/* address already set by the driver: only the HOLDS line, no write */
	reset(); rw = 0; held = false; z50_dwc3_ev_pa = 0xa0936000; REG(0x400) = 0xa0936000;
	for (unsigned t = 0; t < 3; t++) step(t, &rw, &held, 29);
	assert(writes_adr == 0 && count("HOLDS") == 1);
	puts("PASS r43 rewrite: only with link running + address 0 + buffer known; <= 20 tries; HOLDS logged once; only GEVNTADR LO/HI written");
	return 0;
}
