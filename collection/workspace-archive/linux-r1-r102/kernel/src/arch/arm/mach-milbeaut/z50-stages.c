// SPDX-License-Identifier: GPL-2.0
/*
 * Nikon Z50 bring-up: boot stage marks on the card LED and a kernel console on the SD card.
 *
 * The camera has no reachable UART. Two channels exist before a real SD driver:
 *
 * LED: GPIO port register 0x04282020, bit 9, write mask in bit 25 (the card LED that the
 * DSC BootLoader and all SAPP stages use). "z50led=<phys>". A mark N = N short LED-off
 * pulses and a long LED-on pause; the LED stays on afterwards. On panic it blinks evenly.
 *
 * Card console: "z50log=<arg0>,<step>,<count>" (hex), written into the DTB by the SAPP loader
 * after it proved that KERNLOG.BIN is <count> consecutive card sectors: sector i is the SD
 * command argument arg0 + i*step (step 1 = SDHC block addressing, 0x200 = SDSC bytes).
 * The SDHCI host at 0x2a100000 is still set up by the boot ROM; sectors are written by PIO
 * CMD24 exactly like the loader's BOOTLOG.BIN journal (mv10/apps/fwpatch/sapp_pio_log.py),
 * with the host gate [0x28000000]=7 held only during the write, as the loader does after its
 * 0x854 step. A console is registered with CON_PRINTBUFFER, so the whole log from the first
 * line is replayed and then every printk line (and /dev/kmsg write) reaches the card before
 * printk returns: the card log ends where the kernel stopped.
 *
 * KERNLOG.BIN layout: sector 0 = status header (written at stage marks), sectors 1..count-1 =
 * a ring of console text, 480 bytes per sector. Every sector keeps a 32-byte trailer at +480:
 * magic "KLOG", index, sequence (increases with every sector write), boot id, nonce. The newest
 * sector has the highest sequence; the reader starts after it when the ring has wrapped and
 * ignores sectors with another boot id (left from an earlier run).
 *
 * Both are off unless the arguments are present, so the same image runs on QEMU virt.
 * Registers are mapped through permanent fixmap slots, which paging_init keeps
 * (early_fixmap_shutdown), so everything works from parse_early_param() onwards.
 * Put z50log= before z50led= on the command line: z50led= starts the console and mark 3.
 *
 * linux-r2: the SAPP loader leaves a boot-mark service and a mailbox in DDR (sapp/z50_service.py,
 * asm/z50-stage.h). Then the card console starts at the top of setup_arch() already, from the
 * mailbox, through the 1:1 sections head.S adds for the SD host, gate and LED, and moves to the
 * fixmap right after early_ioremap_init(), before paging_init drops the 1:1 sections.
 * z50_early_mark() records C marks into the service's record sector (the last KERNLOG sector);
 * the text ring is sectors 1..count-2.
 */
#include <linux/console.h>
#include <linux/init.h>
#include <linux/io.h>
#include <linux/kernel.h>
#include <linux/panic.h>
#include <linux/printk.h>
#include <linux/spinlock.h>
#include <linux/string.h>
#include <linux/z50-stage.h>
#include <linux/smp.h>
#include <linux/math64.h>
#include <asm/ptrace.h>
#include <asm/traps.h>
#include <linux/of_platform.h>
#include <linux/of.h>
#include <linux/delay.h>
#include <linux/bug.h>
#include <linux/major.h>
#include <linux/clkdev.h>
#include <linux/clk-provider.h>
#include <linux/kthread.h>
#include <linux/blkdev.h>
#include <linux/bio.h>
#include <linux/sizes.h>
#include <linux/moduleparam.h>
#include <linux/of_irq.h>
#include <linux/kernel_stat.h>
#include <asm/fixmap.h>
#include <asm/smp_plat.h>
#include <asm/z50-stage.h>

#define Z50_LED_BIT	9
#define Z50_TICKS_MS	48000u
#define Z50_SD_PHYS	0x2a100000
#define Z50_GATE_PHYS	0x28000000
#define KLOG_TEXT	480
#define KLOG_MAX	512
#define KLOG_MAGIC	0x474f4c4b	/* "KLOG" */

static void __iomem *z50_led;
static void __iomem *sd;
static void __iomem *gate;
/* linux-r9: [0x28000000] reads back 0, so bits that must stay set (bit 3 = USB) live here */
static u32 gate_keep;
static u32 klog_arg0, klog_step, klog_count;
static u32 klog_seq, klog_errors, klog_stage, klog_wraps, klog_boot;
static size_t klog_pos;			/* bytes written into the ring */
static DEFINE_RAW_SPINLOCK(klog_lock);
static const u32 klog_nonce[4] = { 0x5a3c9e21, 0x0b7d4f66, 0xd2e81a93, 0x6c45b0f7 };
static char klog_ring[(KLOG_MAX - 1) * KLOG_TEXT];
static u32 klog_sector[128];
/* linux-r7: after the hand-over to sdhci-milbeaut, sectors go to this shadow and z50_klog_flusher */
static bool klog_pio_off;
static u32 klog_shadow[KLOG_MAX][128];
static DECLARE_BITMAP(klog_dirty, KLOG_MAX);
static bool z50_identity = true;	/* 1:1 sections from head.S, until z50_early_fixmap() */

static bool z50_on_camera(void)
{
	u32 cbar;

	asm volatile("mrc p15, 4, %0, c15, c0, 0" : "=r" (cbar));
	return cbar == 0x04300000;
}

/* the loader's mailbox through the 1:1 section, or NULL */
static u32 *z50_mailbox(void)
{
	u32 *mb = (u32 *)Z50_MB_PHYS;

	if (!z50_identity || !z50_on_camera() || READ_ONCE(mb[0]) != Z50_MB_MAGIC)
		return NULL;
	return mb;
}

void z50_early_mark(unsigned int id, unsigned long value)
{
	if (z50_mailbox())
		((void (*)(u32, u32))Z50_SVC_C)(id, value);
}

static u64 z50_counter(void)
{
	u64 v;

	asm volatile("isb\n\tmrrc p15, 0, %Q0, %R0, c14" : "=r" (v));
	return v;
}

static void z50_wait_ms(unsigned int ms)
{
	u64 start = z50_counter();
	u64 ticks = (u64)ms * Z50_TICKS_MS;
	unsigned long spins = 0;

	while (z50_counter() - start < ticks && ++spins < 20000000UL)
		cpu_relax();
}

static void z50_led_set(bool on)
{
	writel_relaxed((1u << (Z50_LED_BIT + 16)) | (on ? 1u << Z50_LED_BIT : 0), z50_led);
	dsb(st);
}

/* --- SDHCI PIO, a C transcription of the loader's camera-proven pio_write --- */

static int sd_poll(u32 bit)
{
	unsigned long n;

	for (n = 0x200000; n; n--) {
		u32 s = readl(sd + 0x30);

		if (s & 0xffff8000)
			return -EIO;
		if (s & bit)
			return 0;
	}
	return -ETIMEDOUT;
}

static int sd_idle(void)
{
	unsigned long n;

	for (n = 0x200000; n; n--)
		if (!(readl(sd + 0x24) & 3))
			return 0;
	return -ETIMEDOUT;
}

static void sd_reset(void)
{
	unsigned long n;

	writel(readl(sd + 0x2c) | 0x06000000, sd + 0x2c);
	for (n = 0x200000; n && (readl(sd + 0x2c) & 0x06000000); n--)
		;
	writel(~0u, sd + 0x30);
}

static int sd_write_sector(u32 arg, const u32 *buf)
{
	u32 sig, en, g;
	int i, err;

	/*
	 * Open the host gate before touching any SD host register: with the gate closed (as the
	 * loader leaves it after 0x854) a host register read never completes (camera run 2,
	 * 2026-11-21: the kernel stopped in its first card write right after mark 0x32).
	 */
	g = readl(gate);
	writel(g | 7 | gate_keep, gate);	/* linux-r9: keep bit 3 (USB) from the shadow */
	dsb(sy);
	sig = readl(sd + 0x38);
	en = readl(sd + 0x34);
	writel(0, sd + 0x38);
	writel(~0u, sd + 0x34);
	writel(~0u, sd + 0x30);
	err = sd_idle();
	if (!err) {
		writel(0x00010200, sd + 0x04);
		writel(arg, sd + 0x08);
		writel(0x183a0000, sd + 0x0c);		/* CMD24, R1, data */
		err = sd_poll(1);
		if (!err && (readl(sd + 0x10) & 0xfdffe008))
			err = -EIO;
		if (!err)
			err = sd_poll(0x10);
		if (!err) {
			writel(0x10, sd + 0x30);
			for (i = 0; i < 128; i++)
				writel(buf[i], sd + 0x20);
			err = sd_poll(2);
		}
		if (!err)
			err = sd_idle();
	}
	if (err)
		sd_reset();
	writel(~0u, sd + 0x30);
	writel(en, sd + 0x34);
	writel(sig, sd + 0x38);
	writel(g | gate_keep, gate);
	return err;
}

/* klog_sector[0..119] already hold the text; add the trailer and write sector @index */
static void klog_put(u32 index)
{
	klog_sector[120] = KLOG_MAGIC;
	klog_sector[121] = index;
	klog_sector[122] = ++klog_seq;
	klog_sector[123] = klog_boot;
	memcpy(&klog_sector[124], klog_nonce, sizeof(klog_nonce));
	if (klog_pio_off) {
		memcpy(klog_shadow[index], klog_sector, 512);
		set_bit(index, klog_dirty);
		return;
	}
	if (sd_write_sector(klog_arg0 + index * klog_step, klog_sector))
		klog_errors++;
}

static void klog_put_ring(u32 slot)
{
	memcpy(klog_sector, klog_ring + slot * KLOG_TEXT, KLOG_TEXT);
	klog_put(slot + 1);
}

static void klog_header(void)
{
	memset(klog_sector, 0, KLOG_TEXT);
	scnprintf((char *)klog_sector, KLOG_TEXT,
		  "Z50 KERNLOG v2\nstage=%#x pos=%zu wraps=%u errors=%u counter=%llu\n",
		  klog_stage, klog_pos, klog_wraps, klog_errors, z50_counter());
	klog_put(0);
}

static void z50_con_write(struct console *con, const char *s, unsigned int n)
{
	size_t cap = (klog_count - 2) * KLOG_TEXT;
	u32 first = U32_MAX, slot = 0;
	unsigned long flags;

	raw_spin_lock_irqsave(&klog_lock, flags);
	while (n--) {
		size_t at = klog_pos % cap;

		if (at % KLOG_TEXT == 0) {
			/* entering a slot: drop what the previous lap left there */
			if (first != U32_MAX)
				klog_put_ring(slot);
			slot = at / KLOG_TEXT;
			memset(klog_ring + at, 0, KLOG_TEXT);
			if (at == 0 && klog_pos)
				klog_wraps++;
			first = slot;
		} else if (first == U32_MAX) {
			slot = at / KLOG_TEXT;
			first = slot;
		}
		klog_ring[at] = *s++;
		klog_pos++;
	}
	if (first != U32_MAX)
		klog_put_ring(slot);
	raw_spin_unlock_irqrestore(&klog_lock, flags);
}

static struct console z50_card_console = {
	.name	= "z50card",
	.write	= z50_con_write,
	.flags	= CON_PRINTBUFFER | CON_ANYTIME,
	.index	= -1,
};

void z50_log_flush(void)
{
	unsigned long flags;

	if (!sd)
		return;
	raw_spin_lock_irqsave(&klog_lock, flags);
	klog_header();
	raw_spin_unlock_irqrestore(&klog_lock, flags);
}

void z50_boot_stage(unsigned int n)
{
	if (!z50_led)
		return;
	pr_notice("stage=z50.led-%u\n", n);
	klog_stage = n;
	z50_log_flush();
	while (n--) {
		z50_led_set(false);
		z50_wait_ms(200);
		z50_led_set(true);
		z50_wait_ms(300);
	}
	z50_wait_ms(1500);
}

void z50_led_final(bool on)
{
	if (z50_led)
		z50_led_set(on);
}

