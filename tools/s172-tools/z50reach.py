from unicorn import *
from unicorn.arm_const import *
import sys
B=0x10020000
d=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
ENTRY=int(sys.argv[1],16); TGT=[int(x,16) for x in sys.argv[2].split(',')]
REGR=(int(sys.argv[3],16) if len(sys.argv)>3 else 1)
def run(msg,pay):
    mu=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
    mu.mem_map(B,(len(d)+0xfff)&~0xfff); mu.mem_write(B,d)
    mu.mem_map(0xc1800000,0x1200000)
    mu.mem_map(0x80000000,0x10000)
    mu.mem_write(0x80001000,bytes([pay])*16)
    mu.reg_write(UC_ARM_REG_SP,0x8000f000)
    if REGR==1: mu.reg_write(UC_ARM_REG_R0,0x80001000); mu.reg_write(UC_ARM_REG_R1,msg)
    else: mu.reg_write(UC_ARM_REG_R0,msg); mu.reg_write(UC_ARM_REG_R1,0x80001000)
    mu.reg_write(UC_ARM_REG_LR,0x80000101)
    hit=[]
    def hk(uc,a,sz,u):
        if a in TGT: hit.append(a); uc.emu_stop()
    mu.hook_add(UC_HOOK_CODE,hk)
    try: mu.emu_start(ENTRY|1,0x80000100,count=3000)
    except UcError: pass
    return hit
for svc in (0x10,0x15,0x18,0x19,0x1f,0x23,0x2e,0x32,0x37,0x3e):
  for n in list(range(0,0x120)):
    m=0x04000000+(svc<<16)+n
    for pay in (0,1,2,3):
      h=run(m,pay)
      if h: print(hex(m),'pay',pay,[hex(x) for x in h]); break


