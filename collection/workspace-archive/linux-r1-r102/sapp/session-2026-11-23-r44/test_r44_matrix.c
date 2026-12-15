#include <stdint.h>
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
static bool z50_usb_ramtest(void __iomem *core, const char *what)
{
	static const u32 addresses[] = { 0xa0001000, 0xc95c8c00, 0x00001000 };
	u32 lo, hi, size, i, got;
	bool accepted = false;

	if ((readl(core + 0x704) & BIT(31)) || !(readl(core + 0x70c) & BIT(22))) {
		pr_notice("z50: usb: r40 addrtest %s SKIP: controller not halted\n", what);
		return false;
	}
	lo = readl(core + 0x400);
	hi = readl(core + 0x404);
	size = readl(core + 0x408);
	/* Zero event size and mask interrupt while temporary patterns are present. */
	writel(BIT(31), core + 0x408);
	writel(0, core + 0x404);
	for (i = 0; i < ARRAY_SIZE(addresses); i++) {
		writel(addresses[i], core + 0x400);
		got = readl(core + 0x400);
		pr_notice("z50: usb: r40 addrtest %s wrote %#x read %#x SIZ %#x\n",
			what, addresses[i], got, readl(core + 0x408));
		accepted |= got == addresses[i];
	}
	writel(hi, core + 0x404);
	writel(lo, core + 0x400);
	writel(size, core + 0x408);
	pr_notice("z50: usb: r40 addrtest restored ADR %#x:%#x SIZ %#x\n",
		readl(core + 0x404), readl(core + 0x400), readl(core + 0x408));
	return accepted;
}

static void z50_usb_dumpw(const char *what, u32 pa, u32 len)
{
	void __iomem *p = ioremap(pa, len);
	u32 i, j, w[8];
	bool ok = true;

	if (!p)
		return;
	for (i = 0; i < len && ok; i += 0x20) {
		u32 nz = 0;

		for (j = 0; j < 8; j++) {
			w[j] = z50_probe_readl(p + i + 4 * j, &ok);
			if (!ok)
				break;
			nz |= w[j];
		}
		if (!ok)
			pr_notice("z50: usb: r25 %s %08x: abort at +%#x\n", what, pa + i, 4 * j);
		else if (nz)
			pr_notice("z50: usb: r25 %s %08x: %08x %08x %08x %08x %08x %08x %08x %08x\n", what, pa + i,
				  w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7]);
	}
	iounmap(p);
}

static int r44 = 1;


static bool z50_usb_r44_win(void __iomem *win)
{
	u32 old = readl(win + 0x40), got;

	writel(0x5a5aa5a5, win + 0x40);
	got = readl(win + 0x40);
	writel(old, win + 0x40);
	return got == 0x5a5aa5a5;
}

static bool z50_usb_r44_test(void __iomem *core, void __iomem *win, const char *what)
{
	bool adr = z50_usb_ramtest(core, what), ram = z50_usb_r44_win(win);

	pr_notice("z50: usb: r44 after %s: GEVNTADR %s, SRAM 0x2aa10040 %s, GDBGBMU %#x\n", what,
		  adr ? "HOLDS" : "dead", ram ? "HOLDS" : "dead", readl(core + 0x16c));
	if (adr || ram)
		Z50_USB_STEP("r44 FIX FOUND: %s (event address %s, SRAM %s) - state kept", what,
			     adr ? "holds" : "dead", ram ? "holds" : "dead");
	return adr || ram;
}

