/* Off-screen bring-up fixture. Buffers must outlive hardware completion.
 * The destination is a dedicated, packed 64x48 RGBA8888 DMA allocation. */
#ifndef Z50_GEVG_FILL_H
#define Z50_GEVG_FILL_H
#include "z50_gevg_submit.h"

#define Z50_GEVG_FILL_BYTES (64u * 48u * 4u)
struct z50_gevg_fill {
    u32 path[48];
    u32 draw[24];
};
int z50_gevg_build_fill(struct z50_gevg_fill *lists, u32 destination,
                        u32 allocation_bytes);
struct z50_gevg_stock {
    u32 path[44];
    u32 draw[90];
};
void z50_gevg_stock_job(struct z50_gevg_stock *job, u32 scratch, u32 mask, u32 target);
#endif
