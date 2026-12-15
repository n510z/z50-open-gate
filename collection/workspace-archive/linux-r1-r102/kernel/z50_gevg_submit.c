#include "z50_gevg_submit.h"
#ifdef __KERNEL__
#include <linux/dma-mapping.h>
#include <linux/errno.h>
#define WRITE(base, off, value) writel((value), (u8 __iomem *)(base) + (off))
#define READ(base, off) readl((u8 __iomem *)(base) + (off))
#else
#include <errno.h>
#define WRITE(base, off, value) ((base)[(off)/4] = (value))
#define READ(base, off) ((base)[(off)/4])
#endif

void z50_gevg_set_resources(z50_gevg_regs clk, z50_gevg_regs ctl, int acquire)
{
    unsigned int alias = acquire ? 0x238 : 0x138;
    const u32 gate = 1u << 28;

    if (acquire)
        WRITE(clk, 0, READ(clk, 0) & ~gate);
    WRITE(ctl, alias, 1u << 8);
    WRITE(ctl, alias, 1u << 9);
    WRITE(ctl, alias, 1u << 11);
    if (!acquire)
        WRITE(clk, 0, READ(clk, 0) | gate);
}

int z50_gevg_submit(z50_gevg_regs regs, const struct z50_gevg_list lists[2],
                    unsigned int mode)
{
    unsigned int i;

    if (!lists || mode > 1 || !(lists[0].bytes | lists[1].bytes))
        return -EINVAL;
    for (i = 0; i < 2; ++i) {
        u32 len = lists[i].bytes;
        /* Bound command lists to the size supported by the replay model. */
        if (len && ((len | lists[i].dma_base) & 7 ||
                    len > 65536 || len - 1 > ~lists[i].dma_base))
            return -EINVAL;
    }
#ifdef __KERNEL__
    dma_wmb();
#endif
    /* C2.60 0x10526c76, after the stock power-domain acquisition. */
    WRITE(regs, 0x1214, mode ? 0x0100ffff : 0xffff);
    WRITE(regs, 0x1298, 0);
    for (i = 0; i < 2; ++i) {
        unsigned int port = 0x10d0 + 16*i;
        if (!lists[i].bytes)
            continue;
        WRITE(regs, port + 4, lists[i].dma_base);
        WRITE(regs, port + 12, lists[i].bytes / 8);
        WRITE(regs, port, 1);
    }
    return 0;
}
