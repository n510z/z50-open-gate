/* SPDX-License-Identifier: GPL-3.0-or-later
 * USBTRACE4 collector (SNAKE.NKA): saves the RAM journal of the USBTRACE4 firmware (EG1630XX) to the first free
 * name A:\USBTR4A.BIN .. A:\USBTR4Z.BIN, so a second run does not overwrite the first.
 *
 * Can run any time (before and after plugging USB); the camera closes applications while it is a PC device.
 * It only reads the ring and sets the header's freeze word while the file is written; no hardware register is
 * touched. The camera picture under the message is saved and put back on exit.
 */
#include <stdint.h>
#include "z50_text.h"

#define RING        0xd0387000u
#define RING_BYTES  0x5000u
#define MAGIC       0x34525455u
#define HOOK_SITE   0x10053884u

static void show(const app_api_t *api, const z50_osd_t *s, const char *line1, const char *line2, const char *line3)
{
    uint32_t paper = z50_yuv_pair(0, 0, 60);
    text_line(s, 0, 0, " USBTRACE 4", TEXT_COLUMNS, z50_yuv_pair(255, 255, 255), paper);
    text_line(s, 0, 2, line1, TEXT_COLUMNS, z50_yuv_pair(255, 220, 0), paper);
    text_line(s, 0, 3, line2, TEXT_COLUMNS, z50_yuv_pair(255, 220, 0), paper);
    text_line(s, 0, 4, line3, TEXT_COLUMNS, z50_yuv_pair(255, 220, 0), paper);
    z50_osd_flush(api, s);
}

/* the first name that does not open for reading; Z when all exist */
static void free_name(const app_api_t *api, char *path)
{
    for (char c = 'A'; c <= 'Z'; c++) {
        path[9] = c;
        z50_file_t f;
        if (!z50_open_read(api, &f, path)) {
            return;
        }
        api->file_close(&f);
    }
}

static void two_digits(char *at, uint32_t n)
{
    n = n > 99u ? 99u : n;
    at[0] = (char)('0' + n / 10u);
    at[1] = (char)('0' + n % 10u);
}

int32_t trace_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    (void)argc;
    (void)arg;
    volatile uint32_t *h = (volatile uint32_t *)RING;
    const volatile uint32_t *site = (const volatile uint32_t *)HOOK_SITE;
    char path[] = "A:\\USBTR4A.BIN";
    char saved[] = "SAVED A:USBTR4A.BIN";
    char bmu[] = "BMU CHANGES 00 ALIVE NO ";
    const char *line1, *line2 = "", *line3 = "";
    int32_t rc;
    if (site[0] != 0xf000f8dfu || site[1] != 0x11e18d25u) {
        line1 = "WRONG FIRMWARE: NEED EG1630XX";
        rc = -1;
    } else if (h[0] != MAGIC || h[2] != 28u || h[3] != 48u || h[11] != 5u || h[41] != 32u ||
               h[36] != 40u) {
        line1 = "NO JOURNAL IN RAM";
        line2 = "POWER CYCLE, PLUG USB, RETRY";
        rc = -3;
    } else {
        free_name(api, path);
        saved[14] = path[9];
        two_digits(bmu + 12, h[63]);
        if (h[61]) {
            bmu[21] = 'Y';
            bmu[22] = 'E';
            bmu[23] = 'S';
        }
        h[6] = 1u;                                     /* freeze while the file is written */
        __asm__ volatile("dmb sy" ::: "memory");
        api->tk_dly_tsk(100);
        int ok = z50_save(api, path, (const void *)RING, RING_BYTES);
        h[6] = 0u;
        line1 = ok ? saved : "SAVE FAILED - RUN AGAIN";
        line2 = h[7] ? "USB INIT RECORDED" : "NO USB INIT YET";
        line3 = bmu;
        rc = ok ? 0x600d : -2;
    }
    z50_osd_save_t keep;
    if (z50_osd(api, &keep.s)) {
        z50_osd_save(api, &keep);
        show(api, &keep.s, line1, line2, line3);
        for (uint32_t i = 0; i < 120u && !*api->stop_request; i++) {  /* about 4 s, MENU leaves early */
            if (z50_keys(api) & Z50_MENU) {
                break;
            }
            api->tk_dly_tsk(33);
        }
        z50_osd_restore(api, &keep);
    }
    return rc;
}
