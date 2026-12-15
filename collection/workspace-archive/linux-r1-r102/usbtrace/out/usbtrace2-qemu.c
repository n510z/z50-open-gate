/* SPDX-License-Identifier: GPL-3.0-or-later
 * USBTRACE2: journal of the stock USB power-up for the Linux USB work (doc mv10/docs/41-USB-HANDOFF-RU.md).
 *
 * Called by the S155/S156 trampolines (build_log155.trampoline: r0 = hook id, r1 = saved r0 r1 r2 r3 r12 lr,
 * r2 = spec, unused here). Each record holds the call arguments and a snapshot of the clock/reset/power words
 * (0x0428xxxx, the 1 MB section the hooked functions use themselves) and, only at the DWC3 init hooks, the
 * DWC3 registers the stock code is about to read or write at that very moment.
 *
 * Rules learned on the camera:
 *  - no ldrex/strex (S155/WN bricked the camera: STREX never succeeds on this RAM); plain loads and stores,
 *    a two-core race loses or overwrites one record at worst;
 *  - no mrc (a user-mode task would trap); no DWC3 access outside the stock DWC3 init (the loader hung on it);
 *  - the ring is RAM 0xd0387000..0xd038c000: kernel pool 0x1f, written from power-on by WO (S156) and S48 on
 *    the camera; it is below PRM1 (0xd038c000) and is used by the record pipeline only while recording.
 *
 * QEMU boot (out/qemu-ring-after_run.txt, first version): the firmware toggles two clocks about 230 times a
 * second, alternating, so "same as the previous call" never matched and the circular part held only ~0.3 s.
 * Now every clock/domain hook, call site and argument (id, lr, r1) is kept in a signature table and stored at most
 * MAX_SAME times; later repeats are only counted. New requests (the USB power-up) therefore always get a record.
 *
 * Layout: header 64 words, signature table SIGS x {lr, r1, count}, then records of 48 words.
 *   records 0..FIRST-1 : the first records after the boot hook (power-on order), never overwritten;
 *   records FIRST..    : circular; STOP_AFTER records after the last DWC3 init hook the ring stops.
 * A record is complete when word 0 (sequence + 1) is set; it is written last, word 47 = XOR of words 1..46.
 */
#include <stdint.h>

#define RING        0xd0387000u
#define RING_BYTES  0x5000u
#define MAGIC       0x32525455u     /* 'UTR2' */
#define VERSION     3u
#define HDR_WORDS   64u
#define SIGS        96u
#define SIG_BASE    (RING + HDR_WORDS * 4u)
#define REC_BASE    (SIG_BASE + SIGS * 12u)
#define REC_WORDS   48u
#define CAPACITY    ((RING + RING_BYTES - REC_BASE) / (REC_WORDS * 4u))
#define FIRST       40u
#define STOP_AFTER  24u
#define MAX_SAME    3u
#define IDS         16u

/* hook ids (build_usbtrace.py HOOKS) */
#define ID_BOOT     1u              /* 0x10053884 boot clocks: once per power-on, resets the ring */
#define ID_DOMAIN   5u              /* ids 2..5: clock clear/set, domain on/off - signature limited */
#define ID_DWC_FIRST 6u             /* ids 6..9: stock DWC3 init (core init, reset, event buffer, DEVTEN) */
#define ID_DWC_LAST 9u

#define H           ((volatile uint32_t *)RING)
/* H[0] magic  [1] stored records (next sequence)  [2] capacity  [3] record words  [4] FIRST
 * [5] circular cursor  [6] frozen by the collector  [7] stop sequence (0 = not yet)  [8] repeats skipped
 * [9] calls after stop/freeze  [10] boot hook count  [11] version  [12] calls with a full signature table
 * [13] SIGS  [14] MAX_SAME  [16+id] calls per id */

static const uint32_t SYS[] = {
    0x04281020u, 0x04281028u, 0x04281030u, 0x04281034u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
};
#define SYS_COUNT (sizeof SYS / sizeof SYS[0])          /* record words 8..34 */