/* DWC3 debug port (Linux debugfs dwc3_gadget_lsp / FIFO space): RAM paths answer or not */
static void z50_usb_r44_gdb(void __iomem *core)
{
	u32 mux = readl(core + 0x170), fifo = readl(core + 0x160), i, v[16];

	for (i = 0; i < 16; i++) {
		writel((mux & ~0xf0u) | (i << 4), core + 0x170);
		v[i] = readl(core + 0x174);
	}
	writel(mux, core + 0x170);
	pr_notice("z50: usb: r44 GDBGLSP dev 0-7: %x %x %x %x %x %x %x %x\n", v[0], v[1], v[2], v[3], v[4], v[5],
		  v[6], v[7]);
	pr_notice("z50: usb: r44 GDBGLSP dev 8-15: %x %x %x %x %x %x %x %x\n", v[8], v[9], v[10], v[11], v[12], v[13],
		  v[14], v[15]);
	for (i = 0; i < 16; i++) {
		writel(((i >> 1) << 5) | (i & 1), core + 0x160);	/* type i/2, number 0/1 */
		v[i] = readl(core + 0x160) >> 16;
	}
	writel(fifo, core + 0x160);
	pr_notice("z50: usb: r44 FIFO space type0..7 x num0/1: %x %x | %x %x | %x %x | %x %x | %x %x | %x %x | %x %x | %x %x\n",
		  v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], v[9], v[10], v[11], v[12], v[13], v[14], v[15]);
}

static void z50_usb_r44_bit(void __iomem *base, u32 pa, u32 off, u32 bit, bool set)
{
	u32 v = readl(base + off);

	Z50_USB_STEP("r44 next: %#x bit %u %s (now %#x)", pa + off, bit, set ? "set" : "clear", v);
	writel(set ? v | BIT(bit) : v & ~BIT(bit), base + off);
	dsb(sy);
	udelay(100);
	mdelay(2);
	pr_notice("z50: usb: r44 %#x now %#x\n", pa + off, readl(base + off));
}

