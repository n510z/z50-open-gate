#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""try_impconfig.py - B6 [U]: исполнимость родного imp_config 0x100e19f2 в Unicorn
на стоковом образе с синтетическим P (init=0, процессор 0). Все записи в MMIO 0x2038xxxx
собираются в словарь.

python -I -B -X utf8 try_impconfig.py <eg.bin>
"""
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_UNMAPPED, UcError
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4,
                               UC_ARM_REG_R5, UC_CPU_ARM_CORTEX_A7)

BASE = 0x10020000
FN = 0x100e19f2 | 1
STACK = 0xD0000000
STACK_SZ = 0x100000
HANDLE = 0xC1000000
PDATA = 0xC1100000
TABLES = 0xC1200000
MMLO, MMHI = 0x20380000, 0x20400000


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    eg = open(sys.argv[1], 'rb').read()
    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    mu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A7)
    size = (len(eg) + 0xFFFFF) & ~0xFFFFF
    mu.mem_map(BASE, size)
    mu.mem_write(BASE, eg)
    mu.mem_map(0xC0000000, 0x10000000)
    mu.mem_map(MMLO, MMHI - MMLO)
    mu.mem_map(STACK, STACK_SZ)
    mu.mem_write(HANDLE, struct.pack('<2I', 0xDEAD0000, 0))     # [handle+4] = 0 -> IMP0

    stock = make_stock()
    mu.mem_write(PDATA, stock)
    mmio = {}
    problems = []

    def on_write(mu, access, address, size, value, ud):
        mmio[address] = value & 0xFFFFFFFF

    def on_unmapped(mu, access, address, size, value, ud):
        problems.append('UNMAPPED %#x @ pc=%#x' % (address, mu.reg_read(UC_ARM_REG_PC)))
        return False

    mu.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=MMLO, end=MMHI)
    mu.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
    exit_addr = 0xC1000200
    mu.mem_write(exit_addr, struct.pack('<H', 0x4770))          # bx lr
    mu.reg_write(UC_ARM_REG_SP, STACK + STACK_SZ // 2)
    mu.reg_write(UC_ARM_REG_R0, HANDLE)
    mu.reg_write(UC_ARM_REG_R1, PDATA)
    mu.reg_write(UC_ARM_REG_R2, 0)                              # init = 0
    mu.reg_write(UC_ARM_REG_R3, 0)
    mu.reg_write(UC_ARM_REG_R4, 0x44444444)
    mu.reg_write(UC_ARM_REG_R5, 0x55555555)
    mu.reg_write(UC_ARM_REG_LR, exit_addr | 1)
    try:
        mu.emu_start(FN, exit_addr, timeout=0, count=2000000)
        print('возврат: pc=%#x (ожидался %#x)' % (mu.reg_read(UC_ARM_REG_PC), exit_addr))
    except UcError as e:
        print('стоп: %r pc=%#x lr=%#x' % (e, mu.reg_read(UC_ARM_REG_PC), mu.reg_read(UC_ARM_REG_LR)))
    for p in problems:
        print('ПРОБЛЕМА', p)
    print('MMIO записей: %d' % len(mmio))
    for a in sorted(mmio)[:20]:
        print('  %#010x = %#010x' % (a, mmio[a]))
    if len(mmio) > 20:
        print('  ... всего %d' % len(mmio))


def make_stock():
    """Синтетический P: 53 указателя. Не-нулевые - только слоты с известным форматом."""
    p = [0] * 53
    p[0] = TABLES + 0x100            # P[0]: байтовый блок applier (+0x26..+0x2b = шесть байтов)
    p[0x15] = TABLES + 0x200         # P[0x15]: G (0xb0)
    p[0x17] = TABLES + 0x400         # P[0x17]: массив 6 указателей на кривые
    p[0x19] = TABLES + 0x600         # P[0x19]: массив 6 указателей на 65-точечные
    p[0x22] = TABLES + 0x800         # P[0x22]: 257 u16
    for k in range(5):
        p[0x23 + k] = TABLES + 0xC00 + k * 0x200   # P[0x23..27]: 129 u16
    p[0x10] = TABLES + 0x1000        # P[0x10]: массив 2 указателей (162/130)
    p[0x11] = TABLES + 0x1100        # P[0x11]
    data = struct.pack('<53I', *p)
    # байтовый блок applier
    applier = bytearray(0x40)
    for i in range(6):
        applier[0x26 + i] = 0x10 + i
    data += bytes(applier)
    data += b'\0' * (0x200 - 0x40)
    # G: матрица A «Стандарта»
    g = bytearray(0xb0)
    m = [189, 325, 0xffd & 0xfff, 0xfd5, 0xdcc, 0x260, 0x1f5, 0xdfd, 0x00e]
    for i, v in enumerate([189, 325, 0xffd, 0xfd5, 0xdcc, 0x260, 0x1f5, 0xdfd, 0x00e]):
        struct.pack_into('<H', g, i * 2, v & 0xfff)
    data += bytes(g)
    data += b'\0' * (0x400 - 0x200 - 0xb0)
    # кривые: 6 указателей на 103 слова (ядро ниже заполняет)
    curves = []
    for k in range(6):
        curves.append(TABLES + 0x800 + 0x800 + k * 0x200)
    data += struct.pack('<6I', *curves)
    data += b'\0' * (0x600 - 0x400 - 24)
    # 6 x 65 u16
    for k in range(6):
        data += struct.pack('<66H', *([100 + k] * 65 + [0]))
    pad = 0x800 - (0x600 + 6 * 132)
    data += b'\0' * pad
    # 257 u16
    data += struct.pack('<257H', *list(range(0, 257 * 32, 32))) + b'\0\0'
    # 5 x 129 u16
    for k in range(5):
        data += struct.pack('<129H', *([k * 8] * 129)) + b'\0\0'
    data += b'\0' * (0x1000 - (0x800 + 257 * 2 + 2 + 5 * 260))
    # P[0x10]/P[0x11] массивы
    data += struct.pack('<2I', TABLES + 0x1200, TABLES + 0x1400)
    data += struct.pack('<2I', TABLES + 0x1600, TABLES + 0x1800)
    data += b'\0' * (0x1100 - 0x1000 - 16)
    # 162 u16, 130 u16, повторить 4 раза
    for k in range(4):
        data += struct.pack('<162H', *([0x30 + k] * 162))
        data += struct.pack('<130H', *([0x40 + k] * 130))
    return data


if __name__ == '__main__':
    main()
