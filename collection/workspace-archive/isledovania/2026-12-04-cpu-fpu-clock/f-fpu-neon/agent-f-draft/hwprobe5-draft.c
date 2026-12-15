/* SPDX-License-Identifier: GPL-3.0-or-later
 * HWPROBE 5: the final FPU/NEON probe of the Nikon Z50 main processor, NKA application.
 * Based on apps/hwprobe/hwprobe.c (not modified); only read-only probing of the FPU question:
 *
 *  1 "ID FPU REGISTERS": every CPU ID register that says anything about VFP/NEON, on the core we run on:
 *      - direct (plain privileged CP15 reads, cannot trap): MIDR, CTR, MPIDR, REVIDR, CPACR stock;
 *      - guarded by our own undefined-instruction vector table (the table is copied to a 32-byte aligned
 *        heap buffer, VBAR switched for a few instructions, every trapped read sets a flag and is skipped):
 *        ID_ISAR5, ID_MMFR4, ID_ISAR6 slot, ID_PFR2, ID_DFR1, ID_MMFR5 (ARMv8 AArch32 slots, expected to
 *        trap on an ARMv7 core), MVFR0/MVFR1/MVFR2 in the ARMv8 AArch32 CP15 alias form (c0,c3,x),
 *        AIDR (p15,1,c0,c0,7).
 *  2 "CPACR MAP CPU<n>" on every core: the canonical ARM ARM coprocessor-presence test
 *      (DDI0406 "Access controls on CP0 to CP13"): write 0x0FFFFFFF, read back; a coprocessor field that
 *      stays 0b00 is not implemented, 0b11 = implemented. Then the FPU-only write (old | 0x00f00000),
 *      read back; then the stock word is put back. A Cortex-A7 whose FPU and Advanced SIMD are not
 *      implemented ties the CPACR cp10/cp11 fields to RAZ/WI (Cortex-A7 MPCore TRM DDI0464F, CPACR).
 *  3 "VMRS CPU<n>" on every core: only if the CPACR cp10/cp11 bits hold, VMRS reads of
 *      FPSID, FPSCR, MVFR1, MVFR0, MVFR2, FPEXC (each one guarded the same way; on a chip without the
 *      FPU every one of them would trap).
 *  4 the verdict line FPU_PRESENT: the cp10/cp11 bits hold AND MVFR0/FPSID read nonzero through VMRS.
 *
 * Writes done: our own heap buffer (the aligned vector table) and log_text; CSSELR is not touched;
 * CPACR and VBAR are written and put back; CPSR IRQ/FIQ masks are saved and put back.
 * No ldrex/strex anywhere.
 */
#include <stdint.h>
#include "z50_text.h"

#define LOG_SIZE 0x10000u

static const app_api_t *volatile services;
static char log_text[LOG_SIZE];
static uint32_t log_used;
static uint32_t ink, paper, mark;
static uint32_t screen_row;

/* ---------- text (same as hwprobe.c) ---------- */
static char *put_s(char *o, const char *s) { while (*s) { *o++ = *s++; } *o = 0; return o; }
static char *put_x(char *o, uint32_t v, uint32_t digits)
{
    static const char HEX[] = "0123456789ABCDEF";
    for (uint32_t i = 0; i < digits; i++) { *o++ = HEX[(v >> ((digits - 1u - i) * 4u)) & 15u]; }
    *o = 0;
    return o;
}
static char *put_d(char *o, uint32_t v)
{
    char t[12];
    uint32_t n = 0;
    do { t[n++] = (char)('0' + v % 10u); v /= 10u; } while (v);
    while (n) { *o++ = t[--n]; }
    *o = 0;
    return o;
}
static void log_line(const char *s)
{
    while (*s && log_used < LOG_SIZE - 3u) { log_text[log_used++] = *s++; }
    log_text[log_used++] = '\r'; log_text[log_used++] = '\n';
}
static void log_x(const char *key, uint32_t value)
{
    char b[80], *o = put_s(b, key);
    o = put_s(o, "="); put_x(o, value, 8);
    log_line(b);
}
static void log_save(void) { z50_save(services, "A:\\HWPROBE5.TXT", log_text, log_used); }
static void log_d(const char *key, uint32_t value)
{
    char b[80], *o = put_s(b, key);
    o = put_s(o, "="); put_d(o, value);
    log_line(b);
}

