#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""emu_g.py - B3 [U]: исполнение родной FUN_100e279a (0x100e279a,Thumb) в Unicorn
на копии образа eg1630_026000.bi. G = матрица A «Стандартного» PC (из снимка регистров
дока 11 §20), остальные поля G = 0. Все записи в MMIO IMP собираются в словарь.

python -I emu_g.py <eg.bin>
"""
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_CPU_ARM_CORTEX_A7)

BASE = 0x10020000
FN = 0x100e279a | 1
STACK = 0xD0000000
STACK_SZ = 0x100000
HANDLE = 0xC1000000     # [handle+4] = 0 -> юнит IMP0
GDATA = 0xC1000100
MMLO, MMHI = 0x20380000, 0x20400000

# Матрица A «Стандартного» (12-бит signed, ед. 512): снимок 0x20380b00..b10
# 000000bd 01450ffd 0fd50dcc 026001f5 0dfd000e
M = [189, 325, -3, -43, -564, 608, 501, -515, 14]   # m0..m8
M9 = 0                                              # m9 (15-бит поле, старшая половина b00)


def build_g():
    g = [0] * 0x58   # 0xb0 байт = 88 u16
    m16 = [v & 0x0fff for v in M] + [M9 & 0x7fff]   # прошивка кладёт 12-бит two's complement
    g[0:10] = m16
    return struct.pack('<88H', *g)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    eg = open(sys.argv[1], 'rb').read()
    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)   # режим Thumb задаётся битом 1 в PC
    mu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A7)
    size = (len(eg) + 0xFFFFF) & ~0xFFFFF
    mu.mem_map(BASE, size)
    mu.mem_write(BASE, eg)
    mu.mem_map(0xC0000000, 0x10000000)
    mu.mem_map(MMLO, MMHI - MMLO)
    mu.mem_map(STACK, STACK_SZ)
    mu.mem_write(HANDLE, struct.pack('<2I', 0xDEAD0000, 0))   # [handle+4]=0
    mu.mem_write(GDATA, build_g())

    mmio = {}

    def on_write(mu, access, address, size, value, ud):
        mmio[address] = value & 0xFFFFFFFF

    mu.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=MMLO, end=MMHI)

    ret_magic = 0x10020000 + 0x10  # вернёмся на точку входа образа с bx lr-заглушкой нельзя;
    # вместо этого ставим LR на "спарк": пишем по EXIT адрес bx lr
    exit_addr = 0xC1000200
    mu.mem_write(exit_addr, struct.pack('<H', 0x4770))  # bx lr (thumb)
    mu.reg_write(UC_ARM_REG_SP, STACK + STACK_SZ // 2)
    mu.reg_write(UC_ARM_REG_R0, HANDLE)
    mu.reg_write(UC_ARM_REG_R1, GDATA)
    mu.reg_write(UC_ARM_REG_LR, exit_addr | 1)

    try:
        mu.emu_start(FN, exit_addr, timeout=0, count=100000)
    except Exception as e:
        print('стоп: %r, pc=%#x' % (e, mu.reg_read(UC_ARM_REG_PC)))

    print('MMIO записей: %d' % len(mmio))
    for a in sorted(mmio):
        print('  %#010x = %#010x' % (a, mmio[a]))

    # сверка матрицы A со снимком камеры
    expect = {0x20380b00: 0x000000bd, 0x20380b04: 0x01450ffd, 0x20380b08: 0x0fd50dcc,
              0x20380b0c: 0x026001f5, 0x20380b10: 0x0dfd000e}
    ok = True
    for a, v in expect.items():
        got = mmio.get(a)
        status = 'OK' if got == v else 'РАСХОЖДЕНИЕ'
        if got != v:
            ok = False
        print('сверка %#010x: ожидалось %#010x, получено %#010x  %s' % (a, v, got if got is not None else 0, status))
    print('ИТОГ: %s' % ('матрица A «Стандартного» воспроизведена байт в байт' if ok else 'есть расхождения'))


if __name__ == '__main__':
    main()