static long z50_panic_blink(int state)
{
	static bool noted;

	if (!noted && sd) {
		noted = true;
		klog_stage = 0x100;
		z50_log_flush();
	}
	z50_led_set(state);
	return 0;
}

static int __init z50_log_param(char *arg)
{
	u32 v[3];
	int i;

	for (i = 0; i < 3; i++) {
		char *next = arg ? strchr(arg, ',') : NULL;

		if (!arg)
			return -EINVAL;
		if (next)
			*next++ = 0;
		if (kstrtou32(arg, 16, &v[i]))
			return -EINVAL;
		arg = next;
	}
	if (sd || v[2] < 3 || v[2] > KLOG_MAX || (v[1] != 1 && v[1] != 0x200))
		return 0;
	klog_arg0 = v[0];
	klog_step = v[1];
	klog_count = v[2];
	return 0;
}
early_param("z50log", z50_log_param);

static int __init z50_led_param(char *arg)
{
	unsigned long pa;

	if (!arg || kstrtoul(arg, 0, &pa) || !pa || (pa & 3))
		return -EINVAL;
	set_fixmap_io(FIX_EARLYCON_MEM_BASE, pa & PAGE_MASK);
	z50_led = (void __iomem *)(fix_to_virt(FIX_EARLYCON_MEM_BASE) + (pa & ~PAGE_MASK));
	if (sd) {
		pr_notice("z50: card console already running (SAPP mailbox)\n");
	} else if (klog_count) {
		set_fixmap_io(FIX_Z50_SD, Z50_SD_PHYS);
		set_fixmap_io(FIX_Z50_GATE, Z50_GATE_PHYS);
		sd = (void __iomem *)fix_to_virt(FIX_Z50_SD);
		gate = (void __iomem *)fix_to_virt(FIX_Z50_GATE);
		klog_boot = (u32)(z50_counter() >> 4) | 1;
		klog_header();
		register_console(&z50_card_console);
		pr_notice("z50: card console arg0=%#x step=%#x sectors=%u\n", klog_arg0, klog_step, klog_count);
	}
	panic_blink = z50_panic_blink;
	z50_boot_stage(3);
	return 0;
}
early_param("z50led", z50_led_param);

/* top of setup_arch(): start the card console from the loader's mailbox, if there is one */
void __init z50_early_console(void)
{
	u32 *mb = z50_mailbox();

	if (!mb || sd || mb[4] < 3 || mb[4] > KLOG_MAX || (mb[3] != 1 && mb[3] != 0x200))
		return;
	klog_arg0 = mb[2];
	klog_step = mb[3];
	klog_count = mb[4];
	klog_boot = mb[8];
	z50_led = (void __iomem *)0x04282020;
	gate = (void __iomem *)Z50_GATE_PHYS;
	sd = (void __iomem *)Z50_SD_PHYS;
	klog_header();
	register_console(&z50_card_console);
	pr_notice("z50: early card console from the SAPP mailbox arg0=%#x step=%#x sectors=%u boot=%#x\n",
		  klog_arg0, klog_step, klog_count, klog_boot);
}

/* after early_ioremap_init(): leave the 1:1 sections before paging_init removes them */
void __init z50_early_fixmap(void)
{
	unsigned long flags;

	if (sd && z50_identity) {
		set_fixmap_io(FIX_EARLYCON_MEM_BASE, 0x04282000);
		set_fixmap_io(FIX_Z50_SD, Z50_SD_PHYS);
		set_fixmap_io(FIX_Z50_GATE, Z50_GATE_PHYS);
		raw_spin_lock_irqsave(&klog_lock, flags);
		z50_led = (void __iomem *)(fix_to_virt(FIX_EARLYCON_MEM_BASE) + 0x20);
		sd = (void __iomem *)fix_to_virt(FIX_Z50_SD);
		gate = (void __iomem *)fix_to_virt(FIX_Z50_GATE);
		z50_identity = false;
		raw_spin_unlock_irqrestore(&klog_lock, flags);
		pr_notice("z50: card console moved to fixmap\n");
	}
	z50_identity = false;
}

/*
 * linux-r4: second core through the boot ROM's park loop (HWBOOT 0x127ac, camera-dumped): core 1
 * waits in WFE until [0x04008ff8] == 0xbabebabe, clears it and jumps to [0x04008ff0] (ARM state,
 * MMU off). DT: cpus { enable-method = "nikon,z50-rom-park"; }.
 */
#define Z50_PARK_PHYS	0x04008000
#define Z50_PARK_ENTRY	0xff0
#define Z50_PARK_FLAG	0xff8
#define Z50_PARK_MAGIC	0xbabebabe

static int z50_boot_secondary(unsigned int cpu, struct task_struct *idle)
{
	void __iomem *park = ioremap(Z50_PARK_PHYS, SZ_4K);

	if (!park)
		return -ENOMEM;
	pr_notice("z50: releasing cpu%u (mpidr %#x) from the ROM park loop, entry %#lx\n",
		  cpu, cpu_logical_map(cpu), (unsigned long)__pa_symbol(secondary_startup));
	writel_relaxed(__pa_symbol(secondary_startup), park + Z50_PARK_ENTRY);
	dsb(sy);
	writel_relaxed(Z50_PARK_MAGIC, park + Z50_PARK_FLAG);
	dsb(sy);
	sev();
	iounmap(park);
	return 0;
}

static void z50_secondary_init(unsigned int cpu);

static const struct smp_operations z50_smp_ops __initconst = {
	.smp_boot_secondary	= z50_boot_secondary,
	.smp_secondary_init	= z50_secondary_init,
};
CPU_METHOD_OF_DECLARE(z50_rom_park, "nikon,z50-rom-park", &z50_smp_ops);

/*
 * linux-r6: VFP. Run 5 showed NSACR=0 and CPACR=0 after vfp_init. The stock EG firmware itself
 * clears NSACR cp10/cp11 and CPACR (0x100356e0, Secure code), so the FPU may exist and only be
 * switched off. Try to switch it back on: an NSACR write is UNDEFINED in Non-secure state, so it is
 * guarded by an undef hook that records the trap and skips the instruction.
 */
static int z50_nsacr_trapped;

static int z50_nsacr_trap(struct pt_regs *regs, unsigned int instr)
{
	z50_nsacr_trapped = 1;
	regs->ARM_pc += 4;
	return 0;
}

static struct undef_hook z50_nsacr_hook = {
	.instr_mask	= 0xffff0fff,
	.instr_val	= 0xee010f51,		/* mcr p15, 0, Rt, c1, c1, 2 (NSACR) */
	.cpsr_mask	= MODE_MASK | PSR_T_BIT,
	.cpsr_val	= SVC_MODE,
	.fn		= z50_nsacr_trap,
};

static void z50_vfp_unlock(const char *when)
{
	u32 ns, ns2, cp, cp2;

	asm volatile("mrc p15, 0, %0, c1, c1, 2" : "=r" (ns));
	z50_nsacr_trapped = 0;
	asm volatile("mcr p15, 0, %0, c1, c1, 2\n\tisb" : : "r" ((ns | 0xc00) & ~0x8000) : "memory");
	asm volatile("mrc p15, 0, %0, c1, c1, 2" : "=r" (ns2));
	asm volatile("mrc p15, 0, %0, c1, c0, 2" : "=r" (cp));
	asm volatile("mcr p15, 0, %0, c1, c0, 2\n\tisb" : : "r" ((cp | 0xf00000) & ~0xc0000000) : "memory");
	asm volatile("mrc p15, 0, %0, c1, c0, 2" : "=r" (cp2));
	pr_notice("z50: vfp unlock (%s): NSACR %#x -> %#x (%s), CPACR %#x -> %#x (%s)\n", when, ns, ns2,
		  z50_nsacr_trapped ? "write trapped: CPU is Non-secure" : "write accepted: CPU is Secure",
		  cp, cp2, (cp2 & 0xf00000) == 0xf00000 ? "cp10/cp11 on" : "cp10/cp11 stay off: no FPU access");
}

/* what the CPU allows: VFP needs CPACR cp10/cp11, which Non-secure code only gets via NSACR */
static void z50_cpu_regs(const char *when)
{
	u32 nsacr, cpacr, pfr1, actlr, mpidr, cntkctl;
	u64 vct, pct;

	asm volatile("mrc p15, 0, %0, c1, c1, 2" : "=r" (nsacr));
	asm volatile("mrc p15, 0, %0, c1, c0, 2" : "=r" (cpacr));
	asm volatile("mrc p15, 0, %0, c0, c1, 1" : "=r" (pfr1));
	asm volatile("mrc p15, 0, %0, c1, c0, 1" : "=r" (actlr));
	asm volatile("mrc p15, 0, %0, c0, c0, 5" : "=r" (mpidr));
	asm volatile("mrc p15, 0, %0, c14, c1, 0" : "=r" (cntkctl));
	isb();
	asm volatile("mrrc p15, 1, %Q0, %R0, c14" : "=r" (vct));
	asm volatile("mrrc p15, 0, %Q0, %R0, c14" : "=r" (pct));
	pr_notice("z50: cpu regs (%s) NSACR=%#x CPACR=%#x ID_PFR1=%#x ACTLR=%#x MPIDR=%#x CNTKCTL=%#x"
		  " CNTVCT=%#llx CNTPCT=%#llx virt-phys=%lld s online=%u\n",
		  when, nsacr, cpacr, pfr1, actlr, mpidr, cntkctl, vct, pct,
		  (long long)div_s64((s64)(vct - pct), 48000000), num_online_cpus());
}

static void z50_secondary_init(unsigned int cpu)
{
	if (z50_on_camera()) {
		z50_vfp_unlock("secondary");
		z50_cpu_regs("secondary");
	}
}

static int z50_abort_hook(unsigned long addr, unsigned int fsr, struct pt_regs *regs);

static int __init z50_cpu_report_early(void)
{
	if (z50_on_camera()) {
		register_undef_hook(&z50_nsacr_hook);
		hook_fault_code(8, z50_abort_hook, SIGBUS, 0, "z50 probe external abort");
		z50_vfp_unlock("boot cpu");
		z50_cpu_regs("boot cpu, before smp");
	}
	return 0;
}
early_initcall(z50_cpu_report_early);

static int __init z50_cpu_report(void)
{
	if (z50_on_camera())
		z50_cpu_regs("late");
	return 0;
}
late_initcall(z50_cpu_report);

/*
 * linux-r7: camera run 6 - the first read of the USB glue 0x2AA20000 raised a synchronous external
 * abort (FSR 0x008) and killed init. Probe reads go through z50_probe_readl: the abort is caught,
 * the load is skipped and the read returns 0xffffffff with *ok = false.
 */
static int z50_probe_active, z50_probe_faulted;

static int z50_abort_hook(unsigned long addr, unsigned int fsr, struct pt_regs *regs)
{
	if (!READ_ONCE(z50_probe_active))
		return 1;		/* not ours: the normal "Unhandled fault" path */
	z50_probe_faulted = 1;
	regs->ARM_pc += 4;
	return 0;
}

static u32 z50_probe_readl(void __iomem *p, bool *ok)
{
	u32 v = 0xffffffff;

	preempt_disable();
	z50_probe_faulted = 0;
	WRITE_ONCE(z50_probe_active, 1);
	barrier();
	asm volatile("ldr %0, [%1]\n\tdsb sy" : "+r" (v) : "r" (p) : "memory");
	barrier();
	WRITE_ONCE(z50_probe_active, 0);
	*ok = !z50_probe_faulted;
	preempt_enable();
	return v;
}

/*
 * linux-r6: USB. Stock firmware analysis (EG 2.60): Synopsys DWC3 at 0x2AA00000, IRQ INTID 236
 * (tk_def_int in FUN_10368f98), core init FUN_10369890. Before the core it runs FUN_103697ca:
 *   [0x2AA20000] = (v & ~0xf) | 3            glue: clocks / resets on
 *   [0x2B100000] = 0x100, 1 ms, = 0x101       PHY reset pulse (FUN_10330770)
 *   [0x2AA0C2C0] &= ~0x58000                  GUSB3PIPECTL
 *   [0x2AA31080] = 0x1026, [0x2AA31084] = 1
 *   DCTL.CSFTRST, wait; [0x2AA20008] = ((v & ~0x3f) | 0x10) & ~0x80000040
 * The same is done here, step by step with a card log line before every access (an access to a
 * block whose clock is off hangs the bus, see the SD gate), then GSNPSID decides whether the DWC3
 * node (a child of "nikon,z50-usb-glue", not populated automatically) is created.
 */
