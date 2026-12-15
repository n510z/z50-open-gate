"""Generate test_r44_matrix.c: the real r44 matrix (z50_usb_r44 and helpers), z50_usb_ramtest and z50_usb_dumpw from
z50-stages.c on a mocked register file. Usage: gen_test_r44.py <z50-stages.c> <out.c>"""
import re
import sys
from pathlib import Path

src = Path(sys.argv[1]).read_text(encoding='utf-8')


def grab(start, end):
    i = src.index(start)
    j = src.index(end, i)
    return src[i:j]


ramtest = grab('static bool z50_usb_ramtest(', 'static void z50_usb_ramfix(')
dumpw = grab('static void z50_usb_dumpw(', 'static void z50_usb_rampd6(')
r44 = grab('static int r44 = 1;', 'static int z50_usb_bringup(')
r44 = r44.replace('module_param(r44, int, 0644);', '')

HEAD = r'''#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdarg.h>
#include <assert.h>
#include <stdbool.h>
typedef uint32_t u32;
typedef uint8_t u8;
#define BIT(n) (1u << (n))
#define ARRAY_SIZE(a) (sizeof(a) / sizeof((a)[0]))
#define __iomem
#define dsb(x) do { } while (0)
#define udelay(x) do { } while (0)
#define mdelay(x) do { } while (0)
#define msleep(x) do { } while (0)
typedef int raw_spinlock_t;
static raw_spinlock_t klog_lock;
#define raw_spin_lock_irqsave(l, f) do { (void)(l); (f) = 0; } while (0)
#define raw_spin_unlock_irqrestore(l, f) do { (void)(l); (void)(f); } while (0)

/* sparse register file, pointers are physical addresses */
#define NREG 4096
static u32 ra[NREG], rv[NREG];
static int nreg;
static int alive_adr, alive_win, impl_280, aborting_exs;
static u32 exs40;
static const char *trigger;		/* "w:<hex addr>:<hex value>" write that turns the RAM on */
static int trig_adr, trig_win;
static u32 wlog_a[4096], wlog_v[4096];
static int nw;
static char logs[512][256];
static int nlog;

static int slot(u32 a, int make)
{
	for (int i = 0; i < nreg; i++)
		if (ra[i] == a)
			return i;
	if (!make)
		return -1;
	assert(nreg < NREG);
	ra[nreg] = a;
	rv[nreg] = 0;
	return nreg++;
}
static u32 peek(u32 a) { int i = slot(a, 0); return i < 0 ? 0 : rv[i]; }
static void poke(u32 a, u32 v) { rv[slot(a, 1)] = v; }

static u32 readl(const void *p)
{
	u32 a = (u32)(uintptr_t)p;
	if (a == 0x2aa0c400 && !alive_adr) return 0;
	if (a == 0x2aa10040 && !alive_win) return 0;
	if (a == 0x04281280 && !impl_280) return 0;
	if (a == 0x2b110040) return exs40;
	return peek(a);
}
static void writel(u32 v, void *p)
{
	u32 a = (u32)(uintptr_t)p;
	assert(nw < 4096);
	wlog_a[nw] = a; wlog_v[nw] = v; nw++;
	if (a == 0x2b110040) exs40 = v;
	poke(a, v);
	if (trigger) {
		u32 ta, tv;
		sscanf(trigger, "w:%x:%x", &ta, &tv);
		if (a == ta && v == tv) {
			alive_adr |= trig_adr;
			alive_win |= trig_win;
		}
	}
}
static void *ioremap(u32 pa, u32 len) { (void)len; return (void *)(uintptr_t)pa; }
static void iounmap(void *p) { (void)p; }
static void __iomem *z50_map(u32 pa) { return (void *)(uintptr_t)pa; }
static u32 z50_probe_readl(void __iomem *p, bool *ok)
{
	u32 a = (u32)(uintptr_t)p;
	*ok = !(aborting_exs && a >= 0x2b110000 && a < 0x2b111000);
	return *ok ? readl(p) : 0;
}
static void __iomem *gate = (void *)(uintptr_t)0x28000000;
static u32 gate_keep;
static void pr_notice(const char *fmt, ...)
{
	va_list ap;
	assert(nlog < 512);
	va_start(ap, fmt);
	vsnprintf(logs[nlog++], 256, fmt, ap);
	va_end(ap);
}
#define Z50_USB_STEP(fmt, ...) pr_notice("z50: usb: " fmt "\n", ##__VA_ARGS__)
'''

