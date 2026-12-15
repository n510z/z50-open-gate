#include "wifi_sample.h"
#include "z50_text.h"
#include "exclusive.h"

#define WINDOW_MS 60000u
#define MAX_ROWS 1201u
#define SDIO_GATE (1u<<6)

/* These SYSCTL registers are accessible even when the SDIO clock is off.
 * The previous stock register snapshot covered this page on this camera. */
static const uint8_t sys_offsets[] = {0x1c, 0x20, 0x28, 0x2c, 0x3c, 0x58, 0x5c};
/* Always-accessible clock/pin selectors, ARM926 requested clock and limit
 * (C100CEF2), and the stock WDC request retained after MCU completion. */
static const uint32_t setup_addresses[] = {
    0x0428100c, 0x04280080, 0x04280084, 0x04280088, 0x0428008c,
    0xc123c710, 0xc123c6b8, 0xc2556624, 0xc2556628, 0xc255662c
};

/* Read-only configuration and last command. Never sample the data FIFO. */
static const uint16_t host_offsets[] = {
    0x024, 0x028, 0x02c, 0x03c, 0x040, 0x044, 0x100, 0x108, 0x114,
    0x124, 0x200, 0x210, 0x220, 0x230, 0x00c
};

struct trace_row {
    struct sample radio;
    uint32_t sys[sizeof(sys_offsets)];
    uint32_t setup[sizeof(setup_addresses)/sizeof(setup_addresses[0])];
    uint32_t host_valid, host[sizeof(host_offsets)/sizeof(host_offsets[0])];
};

struct trace {
    uint32_t magic, version, count, done;
    struct trace_row row[MAX_ROWS];
};

static int host_active(void)
{
    return BYTE_AT(0xc1242d24) && (REG32(0x04282028) & 8u) &&
           !(REG32(0x0428103c) & SDIO_GATE);
}

/* Return the screen before polling. The loader keeps this application's
 * task and its code alive until the entry point returns. */
static void notice(const app_api_t *api, const char *title, const char *detail)
{
    z50_osd_save_t saved = {0};
    if (!z50_osd(api,&saved.s) || saved.s.w!=720 || saved.s.h!=480) return;
    int32_t tasks[UI_TASK_COUNT];
    ui_suspend(tasks);
    z50_osd_save(api,&saved);
    if (saved.copy) {
        uint32_t bg=z50_yuv_pair(16,26,38), ink=z50_yuv_pair(240,244,248);
        for (unsigned y=0;y<saved.s.h;y++) {
            uint32_t *row=(uint32_t *)(saved.s.color+y*saved.s.color_stride);
            uint8_t *alpha=saved.s.alpha+y*saved.s.alpha_stride;
            for(unsigned x=0;x<saved.s.w;x+=2){row[x/2]=bg;alpha[x]=alpha[x+1]=255;}
        }
        text_line(&saved.s,1,1,"WI-FI TRACE",28,ink,bg);
        text_line(&saved.s,1,5,title,28,ink,bg);
        text_line(&saved.s,1,7,detail,28,ink,bg);
        z50_osd_flush(api,&saved.s);
        api->tk_dly_tsk(1800);
        z50_osd_restore(api,&saved);
    }
    ui_resume(tasks);
}

int32_t wifi_trace_main(const app_api_t *api,uint32_t argc,const char *arg)
{
    (void)argc; (void)arg;
    if (!api || api->version<NKA_API_VERSION) return -1;
    char path[]="A:\\WT00.BIN";
    int status=report_path(api,path);
    if (status<0) {
        notice(api,"TRACE DID NOT START",status==-1?"C2.60 CHECK FAILED":"LOG SLOTS FULL");
        return status;
    }
    struct trace *t=api->malloc(sizeof(*t),0);
    if (!t) {notice(api,"TRACE DID NOT START","OUT OF MEMORY"); return -3;}
    t->magic=0x31544657; t->version=5; t->count=0; t->done=0;
    if (!z50_save(api,path,t,16)) {
        api->free(t); notice(api,"TRACE DID NOT START","SD WRITE FAILED"); return -3;
    }
    notice(api,"WI-FI START TEST","TURN WI-FI ON AND LEAVE ON");
    uint32_t start=z50_ms();
    unsigned captured=0;
    int saw_off=0;
    do {
        if (REG32(0x0428103c) & SDIO_GATE) saw_off=1;
        /* Keep the initial baseline. Spend the row budget on startup,
         * not on the seconds spent navigating the camera menu. */
        if (t->count==1 && !(saw_off && host_active())) {
            if (*api->stop_request || z50_ms()-start>=WINDOW_MS) break;
            api->tk_dly_tsk(2);
            continue;
        }
        struct trace_row *row=&t->row[t->count++];
        take_sample(&row->radio);
        for (unsigned i=0; i<sizeof(sys_offsets); i++)
            row->sys[i]=REG32(0x04281000u + sys_offsets[i]);
        for (unsigned i=0; i<sizeof(row->setup)/sizeof(row->setup[0]); i++)
            row->setup[i]=REG32(setup_addresses[i]);
        row->host_valid=0;
        for (unsigned i=0; i<sizeof(host_offsets)/sizeof(host_offsets[0]); i++)
            row->host[i]=0;
        if (saw_off && host_active() && (REG32(0x2a200200) & 1u)) {
            unsigned i=0;
            for (; i<sizeof(host_offsets)/sizeof(host_offsets[0]); i++) {
                if (!host_active()) break;
                row->host[i]=REG32(0x2a200000u+host_offsets[i]);
            }
            if (i==sizeof(host_offsets)/sizeof(host_offsets[0])) {
                row->host_valid=1;
                captured++;
            }
        }
        if (*api->stop_request || z50_ms()-start>=WINDOW_MS || t->count==MAX_ROWS) break;
        api->tk_dly_tsk(2);
    } while (1);
    t->done=*api->stop_request?2:1;
    int ok=z50_save(api,path,t,16+t->count*sizeof(t->row[0]));
    api->free(t);
    if (!ok) {notice(api,"SD WRITE FAILED",path); return -3;}
    notice(api,captured?"START TRACE SAVED":"NO WI-FI START SEEN",path);
    return 0;
}
