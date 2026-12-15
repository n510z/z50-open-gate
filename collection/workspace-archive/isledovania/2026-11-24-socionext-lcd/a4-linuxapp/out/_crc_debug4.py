import sys, zlib, struct
sys.path[:0] = [r'Z:\proshivka\emulator\emulator', r'Z:\proshivka\emulator\tools', r'Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a4-linuxapp\src']
import test_linuxapp as t
from unicorn import UcError, UC_HOOK_CODE
from unicorn.arm_const import *
files = t.synthetic_files()
app = t.build(files)
m = t.Lz(app, files, t.pressing('ok'))
u = m.u
d = files[t.NAMES[0]]
st = {'a': [], 'b': []}
def ha(uc, pc, size, dd):      # before "mvns r1, r7": the crc handed over
    st['a'].append('%08x' % uc.reg_read(UC_ARM_REG_R7))
def hb(uc, pc, size, dd):      # before "mvns r7, r1": the running c
    st['b'].append('%08x' % uc.reg_read(UC_ARM_REG_R1))
u.hook_add(UC_HOOK_CODE, ha, begin=m.base + 0xbe4, end=m.base + 0xbe4)
u.hook_add(UC_HOOK_CODE, hb, begin=m.base + 0xc20, end=m.base + 0xc20)
u.reg_write(UC_ARM_REG_R0, t.fx.API); u.reg_write(UC_ARM_REG_R1, 0); u.reg_write(UC_ARM_REG_R0 + 2, 0)
u.reg_write(UC_ARM_REG_SP, t.fx.STACK + 0xf0000); u.reg_write(UC_ARM_REG_LR, t.fx.STOP | 1)
try:
    u.emu_start(m.entry, t.ZIMAGE)
except UcError as e:
    pass
print('crc in r7 at loop starts :', st['a'][:5])
print('c in r1 at loop ends     :', st['b'][:5])
print('expected: start 00000000 -> end %08x -> start %08x -> end %08x' % (zlib.crc32(d[:16384]) ^ 0xffffffff, zlib.crc32(d[:16384]) ^ 0xffffffff, zlib.crc32(d[:32768]) ^ 0xffffffff))
