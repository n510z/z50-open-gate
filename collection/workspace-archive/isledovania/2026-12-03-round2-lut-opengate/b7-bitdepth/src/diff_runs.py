#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""diff_runs.py - B7: полный дифф шаблонного ОЗУ между прогонами флага 0 и 1.
python -I diff_runs.py <eg.bin>
"""
import struct
import sys

sys.path.insert(0, __file__.rsplit('\\', 1)[0])
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_LR, UC_ARM_REG_R3

BASE = 0x10020000
IMG_END = 0x11E10000
SCAT_ROM, SCAT_RAM, SCAT_SIZE = 0x11D0D614, 0xC1800000, 0x101A00
CTX, AUX, STACK = 0xC2360000, 0xC2370000, 0xC2380000
BUILDER = 0x10128e40


def build_ctx(uc, flag):
    b = bytearray(0x1000)
    def w16(o, v): struct.pack_into('<H', b, o, v & 0xFFFF)
    def w32(o, v): struct.pack_into('<I', b, o, v & 0xFFFFFFFF)
    w16(0x3c, 0x0F90)
    w16(0x5b6, 4000); w16(0x5b8, 2688); w16(0x5ba, 3980); w16(0x5bc, 2656)
    for base in (0x30, 0x270, 0x410, 0x5b0):
        b[base + 1] = 0
        w32(base + 0x14, 0x11223344); w32(base + 0x18, 0x55667788)
    b[0x31] = 1; b[0x978] = 0
    w32(0x964, flag); w32(0x968, 0)
    w32(0x988, 1); w32(0x98c, 1); w32(0x990, 1); w32(0x994, 1)
    w32(0x8d8, AUX + 0x100)
    ab = bytearray(0x100)
    struct.pack_into('<H', ab, 0x22, 2176); struct.pack_into('<H', ab, 0x24, 2176)
    uc.mem_write(AUX + 0x100, bytes(ab))
    w32(0x924, AUX + 0x200)
    pb = bytearray(0x200)
    struct.pack_into('<I', pb, 0, AUX + 0x400)
    struct.pack_into('<I', pb, 0x144, 6)
    uc.mem_write(AUX + 0x200, bytes(pb))
    ob = bytearray(0x100)
    struct.pack_into('<H', ob, 0x20, 0x0707)
    struct.pack_into('<I', ob, 4, AUX + 0x500)
    uc.mem_write(AUX + 0x400, bytes(ob))
    rb = bytearray(0x100)
    struct.pack_into('<I', rb, 0, AUX + 0x600)
    uc.mem_write(AUX + 0x500, bytes(rb))
    uc.mem_write(AUX + 0x600, bytes(bytearray(0x100)))
    uc.mem_write(CTX, bytes(b))


def run(flag):
    buf = open(sys.argv[1], 'rb').read()
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    uc.mem_map(BASE, IMG_END - BASE)
    uc.mem_write(BASE, buf[:IMG_END - BASE])
    uc.mem_map(SCAT_RAM, 0x200000)
    uc.mem_map(0xC2300000, 0xD00000)
    uc.mem_write(SCAT_RAM, bytes(uc.mem_read(SCAT_ROM, SCAT_SIZE)))
    build_ctx(uc, flag)
    uc.reg_write(UC_ARM_REG_SP, STACK + 0xF000)
    uc.reg_write(UC_ARM_REG_R0, CTX)
    uc.reg_write(UC_ARM_REG_R1, 0xC2355A80)
    uc.reg_write(UC_ARM_REG_R2, 0xC2355A24)
    uc.reg_write(UC_ARM_REG_LR, (BASE + 0x1000) | 1)
    uc.emu_start(BUILDER | 1, BASE + 0x1000, count=2_000_000)
    return bytes(uc.mem_read(0xC18B9000, 0x2000)), bytes(uc.mem_read(0xC2350000, 0x8000))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    t0, q0 = run(0)
    t1, q1 = run(1)
    print('== дифф шаблонов C18B9000..C18BB000 (флаг 0 -> 1) ==')
    runs = []
    i = 0
    n = len(t0)
    while i < n:
        if t0[i:i + 4] != t1[i:i + 4]:
            start = i
            while i < n and t0[i:i + 4] != t1[i:i + 4]:
                i += 4
            a = 0xC18B9000 + start
            v0 = struct.unpack_from('<I', t0, start)[0]
            v1 = struct.unpack_from('<I', t1, start)[0]
            print('%#x: %08x -> %08x' % (a, v0, v1))
        else:
            i += 4
    print('== очередь заданий C2350000..C2358000 ==')
    diffs = sum(1 for i in range(0, len(q0), 4) if q0[i:i + 4] != q1[i:i + 4])
    print('отличающихся слов: %d' % diffs)
    for i in range(0, len(q0), 4):
        if q0[i:i + 4] != q1[i:i + 4]:
            a = 0xC2350000 + i
            print('%#x: %08x -> %08x' % (a, struct.unpack_from('<I', q0, i)[0],
                                        struct.unpack_from('<I', q1, i)[0]))


if __name__ == '__main__':
    main()
