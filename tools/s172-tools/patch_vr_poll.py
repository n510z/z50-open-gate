from pathlib import Path
p = Path(r'Z:\proshivka\emulator\emulator\prepare_z50.py')
s = open(p, encoding='utf-8', newline='').read().replace('\r\n', '\n')
edits = [
(r'''    if (lv_start_ack && valid) {
        /* Only ACK the StartLV setup sub-commands (0xb1 write, 0xa2 read);
         * do NOT ACK 0xb0/0xa0 VR-motor polling loop without a real VR state
         * machine, otherwise 8 zero-status 0xa0 polls trigger cmd=11 reset. */
        bool ch10_c1 = tx[0] == 10 && length == 151 && tx[8] == 1 && tx[16] <= 128 &&
            (tx[24] == 0xb1 || tx[24] == 0xa2);''',
r'''    /* S172 second opt-in Z50_EXMCU_LV_VR_POLL=1 (requires LV_START_ACK): also
     * completes ch10 0xb0 (write, idx 0x0b/0x32), 0xa0/0xa5/0xa6 reads (chk=1:
     * byte at rxmap 0xb9 = additive sum + 1, parser 0x1008d0fa) and transport
     * cmd 11 (op 0xe0, idx 0x24, chk=2: byte at rxmap 0xba must echo the op,
     * 0x1008d17c). 0xa0 payload = Z50_EXMCU_LV_A0 (hex, regs 0x13..0x22,
     * 0x2a..0x2e as in rxmap 0x11391e32), default all-zero. Transport only:
     * no VR/aperture/shutter motion is modeled. */
    static int lv_vr_poll = -1;
    if (lv_vr_poll < 0) {
        const char *enabled = getenv("Z50_EXMCU_LV_VR_POLL");
        lv_vr_poll = enabled && !strcmp(enabled, "1");
        if (lv_vr_poll) {
            fprintf(stderr, "Z50_EXMCU_LV_VR_POLL_MODEL ops=b0,a0,a5,a6,e0 source=eg_table_0x11391fd0 hypothesis=1\\n");
        }
    }
    if (lv_start_ack && lv_vr_poll && valid && tx[0] == 10 && tx[8] != 1 && tx[8] != 0x54) {
        fprintf(stderr, "Z50_EXMCU_LV_CH10_OTHER command=%u length=%u b16=0x%02x b24=0x%02x b25=0x%02x\\n",
                tx[8], length, tx[16], tx[24], tx[25]);
    }
    if (lv_start_ack && valid) {
        /* Without LV_VR_POLL only the StartLV setup sub-commands (0xb1 write,
         * 0xa2 read) are completed. */
        bool vr_op = lv_vr_poll && (tx[24] == 0xb0 || tx[24] == 0xa0 ||
                                    tx[24] == 0xa5 || tx[24] == 0xa6);
        bool ch10_c1 = tx[0] == 10 && length == 151 && tx[8] == 1 && tx[16] <= 128 &&
            (tx[24] == 0xb1 || tx[24] == 0xa2 || vr_op);
        bool ch10_e0 = lv_vr_poll && tx[0] == 10 && tx[8] == 11;'''),
('        if (ch10_c1 || ch10_54 || ch13_lv) {', '        if (ch10_c1 || ch10_54 || ch13_lv || ch10_e0) {'),
(r'''                if (ch10_c1) {
                    unsigned rx_len = tx[16];
                    stw_le_p(rx + 2, 8 + rx_len);
                    rx[8] = 2;
                    if (rx_len >= 1) {
                        rx[8 + 8 + rx_len - 1] = 1; /* additive checksum+1 over zero payload */
                    }
                } else if (ch10_54) {''',
r'''                if (ch10_e0) {
                    stw_le_p(rx + 2, 9);
                    rx[8] = 12;
                    rx[16] = 0xe0; /* chk=2 echo of table op */
                } else if (ch10_c1) {
                    unsigned rx_len = tx[16];
                    stw_le_p(rx + 2, 8 + rx_len);
                    rx[8] = 2;
                    const char *a0 = tx[24] == 0xa0 ? getenv("Z50_EXMCU_LV_A0") : NULL;
                    for (unsigned i = 0; a0 && i + 1 < rx_len && a0[2 * i] && a0[2 * i + 1]; i++) {
                        unsigned byte;
                        if (sscanf(a0 + 2 * i, "%2x", &byte) != 1) { break; }
                        rx[16 + i] = byte;
                    }
                    if (rx_len >= 1) {
                        uint8_t sum = 1; /* additive checksum+1 over payload */
                        for (unsigned i = 0; i + 1 < rx_len; i++) { sum += rx[16 + i]; }
                        rx[16 + rx_len - 1] = sum;
                    }
                } else if (ch10_54) {'''),
]
for old, new in edits:
    assert s.count(old) == 1, old[:60]
    s = s.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched')

