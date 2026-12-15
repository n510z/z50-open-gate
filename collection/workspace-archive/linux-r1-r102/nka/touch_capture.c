/* Nikon Z50 C2.60. Observe the existing touch service and its I2C controller.
 * The data FIFO is deliberately omitted: reading it consumes a byte. */
#include "z50.h"

struct sample {
    uint32_t ms, number, state, xy, control, status, address, interrupts, mask;
};
struct capture {
    uint32_t magic, version, count, complete;
    uint8_t radio[3][16];
    struct sample samples[800];
};

static uint32_t rd(uint32_t addr) { return *(volatile const uint32_t *)addr; }

int32_t touch_capture_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    (void)argc; (void)arg;
    if (!api || api->version < 1) return -1;
    char path[] = "A:\\TOUCH00.BIN";
    for (unsigned run = 0;; run++) {
        z50_file_t f;
        if (run == 100) return -2;
        path[8] = '0' + run / 10; path[9] = '0' + run % 10;
        if (!z50_open_read(api, &f, path)) break;
        api->file_close(&f);
    }
    struct capture *c = api->malloc(sizeof *c, 0);
    if (!c) return -3;
    api->bzero(c, sizeof *c);
    c->magic = 0x31504354; c->version = 1;
    const uint32_t code[] = {0xc1000060,0xc1076be2,0xc11047ec};
    for (unsigned k=0;k<3;k++)
        for (unsigned j=0;j<16;j++) c->radio[k][j] = *(volatile const uint8_t *)(code[k]+j);
    int rc = -4;
    if (!z50_save(api,path,c,64)) goto done;
    uint32_t start=z50_ms(), last_save=start, saved=0;
    const uint32_t bus=0x2c018000, ev=0xc1f94f04;
    while (!*api->stop_request && z50_ms()-start<20000 && c->count<800) {
        struct sample s;
        s.ms=z50_ms()-start;
        s.number=rd(ev+4); s.state=rd(ev+8);
        uint32_t x=*(volatile const uint16_t *)(ev+0x12);
        uint32_t y=*(volatile const uint16_t *)(ev+0x14);
        s.xy=x|(y<<16);
        if (s.number!=rd(ev+4)) continue;
        s.control=rd(bus); s.status=rd(bus+4); s.address=rd(bus+8);
        s.interrupts=rd(bus+0x10); s.mask=rd(bus+0x20);
        struct sample *p=c->count ? &c->samples[c->count-1] : 0;
        if (!p || p->number!=s.number || p->state!=s.state || p->xy!=s.xy ||
            p->control!=s.control || p->address!=s.address || s.ms-p->ms>=250)
            c->samples[c->count++]=s;
        if (c->count!=saved && z50_ms()-last_save>=1000) {
            if (!z50_save(api,path,c,64+c->count*sizeof s)) goto done;
            saved=c->count; last_save=z50_ms();
        }
        api->tk_dly_tsk(5);
    }
    c->complete=1;
    if (z50_save(api,path,c,64+c->count*sizeof c->samples[0])) rc=0;
done:
    api->free(c);
    return rc;
}