static void __iomem *z50_map(phys_addr_t pa)
{
	void __iomem *p = ioremap(pa & PAGE_MASK, PAGE_SIZE);

	return p ? p + (pa & ~PAGE_MASK) : NULL;
}

/*
 * linux-r10: USB power-up exactly as stock EG 2.60 FUN_1033175e (see the camera runs 7-9 notes in
 * the r10 edit script): GPIO-block register [0x0428101C] = 0x11, then the USB reset/control block
 * 0x2B100000 (+0 resets, +4, +8, +C), and only then the DWC3 at 0x2AA00000.
 * Every step is logged and followed by a pause so that the card log (mmcblk0 flusher) catches up.
 */
#define Z50_USB_STEP(fmt, ...) do { pr_notice("z50: usb: " fmt "\n", ##__VA_ARGS__); msleep(700); } while (0)

static void z50_usb_irq_route(void __iomem *exiu)
{
	bool ok;

	z50_probe_readl(exiu, &ok);
	if (!ok)
		return;
	writel(readl(exiu) | 0x10, exiu);
	writel(readl(exiu + 0xc) & ~0x300u, exiu + 0xc);
	writel(0x300, exiu + 8);
	dsb(sy);
	Z50_USB_STEP("irq unit 0x2b000000: +0 %#x +4 %#x +8 %#x +c %#x +14 %#x +18 %#x",
		     readl(exiu), readl(exiu + 4), readl(exiu + 8), readl(exiu + 0xc), readl(exiu + 0x14),
		     readl(exiu + 0x18));
}

/* linux-r11: abort-safe register dump for the diff against the S70L stock-firmware dump */
static void z50_dump_region(phys_addr_t pa, u32 len)
{
	void __iomem *p = ioremap(pa, len);
	char line[128];
	u32 off, i, v, zero_rows = 0;
	bool ok;

	if (!p) {
		pr_notice("z50: dump %#llx: ioremap failed\n", (unsigned long long)pa);
		return;
	}
	for (off = 0; off < len; off += 32) {
		int n = scnprintf(line, sizeof(line), "z50: dump %08llx:", (unsigned long long)(pa + off));
		bool any = false;

		for (i = 0; i < 32 && off + i < len; i += 4) {
			v = z50_probe_readl(p + off + i, &ok);
			if (!ok)
				n += scnprintf(line + n, sizeof(line) - n, " ABORT---");
			else
				n += scnprintf(line + n, sizeof(line) - n, " %08x", v);
			any |= !ok || v;
		}
		if (any) {
			pr_notice("%s\n", line);
		} else {
			zero_rows++;
		}
	}
	pr_notice("z50: dump %08llx +%#x done (%u all-zero rows skipped)\n", (unsigned long long)pa, len, zero_rows);
	iounmap(p);
	msleep(600);
}

static void z50_dump_sapp_state(void)
{
	static const u32 r[][2] = {
		{ 0x2b100000, 0x40 }, { 0x2b000000, 0x40 }, { 0x2b200000, 0x300 },
		{ 0x04281000, 0x1000 }, { 0x04282000, 0x100 }, { 0x28000000, 0x40 }, { 0x2a100200, 0x40 },
		{ 0x04250000, 0x1000 }, { 0x04264000, 0x1000 }, { 0x04266000, 0x100 }, { 0x0426c000, 0x1000 },
		{ 0x0426f000, 0x100 }, { 0x04280000, 0x100 }, { 0x04287000, 0x100 },
	};
	int i;

	for (i = 0; i < ARRAY_SIZE(r); i++) {
		pr_notice("z50: dump next %08x +%#x\n", r[i][0], r[i][1]);
		msleep(400);
		z50_dump_region(r[i][0], r[i][1]);
	}
}

/*
 * linux-r15: camera run 14 - "USB device not recognized" on the PC. If the DWC3 interrupt does not
 * reach the GIC on the SAPP path, the poller makes SPI 236 pending by software whenever event
 * buffer 0 holds events, so the dwc3 handler still runs.
 */
static int usb_poll = 1;
module_param(usb_poll, int, 0644);
static void __iomem *usb_core, *usb_gicd;
static unsigned int usb_kicks, usb_snaps;
static u32 usb_snap[4][3];

/* r43: the dwc3 event buffer (drivers/usb/dwc3/core.c dwc3_event_buffers_setup stores it; z50 patch) */
u32 z50_dwc3_ev_pa, z50_dwc3_ev_len;

#define Z50_USB_SPI	236

static int z50_usb_poller(void *unused)
{
	u32 bit = BIT(Z50_USB_SPI % 32), reg = 0x200 + (Z50_USB_SPI / 32) * 4;

	for (;;) {
		if (READ_ONCE(usb_poll) && (readl(usb_core + 0x40c) & 0xfffc) &&
		    !(readl(usb_core + 0x408) & BIT(31)) && !(readl(usb_gicd + reg) & bit)) {
			if (usb_snaps < ARRAY_SIZE(usb_snap)) {
				usb_snap[usb_snaps][0] = readl(usb_gicd + 0x218);
				usb_snap[usb_snaps][1] = readl(usb_gicd + 0x21c);
				usb_snap[usb_snaps][2] = readl(usb_gicd + 0x220);
				usb_snaps++;
			}
			writel(bit, usb_gicd + reg);
			usb_kicks++;
		}
		usleep_range(400, 800);
	}
	return 0;
}

static void z50_usb_state(const char *tag, void __iomem *core)
{
	pr_notice("z50: usb: %s: DSTS %#x DCTL %#x GSTS %#x GEVNTCOUNT %#x ADR %#x:%#x SIZ %#x GSBUSCFG %#x %#x GCTL %#x DEVTEN %#x DALEPENA %#x\n",
		  tag, readl(core + 0x70c), readl(core + 0x704), readl(core + 0x118), readl(core + 0x40c),
		  readl(core + 0x404), readl(core + 0x400), readl(core + 0x408), readl(core + 0x100),
		  readl(core + 0x104), readl(core + 0x110), readl(core + 0x708), readl(core + 0x720));
}

static bool z50_usb_events(const char *tag, void __iomem *core)
{
	int i;

	for (i = 0; i < 40; i++) {
		if (readl(core + 0x40c) & 0xfffc)
			break;
		msleep(100);
	}
	z50_usb_state(tag, core);
	msleep(600);
	return readl(core + 0x40c) & 0xfffc || READ_ONCE(usb_kicks);
}

static void z50_usb_reconnect(void __iomem *core)
{
	int i;

	writel(readl(core + 0x704) & ~BIT(31), core + 0x704);
	for (i = 0; i < 100 && !(readl(core + 0x70c) & BIT(22)); i++)
		udelay(100);
	msleep(700);
	writel(readl(core + 0x704) | BIT(31), core + 0x704);
}

static void z50_usb_set(void __iomem *base, u32 pa, u32 off, u32 val)
{
	u32 old = readl(base + off);

	if (old != val) {
		writel(val, base + off);
		pr_notice("z50: usb: %#x: %#x -> %#x (reads %#x)\n", pa + off, old, val, readl(base + off));
	}
}

static void z50_usb_tryfix(void __iomem *core, void __iomem *glue, void __iomem *phy)
{
	static const u32 __maybe_unused phy_stock[][2] = { { 0x04, 0x2a }, { 0x08, 0x8030300 }, { 0x0c, 0x900 },
					    { 0x10, 0x2a729040 }, { 0x14, 0x4100f000 } };
	static const u32 __maybe_unused win[][2] = { { 0x20, 0x40000000 }, { 0x24, 0x80000000 }, { 0x28, 0x40000000 },
				      { 0x2c, 0xc0000000 }, { 0x30, 0x80000000 }, { 0x34, 0 }, { 0x38, 0x30000 },
				      { 0x3c, 0x80000000 }, { 0xd50, 0x40000000 }, { 0xd54, 0x80000000 },
				      { 0xd58, 0x40000000 }, { 0xd5c, 0xc0000000 }, { 0x0, 1 }, { 0xd40, 1 } };
	u32 pa;

	z50_dump_region(0x2aa20000, 0x20);
	z50_dump_region(0x2aa31000, 0x90);
	z50_dump_region(0x2aa0c100, 0x80);
	z50_dump_region(0x2aa0c700, 0x40);
	z50_usb_state("r17 after populate", core);
	msleep(3000);
	z50_usb_state("r17 +3 s", core);
	pa = readl(core + 0x400);
	if (pa && pfn_valid(PHYS_PFN(pa))) {
		u32 *e = phys_to_virt(pa);

		pr_notice("z50: usb: r17: event buffer %#x first words %#x %#x %#x %#x\n", pa, e[0], e[1], e[2], e[3]);
	}
}

/* linux-r19: which DWC3 registers take a write under SAPP (camera run 18: GEVNTADR none, GEVNTSIZ yes) */
static void z50_usb_wtest(void __iomem *core, u32 off, u32 val)
{
	u32 old = readl(core + off), got;

	writel(val, core + off);
	got = readl(core + off);
	writel(old, core + off);
	pr_notice("z50: usb: r19 wtest %#x: was %#x, wrote %#x, reads %#x, restored %#x%s\n",
		  0x2aa0c000 + off, old, val, got, readl(core + off), got == val ? " SAME" : "");
}

static void __maybe_unused z50_usb_regtest(void __iomem *core)
{
	static const u32 t[][2] = {
		{ 0x108, 0x3f3f0000 }, { 0x10c, 0x3f3f0000 }, { 0x300, 0x00400042 }, { 0x304, 0x00400042 },
		{ 0x380, 0x00400042 }, { 0x400, 0xc95c8c00 }, { 0x400, 0xffffffff }, { 0x400, 0x400 },
		{ 0x400, 0x1 }, { 0x404, 0xffffffff }, { 0x404, 0x1 }, { 0x408, 0x80000400 }, { 0x408, 0x400 },
		{ 0x410, 0xa0002000 }, { 0x710, 0xffffffff }, { 0x800, 0xffffffff }, { 0x804, 0xffffffff },
		{ 0x808, 0xffffffff }, { 0x818, 0xffffffff },
	};
	u32 i, g, lo;

	pr_notice("z50: usb: r19 regtest: GCTL %#x DCTL %#x GSTS %#x GUCTL %#x GEVNT %#x:%#x %#x %#x\n",
		  readl(core + 0x110), readl(core + 0x704), readl(core + 0x118), readl(core + 0x12c),
		  readl(core + 0x404), readl(core + 0x400), readl(core + 0x408), readl(core + 0x40c));
	for (i = 0; i < ARRAY_SIZE(t); i++)
		z50_usb_wtest(core, t[i][0], t[i][1]);
	/* HI first, then LO; SIZ masked first, then LO */
	writel(0, core + 0x404);
	writel(0xa0001000, core + 0x400);
	lo = readl(core + 0x400);
	writel(0x80001000, core + 0x408);
	writel(0xa0001000, core + 0x400);
	pr_notice("z50: usb: r19 order: HI,LO -> %#x; SIZ masked,LO -> %#x (SIZ %#x)\n", lo, readl(core + 0x400),
		  readl(core + 0x408));
	writel(0, core + 0x408);
	/* under GCTL core soft reset */
	g = readl(core + 0x110);
	writel(g | BIT(11), core + 0x110);
	udelay(100);
	writel(0xa0001000, core + 0x400);
	lo = readl(core + 0x400);
	writel(g, core + 0x110);
	udelay(100);
	pr_notice("z50: usb: r19 under GCTL soft reset: LO -> %#x; after release LO %#x GCTL %#x\n", lo,
		  readl(core + 0x400), readl(core + 0x110));
	writel(0xa0001000, core + 0x400);
	pr_notice("z50: usb: r19 after release, write again: LO %#x\n", readl(core + 0x400));
	writel(0, core + 0x400);
}

