/* SPDX-License-Identifier: GPL-3.0-or-later
 * Parser of the menu descriptor A:\EXT\MENU.TXT (ext-loader prototype, round 2026-12-04, M4).
 *
 * Format: ASCII text, CRLF or LF line endings, one row per line:
 *     label | mode | action | file | argument
 *   label   1..23 printable ASCII characters (drawn by our 5x7 font, z50_text.h)
 *   mode    ANY | PHOTO | VIDEO | VIEW (case-insensitive)
 *   action  RUN (spawn) | SEND (mailbox to the running one) | STOP (ext_stop)
 *   file    8.3 name ending in .NKA, case-insensitive, stored upper case
 *   arg     0..31 printable ASCII characters, may be empty
 * Lines with ';' or '#' first, empty lines and anything that does not validate are skipped
 * and counted, so a hand-edited file cannot crash the parser. Encoding is ASCII-only on
 * purpose: the card uses 8.3 short names (ASCII), our font is ASCII 32..95, and the one
 * label the camera has already shown ("Apps: SNAKE.NKA") was ASCII [К].
 *
 * No libc: the loader helper uses only services of app_api_t, so the same file compiles
 * for ARM and for the host test (test_ext_manifest_host.c, native gcc) with a mock table.
 */
#include <stdint.h>
#include "fw/app_api.h"

#define MAN_FILE_OK 0x04390080u
#define MAN_FILE_MAX 4096u
#define MAN_LINE_MAX 160u
#define MAN_LABEL_MAX 24u    /* stored 23 characters + NUL */
#define MAN_FILE_FIELD 16u   /* stored 15 characters + NUL (8.3 needs at most 12) */
#define MAN_ARG_MAX 32u      /* stored 31 characters + NUL */

#define MAN_MODE_ANY   0u
#define MAN_MODE_PHOTO 1u
#define MAN_MODE_VIDEO 2u
#define MAN_MODE_VIEW  3u

#define MAN_ACTION_RUN  0u
#define MAN_ACTION_SEND 1u
#define MAN_ACTION_STOP 2u

typedef struct {
    char label[MAN_LABEL_MAX];
    char file[MAN_FILE_FIELD];
    char arg[MAN_ARG_MAX];
    uint32_t mode;
    uint32_t action;
} ext_menu_row_t;

/* ---- pure string part, no api ---- */

static int is_space(char c) { return c == ' ' || c == '\t'; }
static int is_print(char c) { return (uint8_t)c >= 32u && (uint8_t)c <= 126u; }
static char upper(char c) { return (c >= 'a' && c <= 'z') ? (char)(c - 32) : c; }

static uint32_t span(const char *s, uint32_t len, int (*pred)(char))
{
    uint32_t n = 0;
    while (n < len && pred(s[n])) { n++; }
    return n;
}

/* word equality, case-insensitive */
static int word_eq(const char *s, uint32_t len, const char *w)
{
    uint32_t i = 0;
    while (i < len && w[i]) {
        if (upper(s[i]) != upper(w[i])) { return 0; }
        i++;
    }
    return i == len && !w[i];
}

/* copy exactly len printable bytes into a NUL-padded field; 0 on any bad byte or overflow */
static int field_copy(char *out, uint32_t cap, const char *src, uint32_t len)
{
    if (!len || len >= cap) { return 0; }
    for (uint32_t i = 0; i < len; i++) {
        if (!is_print(src[i])) { return 0; }
        out[i] = src[i];
    }
    out[len] = 0;
    return 1;
}

