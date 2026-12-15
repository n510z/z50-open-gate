/* Passive observer for the C2.60 GEVG scheduler. No GEVG MMIO. */
#include "z50.h"
#include "z50_text.h"

#define WORD(a) (*(volatile const uint32_t *)(uintptr_t)(a))
#define MAX_ROWS 3001u
#define DURATION_MS 30000u

struct sample {
    uint32_t elapsed, flags, clock, lines, pending, active;
    uint32_t pool, slot, depth, valid, job, lists[4];
    uint32_t words[2], prefix[2][16];
};
struct header {
    uint32_t magic, version, row_bytes, count, status;
    uint32_t group0_clear, group0_set, handle_e8, handle_152;
};
struct capture {
    struct header h;
    struct sample rows[MAX_ROWS];
};
#define PAIR_WORDS 1600u  /* observed maxima in GV01: 1420 and 1594 */
#define PAIRS 8u
struct pair {
    uint32_t ms, job, lists[4], data[2][PAIR_WORDS];
};
struct pairs {
    uint32_t magic, version, record_bytes, count;
    struct pair records[PAIRS];
};

/* The last-dequeued slot is published by 10527570; it copies the job
 * at slot+12. 10527660 passes its four words at +0x24 to 10526c76.
 * GV00 on hardware placed the pool at 0xcd81e8c0, inside the stock
 * scatter extent [0xc0000000, 0xce9e0000). Keep reads inside one extent. */
static int in_pool_ram(uint32_t addr, unsigned bytes)
{
    return !(addr & 3) &&
        ((addr >= 0xc0000000 && addr <= 0xce9e0000u - bytes) ||
         (addr >= 0xe5600000 && addr <= 0xff8eb400u - bytes));
}

/* Only take command words directly addressable as known camera RAM. Other
 * DMA address spaces are recorded as descriptors without translation. */
static int command_ram(uint32_t address, unsigned n)
{
    return in_pool_ram(address, n*4) ||
        (address >= 0xcea00000 && address <= 0xd4dcb400u - n*4) ||
        (address >= 0xd4e00000 && address <= 0xe55e8000u - n*4) ||
        (address >= 0x8a600000 && address <= 0xbda62200 - n*4);
}

static unsigned prefix_words(uint32_t address, uint32_t words, uint32_t *out)
{
    if ((address & 7) || words < 2 || words > 16384 || (words & 1)) return 0;
    unsigned n = words < 16 ? words : 16;
    if (!command_ram(address, n)) return 0;
    for (unsigned i = 0; i < n; ++i) out[i] = WORD(address + 4*i);
    for (unsigned i = 0; i < n; ++i)
        if (out[i] != WORD(address + 4*i)) return 0;
    return n;
}

static void save_pair(struct pairs *p, const struct sample *s)
{
    if (!s->valid || !s->words[0] || !s->words[1] ||
        p->count >= (s->elapsed < 5000 ? 2u : PAIRS)) return;
    for (unsigned ch = 0; ch < 2; ++ch) {
        unsigned n = s->lists[2*ch+1];
        if (n > PAIR_WORDS || !command_ram(s->lists[2*ch], n)) return;
    }
    struct pair *r = &p->records[p->count];
    r->ms = s->elapsed;
    r->job = s->job;
    for (unsigned i = 0; i < 4; ++i) r->lists[i] = s->lists[i];
    for (unsigned ch = 0; ch < 2; ++ch)
        for (unsigned i = 0; i < r->lists[2*ch+1]; ++i)
            r->data[ch][i] = WORD(r->lists[2*ch] + 4*i);
    for (unsigned ch = 0; ch < 2; ++ch)
        for (unsigned i = 0; i < r->lists[2*ch+1]; ++i)
            if (r->data[ch][i] != WORD(r->lists[2*ch] + 4*i) ||
                (i < s->words[ch] && r->data[ch][i] != s->prefix[ch][i])) return;
    uint32_t job = s->pool + 0x74*s->slot + 12;
    if (WORD(0xc1d36abc) != s->pool || WORD(0xc1d36ab4) != s->slot ||
        WORD(job) != s->job) return;
    for (unsigned i = 0; i < 4; ++i)
        if (WORD(job + 0x24 + 4*i) != r->lists[i]) return;
    for (unsigned k = 0; k < p->count; ++k) {
        const struct pair *old = &p->records[k];
        if (r->lists[1] != old->lists[1] || r->lists[3] != old->lists[3]) continue;
        int equal = 1;
        for (unsigned ch = 0; ch < 2 && equal; ++ch)
            for (unsigned i = 0; i < r->lists[2*ch+1]; ++i)
                if (r->data[ch][i] != old->data[ch][i]) { equal = 0; break; }
        if (equal) return;
    }
    /* A rejected longer candidate may have used this slot previously. */
    for (unsigned ch = 0; ch < 2; ++ch)
        for (unsigned i = r->lists[2*ch+1]; i < PAIR_WORDS; ++i) r->data[ch][i] = 0;
    ++p->count;
}

