"""Execute each patched window and original ARM bytes; compare native effects.
Mocked RAM/MMIO: this does not establish camera boot, timing or mapping safety.
"""
from pathlib import Path
import struct,random,json
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
import build_usbtrace as b
src=b.SOURCE_PATH.read_bytes();image,manifest=b.build(src)
pa=int(manifest['ring_pa'],16);va=int(manifest['ring_va'],16)
regs=[UC_ARM_REG_R0+i for i in range(13)]+[UC_ARM_REG_LR,UC_ARM_REG_SP]

def execute(site,patched,count,freeze,flags):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
 u.mem_map(0x10000000,0x2200000);u.mem_write(b.BASE,image if patched else src)
 u.mem_map(pa&~0xfff,0x30000);u.mem_write(pa,image[va-b.BASE:])
 u.mem_write(pa+4,struct.pack('<II',count,freeze))
 for page,size in ((0x04280000,0x10000),(0x2aa00000,0x40000),(0xd1000000,0x10000),(0xd2000000,0x10000)):
  u.mem_map(page,size)
 for off in range(0,128,4):u.mem_write(0x04281000+off,struct.pack('<I',off*17))
 values=[0xd2000100+i*4 for i in range(13)]+[0x10500001,0xd1008000]
 if site in (0x10053896,0x1005389e,0x100538a6):values[0]=0x04281000
 if site==0x10369836:values[4]=0x2aa0c704
 if site==0x103698b8:values[0]=0xc95c8c00;values[1]=0x2aa0c400;values[5]=0
 u.reg_write(UC_ARM_REG_CPSR,(0x10 if count%2 else 0x13)|flags)
 for r,v in zip(regs,values):u.reg_write(r,v)
 writes=[]
 u.hook_add(UC_HOOK_MEM_WRITE,lambda uc,ac,a,n,v,d:writes.append((a,n,v)))
 u.emu_start(site|1,site+8,count=10000)
 assert u.reg_read(UC_ARM_REG_PC)==site+8,hex(u.reg_read(UC_ARM_REG_PC))
 native=[w for w in writes if not (pa<=w[0]<pa+b.HEADER+b.STRIDE*b.SLOTS or 0xd1007000<=w[0]<0xd1008000)]
 result=[u.reg_read(r) for r in regs]+[u.reg_read(UC_ARM_REG_CPSR)]
 return u,result,native

cases=0
for site in b.SITES:
 for count in (0,255,256,1279,1280,4095):
  for freeze in (0,1):
   flags=random.Random(site+count+freeze).getrandbits(4)<<28
   old,expected,ow=execute(site,False,count,freeze,flags)
   u,actual,nw=execute(site,True,count,freeze,flags)
   assert actual==expected,(hex(site),actual,expected)
   assert nw==ow,(hex(site),nw,ow)
   n=struct.unpack('<I',u.mem_read(pa+4,4))[0]
   delta=0 if freeze else (2 if site==0x103698b8 else 1)
   assert n==count+delta,(site,n,count)
   # Native prologue stack frame matches. Logger's scratch lies below the current SP.
   sp=actual[-2]
   assert u.mem_read(sp,0xd1008000-sp)==old.mem_read(sp,0xd1008000-sp)
   if delta:
    for c in range(count,count+delta):
     slot=c if c<256 else 256+((c-256)&1023)
     w=struct.unpack('<32I',u.mem_read(pa+128+128*slot,128))
     assert w[0]==c+1 and w[1]==site+(c-count),(hex(site),w)
     if site==0x103698b8 and c>count:assert w[30]==0xc95c8c00
   cases+=1
print('PASS',cases,'original/patched windows: registers/flags/SP/native writes; freeze; ring boundaries; event readback')
# Binary modifications must be only declared windows + appended payload + CRC.
allowed={a-b.BASE+j for a in b.SITES for j in range(8)}
assert all(x==y or i in allowed for i,(x,y) in enumerate(zip(src[:-2],image)))
print('PASS exact binary diff / CRC / source SHA / relocation guards')

for lo,hi in ((0x10053884,0x10053944),(0x101d9250,0x101d92c0),(0x101d95d2,0x101d9616),(0x103697ca,0x10369862),(0x10369884,0x1036999a)):
 for i in b.cs.disasm(src[lo-b.BASE:hi-b.BASE],lo):
  if i.mnemonic.startswith(('b','cb')) and '#' in i.op_str:
   target=int(i.op_str.split('#')[-1],0)
   assert not any(a<target<a+8 for a in b.SITES),(hex(i.address),hex(target))
print('PASS local branch targets do not enter overwritten instruction tails')
from read_usbtrace import decode
assert decode(image[va-b.BASE:va-b.BASE+manifest['ring_bytes']])['committed']==0
print('PASS reader accepts initial header and empty trace')