/* linux-r20: USB-area pages that hold values on stock (S70L read) - probe them under SAPP */
static void __maybe_unused z50_usb_map20(void)
{
	static const u32 pg[] = { 0x2aa00000, 0x2aa10000, 0x2aa11000, 0x2aa21000, 0x2aa22000, 0x2aa23000,
				  0x2aa30000, 0x2aa32000 };
	u32 i, j, w[16];
	bool ok;

	for (i = 0; i < ARRAY_SIZE(pg); i++) {
		void __iomem *p;

		Z50_USB_STEP("r20 next: probe %#x (stock: 2aa10000 SRAM-like, 2aa21000 1, 2aa22000 0x20002, 2aa30000 1)", pg[i]);
		p = ioremap(pg[i], 0x1000);
		if (!p)
			continue;
		for (j = 0; j < 16; j++) {
			w[j] = z50_probe_readl(p + 4 * j, &ok);
			if (!ok)
				break;
		}
		if (j < 16)
			pr_notice("z50: usb: r20 %#x: abort at +%#x\n", pg[i], 4 * j);
		else
			pr_notice("z50: usb: r20 %#x: %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x\n",
				  pg[i], w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7], w[8], w[9], w[10], w[11],
				  w[12], w[13], w[14], w[15]);
		if (pg[i] == 0x2aa10000 && j == 16) {
			u32 old = readl(p + 0x40), got;

			writel(0x5a5aa5a5, p + 0x40);
			got = readl(p + 0x40);
			writel(old, p + 0x40);
			pr_notice("z50: usb: r20 RAM window 0x2aa10040: was %#x, wrote 0x5a5aa5a5, reads %#x (%s)\n",
				  old, got, got == 0x5a5aa5a5 ? "RAM alive" : "RAM dead");
		}
		iounmap(p);
	}
}

/* linux-r22: stock values of the 0x042xxxxx registers that differ under SAPP, one by one */
static int ramfix;
module_param(ramfix, int, 0644);

/* r40: only documented DWC3 registers, before driver ownership. No DMA
 * command is issued; RUN_STOP must be clear and DEVCTRLHLT asserted.
 * C95 is a readback pattern, never an active DMA allocation. */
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

static void z50_usb_ramfix(void __iomem *core)
{
	static const struct { u32 pa, off, val; bool or; const char *name; } t[] = {
		{ 0x0426a000, 0x00, 0x10, true, "0x0426a000 +0 |= 0x10 (stock 0x1f)" },
		{ 0x0426a000, 0x10, 0x0, false, "0x0426a000 +0x10 = 0 (stock 0)" },
		{ 0x04287000, 0x0c, 0x3c, false, "0x04287000 +0xc = 0x3c" },
		{ 0x04287000, 0x14, 0x3c, false, "0x04287000 +0x14 = 0x3c" },
		{ 0x04287000, 0x18, 0x3c, false, "0x04287000 +0x18 = 0x3c" },
		{ 0x04287000, 0x08, 0x1, false, "0x04287000 +8 = 1" },
		{ 0x04287000, 0x00, 0x3110, false, "0x04287000 +0 = 0x3110" },
		{ 0x04280000, 0x24, 0x1, false, "0x04280000 +0x24 = 1" },
		{ 0x04280000, 0x34, 0x50000000, false, "0x04280000 +0x34 = 0x50000000" },
		{ 0x04251000, 0x00, 0x11000000, false, "0x04251000 +0 = 0x11000000" },
	};
	u32 i, v;

	if (!ramfix)
		return;
	if (z50_usb_ramtest(core, "nothing (baseline)"))
		return;
	for (i = 0; i < ARRAY_SIZE(t); i++) {
		void __iomem *p = ioremap(t[i].pa, 0x100);

		if (!p)
			continue;
		v = readl(p + t[i].off);
		Z50_USB_STEP("r22 next: %s, now %#x", t[i].name, v);
		writel(t[i].or ? v | t[i].val : t[i].val, p + t[i].off);
		mdelay(2);
		pr_notice("z50: usb: r22 %s: reads %#x; page +0..+0x1c %x %x %x %x %x %x %x %x\n", t[i].name,
			  readl(p + t[i].off), readl(p), readl(p + 4), readl(p + 8), readl(p + 0xc), readl(p + 0x10),
			  readl(p + 0x14), readl(p + 0x18), readl(p + 0x1c));
		iounmap(p);
		if (z50_usb_ramtest(core, t[i].name)) {
			Z50_USB_STEP("r22: event address accepted after: %s", t[i].name);
			return;
		}
	}
	Z50_USB_STEP("r22: no step made the event address writable");
}

/* linux-r25: RAM_PD (EG 0x101d95d2/0x101d961c): bit = SRAM domain powered down; stock 0/0, SAPP 0x61c80040/1 */
static int rampd; /* r40: default off; full RAM_PD clear hung r29/r36. */
module_param(rampd, int, 0644);
/* r41: USBTRACE3 camera run 2 (usbtrace/camera-runs/run2-usbtrace3-*): stock clears RAM_PD bits one by one at
 * boot and does not touch them at USB init (0x58 = 0x20000000, 0x5c = 0, GEVNTADR powered). Every bit SAPP leaves
 * set belongs to a non-USB block except bit 6, which EG FUN_104e1808 clears after 0x04280024 = 1 and one tick.
 * Only that bit, read-modify-write as EG 0x101d95d2; rampd6=0 on the command line turns it off. */
static int rampd6 = 1;
module_param(rampd6, int, 0644);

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

/* r29: finish the EG init sequence without the r26 global-reset sweep.
 * The r26 final reset (0x100 -> 0 -> 0x101) reset CKCTL/PHY back to defaults:
 * run28 pgdump has CKCTL=0x408, PHY[0]=0, although the setup logged 0x403.
 * EG 103697ca uses only the controller reset then CSFTRST; 10369890 flushes
 * FIFOs before programming the event buffer. Never reset the whole block here.
 */
static void z50_usb_r29(void __iomem *core, void __iomem *glue, void __iomem *phy)
{
	u32 v, old, i;

	Z50_USB_STEP("r29 before CSFTRST: CKCTL %#x PHY %#x/%#x PIPE %#x DCTL %#x",
		readl(glue), readl(phy), readl(phy + 4), readl(core + 0x2c0), readl(core + 0x704));
	z50_usb_ramtest(core, "r29 before CSFTRST");
	writel((readl(core + 0x704) & 0x5fff1e00u) | BIT(30), core + 0x704);
	for (i = 0; i < 1000; i++) {
		if (!(readl(core + 0x704) & BIT(30)))
			break;
		udelay(100);
	}
	v = readl(core + 0x704);
	Z50_USB_STEP("r29 CSFTRST %s polls %u DCTL %#x CKCTL %#x PHY %#x/%#x",
		v & BIT(30) ? "TIMEOUT" : "complete", i, v, readl(glue), readl(phy), readl(phy + 4));
	if (v & BIT(30))
		return;
	writel(((readl(glue + 8) & ~0x3fu) | 0x10) & ~0x80000040u, glue + 8);
	z50_usb_ramtest(core, "r29 after CSFTRST");

	/* EG FUN_10369464(10, 0): DGCMD_ALL_FIFO_FLUSH, no completion IRQ. */
	writel(0, core + 0x710);
	writel(0x40a, core + 0x714);
	for (i = 0; i < 1000; i++) {
		if (!(readl(core + 0x714) & BIT(10)))
			break;
		udelay(100);
	}
	v = readl(core + 0x714);
	Z50_USB_STEP("r29 ALL_FIFO_FLUSH %s polls %u DGCMD %#x status %u",
		v & BIT(10) ? "TIMEOUT" : "complete", i, v, (v >> 12) & 15);
	z50_usb_ramtest(core, "r29 after ALL_FIFO_FLUSH");

	/* Remaining global setup from EG. DMA/event/endpoint ownership stays with dwc3. */
	writel(readl(core + 0x10c) & 0xcff81fffu, core + 0x10c);
	writel((readl(core + 0x110) & 0x63dc7u) | 0x2ee00000u, core + 0x110);
	writel(((readl(core + 0x12c) & 0x3fffffu) + 0xa400000u) & 0xffe3ffffu, core + 0x12c);
	writel(readl(core + 0x11c) & 0x3eff81ffu, core + 0x11c);
	writel(readl(core + 0x200) & 0xe1febecfu, core + 0x200);
	z50_usb_ramtest(core, "r29 EG global config");

	/* Linux DEVSELECT is bits 7:4, not bits 3:0 (those select an endpoint).
	 * Debug output is state, not proof that the SRAM is powered or unpowered. */
	old = readl(core + 0x170);
	for (i = 0; i < 16; i++) {
		writel(i << 4, core + 0x170);
		pr_notice("z50: usb: r29 LSP devsel %u mux %#x data %#x BMU %#x\n",
			i, readl(core + 0x170), readl(core + 0x174), readl(core + 0x16c));
	}
	writel(old, core + 0x170);
	old = readl(core + 0x160);
	for (i = 0; i < 9; i++) {
		writel(i << 5, core + 0x160);
		pr_notice("z50: usb: r29 FIFO type %u space %#x\n", i, readl(core + 0x160));
	}
	writel(old & 0x1ff, core + 0x160);
}

/* r40: removed TG probe: run39 ended on its unrelated powered-off MMIO read. */

/* r42 (doc mv10/docs/41 section 10.6): 0x2aa31108 is a PHY status the firmware never writes; bit 4 is set
 * without the cable (stock USBCLK 1: 0x50, GEVNTADR 0 like SAPP) and clear with it (stock USB up: 0x40).
 * r41 tested the event address at 52 s with 0x50 and the cable came later (0x40 at 120 s, GEVNTADR still 0).
 * Stock initialises the USB core only after the cable: wait for it before CSFTRST, the address test and dwc3. */
/* r43: 0 - r42 waited 350 s with the cable in and bit 4 stayed set (run42): it is not a cable flag */
static int cable_wait;		/* seconds; 0 = do not wait */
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
			pr_notice("z50: usb: r42: no cable after %u s: 0x2aa31108 %#x DSTS %#x\n",
				  (t + 1) / 10, st, readl(core + 0x70c));
	}
	msleep(500);
	Z50_USB_STEP("r42: %s after %u.%u s: 0x2aa31108 %#x DSTS %#x GEVNTADR %#x:%#x",
		     st & BIT(4) ? "NO CABLE, going on" : "cable present", t / 10, t % 10,
		     readl(phy + 0x88), readl(core + 0x70c), readl(core + 0x404), readl(core + 0x400));
	z50_usb_ramtest(core, "r42 after cable");
}

/*
 * linux-r44: matrix of the candidates left after r15-r43 (doc mv10/docs/45), one step at a time while the
 * controller is still halted (before the driver), each followed by two independent tests: the event-buffer
 * address (z50_usb_ramtest) and the USB block SRAM window 0x2AA10040 (stock with USB up: live data; SAPP: 0,
 * a write does not hold). The first step after which either holds ends the matrix and its state is kept.
 * Order: diagnostics, then the stock values of the readable words that still differ (RAM_PD bits one by one,
 * power domain bits 6/7 as EG 0x101d9444, 0x2AA20800), the never-written candidates (0x04281280 "CKCTL",
 * NIC remap bits 4..7), and last the 0x3C clock bits 1/4/6 (they stopped the SD card from the loader in r33).
 */
static int r44;		/* r44 on camera: no step helped; 0x3C bit 4 ended the card log */
module_param(r44, int, 0644);

/*
 * linux-r45: USBTRACE4 on camera (USBTR4A/B): stock GEVNTADR write test DEAD from boot through IRQ 237 and
 * ALIVE first at 0x1036aed8, with the same 0x042810xx clock/RAM_PD words. In between, USB start 0x1030ba42
 * calls 0x10331b42 -> 0x10332850(0) -> 0x10330444(h, 2, 0): [0x2B000004] bit 3 = 0 (0x3C -> 0x34, the
 * value of the stock page). Linux wrote 0x3C (module start 0x103303c2) and never cleared it.
 */
