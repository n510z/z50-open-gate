from unicorn import *
from unicorn.arm_const import *
B=0x10020000
d=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
TARGETS={0x101fcfd6:'W(set 2/0 by payload)',0x101fcfc0:'W0(clear)',0x101fcdd0:'?'}
def run(msg):
    mu=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
    mu.mem_map(B,(len(d)+0xfff)&~0xfff); mu.mem_write(B,d)
    mu.mem_map(0x80000000,0x10000)
    sp=0x8000f000; mu.reg_write(UC_ARM_REG_SP,sp)
    mu.reg_write(UC_ARM_REG_R0,msg); mu.reg_write(UC_ARM_REG_R1,0x80001000); mu.reg_write(UC_ARM_REG_R2,4)
    mu.reg_write(UC_ARM_REG_LR,0x80000101)
    hit=[]
    def hk(uc,a,sz,u):
        if a in (0x101fd074,0x101fd076,0x101fd078):
            hit.append(uc.reg_read(UC_ARM_REG_R0)); uc.emu_stop()
        if not (0x101fcd40<=a<0x101fd200): uc.emu_stop()
    mu.hook_add(UC_HOOK_CODE,hk)
    try: mu.emu_start(0x101fcd41,0x80000100,count=400)
    except UcError as e: return 'err'
    return hit
want={0x101fc3e5:'W',0x101fc441:'W0'}
for svc in range(0x10,0x40):
    for n in range(0,0x40):
        m=0x04000000+(svc<<16)+n
        h=run(m)
        if h and h[0] in want: print(hex(m),want[h[0]])
