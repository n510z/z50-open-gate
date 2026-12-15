/* SPDX-License-Identifier: GPL-3.0-or-later
 * USBCLK 3: what the stock Nikon Z50 firmware changes when its USB comes up, and which clock/reset bit the
 * DWC3 bus master needs to take a register write, measured on the camera. NKA application (Apps line, movie
 * mode). Writes A:\USBCLK.TXT. The log is kept in RAM: while the camera talks to a PC the card may belong
 * to the PC, so every save is retried and stage 5 waits for the card.
 * USBCLK 2 on the camera (2026-11-22): 150 bits cleared for 10 us, 0 hits - a stopped clock keeps register
 * CONTENTS, so stage 4 now checks WRITES: GTXTHRCFG (0x2AA0C108, 0 on stock, does not hold writes under
 * SAPP Linux) gets 0x00010000 (count field only, enable bit 29 clear) while the bit is clear, is read back
 * and written 0 again.
 *
 * Stage 1 (read only): words of the clock/reset/power/GPIO blocks, DWC3, glue/PHY, USB reset block, EXIU.
 * Stage 2 (read only): "plug the USB cable" - the same ~220 words are polled about every millisecond for up
 *   to 90 s; every change is logged with the time (first 6 changes per word, then only counted). Ends 2 s
 *   after GEVNTADR (0x2AA0C400) became non-zero (stock USB up), or on MENU / timeout.
 * Stage 3 (read only): the stage 1 snapshot again ("after").
 * Stage 4 (after OK; MENU leaves): for every set bit of the IP clock-enable/reset-release words 0x04281038-4C
 *   (cleared through the +0x200 alias, set back through +0x100) and of the clock words 0x04280024..0x88
 *   (read-modify-write, old word written back) the task, interrupts off on its core, clears ONE bit, waits
 *   ~10 us, reads the bus-master pulse (GDBGBMU 0x2AA0C16C, window 0x2AA10040, GEVNTADR), writes the GTXTHRCFG
 *   probe and reads it back, writes 0 there, restores the bit. Before the bits, the probe runs once with
 *   nothing cleared (control: must read back 0x00010000). Only when the pulse is present (USB up).
 *   Skipped: 0x40 bit 11, 0x44 bit 21 (card under SAPP), 0x3C bits 1/4/6 (killed the card, linux-r33).
 * Stage 5: "unplug the cable to save" if the card was busy: changes are traced again (D lines) and the file
 *   is retried every second until it is written (MENU: one more try, then leave).
 * Flash is never written.
 */
#include <stdint.h>
#include "z50_text.h"

#define LOG_SIZE 0x10000u
#define GDBGBMU 0x2aa0c16cu
#define WINDOW  0x2aa10040u
#define GEVNTADR 0x2aa0c400u
#define DSTS    0x2aa0c70cu
#define GTXTHRCFG 0x2aa0c108u
#define PROBE   0x00010000u
#define MAX_WATCH 256u
#define LOG_CHANGES 6u

static const app_api_t *volatile services;
static char log_text[LOG_SIZE];
static uint32_t log_used, log_saved;
static uint32_t ink, paper, mark, screen_row;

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
static int card_ok;
static int log_save(void)
{
    card_ok = z50_save(services, "A:\\USBCLK.TXT", log_text, log_used);
    if (card_ok) { log_saved = log_used; }
    return card_ok;
}

static void show(const char *text, uint32_t colour)
{
    z50_osd_t s;
    if (!z50_osd(services, &s)) { return; }
    if (screen_row >= TEXT_ROWS - 1u) { screen_row = 1; }
    text_line(&s, 0, screen_row++, text, TEXT_COLUMNS, colour, paper);
    z50_osd_flush(services, &s);
}

static uint32_t irq_off(void) { uint32_t v; __asm__ volatile("mrs %0, cpsr\n cpsid i" : "=r"(v) :: "memory"); return v; }
static void irq_back(uint32_t v) { __asm__ volatile("msr cpsr_c, %0" : : "r"(v) : "memory"); }
static uint32_t ticks(void)
{
    uint32_t lo, hi;
    __asm__ volatile("mrrc p15, 0, %0, %1, c14" : "=r"(lo), "=r"(hi));
    (void)hi;
    return lo;
}
static void wait_ticks(uint32_t n) { uint32_t t0 = ticks(); while (ticks() - t0 < n) { } }
static uint32_t rd(uint32_t a) { return *(volatile uint32_t *)a; }
static void wr(uint32_t a, uint32_t v) { *(volatile uint32_t *)a = v; __asm__ volatile("dsb sy" ::: "memory"); }

