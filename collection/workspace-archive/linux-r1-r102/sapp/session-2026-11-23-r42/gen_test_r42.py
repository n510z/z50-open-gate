"""Generate test_r42_cable.c: the real z50_usb_wait_cable from the r42 z50-stages.c on a mocked PHY/DWC3.
Usage: gen_test_r42.py <z50-stages.c> <out.c>"""
import re
import sys
from pathlib import Path

src = Path(sys.argv[1]).read_text(encoding='utf-8')
m = re.search(r'^static void z50_usb_wait_cable\(.*?^}\n', src, re.S | re.M)
assert m

HEAD = r'''#include <stdint.h>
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
'''

MAIN = r'''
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
'''

Path(sys.argv[2]).write_text(HEAD + m.group(0) + MAIN, encoding='utf-8', newline='\n')
print('written', sys.argv[2])
