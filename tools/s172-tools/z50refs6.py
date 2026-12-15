import sys, capstone
BASE = 0x10020000
data = open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin', 'rb').read()
target = int(sys.argv[1], 16)
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
md.skipdata = True
prev = []
for i in md.disasm(data[lo - BASE:hi - BASE], lo):
    if i.mnemonic in ('bl', 'blx', 'b.w', 'b') and i.op_str == f'#{target:#x}':
        ctx = '; '.join(f'{p.mnemonic} {p.op_str}' for p in prev[-6:])
        print(f'{i.address:#x}: {ctx}')
    prev.append(i)
    if len(prev) > 7:
        prev.pop(0)