static void show(const char *text, uint32_t colour)
{
    z50_osd_t s;
    if (!z50_osd(services, &s)) { return; }
    if (screen_row >= TEXT_ROWS - 1u) { screen_row = 1; }
    text_line(&s, 0, screen_row++, text, TEXT_COLUMNS, colour, paper);
    z50_osd_flush(services, &s);
}
static void stage(uint32_t n, const char *name)
{
    char b[80], *o = put_s(b, "== "); o = put_d(o, n); o = put_s(o, " "); put_s(o, name);
    log_line(b);
    log_save();
    show(b + 3, ink);
}

/* ---------- system registers ---------- */
#define CP15(op1, crn, crm, op2) __extension__ ({ uint32_t v_; \
    __asm__ volatile("mrc p15, " #op1 ", %0, " #crn ", " #crm ", " #op2 : "=r"(v_)); v_; })
#define CP15_SET(op1, crn, crm, op2, value) \
    __asm__ volatile("mcr p15, " #op1 ", %0, " #crn ", " #crm ", " #op2 "\n isb" : : "r"((uint32_t)(value)))
static uint32_t cpsr(void) { uint32_t v; __asm__ volatile("mrs %0, cpsr" : "=r"(v)); return v; }
static uint32_t irq_off(void) { uint32_t v; __asm__ volatile("mrs %0, cpsr\n cpsid i" : "=r"(v)); return v; }
static void irq_back(uint32_t v) { __asm__ volatile("msr cpsr_c, %0" : : "r"(v)); }
static uint32_t core(void) { return CP15(0, c0, c0, 5) & 0xffu; }

/* Guarded coprocessor read: the instruction word is executed with our own vector table in VBAR; the
 * undefined-instruction entry sets r12 = 1 and returns past the 4-byte instruction, so a register that
 * is not implemented reads as 0 and sets the trap flag instead of crashing the application.
 * Same mechanism as hwprobe.c stage 14 (proved on the camera). The 2-byte NOP after the guarded word
 * makes the return correct under BOTH undefined-exception LR conventions: an entry LR of insn+2 lands
 * on the NOP and executes it, an entry LR of insn+4 skips it - either way the next instruction is
 * insn+6. value/trap are memory outputs so the compiler does not allocate r0/r12. */
#define GUARD_READ(code, val, trap) __extension__ ({ \
    __asm__ volatile("mov r12, #0\n" \
                     ".inst.w " #code "\n" \
                     "nop\n" \
                     "str r0, %0\n" \
                     "str r12, %1" \
                     : "=m"(val), "=m"(trap) :: "r0", "r12", "memory"); })

/* Thumb-32 instruction words (keystone + capstone checked, see build log):
 * VMRS FPSID 0xEEF00A10, FPSCR 0xEEF10A10, MVFR1 0xEEF60A10, MVFR0 0xEEF70A10, MVFR2 0xEEF71A10,
 * FPEXC 0xEEF80A10; MRC p15,0,r0,c0,c2,5 = 0xEE100FB2 (ID_ISAR5), c0,c2,6 = 0xEE100FD2 (ID_MMFR4),
 * c0,c2,7 = 0xEE100FF2 (ID_ISAR6 slot), c0,c3,0 = 0xEE100F13 (MVFR0 alias), c0,c3,1 = 0xEE100F33
 * (MVFR1 alias), c0,c3,2 = 0xEE100F53 (MVFR2 alias), c0,c3,3 = 0xEE100F73 (ID_PFR2), c0,c3,5 =
 * 0xEE100FB3 (ID_DFR1), c0,c3,6 = 0xEE100FD3 (ID_MMFR5); AIDR p15,1,c0,c0,7 = 0xEE300FF0. */
static uint32_t privileged, cluster_cores, cpacr_ok;

