"""Exercise the stock diagnostic's fullscreen capture, visible SD failure and MENU exit in Unicorn."""
import struct
import sys
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_INTR
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R12, UC_ARM_REG_PC

app, api, stubs = 0xc8000000, 0xc7000000, 0xc7100000
lcd, color, alpha, heap = 0x20144000, 0xc9000000, 0xc9200000, 0xca000000
keys, stop, finish = api+0x400, api+0x500, stubs+0xf00
nka = Path(sys.argv[1]).read_bytes()
magic, header, version, size, bss, entry, reloc, count = struct.unpack_from('<IHHIIIII', nka)
assert nka[:4] == b'NKA1'
image = bytearray(nka[header:header+size])
for i in range(count):
    site, = struct.unpack_from('<I', image, reloc+4*i)
    address, = struct.unpack_from('<I', image, site)
    struct.pack_into('<I', image, site, address+app)

u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
u.mem_map(0xc0000000, 0x10000000)
u.mem_map(lcd, 0x4000)
u.mem_write(app, bytes(image))
def word(address, value):
    u.mem_write(address, struct.pack('<I',value))
for offset, value in ((0x2110,1),(0x2200,6),(0x2204,480<<16|720),(0x2440,color),
                      (0x24c0,alpha),(0x2500,1440),(0x2540,720)):
    word(lcd+offset, value)
fields = ('version size malloc free memcpy bzero cache_clean_inval cache_clean cache_inval '
          'tk_cre_tsk tk_sta_tsk tk_dly_tsk tk_ext_tsk tk_exd_tsk file_path file_open '
          'file_read file_write file_close settings_get buttons disp_lcd keymap keymap_count '
          'log stop_request touch').split()
values = dict(version=1,size=4*len(fields),buttons=keys,disp_lcd=lcd,stop_request=stop)
functions = {}
for i, name in enumerate(fields):
    address = stubs+16*i
    word(api+4*i,values.get(name,address))
    word(address,0xe12fff1e)
    functions[address] = name
success = '--success' in sys.argv
table = 0xc1000000
word(0xc18fff98,table)
for index,name in enumerate(('APPIDLE','APPMENU','APPPLAY','APPLV','APPMSG','APPTHUMB')):
    word(table+index*0xd8+8,index+1)
    u.mem_write(table+index*0xd8+0xcc, name.encode()+bytes(1))
calls = []
def svc(mu, interrupt, data):
    calls.append((mu.reg_read(UC_ARM_REG_R12), mu.reg_read(UC_ARM_REG_R0)))
    mu.reg_write(UC_ARM_REG_R0,0)
u.hook_add(UC_HOOK_INTR,svc)
original = bytes([0x36])*(1440*480)
old_alpha = bytes([17])*(720*480)
u.mem_write(color,original)
u.mem_write(alpha,old_alpha)
phases = []
clock_ms = 0
if success:
    for base,length in [(0x10036000,0x1000),(0x102e7000,0x1000),(0x04250000,0x1000),(0x04280000,0x3000)]:
        u.mem_map(base,length)
    word(0x04280088,0x44)
    for address,signature in [(0x102e77b0,0x000cb510),(0x102e762c,0x7800b508),(0x102e77f8,0x4ad7b51c)]:
        word(address,signature)
    def stock(mu,address,size,data):
        if address==0x10036174:
            word(mu.reg_read(UC_ARM_REG_R0)+4,clock_ms)
        mu.reg_write(UC_ARM_REG_R0,1)
        mu.reg_write(UC_ARM_REG_PC,mu.reg_read(UC_ARM_REG_LR))
    for address in (0x10036174,0x102e77b0,0x102e762c,0x102e77f8,0x102e76a6):
        u.hook_add(UC_HOOK_CODE,stock,begin=address,end=address)
frames = []
delays = []
def call(mu, address, size, unused):
    global clock_ms
    if address == finish:
        mu.emu_stop()
        return
    name = functions[address]
    a,b,c = (mu.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2))
    result = 0
    if name == 'malloc': result = heap
    elif name == 'memcpy': mu.mem_write(a,bytes(mu.mem_read(b,c)))
    elif name == 'bzero': mu.mem_write(a,bytes(b))
    elif name == 'file_open': result = 0x04390080 if success and b == 0x301 else 0xffffffff
    elif name == 'file_write':
        phases.append(struct.unpack('<I',mu.mem_read(b+4,4))[0])
        word(mu.reg_read(UC_ARM_REG_R3),c)
    elif name == 'cache_clean' and a == color: frames.append((bytes(mu.mem_read(a,1440*480)),bytes(mu.mem_read(alpha,720*480))))
    elif name == 'tk_dly_tsk':
        clock_ms += max(a,50)
        if a == 1: return
        delays.append(a)
        assert len(delays) <= 4, 'MENU did not exit'
        if len(delays) == 3: word(keys+4,1<<15)
        elif a == 33: word(keys+4,0)
    mu.reg_write(UC_ARM_REG_R0,result)
u.hook_add(UC_HOOK_CODE,call,begin=stubs,end=finish)
u.reg_write(UC_ARM_REG_SP,0xcf000000)
u.reg_write(UC_ARM_REG_LR,finish)
u.reg_write(UC_ARM_REG_R0,api)
u.emu_start(app+entry,0,count=20000000)
assert u.reg_read(UC_ARM_REG_R0) == (0 if success else 0xfffffffd)
assert delays == [50,50,50,33]
assert phases == ([0,1,2,3,4,5] if success else [])
assert len(frames) == (5 if success else 3)
assert all(a == bytes([255])*len(a) for _,a in frames[:-1])
assert len(set(c for c,_ in frames[:-1])) == len(frames)-1
assert frames[-1] == (original,old_alpha)
assert calls == [(0x80180100,i) for i in range(1,7)] + [(0x80190100,i) for i in range(6,0,-1)]
print('Verified fullscreen, MENU release and task restoration:', 'completed capture' if success else 'SD failure')
