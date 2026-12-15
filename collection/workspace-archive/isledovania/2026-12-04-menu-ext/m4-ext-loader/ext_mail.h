/* SPDX-License-Identifier: GPL-3.0-or-later
 * Shared constants of the ext-loader prototype (round "menu from card" 2026-12-04, agent M4).
 *
 * Two contracts live here:
 *   1. NKA1 header extension ("EXT1" block at offset 52, hdr_size 96 or 128) written by
 *      build_ext.py and parsed by ext_loader.c. The classic 52-byte header stays valid:
 *      the flashed S138 loader refuses hdr_size != 52 (honest refusal), the vdlab RUN loader
 *      fails the CRC check, so no old loader silently misreads a new file.
 *   2. The loader state block (16 RAM words). An application finds it through
 *      api->stop_request, which the loader aims at word 1, so the app reads the mailbox
 *      without any hardcoded address:  st = api->stop_request - 1.
 *
 * Python side (build_ext.py) repeats the numeric values; keep them in sync.
 */
#ifndef EXT_MAIL_H
#define EXT_MAIL_H
#include <stdint.h>

#define EXT_MAGIC          0x31545845u   /* 'EXT1', little-endian */

/* ---- state word indices (base = EXT_STATE, a build-time define of the loader) ---- */
#define EXT_W_RUN          0u  /* EXT_MAGIC while an application task is alive */
#define EXT_W_STOP         1u  /* stop request; api->stop_request points here */
#define EXT_W_RESULT       2u  /* exit code of the last application */
#define EXT_W_LOG          3u  /* spare */
#define EXT_W_INDEX        4u  /* running application index, 0xffffffff = none */
#define EXT_W_MAILFLAG     5u  /* 1 = the mailbox holds an unread argument string */
#define EXT_W_MAILBOX      6u  /* mailbox pointer (heap, 64 bytes) */
#define EXT_W_MAILGEN      7u  /* increments on every ext_send; the app polls it */
#define EXT_W_LIST         8u  /* scan result: heap array of ext_app_t */
#define EXT_W_COUNT        9u  /* number of records in the list */
#define EXT_W_STAGE       10u  /* scan scratch: staging buffer (file service task) */
#define EXT_W_SCAN        11u  /* scan scratch: staged entry count */
#define EXT_W_SKIP        12u  /* entries skipped by the last scan */
#define EXT_W_FOLDER      13u  /* heap copy of the scanned folder, trailing backslash */

#define EXT_MAX_APP        32u  /* list capacity (records) */
#define EXT_MAIL_SIZE      64u  /* mailbox buffer: up to 63 characters + NUL */
#define EXT_DISP_MAX       28u  /* display name capacity: up to 27 characters + NUL */
#define EXT_ARG_MAX        32u  /* default argument capacity: up to 31 characters + NUL */

/* ---- nka_header_t extension, present when hdr_size > 52 ---- */
#define EXT_HDR_LEGACY     52u  /* classic header, no metadata */
#define EXT_HDR_NAME       96u  /* 52 + ext block with flags/version/disp */
#define EXT_HDR_FULL      128u  /* 96 + default argument; what build_ext.py writes */
#define EXT_EXT_VERSION     1u
#define EXT_FLAG_VALID  0x37u   /* RESIDENT|BACKGROUND|HIDDEN|MODE_MASK; unknown bits = bad file */

/* flags (ext block offset +8) */
#define EXT_FLAG_RESIDENT   0x01u  /* stays running; second spawn of the same index = ext_send */
#define EXT_FLAG_BACKGROUND 0x02u  /* may keep running when the menu closes (menu-side hint) */
#define EXT_FLAG_HIDDEN     0x04u  /* not listed by ext_scan (launchable only by name) */
#define EXT_MODE_MASK       0x30u  /* camera mode the row belongs to (menu-side hint) */
#define EXT_MODE_ANY        0x00u
#define EXT_MODE_PHOTO      0x10u
#define EXT_MODE_VIDEO      0x20u
#define EXT_MODE_VIEW       0x30u

/* ext block field offsets from the start of the block (file offset = 52 + this) */
#define EXT_O_MAGIC   0u   /* u32 'EXT1' */
#define EXT_O_SIZE    4u   /* u16 block size in bytes = hdr_size - 52 */
#define EXT_O_VERSION 6u   /* u16 block version = 1 */
#define EXT_O_FLAGS   8u   /* u32 EXT_FLAG_* / EXT_MODE_* */
#define EXT_O_VER     12u  /* u32 application version, free format */
#define EXT_O_DISP    16u  /* char[28] display name, printable ASCII, NUL-padded */
#define EXT_O_DEFARG  44u  /* char[32] default argument, printable ASCII, NUL-terminated */

/* one record of the scan result (fixed layout, no pointers inside) */
typedef struct {
    char     name[16];            /* 8.3 file name, upper case, NUL-padded */
    uint32_t size;                /* file size in bytes, from the directory entry */
    char     disp[EXT_DISP_MAX];  /* display name, printable ASCII, NUL-padded */
    uint32_t flags;               /* EXT_FLAG_* / EXT_MODE_*; 0 for legacy files */
    uint32_t version;             /* from the ext block; 0 for legacy files */
    char     defarg[EXT_ARG_MAX]; /* default argument; "" for legacy files */
} ext_app_t;

#endif /* EXT_MAIL_H */