/* ---------- the probe's own vector table (hwprobe.c, stage 14, camera-proven) ---------- */
extern const uint32_t hw_vectors[];
#define VECTOR_WORDS 11u
static void *vector_block;
static uint32_t aligned_vectors(void)
{
    uint32_t source = (uint32_t)hw_vectors & ~1u;
    if (!(source & 31u)) { return source; }
    if (!vector_block) { vector_block = services->malloc(VECTOR_WORDS * 4u + 32u, 0); }
    if (!vector_block) { return 0; }
    uint32_t *t = (uint32_t *)(((uint32_t)vector_block + 31u) & ~31u);
    for (uint32_t i = 0; i < VECTOR_WORDS; i++) { t[i] = ((const uint32_t *)source)[i]; }
    services->cache_clean(t, VECTOR_WORDS * 4u);
    __asm__ volatile("dsb\n"
                     "mcr p15, 0, %0, c7, c1, 0\n"           /* ICIALLUIS */
                     "mcr p15, 0, %0, c7, c1, 6\n"           /* BPIALLIS */
                     "dsb\n"
                     "isb\n" : : "r"(0) : "memory");
    return (uint32_t)t;
}
__asm__(".text\n"
        ".balign 32\n"
        ".arm\n"
        ".global hw_vectors\n"
        ".type hw_vectors, %object\n"
        "hw_vectors:\n"
        "b .\n"
        "b 1f\n"                                              /* undefined instruction */
        "b .\n"
        "b .\n"
        "b .\n"
        "b .\n"
        "b .\n"
        "b .\n"
        "1:\n"
        "mov r12, #1\n"
        "add lr, lr, #2\n"                                    /* Thumb: lr = instruction + 2, the instruction is 4 bytes */
        "movs pc, lr\n"
        ".thumb\n"
        ".syntax unified\n");

/* run f() with the probe vector table in VBAR (per core, interrupts masked by the caller) */
static uint32_t vbar_saved;
static int with_probe_vectors(void (*f)(void));
static void stage_ids_guarded_list(void);
static void log_x2_cpu(uint32_t n, const char *key, uint32_t v, uint32_t trap);
static int with_probe_vectors(void (*f)(void))
{
    uint32_t table = aligned_vectors();
    if (!table || (table & 31u)) { log_line("no aligned vector table: skipped"); return 0; }
    vbar_saved = CP15(0, c12, c0, 0);
    CP15_SET(0, c12, c0, 0, table);
    __asm__ volatile("isb");
    f();
    CP15_SET(0, c12, c0, 0, vbar_saved);
    __asm__ volatile("isb");
    return 1;
}