static int r45 = 1;
module_param(r45, int, 0644);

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

static int z50_usb_bringup(void *data)
{
	struct device_node *np = data;
	void __iomem *glue, *rst, *phy, *core, *exiu, *pin, *pd_r41;
	u32 v, id;
	bool ok;
	int i;

	msleep(35000);
	glue = z50_map(0x2aa20000);
	rst = z50_map(0x2b100000);
	phy = z50_map(0x2aa31080);
	core = z50_map(0x2aa0c000);
	exiu = z50_map(0x2b000000);
	pin = z50_map(0x0428101c);
	pd_r41 = z50_map(0x04281000);
	if (!glue || !rst || !phy || !core || !exiu || !pin || !pd_r41) {
		pr_notice("z50: usb: ioremap failed\n");
		return -ENOMEM;
	}
	{
		u32 p = z50_probe_readl(pin, &ok);
		bool ok1, ok2, ok3, ok4;
		u32 r0 = z50_probe_readl(rst, &ok1), r4 = z50_probe_readl(rst + 4, &ok2);
		u32 r8 = z50_probe_readl(rst + 8, &ok3), rc = z50_probe_readl(rst + 0xc, &ok4);

		Z50_USB_STEP("before: 0x0428101c %s %#x; 0x2b100000 +0 %#x +4 %#x +8 %#x +c %#x (%s)",
			     ok ? "=" : "ABORT", p, r0, r4, r8, rc, ok1 && ok2 && ok3 && ok4 ? "ok" : "ABORT");
		if (!ok || !ok1) {
			Z50_USB_STEP("control registers not readable, USB skipped");
			return 0;
		}
	}
	{
		unsigned long flags;
		bool ok4;
		u32 e4 = z50_probe_readl(exiu + 4, &ok4);

		raw_spin_lock_irqsave(&klog_lock, flags);
		gate_keep = 0x8;			/* FUN_103303c2: [0x28000000] = 0xF */
		writel(readl(gate) | 0xf, gate);
		dsb(sy);
		raw_spin_unlock_irqrestore(&klog_lock, flags);
		if (ok4)
			writel(0x3c, exiu + 4);		/* FUN_103303c2: [0x2B000004] = 0x3C */
		dsb(sy);
		mdelay(2);
		Z50_USB_STEP("r12: gate 0x28000000 |= 0xf (bit 3 kept), 0x2b000004 %#x -> %#x; next: reset release",
			     e4, ok4 ? readl(exiu + 4) : 0);
	}
	z50_usb_rampd();
	writel(0x11, pin);			/* FUN_101d91da(gpio, 7, 0x11) */
	writel(0, rst);				/* FUN_10330770(h, 1, 1): resets asserted */
	writel(0, rst + 8);			/* FUN_10330794(h, {0, 0, 0}) */
	writel(0, rst + 0xc);
	writel(0, rst + 4);			/* FUN_10330786(h, 1) */
	writel(1, rst + 8);			/* FUN_10330794(h, {1, 0, 0}) */
	writel(0, rst + 0xc);
	dsb(sy);
	mdelay(1);
	writel(0x101, rst);			/* FUN_10330770(h, 0, 0): resets released */
	dsb(sy);
	mdelay(5);
	Z50_USB_STEP("power-up done: 0x0428101c %#x; 0x2b100000 +0 %#x +4 %#x +8 %#x +c %#x; next: probe 0x2aa20000",
		     readl(pin), readl(rst), readl(rst + 4), readl(rst + 8), readl(rst + 0xc));
	if (r45) {
		u32 e4 = readl(exiu + 4);

		/* USB start after 0x10330786(h, 1) and 0x103318c2(1) (= rst +4 0, +8 1, +c 0 above) */
		writel(e4 & ~BIT(3), exiu + 4);	/* 0x10332850(0) -> 0x10330444(h, 2, 0) */
		dsb(sy);
		mdelay(2);
		Z50_USB_STEP("r45: 0x2b000004 %#x -> %#x (stock USB start clears bit 3)", e4, readl(exiu + 4));
	}
	{
		static const u32 pa[] = { 0x2aa20000, 0x2aa20008, 0x2aa20800, 0x2aa0c120, 0x2aa31080 };
		void __iomem *va[] = { glue, glue + 8, glue + 0x800, core + 0x120, phy };
		bool any = false;

		for (i = 0; i < ARRAY_SIZE(pa); i++) {
			v = z50_probe_readl(va[i], &ok);
			Z50_USB_STEP("probe %#x: %s %#x", pa[i], ok ? "read" : "EXTERNAL ABORT", v);
			any |= !ok;
		}
		if (any) {
			Z50_USB_STEP("the USB block still aborts after the reset release, USB skipped");
			return 0;
		}
	}
	/* FUN_103697ca: glue clocks, controller reset pulse, PIPE/PHY settings */
	v = readl(glue);
	writel((v & ~0xfu) | 3, glue);
	writel(0x100, rst);
	mdelay(1);
	writel(0x101, rst);
	mdelay(1);
	Z50_USB_STEP("glue +0 %#x -> %#x, controller reset pulsed; glue +8 %#x +0x800 %#x", v, readl(glue),
		     readl(glue + 8), readl(glue + 0x800));
	id = readl(core + 0x120);
	Z50_USB_STEP("GSNPSID = %#x GCTL = %#x GUSB2PHYCFG = %#x GUSB3PIPECTL = %#x DCTL = %#x",
		     id, readl(core + 0x110), readl(core + 0x200), readl(core + 0x2c0), readl(core + 0x704));
	if (r45) {
		void __iomem *win = ioremap(0x2aa10000, 0x1000);
		bool adr = z50_usb_ramtest(core, "r45 after 0x2b000004 bit 3 clear"), ram = win && z50_usb_r44_win(win);

		Z50_USB_STEP("r45 result: GEVNTADR %s, SRAM 0x2aa10040 %s, GDBGBMU %#x, 0x2b000004 %#x",
			     adr ? "HOLDS" : "dead", ram ? "HOLDS" : "dead", readl(core + 0x16c), readl(exiu + 4));
		if (win)
			iounmap(win);
	}
	writel(readl(core + 0x2c0) & ~0x58000u, core + 0x2c0);
	writel(0x1026, phy);
	writel(1, phy + 4);
	v = readl(glue + 8);
	writel(((v & ~0x3fu) | 0x10) & ~0x80000040u, glue + 8);
	if ((id & 0xffff0000) != 0x55330000 && (id & 0xffff0000) != 0x33310000) {
		Z50_USB_STEP("no DWC3 ID, USB stays off");
		return 0;
	}
	z50_usb_wait_cable(core, phy);
	z50_usb_r29(core, glue, phy);
	z50_usb_dumpw("sysctl", 0x04281000, 0x80);
	z50_usb_dumpw("rst", 0x2b100000, 0x100);
	/* Unidentified +0x10000 window is not an SRAM health test. */
	z50_usb_dumpw("phy", 0x2aa31100, 0x20);
	z50_usb_dumpw("phy2", 0x2aa32100, 0x20);
	z50_usb_dumpw("hwparams", 0x2aa0c140, 0x20);
	z50_usb_irq_route(exiu);
	Z50_USB_STEP("DWC3 revision %#x, creating the controller (dwc3 + g_serial ttyGS0)", id);
	usb_core = core;
	usb_gicd = z50_map(0x04301000);
	if (usb_gicd) {
		Z50_USB_STEP("GIC SPI 192..287 enable %#x %#x %#x pending %#x %#x %#x; poller %s",
			     readl(usb_gicd + 0x118), readl(usb_gicd + 0x11c), readl(usb_gicd + 0x120),
			     readl(usb_gicd + 0x218), readl(usb_gicd + 0x21c), readl(usb_gicd + 0x220),
			     usb_poll ? "on" : "off");
		kthread_run(z50_usb_poller, NULL, "z50usbpoll");
	}
	z50_usb_ramfix(core);
	z50_usb_r44(core, glue);
	z50_usb_ramtest(core, "r40 before driver");
	Z50_USB_STEP("r41 before driver: RAM_PD 0x58 %#x 0x5c %#x GEVNTADR %#x:%#x",
		     readl(pd_r41 + 0x58), readl(pd_r41 + 0x5c), readl(core + 0x404), readl(core + 0x400));
	Z50_USB_STEP("of_platform_populate: %d", of_platform_populate(np, NULL, NULL, NULL));
	z50_usb_tryfix(core, glue, phy);
	Z50_USB_STEP("r29 after driver: CKCTL %#x PHY %#x/%#x PIPE %#x GCTL %#x",
		readl(glue), readl(phy), readl(phy + 4), readl(core + 0x2c0), readl(core + 0x110));
	{
		struct device_node *c = of_get_next_child(np, NULL);
		int virq = c ? irq_of_parse_and_map(c, 0) : 0;
		unsigned int t, printed = 0;

		unsigned int rewrites = 0, count, last_count = 0;
		u32 last_st = 0;
		bool held = false;

		/* r46: the link now runs (r45), watch the data path longer: 1 s steps for 300 s, then 5 s up to 600 s */
		for (t = 0; t <= 600; t += t < 300 ? 1 : 5) {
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
			count = virq > 0 ? kstat_irqs_usr(virq) : 0;
			/* KERNLOG is a 256 KiB ring: print on IRQ activity, a PHY change, or every 10 s */
			if (t < 30 || count != last_count || st != last_st || !(t % 10))
				pr_notice("z50: usb: t+%us: DSTS %#x DCTL %#x GEVNTCOUNT %#x GEVNTSIZ %#x ADR %#x phy %#x irq %d count %u kicks %u DALEPENA %#x DEPCMD %#x %#x %#x %#x\n",
					  t, readl(core + 0x70c), readl(core + 0x704), readl(core + 0x40c), readl(core + 0x408), adr,
					  st, virq, count, usb_kicks, readl(core + 0x720), readl(core + 0x80c), readl(core + 0x81c),
					  readl(core + 0x82c), readl(core + 0x83c));
			last_count = count;
			last_st = st;
			while (printed < usb_snaps) {
				pr_notice("z50: usb: events waiting, GIC SPI pending 192..287: %#x %#x %#x\n",
					  usb_snap[printed][0], usb_snap[printed][1], usb_snap[printed][2]);
				printed++;
			}
			msleep(t < 300 ? 1000 : 5000);
		}
	}
	return 0;
}

static int __init z50_usb_start(void)
{
	struct device_node *np = of_find_compatible_node(NULL, NULL, "nikon,z50-usb-glue");

	if (np && z50_on_camera())
		kthread_run(z50_usb_bringup, np, "z50usb");
	return 0;
}
late_initcall(z50_usb_start);

/*
 * linux-r7: SD card driver. Stock firmware (FUN_1026adfe): the card host at 0x2A100000 is the
 * Milbeaut F_SDH30 bridge (+0x200 soft reset, +0x210 WP/CD, +0x230 CDR) on INTID 230, i.e. the
 * mainline sdhci-milbeaut driver. Its "core" clock rate sets the bridge's base clock (CR_SET
 * BCLKFREQ = rate / 4 MHz), so the rate is taken from what the boot ROM programmed.
 *
 * The PIO card console and the driver must never drive the host together. The whole boot and the
 * selftest are logged by PIO first; 20 s after late init the console switches to a RAM shadow,
 * the "nikon,z50-sd-handover" child (sdhci) is created, and a kthread writes the dirty KERNLOG
 * sectors through mmcblk0 (same LBAs, nothing else on the card is written).
 */
static struct block_device *klog_bdev;

static int z50_klog_write_bdev(u32 index, struct page *page)
{
	u64 at = (u64)klog_arg0 + (u64)index * klog_step;
	sector_t sector = klog_step == 1 ? at : at >> 9;	/* SDHC block address or SDSC byte address */
	struct bio *bio = bio_alloc(klog_bdev, 1, REQ_OP_WRITE | REQ_SYNC | REQ_FUA, GFP_KERNEL);
	int err;

	bio->bi_iter.bi_sector = sector;
	__bio_add_page(bio, page, 512, 0);
	err = submit_bio_wait(bio);
	bio_put(bio);
	return err;
}

