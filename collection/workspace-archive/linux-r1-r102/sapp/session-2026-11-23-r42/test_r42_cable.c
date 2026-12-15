#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include <stdbool.h>
#define __iomem
#define BIT(n) (1u << (n))
typedef uint32_t u32;
static u32 core[0x800 / 4], phy[0x100 / 4];
static int plug_at, reads, sleeps_ms, ramtests, steps;
static char last_step[300];
static u32 readl(void *p) {
	if ((u32 *)p == &phy[0x88 / 4]) {                    /* 0x2aa31108: 0x50 until the cable, then 0x40 */
		reads++;
		return reads > plug_at ? 0x40 : 0x50;
	}
	assert(((u32 *)p >= core && (u32 *)p < core + 0x200) || ((u32 *)p >= phy && (u32 *)p < phy + 0x40));
	return *(u32 *)p;
}
static void msleep(int ms) { sleeps_ms += ms; }
static bool z50_usb_ramtest(void __iomem *c, const char *what) { (void)c; assert(strstr(what, "r42")); ramtests++; return false; }
#define pr_notice(...) ((void)0)
#define Z50_USB_STEP(fmt, ...) do { snprintf(last_step, sizeof last_step, fmt, ##__VA_ARGS__); steps++; } while (0)
static int cable_wait = 600;
static void z50_usb_wait_cable(void __iomem *core, void __iomem *phy)
{
	u32 st = readl(phy + 0x88), limit = cable_wait > 0 ? cable_wait * 10 : 0, t;

	Z50_USB_STEP("r42: PHY status 0x2aa31108 %#x (bit 4 set = no cable) DSTS %#x; waiting up to %u s for the USB cable",
		     st, readl(core + 0x70c), limit / 10);
	for (t = 0; (st & BIT(4)) && t < limit; t++) {
		msleep(100);
		st = readl(phy + 0x88);
		if (t % 100 == 99)
			pr_notice("z50: usb: r42: no cable after %u s: 0x2aa31108 %#x DSTS %#x\n",
				  (t + 1) / 10, st, readl(core + 0x70c));
	}
	msleep(500);
	Z50_USB_STEP("r42: %s after %u.%u s: 0x2aa31108 %#x DSTS %#x GEVNTADR %#x:%#x",
		     st & BIT(4) ? "NO CABLE, going on" : "cable present", t / 10, t % 10,
		     readl(phy + 0x88), readl(core + 0x70c), readl(core + 0x404), readl(core + 0x400));
	z50_usb_ramtest(core, "r42 after cable");
}

static void run(int wait, int plug) {
	memset(core, 0, sizeof core); memset(phy, 0, sizeof phy);
	core[0x70c / 4] = 0x00d33934;
	cable_wait = wait; plug_at = plug; reads = sleeps_ms = ramtests = steps = 0;
	z50_usb_wait_cable(core, phy);
	assert(ramtests == 1 && steps == 2);
}

int main(void) {
	run(600, 50);                                         /* cable at the 50th poll (5 s): leaves at once, reports it */
	assert(strstr(last_step, "cable present after 5.0 s") && strstr(last_step, "0x2aa31108 0x40"));
	assert(sleeps_ms == 5000 + 500);
	run(600, 0);                                          /* cable already in: no wait */
	assert(strstr(last_step, "cable present after 0.0 s") && sleeps_ms == 500);
	run(2, 1000000);                                      /* no cable: gives up after cable_wait seconds */
	assert(strstr(last_step, "NO CABLE, going on after 2.0 s") && sleeps_ms == 2000 + 500);
	run(0, 1000000);                                      /* cable_wait=0: r41 behaviour, no wait */
	assert(strstr(last_step, "NO CABLE, going on after 0.0 s") && sleeps_ms == 500);
	run(-5, 1000000);
	assert(sleeps_ms == 500);
	puts("PASS r42 cable wait: leaves when 0x2aa31108 bit 4 clears, gives up after cable_wait s, 0 = no wait; one address test after");
	return 0;
}
