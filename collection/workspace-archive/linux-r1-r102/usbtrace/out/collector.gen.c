/* SPDX-License-Identifier: GPL-3.0-or-later
 * USBTRACE2 collector (SNAKE.NKA): saves the RAM journal of the USBTRACE2 firmware (EG1630XV) to A:\USBTRC2.BIN.
 *
 * Use it AFTER the USB cable was plugged in and pulled out again (the camera closes applications while it
 * is a PC device). It only reads the ring and sets the header's freeze word while the file is written;
 * no hardware register is touched. The camera picture under the message is saved and put back on exit.
 */
#include <stdint.h>
#include "z50_text.h"

#define RING        0xd0387000u
#define RING_BYTES  0x5000u
#define MAGIC       0x32525455u
#define HOOK_SITE   0x10053884u

static void show(const app_api_t *api, const z50_osd_t *s, const char *line1, const char *line2)
{
    uint32_t paper = z50_yuv_pair(0, 0, 60);
    text_line(s, 0, 0, " USBTRACE 2", TEXT_COLUMNS, z50_yuv_pair(255, 255, 255), paper);
    text_line(s, 0, 2, line1, TEXT_COLUMNS, z50_yuv_pair(255, 220, 0), paper);
    text_line(s, 0, 3, line2, TEXT_COLUMNS, z50_yuv_pair(255, 220, 0), paper);
    z50_osd_flush(api, s);
}

int32_t trace_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    (void)argc;
    (void)arg;
    volatile uint32_t *h = (volatile uint32_t *)RING;
    const volatile uint32_t *site = (const volatile uint32_t *)HOOK_SITE;
    const char *line1, *line2 = "";
    int32_t rc;
    if (site[0] != 0xf000f8dfu || site[1] != 0x11e18965u) {
        line1 = "WRONG FIRMWARE: NEED EG1630XV";
        rc = -1;
    } else if (h[0] != MAGIC || h[2] != 99u || h[3] != 48u || h[11] != 3u) {
        line1 = "NO JOURNAL IN RAM";
        line2 = "POWER CYCLE, PLUG USB, RETRY";
        rc = -3;
    } else {
        h[6] = 1u;                                     /* freeze while the file is written */
        __asm__ volatile("dmb sy" ::: "memory");
        api->tk_dly_tsk(100);
        int ok = z50_save(api, "A:\\USBTRC2.BIN", (const void *)RING, RING_BYTES);
        h[6] = 0u;
        line1 = ok ? "SAVED A:USBTRC2.BIN" : "SAVE FAILED - RUN AGAIN";
        line2 = h[7] ? "USB INIT RECORDED" : "NO USB INIT YET (PLUG USB?)";
        rc = ok ? 0x600d : -2;
    }
    z50_osd_save_t keep;
    if (z50_osd(api, &keep.s)) {
        z50_osd_save(api, &keep);
        show(api, &keep.s, line1, line2);
        for (uint32_t i = 0; i < 90u && !*api->stop_request; i++) {   /* about 3 s, MENU leaves early */
            if (z50_keys(api) & Z50_MENU) {
                break;
            }
            api->tk_dly_tsk(33);
        }
        z50_osd_restore(api, &keep);
    }
    return rc;
}
