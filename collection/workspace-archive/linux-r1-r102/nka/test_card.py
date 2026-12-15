"""Smoke test the linked NKA with an in-memory card and mocked file services."""
import struct
import sys
from pathlib import Path
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import *

root = Path(sys.argv[1])
nka = (root/"SNAKE.NKA").read_bytes()
magic, hdr, ver, length, bss, entry, reloc, count = struct.unpack_from("<IHHIIIII", nka)
assert nka[:4] == b"NKA1"
base, api, heap, stubs, stop = 0x100000,0x120000,0x130000,0x140000,0x150000
img = bytearray(nka[hdr:hdr+length])
for i in range(count):
    site, = struct.unpack_from("<I",img,reloc+4*i)
    val, = struct.unpack_from("<I",img,site)
    struct.pack_into("<I",img,site,val+base)
u = Uc(UC_ARCH_ARM,UC_MODE_ARM)
u.mem_map(base,0x60000)
u.mem_map(0x102e3000,4096)
u.mem_write(base,bytes(img))
word = lambda n: struct.pack("<I",n)
names = "version size malloc free memcpy bzero cache_clean_inval cache_clean cache_inval tk_cre_tsk tk_sta_tsk tk_dly_tsk tk_ext_tsk tk_exd_tsk file_path file_open file_read file_write file_close".split()
u.mem_write(api,b"".join(word(1 if i == 0 else 108 if i == 1 else stubs+4*i) for i in range(len(names))))
u.mem_write(stubs,bytes.fromhex("1eff2fe1")*len(names))
read = 0x102e37b8
u.mem_write(read,bytes.fromhex("7047"))
paths, pos = {}, {}
files = {str("A:\\"+str(p.relative_to(root))).upper():p.read_bytes() for p in (root/"Z50LINUX"/"NKATEST").iterdir()}
files[r"A:\Z5LOG000.TXT"] = b"old"
ok = 0x04390080
def hook(u,pc,size,ctx):
    a,b,c,d = (u.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3))
    result = 0
    if pc == read:
        name = paths[a]; chunk = files[name][pos[a]:pos[a]+c]
        if chunk: u.mem_write(b,chunk)
        u.mem_write(d,word(len(chunk))); pos[a] += len(chunk); result = ok
    else:
        op = names[(pc-stubs)//4]
        if op == "malloc": result = heap
        elif op == "bzero": u.mem_write(a,bytes(b))
        elif op == "file_path": paths[a] = bytes(u.mem_read(b,80)).split(b"\0")[0].decode()
        elif op == "file_open":
            if b == 0x301: files[paths[a]] = b""
            pos[a] = 0
            result = ok if paths[a] in files else 0
            u.mem_write(a+8,word(a))
        elif op == "file_write":
            files[paths[a]] = bytes(u.mem_read(b,c)); u.mem_write(d,word(c)); result = ok
    u.reg_write(UC_ARM_REG_R0,result)
u.hook_add(UC_HOOK_CODE,hook,begin=read,end=read)
u.hook_add(UC_HOOK_CODE,hook,begin=stubs,end=stubs+4*(len(names)-1))
for r,v in [(UC_ARM_REG_SP,stop-8),(UC_ARM_REG_LR,stop),(UC_ARM_REG_R0,api)]: u.reg_write(r,v)
u.emu_start(base+entry|1,stop,timeout=60_000_000)
log = files[r"A:\Z5LOG001.TXT"]
assert u.reg_read(UC_ARM_REG_PC)==stop and u.reg_read(UC_ARM_REG_R0)==0
assert files[r"A:\Z5LOG000.TXT"]==b"old" and log.count(b"crc32 ok")==3 and b"diagnostic complete" in log, log
print(log.decode())
