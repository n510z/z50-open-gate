/* SPDX-License-Identifier: GPL-3.0-or-later
 * USBTRACE3: USBTRACE2 + every RAM power-down request (0x101d95d2, register 0x04281058/0x0428105C) in its own
 * area, each with the clock/domain requests just before it, for the Linux USB work (doc mv10/docs/41 section 10.1).
 *
 * Camera run 1 of USBTRACE2 (camera-runs/run1-*): stock clears RAM_PD 0x04281058 (0x61C80040 at power-on) bit by
 * bit, each after a clock request of its block; SAPP/Linux keep 0x61C80040 and DWC3 GEVNTADR holds nothing. The
 * clears fell into the overwritten part of the ring, and the signature table (96) was full (79 calls unlimited).
 *
 * Called by the S155/S156 trampolines (build_log155.trampoline: r0 = hook id, r1 = saved r0 r1 r2 r3 r12 lr,
 * r2 = spec, unused here).
 *
 * Rules learned on the camera:
 *  - no ldrex/strex (S155/WN bricked the camera: STREX never succeeds on this RAM); plain loads and stores,
 *    a two-core race loses or overwrites one record at worst;
 *  - no mrc (a user-mode task would trap); no DWC3 access outside the stock DWC3 init (the loader hung on it);
 *  - the ring is RAM 0xd0387000..0xd038c000: kernel pool 0x1f, written from power-on by WO (S156), S48 and
 *    USBTRACE2 (XV) on the camera; below PRM1 (0xd038c000), used by the record pipeline only while recording.
 *
 * Layout: header 64 words, signature table SIGS x {key, arg, count}, RAM_PD area PD_CAP x 32 words, then the
 * main records of 48 words (as USBTRACE2, word 7 = global call number instead of sp).
 *   main records 0..FIRST-1 kept, the rest circular, STOP_AFTER records after DEVTEN the main ring stops;
 *   RAM_PD records 0..PD_FIRST-1 kept, the rest circular; they go on after the main stop (only freeze stops them).
 * A record is complete when word 0 is set; it is written last, the last word = XOR of the words between.
 */
#include <stdint.h>

#define RING        0xd0387000u
#define RING_BYTES  0x5000u
#define MAGIC       0x33525455u     /* 'UTR3' */
#define VERSION     4u
#define HDR_WORDS   64u
#define SIGS        256u
#define SIG_BASE    (RING + HDR_WORDS * 4u)
#define PD_BASE     (SIG_BASE + SIGS * 12u)
#define PD_WORDS    32u
#define PD_CAP      64u
#define PD_FIRST    48u
#define REC_BASE    (PD_BASE + PD_CAP * PD_WORDS * 4u)
#define REC_WORDS   48u
#define CAPACITY    ((RING + RING_BYTES - REC_BASE) / (REC_WORDS * 4u))
#define FIRST       20u
#define STOP_AFTER  16u
#define MAX_SAME    3u
#define RECENT      4u
#define IDS         16u

/* hook ids (build_usbtrace3.py HOOKS) */
#define ID_BOOT     1u              /* 0x10053884 boot clocks: once per power-on, resets the ring */
#define ID_CLK_FIRST 2u             /* ids 2..5: clock clear/set, domain on/off - signature limited */
#define ID_DOMAIN   5u
#define ID_DWC_FIRST 6u             /* ids 6..9: stock DWC3 init (core init, reset, event buffer, DEVTEN) */
#define ID_DWC_LAST 9u
#define ID_RAMPD    10u             /* 0x101d95d2 RAM power-down bit: r0 = desc (bit, (desc>>16)&15 -> 0x5C), r1 = 1 set / 0 clear */

#define H           ((volatile uint32_t *)RING)
/* H[0] magic  [1] main records stored (next sequence)  [2] main capacity  [3] record words  [4] FIRST
 * [5] main cursor  [6] frozen by the collector  [7] stop sequence (0 = not yet)  [8] repeats skipped
 * [9] calls after stop/freeze  [10] boot hook count  [11] version  [12] calls with a full signature table
 * [13] SIGS  [14] MAX_SAME  [15] global call number (every call of every hook)  [16+id] calls per id (to 26)
 * [40] RAM_PD records stored  [41] PD_CAP  [42] PD_WORDS  [43] PD_FIRST  [44] PD cursor  [45] RAM_PD repeats skipped
 * [46] recent cursor  [48..59] last RECENT clock/domain calls {global number, key, r1}, kept for every call */
#define H_PD        40u
#define H_RECENT    48u

static const uint32_t SYS[] = {
    0x04281020u, 0x04281028u, 0x04281030u, 0x04281034u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
};
#define SYS_COUNT (sizeof SYS / sizeof SYS[0])          /* main record words 8..34 */

static const uint32_t DWC[] = {
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
};
#define DWC_COUNT (sizeof DWC / sizeof DWC[0])          /* main record words 35..46 */

