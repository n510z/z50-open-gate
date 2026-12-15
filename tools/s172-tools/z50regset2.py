import capstone,sys
B=0x10020000
d=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB); md.skipdata=True
lo,hi=int(sys.argv[1],16),int(sys.argv[2],16)
tg={int(x,16) for x in sys.argv[3:]}
prev=[]
for i in md.disasm(d[lo-B:hi-B],lo):
    if i.mnemonic in('bl','b.w','b') and i.op_str.startswith('#') and int(i.op_str[1:],16) in tg:
        r1=[p for p in prev if p.op_str.startswith('r1,')]
        imm = r1 and '#' in r1[-1].op_str and 'r' not in r1[-1].op_str.split('#')[0][3:]
        if True:
            print(hex(i.address), i.mnemonic, i.op_str, ' || ', ' ; '.join(f'{p.mnemonic} {p.op_str}' for p in prev[-6:]))
    prev.append(i); prev=prev[-8:]
