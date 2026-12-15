def z50_ppc_frame_model(text):
    """S173 opt-in Z50_PPC_FRAME_MODEL=1: per-frame FE/PPC ISP bank-0 edges.

    Camera evidence S92 (movie LV, 104 frames): bank0 enabled-status cycle per
    frame 0x21, 0x08, 0x10, 0x40, four separate interrupts each acked by the ISR
    (IRQ94 decoder 0x101165e0). Reference Z6II model abaeyens/qemu-expeed
    expeed6_sif.c (frame tick ~33 ms, PPC bank0 0x69, bank7 0x1, SDES 0x20065508
    |= 3 -> IRQ92). Timing within the frame is a hypothesis: four fixed slots of
    period/4, independent of whether the previous edge was acked (status is a
    W1C latch; z50_isp_irq is level = enable & status). Only enabled bits are
    set. Sub-flags: Z50_PPC_FRAME_BANK7=1 (bank7 |= 1 & enable per frame, Z6II)
    and Z50_PPC_FRAME_SDES=1 (needs Z50_SDES_MODEL=1 and an armed SDES model:
    0x20065508 |= 3 & enable per frame through the existing SDES status/W1C/IRQ92
    path while the firmware's LAST WRITE to 0x20065504 has bits 0xc000; the
    emulator read-back of 0x20065504 is consumed to 0 by S113, the camera S70R
    reads 0xc000 with 0x2006550c=0xf3). Without Z50_PPC_FRAME_MODEL nothing changes.
    """
    if 'z50_ppc_frame_tick' in text:
        return text
    edits = (
        ('    bool sdes_armed; /* S112: passive until first real mode request */\n',
         '    bool sdes_armed; /* S112: passive until first real mode request */\n'
         '    uint32_t sdes_mode_written; /* S173: last firmware write to 0x20065504 */\n'
         '    bool ppc_frame_model, ppc_frame_bank7, ppc_frame_sdes, ppc_frame_running;\n'
         '    QEMUTimer *ppc_frame_timer;\n'
         '    unsigned ppc_frame_phase, ppc_frame_seq, ppc_frame_sdes_count;\n'),
        ('        s->sdes_mode_regs[bank] = *value;\n        unsigned mode = (*value >> 14) & 3;\n',
         '        s->sdes_mode_regs[bank] = *value;\n'
         '        if (bank) { s->sdes_mode_written = *value; }\n'
         '        unsigned mode = (*value >> 14) & 3;\n'),
        ('static void z50_capture_test_update(Z50LabState *s)\n{\n',
         r'''/* S173 opt-in per-frame FE/PPC interrupt source (Z50_PPC_FRAME_MODEL=1).
 * Camera S92: bank0 cycle 0x21 -> 0x08 -> 0x10 -> 0x40 each frame (IRQ94).
 * Slot timing (period/4 apart) and the Z6II bank7/SDES extras are hypotheses. */
static bool z50_sdes_int_ready(Z50LabState *s, int intno);
static void z50_sdes_sequence_irq(Z50LabState *s);

static void z50_ppc_frame_tick(void *opaque)
{
    static const uint32_t edges[4] = {0x21, 0x08, 0x10, 0x40};
    Z50LabState *s = opaque;
    if (!s->ppc_frame_running) { return; }
    uint64_t period = s->capture_period_ns ? s->capture_period_ns : 33333333;
    unsigned phase = s->ppc_frame_phase;
    s->ppc_frame_phase = (phase + 1) & 3;
    if (phase == 0) { s->ppc_frame_seq++; }
    bool log = s->ppc_frame_seq == 1 || !(s->ppc_frame_seq % 30);
    uint32_t unacked = s->capture_isp_irq_status[0] & s->capture_isp_irq_enable[0];
    uint32_t bits = edges[phase] & s->capture_isp_irq_enable[0];
    s->capture_isp_irq_status[0] |= bits;
    uint32_t bank7 = 0;
    if (phase == 0 && s->ppc_frame_bank7) {
        bank7 = 1 & s->capture_isp_irq_enable[7];
        s->capture_isp_irq_status[7] |= bank7;
    }
    z50_isp_irq(s);
    if (log) {
        fprintf(stderr, "Z50_PPC_FRAME seq=%u phase=%u bank0_edge=0x%x set=0x%x enable0=0x%x unacked_before=0x%x bank7=0x%x hypothesis=1\n",
                s->ppc_frame_seq, phase, edges[phase], bits, s->capture_isp_irq_enable[0], unacked, bank7);
    }
    if (phase == 0 && s->ppc_frame_sdes && s->sdes_model && s->sdes_armed &&
        (s->sdes_mode_written & 0xc000)) {
        if (z50_sdes_int_ready(s, 92)) {
            uint32_t seq = 3 & s->sdes_sequence_enable;
            s->sdes_sequence_status |= seq;
            z50_sdes_sequence_irq(s);
            s->ppc_frame_sdes_count++;
            if (log) {
                fprintf(stderr, "Z50_PPC_FRAME_SDES seq=%u n=%u status_set=0x%x enable=0x%x mode_written=0x%x irq92 hypothesis=1\n",
                        s->ppc_frame_seq, s->ppc_frame_sdes_count, seq, s->sdes_sequence_enable, s->sdes_mode_written);
            }
        } else if (log) {
            fprintf(stderr, "Z50_PPC_FRAME_SDES_SKIPPED seq=%u int92_unregistered hypothesis=1\n", s->ppc_frame_seq);
        }
    }
    timer_mod(s->ppc_frame_timer, qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL) + period / 4);
}

static void z50_ppc_frame_update(Z50LabState *s)
{
    if (!s->ppc_frame_model || !s->ppc_frame_timer) { return; }
    bool running = s->capture_control[2] && !(s->capture_control[0] & 3);
    if (running && !s->ppc_frame_running) {
        uint64_t period = s->capture_period_ns ? s->capture_period_ns : 33333333;
        s->ppc_frame_phase = 0;
        timer_mod(s->ppc_frame_timer, qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL) + period / 4);
        fprintf(stderr, "Z50_PPC_FRAME_START seq=%u period_ns=%" PRIu64 " enable0=0x%x enable7=0x%x sdes_mode_written=0x%x hypothesis=1\n",
                s->ppc_frame_seq, period, s->capture_isp_irq_enable[0], s->capture_isp_irq_enable[7], s->sdes_mode_written);
    } else if (!running && s->ppc_frame_running) {
        timer_del(s->ppc_frame_timer);
        fprintf(stderr, "Z50_PPC_FRAME_STOP seq=%u hypothesis=1\n", s->ppc_frame_seq);
    }
    s->ppc_frame_running = running;
}

static void z50_capture_test_update(Z50LabState *s)
{
    z50_ppc_frame_update(s);
'''),
        ('        z50_frame_init(s);\n',
         '        z50_frame_init(s);\n'
         '        s->ppc_frame_model = g_strcmp0(getenv("Z50_PPC_FRAME_MODEL"), "1") == 0;\n'
         '        if (s->ppc_frame_model) {\n'
         '            s->ppc_frame_bank7 = g_strcmp0(getenv("Z50_PPC_FRAME_BANK7"), "1") == 0;\n'
         '            s->ppc_frame_sdes = g_strcmp0(getenv("Z50_PPC_FRAME_SDES"), "1") == 0;\n'
         '            s->ppc_frame_timer = timer_new_ns(QEMU_CLOCK_VIRTUAL, z50_ppc_frame_tick, s);\n'
         '            fprintf(stderr, "Z50_PPC_FRAME_MODEL source=camera_s92_bank0_cycle+z6ii_expeed6_sif bank0=21,08,10,40 slots=period/4 bank7=%u sdes=%u sdes_model=%u hypothesis=1\\n",\n'
         '                    s->ppc_frame_bank7, s->ppc_frame_sdes, s->sdes_model);\n'
         '        }\n'),
    )
    for old, new in edits:
        assert text.count(old) == 1, old[:70]
        text = text.replace(old, new)
    return text