static int z50_klog_flusher(void *unused)
{
	struct page *page = alloc_page(GFP_KERNEL);
	unsigned long flags;
	int tries, written = 0, failed = 0;
	u32 i;

	if (!page)
		return -ENOMEM;
	for (tries = 0; tries < 120 && !klog_bdev; tries++) {
		struct block_device *b = blkdev_get_by_dev(MKDEV(MMC_BLOCK_MAJOR, 0), FMODE_WRITE, NULL);

		if (!IS_ERR(b))
			klog_bdev = b;
		else
			msleep(500);
	}
	if (!klog_bdev) {
		pr_notice("z50: card log: mmcblk0 never appeared, the log after the hand-over stays in RAM\n");
		return -ENODEV;
	}
	pr_notice("z50: card log: mmcblk0 open, KERNLOG sectors now written through the block layer\n");
	for (;;) {
		for (i = 0; i < klog_count; i++) {
			if (!test_and_clear_bit(i, klog_dirty))
				continue;
			raw_spin_lock_irqsave(&klog_lock, flags);
			memcpy(page_address(page), klog_shadow[i], 512);
			raw_spin_unlock_irqrestore(&klog_lock, flags);
			if (z50_klog_write_bdev(i, page)) {
				klog_errors++;
				if (failed++ < 3)
					pr_notice("z50: card log: block write of sector %u failed\n", i);
			} else if (!written++) {
				pr_notice("z50: card log: first block-layer write done (sector %u)\n", i);
			}
		}
		msleep(300);
	}
	return 0;
}

static void z50_sd_clocks(void)	/* runs from the hand-over kthread, after init memory is freed */
{
	struct clk_hw *hw;
	u32 cr, caps, rate;

	writel(readl(gate) | 7 | gate_keep, gate);	/* stays open from here on: the driver owns the host */
	dsb(sy);
	cr = readl(sd + 0x220);
	caps = readl(sd + 0x40);
	rate = ((cr >> 8) & 0x3f) * 4000000;
	if (!rate)
		rate = ((caps >> 8) & 0xff) * 1000000;
	if (!rate)
		rate = 50000000;
	pr_notice("z50: sd: CR_SET %#x CAPS %#x CDR %#x WP_CD %#x -> core clock %u Hz\n",
		  cr, caps, readl(sd + 0x230), readl(sd + 0x210), rate);
	hw = clk_hw_register_fixed_rate(NULL, "z50-sd-core", NULL, 0, rate);
	if (!IS_ERR(hw))
		clk_hw_register_clkdev(hw, "core", "2a100000.mmc");
	hw = clk_hw_register_fixed_rate(NULL, "z50-sd-iface", NULL, 0, 100000000);
	if (!IS_ERR(hw))
		clk_hw_register_clkdev(hw, "iface", "2a100000.mmc");
}

/* Early PIO logging and SDHCI share one controller. The flusher and
 * spinlocked ownership transfer below remain mandatory at every delay. */
static unsigned int sd_handover_ms = 20000;
module_param(sd_handover_ms, uint, 0444);

static int z50_sd_handover(void *np)
{
	unsigned long flags;

	msleep(clamp_val(sd_handover_ms, 1000, 60000));
	pr_notice("z50: sd: hand-over: PIO card console stops, sdhci-milbeaut takes the host\n");
	z50_log_flush();
	raw_spin_lock_irqsave(&klog_lock, flags);
	klog_pio_off = true;
	raw_spin_unlock_irqrestore(&klog_lock, flags);
	z50_sd_clocks();
	kthread_run(z50_klog_flusher, NULL, "z50klog");
	pr_notice("z50: sd: creating the sdhci-milbeaut device: %d\n", of_platform_populate(np, NULL, NULL, NULL));
	return 0;
}

static int __init z50_sd_start(void)
{
	struct device_node *np = of_find_compatible_node(NULL, NULL, "nikon,z50-sd-handover");

	if (!np || !sd || !z50_on_camera())
		return 0;
	kthread_run(z50_sd_handover, np, "z50sd");
	return 0;
}
late_initcall(z50_sd_start);

/*
 * linux-r13: LCD. Register values from the S70L stock dump with the screen on (see the r13 edit
 * script); buffer addresses point into the 4 MiB no-map region at 0xDFC00000 that the DT also hands
 * to simple-framebuffer (/dev/fb0, r5g6b5 720x480, stride 1440). Enable-like +0x100 words go last.
 */
