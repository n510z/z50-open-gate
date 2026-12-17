from pathlib import Path as P
import struct,hashlib,binascii
from unicorn import *
from unicorn.arm_const import *
from extract_plus import decode
from build_plus import build_app
import json,sys
if sys.flags.optimize: raise SystemExit("Disable -O")
if len(sys.argv)!=2: raise SystemExit("Pass your local EG1630YA.BIN as the only argument")
ya=P(sys.argv[1]).read_bytes()
assert hashlib.sha256(ya).hexdigest()=='9f2e6e8975db9da71ddf1c17e400897c24821709c1e769c7a0ee1841126ba139'
rows=json.loads((P(__file__).resolve().parents[1]/"sensor-modes-s22.json").read_bytes())["modes"]
inputs={"sensor_modes_24.bin":b"".join(struct.pack("<40H",*r["halfwords"]) for r in rows)}
assert hashlib.sha256(inputs["sensor_modes_24.bin"]).hexdigest()=="643ac2f004ce4a2ac992d0981faea20123b6d54edb5c9d132bb78499d5b1a958"
for i,key in enumerate(["0_2","1","3","4_9","5","6","7","8"]):
    inputs["calibration_req"+key+".bin"]=bytes((x+i*23)&255 for x in range(0x5860))
raw,_=build_app("plus")
assert hashlib.sha256(raw).hexdigest()=="e5ef54f37dc456c6fafef6d24c24cb44aa4e4f4a60cc6e94a9a224ace1b3e9bf"
magic,h,ver,n,bss,entry,rel,count,stack,prio,crc,name=struct.unpack_from('<IHHIIIIIIHH16s',raw)
blob=bytearray(raw[h:])
assert magic==0x31414b4e and n==len(blob) and crc==binascii.crc_hqx(blob,0)
base=0xd0200000
for i in range(count):
    off=struct.unpack_from('<I',blob,rel+4*i)[0]
    struct.pack_into('<I',blob,off,base+struct.unpack_from('<I',blob,off)[0])
for case,expect in [('ok',0),('existing',0),('video',-2),('busy',-2),('layout',-2),('stop',-2),('oom',-4),('bad',-5),('short',-6),('open',-6),('torn',-5),('cancel',-5),('full',-3)]:
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
    for a,size in [(0x10020000,0x2000000),(base,0x100000),(0xd0395000,4096),(0xc24df000,4096),(0xc18c0000,4096),(0xc18fa000,4096),(0xc9700000,0x300000)]:u.mem_map(a,size)
    def put(a,n):u.mem_write(a,struct.pack('<I',n))
    def rd(a,n):return bytes(u.mem_read(a,n))
    u.mem_write(0x10020000,ya)
    u.mem_write(base,bytes(blob))
    u.mem_write(0xc18faf48,struct.pack('<III',0xc9700000,0xc9868000,0x80400000))
    u.mem_write(0xc97008d0,inputs['sensor_modes_24.bin'])
    for i,tag in enumerate(['0_2','1','3','4_9','5','6','7','8']):
        u.mem_write(0xc9868000+0xae3c0+i*0x5860,inputs['calibration_req'+tag+'.bin'])
    if case=='bad':put(0xc97008d0+13*80+24,0)
    if case=='layout':put(0xc18faf48,0)
    if case=='busy':put(0xc18c0609,1)
    if case=='stop':put(0xd0395ee4,1)
    api=0x11e17aac
    fn=struct.unpack('<27I',rd(api,108))
    calls={fn[i]&~1:i for i in [2,3,5,7,14,15,17,18,19]}
    state=dict(writes=[],free=0,close=0)
    def service(u,a,size,ctx):
        idx=calls[a]
        x,y,z,t=[u.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        r=0
        if idx==2:r=0 if case=='oom' else base+0x10000
        if idx==3:state['free']+=1
        if idx==4:u.mem_write(x,rd(y,z))
        if idx==5:u.mem_write(x,bytes(y))
        if idx==14:state['path']=rd(y,16).split(b'\0')[0]
        if idx==15:
            exists=case=='full' or case=='existing' and state['path']==b'A:\\SNP00001.LOG'
            if y:
                assert y==0x301 and not exists
                if case!='open':r=0x4390080
            elif exists:r=0x4390080
            put(x+8,42)
        if idx==17:
            assert x==42
            state['writes'].append((state['path'],rd(y,z)))
            put(t,z-int(case=='short'))
        if idx==18:state['close']+=1
        if idx==19:r=int(case=='video')
        u.reg_write(UC_ARM_REG_R0,r)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    copies=[]
    allowed=[(0xc97008d0,1920)]+[(0xc9868000+0xae3c0+i*0x5860,0x5860) for i in range(8)]
    def copying(u,a,size,ctx):
        src,n=u.reg_read(UC_ARM_REG_R1),u.reg_read(UC_ARM_REG_R2)
        if (src,n) in allowed:
            copies.append((src,n))
            if len(copies)==4 and case=='torn':u.mem_write(src,bytes([rd(src,1)[0]^1]))
            if len(copies)==3 and case=='cancel':put(0xd0395ee4,1)
    def unexpected(*args):raise AssertionError('read outside approved sensor regions')
    for start,end in [(0xc18faf50,0xc18faf53),(0xc9700000,0xc97008cf),(0xc9701050,0xc9868000+0xae3c0-1),(0xc9868000+0xae3c0+8*0x5860,0xc99fffff)]:
        u.hook_add(UC_HOOK_MEM_READ,unexpected,begin=start,end=end)
    u.hook_add(UC_HOOK_MEM_WRITE,unexpected,begin=0xc9700000,end=0xc99fffff)
    u.hook_add(UC_HOOK_CODE,copying,begin=fn[4]&~1,end=fn[4]&~1)
    for f in calls:u.hook_add(UC_HOOK_CODE,service,begin=f,end=f)
    u.reg_write(UC_ARM_REG_R0,api)
    u.reg_write(UC_ARM_REG_SP,base+0xe0000)
    u.reg_write(UC_ARM_REG_LR,base+0xf0001)
    u.emu_start(base+entry,base+0xf0000,count=14000000)
    assert u.reg_read(UC_ARM_REG_PC)==base+0xf0000
    assert u.reg_read(UC_ARM_REG_R0)==expect&0xffffffff,case
    if expect==0:
        assert copies==[x for x in allowed for _ in range(2)], copies
        [(path,data)]=state['writes']
        assert path==(b'A:\\SNP00002.LOG' if case=='existing' else b'A:\\SNP00001.LOG')
        assert decode(data)==inputs and state['free']==1
        try:decode(data[:-1]+bytes([data[-1]^1]))
        except ValueError:pass
        else:raise AssertionError
    if expect not in (0,-6) or case=='open':assert not state['writes']
    if case=='full':assert state['close']==99
    if case in ('bad','torn','cancel','short','open'):assert state['free']==1
    print('PASS',case)
