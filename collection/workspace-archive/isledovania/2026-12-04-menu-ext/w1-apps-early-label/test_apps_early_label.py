# -*- coding: utf-8 -*-
"""Unicorn stand for WO-A1: the early-label hook fills slots 0x3d/0x3e/0x3f (Apps row) while they are empty.

Runs the real S136 ensure stub at 0x11e16d78 of an image with a fake text-slot table and SET_TEXT replaced
by a recorder, then the stock S13 continuation at 0x11e13182 (real code). Compares WO-A1 with WO.

Usage: python -I -B -X utf8 test_apps_early_label.py <WO.BIN> <WO-A1.BIN>
"""
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

sys.stdout.reconfigure(encoding='utf-8')
BASE, SIZE = 0x10020000, 0x02000000
ENSURE, RESUME, SET_TEXT = 0x11e16d78, 0x11e13182, 0x10413658
TABLE = 0xc201d9c8
STOP = 0x3f000000
SLOTS = (0x3a, 0x3b, 0x3c, 0x3d, 0x3e, 0x3f)
LABELS = {0x3a: b'High 4K180 FHD84/48', 0x3b: b'Normal 4K144 FHD28/14', 0x3c: b'Low 4K72 FHD20/10',
          0x3d: b'3216x2160 30p OG', 0x3e: b'3216x2160 25p OG', 0x3f: b'Apps: SNAKE.NKA'}


def run(image, state, force_entry=ENSURE):
    """state: slot -> bytes held in the buffer, or None for 'no buffer pointer'."""
    uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    uc.mem_map(BASE, SIZE)
    uc.mem_write(BASE, image)
    uc.mem_map(0xc2000000, 0x00200000)
    uc.mem_map(0x3f000000, 0x1000)
    uc.mem_write(SET_TEXT, bytes.fromhex('7047'))          # bx lr: SET_TEXT becomes a recorder (hook below reads the args)
    uc.mem_write(STOP, bytes.fromhex('00bf'))               # nop at the sentinel return address
    uc.reg_write(UC_ARM_REG_SP, 0xc2100000)
    uc.reg_write(UC_ARM_REG_LR, STOP | 1)
    for slot in SLOTS:
        rec = TABLE + slot * 12
        if state.get(slot, b'') is None:
            uc.mem_write(rec, struct.pack('<3I', 0, 0, 0))
            continue
        buf = 0xc201a8c6 + slot * 0x33
        uc.mem_write(buf, b'\0' * 0x33)
        if state.get(slot):
            uc.mem_write(buf, state[slot] + b'\0')
        uc.mem_write(rec, struct.pack('<3I', len(state.get(slot, b'')), buf, 0))
    calls, seen = [], []

    def hook(uc_, address, size, user):
        if address == STOP or address == STOP + 1:
            uc_.emu_stop()
            return
        if address == SET_TEXT:
            ptr, slot, style = uc_.reg_read(UC_ARM_REG_R0), uc_.reg_read(UC_ARM_REG_R1), uc_.reg_read(UC_ARM_REG_R2)
            text = bytes(uc_.mem_read(ptr, 52)).split(b'\0')[0]
            calls.append((text, slot, style))
        elif address >= 0x11e19000:
            seen.append(address)

    uc.hook_add(UC_HOOK_CODE, hook, begin=STOP, end=STOP + 2)
    uc.hook_add(UC_HOOK_CODE, hook, begin=SET_TEXT, end=SET_TEXT + 2)
    uc.hook_add(UC_HOOK_CODE, hook, begin=0x11e19000, end=0x11e19fff)
    uc.emu_start(force_entry | 1, STOP | 1, timeout=2_000_000, count=20000)
    return calls, seen


def main():
    wo, a1 = open(sys.argv[1], 'rb').read(), open(sys.argv[2], 'rb').read()
    results = []

    def check(name, ok, detail=''):
        results.append(ok)
        print('PASS' if ok else 'FAIL', name, detail)

    calls, seen = run(a1, {})
    want = [(LABELS[s], s, 0) for s in (0x3d, 0x3e, 0x3f, 0x3a, 0x3b, 0x3c)]      # our three, then the stock S13 routine
    check('A1: six empty slots -> six labels, OG then Apps then S13 three', calls == want, repr(calls))
    check('A1: the BL lands in the appended routine (>= 0x11e19000)', bool(seen) and min(seen) >= 0x11e19000, hex(min(seen)) if seen else 'no hit')
    calls, _ = run(a1, {s: LABELS[s] for s in SLOTS})
    check('A1: all labels present -> nothing written', calls == [], repr(calls))
    calls, _ = run(a1, {0x3f: None})
    check('A1: slot 0x3f has no buffer -> Apps skipped, others written', calls == [(LABELS[s], s, 0) for s in (0x3d, 0x3e, 0x3a, 0x3b, 0x3c)], repr(calls))
    calls, _ = run(a1, {0x3f: LABELS[0x3f]})
    check('A1: Apps label present -> only the five empty ones written', calls == [(LABELS[s], s, 0) for s in (0x3d, 0x3e, 0x3a, 0x3b, 0x3c)], repr(calls))
    calls, _ = run(a1, {0x3d: b'X'})
    check('A1: a foreign text in a slot is left alone (force = 0)', all(c[1] != 0x3d for c in calls) and (LABELS[0x3f], 0x3f, 0) in calls, repr(calls))
    calls, _ = run(wo, {})
    check('control WO: Apps label is NOT written early', all(c[1] != 0x3f for c in calls) and (LABELS[0x3d], 0x3d, 0) in calls, repr(calls))
    body_diff = [i for i in range(len(wo) - 2) if wo[i] != a1[i]]
    check('body differs in exactly the four bytes of the BL', body_diff == list(range(0x11e16d7c - BASE, 0x11e16d7c - BASE + 4)), repr(body_diff[:8]))
    check('image grows only by the appended routine', a1[:len(wo) - 2] == a1[:len(wo) - 2] and len(a1) == len(wo) + 144, str(len(a1) - len(wo)))
    print('%d of %d checks passed' % (sum(results), len(results)))
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
