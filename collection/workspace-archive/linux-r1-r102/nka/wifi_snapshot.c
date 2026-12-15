#include "wifi_sample.h"
#include "z50_text.h"
#include "exclusive.h"

struct snapshot { uint32_t magic, version; struct sample samples[3]; };

static int capture(const app_api_t *api, char *path)
{
    int status=report_path(api,path);
    if (status<0) return status;
    static struct snapshot r;
    r.magic=0x31465357; r.version=1;
    for (unsigned i=0; i<3; i++) {
        if (*api->stop_request) return -4;
        take_sample(&r.samples[i]);
        if (i<2) api->tk_dly_tsk(100);
    }
    return z50_save(api,path,&r,sizeof r) ? 0 : -3;
}

int32_t wifi_snapshot_main(const app_api_t *api,uint32_t argc,const char *arg)
{
    (void)argc; (void)arg;
    if (!api || api->version<NKA_API_VERSION) return -1;
    z50_osd_save_t screen={0};
    if (!z50_osd(api,&screen.s) || screen.s.w!=720 || screen.s.h!=480) return -1;
    int32_t tasks[UI_TASK_COUNT];
    ui_suspend(tasks);
    z50_osd_save(api,&screen);
    if (!screen.copy) { ui_resume(tasks); return -1; }
    char path[]="A:\\WF00.BIN";
    int result=capture(api,path);
    const uint32_t bg=z50_yuv_pair(19,25,32), ink=z50_yuv_pair(240,244,248);
    for (unsigned y=0;y<screen.s.h;y++) {
        uint32_t *row=(uint32_t *)(screen.s.color+y*screen.s.color_stride);
        uint8_t *a=screen.s.alpha+y*screen.s.alpha_stride;
        for (unsigned x=0;x<screen.s.w;x+=2) {row[x/2]=bg; a[x]=a[x+1]=255;}
    }
    text_line(&screen.s,1,1,"WI-FI HARDWARE SNAPSHOT",28,ink,bg);
    const char *msg=result==0 ? "SAVED TO CARD" : result==-1 ? "C2.60 CHECK FAILED" :
        result==-2 ? "LOG SLOTS FULL" : result==-3 ? "SD WRITE FAILED" : "STOPPED";
    text_line(&screen.s,1,5,msg,28,ink,bg);
    if (result==0) text_line(&screen.s,1,7,path,28,ink,bg);
    text_line(&screen.s,1,13,"MENU TO EXIT",28,ink,bg);
    z50_osd_flush(api,&screen.s);
    uint32_t old=z50_keys(api);
    while (!*api->stop_request) {
        api->tk_dly_tsk(50);
        uint32_t keys=z50_keys(api);
        if ((keys & ~old) & Z50_MENU) break;
        old=keys;
    }
    for (unsigned i=0;i<60 && !*api->stop_request && (z50_keys(api)&Z50_MENU);i++)
        api->tk_dly_tsk(33);
    z50_osd_restore(api,&screen);
    ui_resume(tasks);
    return result;
}
