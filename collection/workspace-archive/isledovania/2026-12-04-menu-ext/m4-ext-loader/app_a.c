/* SPDX-License-Identifier: GPL-3.0-or-later
 * Stub application A for the ext-loader bench (non-resident, "A demo stub").
 * Writes a journal line with the received argc/arg to A:\AA_LOG.TXT and returns.
 * An argument starting with '!' means "!loop": the app waits for the stop request to
 * demonstrate the ext_spawn stop path (journal is written before and after the wait).
 */
#include <stdint.h>
#include "fw/app_api.h"

static char *put_str(char *o, const char *s) { while (*s) { *o++ = *s++; } return o; }

static char *put_num(char *o, uint32_t v)
{
    char t[12];
    uint32_t n = 0;
    do { t[n++] = (char)('0' + v % 10u); v /= 10u; } while (v);
    while (n) { *o++ = t[--n]; }
    return o;
}

static int save_journal(const app_api_t *api, const char *text)
{
    uint32_t ctx[12], put = 0, n = 0;
    while (text[n]) { n++; }
    api->bzero(ctx, sizeof ctx);
    api->file_path(ctx, "A:\\AA_LOG.TXT");
    if ((uint32_t)api->file_open(ctx, 0x301, 0) != 0x04390080u) { return -1; }
    api->cache_clean((void *)(uintptr_t)text, n);
    api->file_write((int32_t)ctx[2], text, n, &put);
    api->file_close(ctx);
    return put == n ? 0 : -2;
}

int32_t app_a_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    char line[128], *o = line;
    o = put_str(o, "A argc=");
    o = put_num(o, argc);
    o = put_str(o, " arg=");
    o = put_str(o, arg ? arg : "(null)");
    if (arg && arg[0] == '!') {                                 /* "!loop": wait for stop_request */
        o = put_str(o, " loop");
        *o = 0;
        if (save_journal(api, line)) { return -1; }
        while (!*api->stop_request) { api->tk_dly_tsk(5); }
        if (save_journal(api, "A loop stopped by stop_request")) { return -2; }
        return -5;
    }
    *o = 0;
    if (save_journal(api, line)) { return -1; }
    return 0x6001;
}
