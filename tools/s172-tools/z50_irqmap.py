"""Map all tk_def_int-style registrations 0x101aeea6(intno, isr) in Z50 C2.60 ROM (static)."""
import struct, json, capstone
B=0x10020000; TGT=0x101aeea6
d=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB); md.detail=False
def bl_target(o):
    h1,h2=struct.unpack_from('<HH',d,o)
    if (h1>>11)!=0b11110 or (h2>>14)!=0b11 or not (h2>>12)&1: return None
    s=(h1>>10)&1; imm10=h1&0x3ff; j1=(h2>>13)&1; j2=(h2>>11)&1; imm11=h2&0x7ff
    i1=1-(j1^s); i2=1-(j2^s)
    off=(s<<24)|(i1<<23)|(i2<<22)|(imm10<<12)|(imm11<<1)
    if s: off-=1<<25
    return B+o+4+off
res=[]
for o in range(0,len(d)-4,2):
    if d[o+3]&0xf8 not in (0xf8,0xe8,0xf0) : continue
    if bl_target(o)==TGT:
        a=B+o; ins=list(md.disasm(d[o-16:o+4],a-16))
        intno=None; isr=None
        for i in ins:
            if i.mnemonic.startswith('mov') and i.op_str.startswith('r0, #'): intno=int(i.op_str.split('#')[1],0)
            if i.mnemonic=='ldr' and i.op_str.startswith('r1, [pc'):
                imm=int(i.op_str.split('#')[1].rstrip(']'),0); lit=((i.address+4)&~3)+imm
                isr=struct.unpack_from('<I',d,lit-B)[0]
        res.append(dict(call=hex(a),intno=intno,isr=hex(isr) if isr else None))
res.sort(key=lambda r:(r['intno'] is None, r['intno'] or 0))
for r in res: print(r)
json.dump(res,open(r'C:\Users\user\AppData\Local\Temp\claude\s\906550633262\scratchpad\z50_irqmap.json','w'),indent=1)