#define Z50_FB_PHYS	0xdfc00000
static const u32 z50_lcd_regs[][2] = {
	{ 0x20140208, 0x03020100 },
	{ 0x20140404, 0x00000101 },
	{ 0x20140408, 0x00000101 },
	{ 0x20140414, 0x00000040 },
	{ 0x20140420, 0x80000000 },
	{ 0x20140424, 0x00008000 },
	{ 0x20140438, 0xffffffff },
	{ 0x20140440, 0x80000000 },
	{ 0x20140444, 0x00008000 },
	{ 0x20140448, 0x80000000 },
	{ 0x2014044c, 0x00008000 },
	{ 0x20140458, 0x80000000 },
	{ 0x2014045c, 0x00008000 },
	{ 0x20140460, 0x80000000 },
	{ 0x20140464, 0x00008000 },
	{ 0x20140468, 0x00010000 },
	{ 0x20140470, 0x00000202 },
	{ 0x20140488, 0x00010000 },
	{ 0x20140490, 0x00008000 },
	{ 0x20140494, 0x00008000 },
	{ 0x201404a0, 0x00004000 },
	{ 0x201404a4, 0x000059c0 },
	{ 0x201404a8, 0xea004000 },
	{ 0x201404ac, 0x0000d250 },
	{ 0x201404b0, 0x71704000 },
	{ 0x201404b4, 0x0000fff0 },
	{ 0x201404d0, 0x00000400 },
	{ 0x201404d8, 0x04000000 },
	{ 0x201404e4, 0x00000400 },
	{ 0x20140500, 0x000000ff },
	{ 0x20141200, 0x00000002 },
	{ 0x20141224, 0x00000001 },
	{ 0x20141300, 0x00000011 },
	{ 0x20141308, 0x02000200 },
	{ 0x2014130c, 0x00000400 },
	{ 0x20141310, 0x00000010 },
	{ 0x20141314, 0x00000010 },
	{ 0x20141318, 0x00000101 },
	{ 0x2014131c, 0x00000100 },
	{ 0x20141328, 0x000001e0 },
	{ 0x2014132c, 0x00000280 },
	{ 0x20141480, 0x00003210 },
	{ 0x20141490, 0x25901320 },
	{ 0x20141494, 0x00000750 },
	{ 0x20141498, 0xead0f530 },
	{ 0x2014149c, 0x00002000 },
	{ 0x201414a0, 0xe5302000 },
	{ 0x201414a4, 0x0000fad0 },
	{ 0x201414b0, 0x00010000 },
	{ 0x201414b8, 0x0000ffff },
	{ 0x201414bc, 0x00008000 },
	{ 0x201414c0, 0x0000ffff },
	{ 0x201414c4, 0x00008000 },
	{ 0x201414c8, 0x0000ffff },
	{ 0x201414d0, 0x00210210 },
	{ 0x201414e0, 0x809dabb6 },
	{ 0x201414e4, 0xc7daecf1 },
	{ 0x201414f0, 0x00004000 },
	{ 0x201414f4, 0x000059c0 },
	{ 0x201414f8, 0xea004000 },
	{ 0x201414fc, 0x0000d250 },
	{ 0x20141500, 0x71704000 },
	{ 0x20141504, 0x0000fff0 },
	{ 0x20141608, 0x00080008 },
	{ 0x2014160c, 0x00020002 },
	{ 0x20141610, 0x00040004 },
	{ 0x20141900, 0x00080008 },
	{ 0x20141904, 0x00080008 },
	{ 0x20141908, 0x00080008 },
	{ 0x2014190c, 0x00080008 },
	{ 0x20141910, 0x00080008 },
	{ 0x20141914, 0x00080008 },
	{ 0x20141918, 0x00080008 },
	{ 0x2014191c, 0x00080008 },
	{ 0x20141920, 0x00080008 },
	{ 0x20141924, 0x00080008 },
	{ 0x20141928, 0x00080008 },
	{ 0x2014192c, 0x00080008 },
	{ 0x20141930, 0x00080008 },
	{ 0x20141934, 0x00080008 },
	{ 0x20141938, 0x00080008 },
	{ 0x2014193c, 0x00080008 },
	{ 0x20141940, 0x00080008 },
	{ 0x20141944, 0x00080008 },
	{ 0x20141948, 0x00080008 },
	{ 0x2014194c, 0x00080008 },
	{ 0x20141950, 0x00080008 },
	{ 0x20141954, 0x00080008 },
	{ 0x20141958, 0x00080008 },
	{ 0x2014195c, 0x00080008 },
	{ 0x20141960, 0x00080008 },
	{ 0x20141964, 0x00080008 },
	{ 0x20141968, 0x00080008 },
	{ 0x2014196c, 0x00080008 },
	{ 0x20141970, 0x00080008 },
	{ 0x20141974, 0x00080008 },
	{ 0x20141978, 0x00080008 },
	{ 0x2014197c, 0x00080008 },
	{ 0x20141980, 0x00080008 },
	{ 0x20141984, 0x00080008 },
	{ 0x20141988, 0x00080008 },
	{ 0x2014198c, 0x00080008 },
	{ 0x20141990, 0x00080008 },
	{ 0x20141994, 0x00080008 },
	{ 0x20141998, 0x00080008 },
	{ 0x2014199c, 0x00080008 },
	{ 0x201419a0, 0x00080008 },
	{ 0x201419a4, 0x00080008 },
	{ 0x20141a00, 0x00020002 },
	{ 0x20141a04, 0x00020002 },
	{ 0x20141a08, 0x00020002 },
	{ 0x20141a0c, 0x00020002 },
	{ 0x20141a10, 0x00020002 },
	{ 0x20141a14, 0x00020002 },
	{ 0x20141a18, 0x00020002 },
	{ 0x20141a1c, 0x00020002 },
	{ 0x20141a20, 0x00020002 },
	{ 0x20141a24, 0x00020002 },
	{ 0x20141a28, 0x00020002 },
	{ 0x20141a2c, 0x00020002 },
	{ 0x20141a30, 0x00020002 },
	{ 0x20141a34, 0x00020002 },
	{ 0x20141a38, 0x00020002 },
	{ 0x20141a3c, 0x00020002 },
	{ 0x20141a40, 0x00020002 },
	{ 0x20141a44, 0x00020002 },
	{ 0x20141a48, 0x00020002 },
	{ 0x20141a4c, 0x00020002 },
	{ 0x20141a50, 0x00020002 },
	{ 0x20141a54, 0x00020002 },
	{ 0x20141a58, 0x00020002 },
	{ 0x20141a5c, 0x00020002 },
	{ 0x20141a60, 0x00020002 },
	{ 0x20141a64, 0x00020002 },
	{ 0x20141a68, 0x00020002 },
	{ 0x20141a6c, 0x00020002 },
	{ 0x20141a70, 0x00020002 },
	{ 0x20141a74, 0x00020002 },
	{ 0x20141a78, 0x00020002 },
	{ 0x20141a7c, 0x00020002 },
	{ 0x20141a80, 0x00020002 },
	{ 0x20141a84, 0x00020002 },
	{ 0x20141a88, 0x00020002 },
	{ 0x20141a8c, 0x00020002 },
	{ 0x20141a90, 0x00020002 },
	{ 0x20141a94, 0x00020002 },
	{ 0x20141a98, 0x00020002 },
	{ 0x20141a9c, 0x00020002 },
	{ 0x20141aa0, 0x00020002 },
	{ 0x20141aa4, 0x00020002 },
	{ 0x20141c08, 0x00000029 },
	{ 0x20142210, 0x03020100 },
	{ 0x20142604, 0x00000002 },
	{ 0x20142814, 0x00000101 },
	{ 0x20142818, 0x00000101 },
	{ 0x20142820, 0x00072613 },
	{ 0x20142824, 0x0020ebf5 },
	{ 0x20142828, 0x00fbe520 },
	{ 0x20142834, 0x00000100 },
	{ 0x20142838, 0x00000080 },
	{ 0x2014283c, 0x00000080 },
	{ 0x20142840, 0x005a0040 },
	{ 0x20142844, 0x00d3ea40 },
	{ 0x20142848, 0x00ff7140 },
	{ 0x20143210, 0x03020100 },
	{ 0x20143604, 0x00000002 },
	{ 0x20143814, 0x00000101 },
	{ 0x20143818, 0x00000101 },
	{ 0x20143820, 0x00072613 },
	{ 0x20143824, 0x0020ebf5 },
	{ 0x20143828, 0x00fbe520 },
	{ 0x20143834, 0x00000100 },
	{ 0x20143838, 0x00000080 },
	{ 0x2014383c, 0x00000080 },
	{ 0x20143840, 0x005a0040 },
	{ 0x20143844, 0x00d3ea40 },
	{ 0x20143848, 0x00ff7140 },
	{ 0x20144110, 0x00000001 },
	{ 0x20144200, 0x00300004 },
	{ 0x20144204, 0x019402d0 },
	{ 0x20144208, 0x03020100 },
	{ 0x20144210, 0xdfe00000 },
	{ 0x20144220, 0xdfe80000 },
	{ 0x20144240, 0x00000300 },
	{ 0x20144250, 0x00000300 },
	{ 0x20144404, 0x00000101 },
	{ 0x20144408, 0x00000101 },
	{ 0x20144410, 0x00000200 },
	{ 0x20144414, 0x00c00100 },
	{ 0x20144418, 0x000000c0 },
	{ 0x20144420, 0x59004d00 },
	{ 0x20144424, 0x0000fe00 },
	{ 0x20144438, 0xffffffff },
	{ 0x20144440, 0x80000000 },
	{ 0x20144444, 0x00008000 },
	{ 0x20144448, 0x80000000 },
	{ 0x2014444c, 0x00008000 },
	{ 0x20144458, 0x80000000 },
	{ 0x2014445c, 0x00008000 },
	{ 0x20144460, 0x80000000 },
	{ 0x20144464, 0x00008000 },
	{ 0x20144468, 0x00010000 },
	{ 0x20144470, 0x00000202 },
	{ 0x20144488, 0x00010000 },
	{ 0x20144490, 0x00008000 },
	{ 0x20144494, 0x00008000 },
	{ 0x201444a0, 0x00004000 },
	{ 0x201444a4, 0x00005a00 },
	{ 0x201444a8, 0xea004000 },
	{ 0x201444ac, 0x0000d200 },
	{ 0x201444b0, 0x71004000 },
	{ 0x201444c0, 0x01010606 },
	{ 0x201444d0, 0x0f950489 },
	{ 0x201444d4, 0x00000fe2 },
	{ 0x201444d8, 0x04150fdf },
	{ 0x201444dc, 0x0000000c },
	{ 0x201444e0, 0x00430003 },
	{ 0x201444e4, 0x000003ba },
	{ 0x201444f0, 0x00000001 },
	{ 0x20144500, 0x000000ff },
	{ 0x20144600, 0x00260000 },
	{ 0x20145200, 0x00000013 },
	{ 0x20145208, 0x00000100 },
	{ 0x2014520c, 0x00000003 },
	{ 0x20145210, 0x0011f1f1 },
	{ 0x20145220, 0x00000001 },
	{ 0x20145224, 0x00000001 },
	{ 0x20145300, 0x00000011 },
	{ 0x20145308, 0x020d020d },
	{ 0x2014530c, 0x0000035a },
	{ 0x20145310, 0x00010001 },
	{ 0x20145314, 0x00000001 },
	{ 0x20145318, 0x00001515 },
	{ 0x2014531c, 0x00000051 },
	{ 0x20145328, 0x000001e0 },
	{ 0x2014532c, 0x000002d0 },
	{ 0x20145400, 0x00000041 },
	{ 0x20145480, 0x00002310 },
	{ 0x20145490, 0x26001300 },
	{ 0x20145494, 0x00000700 },
	{ 0x20145498, 0xeb00f500 },
	{ 0x2014549c, 0x00002000 },
	{ 0x201454a0, 0xe5002000 },
	{ 0x201454a4, 0x0000fb00 },
	{ 0x201454b0, 0x00010000 },
	{ 0x201454b8, 0x0000ffff },
	{ 0x201454bc, 0x00008000 },
	{ 0x201454c0, 0x0000ffff },
	{ 0x201454c4, 0x00008000 },
	{ 0x201454c8, 0x0000ffff },
	{ 0x201454d0, 0x00002310 },
	{ 0x201454f0, 0x00004000 },
	{ 0x201454f4, 0x00005a00 },
	{ 0x201454f8, 0xea004000 },
	{ 0x201454fc, 0x0000d200 },
	{ 0x20145500, 0x71004000 },
	{ 0x20145510, 0x00000202 },
	{ 0x20145600, 0x00780000 },
	{ 0x20145604, 0x000000b4 },
	{ 0x20145608, 0x01e002d0 },
	{ 0x2014560c, 0x00020002 },
	{ 0x20145610, 0x00b40078 },
	{ 0x20145614, 0x00020002 },
	{ 0x20145618, 0x01000000 },
	{ 0x20145800, 0x00bc0172 },
	{ 0x20145900, 0x004a004a },
	{ 0x20145904, 0x00080008 },
	{ 0x20145908, 0x00080008 },
	{ 0x2014590c, 0x00080008 },
	{ 0x20145910, 0x00080008 },
	{ 0x20145914, 0x00080008 },
	{ 0x20145918, 0x00080008 },
	{ 0x2014591c, 0x00080008 },
	{ 0x20145920, 0x00080008 },
	{ 0x20145924, 0x00080008 },
	{ 0x20145928, 0x00080008 },
	{ 0x2014592c, 0x00080008 },
	{ 0x20145930, 0x00080008 },
	{ 0x20145934, 0x00080008 },
	{ 0x20145938, 0x00080008 },
	{ 0x2014593c, 0x00080008 },
	{ 0x20145940, 0x00080008 },
	{ 0x20145944, 0x00080008 },
	{ 0x20145948, 0x00080008 },
	{ 0x2014594c, 0x00080008 },
	{ 0x20145950, 0x00080008 },
	{ 0x20145954, 0x00080008 },
	{ 0x20145958, 0x00080008 },
	{ 0x2014595c, 0x00080008 },
	{ 0x20145960, 0x00080008 },
	{ 0x20145964, 0x00080008 },
	{ 0x20145968, 0x00080008 },
	{ 0x2014596c, 0x00080008 },
	{ 0x20145970, 0x00080008 },
	{ 0x20145974, 0x00080008 },
	{ 0x20145978, 0x00080008 },
	{ 0x2014597c, 0x00080008 },
	{ 0x20145980, 0x00080008 },
	{ 0x20145984, 0x00080008 },
	{ 0x20145988, 0x00080008 },
	{ 0x2014598c, 0x00080008 },
	{ 0x20145990, 0x00080008 },
	{ 0x20145994, 0x00080008 },
	{ 0x20145998, 0x00080008 },
	{ 0x2014599c, 0x00080008 },
	{ 0x201459a0, 0x00080008 },
	{ 0x201459a4, 0x00080008 },
	{ 0x20145a00, 0x00020002 },
	{ 0x20145a04, 0x00020002 },
	{ 0x20145a08, 0x00020002 },
	{ 0x20145a0c, 0x00020002 },
	{ 0x20145a10, 0x00020002 },
	{ 0x20145a14, 0x00020002 },
	{ 0x20145a18, 0x00020002 },
	{ 0x20145a1c, 0x00020002 },
	{ 0x20145a20, 0x00020002 },
	{ 0x20145a24, 0x00020002 },
	{ 0x20145a28, 0x00020002 },
	{ 0x20145a2c, 0x00020002 },
	{ 0x20145a30, 0x00020002 },
	{ 0x20145a34, 0x00020002 },
	{ 0x20145a38, 0x00020002 },
	{ 0x20145a3c, 0x00020002 },
	{ 0x20145a40, 0x00020002 },
	{ 0x20145a44, 0x00020002 },
	{ 0x20145a48, 0x00020002 },
	{ 0x20145a4c, 0x00020002 },
	{ 0x20145a50, 0x00020002 },
	{ 0x20145a54, 0x00020002 },
	{ 0x20145a58, 0x00020002 },
	{ 0x20145a5c, 0x00020002 },
	{ 0x20145a60, 0x00020002 },
	{ 0x20145a64, 0x00020002 },
	{ 0x20145a68, 0x00020002 },
	{ 0x20145a6c, 0x00020002 },
	{ 0x20145a70, 0x00020002 },
	{ 0x20145a74, 0x00020002 },
	{ 0x20145a78, 0x00020002 },
	{ 0x20145a7c, 0x00020002 },
	{ 0x20145a80, 0x00020002 },
	{ 0x20145a84, 0x00020002 },
	{ 0x20145a88, 0x00020002 },
	{ 0x20145a8c, 0x00020002 },
	{ 0x20145a90, 0x00020002 },
	{ 0x20145a94, 0x00020002 },
	{ 0x20145a98, 0x00020002 },
	{ 0x20145a9c, 0x00020002 },
	{ 0x20145aa0, 0x00020002 },
	{ 0x20145aa4, 0x00020002 },
	{ 0x20145b00, 0x0000ffff },
	{ 0x20146110, 0x00000001 },
	{ 0x20146200, 0x00030006 },
	{ 0x20146204, 0x01e002d0 },
	{ 0x20146210, 0x02000301 },
	{ 0x20146218, 0x00000001 },
	{ 0x20146400, 0x01e002d0 },
	{ 0x20146440, 0xdfc00000 },
	{ 0x201464c0, 0xdfd00000 },
	{ 0x20146500, 0x000005a0 },
	{ 0x20146540, 0x000002d0 },
	{ 0x201465c0, 0x00000001 },
	{ 0x20146604, 0x00000003 },
	{ 0x20146814, 0x00000101 },
	{ 0x20146818, 0x00000101 },
	{ 0x20146820, 0x00072613 },
	{ 0x20146824, 0x0020ebf5 },
	{ 0x20146828, 0x00fbe520 },
	{ 0x20146834, 0x00000100 },
	{ 0x20146838, 0x00000080 },
	{ 0x2014683c, 0x00000080 },
	{ 0x20146840, 0x005a0040 },
	{ 0x20146844, 0x00d2ea40 },
	{ 0x20146848, 0x00007140 },
	{ 0x20147110, 0x00000001 },
	{ 0x20147210, 0x03020100 },
	{ 0x20147604, 0x00000002 },
	{ 0x20147814, 0x00000101 },
	{ 0x20147818, 0x00000101 },
	{ 0x20147820, 0x00072613 },
	{ 0x20147824, 0x0020ebf5 },
	{ 0x20147828, 0x00fbe520 },
	{ 0x20147834, 0x00000100 },
	{ 0x20147838, 0x00000080 },
	{ 0x2014783c, 0x00000080 },
	{ 0x20147840, 0x005a0040 },
	{ 0x20147844, 0x00d3ea40 },
	{ 0x20147848, 0x00ff7140 },
	{ 0x2014d000, 0x00000001 },
	{ 0x2014d004, 0x00000002 },
	{ 0x20140100, 0x00000002 },
	{ 0x20141100, 0x00000002 },
	{ 0x20142100, 0x00000002 },
	{ 0x20143100, 0x00000002 },
	{ 0x20144100, 0x00000003 },
	{ 0x20145100, 0x00000001 },
	{ 0x20146100, 0x00000003 },
	{ 0x20147100, 0x00000002 }
};

