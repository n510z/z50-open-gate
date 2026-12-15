
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#define __iomem
#define BIT(n) (1u << (n))
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define pr_notice(...) ((void)0)
typedef uint32_t u32;
static u32 regs[1024];
static int writes, ignore;
static u32 readl(void *p) { return *(u32 *)p; }
static void writel(u32 v, void *p) {
 assert(!(regs[0x704/4]&BIT(31)) && (regs[0x70c/4]&BIT(22)));
 unsigned off=(char *)p-(char *)regs;
 assert(off==0x400 || off==0x404 || off==0x408);
 if(off==0x400) assert(regs[0x408/4]==BIT(31));
 writes++;
 if(!(ignore && off==0x400)) *(u32 *)p=v;
}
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

int main(void) {
 for(int mode=0;mode<4;mode++) {
  memset(regs,0,sizeof regs);writes=0;ignore=mode==1;
  regs[0x400/4]=0xa0100000;regs[0x404/4]=0;regs[0x408/4]=1024;
  regs[0x70c/4]=mode==3?0:BIT(22);regs[0x704/4]=mode==2?BIT(31):0;
  u32 saved[1024];memcpy(saved,regs,sizeof regs);
  assert(z50_usb_ramtest(regs,"test")== (mode==0));
  assert(memcmp(saved,regs,sizeof regs)==0);
  assert(mode<2 ? writes==8 : writes==0);
 }
 puts("PASS: accepts/ignores addresses; running/not-halted skipped; registers restored; no DMA commands");
}
