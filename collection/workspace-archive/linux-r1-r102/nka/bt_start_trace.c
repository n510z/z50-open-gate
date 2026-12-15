#include "z50.h"
#include "z50_text.h"
#include "exclusive.h"

/* C2.60 BluetoothService. Use its resident completion handler and the same
 * event wait as its synchronous start, allowing sampling between the two. */
#define BT_MODE  ((int32_t (*)(const uint8_t *, void *))0x102e762du)
#define BT_START ((int32_t (*)(const uint32_t *, void *))0x102e77b1u)
#define BT_STOP  ((int32_t (*)(const uint32_t *, void *))0x102e77f9u)
#define BT_WAIT  ((int32_t (*)(void))0x102e76a7u)
#define WORD(a) (*(volatile const uint32_t *)(uintptr_t)(a))
#define FLAGS (*(volatile const uint8_t *)0xc18171ecu)

struct sample { uint32_t ms, source, values[8]; };
struct report {
    uint32_t magic, phase, count, dropped, started, final_flags;
    struct sample rows[512];
};
static struct report trace;
static uint32_t previous[30][8], present, started_at;
static uint32_t first_sequence, last_queue_poll, last_gpio_poll, gpio_polls;
static uint32_t reply_sequence[2][32], reply_seen[2];

static int startup_command(uint32_t service, uint32_t cmd)
{
    return (service == 3 && cmd <= 1) ||
           (service == 2 && (cmd == 0 || cmd == 4 || cmd == 0x33));
}

static void record(uint32_t source, const uint32_t values[8])
{
    unsigned i = 0;
    while (i < 8 && previous[source][i] == values[i]) i++;
    if (i == 8 && (present & (1u << source))) return;
    present |= 1u << source;
    for (i = 0; i < 8; i++) previous[source][i] = values[i];
    if (trace.count == sizeof trace.rows / sizeof trace.rows[0]) { trace.dropped++; return; }
    struct sample *row = &trace.rows[trace.count++];
    row->ms = z50_ms() - started_at;
    row->source = source;
    for (i = 0; i < 8; i++) row->values[i] = values[i];
}

/* The A7 receive ISR saves synchronous replies in 32-slot queues. Removal
 * clears the three bookkeeping words but leaves the reply in the slot.
 * Use the stock next-sequence counter to exclude data from previous runs. */
static void sample_replies(const app_api_t *api)
{
    uint32_t ready[8];
    api->bzero(ready, sizeof ready);
    uint32_t next_sequence = WORD(0xc1808a18);
    for (unsigned service = 2; service <= 3; service++) {
        unsigned bank = service - 2;
        uintptr_t header = 0xc1d47658u + service * 0x3b4;
        uintptr_t slots = header + 0x28;
        if (WORD(header) != slots || WORD(header+4) != 0x1c || WORD(header+8) != 32)
            continue;
        ready[bank] = 1;
        for (unsigned i = 0; i < 32; i++) {
            uintptr_t payload = slots + i * 0x1c + 12;
            uint32_t seq = WORD(payload);
            if (seq - first_sequence >= next_sequence - first_sequence) continue;
            if ((reply_seen[bank] & (1u << i)) && reply_sequence[bank][i] == seq) continue;
            uint32_t msg[8] = {seq, WORD(payload+4), WORD(payload+8), WORD(payload+12), i, 0, 0, 0};
            if (msg[1] != service || !startup_command(service, msg[2])) continue;
            if (WORD(payload) != seq || WORD(payload+4) != service ||
                WORD(payload+8) != msg[2] || WORD(payload+12) != msg[3]) continue;
            reply_sequence[bank][i] = seq;
            reply_seen[bank] |= 1u << i;
            record(12 + bank, msg);
        }
    }
    record(14, ready);
}

/* C2.60 WDC binds the board-specific descriptors in FUN_102ec604.
 * Read only descriptors in stock image/RAM. Compute register addresses
 * from a validated port number, never dereference a register from a trace. */
static int stock_descriptor(uint32_t addr)
{
    return (addr & 3) == 0 &&
        ((addr >= 0x10020000 && addr <= 0x119ebfe4) ||
         (addr >= 0xc1800000 && addr <= 0xc1ffffe4));
}

