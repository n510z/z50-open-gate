/* SPDX-License-Identifier: GPL-3.0-or-later
 * USBTRACE4: USBTRACE3 + a live test of the DWC3 event-buffer address register (GEVNTADR 0x2AA0C400) on every hook
 * call, for the Linux USB work (doc mv10/docs/45).
 *
 * Why: under SAPP/Linux GEVNTADR (and DEPCMDPAR, GDBGBMU) never holds a write, so the DWC3 gets no events and the PC
 * reports Code 43. On the stock camera the same register reads 0 before the USB cable (USBCLK 1) but holds SRAM
 * garbage at the entry of the stock USB core init 0x10369890 (USBTRACE2/3 hook 6), so something between power-on
 * and the cable makes the controller's register RAM come alive, and no readable clock/domain/RAM_PD word changes.
 * This build finds the moment: a write test (old = read, write PATTERN, read back, write old back) on every call of
 * every hook, and a record for every change of the result (dead / alive / running / in reset), with the 4 clock and
 * domain requests just before it.
 *
 * The test runs only when it is safe:
 *  - after the stock firmware opened the bus gate (hook 11, 0x103303c2: [0x28000000] = 0xF, the DWC3 is not
 *    reachable before it; the loader hung on it) and ran the USB power-up (hook 12, 0x1033175e: reset block
 *    0x2B100000), each at least GUARD hook calls earlier (the stores follow the hook on that core);
 *  - only when the reset block reads 0x101 (DWC3 out of reset);
 *  - never while the controller runs (DCTL.RUN_STOP, bit 31 of 0x2AA0C704): the event buffer is then in use.
 * PATTERN is outside DDR (0x80000000..), so an event written in the few cycles before the old value is back cannot
 * land in memory.
 *
 * Called by the S155/S156 trampolines (build_log155.trampoline: r0 = hook id, r1 = saved r0 r1 r2 r3 r12 lr,
 * r2 = spec, unused here).
 *
 * Rules learned on the camera:
 *  - no ldrex/strex (S155/WN bricked the camera: STREX never succeeds on this RAM); plain loads and stores,
 *    a two-core race loses or overwrites one record at worst;
 *  - no mrc (a user-mode task would trap);
 *  - the ring is RAM 0xd0387000..0xd038c000: kernel pool 0x1f, written from power-on by WO (S156), S48, USBTRACE2
 *    (XV) and USBTRACE3 (XW) on the camera.
 *
 * Layout: header 64 words, signature table SIGS x {key, arg, count}, RAM_PD area PD_CAP x 32 words, BMU area
 * BMU_CAP x 48 words, then the main records of 48 words (as USBTRACE3).
 *   main records 0..FIRST-1 kept, the rest circular, STOP_AFTER records after DEVTEN the main ring stops;
 *   RAM_PD and BMU records: the first ones kept, the rest circular; they go on after the main stop.
 * A record is complete when word 0 is set; it is written last, the last word = XOR of the words between.
 */
#include <stdint.h>

#define RING        0xd0387000u
#define RING_BYTES  0x5000u
#define MAGIC       0x34525455u     /* 'UTR4' */
#define VERSION     5u
#define HDR_WORDS   64u
#define SIGS        256u
#define SIG_BASE    (RING + HDR_WORDS * 4u)
#define PD_BASE     (SIG_BASE + SIGS * 12u)
#define PD_WORDS    32u
#define PD_CAP      32u
#define PD_FIRST    24u
#define BMU_BASE    (PD_BASE + PD_CAP * PD_WORDS * 4u)
#define BMU_WORDS   48u
#define BMU_CAP     40u
#define BMU_FIRST   28u
#define REC_BASE    (BMU_BASE + BMU_CAP * BMU_WORDS * 4u)
#define REC_WORDS   48u
#define CAPACITY    ((RING + RING_BYTES - REC_BASE) / (REC_WORDS * 4u))
#define FIRST       12u
#define STOP_AFTER  10u
#define MAX_SAME    3u
#define RECENT      4u
#define IDS         16u
#define GUARD       8u
#define PATTERN     0x5aa55a40u

