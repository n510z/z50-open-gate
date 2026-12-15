/* SPDX-License-Identifier: GPL-2.0-or-later */
/*
 * encmodel_test.c — тест модели encmodel.h на хосте (без QEMU, без прошивки).
 * Колбэки pick_frame / encode_frame — заглушки: они НЕ забирают кадр из гостевой RAM и НЕ кодируют.
 * Поэтому тест доказывает только логику регистров/статуса/отказов модели, не запись видео.
 *
 *   gcc -std=c11 -Wall -Wextra -Werror -O2 -o encmodel_test encmodel_test.c && ./encmodel_test
 */
#include "encmodel.h"

#include <stdlib.h>

static int g_fail, g_checks;

#define CHECK(cond, ...) \
    do { \
        g_checks++; \
        if (!(cond)) { \
            g_fail++; \
            printf("FAIL line %d: ", __LINE__); \
            printf(__VA_ARGS__); \
            printf("\n"); \
        } \
    } while (0)

static struct {
    unsigned available, encoded, fail_encode, zero_bytes, wrong_size;
    Z50EFrame last;
    unsigned logs, hypothesis_logs;
} g;

static int stub_pick(void *ctx, Z50EFrame *out)
{
    (void)ctx;
    memset(out, 0, sizeof *out);
    if (!g.available) { return 0; }
    g.available--;
    out->y_addr = 0xf236ac00ull + 0x1105800ull * g.encoded;      /* адреса как в дампе пула 0x1b — только для теста */
    out->c_addr = out->y_addr + (uint64_t)3840 * 2160;
    out->width = g.wrong_size ? 1920u : 3840u;
    out->height = g.wrong_size ? 1080u : 2560u;
    out->y_stride = 3980; out->c_stride = 1990;                  /* 0xF90 из дескриптора 0x101271C4 */
    out->index = g.encoded;
    return 1;
}

static int stub_encode(void *ctx, const Z50EFrame *in, uint32_t *bytes)
{
    (void)ctx;
    if (g.fail_encode) { return 1; }
    g.encoded++;
    g.last = *in;
    *bytes = g.zero_bytes ? 0u : (in->width / 16u) * (in->height / 16u) * 24u + in->index;
    return 0;
}

static void stub_log(void *ctx, const char *line)
{
    (void)ctx;
    g.logs++;
    if (strstr(line, "hypothesis=1")) { g.hypothesis_logs++; }
}

static Z50EModel fresh(void)
{
    Z50EModel m;
    memset(&g, 0, sizeof g);
    z50e_init(&m, NULL, stub_pick, stub_encode, stub_log);
    return m;
}

/* Конфигурация 3840x2560 ровно теми записями, что дал стенд на стоковом EG (out\enc\encoder-lab.json),
 * плюс три записи из трассы QEMU (README-RU.md:390-394). */
static void configure(Z50EModel *m, uint32_t mb)
{
    z50e_write(m, Z50E_REG_WIDTH, 0x8000u | 3840u);
    z50e_write(m, Z50E_REG_HEIGHT, 2560u);
    z50e_write(m, Z50E_REG_FPS, 23u);
    z50e_write(m, Z50E_REG_GOP, 0x100Fu);
    z50e_write(m, Z50E_REG_PROFILE, 100u);
    z50e_write(m, Z50E_REG_LEVEL, 51u);
    z50e_write(m, Z50E_REG_MB, mb);
    z50e_write(m, Z50E_REG_IRQ_EN, 0x1ffeb0u);
    z50e_write(m, Z50E_REG_CMD, 0x800u);
    z50e_write(m, Z50E_REG_ENDREQ, 0u);
}