/* ---------- blocks read by stages 1-3 (all were read on stock before: dumps S70L/S70R, USBCLK 1) ---------- */
static const uint32_t SNAP[][2] = {          /* {first word, count} */
    { 0x04281000u, 32 }, { 0x04280000u, 36 }, { 0x04282000u, 16 }, { 0x04287000u, 8 }, { 0x0426a000u, 8 },
    { 0x04264000u, 16 }, { 0x04251000u, 4 }, { 0x2aa0c100u, 32 }, { 0x2aa0c200u, 4 }, { 0x2aa0c2c0u, 4 },
    { 0x2aa0c400u, 4 }, { 0x2aa0c700u, 8 }, { 0x2aa0c800u, 20 }, { 0x2aa10000u, 16 }, { 0x2aa20000u, 4 },
    { 0x2aa31080u, 2 }, { 0x2aa31100u, 4 }, { 0x2b100000u, 4 }, { 0x2b000000u, 8 },
};
#define NSNAP (sizeof SNAP / sizeof SNAP[0])

static void stage_snapshot(const char *tag)
{
    log_line(tag);
    for (uint32_t i = 0; i < NSNAP; i++) {
        char b[24];
        put_x(put_s(b, "# READ "), SNAP[i][0], 8);
        log_line(b);
        log_save();                                    /* a hang here names the block */
        for (uint32_t k = 0; k < SNAP[i][1]; k += 8) {
            char line[120], *o = put_x(line, SNAP[i][0] + 4u * k, 8);
            o = put_s(o, ":");
            for (uint32_t j = k; j < k + 8u && j < SNAP[i][1]; j++) { o = put_s(o, " "); o = put_x(o, rd(SNAP[i][0] + 4u * j), 8); }
            log_line(line);
        }
    }
    log_save();
}

/* ---------- stage 2: change trace while the cable is plugged ---------- */
static uint32_t watch[MAX_WATCH], last[MAX_WATCH], changes[MAX_WATCH], nwatch;

static void trace_line(const char *tag, uint32_t t, uint32_t a, uint32_t old, uint32_t now)
{
    char b[64], *o = put_s(b, tag); o = put_d(o, t); o = put_s(o, " "); o = put_x(o, a, 8);
    o = put_s(o, " "); o = put_x(o, old, 8); o = put_s(o, ">"); put_x(o, now, 8);
    log_line(b);
}

static void poll_changes(const char *tag, uint32_t now)
{
    for (uint32_t i = 0; i < nwatch; i++) {
        uint32_t v = rd(watch[i]);
        if (v != last[i]) {
            if (changes[i] < LOG_CHANGES) { trace_line(tag, now, watch[i], last[i], v); }
            changes[i]++;
            last[i] = v;
        }
    }
}

static void stage_trace(void)
{
    nwatch = 0;
    for (uint32_t i = 0; i < NSNAP; i++) {
        for (uint32_t j = 0; j < SNAP[i][1] && nwatch < MAX_WATCH; j++) {
            uint32_t a = SNAP[i][0] + 4u * j;
            if (a >= 0x2aa10000u && a < 0x2aa10040u) { continue; }   /* window: one word is enough */
            watch[nwatch] = a; last[nwatch] = rd(a); changes[nwatch] = 0; nwatch++;
        }
    }
    uint32_t t0 = z50_ms(), up_at = 0, saved_at = t0, polls = 0;
    log_line("== TRACE (C ms addr old>new)");
    log_save();
    show("PLUG USB CABLE TO PC NOW", mark);
    show("MENU = STOP TRACE", ink);
    for (;;) {
        uint32_t now = z50_ms() - t0;
        poll_changes("C ", now);
        polls++;
        if (!up_at && rd(GEVNTADR) != 0u) {
            up_at = now ? now : 1u;
            char b[40];
            put_d(put_s(b, "== USB UP at ms "), now);
            log_line(b);
            show("USB UP", mark);
        }
        if (up_at && now - up_at >= 2000u) { break; }
        if (now >= 90000u || (z50_keys(services) & Z50_MENU) || *services->stop_request) { break; }
        if (log_used != log_saved && z50_ms() - saved_at >= 2000u) { log_save(); saved_at = z50_ms(); }
        services->tk_dly_tsk(1);
    }
    char b[64], *o = put_s(b, "== TRACE END polls "); o = put_d(o, polls); o = put_s(o, " up "); put_d(o, up_at);
    log_line(b);
    for (uint32_t i = 0; i < nwatch; i++) {
        if (changes[i] > LOG_CHANGES) {
            char c[48], *p = put_x(put_s(c, "N "), watch[i], 8);
            p = put_s(p, " changes "); put_d(p, changes[i]);
            log_line(c);
        }
    }
    log_save();
}