/* ---------- stage 1: ID registers ---------- */
/* one guarded read + one log line; the instruction word must be a literal (it is stringified) */
#define LOG_GUARD(code_literal, name) do { \
    uint32_t v_ = 0, t_ = 0; \
    GUARD_READ(code_literal, v_, t_); \
    char b_[80], *o_ = put_s(b_, name); \
    o_ = put_s(o_, "="); o_ = put_x(o_, v_, 8); \
    o_ = put_s(o_, " UNDEF="); put_d(o_, t_); \
    log_line(b_); \
} while (0)
static void stage_ids(void)
{
    uint32_t c = cpsr();
    log_x("CPSR", c);
    privileged = (c & 0x1fu) != 0x10u;
    if (!privileged) { log_line("USER MODE: no register access, stop"); return; }
    uint32_t midr = CP15(0, c0, c0, 0);
    log_x("MIDR", midr);
    log_x("CTR", CP15(0, c0, c0, 1));
    log_x("MPIDR", CP15(0, c0, c0, 5));
    log_x("REVIDR", CP15(0, c0, c0, 6));
    log_x("ID_PFR1", CP15(0, c0, c1, 1));
    log_x("ID_ISAR4", CP15(0, c0, c2, 4));
    log_x("CPACR_STOCK", CP15(0, c1, c0, 2));
    log_save();
    uint32_t l2 = CP15(1, c9, c0, 2);
    cluster_cores = ((l2 >> 24) & 3u) + 1u;
    log_x("L2CTLR", l2);
    log_d("CORES_IN_CLUSTER", cluster_cores);
    if (!with_probe_vectors(stage_ids_guarded_list)) { return; }
}
static void stage_ids_guarded_list(void)
{
    LOG_GUARD(0xEE100FB2, "ID_ISAR5");                        /* p15,0,c0,c2,5: SIMD field [15:12] */
    LOG_GUARD(0xEE100FD2, "ID_MMFR4");                        /* p15,0,c0,c2,6 */
    LOG_GUARD(0xEE100FF2, "ID_ISAR6_SLOT");                   /* p15,0,c0,c2,7 (ARMv8 name; may trap) */
    LOG_GUARD(0xEE100F13, "MVFR0_CP15_ALIAS");                /* p15,0,c0,c3,0 (ARMv8 AArch32 form) */
    LOG_GUARD(0xEE100F33, "MVFR1_CP15_ALIAS");                /* p15,0,c0,c3,1 */
    LOG_GUARD(0xEE100F53, "MVFR2_CP15_ALIAS");                /* p15,0,c0,c3,2 */
    LOG_GUARD(0xEE100F73, "ID_PFR2");                         /* p15,0,c0,c3,3 */
    LOG_GUARD(0xEE100FB3, "ID_DFR1");                         /* p15,0,c0,c3,5 */
    LOG_GUARD(0xEE100FD3, "ID_MMFR5");                        /* p15,0,c0,c3,6 */
    LOG_GUARD(0xEE300FF0, "AIDR");                            /* p15,1,c0,c0,7 */
}
/* ---------- stage 2+3 per core: CPACR map and VMRS ---------- */
static uint32_t this_core;
static void core_body(void)
{
    /* the canonical coprocessor-presence test: 0b11 into every cp0..cp13 field, read back */
    uint32_t stock = CP15(0, c1, c0, 2);
    CP15_SET(0, c1, c0, 2, 0x0fffffffu);
    uint32_t full = CP15(0, c1, c0, 2);
    /* the FPU-only write the kernel and hwprobe 4 already tried */
    CP15_SET(0, c1, c0, 2, stock | 0x00f00000u);
    uint32_t now = CP15(0, c1, c0, 2);
    CP15_SET(0, c1, c0, 2, stock);
    char b[80], *o = put_s(b, "CPU"); o = put_d(o, this_core);
    o = put_s(o, "_CPACR_FULLMAP="); put_x(o, full, 8);
    log_line(b);
    o = put_s(b, "CPU"); o = put_d(o, this_core);
    o = put_s(o, "_CPACR_STOCK="); o = put_x(o, stock, 8);
    o = put_s(o, " CPACR_FPU="); put_x(o, now, 8);
    log_line(b);
    uint32_t hold = (now & 0x00f00000u) == 0x00f00000u;
    o = put_s(b, "CPU"); o = put_d(o, this_core);
    put_s(o, hold ? "_CP10CP11=HOLD (implemented)" : "_CP10CP11=RAZ/WI (not implemented)");
    log_line(b);
    if (hold) {
        uint32_t fpsid = 0, t1 = 0, fpscr = 0, t2 = 0, mvfr1 = 0, t3 = 0, mvfr0 = 0, t4 = 0;
        uint32_t mvfr2 = 0, t5 = 0, fpexc = 0, t6 = 0;
        GUARD_READ(0xEEF00A10, fpsid, t1);
        GUARD_READ(0xEEF10A10, fpscr, t2);
        GUARD_READ(0xEEF60A10, mvfr1, t3);
        GUARD_READ(0xEEF70A10, mvfr0, t4);
        GUARD_READ(0xEEF71A10, mvfr2, t5);
        GUARD_READ(0xEEF80A10, fpexc, t6);
        log_x2_cpu(this_core, "FPSID", fpsid, t1);
        log_x2_cpu(this_core, "FPSCR", fpscr, t2);
        log_x2_cpu(this_core, "MVFR1", mvfr1, t3);
        log_x2_cpu(this_core, "MVFR0", mvfr0, t4);
        log_x2_cpu(this_core, "MVFR2", mvfr2, t5);
        log_x2_cpu(this_core, "FPEXC", fpexc, t6);
        if (mvfr0 && fpsid) { cpacr_ok = 1; }
    }
}
static void log_x2_cpu(uint32_t n, const char *key, uint32_t v, uint32_t trap)
{
    char b[80], *o = put_s(b, "CPU"); o = put_d(o, n);
    o = put_s(o, "_"); o = put_s(o, key);
    o = put_s(o, "="); o = put_x(o, v, 8);
    o = put_s(o, " UNDEF="); put_d(o, trap);
    log_line(b);
}
static int core_read(uint32_t want)
{
    for (uint32_t i = 0; i < 800u; i++) {
        uint32_t s = irq_off();
        if ((core() & 0xffu) == want) {
            this_core = want;
            int ok = with_probe_vectors(core_body);
            irq_back(s);
            return ok;
        }
        irq_back(s);
        services->tk_dly_tsk(1);
    }
    return 0;
}
static void stage_cores(void)
{
    for (uint32_t n = 0; n < (cluster_cores ? cluster_cores : 2u); n++) {
        char b[64], *o = put_s(b, "CPU"); o = put_d(o, n); put_s(o, " reading...");
        log_line(b);
        log_save();
        if (!core_read(n)) { o = put_s(b, "CPU"); o = put_d(o, n); put_s(o, " not reached in 800 tries"); log_line(b); }
        services->tk_dly_tsk(1);
    }
}

