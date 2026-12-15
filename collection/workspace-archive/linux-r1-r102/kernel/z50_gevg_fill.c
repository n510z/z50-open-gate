#include "z50_gevg_fill.h"
#ifdef __KERNEL__
#include <linux/errno.h>
#else
#include <errno.h>
#endif

/* Incrementing register write, all byte lanes enabled. Path data and
 * coordinate data use opcode 2. Zero words at the tail are padding. */
#define REG(first, count) (((first) << 16) | 0xf006u | (((count)-1u) << 3))
#define DATA(count) (2u | (((count)-1u) << 3))
#define ONE_F32 0x3f800000u
#define PATH_KEY 1u

int z50_gevg_build_fill(struct z50_gevg_fill *lists, u32 destination,
                        u32 allocation_bytes)
{
    if (!lists || !destination || (destination & 7u) ||
        allocation_bytes < Z50_GEVG_FILL_BYTES ||
        destination > (u32)~0u - (Z50_GEVG_FILL_BYTES - 1u))
        return -EINVAL;

    *lists = (struct z50_gevg_fill) {
        .path = {
            REG(3, 1), 5, REG(5, 1), 8, /* five segments, eight integer coordinates */
            REG(0x41, 9), ONE_F32, 0, 0, 0, ONE_F32, 0, 0, 0, ONE_F32,
            REG(0x5e, 2), ONE_F32, 0, REG(0x65, 1), 0x100,
            REG(6, 1), 1, DATA(2), 0x04040402, 0, /* move, three lines, close */
            0x10000u | DATA(8), 8, 10, 40, 10, 40, 30, 8, 30,
            REG(0x85, 1), PATH_KEY
        },
        .draw = {
            REG(0x1a2, 3), 0, (48u << 16) | 64u, destination,
            REG(0x184, 3), 8, 0xffc35a21u, 0,
            REG(0x1a0, 1), 0, REG(0xc0, 2), 63u << 16, 47u << 16,
            REG(0xa6, 1), PATH_KEY, REG(0x1a6, 1), 1
        }
    };
    return 0;
}

/* C2.60 GV02 at 5066 ms. Both FIFOs use inline geometry. The only
 * external operands are the path workspace, A8 mask and RGBA destination.
 * Define inherited 720x480 geometry/clip in the draw FIFO before the job. */
void z50_gevg_stock_job(struct z50_gevg_stock *job, u32 scratch, u32 mask, u32 target)
{
    *job = (struct z50_gevg_stock) {
        .path = {
            0x0041f046u, 0x3f800000u, 0x00000000u, 0x00000000u, 0x00000000u,
            0xbf800000u, 0x00000000u, 0x441c8000u, 0x439a0000u, 0x3f800000u,
            0x00653004u, 0x00002100u, 0x0003f004u, 0x00000005u, 0x0005f004u,
            0x80000005u, 0x0063f004u, 0x00000005u, 0x005ef004u, 0x3f800000u,
            0x005ff004u, 0x00000000u, 0x0040f004u, 0x07800b40u, 0x0080f026u,
            scratch, 0x00000000u, 0x00000010u, 0x07800b40u, 0x00000000u,
            0x0006f004u, 0x00000001u, 0x0000000au, 0x07090702u, 0x00000000u,
            0x00010022u, 0x00000000u, 0x00000000u, 0x00000048u, 0x00000024u,
            0xffffffb8u, 0x0085f004u, 0x00010085u, 0x00000000u,
        },
        .draw = {
            0x01a3f004u, 0x01e002d0u, 0x00c0f00eu, 0x02cf0000u, 0x01df0000u,
            0x010c7046u, 0x0038999au, 0x00000000u, 0x00c1f4cdu, 0x00000000u,
            0x00b9999au, 0x0041eccdu, 0x00000000u, 0x00000000u, 0x003f0000u,
            0x0158f004u, 0x00500028u, 0x01567004u, 0x001b0018u, 0x0152f004u,
            0x00500028u, 0x01401004u, 0x00000002u, 0x014df004u, 0x00000000u,
            0x014df004u, 0x00000000u, 0x01404004u, 0x00210000u, 0x0155f004u,
            mask, 0x01a04004u, 0x00010000u, 0x01841004u, 0x00000008u,
            0x01401004u, 0x00000002u, 0x014df004u, 0x00000000u, 0x014df004u,
            0x00000000u, 0x01402004u, 0x00000000u, 0x014df004u, 0x00000000u,
            0x014df004u, 0x00000000u, 0x0115c004u, 0x01000000u, 0x0185f004u,
            0xffffffffu, 0x01aa1004u, 0x00000000u, 0x01841004u, 0x0000000eu,
            0x01863004u, 0x00000108u, 0x01842004u, 0x00000000u, 0x01a02004u,
            0x00000000u, 0x01a29004u, 0x00000000u, 0x01a4f004u, target,
            0x01a51004u, 0x00000001u, 0x01a74004u, 0x00000000u, 0x01158004u,
            0x01000000u, 0x01531004u, 0x00000001u, 0x01431004u, 0x00000001u,
            0x00a0f02eu, scratch, 0x00000000u, 0x00000010u, 0x07800b40u,
            0x00000000u, 0x00000002u, 0x00a6f004u, 0x00010085u, 0x01a61004u,
            0x00000001u, 0x00081004u, 0x00000001u, 0x00000000u, 0x00000000u,
        }
    };
}
