/* Input trace for the C2.60 Nikon Z50 application menu. */
#include "z50_text.h"
#include "fw/touch.h"

/* SPI0 and SPI1 configuration, excluding data ports and IRQ acknowledge. */
static const uint32_t settings[] = {
    0x2c0a0008, 0x2c0a000c, 0x2c0a0010, 0x2c0a0018, 0x2c0a001c, 0x2c0a0020,
    0x2c0a0034, 0x2c0a0038, 0x2c0a003c, 0x2c0a004c,
    0x2c0a0108, 0x2c0a010c, 0x2c0a0110, 0x2c0a0118, 0x2c0a011c, 0x2c0a0120,
    0x2c0a0134, 0x2c0a0138, 0x2c0a013c, 0x2c0a014c
};
static const char *const prompts[] = {
    "WAIT - DO NOT PRESS", "HOLD RIGHT THEN RELEASE", "HOLD OK THEN RELEASE",
    "TOUCH AND SLIDE ON SCREEN", "RELEASE AND WAIT"
};
enum { phases = 5, samples = 200, config_count = sizeof settings / sizeof *settings };
struct sample {
    uint32_t ms, keys, touch_event, down, xy, gpio5, gpio6, spi0_status, spi1_status;
};
struct trace {
    uint32_t magic, version, completed, count;
    uint32_t config[config_count][2];
    struct sample rows[phases*samples];
};
static uint32_t rd(uint32_t addr) { return *(volatile const uint32_t *)addr; }

static void show(const app_api_t *api, z50_osd_save_t *overlay, const char *line)
{
    if (!overlay->copy) return;
    z50_osd_t *s = &overlay->s;
    text_line(s, 0, 1, line, TEXT_COLUMNS, z50_yuv_pair(255,255,255), z50_yuv_pair(0,0,0));
    for (uint32_t y=TEXT_CELL_H; y<2*TEXT_CELL_H; ++y)
        for (uint32_t x=0; x<s->w; ++x) s->alpha[y*s->alpha_stride+x]=255;
    z50_osd_flush(api,s);
}

int32_t input_capture_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    (void)argc; (void)arg;
    if (!api || api->version < 1) return -1;
    char path[] = "A:\\INPUT00.BIN";
    for (unsigned slot=0;; ++slot) {
        if (slot==100) return -2;
        path[8]='0'+slot/10; path[9]='0'+slot%10;
        z50_file_t file;
        if (!z50_open_read(api,&file,path)) break;
        api->file_close(&file);
    }
    struct trace *t=api->malloc(sizeof *t,0);
    if (!t) return -3;
    api->bzero(t,sizeof *t);
    t->magic=0x31545049; t->version=1;
    z50_osd_save_t overlay;
    overlay.copy=0;
    int32_t ui[UI_TASK_COUNT];
    int result=-4;
    api->tk_dly_tsk(300);
    ui_suspend(ui);
    if (!ui[1] || !z50_osd(api,&overlay.s)) goto done;
    z50_osd_save(api,&overlay);
    if (!overlay.copy) goto done;
    for (uint32_t y=0;y<overlay.s.h;++y) {
        uint32_t *color=(uint32_t *)(overlay.s.color+y*overlay.s.color_stride);
        uint8_t *alpha=overlay.s.alpha+y*overlay.s.alpha_stride;
        for (uint32_t x=0;x<overlay.s.w;x+=2) {
            color[x/2]=z50_yuv_pair(0,0,0);
            alpha[x]=alpha[x+1]=255;
        }
    }
    show(api,&overlay,"INPUT TEST - RELEASE KEYS");
    for (unsigned i=0;i<90 && z50_keys(api);++i) api->tk_dly_tsk(33);
    if (!z50_save(api,path,t,16)) goto done;
    for (unsigned i=0;i<config_count;++i) {
        t->config[i][0]=settings[i];
        t->config[i][1]=rd(settings[i]);
    }
    uint32_t start=z50_ms();
    for (unsigned phase=0;phase<phases;++phase) {
        show(api,&overlay,prompts[phase]);
        for (unsigned i=0;i<samples && !*api->stop_request;++i) {
            struct sample *r=&t->rows[t->count++];
            r->ms=z50_ms()-start; r->keys=z50_keys(api);
            r->touch_event=rd(TOUCH_EVENT_COUNTER); r->down=rd(TOUCH_DOWN); r->xy=rd(TOUCH_XY);
            r->gpio5=rd(0x04282014); r->gpio6=rd(0x04282018);
            r->spi0_status=rd(0x2c0a0014); r->spi1_status=rd(0x2c0a0114);
            api->tk_dly_tsk(15);
        }
        t->completed=t->count/samples;
        if (!z50_save(api,path,t,16+sizeof t->config+t->count*sizeof *t->rows)) goto done;
        if (*api->stop_request) break;
    }
    result=t->completed==phases ? 0 : -5;
done:
    show(api,&overlay,result==-5 ? "PARTIAL TRACE SAVED" :
         (result ? "INPUT SAVE FAILED" : "INPUT TRACE SAVED"));
    api->tk_dly_tsk(1000);
    if (overlay.copy) z50_osd_restore(api,&overlay);
    ui_resume(ui);
    api->free(t);
    return result;
}
