import capstone,re
B=0x10020000
d=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB); md.skipdata=True
win=[]
for i in md.disasm(d[0:0x10500000-B],B):
    win.append(i); win=win[-5:]
    if i.mnemonic=='blx':
        r=i.op_str
        for w in win[:-1]:
            if w.mnemonic in('ldr','ldr.w') and re.match(rf'{r}, \[\w+, #0x4c\]$',w.op_str):
                print(hex(i.address),' | '.join(f'{x.mnemonic} {x.op_str}' for x in win)); break