/* hook ids (build_usbtrace4.py HOOKS) */
#define ID_BOOT     1u              /* 0x10053884 boot clocks: once per power-on, resets the ring */
#define ID_CLK_FIRST 2u             /* ids 2..5: clock clear/set, domain on/off - signature limited */
#define ID_DOMAIN   5u
#define ID_DWC_FIRST 6u             /* ids 6..9: stock DWC3 init (core init, reset, event buffer, DEVTEN) */
#define ID_DWC_LAST 9u
#define ID_RAMPD    10u             /* 0x101d95d2 RAM power-down bit: r0 = desc, r1 = 1 set / 0 clear */
#define ID_GATE     11u             /* 0x103303c2 [0x28000000] = 0xF, [0x2B000004] = 0x3C (module start) */
#define ID_POWER    12u             /* 0x1033175e USB power-up: pin 0x0428101C, reset block 0x2B100000 */
#define ID_PATH_FIRST 11u           /* ids 11..15: signature limited like the clock requests */

/* probe results */
#define S_UNKNOWN   0u
#define S_DEAD      1u              /* the write does not hold (the SAPP/Linux state) */
#define S_ALIVE     2u              /* the write holds */
#define S_RESET     3u              /* reset block 0x2B100000 != 0x101: DWC3 not touched */
#define S_RUNNING   4u              /* DCTL.RUN_STOP set: not tested */

#define H           ((volatile uint32_t *)RING)
/* H[0] magic  [1] main records stored (next sequence)  [2] main capacity  [3] record words  [4] FIRST
 * [5] main cursor  [6] frozen by the collector  [7] stop sequence (0 = not yet)  [8] repeats skipped
 * [9] calls after stop/freeze  [10] boot hook count  [11] version  [12] calls with a full signature table
 * [13] SIGS  [14] MAX_SAME  [15] global call number (every call of every hook)  [16+id] calls per id (to 31)
 * [32] call number of the first gate hook  [33] of the first USB power-up hook  [34] BMU records stored
 * [35] BMU cursor  [36] BMU_CAP  [37] BMU_WORDS  [38] BMU_FIRST  [39] PATTERN
 * [40] RAM_PD records stored  [41] PD_CAP  [42] PD_WORDS  [43] PD_FIRST  [44] PD cursor  [45] RAM_PD repeats skipped
 * [46] recent cursor  [48..59] last RECENT clock/domain calls {global number, key, r1}, kept for every call
 * [60] probes  [61] probes that held  [62] last probe result  [63] result changes */
#define H_GATE      32u
#define H_POWER     33u
#define H_BMU       34u
#define H_PD        40u
#define H_RECENT    48u
#define H_PROBES    60u

/* every MMIO address is a 0x...u literal in this head part: build_usbtrace4.qemu_logger maps them for QEMU */
#define R_RST       0x04281020u     /* reset block: 0x101 = released */
#define R_GEVNTADR  0x04281020u
#define R_DCTL      0x04281020u
#define R_GLUE      0x04281020u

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

/* BMU record words 8..15, read only when the reset block is released (results dead / alive / running) */
static const uint32_t BMW[] = {
    0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u, 0x04281020u,
};
#define BMW_COUNT (sizeof BMW / sizeof BMW[0])

/* BMU record words 26..27: the external interrupt unit (cable interrupt 237 comes from it), always readable */
static const uint32_t EXW[] = { 0x04281020u, 0x04281020u };

#define REG(a)      (*(volatile uint32_t *)(a))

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
    H[H_BMU + 1] = BMU_FIRST;
    H[H_BMU + 2] = BMU_CAP;
    H[H_BMU + 3] = BMU_WORDS;
    H[H_BMU + 4] = BMU_FIRST;
    H[H_BMU + 5] = PATTERN;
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

/* the 4 newest clock/domain requests, newest first, into r[at..at+11] */
static void recent(volatile uint32_t *r, uint32_t at)
{
    uint32_t cur = H[46];
    for (uint32_t k = 0; k < RECENT; k++) {
        uint32_t from = H_RECENT + ((cur + RECENT - 1u - k) % RECENT) * 3u;
        r[at + k * 3u] = H[from];
        r[at + 1u + k * 3u] = H[from + 1u];
        r[at + 2u + k * 3u] = H[from + 2u];
    }
}

