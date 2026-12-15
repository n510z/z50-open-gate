import capstone,re
B=0x10020000
d=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB); md.skipdata=True
win=[]
for i in md.disasm(d[0:0x10500000-B],B):
    win.append(i); win=win[-6:]
    if i.mnemonic=='blx' and len(win)>=3:
        r=i.op_str
        for j in range(len(win)-2,-1,-1):
            w=win[j]
            m=re.match(rf'{r}, \[(\w+), #0x48\]$',w.op_str)
            if w.mnemonic in('ldr','ldr.w') and m:
                v=m.group(1)
                if any(x.mnemonic in('ldr','ldr.w') and re.match(rf'{v}, \[\w+\]$',x.op_str) for x in win[:j]):
                    print(hex(i.address),' | '.join(f'{x.mnemonic} {x.op_str}' for x in win))
                break
