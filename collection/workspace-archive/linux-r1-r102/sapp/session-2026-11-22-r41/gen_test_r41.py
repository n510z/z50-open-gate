"""Generate test_r41_rampd6.c: the real z50_usb_rampd6 / z50_usb_rampd from the r41 z50-stages.c on mocked MMIO.
Usage: gen_test_r41.py <z50-stages.c> <out.c>"""
import re
import sys
from pathlib import Path

src = Path(sys.argv[1]).read_text(encoding='utf-8')


def function(name):
    m = re.search(r'^static void ' + name + r'\(.*?^}\n', src, re.S | re.M)
    assert m, name
    return m.group(0)


HEAD = r'''#include <stdint.h>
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
'''

MAIN = r'''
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
'''

Path(sys.argv[2]).write_text(HEAD + function('z50_usb_rampd6') + '\n' + function('z50_usb_rampd') + MAIN,
                             encoding='utf-8', newline='\n')
print('written', sys.argv[2])
