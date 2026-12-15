/* SPDX-License-Identifier: GPL-3.0-or-later
 * EXT loader prototype for the "menu from card" mechanism (round 2026-12-04, agent M4).
 * Finds *.NKA applications in a card folder, keeps a sorted list and runs the chosen one
 * with an argument string; a resident application receives further strings through a
 * mailbox instead of being restarted.
 *
 * Same rules as tools/nka/loader.c: the image is read-only for the CPU (no .data / .bss,
 * the build refuses them), every state word lives in the RAM block at EXT_STATE and every
 * heap block is freed on all paths. The directory listing 0x102e38ba runs in the file
 * service task, so its callback only copies into a heap staging buffer and returns.
 * No ldrex/strex anywhere (brief rule 6). Not flashed anywhere yet: [U] Unicorn bench only.
 *
 * Backward compatibility (REPORT-RU.md §1): hdr_size 52 loads exactly as loader.c does;
 * hdr_size 96/128 is refused by the flashed S138 loader (-12) and fails CRC in the vdlab
 * RUN loader (honest refusals). Old files never carry the extension, so nothing breaks.
 */
#include <stdint.h>
#include "fw/app_api.h"
#include "fw/exmcu.h"
#include "ext_mail.h"

#ifndef EXT_STATE
#define EXT_STATE 0xd0395ef0u    /* prototype address, next to the S138 block 0xd0395ee0 [Г] */
#endif
#define STATE ((volatile uint32_t *)EXT_STATE)
#define FILE_OK      0x04390080u
#define LIST_END     0x04390084u
#define NONE         0xffffffffu
#define NKA_HDR_SIZE 52u

typedef struct { uint32_t w[12]; } file_ctx_t;       /* +0 path, +4 mode, +8 handle */
typedef struct { char name[16]; uint32_t size; } stage_t;

/* firmware entry points: Thumb = odd, ARM = even (the same table as loader.c) */
#define fw_bzero        ((void (*)(void *, uint32_t))0x10173019u)
#define fw_malloc       ((void *(*)(uint32_t, uint32_t))0x10172349u)
#define fw_free         ((void (*)(void *))0x1017235bu)
#define fw_memcpy       ((void *(*)(void *, const void *, uint32_t))0x10172fb4u)
#define fw_cache_ci     ((void (*)(void *, uint32_t))0x101db081u)
#define fw_cache_clean  ((void (*)(void *, uint32_t))0x101db011u)
#define fw_cre_tsk      ((int32_t (*)(const void *))0x10035fdcu)
#define fw_sta_tsk      ((int32_t (*)(int32_t, int32_t))0x10036444u)
#define fw_del_tsk      ((int32_t (*)(int32_t))0x10036048u)
#define fw_dly_tsk      ((int32_t (*)(int32_t))0x10036094u)
#define fw_exd_tsk      ((void (*)(void))0x1005223cu)
#define fw_path         ((void (*)(void *, const char *))0x102e3643u)
#define fw_open         ((int32_t (*)(void *, uint32_t, uint32_t))0x102e3647u)
#define fw_read_ctx     ((uint32_t (*)(void *, void *, uint32_t, uint32_t *))0x102e37b9u)
#define fw_close        ((int32_t (*)(void *))0x102e36d3u)
#define fw_setting      ((uint32_t (*)(uint32_t, uint32_t, uint32_t, uint32_t))0x10172413u)

static uint32_t setting_get(uint32_t id) { return fw_setting(id, 0, 0, 0); }

static const app_api_t API = {
    .version = NKA_API_VERSION, .size = sizeof(app_api_t),
    .malloc = fw_malloc, .free = fw_free, .memcpy = fw_memcpy,
    .bzero = fw_bzero,
    .cache_clean_inval = fw_cache_ci, .cache_clean = fw_cache_clean, .cache_inval = ((void (*)(void *, uint32_t))0x101db04du),
    .tk_cre_tsk = fw_cre_tsk, .tk_sta_tsk = fw_sta_tsk, .tk_dly_tsk = fw_dly_tsk,
    .tk_ext_tsk = ((void (*)(void))0x100360e4u), .tk_exd_tsk = fw_exd_tsk,
    .file_path = fw_path, .file_open = fw_open,
    .file_read = ((int32_t (*)(int32_t, void *, uint32_t, uint32_t *))0x102924cbu),
    .file_write = ((int32_t (*)(int32_t, const void *, uint32_t, uint32_t *))0x102924fbu),
    .file_close = fw_close,
    .settings_get = setting_get,
    .buttons = (volatile const uint32_t *)EXMCU_KEYS_STATE,
    .disp_lcd = (volatile uint32_t *)0x20144000u,
    .keymap = EXMCU_KEYMAP_Z50, .keymap_count = EXMCU_KEYMAP_Z50_COUNT,
    .log = ((void (*)(const char *))0u),
    .stop_request = (volatile uint32_t *)(EXT_STATE + 4),
    .touch = (volatile const uint32_t *)0xc18171a4u,
};

