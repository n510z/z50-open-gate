#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""probe_keys.py: трасса клавиш DOWN×N для 2.8 и v28 — press#, key, tick, cursor, moves, raw keys.
Использование: python -I -B -u -X utf8 probe_keys.py 24 30
Выход: out/key_trace_28.txt, out/key_trace_v28.txt (в b6-lutlab-v28/out/)."""
import struct, sys
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'out'
OUT.mkdir(exist_ok=True)
RUNS = [int(a) for a in sys.argv[1:]] or [24, 30]

LUTP = 'A:' + chr(92) + 'LUT' + chr(92)
CUR_ADDR = 0xC7000900          # probe store: cursor
MS_ADDR = 0xC7000904           # probe store: tick
MV_ADDR = 0xC7000908           # probe store: moves (v28 only)
KEYS = 0xC25565E8


def load_test(which):
    HERE_P = HERE.parent
    if which == '28':
        mod_path = r'Z:\proshivka\mv10\apps\lutlab\test_lutlab2.py'
    else:
        mod_path = r'Z:\proshivka\mv10\apps\lutlab\test_lutlab2_v28.py'
    sys.path.insert(0, str(HERE_P / 'probe'))
    sys.path.insert(0, str(HERE_P))
    import importlib.util
    spec = importlib.util.spec_from_file_location('probe_test_' + which, mod_path)
    mod = importlib.util.module_from_spec(spec)
    old_argv = sys.argv
    sys.argv = [mod_path]
    spec.loader.exec_module(mod)
    sys.argv = old_argv
    if which == '28':
        mod.NKA_PATH = str(HERE / 'lutlab_probe28.nka')
    else:
        mod.NKA_PATH = str(HERE / 'lutlab_probe_v28.nka')
    return mod


def run(which, ndowns):
    mod = load_test(which)
    b = mod.Bench()
    names = list(mod.make_luts.looks())
    STOCK = mod.make_luts.STOCK
    b.firmware_colour(); b.imp.clear(); b.firmware_load()
    # session 1: LOG10 (install). У 2.8 first_file = 20, у v28 = 21, но LOG10 = 4 в обоих.
    b.session(['DOWN'] * 1 + ['OK', 'MENU'])

    mu = b.mu
    rows = []
    cur_state = {'cursor': None, 'ms': None, 'moves': None, 'keys': None, 'kw': 0, 'kwmax': 2 * ndowns + 16}

    def on_cur(mu, access, address, size, value, ud):
        cur_state['cursor'] = value & 0xffffffff
    def on_ms(mu, access, address, size, value, ud):
        cur_state['ms'] = value & 0xffffffff
    def on_mv(mu, access, address, size, value, ud):
        cur_state['moves'] = value & 0xffffffff
    def on_keys(mu, access, address, size, value, ud):
        cur_state['keys'] = value & 0xffffffff
        cur_state['kw'] += 1
        if cur_state['kw'] > cur_state['kwmax']:
            mu.emu_stop()

    h1 = mu.hook_add(UC_HOOK_MEM_WRITE, on_cur, begin=CUR_ADDR, end=CUR_ADDR + 3)
    h2 = mu.hook_add(__import__('unicorn').UC_HOOK_MEM_WRITE, on_ms, begin=MS_ADDR, end=MS_ADDR + 3)
    h3 = mu.hook_add(__import__('unicorn').UC_HOOK_MEM_WRITE, on_mv, begin=MV_ADDR, end=MV_ADDR + 3)
    h4 = mu.hook_add(__import__('unicorn').UC_HOOK_MEM_WRITE, on_keys, begin=KEYS, end=KEYS + 11)
    mu.ctl_flush_tb()

    # трассовая сессия: LEFT (sacrificial), DOWN x ndowns, MENU
    script = ['LEFT'] + ['DOWN'] * ndowns + ['MENU']
    base = mod.STACK - 0x10000
    sp0 = base - 4
    mu.mem_write(sp0, struct.pack('<I', mod.FWRET))
    mu.reg_write(UC_ARM_REG_SP, sp0)
    mu.reg_write(UC_ARM_REG_R0, mod.API)
    mu.reg_write(UC_ARM_REG_R1, 0)
    mu.reg_write(UC_ARM_REG_R2, 0)
    mu.reg_write(UC_ARM_REG_LR, mod.FWRET | 1)

    # ручной цикл как session(), но с записью строки после каждого нажатия
    magic, hdr, ver, image_size, bss, entry, reloc_off, reloc_count = struct.unpack_from('<IHHIIIII', b.nka, 0)
    image = bytearray(b.nka[hdr:hdr + image_size])
    for i in range(reloc_count):
        site, = struct.unpack_from('<I', image, reloc_off + 4 * i)
        struct.pack_into('<I', image, site, struct.unpack_from('<I', image, site)[0] + mod.APP)
    mu.mem_write(mod.APP, bytes(image) + bytes(bss))
    b.script, b.step, b.dly, b.release, b.result, b.resume = ['LEFT'] + script, 0, 0, 0, None, None
    b.handles, b.out, b.next_handle = {}, {}, 3
    b.hold, b.stop_at_end = 0, False
    mu.mem_write(mod.STOP, bytes(4))
    b.press(None)
    for reg, v in ((UC_ARM_REG_SP, mod.STACK), (UC_ARM_REG_R0, mod.API), (UC_ARM_REG_R1, 0),
                   (UC_ARM_REG_R2, 0), (UC_ARM_REG_LR, mod.EXIT)):
        mu.reg_write(reg, v)
    start = mod.APP + entry

    press_no = 0
    last_keys = None
    last_cursor = None
    prev_cursor = None
    rows.append('tick_ms keys_raw cursor moves  press#  note')
    # ручной цикл: перехватываем tk_dly_tsk через b.step/press — проще: повторить session-цикл с хуками
    try:
        for _ in range(400000):
            # записываем строку перед каждым resume-циклом
            mu.emu_start(start, 0, count=2_000_000_000)
            if b.resume is None:
                break
            start, b.resume = b.resume, None
            press_no += 1
            keys_raw = struct.unpack('<3I', mu.mem_read(KEYS, 12))
            cursor = cur_state['cursor']
            ms = cur_state['ms']
            mv = cur_state.get('moves')
            # определяем код клавиши: биты из keys_raw
            kdesc = []
            if keys_raw[0] & (1 << 5): kdesc.append('UP')
            if keys_raw[0] & (1 << 4): kdesc.append('DOWN')
            if keys_raw[0] & (1 << 6): kdesc.append('LEFT')
            if keys_raw[1] & (1 << 0): kdesc.append('OK')
            if keys_raw[1] & (1 << 15): kdesc.append('MENU')
            rows.append('%7d %04x_%04x_%04x cur=%-3d mv=%-5s p%03d %s' %
                        (ms if ms is not None else -1, keys_raw[1], keys_raw[0], keys_raw[2],
                         cursor if cursor is not None else -1,
                         ('%d' % mv) if mv is not None else '-', press_no, '/'.join(kdesc) or 'released'))
            prev_cursor = cursor
    except Exception as e:
        rows.append('EMU STOP: %r pc=%#x' % (e, mu.reg_read(UC_ARM_REG_PC)))
    # финал: курсор на MENU-выходе
    for h in (h1, h2, h3, h4):
        pass
    return rows


def main():
    lines28 = ['=== 2.8 probe, DOWN runs: %s ===' % RUNS]
    lines28 += ['=== session 1: LOG10 install; trace session: LEFT + DOWN x N + MENU ===']
    for n in RUNS:
        lines28 += ['--- DOWN x %d ---' % n] + run('28', n)
    (OUT / 'key_trace_28.txt').write_text(chr(10).join(lines28), encoding='utf-8')
    print('28: wrote', len(lines28), 'lines')

    linesv = ['=== v28 probe, DOWN runs: %s ===' % RUNS]
    linesv += ['=== session 1: LOG10 install; trace session: LEFT + DOWN x N + MENU ===']
    for n in RUNS:
        linesv += ['--- DOWN x %d ---' % n] + run('v28', n)
    (OUT / 'key_trace_v28.txt').write_text(chr(10).join(linesv), encoding='utf-8')
    print('v28: wrote', len(linesv), 'lines')


if __name__ == '__main__':
    main()
