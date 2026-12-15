"""Decode committed USBTRACE1 records. Firmware hooks are sampled points, not a full bus trace."""
from pathlib import Path
import struct,json,sys
OFFSETS=(0x28,0x30,0x38,0x3c,0x40,0x44,0x48,0x4c,0x58,0x5c)
def decode(data):
 if len(data)!=128+128*1280:raise ValueError('Wrong trace size')
 h=struct.unpack_from('<8I',data)
 if h[0]!=0x31525455 or h[3:7]!=(1,128,1280,len(data)):raise ValueError('Wrong header')
 records=[];partial=[]
 for slot in range(1280):
  w=struct.unpack_from('<32I',data,128+slot*128)
  if not w[0]:continue
  count=w[0]-1;expected=count if count<256 else 256+((count-256)&1023)
  if w[0]>h[1] or expected!=slot:partial.append(slot);continue
  records.append(dict(sequence=w[0],site=hex(w[1]),cpsr=hex(w[2]),mpidr=hex(w[3]),
    registers={f'r{i}':hex(w[4+i]) for i in range(13)},lr=hex(w[17]),sp=hex(w[18]),
    sysctl={hex(0x04281000+off):hex(w[20+i]) for i,off in enumerate(OFFSETS)},
    event_address=hex(w[30]) if w[1]==0x103698b9 else None))
 records.sort(key=lambda r:r['sequence'])
 return dict(reserved=h[1],frozen=bool(h[2]),committed=len(records),retention='first 256 plus last 1024 records; not every MMIO write',invalid_slots=partial,records=records)
def main(path):
 p=Path(path);result=decode(p.read_bytes());p.with_suffix('.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
 lines=[f"USBTRACE1: reserved={result['reserved']} committed={result['committed']} frozen={result['frozen']}",result['retention']]
 old={}
 for r in result['records']:
  regs=r['registers'];lines.append(f"#{r['sequence']} site={r['site']} LR={r['lr']} CPU={r['mpidr']} r0={regs['r0']} r1={regs['r1']} r2={regs['r2']}")
  changes={a:v for a,v in r['sysctl'].items() if old.get(a)!=v}
  if changes:lines.append('  sysctl '+ ' '.join(f'{a}={v}' for a,v in changes.items()))
  if r['event_address'] is not None:lines.append('  GEVNTADR after native write='+r['event_address'])
  old=r['sysctl']
 p.with_suffix('.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8');print('\n'.join(lines[:20]))
if __name__=='__main__':main(sys.argv[1])
