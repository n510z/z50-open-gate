#include "z50.h"

#define REG32(a) (*(volatile const uint32_t *)(uintptr_t)(a))
#define BYTE_AT(a) (*(volatile const uint8_t *)(uintptr_t)(a))

/* C2.60 channel 1 uses these RAM cells in the stock CMD52 routine and ISR.
 * Only sample shadow state. Reading the SDHCI register window while its
 * clock is gated can stall the application. */
struct sample {
    uint32_t time_ms, arm_reset, driver_byte, irq_shadow, service_seen;
    uint32_t pins[5][12];
};

static void take_sample(struct sample *s)
{
    s->time_ms = z50_ms();
    s->arm_reset = REG32(0x0428105c) & 1;
    s->driver_byte = BYTE_AT(0xc123c668);
    s->irq_shadow = REG32(0xc123c6a0);
    s->service_seen = BYTE_AT(0xc1242d24);
    for (unsigned bank=0; bank<5; bank++)
        for (unsigned port=0; port<12; port++)
            s->pins[bank][port] = REG32(0x04282000 + bank*0x100 + port*4) & 0xffff;
}

static int report_path(const app_api_t *api, char *path)
{
    if (REG32(0x11aabc34) != 0x94002001 || REG32(0x11a00ac0) != 0x60864890 ||
        REG32(0x11ade584) != 0x84c91) return -1;
    z50_file_t f;
    unsigned run;
    for (run=0; run<100; run++) {
        path[5]='0'+run/10; path[6]='0'+run%10;
        if (!z50_open_read(api,&f,path)) break;
        api->file_close(&f);
    }
    if (run==100) return -2;
    return 0;
}