static const uint32_t DWC[] = {
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
};
#define DWC_COUNT (sizeof DWC / sizeof DWC[0])          /* record words 35..46 */

static void reset(void)
{
    /* the records too: power-on RAM is garbage, and the reader must tell a written record from it */
    for (uint32_t i = 1; i < RING_BYTES / 4u; i++) {
        H[i] = 0;
    }
    H[2] = CAPACITY;
    H[3] = REC_WORDS;
    H[4] = FIRST;
    H[5] = FIRST;
    H[11] = VERSION;
    H[13] = SIGS;
    H[14] = MAX_SAME;
    H[0] = MAGIC;
}

/* 1 = store this clock/domain call, 0 = a repeat beyond MAX_SAME (counted only). */
static int novel(uint32_t lr, uint32_t arg)
{
    volatile uint32_t *e = (volatile uint32_t *)SIG_BASE;
    for (uint32_t i = 0; i < SIGS; i++, e += 3) {
        if (e[2] == 0u) {
            e[0] = lr;
            e[1] = arg;
            e[2] = 1u;
            return 1;
        }
        if (e[0] == lr && e[1] == arg) {
            e[2] = e[2] + 1u;
            return e[2] <= MAX_SAME;
        }
    }
    H[12] = H[12] + 1u;
    return 1;
}

void log155_entry(uint32_t id, const uint32_t *saved, uint32_t spec)
{
    (void)spec;
    if (id == ID_BOOT || H[0] != MAGIC || H[3] != REC_WORDS || H[11] != VERSION) {
        uint32_t boots = (H[0] == MAGIC) ? H[10] : 0;
        reset();
        H[10] = boots + (id == ID_BOOT);
    }
    if (id == 0 || id >= IDS) {
        return;
    }
    H[16 + id] = H[16 + id] + 1u;
    uint32_t seq = H[1];
    if (H[6] || (H[7] && seq >= H[7])) {
        H[9] = H[9] + 1u;
        return;
    }
    /* key: caller (lr, always 0x1xxxxxxx) with the hook id in the top nibble, and the argument r1 */
    if (id <= ID_DOMAIN && id != ID_BOOT && !novel(saved[5] ^ (id << 28), saved[1])) {
        H[8] = H[8] + 1u;
        return;
    }
    uint32_t slot;
    if (seq < FIRST) {
        slot = seq;
    } else {
        slot = H[5];
        if (slot < FIRST || slot >= CAPACITY) {
            slot = FIRST;
        }
        H[5] = (slot + 1u >= CAPACITY) ? FIRST : slot + 1u;
    }
    H[1] = seq + 1u;
    volatile uint32_t *r = (volatile uint32_t *)(REC_BASE + slot * REC_WORDS * 4u);
    r[0] = 0;
    r[1] = id;
    r[2] = saved[0];
    r[3] = saved[1];
    r[4] = saved[2];
    r[5] = saved[3];
    r[6] = saved[5];                        /* lr: the caller */
    r[7] = (uint32_t)saved + 24u;           /* sp at the hooked instruction */
    for (uint32_t i = 0; i < SYS_COUNT; i++) {
        r[8 + i] = *(volatile const uint32_t *)SYS[i];
    }
    int dwc = id >= ID_DWC_FIRST && id <= ID_DWC_LAST;
    for (uint32_t i = 0; i < DWC_COUNT; i++) {
        r[8 + SYS_COUNT + i] = dwc ? *(volatile const uint32_t *)DWC[i] : 0u;
    }
    uint32_t sum = 0;
    for (uint32_t i = 1; i < REC_WORDS - 1u; i++) {
        sum ^= r[i];
    }
    r[REC_WORDS - 1u] = sum;
    r[0] = seq + 1u;                        /* last: the record is complete */
    if (id == ID_DWC_LAST && !H[7]) {
        H[7] = seq + 1u + STOP_AFTER;
    }
}