/* RAM_PD record words 4..13; 0x04281060 is read by the stock code at 0x101d9622 */
static const uint32_t PDW[] = {
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
    0x04281020u, 0x04281030u,
};
#define PDW_COUNT (sizeof PDW / sizeof PDW[0])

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
    H[H_PD + 1] = PD_CAP;
    H[H_PD + 2] = PD_WORDS;
    H[H_PD + 3] = PD_FIRST;
    H[H_PD + 4] = PD_FIRST;
    H[0] = MAGIC;
}

/* 1 = store this call, 0 = a repeat beyond MAX_SAME (counted only). */
static int novel(uint32_t key, uint32_t arg)
{
    volatile uint32_t *e = (volatile uint32_t *)SIG_BASE;
    for (uint32_t i = 0; i < SIGS; i++, e += 3) {
        if (e[2] == 0u) {
            e[0] = key;
            e[1] = arg;
            e[2] = 1u;
            return 1;
        }
        if (e[0] == key && e[1] == arg) {
            e[2] = e[2] + 1u;
            return e[2] <= MAX_SAME;
        }
    }
    H[12] = H[12] + 1u;
    return 1;
}

static uint32_t next_slot(uint32_t seq, uint32_t first, uint32_t cap, uint32_t cursor_word)
{
    if (seq < first) {
        return seq;
    }
    uint32_t slot = H[cursor_word];
    if (slot < first || slot >= cap) {
        slot = first;
    }
    H[cursor_word] = (slot + 1u >= cap) ? first : slot + 1u;
    return slot;
}

static void rampd(uint32_t number, const uint32_t *saved)
{
    uint32_t seq = H[H_PD];
    uint32_t slot = next_slot(seq, PD_FIRST, PD_CAP, H_PD + 4u);
    H[H_PD] = seq + 1u;
    volatile uint32_t *r = (volatile uint32_t *)(PD_BASE + slot * PD_WORDS * 4u);
    r[0] = 0;
    r[1] = saved[0];
    r[2] = saved[1];
    r[3] = saved[5];                        /* lr: the caller of the 0x101d9616/0x101d961c wrapper */
    for (uint32_t i = 0; i < PDW_COUNT; i++) {
        r[4 + i] = *(volatile const uint32_t *)PDW[i];
    }
    r[14] = H[1];                           /* main records stored so far: links to the main ring */
    uint32_t cur = H[46];
    for (uint32_t k = 0; k < RECENT; k++) { /* newest first */
        uint32_t at = H_RECENT + ((cur + RECENT - 1u - k) % RECENT) * 3u;
        r[15 + k * 3u] = H[at];
        r[16 + k * 3u] = H[at + 1u];
        r[17 + k * 3u] = H[at + 2u];
    }
    r[27] = saved[2];
    r[28] = saved[3];
    r[29] = seq + 1u;                       /* RAM_PD sequence */
    r[30] = 0;
    uint32_t sum = 0;
    for (uint32_t i = 1; i < PD_WORDS - 1u; i++) {
        sum ^= r[i];
    }
    r[PD_WORDS - 1u] = sum;
    r[0] = number;                          /* last: the record is complete */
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
    uint32_t number = H[15] + 1u;
    H[15] = number;
    /* key: caller (lr, always 0x1xxxxxxx) with the hook id in the top nibble */
    uint32_t key = saved[5] ^ (id << 28);
    if (H[6]) {
        H[9] = H[9] + 1u;
        return;
    }
    if (id >= ID_CLK_FIRST && id <= ID_DOMAIN) {
        uint32_t cur = H[46];
        uint32_t at = H_RECENT + (cur % RECENT) * 3u;
        H[at] = number;
        H[at + 1u] = key;
        H[at + 2u] = saved[1];
        H[46] = (cur + 1u) % RECENT;
    }
    if (id == ID_RAMPD) {
        if (novel(key, saved[0] | ((saved[1] != 0u) << 31))) {
            rampd(number, saved);
        } else {
            H[H_PD + 5u] = H[H_PD + 5u] + 1u;
        }
        return;
    }
    uint32_t seq = H[1];
    if (H[7] && seq >= H[7]) {
        H[9] = H[9] + 1u;
        return;
    }
    if (id >= ID_CLK_FIRST && id <= ID_DOMAIN && !novel(key, saved[1])) {
        H[8] = H[8] + 1u;
        return;
    }
    uint32_t slot = next_slot(seq, FIRST, CAPACITY, 5u);
    H[1] = seq + 1u;
    volatile uint32_t *r = (volatile uint32_t *)(REC_BASE + slot * REC_WORDS * 4u);
    r[0] = 0;
    r[1] = id;
    r[2] = saved[0];
    r[3] = saved[1];
    r[4] = saved[2];
    r[5] = saved[3];
    r[6] = saved[5];                        /* lr: the caller */
    r[7] = number;                          /* global call number: order against the RAM_PD records */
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