int main(void)
{
    uint32_t v = 0xdeadbeefu;

    /* T1: без конфигурации — отказ, ничего не выдумывается */
    {
        Z50EModel m = fresh();
        CHECK(z50e_tick(&m) == Z50E_ERR_DISABLED, "T1 tick on IDLE must be DISABLED");
        z50e_write(&m, Z50E_REG_CMD, 0x800u);
        CHECK(m.state == Z50E_IDLE && m.last_error == Z50E_ERR_UNCONFIGURED, "T1 unconfigured setup must not arm (state %u err %d)", m.state, m.last_error);
        CHECK(z50e_read(&m, Z50E_REG_STATUS, &v) == 1 && v == 0, "T1 status must stay 0");
        CHECK(m.frames_encoded == 0 && z50e_irq_level(&m) == 0 && g.encoded == 0, "T1 nothing encoded, no IRQ");
    }

    /* T2: конфигурация стенда + трасса -> ARMED -> RUNNING -> 3 кадра -> статус и IRQ -> ACK гасит */
    {
        Z50EModel m = fresh();
        configure(&m, 38400u);
        CHECK(m.state == Z50E_ARMED && m.last_error == Z50E_OK, "T2 setup must arm (state %u err %d)", m.state, m.last_error);
        CHECK(z50e_width(&m) == 3840u && z50e_height(&m) == 2560u, "T2 geometry %ux%u", z50e_width(&m), z50e_height(&m));
        CHECK(z50e_tick(&m) == Z50E_ERR_DISABLED && m.frames_encoded == 0, "T2 tick on ARMED (not enabled) must not encode");
        z50e_write(&m, Z50E_REG_ENABLE, 1u);
        CHECK(m.state == Z50E_RUNNING, "T2 enable must start (state %u)", m.state);
        g.available = 1;
        CHECK(z50e_tick(&m) == Z50E_OK && m.frames_encoded == 1, "T2 first frame");
        CHECK((m.status & (Z50E_ST_BANK0 | Z50E_ST_BANK1)) == Z50E_ST_BANK0, "T2 frame 1 -> bank0 (hypothesis): 0x%08x", m.status);
        z50e_write(&m, Z50E_REG_ACK, m.status);
        CHECK(m.status == 0 && z50e_irq_level(&m) == 0, "T2 ACK must clear status and IRQ (0x%08x)", m.status);
        g.available = 2;
        CHECK(z50e_tick(&m) == Z50E_OK && z50e_tick(&m) == Z50E_OK && m.frames_encoded == 3 && g.encoded == 3, "T2 three frames must encode");
        CHECK((m.status & (Z50E_ST_BANK0 | Z50E_ST_BANK1)) == (Z50E_ST_BANK0 | Z50E_ST_BANK1), "T2 status is sticky until ACK: frames 2,3 set bank1 and bank0: 0x%08x", m.status);
        CHECK(z50e_read(&m, Z50E_REG_STATUS, &v) == 1 && v == m.status, "T2 status register reads model status");
        CHECK((m.status & (Z50E_ST_FRAME | Z50E_ST_SYNC)) == (Z50E_ST_FRAME | Z50E_ST_SYNC), "T2 frame+sync bits (hypothesis) set: 0x%08x", m.status);
        CHECK(z50e_irq_level(&m) == 1, "T2 IRQ asserted with mask 0x1ffeb0");
        CHECK(g.last.width == 3840u && g.last.height == 2560u && g.last.index == 2u && g.last.y_addr != 0, "T2 encoder got the picked frame");
        z50e_write(&m, Z50E_REG_ACK, m.status);
        CHECK(m.status == 0 && z50e_irq_level(&m) == 0, "T2 final ACK clears status and IRQ (0x%08x)", m.status);
        printf("info T2: mask 0x1ffeb0 written by Z50 firmware enables hypothesis bits: SYNC(bit7)=%u FRAME(bit12)=%u END(bit15)=%u BANK0(bit16)=%u BANK1(bit17)=%u\n",
               (0x1ffeb0u >> 7) & 1u, (0x1ffeb0u >> 12) & 1u, (0x1ffeb0u >> 15) & 1u, (0x1ffeb0u >> 16) & 1u, (0x1ffeb0u >> 17) & 1u);
    }

    /* T3: нет кадра — ни статуса, ни IRQ, только счётчик */
    {
        Z50EModel m = fresh();
        configure(&m, 38400u);
        z50e_write(&m, Z50E_REG_ENABLE, 1u);
        g.available = 0;
        CHECK(z50e_tick(&m) == Z50E_ERR_NO_FRAME && z50e_tick(&m) == Z50E_ERR_NO_FRAME, "T3 starved ticks");
        CHECK(m.frames_encoded == 0 && m.status == 0 && z50e_irq_level(&m) == 0, "T3 starved must not raise status/IRQ");
        CHECK(m.frames_starved == 2, "T3 starved counter %u", m.frames_starved);
    }

    /* T4: маска прерываний */
    {
        Z50EModel m = fresh();
        configure(&m, 38400u);
        z50e_write(&m, Z50E_REG_ENABLE, 1u);
        z50e_write(&m, Z50E_REG_IRQ_EN, 0u);
        g.available = 1;
        z50e_tick(&m);
        CHECK(m.status != 0 && z50e_irq_level(&m) == 1, "T4 Z6II convention: mask 0 before programming = all enabled");
        m.mask_zero_means_all = false;
        CHECK(z50e_irq_level(&m) == 0, "T4 strict mask 0 = IRQ masked");
        m.mask_zero_means_all = true;
        z50e_write(&m, Z50E_REG_IRQ_EN, Z50E_ST_END);
        CHECK(z50e_irq_level(&m) == 0, "T4 only END enabled -> frame status gives no IRQ");
    }

    /* T5: рассогласование MB (0xC80 != (W/16)*(H/16)) — отказ */
    {
        Z50EModel m = fresh();
        configure(&m, 32400u);                        /* как у 3840x2160, а геометрия 3840x2560 */
        CHECK(m.state == Z50E_IDLE && m.last_error == Z50E_ERR_INCONSISTENT, "T5 MB mismatch must refuse (state %u err %d)", m.state, m.last_error);
        z50e_write(&m, Z50E_REG_ENABLE, 1u);
        CHECK(m.state == Z50E_IDLE, "T5 enable must not start an inconsistent config");
    }

    /* T6/T7: ошибки кодера не становятся «успешным пустым кадром» */
    {
        Z50EModel m = fresh();
        configure(&m, 38400u);
        z50e_write(&m, Z50E_REG_ENABLE, 1u);
        g.available = 1; g.fail_encode = 1;
        CHECK(z50e_tick(&m) == Z50E_ERR_ENCODER && m.frames_encoded == 0 && m.status == 0, "T6 encoder failure");
        g.fail_encode = 0; g.available = 1; g.zero_bytes = 1;
        CHECK(z50e_tick(&m) == Z50E_ERR_ENCODER && m.frames_encoded == 0 && m.status == 0, "T7 zero bytes is a failure");
    }

    /* T8: кадр не той геометрии, чем настроен кодер, — не кодируется */
    {
        Z50EModel m = fresh();
        configure(&m, 38400u);
        z50e_write(&m, Z50E_REG_ENABLE, 1u);
        g.available = 1; g.wrong_size = 1;
        CHECK(z50e_tick(&m) == Z50E_ERR_INCONSISTENT && g.encoded == 0 && m.frames_encoded == 0, "T8 wrong frame size");
    }

    /* T9/T10: неизвестная команда не выполняется; неизвестный регистр хранится, но не исполняется */
    {
        Z50EModel m = fresh();
        configure(&m, 38400u);
        z50e_write(&m, Z50E_REG_CMD, 0x2000u);       /* «конец» у Z6II — для Z50 неизвестно */
        CHECK(m.unknown_commands == 1 && m.state == Z50E_ARMED, "T9 unknown command must not change state");
        z50e_write(&m, 0x124u, 5u);                   /* кратно 4: аксессор — 32-битный str r1,[r0,r2] */
        CHECK(z50e_read(&m, 0x124u, &v) == 1 && v == 5u && m.unknown_writes == 1, "T10 unknown register retained");
    }

    /* T11: конец потока [Z6II]: ENDING -> последний кадр -> статус END */
    {
        Z50EModel m = fresh();
        configure(&m, 38400u);
        z50e_write(&m, Z50E_REG_ENABLE, 1u);
        g.available = 1;
        z50e_tick(&m);
        z50e_write(&m, Z50E_REG_ENDREQ, 0x1000u);
        CHECK(m.state == Z50E_ENDING, "T11 end request -> ENDING (state %u)", m.state);
        g.available = 1;
        CHECK(z50e_tick(&m) == Z50E_OK && m.frames_encoded == 2, "T11 a frame already queued is still encoded");
        CHECK(z50e_tick(&m) == Z50E_OK && m.state == Z50E_STOPPED, "T11 no frame after end -> STOPPED");
        CHECK((m.status & Z50E_ST_END) != 0 && z50e_irq_level(&m) == 1, "T11 END status 0x%08x", m.status);
        CHECK((m.reg[Z50E_REG_ENDREQ / 4] & 0x8000u) != 0, "T11 ENDREQ readback bit 15 [Z6II]");
    }

    /* T12: границы блока */
    {
        Z50EModel m = fresh();
        CHECK(z50e_write(&m, 0x1000u, 1u) == 0 && z50e_write(&m, 2u, 1u) == 0, "T12 writes outside/unaligned are not ours");
        CHECK(z50e_read(&m, 0x1000u, &v) == 0 && z50e_read(&m, 6u, &v) == 0, "T12 reads outside/unaligned are not ours");
    }

    /* T13: справочно о пределах уровня */
    {
        CHECK(!z50e_frame_fits_level(3840u, 2560u, 51u), "T13 3840x2560 exceeds MaxFS of level 5.1");
        CHECK(z50e_frame_fits_level(3840u, 2160u, 51u) && z50e_frame_fits_level(1920u, 1080u, 41u), "T13 stock sizes fit");
    }

    /* T14: порядок записей трассы Z50 (README-RU.md:390-394) — хранится, статус не выдумывается */
    {
        Z50EModel m = fresh();
        CHECK(z50e_read(&m, Z50E_REG_CLOCK, &v) == 1 && v == 0, "T14 clock register reads 0 before writes");
        z50e_write(&m, Z50E_REG_CMD, 0x800u);
        z50e_write(&m, Z50E_REG_IRQ_EN, 0x1ffeb0u);
        z50e_write(&m, Z50E_REG_ENDREQ, 0u);
        z50e_write(&m, Z50E_REG_CLOCK, 8u); z50e_write(&m, Z50E_REG_CLOCK, 0xAu);
        z50e_write(&m, Z50E_REG_CLOCK, 0xBu); z50e_write(&m, Z50E_REG_CLOCK, 0xFu);
        CHECK(z50e_read(&m, Z50E_REG_CLOCK, &v) == 1 && v == 0xFu, "T14 clock register retains 0xF");
        CHECK(m.status == 0 && z50e_irq_level(&m) == 0 && m.state == Z50E_IDLE, "T14 trace order alone must not create status/IRQ/encoding");
    }

    /* T15: модель честно помечает себя как содержащую гипотезы */
    {
        Z50EModel m = fresh();
        configure(&m, 38400u);
        CHECK(m.hypothesis == true, "T15 hypothesis flag");
        CHECK(g.hypothesis_logs >= 1, "T15 hypothesis=1 lines in the log: %u of %u", g.hypothesis_logs, g.logs);
    }

    printf("%s: %d checks, %d failed\n", g_fail ? "FAIL" : "PASS", g_checks, g_fail);
    return g_fail ? 1 : 0;
}