/* ---------- small string helpers (no libc) ---------- */

static uint32_t len_of(const char *s, uint32_t cap)
{
    uint32_t n = 0;
    while (n < cap && s[n]) { n++; }
    return n;
}

/* Copy printable ASCII up to srccap bytes into a zero-padded field; 1 when non-empty. */
static int copy_field(char *out, uint32_t cap, const uint8_t *src, uint32_t srccap)
{
    uint32_t n = 0;
    while (n + 1 < cap && n < srccap && src[n] >= 32u && src[n] <= 126u) { out[n] = (char)src[n]; n++; }
    for (uint32_t m = n; m < cap; m++) { out[m] = 0; }        /* no heap garbage behind the text */
    return n != 0;
}

static char upper(char c) { return (c >= 'a' && c <= 'z') ? (char)(c - 32) : c; }

static int name_less(const char *a, const char *b)
{
    uint32_t i = 0;
    while (a[i] && a[i] == b[i]) { i++; }
    return (uint8_t)a[i] < (uint8_t)b[i];
}

/* fold + name -> "FOLD\NAME"; 0 when it does not fit */
static uint32_t make_path(char *out, uint32_t cap, const char *fold, const char *name)
{
    uint32_t n = 0, m = 0;
    while (fold[n] && n + 1 < cap) { out[n] = fold[n]; n++; }
    if (fold[n]) { return 0; }
    while (name[m] && n + 1 < cap) { out[n++] = name[m++]; }
    if (name[m]) { return 0; }
    out[n] = 0;
    return n;
}

/* ---------- file reading (as loader.c: heap buffers leave the cache first) ---------- */

static int read_exact(file_ctx_t *f, void *buffer, uint32_t length)
{
    uint32_t got = 0;
    fw_cache_ci(buffer, length);
    return fw_read_ctx(f, buffer, length, &got) == FILE_OK && got == length;
}

static int header_ok(const nka_header_t *h)
{
    return h->magic == NKA_MAGIC && h->api_version <= NKA_API_VERSION
        && (h->hdr_size == EXT_HDR_LEGACY || h->hdr_size == EXT_HDR_NAME || h->hdr_size == EXT_HDR_FULL)
        && h->image_size && h->image_size <= NKA_MAX_IMAGE && h->bss_size <= NKA_MAX_IMAGE
        && (h->entry_off & ~1u) < h->image_size && !(h->reloc_off & 3u) && !(h->image_size & 3u)
        && h->reloc_off <= h->image_size && h->reloc_count <= (h->image_size - h->reloc_off) / 4u;
}

static uint32_t load32(const uint8_t *p)
{
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}

/* ---------- ext_scan: list *.NKA of one folder ---------- */

/* Runs in the file service task (z50.h z50_list): copy what is needed and return. */
static int32_t ext_scan_entry(const uint8_t *e)
{
    stage_t *stage = (stage_t *)(uintptr_t)STATE[EXT_W_STAGE];
    uint32_t count = STATE[EXT_W_SCAN];
    char name[13];
    uint32_t n = 0, size;
    if (e[0x20e] & 0x10u) { return 0; }                       /* a folder, not a file */
    while (n < 12u && e[n]) { name[n] = upper((char)e[n]); n++; }
    name[n] = 0;
    if (n < 5u || name[n - 4] != '.') { return 0; }           /* "X.NKA" needs 5 bytes */
    if (upper(name[n - 3]) != 'N' || upper(name[n - 2]) != 'K' || upper(name[n - 1]) != 'A') { return 0; }
    if (count >= EXT_MAX_APP) { STATE[EXT_W_SKIP] = STATE[EXT_W_SKIP] + 1; return 0; }
    for (uint32_t i = 0; i < 16u; i++) { stage[count].name[i] = i < 13u ? name[i] : 0; }
    size = load32(e + 0x218);
    stage[count].size = size;
    STATE[EXT_W_SCAN] = count + 1;
    return 0;
}

