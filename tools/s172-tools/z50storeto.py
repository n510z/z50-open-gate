import capstone,struct,re
B=0x10020000
d=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB); md.skipdata=True
md.detail=False
TARGET=0xc23879b1
regs={}
cnt=0
for i in md.disasm(d[0:0x10560000-B],B):
    mn,op=i.mnemonic,i.op_str
    if mn in('push','pop','bx','b','b.w','bl','blx') or mn.startswith(('pop','b')) and not mn.startswith('bic'):
        if mn in('bl','blx','bx') or mn.startswith('pop'): regs={}
        if mn in('b','b.w'): regs={}
        continue
    m=re.match(r'(\w+), \[pc, #(0x[0-9a-f]+|\d+)\]$',op)
    if mn in('ldr','ldr.w') and m:
        la=((i.address+4)&~3)+int(m.group(2),0)
        if B<=la<B+len(d)-4:
            v=struct.unpack_from('<I',d,la-B)[0]
            if 0xc2387000<=v<=0xc2387a00: regs[m.group(1)]=v; continue
        regs.pop(m.group(1),None); continue
    m=re.match(r'(\w+), (\w+), #(0x[0-9a-f]+|\d+)$',op)
    if mn in('adds','add','add.w','addw','subs','sub','sub.w','subw') and m and m.group(2) in regs:
        k=int(m.group(3),0); regs[m.group(1)]=regs[m.group(2)]+(k if mn.startswith('add') else -k); continue
    m=re.match(r'(\w+), #(0x[0-9a-f]+|\d+)$',op)
    if mn in('adds','add','add.w','addw','subs','sub','sub.w','subw') and m and m.group(1) in regs:
        k=int(m.group(2),0); regs[m.group(1)]+= (k if mn.startswith('add') else -k); continue
    m=re.match(r'(\w+), (\w+)$',op)
    if mn=='mov' and m:
        if m.group(2) in regs: regs[m.group(1)]=regs[m.group(2)]
        else: regs.pop(m.group(1),None)
        continue
    m=re.match(r'(\w+), \[(\w+)(?:, #(0x[0-9a-f]+|\d+))?\]',op)
    if mn.startswith('str') and m and m.group(2) in regs:
        a=regs[m.group(2)]+(int(m.group(3),0) if m.group(3) else 0)
        size=1 if mn.startswith('strb') else 2 if mn.startswith('strh') else 8 if mn.startswith('strd') else 4
        if a<=TARGET<a+size: print(hex(i.address),mn,op,'addr',hex(a))
        continue
    m=re.match(r'(\w+),',op)
    if m and not mn.startswith(('str','cmp','tst','cmn')): regs.pop(m.group(1),None)
