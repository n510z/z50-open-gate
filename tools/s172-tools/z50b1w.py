import re,sys
L=open(sys.argv[1],encoding='utf-8-sig').read().splitlines()
ins=[]
for l in L:
    m=re.match(r'(0x[0-9a-f]+): (\S+)\s+(.*)',l.strip())
    if m: ins.append((int(m.group(1),16),m.group(2),m.group(3)))
for i,(a,mn,op) in enumerate(ins):
    m=re.match(r'(r\d+|sb|sl|fp|ip|r8|r7), \[pc, #0x[0-9a-f]+\]\s+;\s*=(0x[0-9a-f]+)',op)
    if not m or mn not in('ldr','ldr.w'): continue
    reg=m.group(1); base=int(m.group(2),16)
    if not (0xc23878c8<=base<=0xc23879b1): continue
    off=0
    for j in range(i+1,min(i+40,len(ins))):
        b,mn2,op2=ins[j]
        mm=re.match(rf'{reg}, (#0x[0-9a-f]+|#\d+)$',op2)
        if mn2 in('adds','add.w','add') and mm: off+=int(mm.group(1)[1:],0); continue
        if mn2 in('subs','sub.w','sub') and mm: off-=int(mm.group(1)[1:],0); continue
        if re.match(rf'{reg}, ',op2) and not mn2.startswith(('str','cmp','tst')): break
        ms=re.match(rf'(r\d+|sb|sl|fp|ip|lr), \[{reg}(?:, #(0x[0-9a-f]+|\d+))?\]',op2)
        if mn2.startswith('str') and ms:
            o=int(ms.group(2),0) if ms.group(2) else 0
            if base+off+o in (0xc23879b0,0xc23879ac,0xc23879ae,0xc23879b1) and not (mn2.startswith('strb') and base+off+o!=0xc23879b1):
                ctx=' | '.join(f'{x[1]} {x[2]}' for x in ins[max(0,j-4):j+1])
                print(hex(b), ctx)