/* struct assignment would pull in memcpy (no libc): copy words, the record is word-aligned */
static void rec_copy(ext_app_t *dst, const ext_app_t *src)
{
    const uint32_t *from = (const uint32_t *)(uintptr_t)src;
    uint32_t *to = (uint32_t *)(uintptr_t)dst;
    for (uint32_t i = 0; i < sizeof(ext_app_t) / 4u; i++) { to[i] = from[i]; }
}

static void sort_list(ext_app_t *list, uint32_t count)
{
    for (uint32_t i = 1; i < count; i++) {
        ext_app_t tmp;
        uint32_t j = i;
        rec_copy(&tmp, list + i);
        while (j && name_less(tmp.name, list[j - 1].name)) { rec_copy(list + j, list + j - 1); j--; }
        rec_copy(list + j, &tmp);
    }
}

/* Read one NKA header (52 bytes, plus the extension when hdr_size > 52) and fill the record.
 * 1 = ok. Every failure closes the file. */
static int scan_one(const char *path, ext_app_t *rec)
{
    file_ctx_t f;
    uint8_t hdr[EXT_HDR_FULL];
    nka_header_t h;
    fw_bzero(&f, sizeof f);
    fw_path(&f, path);
    if ((uint32_t)fw_open(&f, 0, 0) != FILE_OK) { return 0; }
    if (!read_exact(&f, hdr, NKA_HDR_SIZE)) { fw_close(&f); return 0; }
    fw_memcpy(&h, hdr, NKA_HDR_SIZE);
    if (!header_ok(&h)) { fw_close(&f); return 0; }
    if (h.hdr_size > NKA_HDR_SIZE && !read_exact(&f, hdr + NKA_HDR_SIZE, h.hdr_size - NKA_HDR_SIZE)) {
        fw_close(&f);
        return 0;
    }
    rec->flags = 0;
    rec->version = 0;
    fw_bzero(rec->defarg, EXT_ARG_MAX);                       /* deterministic record, no heap garbage */
    if (h.hdr_size >= EXT_HDR_NAME) {
        const uint8_t *x = hdr + NKA_HDR_SIZE;
        uint32_t emagic = load32(x + EXT_O_MAGIC);
        uint32_t esize = (uint32_t)x[EXT_O_SIZE] | (uint32_t)x[EXT_O_SIZE + 1] << 8;
        uint32_t ever = (uint32_t)x[EXT_O_VERSION] | (uint32_t)x[EXT_O_VERSION + 1] << 8;
        if (emagic != EXT_MAGIC || ever != EXT_EXT_VERSION || esize != h.hdr_size - NKA_HDR_SIZE) {
            fw_close(&f);
            return 0;
        }
        rec->flags = load32(x + EXT_O_FLAGS);
        if (rec->flags & ~EXT_FLAG_VALID) { fw_close(&f); return 0; }  /* unknown bits: bad file */
        rec->version = load32(x + EXT_O_VER);
        if (!copy_field(rec->disp, EXT_DISP_MAX, x + EXT_O_DISP, EXT_DISP_MAX - 1u)) {
            copy_field(rec->disp, EXT_DISP_MAX, (const uint8_t *)h.name, sizeof h.name);
        }
        if (h.hdr_size >= EXT_HDR_FULL) {
            copy_field(rec->defarg, EXT_ARG_MAX, x + EXT_O_DEFARG, EXT_ARG_MAX - 1u);
        }
    } else if (!copy_field(rec->disp, EXT_DISP_MAX, (const uint8_t *)h.name, sizeof h.name)) {
        /* legacy file with an empty task name: fall back to the 8.3 stem */
        uint32_t n = 0;
        while (n < 8u && rec->name[n] && rec->name[n] != '.') { rec->disp[n] = rec->name[n]; n++; }
        for (uint32_t m = n; m < EXT_DISP_MAX; m++) { rec->disp[m] = 0; }
    }
    if (rec->flags & EXT_FLAG_HIDDEN) { fw_close(&f); return 0; }      /* not listed at all */
    fw_close(&f);
    return 1;
}

/* Scan one folder for *.NKA and keep the sorted list in the heap. Returns the count or < 0.
 * A missing folder and an empty folder both give 0 (0x102e38ba answers LIST_END for both,
 * proven in QEMU reports/s142/dir-probe.json). Refuses to run while an application is alive:
 * the old list is the running task's path source. */
