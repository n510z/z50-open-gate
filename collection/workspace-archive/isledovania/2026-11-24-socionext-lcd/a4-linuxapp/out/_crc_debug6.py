import sys, zlib, struct
sys.path[:0] = [r'Z:\proshivka\emulator\emulator', r'Z:\proshivka\emulator\tools', r'Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a4-linuxapp\src']
import test_linuxapp as t
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *
files = t.synthetic_files()
app = t.build(files)
m = t.Lz(app, files, t.pressing('ok'))
u = m.u
u.reg_write(UC_ARM_REG_R0, t.fx.API); u.reg_write(UC_ARM_REG_R1, 0); u.reg_write(UC_ARM_REG_R0 + 2, 0)
u.reg_write(UC_ARM_REG_SP, t.fx.STACK + 0xf0000); u.reg_write(UC_ARM_REG_LR, t.fx.STOP | 1)
try:
    u.emu_start(m.entry, t.ZIMAGE)
except Exception as e:
    print('stopped:', e)
d = files[t.NAMES[0]]
tab = []
for n in range(256):
    c = n
    for k in range(8): c = (0xedb88320 ^ (c >> 1)) if (c & 1) else (c >> 1)
    tab.append(c)
apptab = list(struct.unpack('<256I', u.mem_read(0xc30030fc, 1024)))
print('app table == generator table:', apptab == tab, 'first 4 app:', [hex(x) for x in apptab[:4]], 'gen:', [hex(x) for x in tab[:4]])
def lp(data):
    c = 0
    for b in data: c = tab[(c ^ b) & 0xff] ^ (c >> 8)
    return c
def lp2(data):
    c = 0
    for b in data: c = apptab[(c ^ b) & 0xff] ^ (c >> 8)
    return c
print('gen-tab loop 16383/16384: %08x %08x' % (lp(d[:16383]), lp(d[:16384])))
print('app-tab loop 16383/16384: %08x %08x' % (lp2(d[:16383]), lp2(d[:16384])))
print('zlib          16383/16384: %08x %08x' % (zlib.crc32(d[:16383]) ^ 0xffffffff, zlib.crc32(d[:16384]) ^ 0xffffffff))
diff = [n for n in range(256) if apptab[n] != tab[n]]
print('differing entries', len(diff), diff[:6])