/* ---------- stage 4: one bit at a time ---------- */
typedef struct { uint32_t bmu, win, adr, dsts, thr; } pulse_t;
static void pulse(pulse_t *p) { p->bmu = rd(GDBGBMU); p->win = rd(WINDOW); p->adr = rd(GEVNTADR); p->dsts = rd(DSTS); }

static char *put_pulse(char *o, const char *tag, const pulse_t *p)
{
    o = put_s(o, tag); o = put_x(o, p->bmu, 8); o = put_s(o, "/"); o = put_x(o, p->win, 8);
    o = put_s(o, "/"); o = put_x(o, p->adr, 8);
    return o;
}

/* write probe: GTXTHRCFG takes PROBE, read back, 0 again; returns the read-back word */
static uint32_t write_probe(void)
{
    wr(GTXTHRCFG, PROBE);
    uint32_t v = rd(GTXTHRCFG);
    wr(GTXTHRCFG, 0);
    return v;
}

static uint32_t probe_control;

static uint32_t hits, tests;

/* alias = 1: clear via reg+0x200, set via reg+0x100; alias = 0: read-modify-write of reg itself */
static void test_bit(uint32_t reg, uint32_t bit, int alias)
{
    pulse_t pre, during, after;
    uint32_t m = 1u << bit, old, now;
    char b[160], *o = put_s(b, "T "); o = put_x(o, reg, 8); o = put_s(o, " b"); put_d(o, bit);
    log_line(b);
    log_save();                                        /* written BEFORE the bit is touched */
    uint32_t s = irq_off();
    pulse(&pre);
    old = rd(reg);
    if (alias) { wr(reg + 0x200u, m); } else { wr(reg, old & ~m); }
    wait_ticks(480);                                   /* ~10 us at 48 MHz */
    now = rd(reg);
    pulse(&during);
    during.thr = write_probe();
    if (alias) { wr(reg + 0x100u, m); } else { wr(reg, old); }
    wait_ticks(480);
    pulse(&after);
    after.thr = write_probe();
    uint32_t back = rd(reg);
    irq_back(s);
    tests++;
    int hit = probe_control == PROBE && (during.thr != PROBE || during.bmu == 0u || during.win == 0u || during.adr != pre.adr);
    if (hit) { hits++; }
    o = put_s(b, hit ? "  HIT " : "  ok  "); o = put_x(o, old, 8); o = put_s(o, ">"); o = put_x(o, now, 8);
    o = put_s(o, ">"); o = put_x(o, back, 8);
    o = put_pulse(o, " pre ", &pre); o = put_pulse(o, " dur ", &during); o = put_s(o, " w "); o = put_x(o, during.thr, 8);
    o = put_pulse(o, " aft ", &after); o = put_s(o, " w "); put_x(o, after.thr, 8);
    log_line(b);
    log_save();
    if (hit) { show(b + 2, mark); }
}

static int skipped(uint32_t reg, uint32_t bit)
{
    return (reg == 0x04281040u && bit == 11u) || (reg == 0x04281044u && bit == 21u) ||
           (reg == 0x0428103cu && (bit == 1u || bit == 4u || bit == 6u));
}

static void stage_bits(void)
{
    uint32_t s = irq_off();
    uint32_t old = rd(GTXTHRCFG);
    probe_control = write_probe();
    irq_back(s);
    {
        char b[64], *o = put_s(b, "PROBE GTXTHRCFG was "); o = put_x(o, old, 8);
        o = put_s(o, " control "); put_x(o, probe_control, 8);
        log_line(b);
        log_save();
        show(b, ink);
    }
    if (old != 0u) { log_line("GTXTHRCFG not 0 on stock: probe skipped"); probe_control = 0; return; }
    /* r32 boot-only bits first (the likely USB ones), then the rest of each word */
    static const uint32_t FIRST[6] = { 0, 0x0f070000u, 0xcc900100u, 0xa019a000u, 0, 0x20080a0bu };
    for (uint32_t pass = 0; pass < 2; pass++) {
        for (uint32_t i = 0; i < 6; i++) {
            uint32_t reg = 0x04281038u + 4u * i, live = rd(reg);
            uint32_t set = pass ? live & ~FIRST[i] : live & FIRST[i];
            for (uint32_t bit = 0; bit < 32u; bit++) {
                if ((set >> bit) & 1u && !skipped(reg, bit)) { test_bit(reg, bit, 1); }
                if (*services->stop_request) { return; }
            }
        }
        log_line(pass ? "== CLKRST ALL DONE" : "== CLKRST BOOT-ONLY DONE");
        log_save();
        show(pass ? "CLKRST ALL DONE" : "CLKRST BOOT-ONLY DONE", ink);
    }
    static const uint32_t PLAIN[] = { 0x04280024u, 0x04280034u, 0x04280064u, 0x04280068u, 0x04280074u,
                                      0x04280078u, 0x0428007cu, 0x04280080u, 0x04280084u, 0x04280088u };
    for (uint32_t i = 0; i < sizeof PLAIN / sizeof PLAIN[0]; i++) {
        uint32_t live = rd(PLAIN[i]);
        for (uint32_t bit = 0; bit < 32u; bit++) {
            if ((live >> bit) & 1u) { test_bit(PLAIN[i], bit, 0); }
            if (*services->stop_request) { return; }
        }
    }
    log_line("== CLOCK WORDS DONE");
}