int32_t ext_scan(const char *folder)
{
    stage_t *stage;
    ext_app_t *list;
    uint32_t found, count = 0, flen;
    char *fold;
    if (STATE[EXT_W_RUN] == EXT_MAGIC) { return -2; }
    if (STATE[EXT_W_LIST]) { fw_free((void *)(uintptr_t)STATE[EXT_W_LIST]); }
    STATE[EXT_W_LIST] = 0;
    STATE[EXT_W_COUNT] = 0;
    STATE[EXT_W_SKIP] = 0;
    if (STATE[EXT_W_FOLDER]) { fw_free((void *)(uintptr_t)STATE[EXT_W_FOLDER]); }
    STATE[EXT_W_FOLDER] = 0;
    if (!folder) { return -1; }
    flen = len_of(folder, 60);
    if (!flen) { return -1; }
    fold = fw_malloc(64, 0);
    if (!fold) { return -1; }
    for (uint32_t i = 0; i < flen; i++) { fold[i] = folder[i]; }
    if (fold[flen - 1] != '\\') { fold[flen++] = '\\'; }
    fold[flen] = 0;
    stage = fw_malloc(sizeof(stage_t) * EXT_MAX_APP, 0);
    if (!stage) { fw_free(fold); return -1; }
    STATE[EXT_W_FOLDER] = (uint32_t)(uintptr_t)fold;
    STATE[EXT_W_STAGE] = (uint32_t)(uintptr_t)stage;
    STATE[EXT_W_SCAN] = 0;
    (void)((uint32_t (*)(const char *, uint32_t, int32_t (*)(const uint8_t *)))0x102e38bbu)(fold, 0x27u, ext_scan_entry);
    found = STATE[EXT_W_SCAN];
    STATE[EXT_W_STAGE] = 0;
    STATE[EXT_W_SCAN] = 0;
    list = fw_malloc(sizeof(ext_app_t) * EXT_MAX_APP, 0);
    if (!list) { fw_free(stage); return -1; }
    for (uint32_t i = 0; i < found; i++) {
        char path[96];
        ext_app_t *rec = list + count;
        if (!make_path(path, sizeof path, fold, stage[i].name)) { STATE[EXT_W_SKIP] = STATE[EXT_W_SKIP] + 1; continue; }
        for (uint32_t k = 0; k < 16u; k++) { rec->name[k] = k < 13u ? stage[i].name[k] : 0; }
        rec->size = stage[i].size;
        rec->disp[0] = 0;
        rec->flags = 0;
        rec->version = 0;
        rec->defarg[0] = 0;
        if (!scan_one(path, rec)) { STATE[EXT_W_SKIP] = STATE[EXT_W_SKIP] + 1; continue; }
        count++;
    }
    fw_free(stage);
    sort_list(list, count);
    STATE[EXT_W_LIST] = (uint32_t)(uintptr_t)list;
    STATE[EXT_W_COUNT] = count;
    return (int32_t)count;
}

/* ---------- menu-facing queries ---------- */

uint32_t ext_count(void) { return STATE[EXT_W_COUNT]; }

const char *ext_name(uint32_t index)
{
    if (!STATE[EXT_W_LIST] || index >= STATE[EXT_W_COUNT]) { return (const char *)0; }
    return ((const ext_app_t *)(uintptr_t)STATE[EXT_W_LIST])[index].disp;
}

uint32_t ext_flags(uint32_t index)
{
    if (!STATE[EXT_W_LIST] || index >= STATE[EXT_W_COUNT]) { return 0; }
    return ((const ext_app_t *)(uintptr_t)STATE[EXT_W_LIST])[index].flags;
}

/* ---------- mailbox ---------- */

/* Deliver a new argument string to a running application. If an unread message is still
 * there, it is replaced: the last menu selection is the state the user wants. */
int32_t ext_send(uint32_t index, const char *args)
{
    uint8_t *mail;
    uint32_t n;
    if (STATE[EXT_W_RUN] != EXT_MAGIC || STATE[EXT_W_INDEX] != index) { return -1; }
    if (!args) { return -2; }
    n = len_of(args, EXT_MAIL_SIZE);
    if (!n || n >= EXT_MAIL_SIZE) { return -3; }              /* 1..63 characters */
    mail = (uint8_t *)(uintptr_t)STATE[EXT_W_MAILBOX];
    if (!mail) { return -4; }
    for (uint32_t i = 0; i < n; i++) { mail[i] = (uint8_t)args[i]; }
    mail[n] = 0;
    fw_cache_clean(mail, EXT_MAIL_SIZE);                      /* the app task reads it */
    STATE[EXT_W_MAILGEN] = STATE[EXT_W_MAILGEN] + 1;
    STATE[EXT_W_MAILFLAG] = 1;
    return 0;
}

