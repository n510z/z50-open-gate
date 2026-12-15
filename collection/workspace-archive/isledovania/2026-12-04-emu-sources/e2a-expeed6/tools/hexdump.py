import sys, struct
sys.stdout.reconfigure(encoding='utf-8')
IMG = r"Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin"
BASE = 0x10020000
data = open(IMG, 'rb').read()
a = 0x104d5636; n = 0x48
off = a - BASE
chunk = data[off:off+n]
for j in range(0, n, 16):
    row = chunk[j:j+16]
    print(f"{a+j:08x}: " + ' '.join(f"{b:02x}" for b in row))
