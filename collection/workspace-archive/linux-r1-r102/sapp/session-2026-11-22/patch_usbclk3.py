"""USBCLK 3: log kept in RAM and saved when the card is free; bit test measures WRITES to GTXTHRCFG."""
from pathlib import Path

p = Path(__file__).resolve().parent / 'usbclk.c'
s = p.read_text(encoding='utf-8')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:60], s.count(a))
    s = s.replace(a, b)


rep(''' * USBCLK 2: what the stock Nikon Z50 firmware changes when its USB comes up, measured on the camera.
 * NKA application (Apps line, movie mode). Writes A:\\USBCLK.TXT, saved after every stage and every second
 * while tracing, so a hang leaves everything before it.
''', ''' * USBCLK 3: what the stock Nikon Z50 firmware changes when its USB comes up, and which clock/reset bit the
 * DWC3 bus master needs to take a register write, measured on the camera. NKA application (Apps line, movie
 * mode). Writes A:\\USBCLK.TXT. The log is kept in RAM: while the camera talks to a PC the card may belong
 * to the PC, so every save is retried and stage 5 waits for the card.
 * USBCLK 2 on the camera (2026-11-22): 150 bits cleared for 10 us, 0 hits - a stopped clock keeps register
 * CONTENTS, so stage 4 now checks WRITES: GTXTHRCFG (0x2AA0C108, 0 on stock, does not hold writes under
 * SAPP Linux) gets 0x00010000 (count field only, enable bit 29 clear) while the bit is clear, is read back
 * and written 0 again.
''')
rep(''' *   ~10 us, reads the bus-master pulse (GDBGBMU 0x2AA0C16C, window 0x2AA10040, GEVNTADR), restores, reads again.
 *   Only when the pulse is present (USB up). Nothing is written to the DWC3 itself.
''', ''' *   ~10 us, reads the bus-master pulse (GDBGBMU 0x2AA0C16C, window 0x2AA10040, GEVNTADR), writes the GTXTHRCFG
 *   probe and reads it back, writes 0 there, restores the bit. Before the bits, the probe runs once with
 *   nothing cleared (control: must read back 0x00010000). Only when the pulse is present (USB up).
''')
rep(''' * Flash is never written.
 */''', ''' * Stage 5: "unplug the cable to save" if the card was busy: changes are traced again (D lines) and the file
 *   is retried every second until it is written (MENU: one more try, then leave).
 * Flash is never written.
 */''')
rep('#define DSTS    0x2aa0c70cu\n', '#define DSTS    0x2aa0c70cu\n#define GTXTHRCFG 0x2aa0c108u\n#define PROBE   0x00010000u\n')
rep('static void log_save(void) { z50_save(services, "A:\\\\USBCLK.TXT", log_text, log_used); log_saved = log_used; }',
    '''static int card_ok;
static int log_save(void)
{
    card_ok = z50_save(services, "A:\\\\USBCLK.TXT", log_text, log_used);
    if (card_ok) { log_saved = log_used; }
    return card_ok;
}''')
rep('''static void trace_line(uint32_t t, uint32_t a, uint32_t old, uint32_t now)
{
    char b[64], *o = put_s(b, "C "); o = put_d(o, t);''', '''static void trace_line(const char *tag, uint32_t t, uint32_t a, uint32_t old, uint32_t now)
{
    char b[64], *o = put_s(b, tag); o = put_d(o, t);''')
rep('''static void stage_trace(void)
{
    nwatch = 0;''', '''static void poll_changes(const char *tag, uint32_t now)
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
    nwatch = 0;''')
rep('''        uint32_t now = z50_ms() - t0;
        for (uint32_t i = 0; i < nwatch; i++) {
            uint32_t v = rd(watch[i]);
            if (v != last[i]) {
                if (changes[i] < LOG_CHANGES) { trace_line(now, watch[i], last[i], v); }
                changes[i]++;
                last[i] = v;
            }
        }
        polls++;''', '''        uint32_t now = z50_ms() - t0;
        poll_changes("C ", now);
        polls++;''')
rep('''        if (log_used != log_saved && z50_ms() - saved_at >= 1000u) { log_save(); saved_at = z50_ms(); }''',
    '''        if (log_used != log_saved && z50_ms() - saved_at >= 2000u) { log_save(); saved_at = z50_ms(); }''')
# stage 4: write probe
rep('typedef struct { uint32_t bmu, win, adr, dsts; } pulse_t;', 'typedef struct { uint32_t bmu, win, adr, dsts, thr; } pulse_t;')
rep('''static char *put_pulse(char *o, const char *tag, const pulse_t *p)
{
    o = put_s(o, tag); o = put_x(o, p->bmu, 8); o = put_s(o, "/"); o = put_x(o, p->win, 8);
    o = put_s(o, "/"); o = put_x(o, p->adr, 8);
    return o;
}''', '''static char *put_pulse(char *o, const char *tag, const pulse_t *p)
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

static uint32_t probe_control;''')
rep('''    now = rd(reg);
    pulse(&during);
    if (alias)''', '''    now = rd(reg);
    pulse(&during);
    during.thr = write_probe();
    if (alias)''')
rep('''    pulse(&after);
    uint32_t back = rd(reg);
    irq_back(s);
    tests++;
    int hit = pre.bmu && pre.win && (during.bmu == 0u || during.win == 0u || during.adr != pre.adr);''', '''    pulse(&after);
    after.thr = write_probe();
    uint32_t back = rd(reg);
    irq_back(s);
    tests++;
    int hit = probe_control == PROBE && (during.thr != PROBE || during.bmu == 0u || during.win == 0u || during.adr != pre.adr);''')
rep('''    o = put_pulse(o, " pre ", &pre); o = put_pulse(o, " dur ", &during); put_pulse(o, " aft ", &after);''',
    '''    o = put_pulse(o, " pre ", &pre); o = put_pulse(o, " dur ", &during); o = put_s(o, " w "); o = put_x(o, during.thr, 8);
    o = put_pulse(o, " aft ", &after); o = put_s(o, " w "); put_x(o, after.thr, 8);''')
rep('''static void stage_bits(void)
{''', '''static void stage_bits(void)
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
    if (old != 0u) { log_line("GTXTHRCFG not 0 on stock: probe skipped"); probe_control = 0; return; }''')
# stage 5 + end
rep('''static uint32_t wait_ok_or_menu(uint32_t frames)''', '''/* stage 5: keep tracing (D lines) and retry the file until the card takes it */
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

static uint32_t wait_ok_or_menu(uint32_t frames)''')
rep('''    log_line("== END");
    log_save();
    show("SAVED A:\\\\USBCLK.TXT", mark);''', '''    log_line("== END");
    stage_save();
    show(card_ok ? "SAVED A:\\\\USBCLK.TXT" : "NOT SAVED: CARD BUSY", mark);''')
rep('" USBCLK 2  Z50"', '" USBCLK 3  Z50"')
rep('log_line("USBCLK 2");', 'log_line("USBCLK 3");')
p.write_text(s, encoding='utf-8')
print('ok')