/* Ask a running application to exit (same as a second choice of a non-resident row). */
int32_t ext_stop(uint32_t index)
{
    if (STATE[EXT_W_RUN] != EXT_MAGIC || STATE[EXT_W_INDEX] != index) { return -1; }
    STATE[EXT_W_STOP] = 1;
    return 0;
}

/* ---------- running an application ---------- */

/* One NKA1 file, classic or extended header; runs the entry as main(api, 1, arg).
 * Result < 0: loader error (-10 open, -11 header read, -12 header, -13 image, -14 crc, -15 reloc). */
static int32_t nka_run(const char *path, const char *arg)
{
    file_ctx_t f;
    uint8_t hdr[EXT_HDR_FULL];
    nka_header_t h;
    uint8_t *image = 0;
    int32_t result = -10;
    fw_bzero(&f, sizeof f);
    fw_path(&f, path);
    if ((uint32_t)fw_open(&f, 0, 0) != FILE_OK) { return result; }
    if (!read_exact(&f, hdr, NKA_HDR_SIZE)) { fw_close(&f); return -11; }
    fw_memcpy(&h, hdr, NKA_HDR_SIZE);
    result = -12;
    if (header_ok(&h) && (h.hdr_size <= NKA_HDR_SIZE || read_exact(&f, hdr + NKA_HDR_SIZE, h.hdr_size - NKA_HDR_SIZE))) {
        image = fw_malloc(h.image_size + h.bss_size, 0);
        result = -13;
        if (image && read_exact(&f, image, h.image_size)) {
            uint32_t crc = 0, n = h.image_size;
            const uint8_t *p = image;
            while (n--) {                                      /* CRC-16/XMODEM, as nka_crc16 */
                crc ^= (uint32_t)*p++ << 8;
                for (int i = 0; i < 8; i++) { crc = (crc & 0x8000u) ? ((crc << 1) ^ 0x1021u) : (crc << 1); }
            }
            result = (uint16_t)crc == h.crc16 ? 0 : -14;
        }
    }
    fw_close(&f);
    if (!result && image) {
        const uint32_t *reloc = (const uint32_t *)(image + h.reloc_off);
        for (uint32_t i = 0; i < h.reloc_count && !result; i++) {
            if ((reloc[i] & 3u) || reloc[i] > h.image_size - 4u) { result = -15; }
        }
        for (uint32_t i = 0; i < h.reloc_count && !result; i++) {
            *(uint32_t *)(image + reloc[i]) += (uint32_t)image;
        }
        if (!result) {
            fw_bzero(image + h.image_size, h.bss_size);
            fw_cache_ci(image, h.image_size + h.bss_size);
            result = ((nka_entry_t)(image + h.entry_off))(&API, 1u, arg ? arg : "");
        }
    }
    if (image) { fw_free(image); }
    return result;
}

/* The application task body (also called directly by the Unicorn bench). exinf = the index.
 * Frees the mailbox and clears the run flag whatever the application returned. */
int32_t ext_run(int32_t stacd, void *exinf)
{
    char path[96];
    uint32_t index = (uint32_t)(uintptr_t)exinf;
    int32_t result = -1;
    (void)stacd;
    if (STATE[EXT_W_FOLDER] && STATE[EXT_W_LIST] && index < STATE[EXT_W_COUNT]) {
        const ext_app_t *app = (const ext_app_t *)(uintptr_t)STATE[EXT_W_LIST] + index;
        if (make_path(path, sizeof path, (const char *)(uintptr_t)STATE[EXT_W_FOLDER], app->name)) {
            result = nka_run(path, (const char *)(uintptr_t)STATE[EXT_W_MAILBOX]);
        }
    }
    STATE[EXT_W_RESULT] = (uint32_t)result;
    STATE[EXT_W_RUN] = 0;
    if (STATE[EXT_W_MAILBOX]) { fw_free((void *)(uintptr_t)STATE[EXT_W_MAILBOX]); }
    STATE[EXT_W_MAILBOX] = 0;
    STATE[EXT_W_MAILFLAG] = 0;
    STATE[EXT_W_INDEX] = NONE;
    fw_exd_tsk();
    return result;
}

