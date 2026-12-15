"""M2 stand: run the WO frame-size page init (0x11e17d84, our S138 wrapper + S136 copy + stock tail)
natively in Unicorn and log the UI service calls. Three cases:
  A - camera-like: slot pointers valid, buffers empty (first open after boot)
  B - slot 0x3f pointer word is zero (H5: label cannot be written)
  C - pointers valid AND buffers pre-filled (page reopened after a previous open)
SET_TEXT/UI_GET/ROW_STATE/ROW_ENABLE/MODE_QUERY/SELECT_CURSOR/SELECT_CURRENT are recording fixtures;
SIZE_KEY (0x1041834c) and TABLE_FIND (0x1048f6f0) run natively, as in test_open_gate_s136.
"""
import struct
import sys

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'C:\tmp\z50-r3\work\m2-apps-row-glitch')
sys.path.insert(0, r'Z:\proshivka\emulator\emulator')
sys.path.insert(0, r'Z:\proshivka\emulator\tools')

import zat  # noqa: E402
from z50_native import Context, RAM, STACK, STOP  # noqa: E402
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED  # noqa: E402
from unicorn.arm_const import *  # noqa: E402

WO = zat.WO
TABLE = 0xc201d9c8
INIT = 0x11e17d84                     # WO value of the init slot 0x1067d8b4, without bit 0
SET_TEXT, UI_GET, MODE_QUERY = 0x10413658, 0x1041e0f4, 0x1041dda8
SELECT_CURSOR, SELECT_CURRENT, ROW_STATE, ROW_ENABLE = 0x1041aa18, 0x1041cb70, 0x1042294c, 0x1041cc78
CALLS = {SET_TEXT: 'text', UI_GET: 'get', MODE_QUERY: 'query', SELECT_CURSOR: 'cursor',
         SELECT_CURRENT: 'current', ROW_STATE: 'state', ROW_ENABLE: 'enable'}
REQ, ACT, SENSOR_REQUEST = 0xd0395ec0, 0xd0395ec4, 0xc18fae0c


def run(image, label, slots_ptr, buffers, triple=(2, 5, 0), req=0):
    c = Context(image)
    for at, n in ((0xd0380000, 0x20000), (SENSOR_REQUEST & ~0xfff, 0x1000),
                  (0x20060000, 0x10000), (0x2c0a0000, 0x1000), (TABLE & ~0xfff, 0x2000)):
        c.map(at, n)
    c.u.hook_add(UC_HOOK_MEM_UNMAPPED, lambda u, access, address, size, value, _: c.map(address, size) or True)
    c.word(REQ, req)
    c.word(ACT, req)
    c.write(SENSOR_REQUEST, bytes([5]))
    base = RAM + 0x4000
    for i, (slot, ptr) in enumerate(slots_ptr):
        c.word(TABLE + slot * 12 + 4, ptr)
    for i, (slot, data) in enumerate(buffers):
        c.write(base + 0x40 * i, data + bytes(64))
    values = {0xb01: triple[0], 0xb02: triple[1], 0xb03: triple[2]}
    log = []
    u = c.u

    def code(u, address, size, _):
        name = CALLS.get(address)
        if not name:
            return
        r = [u.reg_read(UC_ARM_REG_R0 + i) for i in range(3)]
        result = 0
        if name == 'text':
            txt = bytes(u.mem_read(r[0], 48)).split(b'\0')[0]
            log.append(('text', txt.decode('ascii', 'replace'), r[1], r[2]))
        elif name == 'get':
            result = values.get(r[0], 0)
            log.append(('get', hex(r[0]), result))
        elif name == 'state':
            result = r[0] & 1
            log.append(('state', hex(r[0]), hex(r[1])))
        elif name == 'cursor':
            log.append(('cursor', hex(r[1])))
        elif name == 'current':
            log.append(('current', hex(r[1]), r[2]))
        elif name == 'query':
            result = 0
        u.reg_write(UC_ARM_REG_R0, result)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))
    h = u.hook_add(UC_HOOK_CODE, code)
    u.reg_write(UC_ARM_REG_SP, STACK + 0xf0000)
    u.reg_write(UC_ARM_REG_LR, STOP | 1)
    u.reg_write(UC_ARM_REG_R0, 0x1234)
    u.emu_start(INIT | 1, STOP, count=200000)
    u.hook_del(h)
    return log


def main():
    wo = zat.load(WO)
    gate = (b'3216x2160 30p OG', b'3216x2160 25p OG')
    slots = [(0x3a, RAM + 0x4400), (0x3b, RAM + 0x4440), (0x3c, RAM + 0x4480),
             (0x3d, RAM + 0x44c0), (0x3e, RAM + 0x4500), (0x3f, RAM + 0x4540)]

    print('== A: pointers valid, buffers empty (first open after boot), triple 25p, REQ=0')
    log = run(wo, 'A', slots, [(0x3a, b''), (0x3b, b''), (0x3c, b''), (0x3d, b''), (0x3e, b''), (0x3f, b'')])
    for e in log:
        print('  ', e)

    print('== B: pointer of slot 0x3f is ZERO, others valid (H5)')
    slots_b = slots[:-1] + [(0x3f, 0)]
    log = run(wo, 'B', slots_b, [(0x3a, b''), (0x3b, b''), (0x3c, b''), (0x3d, b''), (0x3e, b''), (0x3f, b'')])
    for e in log:
        print('  ', e)

    print('== C: everything valid and already filled (reopen), triple 25p')
    log = run(wo, 'C', slots, [(0x3a, b'OG High'), (0x3b, b'OG Normal'), (0x3c, b'OG Low'),
                               (0x3d, gate[0]), (0x3e, gate[1]), (0x3f, b'Apps: SNAKE.NKA')])
    for e in log:
        print('  ', e)

    print('== D: like A but REQ=OGT1 (0x3154474f) and triple 25p: which row gets SELECT_CURRENT')
    log = run(wo, 'D', slots, [(0x3a, b''), (0x3b, b''), (0x3c, b''), (0x3d, b''), (0x3e, b''), (0x3f, b'')],
              req=0x3154474f)
    for e in log:
        if e[0] in ('cursor', 'current'):
            print('  ', e)


if __name__ == '__main__':
    main()
