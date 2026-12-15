/* Sample the stock Z50 C2.60 MCU transport during an ordinary shutdown.
 * Keep UI and power tasks running. Each completed chunk is a separate file. */
#include "z50.h"

struct record {
    uint32_t ms, gpio5, gpio6;
    uint8_t direction, reserved[3], frame[256];
};
struct chunk {
    uint32_t magic, run, seq, count;
    struct record rows[20];
};

static int snapshot(uint32_t addr, uint8_t *out)
{
    volatile const uint8_t *src = (volatile const uint8_t *)addr;
    unsigned sum = 0;
    for (unsigned i = 0; i < 256; i++) { out[i] = src[i]; sum += out[i]; }
    return (sum & 255) == 255 && out[0] && out[253] && out[252] >= out[253]
        && (unsigned)(out[2] + 256 * out[3]) <= 240u * out[252];
}

static void name(char *path, unsigned run, unsigned seq)
{
    path[4] = '0' + run / 10; path[5] = '0' + run % 10;
    path[6] = '0' + seq / 100; path[7] = '0' + seq / 10 % 10;
    path[8] = '0' + seq % 10;
}

int32_t power_trace_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    (void)argc; (void)arg;
    if (!api || api->version < 1) return -1;
    char path[] = "A:\\P00000.BIN";
    unsigned run;
    for (run = 0; run < 100; run++) {
        z50_file_t f;
        name(path, run, 0);
        if (!z50_open_read(api, &f, path)) break;
        api->file_close(&f);
    }
    if (run == 100) return -2;
    struct chunk *c = api->malloc(sizeof *c, 0);
    if (!c) return -3;
    api->bzero(c, sizeof *c);
    c->magic = 0x31525750; c->run = run;
    /* Direction 2 stores a GPIO-only sample, independent of new SPI packets.
     * Do not access peripheral FIFOs. All banks below are GPIO data ports. */
    uint32_t previous_ports[10];
    int have_ports = 0, shutdown_seen = 0;
    uint16_t prev_config[4][10];
    int have_config = 0;
    uint8_t last[2][256], data[256];
    api->bzero(last, sizeof last);
    uint32_t start = z50_ms(), saved = start;
    int rc = -4;
    if (!z50_save(api,path,c,16)) goto done;
    c->seq = 1;
    while (z50_ms()-start < 45000 && !*api->stop_request && c->seq < 1000) {
        for (unsigned dir=0; dir<2 && c->count<20; dir++) {
            /* TX checksum builder 0x1005c0ec, RX verifier 0x1005c646. */
            if (!snapshot(dir ? 0xc1d6c9a4u : 0xc1d6c730u, data)) continue;
            if (!dir && data[0]==1 && data[2]==5 && data[8]==8 && data[12]==3)
                shutdown_seen = 1;
            unsigned i=0;
            while (i<256 && last[dir][i]==data[i]) i++;
            if (i==256) continue;
            struct record *r = &c->rows[c->count++];
            r->ms=z50_ms()-start; r->direction=dir;
            r->gpio5=*(volatile uint32_t *)0x04282014;
            r->gpio6=*(volatile uint32_t *)0x04282018;
            for (i=0; i<256; i++) r->frame[i]=last[dir][i]=data[i];
        }
        uint32_t ports[10];
        int changed = !have_ports;
        for (unsigned i=0; i<10; i++) {
            ports[i]=*(volatile uint32_t *)(0x04282000u+4*i) & 0xffffu;
            if (have_ports && previous_ports[i]!=ports[i]) changed=1;
        }
        if (changed && c->count<20) {
            struct record *r=&c->rows[c->count++];
            api->bzero(r,sizeof *r);
            r->ms=z50_ms()-start; r->direction=2;
            r->gpio5=ports[5]; r->gpio6=ports[6];
            for (unsigned i=0; i<10; i++) {
                r->frame[i*2]=ports[i]; r->frame[i*2+1]=ports[i]>>8;
                previous_ports[i]=ports[i];
            }
            have_ports=1;
        }
        /* A pin can be released or remuxed without changing its sampled level.
         * Keep config transitions in separate rows. Layout: four groups of ten
         * little-endian words, DDR, EPCR, PUDER, PUDCR, starting at frame[0]. */
        if (c->count < 20) {
            uint16_t config[4][10];
            int config_changed = !have_config;
            for (unsigned group = 0; group < 4; group++) {
                for (unsigned bank = 0; bank < 10; bank++) {
                    uintptr_t reg = 0x04282100u + group * 0x100u + bank * 4;
                    config[group][bank] = *(volatile uint32_t *)reg;
                    if (have_config && config[group][bank] != prev_config[group][bank])
                        config_changed = 1;
                }
            }
            if (config_changed) {
                struct record *r = &c->rows[c->count++];
                api->bzero(r, sizeof *r);
                r->ms = z50_ms()-start; r->direction = 3;
                r->gpio5 = ports[5]; r->gpio6 = ports[6];
                api->memcpy(r->frame, config, sizeof config);
                api->memcpy(prev_config, config, sizeof config);
                have_config = 1;
            }
        }
        if (c->count && (c->count==20 || z50_ms()-saved >= (shutdown_seen ? 16u : 200u))) {
            name(path,run,c->seq);
            if (!z50_save(api,path,c,16+c->count*sizeof c->rows[0])) goto done;
            c->seq++; c->count=0; saved=z50_ms();
        }
        api->tk_dly_tsk(2);
    }
    rc=0;
    if(c->count) {name(path,run,c->seq); if(!z50_save(api,path,c,16+c->count*sizeof c->rows[0])) rc=-4;}
done:
    api->free(c);
    return rc;
}