/* Spawn the application of the list in its own task (S27 recipe: attr 0x41, priority 0x26,
 * 16 KiB stack, object name at +0x30). index is passed as exinf. args == 0 spawns with the
 * default argument from the metadata. While an application runs:
 *   - resident and the same index: the args go to the mailbox (ext_send), no restart;
 *   - anything else: stop request only (the S138 rule), the menu asks again after the exit. */
int32_t ext_spawn(uint32_t index, const char *args)
{
    uint32_t ctsk[14];
    uint8_t *mail;
    const ext_app_t *app;
    const char *src;
    char path[96];
    uint32_t n;
    if (!STATE[EXT_W_LIST] || index >= STATE[EXT_W_COUNT]) { return -1; }
    if (STATE[EXT_W_RUN] == EXT_MAGIC) {
        if (STATE[EXT_W_INDEX] == index && (ext_flags(index) & EXT_FLAG_RESIDENT)) {
            return args ? ext_send(index, args) : 0;       /* resident: no args = nothing to do */
        }
        STATE[EXT_W_STOP] = 1;
        return 1;
    }
    app = (const ext_app_t *)(uintptr_t)STATE[EXT_W_LIST] + index;
    if (!make_path(path, sizeof path, (const char *)(uintptr_t)STATE[EXT_W_FOLDER], app->name)) { return -2; }
    mail = fw_malloc(EXT_MAIL_SIZE, 0);
    if (!mail) { return -3; }
    src = args ? args : app->defarg;
    n = len_of(src, EXT_MAIL_SIZE - 1u);
    for (uint32_t i = 0; i < n; i++) { mail[i] = (uint8_t)src[i]; }
    mail[n] = 0;
    fw_cache_clean(mail, EXT_MAIL_SIZE);
    fw_bzero(ctsk, sizeof ctsk);
    ctsk[0] = index;                                           /* exinf: the task gets its index */
    ctsk[1] = 0x41;
    ctsk[2] = (uint32_t)ext_run;
    ctsk[3] = 0x26;
    ctsk[4] = 0x4000;
    ctsk[12] = 0x41545845;                                     /* "EXTA" */
    ctsk[13] = 0x00005050;                                     /* "PP\0\0" -> object name "EXTAPP" */
    STATE[EXT_W_MAILBOX] = (uint32_t)(uintptr_t)mail;
    STATE[EXT_W_MAILFLAG] = 0;
    STATE[EXT_W_MAILGEN] = 0;
    STATE[EXT_W_INDEX] = index;
    STATE[EXT_W_RESULT] = 0;
    STATE[EXT_W_STOP] = 0;
    STATE[EXT_W_RUN] = EXT_MAGIC;
    int32_t id = fw_cre_tsk(ctsk);
    if (id <= 0) { STATE[EXT_W_RUN] = 0; STATE[EXT_W_INDEX] = NONE; fw_free(mail); STATE[EXT_W_MAILBOX] = 0; return id; }
    int32_t started = fw_sta_tsk(id, 0);
    if (started < 0) {
        fw_del_tsk(id);
        STATE[EXT_W_RUN] = 0;
        STATE[EXT_W_INDEX] = NONE;
        fw_free(mail);
        STATE[EXT_W_MAILBOX] = 0;
        return started;
    }
    return 0;
}

/* ---------- exports ---------- */

/* Every exported entry of the loader, one place for the menu engine to take addresses
 * from (the build script reports them in the manifest). Also the -Wl,--gc-sections anchor
 * through ext_menu below: without it the collector drops unreferenced exports.
 * The A:\EXT\MENU.TXT parser rides along (same api-only style), so the menu engine has it. */
typedef struct { char c[24]; char f[16]; char a[32]; uint32_t m, x; } man_row_t;
extern int32_t ext_manifest_rows(const char *buf, uint32_t len, man_row_t *rows, uint32_t max_rows,
                                 uint32_t *parsed, uint32_t *skipped);
extern int32_t ext_manifest_load(const app_api_t *api, const char *path, man_row_t *rows, uint32_t max_rows,
                                 uint32_t *parsed, uint32_t *skipped);
const void *const EXT_EXPORTS[] = {
    (const void *)ext_scan, (const void *)ext_spawn, (const void *)ext_send, (const void *)ext_stop,
    (const void *)ext_run, (const void *)ext_count, (const void *)ext_name, (const void *)ext_flags,
    (const void *)ext_manifest_rows, (const void *)ext_manifest_load,
};

const void *ext_menu(void) { return EXT_EXPORTS; }
