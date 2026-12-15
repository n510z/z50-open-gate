/* SPDX-License-Identifier: GPL-3.0-or-later
 * Stub application B for the ext-loader bench (resident, "B lut engine").
 * Demonstrates the mailbox: records the entry argument, then polls the loader state block
 * (found through api->stop_request - 1, see ext_mail.h) until the mailbox generation changes;
 * records every message, exits on "!quit" or the stop request, and writes A:\BB_LOG.TXT.
 */
#include <stdint.h>
#include "fw/app_api.h"
#include "ext_mail.h"

static char journal[512];                                    /* .bss: the loader zeroes it */
static uint32_t jlen;

static char *put_str(char *o, const char *s) { while (*s) { *o++ = *s++; } return o; }

static char *put_num(char *o, uint32_t v)
{
    char t[12];
    uint32_t n = 0;
    do { t[n++] = (char)('0' + v % 10u); v /= 10u; } while (v);
    while (n) { *o++ = t[--n]; }
    return o;
}

static void rec(const char *s)
{
    while (*s && jlen + 1u < sizeof journal) { journal[jlen++] = *s++; }
    if (jlen + 1u < sizeof journal) { journal[jlen++] = '|'; }
}

static int eq(const char *a, const char *b) { while (*a && *a == *b) { a++; b++; } return *a == *b; }

static int save_journal(const app_api_t *api)
{
    uint32_t ctx[12], put = 0;
    api->bzero(ctx, sizeof ctx);
    api->file_path(ctx, "A:\\BB_LOG.TXT");
    if ((uint32_t)api->file_open(ctx, 0x301, 0) != 0x04390080u) { return -1; }
    api->cache_clean(journal, jlen);
    api->file_write((int32_t)ctx[2], journal, jlen, &put);
    api->file_close(ctx);
    return put == jlen ? 0 : -2;
}

int32_t app_b_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    volatile const uint32_t *st = api->stop_request - 1;     /* the EXT_STATE block, ext_mail.h */
    uint32_t gen = st[EXT_W_MAILGEN];
    char line[96], *o;
    o = line;
    o = put_str(o, "B argc=");
    o = put_num(o, argc);
    o = put_str(o, " arg=");
    o = put_str(o, arg ? arg : "(null)");
    *o = 0;
    rec(line);
    for (;;) {
        if (*api->stop_request) { rec("STOP"); break; }
        if (st[EXT_W_MAILGEN] != gen) {
            const char *msg;
            gen = st[EXT_W_MAILGEN];
            msg = (const char *)(uintptr_t)st[EXT_W_MAILBOX];
            o = line;
            o = put_str(o, "MAIL ");
            o = put_str(o, msg ? msg : "(null)");
            *o = 0;
            rec(line);
            if (msg && eq(msg, "!quit")) { rec("QUIT"); break; }
        }
        api->tk_dly_tsk(5);
    }
    if (jlen) { jlen--; }                                    /* drop the trailing separator */
    if (save_journal(api)) { return -1; }
    return 0x6002;
}
