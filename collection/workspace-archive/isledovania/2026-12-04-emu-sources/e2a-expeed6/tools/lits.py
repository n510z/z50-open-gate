import sys, struct
sys.stdout.reconfigure(encoding='utf-8')
IMG = r"Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin"
BASE = 0x10020000
data = open(IMG, 'rb').read()
for a in (0x102bee14, 0x102bee2c, 0x102bee18, 0x102bee30, 0x102bee10):
    off = a - BASE
    w = struct.unpack('<I', data[off:off+4])[0]
    print(f"{a:08x}: {w:08x}")