int32_t hwprobe_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    z50_osd_save_t saved;
    char b[64], *o;
    (void)argc; (void)arg;
    services = api;
    if (api->version < 1u) { return -1; }
    api->tk_dly_tsk(300);
    ink = z50_yuv_pair(235, 235, 235); paper = z50_yuv_pair(0, 0, 60); mark = z50_yuv_pair(255, 220, 0);
    saved.copy = 0;
    int screen = z50_osd(api, &saved.s);
    if (screen) {
        z50_osd_save(api, &saved);
        for (uint32_t r = 0; r < TEXT_ROWS; r++) { text_line(&saved.s, 0, r, "", TEXT_COLUMNS, ink, paper); }
        text_line(&saved.s, 0, 0, " HWPROBE 5  FPU", TEXT_COLUMNS, paper, ink);
        for (uint32_t i = 0; i < (uint32_t)saved.s.alpha_stride * saved.s.h; i++) { saved.s.alpha[i] = 255; }
        z50_osd_flush(api, &saved.s);
    }
    screen_row = 1;
    log_line("HWPROBE 5 FPU/NEON FINAL PROBE");

    cpacr_ok = 0;
    stage(1, "ID FPU REGISTERS"); stage_ids();
    if (privileged) {
        stage(2, "CPACR MAP + VMRS PER CORE"); stage_cores();
    }
    log_d("FPU_PRESENT", cpacr_ok);
    log_line(cpacr_ok ? "VERDICT: cp10/cp11 hold and MVFR/FPSID read: the FPU exists (see MVFR0/1 values)"
                      : "VERDICT: cp10/cp11 stay 0 after the canonical write: FPU/NEON not implemented");
    log_line("== END");
    log_save();

    screen_row = 11;
    o = put_s(b, "FPU_PRESENT "); o = put_d(o, cpacr_ok);
    show(b, mark);
    show("SAVED A:\\HWPROBE5.TXT", mark);
    if (screen) {
        text_line(&saved.s, 0, 14, " MENU=EXIT", TEXT_COLUMNS, paper, ink);
        z50_osd_flush(api, &saved.s);
    }
    for (uint32_t i = 0; i < 1800u && !(z50_keys(api) & Z50_MENU) && !*api->stop_request; i++) { api->tk_dly_tsk(33); }
    for (uint32_t i = 0; i < 90u && (z50_keys(api) & Z50_MENU); i++) { api->tk_dly_tsk(33); }
    if (screen) { z50_osd_restore(api, &saved); }
    return 0x600d;
}
