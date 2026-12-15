/* SPDX-License-Identifier: GPL-3.0-or-later
 * Host test of ext_manifest.c: the same C file as the camera build, native gcc, a mock
 * app_api_t (heap = malloc, files = an in-memory table). Exits non-zero on any failure.
 * Build: gcc -std=c11 -Wall -Wextra -Werror -I<fw include> -I. ext_manifest.c this_file -o run
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "fw/app_api.h"

/* the parser under test is compiled from ext_manifest.c into the same binary */
extern int32_t ext_manifest_rows(const char *buf, uint32_t len, void *rows, uint32_t max_rows,
                                 uint32_t *parsed, uint32_t *skipped);
extern int32_t ext_manifest_load(const app_api_t *api, const char *path, void *rows, uint32_t max_rows,
                                 uint32_t *parsed, uint32_t *skipped);

#define MAN_FILE_OK 0x04390080u
#define MAN_OPEN_ERR 0x0439008cu
#define ROWS_MAX 16

typedef struct {
    char label[24];
    char file[16];
    char arg[32];
    uint32_t mode;
    uint32_t action;
} ext_menu_row_t;

static int failures = 0;
#define CHECK(cond, msg) do { if (!(cond)) { printf("FAIL: %s\n", msg); failures++; } } while (0)

/* ---------- mock app_api_t ---------- */

#define MAXFILES 4
static struct { const char *name; const char *data; uint32_t size; uint32_t pos; } FILES[MAXFILES];

static void *mock_malloc(uint32_t size, uint32_t flags) { (void)flags; return malloc(size); }
static void mock_free(void *p) { free(p); }
static void mock_bzero(void *d, uint32_t n) { memset(d, 0, n); }
static void *mock_memcpy(void *d, const void *s, uint32_t n) { return memcpy(d, s, n); }

static int file_of(const char *path)
{
    for (int i = 0; i < MAXFILES; i++) {
        if (FILES[i].name && !strcmp(FILES[i].name, path)) { return i; }
    }
    return -1;
}

static void mock_path(void *ctx, const char *path)
{
    uint32_t *w = (uint32_t *)ctx;
    int f = file_of(path);
    w[0] = (uint32_t)(f + 1);                     /* file index + 1, portable encoding */
    w[1] = (uint32_t)(f == -1 ? 1 : 0);
}

static int32_t mock_open(void *ctx, uint32_t mode, uint32_t fl)
{
    uint32_t *w = (uint32_t *)ctx;
    int f = (int)w[0] - 1;
    (void)fl;
    if (f < 0 || mode != 0 || FILES[f].name == NULL) { return MAN_OPEN_ERR; }
    FILES[f].pos = 0;
    w[2] = (uint32_t)(f + 1);                     /* handle = file index + 1 */
    return MAN_FILE_OK;
}

static int32_t mock_read(int32_t h, void *buf, uint32_t n, uint32_t *got)
{
    int f = (int)h - 1;
    uint32_t left;
    if (f < 0 || f >= MAXFILES || FILES[f].name == NULL) { return MAN_OPEN_ERR; }
    left = FILES[f].size - FILES[f].pos;
    *got = n < left ? n : left;
    memcpy(buf, FILES[f].data + FILES[f].pos, *got);
    FILES[f].pos += *got;
    return MAN_FILE_OK;
}

static int32_t mock_close(void *ctx) { (void)ctx; return MAN_FILE_OK; }

static const app_api_t MOCK = {
    .version = 1, .size = sizeof(app_api_t),
    .malloc = mock_malloc, .free = mock_free, .memcpy = mock_memcpy, .bzero = mock_bzero,
    .file_path = mock_path, .file_open = mock_open, .file_read = mock_read, .file_close = mock_close,
};

/* ---------- test data ---------- */

/* 3 valid rows (one LF ending, one empty argument), 7 skipped lines */
static const char SAMPLE[] =
    "# comment\r\n"
    "\r\n"
    "Alpha | VIDEO | RUN | AA.NKA | one\r\n"
    "  Beta  | photo | send |  bb.nka | TWO \r\n"
    "Gamma | VIEW | STOP | CC.NKA |\n"
    "Delta | NIGHT | RUN | X.NKA |\r\n"
    "Epsilon | ANY | FLY | X.NKA |\r\n"
    "Zeta | ANY | RUN | ab#1.NKA |\r\n"
    "Eta with a very very long label exceeding limits | ANY | RUN | X.NKA |\r\n"
    "Theta | ANY | RUN | X.NKA | 0123456789012345678901234567890123456\r\n"
    "Kappa | ANY | RUN | X.NKA | a | b\r\n"
    "just text\r\n";