static void sample_board(const app_api_t *api)
{
    uint32_t modes[8], callback[8];
    api->bzero(callback, sizeof callback);
    callback[0] = WORD(0xc1817224);
    record(15, callback);
    api->bzero(modes, sizeof modes);
    // Logical resources A0, B0 and 8A..8D, in C2.60 binding order.
    for (unsigned i = 0; i < 6; i++) {
        uint32_t desc = WORD(0xc18171f8 + 4*i);
        uint32_t fields[8];
        api->bzero(fields, sizeof fields);
        fields[0] = desc;
        if (stock_descriptor(desc)) {
            fields[1] = *(volatile const uint8_t *)(uintptr_t)(desc+4);
            for (unsigned n=0; n<5; n++) fields[2+n] = WORD(desc+8+4*n);
            uint32_t port = fields[2];
            if (fields[1] < 16 && port >= 0x04282000 && port <= 0x0428202c && !(port & 3)) {
                uint32_t bit = 1u << fields[1];
                modes[i] = 0x100;
                for (unsigned n=1; n<=4; n++)
                    if (WORD(port+0x100*n) & bit) modes[i] |= 1u << (n-1);
            }
        }
        record(16+i, fields);
    }
    record(22, modes);
}

/* The stock ARM926 receive queue leaves the eight inline request words in
 * place on removal. Use the same A7 sequence window as for the replies.
 * Only retain the four known startup commands. */
/* C2.60 102fa1dc passes exactly 20 bytes to service 3 command 0.
 * BTUP03 identified this one stock stack slot. A later queue observation
 * can see a reused slot, so require the constructor signature twice.
 * origin 1 = active mailbox, 2 = recent stock request queue. */
static void sample_start_config(const uint32_t msg[8], unsigned origin)
{
    if (msg[1] != 3 || msg[2] != 0 || msg[3] != 0xc509d798u || msg[7] != 1)
        return;
    uint32_t data[8] = {msg[0], msg[3], origin, 0, 0, 0, 0, 0};
    for (unsigned i = 0; i < 5; i++) data[3+i] = WORD(msg[3]+4*i);
    if (data[3] || data[4] || data[5] != 3000000u || data[6] != 0x00010101u ||
        (data[7] != 0x01010100u && data[7] != 0x01000000u)) return;
    for (unsigned i = 0; i < 5; i++) if (data[3+i] != WORD(msg[3]+4*i)) return;
    record(28, data);
}

static uint32_t request_sequence[2][32], request_seen[2];
static void sample_requests(const app_api_t *api)
{
    uint32_t next = WORD(0xc1808a18);
    uint32_t ready[8];
    api->bzero(ready, sizeof ready);
    for (unsigned service=2; service<=3; service++) {
        unsigned bank=service-2;
        uintptr_t header=0xc1351308u + service*0x15a8;
        if (WORD(header)!=header+0x24 || WORD(header+4)!=0x2c || WORD(header+8)!=32)
            continue;
        ready[bank]=1;
        for (unsigned i=0; i<32; i++) {
            uintptr_t at=header+0x24+i*0x2c+12;
            uint32_t seq=WORD(at);
            if (seq-first_sequence >= next-first_sequence ||
                ((request_seen[bank] & (1u<<i)) && request_sequence[bank][i]==seq))
                continue;
            if (WORD(at+4)!=service || !startup_command(service,WORD(at+8))) continue;
            uint32_t msg[8];
            for (unsigned n=0; n<8; n++) msg[n]=WORD(at+4*n);
            if (msg[0]!=seq || msg[1]!=service || !startup_command(service,msg[2]) ||
                msg[7]!=1 || WORD(at)!=seq) continue;
            request_seen[bank] |= 1u<<i;
            request_sequence[bank][i]=seq;
            sample_start_config(msg, 2);
            record(23, msg);
        }
    }
    record(24, ready);
}

/* The firmware registers WDC as MCU family 0x11. FUN_102464f4 keeps
 * operation 2 and its on/off byte after transport completion. Report the
 * software request separately from a checksum-valid TX/RX frame. */
static void sample_radio_frame(const app_api_t *api, uintptr_t address, unsigned source)
{
    volatile const uint8_t *buffer = (volatile const uint8_t *)address;
    if (buffer[0] != 0x11 || buffer[2] != 8 || buffer[3] != 0) return;
    uint8_t frame[256], sum = 0;
    for (unsigned i = 0; i < sizeof frame; i++) { frame[i] = buffer[i]; sum += frame[i]; }
    if (sum != 255 || frame[0] != 0x11 || frame[2] != 8 || frame[3] != 0 ||
        frame[252] != 1 || frame[253] != 1 || frame[8] != buffer[8] ||
        frame[12] != buffer[12] || frame[255] != buffer[255]) return;
    uint32_t msg[8];
    api->bzero(msg, sizeof msg);
    msg[0] = frame[0]; msg[1] = frame[1]; msg[2] = 8;
    for (unsigned i = 0; i < 8; i++) msg[3+i/4] |= (uint32_t)frame[8+i] << (8*(i%4));
    msg[5] = frame[255];
    record(source, msg);
}