static void seal(volatile uint32_t *r, uint32_t words, uint32_t number)
{
    uint32_t sum = 0;
    for (uint32_t i = 1; i < words - 1u; i++) {
        sum ^= r[i];
    }
    r[words - 1u] = sum;
    r[0] = number;                          /* last: the record is complete */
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
        r[4 + i] = REG(PDW[i]);
    }
    r[14] = H[1];                           /* main records stored so far: links to the main ring */
    recent(r, 15u);
    r[27] = saved[2];
    r[28] = saved[3];
    r[29] = seq + 1u;                       /* RAM_PD sequence */
    r[30] = 0;
    seal(r, PD_WORDS, number);
}

/* The write test. *old / *back get the register before and after (0 when not tested). */
static uint32_t probe(uint32_t *old, uint32_t *back)
{
    *old = 0;
    *back = 0;
    if (REG(R_RST) != 0x101u) {
        return S_RESET;
    }
    if (REG(R_DCTL) & 0x80000000u) {
        return S_RUNNING;
    }
    uint32_t was = REG(R_GEVNTADR);
    REG(R_GEVNTADR) = PATTERN;
    uint32_t got = REG(R_GEVNTADR);
    REG(R_GEVNTADR) = was;
    *old = was;
    *back = got;
    return got == PATTERN ? S_ALIVE : S_DEAD;
}

static void bmu(uint32_t number, uint32_t id, const uint32_t *saved)
{
    uint32_t old, back;
    uint32_t state = probe(&old, &back);
    H[H_PROBES] = H[H_PROBES] + 1u;
    H[H_PROBES + 1u] = H[H_PROBES + 1u] + (state == S_ALIVE);
    uint32_t prev = H[H_PROBES + 2u];
    if (state == prev) {
        return;
    }
    H[H_PROBES + 2u] = state;
    H[H_PROBES + 3u] = H[H_PROBES + 3u] + 1u;
    uint32_t seq = H[H_BMU];
    uint32_t slot = next_slot(seq, BMU_FIRST, BMU_CAP, H_BMU + 1u);
    H[H_BMU] = seq + 1u;
    volatile uint32_t *r = (volatile uint32_t *)(BMU_BASE + slot * BMU_WORDS * 4u);
    r[0] = 0;
    r[1] = id;
    r[2] = saved[0];
    r[3] = saved[1];
    r[4] = saved[5];
    r[5] = state | (prev << 8);
    r[6] = back;
    r[7] = old;
    int dwc = state != S_RESET;
    for (uint32_t i = 0; i < BMW_COUNT; i++) {
        r[8 + i] = dwc ? REG(BMW[i]) : 0u;
    }
    for (uint32_t i = 0; i < PDW_COUNT; i++) {
        r[16 + i] = REG(PDW[i]);
    }
    r[26] = REG(EXW[0]);
    r[27] = REG(EXW[1]);
    r[28] = H[H_PROBES];
    r[29] = H[H_PROBES + 1u];
    r[30] = seq + 1u;                       /* BMU sequence */
    recent(r, 31u);
    r[43] = saved[2];
    r[44] = saved[3];
    r[45] = H[1];
    r[46] = 0;
    seal(r, BMU_WORDS, number);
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
    if (id == ID_GATE && !H[H_GATE]) {
        H[H_GATE] = number;
    }
    if (id == ID_POWER && !H[H_POWER]) {
        H[H_POWER] = number;
    }
    if (id != ID_BOOT && H[H_GATE] && H[H_POWER] && number > H[H_GATE] + GUARD && number > H[H_POWER] + GUARD) {
        bmu(number, id, saved);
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
    int limited = (id >= ID_CLK_FIRST && id <= ID_DOMAIN) || id >= ID_PATH_FIRST;
    if (limited && !novel(key, saved[1])) {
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
    r[7] = number;                          /* global call number: order against the RAM_PD/BMU records */
    for (uint32_t i = 0; i < SYS_COUNT; i++) {
        r[8 + i] = REG(SYS[i]);
    }
    int dwc = id >= ID_DWC_FIRST && id <= ID_DWC_LAST;
    for (uint32_t i = 0; i < DWC_COUNT; i++) {
        r[8 + SYS_COUNT + i] = dwc ? REG(DWC[i]) : 0u;
    }
    seal(r, REC_WORDS, seq + 1u);
    if (id == ID_DWC_LAST && !H[7]) {
        H[7] = seq + 1u + STOP_AFTER;
    }
}
