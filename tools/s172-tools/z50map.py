BASE = 0x10020000
data = open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin', 'rb').read()
t = 0x11391fd0 - BASE
for i in (0, 1, 2, 3, 4, 0xb, 0x24, 0x32):
    r = data[t + i * 24:t + i * 24 + 24]
    op, txl, rxl = r[0], r[1], r[2]
    txm = int.from_bytes(r[4:8], 'little'); rxm = int.from_bytes(r[8:12], 'little')
    tx = data[txm - BASE:txm - BASE + txl]
    rx = data[rxm - BASE:rxm - BASE + rxl]
    print(f'idx {i:#x} op {op:#x} txmap {txm:#x}: {tx.hex(" ")}')
    print(f'            rxmap {rxm:#x}: {rx.hex(" ")}')
