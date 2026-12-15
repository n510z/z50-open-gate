import sys, zlib, struct
sys.path[:0] = [r'Z:\proshivka\emulator\emulator', r'Z:\proshivka\emulator\tools', r'Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a4-linuxapp\src']
import test_linuxapp as t
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *
files = t.synthetic_files()
app = t.build(files)
m = t.Lz(app, files, t.pressing('ok'))
u = m.u
loops = []
def head(uc, pc, size, dd):
    r0, lr = uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_LR)
    if not loops or loops[-1]['start'] != r0 or loops[-1]['lr'] != lr or loops[-1]['done']:
        loops.append({'start': r0, 'lr': lr, 'n': 0, 'done': False})
    loops[-1]['n'] += 1
u.hook_add(UC_HOOK_CODE, head, begin=m.base + 0xbea, end=m.base + 0xbea)
u.reg_write(UC_ARM_REG_R0, t.fx.API); u.reg_write(UC_ARM_REG_R1, 0); u.reg_write(UC_ARM_REG_R0 + 2, 0)
u.reg_write(UC_ARM_REG_SP, t.fx.STACK + 0xf0000); u.reg_write(UC_ARM_REG_LR, t.fx.STOP | 1)
try:
    u.emu_start(m.entry, t.ZIMAGE)
except Exception as e:
    print('stopped:', e)
for l in loops[:8]:
    print('loop start %x end %x iterations %d (end-start = %d)' % (l['start'], l['lr'], l['n'], l['lr'] - l['start']))
print('loops', len(loops), 'sum', sum(l['n'] for l in loops))
