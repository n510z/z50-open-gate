import sys, capstone, re
BASE=0x10020000
d=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
end=0x10560000-BASE
md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB)
pats=[re.compile(p) for p in sys.argv[1:]]
off=0
seen=set()
while off<end:
    n=0
    for ins in md.disasm(d[off:min(end,off+0x10000)],BASE+off):
        s=ins.mnemonic+' '+ins.op_str
        if any(p.search(s) for p in pats) and ins.address not in seen:
            seen.add(ins.address); print(hex(ins.address), s)
        n=ins.address+ins.size-BASE
    off = n+2 if n>off else off+2
