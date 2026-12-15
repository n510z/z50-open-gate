from pathlib import Path
import sys,struct,json,hashlib,binascii,re
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
sys.path.insert(0,r'Z:\proshivka\emulator\tools')
import build_z50 as b
ROOT=Path(__file__).resolve().parent
SOURCE_PATH=ROOT/"reference/EG1630WI.BIN"
BASE=0x10020000
SOURCE_SHA='11e4ec2479de6061ac94127063c8c6be94179c89a8d85e17549bec7c0fddd180'
MAGIC=0x31525455
SLOTS=1280;STRIDE=128;HEADER=128
SITES={0x10053884:'boot clocks entry',0x10053896:'boot IPCLK SET pair 1',0x1005389e:'boot IPCLK SET pair 2',0x100538a6:'boot IPCLK SET pair 3',0x1005392e:'boot mailbox',0x101d9250:'clock/reset clear request',0x101d9288:'clock/reset set request',0x101d95d2:'RAM_PD request',0x103697ca:'USB PHY reset entry',0x10369836:'USB CSFTRST write',0x103698b8:'USB event address write',0x10369966:'USB interrupt enable setup'}
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB);cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
def asm(s,at): return bytes(ks.asm(s,at)[0])
def const(r,n):return f'movw {r},#{n&65535}; movt {r},#{n>>16}; '
def relocate(source,site):
 data=source[site-BASE:site-BASE+8];ins=list(cs.disasm(data,site))
 assert sum(x.size for x in ins)==8,(hex(site),[(i.mnemonic,i.op_str) for i in ins])
 out=''
 for i in ins:
  if '[pc,' in i.op_str:
   assert i.mnemonic=='ldr' and i.op_str.startswith('r'),i.op_str
   r=i.op_str.split(',')[0];off=int(i.op_str.split('#')[1].rstrip(']'),0)
   # Preserve actual literal load, not just the current literal value.
   out+=const(r,((i.address+4)&~3)+off)+f'ldr {r},[{r}];'
  else:
   assert not re.search(r'\b(pc|it)\b',i.op_str) and not i.mnemonic.startswith(('b','cb','it','adr')), (hex(site),i.mnemonic,i.op_str)
   out+=i.mnemonic+' '+i.op_str+';'
 return out

def build(source):
 assert hashlib.sha256(source).hexdigest()==SOURCE_SHA
 assert binascii.crc_hqx(source,0)==0
 start=BASE+len(source)-2;assert start%4==0
 logger_at=start
 tramp_base=start+0x400
 ring_va=(tramp_base+len(SITES)*0x180+0xfff)&~0xfff
 ring=ring_va-0x10000000+0xcc400000
 # Header: magic, reserve count, freeze, version, record size, slots, bytes, physical address.
 header=struct.pack('<8I',MAGIC,0,0,1,STRIDE,SLOTS,HEADER+STRIDE*SLOTS,ring).ljust(HEADER,b'\0')
 log=f'''push.w {{r4-r11,lr}};mov r8,r0;mov r9,r1;mov r10,r2;
 {const('r4',ring)}ldr r0,[r4];{const('r1',MAGIC)}cmp r0,r1;bne done;ldr r0,[r4,#24];{const('r1',HEADER+STRIDE*SLOTS)}cmp r0,r1;bne done;ldr r0,[r4,#8];cmp r0,#0;bne done;
 add.w r11,r4,#4;movs r7,#16;
 retry:ldrex r5,[r11];adds r6,r5,#1;strex r0,r6,[r11];cmp r0,#0;beq reserved;
 subs r7,#1;bne retry;b done;
 reserved:cmp r5,#256;blo slot;
 sub.w r5,r5,#256;ubfx r5,r5,#0,#10;add.w r5,r5,#256;
 slot:add.w r4,r4,#128;add.w r4,r4,r5,lsl #7;
 movs r0,#0;str r0,[r4];str r8,[r4,#4];str r10,[r4,#8];
 mvn r0,#0;str r0,[r4,#12];
 add.w r1,r4,#16;movs r2,#14;
 copy:ldr r0,[r9],#4;str r0,[r1],#4;subs r2,#1;bne copy;
 str r9,[r4,#72];movs r0,#0;str r0,[r4,#76];
 {const('r3',0x04281000)}
 '''
 for j,off in enumerate((0x28,0x30,0x38,0x3c,0x40,0x44,0x48,0x4c,0x58,0x5c)):
  log+=f'ldr r0,[r3,#{off}];str r0,[r4,#{80+4*j}];'
 # Read event address only immediately after native event-buffer writes, not early boot.
 log+=const('r0',0x103698b9)+'cmp r8,r0;bne noadr;'+const('r0',0x2aa0c400)+'ldr r0,[r0];str r0,[r4,#120];b commit;noadr:movs r0,#0;str r0,[r4,#120];commit:movs r0,#0;str r0,[r4,#124];dmb sy;str r6,[r4];done:pop.w {r4-r11,pc};'
 code=asm(log,logger_at);assert len(code)<0x400
 payload=bytearray(code.ljust(ring_va-start,b'\0'))
 edits=[];hooks=[]
 for idx,(site,name) in enumerate(SITES.items()):
  at=tramp_base+idx*0x180
  def capture(tag):
   return 'push.w {r0-r12,lr};mrs r3,cpsr;push {r3,r4};'+const('r0',tag)+f'add r1,sp,#8;mov r2,r3;bl #{logger_at};pop {{r3,r4}};msr APSR_nzcvq,r3;pop.w {{r0-r12,lr}};'
  t=capture(site)+relocate(source,site)
  if site==0x103698b8:t+=capture(site|1)
  raw=asm(t,at)
  tail=at+len(raw)
  raw+=asm(f'ldr.w pc,[pc,#{tail%4}]',tail)+struct.pack('<I',(site+8)|1)
  assert len(raw)<=0x180
  payload[at-start:at-start+len(raw)]=raw
  jump=asm(f'ldr.w pc,[pc,#{site%4}]',site)+struct.pack('<I',at|1);assert len(jump)==8
  original=source[site-BASE:site-BASE+8]
  edits.append(b.Edit(site-BASE,original,jump,name))
  hooks.append(dict(site=hex(site),name=name,trampoline=hex(at),size=len(raw),original=original.hex()))
 payload+=header+bytes(STRIDE*SLOTS)
 out,report=b.apply_patch(source,edits,payload,expected_sha256=SOURCE_SHA,base=BASE,capacity=0x2000000)
 report.update(name='USBTRACE1',camera_verified=False,ring_va=hex(ring_va),ring_pa=hex(ring),ring_bytes=HEADER+STRIDE*SLOTS,hooks=hooks,source='S148 EG1630WI.BIN',record_layout='commit,site,cpsr,cpu_unknown_ffffffff,r0-r12,lr,sp,reserved,sysctl[28,30,38,3c,40,44,48,4c,58,5c],event_address(post-only),reserved')
 return out,report
if __name__=='__main__':
 out,report=build(SOURCE_PATH.read_bytes())
 dest=ROOT/'out';dest.mkdir(exist_ok=True)
 (dest/'EG1630XU.BIN').write_bytes(out)
 (dest/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 print(json.dumps(report,indent=2))