static void sample_radio_power(const app_api_t *api)
{
    uint32_t state[8] = {
        WORD(0xc2556624), WORD(0xc2556628), WORD(0xc255662c),
        WORD(0x04280088) & 0x44, FLAGS, WORD(0xc1817210), 0, 0
    };
    record(25, state);
    /* Source 29 tracks the stock UART format, divisor and board outputs.
     * Do not access the UART when gated, or read its receive data register. */
    uint32_t uart[8] = {state[3], 0, 0, 0, 0,
                        (WORD(0x04282020) >> 13) & 7,
                        WORD(0x04282024) & 1, (WORD(0x0428202c) >> 3) & 1};
    if (state[3] == 0) {
        volatile const uint8_t *regs = (volatile const uint8_t *)0x2c090020u;
        uart[1] = regs[0];
        uart[2] = regs[1] & 3; /* RXE and TXE, excluding per-byte interrupt enables */
        uart[3] = regs[2];
        uart[4] = *(volatile const uint16_t *)0x2c090026u;
    }
    record(29, uart);
    sample_radio_frame(api, 0xc1d6c730u, 26);
    sample_radio_frame(api, 0xc1d6c9a4u, 27);
}

static void sample(const app_api_t *api)
{
    uint32_t state[8] = { FLAGS, WORD(0xc1817210), WORD(0xc1817214), WORD(0xc1817218),
                         WORD(0xc1f96b8c), WORD(0xc1f96b90), WORD(0xc1241104), 0 };
    record(0, state);
    uint32_t now = z50_ms();
    if (!(present & (1u << 14)) || now - last_queue_poll >= 20) {
        last_queue_poll = now;
        sample_replies(api);
        sample_requests(api);
        sample_board(api);
    }
    // At most 128 GPIO rows even when pins chatter throughout startup.
    if (gpio_polls < 64 && (gpio_polls == 0 || now - last_gpio_poll >= 50)) {
        last_gpio_poll = now;
        gpio_polls++;
        uint32_t gpio[8], tail[8];
        api->bzero(tail, sizeof tail);
        for (unsigned i = 0; i < 8; i++) gpio[i] = WORD(0x04282000 + 4*i);
        record(1, gpio);
        tail[0] = WORD(0x04282020); tail[1] = WORD(0x04282024);
        record(2, tail);
    }

    // Only the stock startup commands. Read inline arguments, never follow
    // pointers from a mailbox. Ignore packets that changed during the read.
    for (unsigned i = 0; i < 8; i++) {
        uintptr_t box = 0x04250100u + 0x80*i;
        if (WORD(box) != 1) continue;
        uint32_t seq = WORD(box+0x40), service = WORD(box+0x44), cmd = WORD(box+0x48);
        if (!startup_command(service, cmd)) continue;
        uint32_t msg[8];
        for (unsigned j = 0; j < 8; j++) msg[j] = WORD(box+0x40+4*j);
        if (msg[0] == seq && msg[1] == service && msg[2] == cmd && msg[7] == 1 &&
            WORD(box) == 1 && WORD(box+0x40) == seq) {
            sample_start_config(msg, 1);
            record(3+i, msg);
        }
    }
    sample_radio_power(api);
}

static void collect(const app_api_t *api, uint32_t duration)
{
    uint32_t start = z50_ms();
    do { sample(api); api->tk_dly_tsk(1); } while (z50_ms()-start < duration && !*api->stop_request);
}

static int checkpoint(const app_api_t *api, const char *path, unsigned phase)
{
    sample_replies(api);
    sample_requests(api);
    sample_board(api);
    sample_radio_power(api);
    trace.phase = phase;
    trace.final_flags = FLAGS;
    return z50_save(api, path, &trace, 24 + trace.count * sizeof trace.rows[0]);
}