/* stage 5: keep tracing (D lines) and retry the file until the card takes it */
static void stage_save(void)
{
    if (log_save()) { return; }
    for (uint32_t i = 0; i < nwatch; i++) { changes[i] = 0; last[i] = rd(watch[i]); }
    log_line("== CARD BUSY: UNPLUG TRACE (D ms addr old>new)");
    show("UNPLUG USB CABLE TO SAVE", mark);
    uint32_t t0 = z50_ms(), tried = t0, menu = 0;
    for (;;) {
        uint32_t now = z50_ms() - t0;
        poll_changes("D ", now);
        if (z50_ms() - tried >= 1000u) {
            tried = z50_ms();
            if (log_save() || menu) { break; }
        }
        if (z50_keys(services) & Z50_MENU) { menu = 1; }
        if (now >= 600000u || *services->stop_request) { log_save(); break; }
        services->tk_dly_tsk(1);
    }
    if (card_ok) {
        char b[40];
        put_d(put_s(b, "== SAVED AFTER ms "), z50_ms() - t0);
        log_line(b);
        log_save();
    }
}

static uint32_t wait_ok_or_menu(uint32_t frames)
{
    uint32_t k = 0;
    for (uint32_t i = 0; i < 90u && (z50_keys(services) & (Z50_OK | Z50_MENU)); i++) { services->tk_dly_tsk(33); }
    for (uint32_t i = 0; i < frames && !*services->stop_request; i++) {
        k = z50_keys(services);
        if (k & (Z50_OK | Z50_MENU)) { break; }
        services->tk_dly_tsk(33);
    }
    return k;
}

int32_t usbclk_main(const app_api_t *api, uint32_t argc, const char *arg)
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
        text_line(&saved.s, 0, 0, " USBCLK 3  Z50", TEXT_COLUMNS, paper, ink);
        for (uint32_t i = 0; i < (uint32_t)saved.s.alpha_stride * saved.s.h; i++) { saved.s.alpha[i] = 255; }
        z50_osd_flush(api, &saved.s);
    }
    screen_row = 1;
    log_line("USBCLK 3");
    show("READING REGISTERS", ink);
    stage_snapshot("== BEFORE");
    stage_trace();
    show("READING REGISTERS AGAIN", ink);
    stage_snapshot("== AFTER");
    pulse_t p;
    pulse(&p);
    o = put_pulse(put_s(b, "BASE "), "", &p);
    log_line(b);
    log_save();
    show(b, ink);
    if (!(p.bmu && p.win)) { log_line("NO BMU PULSE: bit test skipped"); log_save(); show("NO PULSE, NO BIT TEST", mark); }
    else {
        show("OK = BIT TEST  MENU = EXIT", mark);
        if (wait_ok_or_menu(900u) & Z50_OK) {
            log_line("== BIT TEST");
            log_save();
            show("TESTING, DO NOT TOUCH", ink);
            stage_bits();
            o = put_s(b, "TESTS "); o = put_d(o, tests); o = put_s(o, " HITS "); put_d(o, hits);
            log_line(b);
            show(b, mark);
        } else { log_line("bit test not started"); }
    }
    log_line("== END");
    stage_save();
    show(card_ok ? "SAVED A:\\USBCLK.TXT" : "NOT SAVED: CARD BUSY", mark);
    if (screen) {
        text_line(&saved.s, 0, 14, " MENU=EXIT", TEXT_COLUMNS, paper, ink);
        z50_osd_flush(api, &saved.s);
    }
    for (uint32_t i = 0; i < 90u && (z50_keys(api) & Z50_MENU); i++) { api->tk_dly_tsk(33); }
    for (uint32_t i = 0; i < 1800u && !(z50_keys(api) & Z50_MENU) && !*api->stop_request; i++) { api->tk_dly_tsk(33); }
    if (screen) { z50_osd_restore(api, &saved); }
    return 0x600d;
}