TAIL = r'''
static int count(const char *s) { int n = 0; for (int i = 0; i < nlog; i++) n += strstr(logs[i], s) != NULL; return n; }
static int writes_to(u32 a) { int n = 0; for (int i = 0; i < nw; i++) n += wlog_a[i] == a; return n; }
static int first_write(u32 a) { for (int i = 0; i < nw; i++) if (wlog_a[i] == a) return i; return -1; }

static void reset(void)
{
	nreg = nw = nlog = 0;
	alive_adr = alive_win = impl_280 = aborting_exs = 0;
	exs40 = 0; trigger = NULL; trig_adr = trig_win = 0; gate_keep = 0x8; r44 = 1;
	poke(0x2aa0c704, 0x00f00000);			/* DCTL: not running */
	poke(0x2aa0c70c, BIT(22));			/* DSTS: DEVCTRLHLT */
	poke(0x2aa0c408, 0x1000);
	poke(0x04281058, 0x61c80000);
	poke(0x0428105c, 1);
	poke(0x04281028, 0x310041d0);
	poke(0x0428103c, 0x0f0f0000);
	poke(0x2aa20800, 2);
	poke(0x2aa20000, 0x403);
}

int main(void)
{
	void *core = (void *)(uintptr_t)0x2aa0c000, *glue = (void *)(uintptr_t)0x2aa20000;

	/* 1: nothing helps - every step once, in order, stock values reached */
	reset();
	z50_usb_r44(core, glue);
	assert(peek(0x04281058) == 0x20000000 && peek(0x0428105c) == 0);	/* = stock after boot */
	assert(peek(0x04281028) == 0x31004110);				/* = stock */
	assert(writes_to(0x04281058) == 5 && writes_to(0x0428105c) == 1 && writes_to(0x04281028) == 2);
	assert(wlog_v[first_write(0x04281028)] == 0x31004190);		/* mask bit 6 first, then isolation bit 7 */
	assert(peek(0x2aa20800) == 0);
	assert(writes_to(0x04281280) == 2 && peek(0x04281280) == 0);		/* written 1, read 0, put back 0 */
	assert(writes_to(0x04281290) == 0 && writes_to(0x04281284) == 0);
	assert(writes_to(0x2b110040) == 0);					/* reads 0: nothing to clear */
	assert(gate_keep == 0xf8 && writes_to(0x28000000) == 4);
	assert(writes_to(0x0428113c) == 3);
	{
		int k = 0; u32 want[] = { BIT(1), BIT(4), BIT(6) };
		for (int i = 0; i < nw; i++) if (wlog_a[i] == 0x0428113c) assert(wlog_v[i] == want[k++]);
	}
	assert(count("r44 FIX FOUND") == 0 && count("no step made") == 1);
	assert(peek(0x2aa0c400) == 0 && readl((void *)(uintptr_t)0x2aa10040) == 0);
	/* event address restored after every test, the window too */
	{
		int tests = count("r44 after ");
		assert(tests == 1 + 5 + 1 + 1 + 1 + 1 + 4 + 3);
	}
	/* the RAM_PD order: 19, 22, 23, 24, 30 */
	{
		u32 seq[5], k = 0, v = 0x61c80000;
		for (int i = 0; i < nw; i++) if (wlog_a[i] == 0x04281058) seq[k++] = wlog_v[i];
		u8 bits[] = { 19, 22, 23, 24, 30 };
		for (k = 0; k < 5; k++) { v &= ~BIT(bits[k]); assert(seq[k] == v); }
	}

	/* 2: the event address holds after RAM_PD bit 23: the matrix stops there and keeps the state */
	reset();
	trigger = "w:04281058:61000000"; trig_adr = 1;	/* 0x61c80000 & ~(19,22,23) */
	z50_usb_r44(core, glue);
	assert(count("r44 FIX FOUND: RAM_PD 0x58 bit 23 clear") == 1);
	assert(peek(0x04281058) == 0x61000000 && writes_to(0x04281058) == 3);
	assert(writes_to(0x04281028) == 0 && writes_to(0x28000000) == 0 && writes_to(0x0428113c) == 0);

	/* 3: only the SRAM window comes alive after the domain step */
	reset();
	trigger = "w:04281028:31004110"; trig_win = 1;
	z50_usb_r44(core, glue);
	assert(count("r44 FIX FOUND: domain 0x04281028 bits 6/7 on") == 1);
	assert(count("SRAM holds") == 1 && writes_to(0x2aa20800) == 0);

	/* 4: 0x04281280 implemented (reads back): GR III RFC_CTL and RCTL follow */
	reset();
	impl_280 = 1;
	poke(0x04281280, 0);
	z50_usb_r44(core, glue);
	assert(peek(0x04281280) == 1 && peek(0x04281290) == 1 && peek(0x04281284) == 0x101);

	/* 5: M8M EXS RAM_PD reads bits 5-7 set: cleared; aborting EXS page: nothing written */
	reset();
	exs40 = 0xe3;
	z50_usb_r44(core, glue);
	assert(exs40 == 0x03 && writes_to(0x2b110040) == 1);
	reset();
	exs40 = 0xe3;
	aborting_exs = 1;
	z50_usb_r44(core, glue);
	assert(writes_to(0x2b110040) == 0 && count("abort at") >= 1);

	/* 6: already alive: baseline ends it, nothing written */
	reset();
	alive_adr = 1;
	z50_usb_r44(core, glue);
	assert(count("r44 FIX FOUND: nothing (r44 baseline)") == 1 && writes_to(0x04281058) == 0);

	/* 7: r44=0: no access at all */
	reset();
	r44 = 0;
	z50_usb_r44(core, glue);
	assert(nw == 0 && count("matrix off") == 1);

	puts("PASS r44 matrix: order, stock end values, stop at the first holding step, CKCTL only if implemented, EXS only if readable, r44=0 inert");
	return 0;
}
'''
Path(sys.argv[2]).write_text(HEAD + ramtest + dumpw + r44 + TAIL, encoding='utf-8', newline='\n')
print('written', sys.argv[2])
