"""Find Thumb `ldr rX,[pc,#imm]` loads of given literal values in the EG code region."""
import sys, struct, capstone
BASE = 0x10020000
data = open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin', 'rb').read()
vals = [int(v, 16) for v in sys.argv[1:]]
pools = {}
for v in vals:
    i = -1
    while True:
        i = data.find(struct.pack('<I', v), i + 1)
        if i < 0:
            break
        if i % 4 == 0:
            pools[BASE + i] = v
print('literal words:', {hex(k): hex(v) for k, v in pools.items()})
# brute: every halfword that is ldr literal (T1: 0100 1xxx) pointing at a pool word
for off in range(0, min(len(data), 0x10560000 - BASE), 2):
    hw = data[off] | data[off + 1] << 8
    if hw >> 11 == 0b01001:
        a = BASE + off
        la = ((a + 4) & ~3) + (hw & 0xff) * 4
        if la in pools:
            print(f'{a:#x}: ldr r{(hw >> 8) & 7}, ={pools[la]:#x}')
    elif hw & 0xff7f == 0xf85f and off + 3 < len(data):  # ldr.w rt,[pc,#+/-imm12]
        hw2 = data[off + 2] | data[off + 3] << 8
        a = BASE + off
        imm = hw2 & 0xfff
        la = ((a + 4) & ~3) + (imm if hw & 0x80 else -imm)
        if la in pools:
            print(f'{a:#x}: ldr.w r{hw2 >> 12}, ={pools[la]:#x}')
