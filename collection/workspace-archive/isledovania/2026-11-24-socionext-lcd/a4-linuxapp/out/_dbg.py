import sys, struct
sys.path[:0] = [r'Z:\proshivka\emulator\emulator', r'Z:\proshivka\emulator\tools', r'Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a4-linuxapp\src']
import test_linuxapp as t
from unicorn import UcError
from unicorn.arm_const import *
import capstone
files = t.synthetic_files()
app = t.build(files)
m = t.Lz(app, files, t.pressing('ok'))
u = m.u
try:
    m.run()
except UcError as e:
    print('ERR', e)
pc, lr, r0 = u.reg_read(UC_ARM_REG_PC), u.reg_read(UC_ARM_REG_LR), u.reg_read(UC_ARM_REG_R0)
print('pc %x lr %x r0 %x cpsr %x base %x entered %s' % (pc, lr, r0, u.reg_read(UC_ARM_REG_CPSR), m.base, getattr(m, 'entered', None)))
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
if m.base <= lr < m.base + m.image_len:
    for i in md.disasm(bytes(u.mem_read((lr - 12) & ~3, 20)), (lr - 12) & ~3):
        print('   lr-12:', hex(i.address), i.mnemonic, i.op_str)
print('waits', len(m.waits), m.waits[-5:], 'svc', [(k, n) for k, _, n in m.svc][-3:], 'defs', m.defs, 'undefs', m.undefs)
print('mmio', m.mmio[:8], 'cp15', m.cp15[:3], '...', m.cp15[-4:], 'sgi', m.sgi, m.sgi_pc, getattr(m, 'sgi_insn', None), 'parked', bool(m.parked), m.handler_done)
print('log tail:', (m.saves[-1][-260:] if m.saves else None))
