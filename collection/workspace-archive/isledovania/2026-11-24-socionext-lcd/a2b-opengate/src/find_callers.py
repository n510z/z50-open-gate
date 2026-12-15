#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""find_callers.py - кто вызывает функции в EG (Z50/Z30): прямые BL/BLX, литеральные указатели,
MOVW/MOVT. Только чтение образа. Capstone нужен для листинга вокруг вызова.

python -I find_callers.py <eg.bin> <hex_target> [<hex_target> ...] [--before 0x30] [--after 0x10]
"""
import array
import struct
import sys

BASE = 0x10020000

try:
    import capstone
except Exception:
    capstone = None


def func_start(buf, site, max_back=0x400):
    """Ближайший push {..., lr} назад, от которого код разбирается до site без остановки."""
    if capstone is None:
        return None
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    for p in range(site - 2, max(0, site - max_back), -2):
        hw = struct.unpack_from('<H', buf, p)[0]
        hw2 = struct.unpack_from('<H', buf, p + 2)[0] if p + 4 <= len(buf) else 0
        if not (((hw & 0xFF80) == 0xB500 and (hw & 0x1FF) != 0) or ((hw & 0xFFE0) == 0xE92D and (hw2 & 0x4000))):
            continue
        end = None
        for ins in md.disasm(buf[p:site], BASE + p):
            end = ins.address + ins.size
        if end == BASE + site:
            return BASE + p
    return None


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')   # python -I игнорирует PYTHONIOENCODING
    except Exception:
        pass
    args = [a for a in sys.argv[1:]]
    before, after = 0x30, 0x10
    if '--before' in args:
        i = args.index('--before'); before = int(args[i + 1], 0); del args[i:i + 2]
    if '--after' in args:
        i = args.index('--after'); after = int(args[i + 1], 0); del args[i:i + 2]
    path = args[0]
    targets = sorted(set(int(t, 16) & ~1 for t in args[1:]))
    buf = open(path, 'rb').read()
    a16 = array.array('H')
    a16.frombytes(buf[:len(buf) & ~1])
    hits = {t: [] for t in targets}       # прямые вызовы
    ptrs = {t: [] for t in targets}      # литеральные указатели (адрес, часто |1)
    tset = set(targets)
    for i in range(len(a16) - 1):
        hw1 = a16[i]
        if (hw1 & 0xF800) != 0xF000:
            continue
        hw2 = a16[i + 1]
        if (hw2 & 0xC000) != 0xC000:
            continue          # не BL/BLX (T2): старшие два бита второго полуслова должны быть 11
        S = (hw1 >> 10) & 1
        J1 = (hw2 >> 13) & 1
        J2 = (hw2 >> 11) & 1
        blx = ((hw2 >> 12) & 1) == 0
        imm10 = hw1 & 0x3FF
        imm11 = hw2 & 0x7FF
        I1 = 1 if J1 == S else 0      # I1 = NOT(J1 XOR S)
        I2 = 1 if J2 == S else 0      # I2 = NOT(J2 XOR S)
        imm = (S << 24) | (I1 << 23) | (I2 << 22) | (imm10 << 12) | (imm11 << 1)
        if S:
            imm -= 1 << 25
        pc = BASE + i * 2 + 4
        if blx:
            tgt = (pc & ~3) + imm
        else:
            tgt = pc + imm
        if tgt in tset:
            hits[tgt].append(BASE + i * 2)
    for off in range(0, len(buf) - 3, 4):
        v = struct.unpack_from('<I', buf, off)[0]
        if (v & ~1) in tset:
            ptrs[v & ~1].append((BASE + off, v))
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB) if capstone else None
    for t in targets:
        print('Цель %#010x: прямых вызовов %d, литеральных указателей %d' % (t | 1, len(hits[t]), len(ptrs[t])))
        for site in hits[t]:
            fs = func_start(buf, site - BASE)
            print('  вызов %#010x; функция ~ %s' % (site, ('%#010x' % (fs | 1)) if fs else '?'))
            if md is not None:
                code = buf[site - before - BASE: site + after - BASE]
                # начинаем с границы, кратной 2; пропускаем недостоверный хвост перед вызовом
                for ins in md.disasm(code, site - before):
                    mark = '>>' if ins.address == site else '  '
                    print('    %s %#010x: %-8s %s' % (mark, ins.address, ins.mnemonic, ins.op_str))
        for off, v in ptrs[t]:
            print('  указатель %#010x (слово на %#010x)' % (v, off))


if __name__ == '__main__':
    main()
