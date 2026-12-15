from pathlib import Path
import json,struct,sys
from unicorn import UC_HOOK_MEM_WRITE
sys.path.insert(0,r'Z:\proshivka\линукс\sapp\session-2026-11-22')
import test_usbclk as fx
root=Path(__file__).resolve().parent;m=json.loads((root/'out/manifest.json').read_text())
pa=int(m['ring_pa'],16);va=int(m['ring_va'],16);fw=(root/'out/EG1630XU.BIN').read_bytes();app=(root/'out/SNAKE.NKA').read_bytes()
for mode in ('ok','wrong-firmware','bad-header','busy'):
 t=fx.ClkMachine(app,press='menu');u=t.u
 u.mem_map(0x10053000,0x1000)
 if mode!='wrong-firmware':u.mem_write(0x10053884,bytes.fromhex(m['edits'][0]['replacement_hex']))
 if mode!='wrong-firmware':
  u.mem_map(pa&~0xfff,0x30000);u.mem_write(pa,fw[va-0x10020000:])
  if mode=='bad-header':u.mem_write(pa,b'BAD!')
 writes=[]
 u.hook_add(UC_HOOK_MEM_WRITE,lambda uc,ac,a,n,v,d:writes.append((a,v)),begin=pa,end=pa+m['ring_bytes']-1)
 if mode=='busy':t.busy=True
 result=t.run()
 if mode=='ok':
  assert result==0x600d
  data=t.card['A:\\USBTRC.BIN'];assert len(data)==m['ring_bytes']
  assert struct.unpack_from('<I',data,8)[0]==1
 else:assert result in (-1,-2,0xffffffff,0xfffffffe),result;assert t.card=={}
 assert writes==([(pa+8,1)] if mode in ('ok','busy') else []),writes
 print('PASS collector',mode)
