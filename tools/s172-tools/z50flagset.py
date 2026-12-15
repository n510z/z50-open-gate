import capstone,sys,struct,re
B=0x10020000
d=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB); md.skipdata=True
SET={0x10173180:0,0x10172e60:0x20}
want=int(sys.argv[1],16)
prev=[]
for i in md.disasm(d[0:0x10560000-B],B):
    if i.mnemonic in('bl','b.w','b') and i.op_str.startswith('#') and int(i.op_str[1:],16) in SET:
        r0=None; r1=None; adj=0
        for p in reversed(prev[-7:]):
            s=p.op_str
            if r1 is None and s.startswith('r1, #') and p.mnemonic in('movs','mov.w','mov','movw'): r1=int(s.split('#')[1],0)
            if r0 is None:
                m=re.match(r'r0, r0, #(0x[0-9a-f]+|\d+)$',s) or re.match(r'r0, #(0x[0-9a-f]+|\d+)$',s)
                if p.mnemonic in('adds','add','add.w','addw') and m: adj+=int(m.group(1),0); continue
                if p.mnemonic in('subs','sub','sub.w','subw') and m: adj-=int(m.group(1),0); continue
                if p.mnemonic=='ldr' and s.startswith('r0, [pc'):
                    imm=int(s.split('#')[-1].rstrip(']'),0); la=((p.address+4)&~3)+imm
                    r0=struct.unpack_from('<I',d,la-B)[0]+adj
        if r0 is not None and (r0+SET[int(i.op_str[1:],16)])==want:
            print(hex(i.address), i.op_str, 'r1=',hex(r1) if r1 is not None else '?')
    prev.append(i); prev=prev[-8:]
