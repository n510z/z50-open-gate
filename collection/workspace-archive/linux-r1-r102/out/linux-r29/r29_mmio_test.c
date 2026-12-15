
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
typedef uint32_t u32;
#define __iomem
#define BIT(n) (1u << (n))
#define Z50_USB_STEP(...) do {} while(0)
#define pr_notice(...) do {} while(0)
static u32 regs[1024], glue_regs[16], phy_regs[16];
static int reset_stuck, flush_stuck, delays, flushes, probes;
static u32 readl(void *p) {
    assert((uintptr_t)p % 4 == 0);
    if (p == &regs[0x704/4] && !reset_stuck) regs[0x704/4] &= ~BIT(30);
    if (p == &regs[0x714/4] && !flush_stuck) regs[0x714/4] &= ~BIT(10);
    return *(u32 *)p;
}
static void writel(u32 v, void *p) {
    uintptr_t a=(uintptr_t)p, lo=(uintptr_t)regs;
    if (p != &glue_regs[2]) {
        assert(a >= lo && a < lo + sizeof(regs));
        unsigned off=a-lo;
        assert(off==0x704 || off==0x710 || off==0x714 || off==0x10c || off==0x110 ||
               off==0x12c || off==0x11c || off==0x200 || off==0x170 || off==0x160);
    }
    if (p == &regs[0x714/4]) { assert(v==0x40a); flushes++; }
    *(u32 *)p=v;
}
static void udelay(unsigned us) { assert(us==100); assert(++delays <= 2000); }
static bool z50_usb_ramtest(void *p, const char *s) { (void)p; (void)s; probes++; return false; }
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


static void init(int rst, int flush) {
    memset(regs,0,sizeof(regs)); memset(glue_regs,0,sizeof(glue_regs));
    glue_regs[0]=0x403; phy_regs[0]=0x1026; phy_regs[1]=1;
    regs[0x704/4]=0xf00000; regs[0x110/4]=0x2ee12004;
    regs[0x170/4]=0x003f0000; regs[0x160/4]=0x420000;
    reset_stuck=rst; flush_stuck=flush; delays=flushes=probes=0;
}
static void check_glue(void) {
    assert(glue_regs[0]==0x403); assert(phy_regs[0]==0x1026 && phy_regs[1]==1);
}
int main(void) {
    init(0,0); z50_usb_r29(regs,glue_regs,phy_regs); check_glue();
    assert(flushes==1 && probes==4 && delays==0);
    assert(regs[0x170/4]==0x003f0000);
    init(1,0); z50_usb_r29(regs,glue_regs,phy_regs); check_glue();
    assert(flushes==0 && probes==1 && delays==1000);
    init(0,1); z50_usb_r29(regs,glue_regs,phy_regs); check_glue();
    assert(flushes==1 && delays==1000);
    puts("PASS: MMIO scope, no clock/PHY clobber, debug selector restored, both timeouts bounded");
    return 0;
}