/* 8.3 NKA file name: 1..8 name characters, '.', 'NKA'; stored upper case */
static int file_copy(char *out, uint32_t cap, const char *src, uint32_t len)
{
    uint32_t stem = 0;
    static const char alphabet[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_~^";
    if (len < 5u || len > 12u || len >= cap) { return 0; }
    while (stem < len && src[stem] != '.') {
        char u = upper(src[stem]), ok = 0;
        for (uint32_t i = 0; alphabet[i]; i++) {
            if (alphabet[i] == u) { ok = 1; break; }
        }
        if (!ok) { return 0; }
        stem++;
    }
    if (!stem || stem > 8u || stem + 4u != len) { return 0; }
    if (upper(src[stem + 1]) != 'N' || upper(src[stem + 2]) != 'K' || upper(src[stem + 3]) != 'A') { return 0; }
    for (uint32_t i = 0; i < len; i++) { out[i] = upper(src[i]); }
    out[len] = 0;
    return 1;
}

static uint32_t mode_of(const char *s, uint32_t len, int *ok)
{
    *ok = 1;
    if (word_eq(s, len, "ANY")) { return MAN_MODE_ANY; }
    if (word_eq(s, len, "PHOTO")) { return MAN_MODE_PHOTO; }
    if (word_eq(s, len, "VIDEO")) { return MAN_MODE_VIDEO; }
    if (word_eq(s, len, "VIEW")) { return MAN_MODE_VIEW; }
    *ok = 0;
    return MAN_MODE_ANY;
}

static uint32_t action_of(const char *s, uint32_t len, int *ok)
{
    *ok = 1;
    if (word_eq(s, len, "RUN")) { return MAN_ACTION_RUN; }
    if (word_eq(s, len, "SEND")) { return MAN_ACTION_SEND; }
    if (word_eq(s, len, "STOP")) { return MAN_ACTION_STOP; }
    *ok = 0;
    return MAN_ACTION_RUN;
}

/* Parse one line into row; 1 = accepted. fields: label|mode|action|file|argument */
static int parse_line(const char *line, uint32_t len, ext_menu_row_t *row)
{
    uint32_t at[8], n = 0, start = 0, field;
    int ok;
    for (uint32_t i = 0; i <= len; i++) {
        if (i == len || line[i] == '|') {
            if (n == 8) { return 0; }
            at[n++] = i;                                     /* field end positions */
            if (i == len) { break; }
        }
    }
    if (n != 5) { return 0; }                                /* exactly 4 separators */
    for (field = 0; field < 5; field++) {
        while (start < at[field] && is_space(line[start])) { start++; }
        uint32_t end = at[field];
        while (end > start && is_space(line[end - 1])) { end--; }
        uint32_t flen = end - start;
        const char *f = line + start;
        switch (field) {
        case 0: if (!field_copy(row->label, MAN_LABEL_MAX, f, flen)) { return 0; } break;
        case 1: row->mode = mode_of(f, flen, &ok); if (!ok) { return 0; } break;
        case 2: row->action = action_of(f, flen, &ok); if (!ok) { return 0; } break;
        case 3: if (!file_copy(row->file, MAN_FILE_FIELD, f, flen)) { return 0; } break;
        default:
            if (flen) {
                if (!field_copy(row->arg, MAN_ARG_MAX, f, flen)) { return 0; }
            } else {
                row->arg[0] = 0;                             /* the argument may be empty */
            }
            break;
        }
        start = at[field] + 1;
    }
    return 1;
}

/* Parse a whole buffer. Returns 0; parsed and skipped count the lines when the pointers are set. */
int32_t ext_manifest_rows(const char *buf, uint32_t len, ext_menu_row_t *rows, uint32_t max_rows,
                          uint32_t *parsed, uint32_t *skipped)
{
    uint32_t pos = 0, good = 0, bad = 0;
    if (!buf || !rows || !max_rows) { return -1; }
    if (parsed) { *parsed = 0; }
    if (skipped) { *skipped = 0; }
    while (pos < len) {
        uint32_t end = pos;
        while (end < len && buf[end] != '\n' && buf[end] != '\r') { end++; }
        uint32_t line_len = end - pos;
        if (line_len > MAN_LINE_MAX) { bad++; }              /* keep scanning after a monster line */
        else {
            uint32_t first = span(buf + pos, line_len, is_space);
            if (first == line_len || buf[pos + first] == ';' || buf[pos + first] == '#') {
                /* comment or empty line: neither parsed nor skipped */
            } else if (good < max_rows && parse_line(buf + pos, line_len, rows + good)) { good++; }
            else { bad++; }
        }
        while (end < len && (buf[end] == '\n' || buf[end] == '\r')) { end++; }
        pos = end;
    }
    if (parsed) { *parsed = good; }
    if (skipped) { *skipped = bad; }
    return 0;
}

/* Read the file with app_api_t services (handle-based read, op 0x102924ca) and parse it.
 * -3 open failed, -4 read failed, -5 no memory, -1/-2 bad arguments. */
int32_t ext_manifest_load(const app_api_t *api, const char *path, ext_menu_row_t *rows, uint32_t max_rows,
                          uint32_t *parsed, uint32_t *skipped)
{
    uint32_t ctx[12], handle, len = 0, result = 0;
    char *buf;
    if (!api || !path || !rows || !max_rows) { return -1; }
    if (parsed) { *parsed = 0; }
    if (skipped) { *skipped = 0; }
    buf = api->malloc(MAN_FILE_MAX, 0);
    if (!buf) { return -5; }
    api->bzero(ctx, sizeof ctx);
    api->file_path(ctx, path);
    if ((uint32_t)api->file_open(ctx, 0, 0) != MAN_FILE_OK) { api->free(buf); return -3; }
    handle = ctx[2];
    while (len < MAN_FILE_MAX) {
        uint32_t got = 0;
        if ((uint32_t)api->file_read((int32_t)handle, buf + len, MAN_FILE_MAX - len, &got) != MAN_FILE_OK) {
            result = -4;
            break;
        }
        if (!got) { break; }
        len += got;
    }
    api->file_close(ctx);
    if (result) { api->free(buf); return result; }
    result = ext_manifest_rows(buf, len, rows, max_rows, parsed, skipped);
    api->free(buf);                                          /* parse first, free then */
    return result;
}