static void status_screen(const app_api_t *api, const z50_osd_t *s, const char *status,
                          const char *detail, const char *action)
{
    uint32_t ink = z50_yuv_pair(240, 244, 248), paper = z50_yuv_pair(16, 26, 38);
    uint32_t accent = z50_yuv_pair(111, 212, 206);
    for (unsigned y = 0; y < s->h; y++) {
        uint32_t *color = (uint32_t *)(s->color + y * s->color_stride);
        uint8_t *alpha = s->alpha + y * s->alpha_stride;
        for (unsigned x = 0; x < s->w; x += 2) {
            color[x/2] = paper;
            alpha[x] = alpha[x+1] = 255;
        }
    }
    text_line(s, 1, 1, "BLUETOOTH DIAGNOSTICS", 28, accent, paper);
    text_line(s, 1, 5, status, 28, ink, paper);
    text_line(s, 1, 7, detail, 28, ink, paper);
    text_line(s, 1, 13, action, 28, accent, paper);
    z50_osd_flush(api, s);
}

static int capture(const app_api_t *api, char *path, const z50_osd_t *s)
{
    z50_file_t file;
    unsigned run = 0;
    for (; run < 100; run++) {
        path[7] = '0' + run/10; path[8] = '0' + run%10;
        if (!z50_open_read(api, &file, path)) break;
        api->file_close(&file);
    }
    if (run == 100) return -2;
    api->bzero(&trace, sizeof trace);
    trace.magic = 0x36555442;
    if (!z50_save(api, path, &trace, 24)) return -3;
    if (WORD(0x102e77b0) != 0x000cb510 || WORD(0x102e762c) != 0x7800b508 ||
        WORD(0x102e77f8) != 0x4ad7b51c) return -1;
    present = 0;
    gpio_polls = 0;
    reply_seen[0] = reply_seen[1] = 0;
    request_seen[0] = request_seen[1] = 0;
    first_sequence = WORD(0xc1808a18);
    started_at = z50_ms();
    sample(api);
    if (!checkpoint(api, path, 1)) return -3;
    if (FLAGS || WORD(0xc1817210) || *api->stop_request) return 0;
    uint8_t mode = 0;
    uint32_t request[6] = {1,0,0,0,0,0};
    status_screen(api, s, "RECORDING RADIO STARTUP", path, "PLEASE WAIT");
    BT_MODE(&mode, 0);
    collect(api, 500);
    if (!checkpoint(api, path, 2)) return -3;
    if (*api->stop_request || FLAGS) return 0;
    BT_START(request, (void *)0x102e76cfu);
    collect(api, 1500);
    checkpoint(api, path, 3);
    trace.started = BT_WAIT();
    sample(api);
    checkpoint(api, path, 4);
    BT_STOP(request, 0);
    collect(api, 1200);
    status_screen(api, s, "SAVING TRACE TO SD", path, "PLEASE WAIT");
    return checkpoint(api, path, 5) ? 0 : -3;
}

int32_t bt_start_trace_main(const app_api_t *api, uint32_t argc, const char *arg)
{
    (void)argc; (void)arg;
    if (!api || api->version < NKA_API_VERSION) return -1;
    char path[] = "A:\\BTUP00.BIN";
    z50_osd_save_t saved = {0};
    if (!z50_osd(api, &saved.s) || saved.s.w != 720 || saved.s.h != 480) return -1;
    int32_t ui[UI_TASK_COUNT];
    ui_suspend(ui);
    z50_osd_save(api, &saved);
    if (!saved.copy) {
        ui_resume(ui);
        return -1;
    }
    status_screen(api, &saved.s, "OPENING SD CARD", "", "PLEASE WAIT");
    int result = capture(api, path, &saved.s);
    if (!*api->stop_request) {
        const char *status = result == -3 ? "SD WRITE FAILED" :
                             result == -2 ? "ALL LOG SLOTS IN USE" :
                             result < 0 ? "FIRMWARE CHECK FAILED" :
                             trace.phase < 5 ? "CAPTURE ENDED EARLY" :
                             (present & (1u << 29)) && (present & (1u << 28)) ? "UART TRACE SAVED" :
                             "TRACE SAVED - CHECK LOG";
        status_screen(api, &saved.s, status, result == -2 ? "" : path,
                      "MENU TO EXIT");
        uint32_t previous = z50_keys(api);
        while (!*api->stop_request) {
            api->tk_dly_tsk(50);
            uint32_t keys = z50_keys(api);
            if ((keys & ~previous) & Z50_MENU) break;
            previous = keys;
        }
    }
    for (unsigned i = 0; i < 60 && !*api->stop_request && (z50_keys(api) & Z50_MENU); i++)
        api->tk_dly_tsk(33);
    z50_osd_restore(api, &saved);
    ui_resume(ui);
    return result;
}
