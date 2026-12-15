/* SD read and log diagnostic for the Z50 menu application loader. */
#include "z50.h"
#include "card_files.h"

static char report[512];
static uint32_t used;
static char log_path[] = "A:\\Z5LOG000.TXT";

static void line(const char *s)
{
    while (*s && used + 2 < sizeof(report)) report[used++] = *s++;
    report[used++] = '\r';
    report[used++] = '\n';
}

static int new_log(const app_api_t *api)
{
    z50_file_t f;
    for (unsigned i = 0; i < 1000; ++i) {
        log_path[8] = '0' + (i / 100);
        log_path[9] = '0' + (i / 10) % 10;
        log_path[10] = '0' + i % 10;
        if (!z50_open_read(api, &f, log_path))
            return z50_save(api, log_path, report, used);
        api->file_close(&f);
    }
    return 0;
}

static const char *check_file(const app_api_t *api, uint8_t *buf,
                              const char *path, uint32_t size, uint32_t expected)
{
    z50_file_t f;
    if (!z50_open_read(api, &f, path)) return "open failed";
    uint32_t crc = ~0u;
    while (size) {
        uint32_t n = size > 4096 ? 4096 : size;
        if (z50_read(api, &f, buf, n) != n) {
            api->file_close(&f);
            return "short read or I/O error";
        }
        for (uint32_t i = 0; i < n; ++i) {
            crc ^= buf[i];
            for (unsigned bit = 0; bit < 8; ++bit)
                crc = (crc >> 1) ^ ((0u - (crc & 1u)) & 0xedb88320u);
        }
        size -= n;
    }
    uint32_t extra = z50_read(api, &f, buf, 1);
    api->file_close(&f);
    if (extra) return "extra data";
    return ~crc == expected ? "crc32 ok" : "crc32 mismatch";
}

int32_t card_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    (void)argc; (void)arg;
    if (!api || api->version < 1) return -1;
    used = 0;
    line("Z50 Linux card diagnostic v1");
    if (!new_log(api)) return -2;
    uint8_t *buf = api->malloc(4096, 0);
    if (!buf) {
        line("allocation failed");
        z50_save(api, log_path, report, used);
        return -3;
    }
    for (unsigned i = 0; i < sizeof(files)/sizeof(files[0]); ++i) {
        line(files[i].path);
        if (!z50_save(api, log_path, report, used)) { api->free(buf); return -2; }
        line(check_file(api, buf, files[i].path, files[i].size, files[i].crc));
    }
    api->free(buf);
    line("card diagnostic complete");
    return z50_save(api, log_path, report, used) ? 0 : -2;
}
