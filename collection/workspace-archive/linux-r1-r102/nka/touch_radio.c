#include "z50.h"
extern int32_t touch_capture_main(const app_api_t *, uint32_t, const char *);
extern int32_t btscan_main(const app_api_t *, uint32_t, const char *);

/* Fingerprint the two WLAN firmware payloads already mapped by stock C2.60.
 * Read in short batches so the Nikon UI continues to run. */
static int wlan_inventory(const app_api_t *api)
{
    struct {uint32_t magic, version, expected[2], observed[2], length[2];} r = {
        0x314e4c57, 1, {0xe04ce7c5u,0x47e156bdu}, {0,0}, {0x84c91,0x852e6}
    };
    const uint32_t address[2] = {0xc111ce9c,0xc11a1b30};
    for (unsigned n=0;n<2;n++) {
        const volatile uint8_t *src=(const volatile uint8_t *)address[n];
        uint32_t crc=~0u;
        for(unsigned i=0;i<r.length[n];i++) {
            crc ^= src[i];
            for(unsigned bit=0;bit<8;bit++) crc=(crc>>1)^(0xedb88320u & (0u-(crc&1u)));
            if ((i&0x3fff)==0x3fff) {
                if (*api->stop_request) return -2;
                api->tk_dly_tsk(1);
            }
        }
        r.observed[n]=~crc;
    }
    return z50_save(api,"A:\\WLANID.BIN",&r,sizeof r) ? 0 : -3;
}

int32_t touch_radio_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    if (!api || api->version < NKA_API_VERSION) return -1;
    int32_t touch = touch_capture_main(api, argc, arg);
    if (*api->stop_request) return touch;
    int32_t wifi = wlan_inventory(api);
    if (*api->stop_request) return wifi;
    int32_t radio = btscan_main(api, argc, arg);
    if (radio < 0) return radio;
    return touch < 0 ? touch : wifi;
}
