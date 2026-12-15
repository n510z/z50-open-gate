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
tab = []
for n in range(256):
    c = n
    for k in range(8): c = (0xedb88320 ^ (c >> 1)) if (c & 1) else (c >> 1)
    tab.append(c)
st = {'n': 0}
cs = []
def hook(uc, pc, size, dd):
    if st["n"] < 16384:
        cs.append((uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R1), uc.reg_read(UC_ARM_REG_R7), uc.reg_read(UC_ARM_REG_R3)))
    st['n'] += 1
u.hook_add(UC_HOOK_CODE, hook, begin=addr, end=addr)
u.reg_write(UC_ARM_REG_R0, t.fx.API); u.reg_write(UC_ARM_REG_R1, 0); u.reg_write(UC_ARM_REG_R0 + 2, 0)
u.reg_write(UC_ARM_REG_SP, t.fx.STACK + 0xf0000); u.reg_write(UC_ARM_REG_LR, t.fx.STOP | 1)
try:
    u.emu_start(m.entry, t.ZIMAGE)
except UcError as e:
    pass
c = 0
for n, (r0, r1, r7, r3) in enumerate(cs):
    if r1 != c:
        print('first divergence at iteration', n, 'emulated c %08x standard %08x' % (r1, c), 'r0 %x ptr-table %x' % (r0, r7))
        for k in range(max(0, n - 3), min(len(cs), n + 2)):
            print('   ', k, 'c=%08x byte=%02x' % (cs[k][1], d[k]))
        break
    c = tab[(c ^ d[n]) & 0xff] ^ (c >> 8)
else:
    print('no divergence in the first %d bytes' % len(cs))
# where does the buffer sit relative to the table?
print('table ptr %x buffer first byte %x' % (cs[0][2], cs[0][0]))
