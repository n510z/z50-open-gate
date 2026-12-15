import sys
sys.stdout.reconfigure(encoding='utf-8')
from capstone import *
IMG = r"Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin"
BASE = 0x10020000
data = open(IMG, 'rb').read()
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
start = int(sys.argv[1],16); n = int(sys.argv[2])
off = start - BASE
cnt=0
for i in md.disasm(data[off:off+n*4+256], start):
    print(f"{i.address:08x}: {i.mnemonic:8s} {i.op_str}")
    cnt+=1
    if cnt>=n: break
