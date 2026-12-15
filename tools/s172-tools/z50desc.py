import capstone,struct,re
B=0x10020000
d=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB)
calls={0x101f65f4:0x101f659a,0x101fb048:0x101fb02c,0x102041d2:0x102041a8,0x10204c68:0x10204bdc,0x102052e4:0x102052ba,0x102056fe:0x102056f0,0x102057dc:0x102057b2,0x1020605e:0x10206048}
for c,f in calls.items():
    regs={}
    for i in md.disasm(d[f-B:c+4-B],f):
        m=re.match(r'(\w+), \[pc, #(0x[0-9a-f]+|\d+)\]',i.op_str)
        if i.mnemonic.startswith('ldr') and m and not i.mnemonic.startswith('ldrd'):
            la=((i.address+4)&~3)+int(m.group(2),0); regs[m.group(1)]=struct.unpack_from('<I',d,la-B)[0]; continue
        m=re.match(r'(\w+), #(0x[0-9a-f]+|\d+)$',i.op_str)
        if i.mnemonic in('subs','sub') and m and m.group(1) in regs: regs[m.group(1)]-=int(m.group(2),0); continue
        m=re.match(r'r0, r1, \[(\w+), #(0x[0-9a-f]+)\]',i.op_str)
        if i.mnemonic=='ldrd' and m and m.group(1) in regs:
            a=regs[m.group(1)]+int(m.group(2),16); last=a
    try:
        v=d[last-B:last-B+8]; print(hex(c),'desc@',hex(last),v.hex(), 'mask=0x%04x flag=%d'%(struct.unpack_from('<H',v)[0],v[2]))
    except Exception as e: print(hex(c),'?',e)