static void z50_usb_r44(void __iomem *core, void __iomem *glue)
{
	static const u8 rampd_bits[] = { 19, 22, 23, 24, 30 };
	void __iomem *sys = z50_map(0x04281000), *win = ioremap(0x2aa10000, 0x1000), *x;
	char what[48];
	u32 i, v;

	if (!r44 || !sys || !win) {
		pr_notice("z50: usb: r44 matrix off (%d) or ioremap failed\n", r44);
		goto out;
	}
	Z50_USB_STEP("r44 start: sys +0x28 %#x +0x3c %#x +0x58 %#x +0x5c %#x glue +0x800 %#x",
		     readl(sys + 0x28), readl(sys + 0x3c), readl(sys + 0x58), readl(sys + 0x5c), readl(glue + 0x800));
	z50_usb_r44_gdb(core);
	if (z50_usb_r44_test(core, win, "nothing (r44 baseline)"))
		goto out;
	/* pages of blocks the kernel already uses; abort-safe reads, all-zero rows skipped */
	z50_usb_dumpw("r44 rst-page", 0x2b100000, 0x1000);
	z50_usb_dumpw("r44 glue-page", 0x2aa20000, 0x1000);
	z50_usb_dumpw("r44 phy-page", 0x2aa30000, 0x200);
	/* A: RAM_PD bits SAPP leaves set, one by one (stock 0x20000000 / 0 after boot) */
	for (i = 0; i < ARRAY_SIZE(rampd_bits); i++) {
		z50_usb_r44_bit(sys, 0x04281000, 0x58, rampd_bits[i], false);
		snprintf(what, sizeof(what), "RAM_PD 0x58 bit %u clear", rampd_bits[i]);
		if (z50_usb_r44_test(core, win, what))
			goto out;
	}
	z50_usb_r44_bit(sys, 0x04281000, 0x5c, 0, false);
	if (z50_usb_r44_test(core, win, "RAM_PD 0x5c bit 0 clear"))
		goto out;
	/* C: power domain bits 6/7 of 0x04281028 as EG 0x101d9444 (mask bit, 1 ms, isolation bit; stock 0x31004110) */
	z50_usb_r44_bit(sys, 0x04281000, 0x28, 6, false);
	mdelay(1);
	z50_usb_r44_bit(sys, 0x04281000, 0x28, 7, false);
	if (z50_usb_r44_test(core, win, "domain 0x04281028 bits 6/7 on"))
		goto out;
	/* glue +0x800: stock 0 with USB up (S70L), here it turns 2 */
	v = readl(glue + 0x800);
	Z50_USB_STEP("r44 next: glue 0x2aa20800 %#x -> 0 (stock)", v);
	writel(0, glue + 0x800);
	dsb(sy);
	pr_notice("z50: usb: r44 glue 0x2aa20800 now %#x\n", readl(glue + 0x800));
	if (z50_usb_r44_test(core, win, "glue 0x2aa20800 = 0"))
		goto out;
	/* D: USB3 CKCTL by the GR III EXSTOP layout (+0x280: ACLKEN bit 0); reads 0 under SAPP, never written */
	Z50_USB_STEP("r44 next: 0x04281280 %#x -> 1 (USB3 CKCTL ACLKEN by analogy)", readl(sys + 0x280));
	writel(1, sys + 0x280);
	dsb(sy);
	mdelay(1);
	v = readl(sys + 0x280);
	pr_notice("z50: usb: r44 0x04281280 now %#x (%s)\n", v, v ? "implemented" : "reads 0: not implemented");
	if (z50_usb_r44_test(core, win, "0x04281280 = 1"))
		goto out;
	if (v) {
		Z50_USB_STEP("r44 next: 0x04281290 = 1 (RFC_CTL), 0x04281284 = 0x101 (RCTL) as GR III sn_dwc3_reset");
		writel(1, sys + 0x290);
		writel(0x101, sys + 0x284);
		dsb(sy);
		mdelay(1);
		if (z50_usb_r44_test(core, win, "0x04281290 = 1, 0x04281284 = 0x101"))
			goto out;
	} else {
		writel(0, sys + 0x280);
	}
	/* EXS of the M8M (mb86s27 DTS 0x2B110000: RAM_PD +0x40, USB SRAM bit 5): read only, abort-safe */
	Z50_USB_STEP("r44 next: read 0x2b110000 (M8M EXS) abort-safe");
	z50_usb_dumpw("r44 exs-m8m", 0x2b110000, 0x300);
	x = ioremap(0x2b110000, 0x100);
	if (x) {
		bool ok;

		v = z50_probe_readl(x + 0x40, &ok);
		if (ok && (v & 0xe0)) {
			Z50_USB_STEP("r44 next: 0x2b110040 %#x clear bits 5-7 (M8M/mlb01 USB SRAM power-down)", v);
			writel(v & ~0xe0u, x + 0x40);
			dsb(sy);
			udelay(10);
			if (z50_usb_r44_test(core, win, "0x2b110040 bits 5-7 clear")) {
				iounmap(x);
				goto out;
			}
		}
		iounmap(x);
	}
	/* NIC-400 GPV remap 0x28000000 (write-only): EG writes 0xF; m10v dd_gpv REMAP bit 4 = USB3; M8M writes 0xFF */
	for (i = 4; i < 8; i++) {
		unsigned long flags;

		Z50_USB_STEP("r44 next: NIC remap 0x28000000 |= bit %u (gate_keep %#x)", i, gate_keep);
		raw_spin_lock_irqsave(&klog_lock, flags);
		gate_keep |= BIT(i);
		writel(readl(gate) | 7 | gate_keep, gate);
		dsb(sy);
		raw_spin_unlock_irqrestore(&klog_lock, flags);
		mdelay(1);
		snprintf(what, sizeof(what), "NIC remap bit %u", i);
		if (z50_usb_r44_test(core, win, what))
			goto out;
	}
	/* last: 0x3C clock bits 1/4/6 (stock 0x0F0F0052) through the SET alias +0x100; in r33 (loader) they
	 * stopped the SD card, so the log may end here */
	for (i = 0; i < 3; i++) {
		static const u8 b[] = { 1, 4, 6 };

		Z50_USB_STEP("r44 next: 0x0428103c bit %u on via SET alias 0x0428113c (now %#x); SD may stop", b[i],
			     readl(sys + 0x3c));
		writel(BIT(b[i]), sys + 0x13c);
		dsb(sy);
		udelay(100);
		pr_notice("z50: usb: r44 0x0428103c now %#x\n", readl(sys + 0x3c));
		snprintf(what, sizeof(what), "0x3c bit %u on", b[i]);
		if (z50_usb_r44_test(core, win, what))
			goto out;
	}
	Z50_USB_STEP("r44: no step made the event address or the SRAM window hold");
out:
	if (win)
		iounmap(win);
	if (sys)
		iounmap(sys);
}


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