static const char MONSTER[] =
    "a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a"
    "a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a"
    "a a a a a a a a a a a a a a a a a a a a a a | ANY | RUN | X.NKA |\n"
    "Real | ANY | RUN | DD.NKA | ok\n";

static void check_row(const ext_menu_row_t *r, const char *label, const char *file, const char *arg,
                      uint32_t mode, uint32_t action, const char *who)
{
    CHECK(!strcmp(r->label, label), who);
    CHECK(!strcmp(r->file, file), who);
    CHECK(!strcmp(r->arg, arg), who);
    CHECK(r->mode == mode, who);
    CHECK(r->action == action, who);
}

static void test_sample(void)
{
    ext_menu_row_t rows[ROWS_MAX];
    uint32_t parsed = 99, skipped = 99;
    memset(rows, 0xAA, sizeof rows);
    CHECK(ext_manifest_rows(SAMPLE, (uint32_t)strlen(SAMPLE), rows, ROWS_MAX, &parsed, &skipped) == 0, "sample rc");
    CHECK(parsed == 3, "sample parsed");
    CHECK(skipped == 7, "sample skipped");
    if (parsed == 3) {
        check_row(&rows[0], "Alpha", "AA.NKA", "one", 2, 0, "row0");
        check_row(&rows[1], "Beta", "BB.NKA", "TWO", 1, 1, "row1");
        check_row(&rows[2], "Gamma", "CC.NKA", "", 3, 2, "row2");
    }
}

static void test_monster_line(void)
{
    ext_menu_row_t rows[ROWS_MAX];
    uint32_t parsed = 0, skipped = 0;
    CHECK(ext_manifest_rows(MONSTER, (uint32_t)strlen(MONSTER), rows, ROWS_MAX, &parsed, &skipped) == 0, "monster rc");
    CHECK(parsed == 1, "monster parsed");
    CHECK(skipped == 1, "monster skipped");
    if (parsed == 1) { check_row(&rows[0], "Real", "DD.NKA", "ok", 0, 0, "monster row"); }
}

static void test_overflow(void)
{
    ext_menu_row_t rows[2];
    uint32_t parsed = 0, skipped = 0;
    CHECK(ext_manifest_rows(SAMPLE, (uint32_t)strlen(SAMPLE), rows, 2, &parsed, &skipped) == 0, "overflow rc");
    CHECK(parsed == 2, "overflow parsed");
    CHECK(skipped == 8, "overflow skipped");          /* 7 bad + Alpha..Gamma rows 3rd one dropped */
}

static void test_bad_args(void)
{
    ext_menu_row_t rows[ROWS_MAX];
    uint32_t parsed = 0, skipped = 0;
    CHECK(ext_manifest_rows(0, 10, rows, ROWS_MAX, &parsed, &skipped) == -1, "null buffer");
    CHECK(ext_manifest_rows(SAMPLE, 10, 0, ROWS_MAX, &parsed, &skipped) == -1, "null rows");
    CHECK(ext_manifest_rows(SAMPLE, 10, rows, 0, &parsed, &skipped) == -1, "zero max");
}

static void test_load(void)
{
    ext_menu_row_t rows[ROWS_MAX];
    uint32_t parsed = 0, skipped = 0;
    FILES[0].name = "A:\\EXT\\MENU.TXT";
    FILES[0].data = SAMPLE;
    FILES[0].size = (uint32_t)strlen(SAMPLE);
    FILES[1].name = 0;
    CHECK(ext_manifest_load(&MOCK, "A:\\EXT\\MENU.TXT", rows, ROWS_MAX, &parsed, &skipped) == 0, "load rc");
    CHECK(parsed == 3, "load parsed");
    CHECK(skipped == 7, "load skipped");
    CHECK(ext_manifest_load(&MOCK, "A:\\EXT\\NOPE.TXT", rows, ROWS_MAX, &parsed, &skipped) == -3, "load missing");
    CHECK(ext_manifest_load(0, "A:\\EXT\\MENU.TXT", rows, ROWS_MAX, &parsed, &skipped) == -1, "load no api");
    FILES[0].name = 0;
}

int main(void)
{
    test_sample();
    test_monster_line();
    test_overflow();
    test_bad_args();
    test_load();
    printf(failures ? "HOST TEST: %d FAILURES\n" : "HOST TEST: all checks passed\n", failures);
    return failures ? 1 : 0;
}
