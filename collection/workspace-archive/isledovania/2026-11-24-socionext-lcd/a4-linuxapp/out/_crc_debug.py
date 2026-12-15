import sys, zlib, struct
sys.path[:0] = [r'Z:\proshivka\emulator\emulator', r'Z:\proshivka\emulator\tools', r'Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a4-linuxapp\src']
import test_linuxapp as t
from unicorn import UcError, UC_HOOK_CODE
from unicorn.arm_const import *
import keystone
files = t.synthetic_files()
app = t.build(files)
m = t.Lz(app, files, t.pressing('ok'))
u = m.u
ks = keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_THUMB)
body = bytes(ks.asm('ldrb r3, [r0], #1; eors r3, r3, r1; uxtb r3, r3; ldr r3, [r7, r3, lsl #2]; eor r1, r3, r1, lsr #8')[0])
image = bytes(u.mem_read(m.base, m.image_len))
off = [i for i in range(0, len(image), 2) if image[i:i+len(body)] == body][0]
addr = m.base + off
d = files[t.NAMES[0]]
seen = bytearray()
st = {'n': 0, 'r1_at_end': None}
def hook(uc, pc, size, dd):
    n = st['n']
    if n < 16385:
        seen.append(bytes(uc.mem_read(uc.reg_read(UC_ARM_REG_R0), 1))[0])
        if n == 16384:
            st['r1_at_end'] = uc.reg_read(UC_ARM_REG_R1)
    st['n'] += 1
u.hook_add(UC_HOOK_CODE, hook, begin=addr, end=addr)
u.reg_write(UC_ARM_REG_R0, t.fx.API); u.reg_write(UC_ARM_REG_R1, 0); u.reg_write(UC_ARM_REG_R0 + 2, 0)
u.reg_write(UC_ARM_REG_SP, t.fx.STACK + 0xf0000); u.reg_write(UC_ARM_REG_LR, t.fx.STOP | 1)
try:
    u.emu_start(m.entry, t.ZIMAGE)
except UcError as e:
    print('ERR', e)
print('emulated c after chunk 1: %08x' % st['r1_at_end'])
print('zlib of bytes seen [:16384]: %08x' % (zlib.crc32(bytes(seen[:16384])) ^ 0xffffffff))
print('zlib of d[:16384]:           %08x' % (zlib.crc32(d[:16384]) ^ 0xffffffff))
print('seen == d:', bytes(seen[:16384]) == d[:16384], len(seen), seen[:4].hex(), d[:4].hex())