static void sample(struct sample *s, uint32_t elapsed)
{
    s->elapsed = elapsed;
    s->flags = WORD(0xc18010c4); /* registered byte, then runtime gate flags */
    s->clock = WORD(0x04280084);
    s->lines = WORD(0x04281038); /* first status word; keep raw */
    /* GICD_ISPENDR4 / ISACTIVER4: IDs 129..131; neither acknowledges IRQ. */
    s->pending = WORD(0x04301210) & 14;
    s->active = WORD(0x04301310) & 14;
    s->depth = WORD(0xc1d36ab8);
    s->slot = WORD(0xc1d36ab4);
    s->pool = WORD(0xc1d36abc);
    if (!in_pool_ram(s->pool, 0x74) || s->slot >= 256) return;
    uint32_t slot = s->pool + 0x74 * s->slot;
    if (!in_pool_ram(slot, 0x74)) return;
    uint32_t job = slot + 12;
    s->job = WORD(job);
    for (unsigned i = 0; i < 4; ++i) s->lists[i] = WORD(job + 0x24 + i*4);
    unsigned kind = (s->job >> 8) & 255;
    if (!(s->job & 2) && (kind == 1 || kind == 8 || kind == 10)) {
        for (unsigned ch = 0; ch < 2; ++ch)
            s->words[ch] = prefix_words(s->lists[2*ch], s->lists[2*ch+1], s->prefix[ch]);
    }
    if (s->job != WORD(job)) return;
    for (unsigned i = 0; i < 4; ++i)
        if (s->lists[i] != WORD(job + 0x24 + i*4)) return;
    s->valid = s->slot == WORD(0xc1d36ab4) && s->pool == WORD(0xc1d36abc);
}

static void notice(const app_api_t *api, const char *message, const char *path)
{
    z50_osd_save_t saved = {0};
    if (!z50_osd(api, &saved.s) || saved.s.w != 720 || saved.s.h != 480) return;
    z50_osd_save(api, &saved);
    if (!saved.copy) return;
    for (unsigned line = 4; line <= 5; ++line) {
        for (unsigned y = line*TEXT_CELL_H; y < (line+1)*TEXT_CELL_H; ++y)
            for (unsigned x = TEXT_CELL_W; x < saved.s.w; ++x)
                saved.s.alpha[y*saved.s.alpha_stride + x] = 255;
        text_line(&saved.s, 1, line, line == 4 ? message : path, 29,
                  z50_yuv_pair(245,245,245), z50_yuv_pair(24,34,48));
    }
    z50_osd_flush(api, &saved.s);
    api->tk_dly_tsk(2000);
    z50_osd_restore(api, &saved);
}

static int exists(const app_api_t *api, const char *path)
{
    z50_file_t f;
    if (!z50_open_read(api, &f, path)) return 0;
    api->file_close(&f);
    return 1;
}

int32_t gevg_trace_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    (void)argc; (void)arg;
    if (!api || api->version < NKA_API_VERSION) return -1;
    if (WORD(0x10526f10) != 0x4ca2b570 || WORD(0x10526c78) != 0x4604460d ||
        WORD(0x101d9654) != 0xc1806d14) return -2;
    char start[] = "A:\\GV00.BIN", result[] = "A:\\GV00RUN.BIN", pair_path[] = "A:\\GV00CMD.BIN";
    unsigned id;
    for (id = 0; id < 100; ++id) {
        start[5] = result[5] = pair_path[5] = '0' + id/10;
        start[6] = result[6] = pair_path[6] = '0' + id%10;
        if (!exists(api, start) && !exists(api, result) && !exists(api, pair_path)) break;
    }
    if (id == 100) return -3;
    struct capture *c = api->malloc(sizeof(*c), 0);
    if (!c) return -4;
    struct pairs *p = api->malloc(sizeof(*p), 0);
    if (!p) { api->free(c); notice(api, "GEVG OUT OF MEMORY", start); return -4; }
    p->magic = 0x31505647; /* GVP1 */
    p->version = 1;
    p->record_bytes = sizeof(struct pair);
    p->count = 0;
    api->bzero(c, sizeof(*c));
    c->h.magic = 0x31545647; /* GVT1 */
    c->h.version = 3;
    c->h.row_bytes = sizeof(struct sample);
    c->h.group0_clear = WORD(0xc1806d14);
    c->h.group0_set = WORD(0xc1806d18);
    /* resource_get() returns a handle; these are not hardware addresses. */
    c->h.handle_e8 = WORD(0xc1901a08u + 4*0xe8);
    c->h.handle_152 = WORD(0xc1901a08u + 4*0x152);
    int ok = z50_save(api, start, c, sizeof(c->h));
    if (ok) {
        notice(api, "GEVG TEST  30 SEC", "WAIT 5 SEC THEN SCROLL MENU");
        uint32_t begin = z50_ms(), elapsed;
        do {
            elapsed = z50_ms() - begin;
            sample(&c->rows[c->h.count++], elapsed);
            save_pair(p, &c->rows[c->h.count-1]);
            if (*api->stop_request || elapsed >= DURATION_MS || c->h.count == MAX_ROWS) break;
            api->tk_dly_tsk(11);
        } while (1);
        c->h.status = *api->stop_request ? 2 : elapsed >= DURATION_MS ? 1 : 3;
        ok = z50_save(api, result, c, sizeof(c->h) + c->h.count*sizeof(struct sample));
        if (ok) ok = z50_save(api, pair_path, p, sizeof(*p)-sizeof(p->records)+p->count*sizeof(struct pair));
    }
    unsigned captured = p->count;
    api->free(p);
    api->free(c);
    notice(api, !ok ? "GEVG SD WRITE FAILED" : captured ? "GEVG COMMANDS SAVED" : "GEVG NO COMMAND PAIR", pair_path);
    return ok ? 0 : -5;
}