static u32 z50_lcd_rd(void __iomem *p)
{
	bool ok;
	u32 v = z50_probe_readl(p, &ok);

	return ok ? v : 0xdeadabcd;
}

/* linux-r14: 1 = start ~105 s after boot, 2 = start now, 0 = never; /sys/module/z50_stages/parameters/lcd_mode */
static int lcd_mode = 1;
module_param(lcd_mode, int, 0644);

static int z50_lcd_bringup(void *unused)
{
	void __iomem *lcd, *fb, *gpio = NULL;
	u32 i, x, y, c0, c1;
	bool ok;
	static const u16 bars[8] = { 0xffff, 0xffe0, 0x07ff, 0x07e0, 0xf81f, 0xf800, 0x001f, 0x0000 };

	for (i = 0; i < 100 && READ_ONCE(lcd_mode) == 1; i++)
		msleep(1000);
	if (!READ_ONCE(lcd_mode)) {
		pr_notice("z50: lcd: cancelled (lcd_mode 0)\n");
		return 0;
	}
	pr_notice("z50: lcd: SAPP state of the display controller 0x20140000:\n");
	msleep(400);
	for (i = 0; i < 8; i++)
		z50_dump_region(0x20140000 + i * 0x1000, 0x1000);
	z50_dump_region(0x2014c000, 0x100);
	z50_dump_region(0x2014d000, 0x200);
	z50_dump_region(0x2014e000, 0x100);
	lcd = ioremap(0x20140000, 0x10000);
	if (!lcd)
		return -ENOMEM;
	z50_probe_readl(lcd + 0x5300, &ok);
	if (!ok) {
		pr_notice("z50: lcd: controller aborts on the SAPP path, LCD skipped\n");
		return 0;
	}
	fb = ioremap_wc(Z50_FB_PHYS, 0x400000);
	if (fb) {
		for (y = 0; y < 480; y++)
			for (x = 0; x < 720; x++)
				writew(bars[x / 90], fb + (y * 720 + x) * 2);
		memset_io(fb + 0x100000, 0xff, 720 * 480);	/* alpha: opaque */
		memset_io(fb + 0x200000, 0x10, 0x80000);	/* live view Y: black */
		memset_io(fb + 0x280000, 0x80, 0x40000);	/* live view UV: neutral */
		wmb();
		pr_notice("z50: lcd: colour bars in the framebuffer at %#x, alpha opaque\n", Z50_FB_PHYS);
	}
	msleep(400);
	gpio = z50_map(0x04281000);
	if (gpio) {	/* linux-r15: EG FUN_10266606 */
		writel(BIT(13), gpio + 0x240);
		dsb(sy);
		udelay(100);
	}
	for (i = 0; i < 8; i++)
		writel(0, lcd + i * 0x1000);
	writel(0, lcd + 0xd100);
	writel(0, lcd + 0xe000);
	dsb(sy);
	udelay(100);
	if (gpio)
		writel(BIT(13), gpio + 0x140);
	dsb(sy);
	msleep(10);
	pr_notice("z50: lcd: r15 reset released: +0 %#x %#x %#x %#x %#x %#x %#x %#x, c000 %#x, d000 %#x %#x, e000 %#x\n",
		  z50_lcd_rd(lcd), z50_lcd_rd(lcd + 0x1000), z50_lcd_rd(lcd + 0x2000), z50_lcd_rd(lcd + 0x3000),
		  z50_lcd_rd(lcd + 0x4000), z50_lcd_rd(lcd + 0x5000), z50_lcd_rd(lcd + 0x6000), z50_lcd_rd(lcd + 0x7000),
		  z50_lcd_rd(lcd + 0xc000), z50_lcd_rd(lcd + 0xd000), z50_lcd_rd(lcd + 0xd100), z50_lcd_rd(lcd + 0xe000));
	msleep(400);
	c0 = z50_lcd_rd(lcd + 0xc0ac);
	for (i = 0; i < ARRAY_SIZE(z50_lcd_regs); i++)
		writel(z50_lcd_regs[i][1], lcd + (z50_lcd_regs[i][0] - 0x20140000));
	dsb(sy);
	pr_notice("z50: lcd: %u stock registers written\n", (u32)ARRAY_SIZE(z50_lcd_regs));
	if (gpio) {	/* linux-r15: EG power-on 0x102666ae */
		writel(BIT(13), gpio + 0x240);
		writel(BIT(14), gpio + 0x240);
		writel(BIT(10), gpio + 0x248);
		dsb(sy);
		pr_notice("z50: lcd: panel power GPIO set (port 2 bits 13 14, port 4 bit 10)\n");
	}
	msleep(1000);
	c1 = z50_lcd_rd(lcd + 0xc0ac);
	pr_notice("z50: lcd: out 0x20145300 %#x %#x %#x, ui 0x20146200 %#x 0x20146440 %#x, +100s %#x %#x %#x, c0ac %#x -> %#x\n",
		  z50_lcd_rd(lcd + 0x5300), z50_lcd_rd(lcd + 0x5308), z50_lcd_rd(lcd + 0x530c), z50_lcd_rd(lcd + 0x6200),
		  z50_lcd_rd(lcd + 0x6440), z50_lcd_rd(lcd + 0x5100), z50_lcd_rd(lcd + 0x6100), z50_lcd_rd(lcd + 0x4100), c0, c1);
	msleep(1000);
	for (i = 0; i < 3; i++) {
		pr_notice("z50: lcd: t+%us 0x2014c0ac %#x 0x2014c0a4 %#x 0x20145224 %#x 0x20145228 %#x\n", i * 2,
			  z50_lcd_rd(lcd + 0xc0ac), z50_lcd_rd(lcd + 0xc0a4), z50_lcd_rd(lcd + 0x5224), z50_lcd_rd(lcd + 0x5228));
		msleep(2000);
	}
	return 0;
}

static int __init z50_lcd_start(void)
{
	if (z50_on_camera())
		kthread_run(z50_lcd_bringup, NULL, "z50lcd");
	return 0;
}
late_initcall(z50_lcd_start);

/* linux-r14: heartbeat, so the card log shows when the camera was switched off or hung */
static int z50_heartbeat(void *unused)
{
	unsigned int t = 0;

	for (;;) {
		unsigned int step = t < 600 ? 10 : 60;

		msleep(step * 1000);
		t += step;
		pr_notice("z50: alive %us\n", t);
	}
	return 0;
}

static int __init z50_heartbeat_start(void)
{
	if (z50_on_camera())
		kthread_run(z50_heartbeat, NULL, "z50beat");
	return 0;
}
late_initcall(z50_heartbeat_start);

/*
 * linux-r18: main PLL 0x04264020 to the EG value (see the r18 edit script). EG changes it with two
 * plain stores at its reset entry, so the clock block switches glitch-free.
 */
static int pll_fix = 1;
module_param(pll_fix, int, 0644);

static u64 z50_speed_loop(void)
{
	u64 t0 = ktime_get_ns();
	volatile u32 n;

	for (n = 0; n < 4000000; n++)
		;
	return ktime_get_ns() - t0;
}

static int z50_pll_fix(void *unused)
{
	void __iomem *clk;
	unsigned long flags;
	u32 v0, v20, a20;
	u64 t0, t1;

	msleep(30000);
	clk = ioremap(0x04264000, 0x100);
	if (!clk)
		return -ENOMEM;
	v0 = readl(clk);
	v20 = readl(clk + 0x20);
	t0 = z50_speed_loop();
	pr_notice("z50: pll: 0x04264000 = %#x, +0x20 = %#x, +0x24 %#x +0x40 %#x; 4M-loop %llu us; pll_fix %d\n",
		  v0, v20, readl(clk + 0x24), readl(clk + 0x40), div_u64(t0, 1000), pll_fix);
	if (!pll_fix || v20 == 0x153b0803)
		return 0;
	pr_notice("z50: pll: next: +0x20 = 0x153b0803 (EG); if the log stops here, the PLL change hung the SoC\n");
	msleep(1500);
	local_irq_save(flags);
	writel(0x21, clk);
	writel(0x153b0803, clk + 0x20);
	dsb(sy);
	local_irq_restore(flags);
	msleep(100);
	a20 = readl(clk + 0x20);
	t1 = z50_speed_loop();
	pr_notice("z50: pll: done: +0x20 reads %#x; 4M-loop %llu us (was %llu us)\n", a20, div_u64(t1, 1000), div_u64(t0, 1000));
	return 0;
}

static int __init z50_pll_start(void)
{
	if (z50_on_camera())
		kthread_run(z50_pll_fix, NULL, "z50pll");
	return 0;
}
late_initcall(z50_pll_start);

/* linux-r21: page-head scan of 0x04200000-0x042fffff for the stock/SAPP diff (USB RAM power) */
static int scan042;
module_param(scan042, int, 0644);

static int z50_scan042(void *unused)
{
	u32 pa, j, w[16];
	bool ok;

	msleep(100000);
	if (!scan042)
		return 0;
	pr_notice("z50: scan: start 0x04000000-0x041fffff (16 words per 4 KiB page)\n");
	for (pa = 0x04000000; pa < 0x04200000; pa += 0x1000) {
		void __iomem *p;
		u32 nz = 0;

		pr_notice("z50: scan: next %#x\n", pa);
		msleep(350);
		p = ioremap(pa, 0x40);
		if (!p)
			continue;
		for (j = 0; j < 16; j++) {
			w[j] = z50_probe_readl(p + 4 * j, &ok);
			if (!ok)
				break;
			nz |= w[j];
		}
		iounmap(p);
		if (j < 16)
			pr_notice("z50: scan: %#x abort at +%#x\n", pa, 4 * j);
		else if (nz)
			pr_notice("z50: scan: %#x: %x %x %x %x %x %x %x %x %x %x %x %x %x %x %x %x\n", pa,
				  w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7], w[8], w[9], w[10], w[11], w[12], w[13],
				  w[14], w[15]);
	}
	pr_notice("z50: scan: done\n");
	return 0;
}

static int __init z50_scan042_start(void)
{
	if (z50_on_camera())
		kthread_run(z50_scan042, NULL, "z50scan");
	return 0;
}
late_initcall(z50_scan042_start);

/* linux-r23: whole-page dump of USB / system control pages for the full stock diff */
static int pgdump;
module_param(pgdump, int, 0644);

static int z50_pgdump(void *unused)
{
	static const u32 pg[] = { 0x2b000000, 0x2b100000, 0x2b200000, 0x2aa0c000, 0x2aa20000, 0x2aa21000,
				  0x2aa22000, 0x2aa23000, 0x2aa30000, 0x2aa31000, 0x2aa32000, 0x04200000, 0x04220000,
				  0x04230000, 0x04250000, 0x04251000, 0x04264000, 0x04266000, 0x04268000, 0x0426a000,
				  0x0426c000, 0x0426f000, 0x04280000 };
	u32 i, o, j, w[8];
	bool ok;

	msleep(100000);
	if (!pgdump)
		return 0;
	for (i = 0; i < ARRAY_SIZE(pg); i++) {
		void __iomem *p;

		pr_notice("z50: pg: next %#x\n", pg[i]);
		msleep(1500);
		p = ioremap(pg[i], 0x1000);
		if (!p)
			continue;
		for (o = 0; o < 0x1000; o += 0x20) {
			u32 nz = 0;

			for (j = 0; j < 8; j++) {
				w[j] = z50_probe_readl(p + o + 4 * j, &ok);
				if (!ok)
					break;
				nz |= w[j];
			}
			if (j < 8) {
				pr_notice("z50: pg: %#x abort at +%#x\n", pg[i], o + 4 * j);
				break;
			}
			if (nz)
				pr_notice("z50: pg: %08x: %x %x %x %x %x %x %x %x\n", pg[i] + o, w[0], w[1], w[2], w[3],
					  w[4], w[5], w[6], w[7]);
		}
		iounmap(p);
	}
	pr_notice("z50: pg: done\n");
	return 0;
}

static int __init z50_pgdump_start(void)
{
	if (z50_on_camera())
		kthread_run(z50_pgdump, NULL, "z50pg");
	return 0;
}
late_initcall(z50_pgdump_start);
