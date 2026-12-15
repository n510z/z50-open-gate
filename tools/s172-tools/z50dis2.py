import sys, capstone
BASE = 0x10020000
data = open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin', 'rb').read()
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB); md.skipdata = True
for arg in sys.argv[1:]:
    a, n = arg.split(':')
    a = int(a, 16) & ~1; n = int(n, 16)
    print(f'=== {a:#x} +{n:#x}')
    off = a - BASE
    for i in md.disasm(data[off:off + n], a):
        extra = ''
        if i.mnemonic.startswith('ldr') and '[pc' in i.op_str:
            try:
                imm = int(i.op_str.split('#')[-1].rstrip(']'), 0)
                la = ((i.address + 4) & ~3) + imm
                extra = f'   ; ={int.from_bytes(data[la-BASE:la-BASE+4], "little"):#x}'
            except Exception:
                pass
        print(f'{i.address:#x}: {i.mnemonic:8s} {i.op_str}{extra}')
