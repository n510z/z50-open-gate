// SPDX-License-Identifier: GPL-3.0-or-later
// Minimal YA application ABI and file helpers from fw/app_api.h and tools/nka/z50.h.
#pragma once
#include <stdint.h>
typedef struct app_api app_api_t;
struct app_api {
    uint32_t version;                 /* NKA_API_VERSION */
    uint32_t size;                    /* sizeof(app_api_t) */
    /* память / libc */
    void   *(*malloc)(uint32_t size, uint32_t flags);            /* 0x10172348 [U,К S28] */
    void    (*free)(void *p);                                    /* 0x1017235a [К S28] */
    void   *(*memcpy)(void *d, const void *s, uint32_t n);       /* 0x10172fb4 ARM [U] */
    void    (*bzero)(void *d, uint32_t n);                       /* 0x10173018 Thumb [U] */
    void    (*cache_clean_inval)(void *p, uint32_t n);           /* 0x101db080 [U,К S28] */
    void    (*cache_clean)(void *p, uint32_t n);                 /* 0x101db010 [U] */
    void    (*cache_inval)(void *p, uint32_t n);                 /* 0x101db04c [U] */
    /* T-Kernel (svc #6, ARM-обёртки) */
    int32_t (*tk_cre_tsk)(const void *ctsk);                     /* 0x10035fdc [К S27] */
    int32_t (*tk_sta_tsk)(int32_t tskid, int32_t stacd);         /* 0x10036444 [К S27] */
    int32_t (*tk_dly_tsk)(int32_t ms);                           /* 0x10036094 [К S27] */
    void    (*tk_ext_tsk)(void);                                 /* 0x100360e4 [S] */
    void    (*tk_exd_tsk)(void);                                 /* 0x1005223c [К S27] */
    /* файлы (FAT, буква A:) */
    void    (*file_path)(void *ctx, const char *path);           /* 0x102e3642 [К S20] */
    int32_t (*file_open)(void *ctx, uint32_t mode, uint32_t fl); /* 0x102e3646; 0x301 запись [К], 0 чтение [Q S138]; 0x101 в QEMU отказ */
    int32_t (*file_read)(int32_t h, void *b, uint32_t n, uint32_t *got);   /* 0x102924ca опкод 8; через ctx 0x102e37b8 [Q S138] */
    int32_t (*file_write)(int32_t h, const void *b, uint32_t n, uint32_t *put); /* 0x102924fa опкод 9 [К S20] */
    int32_t (*file_close)(void *ctx);                            /* 0x102e36d2 [К S20] */
    /* настройки / режим камеры */
    uint32_t (*settings_get)(uint32_t id);                       /* 0x10172412; 0x158e = 1 в видео [К S69] */
    /* железо, прочитанное загрузчиком */
    volatile const uint32_t *buttons;  /* EXMCU_KEYS_STATE 0xc25565e8 (2 слова) [К E-01] */
    volatile uint32_t       *disp_lcd; /* DISP_LCD 0x20144000 [Q] */
    const void              *keymap;   /* exmcu_keymap_t[]: EXMCU_KEYMAP_Z50 [К E-01] */
    uint32_t                 keymap_count;
    /* служебное */
    void   (*log)(const char *msg);    /* кольцо в RAM, читается FEE0 по USB */
    volatile uint32_t *stop_request;   /* загрузчик ставит 1 → приложение обязано выйти */
    /* тачскрин (fw/touch.h) [К 2026-11-09] */
    volatile const uint32_t *touch;    /* TOUCH_EVENT_COUNTER 0xc18171a4: наложить touch_state_t */
};
typedef struct { uint32_t w[12]; } z50_file_t;   /* +0 path, +4 mode, +8 handle */
#define Z50_FILE_OK 0x04390080u

static int z50_open_read(const app_api_t *api, z50_file_t *f, const char *path)
{
    api->bzero(f, sizeof *f);
    api->file_path(f, path);
    return (uint32_t)api->file_open(f, 0, 0) == Z50_FILE_OK;
}

static int z50_save(const app_api_t *api, const char *path, const void *data, uint32_t length)
{
    z50_file_t f;
    uint32_t put = 0;
    api->bzero(&f, sizeof f);
    api->file_path(&f, path);
    if ((uint32_t)api->file_open(&f, 0x301, 0) != Z50_FILE_OK) { return 0; }
    api->cache_clean((void *)(uintptr_t)data, length);
    api->file_write((int32_t)f.w[2], data, length, &put);
    api->file_close(&f);
    return put == length;
}
