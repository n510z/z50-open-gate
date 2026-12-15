/* Nikon Z50 C2.60: snapshot the stock OSD and display configuration. */
#include "z50.h"

static const uint16_t offsets[] = {
    0x0100, 0x0200, 0x0210, 0x0220, 0x1200, 0x1410, 0x1480,
    0x1490, 0x1494, 0x1498, 0x149c, 0x14a0, 0x14a4,
    0x14b0, 0x14b4, 0x14b8, 0x14bc, 0x14c0, 0x14c4, 0x14c8,
    0x14d0, 0x14d4, 0x14d8, 0x14e0, 0x14e4,
    0x14f0, 0x14f4, 0x14f8, 0x14fc, 0x1500, 0x1504, 0x1510,
    0x2100, 0x2200, 0x2210, DISP_OSD_SIZE, DISP_OSD_COLOR,
    DISP_OSD_ALPHA, DISP_OSD_COLOR_STR, DISP_OSD_ALPHA_STR, 0x2880
};
#define COUNT (sizeof offsets / sizeof offsets[0])
struct capture {
    uint32_t magic, version, header_bytes, width, height, color_stride, alpha_stride, count;
    uint32_t registers[COUNT][2];
    uint8_t planes[];
};

int32_t lcdref_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    (void)argc; (void)arg;
    if (!api || api->version < 1) return -1;
    char path[] = "A:\\LCDREF00.BIN";
    unsigned slot;
    for (slot = 0; slot < 100; ++slot) {
        z50_file_t file;
        path[9] = '0' + slot / 10;
        path[10] = '0' + slot % 10;
        if (!z50_open_read(api, &file, path)) break;
        api->file_close(&file);
    }
    if (slot == 100) return -2;
    z50_osd_t s;
    int valid = z50_osd(api, &s);
    uint32_t color = valid ? (uint32_t)s.color_stride * s.h : 0;
    uint32_t alpha = valid ? (uint32_t)s.alpha_stride * s.h : 0;
    uint32_t length = sizeof(struct capture) + color + alpha;
    struct capture *out = api->malloc(length, 0);
    if (!out) return -3;
    out->magic = 0x5244434c; /* LCDR, little endian */
    out->version = 1;
    out->header_bytes = sizeof *out;
    out->width = s.w; out->height = s.h;
    out->color_stride = s.color_stride; out->alpha_stride = s.alpha_stride;
    out->count = COUNT;
    for (unsigned i = 0; i < COUNT; ++i) {
        out->registers[i][0] = 0x20144000u + offsets[i];
        out->registers[i][1] = api->disp_lcd[offsets[i] / 4];
    }
    if (valid) {
        api->memcpy(out->planes, s.color, color);
        api->memcpy(out->planes + color, s.alpha, alpha);
    }
    int ok = z50_save(api, path, out, length);
    api->free(out);
    return ok ? 0 : -4;
}
