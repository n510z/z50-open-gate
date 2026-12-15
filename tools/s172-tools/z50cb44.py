import capstone,struct,re
B=0x10020000
d=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB); md.skipdata=True
T=0xc180a510
regs={}; win=[]
for i in md.disasm(d[0x10040000-B:0x10500000-B],0x10040000):
    win.append(i); win=win[-8:]
    mn,op=i.mnemonic,i.op_str
    if mn.startswith('pop') or mn in('bx',) : regs={}
    m=re.match(r'(\w+), \[pc, #(0x[0-9a-f]+|\d+)\]$',op)
    if mn in('ldr','ldr.w') and m:
        la=((i.address+4)&~3)+int(m.group(2),0); v=struct.unpack_from('<I',d,la-B)[0]
        regs[m.group(1)]=v; continue
    m=re.match(r'(\w+), #(0x[0-9a-f]+|\d+)$',op)
    if mn in('subs','adds','sub','add','sub.w','add.w') and m and m.group(1) in regs:
        k=int(m.group(2),0); regs[m.group(1)]+= k if mn.startswith('add') else -k; continue
    m=re.match(r'(\w+), \[(\w+), #(0x[0-9a-f]+|\d+)\]$',op)
    if mn in('ldr','ldr.w') and m and m.group(2) in regs and regs[m.group(2)]+int(m.group(3),0)==T:
        print(hex(i.address),' | '.join(f'{x.mnemonic} {x.op_str}' for x in win[-6:]))
    m=re.match(r'(\w+),',op)
    if m and m.group(1) in regs and not mn.startswith(('str','cmp','tst')): regs.pop(m.group(1),None)

