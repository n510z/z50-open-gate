"""Find Thumb code that loads a literal (ldr rX,[pc,#]) equal to given ISR pointers, disassemble context."""
import struct, sys, capstone
B=0x10020000
d=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
def dis(a,n):
    o=a-B
    for i in md.disasm(d[o:o+n],a): print(f'  {i.address:#x}: {i.mnemonic} {i.op_str}')
def lit_users(lit):
    # scan thumb ldr rX,[pc,#imm] (0x48xx) that resolve to lit
    out=[]
    lo=max(0,lit-B-1020-4)
    for o in range(lo, lit-B, 2):
        h=struct.unpack_from('<H',d,o)[0]
        if h>>11==0b01001:
            a=B+o; tgt=((a+4)&~3)+(h&0xff)*4
            if tgt==lit: out.append(a)
    return out
for v in map(lambda x:int(x,16), sys.argv[1:]):
    p=struct.pack('<I',v); i=d.find(p)
    while i!=-1:
        lit=B+i; us=lit_users(lit); print(f'value {v:#x} literal@{lit:#x} users {[hex(u) for u in us]}')
        for u in us: dis(u-24,64)
        i=d.find(p,i+1)
