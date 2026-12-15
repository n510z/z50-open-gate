import sys
sys.stdout.reconfigure(encoding='utf-8')
from capstone import *
IMG = r"Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin"
BASE = 0x10020000
data = open(IMG, 'rb').read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)  # ARM state (image is ARM/Thumb mixed; functions at 0x102b.. are ARM per Ghidra export)
md.detail = False
def dis(addr, n=90, mode='arm'):
    off = addr - BASE
    if mode == 'thumb':
        md.mode = CS_MODE_THUMB
    else:
        md.mode = CS_MODE_ARM
    cnt = 0
    for i in md.disasm(data[off:off+n*4+64], addr):
        print(f"{i.address:08x}: {i.mnemonic:8s} {i.op_str}")
        cnt += 1
        if cnt >= n: break
what = sys.argv[1]
if what == 'irq':
    dis(0x102bed12, 12)
elif what == 'irqt':  # maybe thumb
    dis(0x102bed12, 12, 'thumb')
elif what == 'nal':
    # parse loop inside 104d5356 (ARM); start a bit before the loop
    dis(0x104d55a0, 120)
