#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""emu_builder.py - B7: Unicorn-прогон построителя задания 0x16 (FUN_10128e40) Z50.

Родной код образа eg1630_026000.bi. Флаг глубины ctx+0x964: 0 -> 255/128/0/0x18,
1 -> 4095/2048/4/0x10 (по декомпилу). Задача: доказать [U] запись этих полей
в шаблонное ОЗУ (C18BAxxx) обоими прогонами и перечислить отличия.

python -I emu_builder.py <eg.bin>
"""
import struct
import sys

from unicorn import (Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE,
                     UC_HOOK_MEM_FETCH_UNMAPPED, UC_HOOK_MEM_READ_UNMAPPED,
                     UC_HOOK_MEM_WRITE_UNMAPPED)
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                               UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_R3)

BASE = 0x10020000
IMG_END = 0x11E10000          # размер образа + запас
SCAT_ROM = 0x11D0D614         # ROM-источник инициализированных данных
SCAT_RAM = 0xC1800000         # RAM-приёмник
SCAT_SIZE = 0x101A00

CTX = 0xC2360000              # синтетический контекст видео (>= 0x9A0)
CTX_SIZE = 0x1000
AUX = 0xC2370000              # вспомогательные структуры
STACK = 0xC2380000
STACK_TOP = STACK + 0x10000
OUT1 = 0xC2355A80             # выход построителя (как в диспетчере, задание 0x16)
OUT2 = 0xC2355A24

BUILDER = 0x10128e40

WATCH = [
    ('макс', 0xC18BA064), ('макс+2', 0xC18BA068), ('макс+4', 0xC18BA06C),
    ('макс+6', 0xC18BA070), ('середина', 0xC18BA0DC), ('ниббль A', 0xC18BA440),
    ('ниббль B', 0xC18BA580), ('ниббль C', 0xC18BA620), ('байт A', 0xC18BA0A5),
    ('байт B', 0xC18BA1C8), ('макс X1', 0xC18BA178), ('макс X2', 0xC18BA180),
    ('макс Y1', 0xC18BA430), ('макс Y2', 0xC18BA438),
]


def init_mem(uc, buf):
    uc.mem_map(BASE, IMG_END - BASE)
    uc.mem_write(BASE, buf[:IMG_END - BASE])
    uc.mem_map(SCAT_RAM, 0x200000)     # 0xC1800000..0xC1A00000
    uc.mem_map(0xC2300000, 0xD00000)   # C2300000..C3000000: задания, CTX/AUX/STACK, глобалы


def load_scatter(uc):
    """Копия scatter-load: ROM 0x11D0D614..+0x101A00 -> 0xC1800000."""
    data = uc.mem_read(SCAT_ROM, SCAT_SIZE)
    uc.mem_write(SCAT_RAM, bytes(data))


def set_ctx(uc, flag):
    b = bytearray(CTX_SIZE)
    def w16(o, v): struct.pack_into('<H', b, o, v & 0xFFFF)
    def w32(o, v): struct.pack_into('<I', b, o, v & 0xFFFFFFFF)
    # геометрия (u16): +0x3c, +0x270.., +0x410.., +0x5b0.., +0x5b6..+0x5bc
    w16(0x3c, 0x0F90)          # ширина/8? -> uVar5 = (x+7)>>3
    w16(0x5b6, 4000)           # uVar8
    w16(0x5b8, 2688)           # uVar7
    w16(0x5ba, 3980)           # local_6c (ширина активная)
    w16(0x5bc, 2656)           # local_70
    # структуры для FUN_101300ca (копирование в шаблон)
    for base in (0x30, 0x270, 0x410, 0x5b0):
        b[base + 1] = 0        # байт режима 0 -> ветка 0
        w32(base + 0x14, 0x11223344)
        w32(base + 0x18, 0x55667788)
    b[0x31] = 1                # байт для DAT_c18ba1e9
    b[0x978] = 0               # байт для ba65c
    w32(0x964, flag)           # ФЛАГ ГЛУБИНЫ
    w32(0x968, 0)
    w32(0x988, 1)
    w32(0x98c, 1)
    w32(0x990, 1)
    w32(0x994, 1)
    # [ctx+0x8d8] -> P1; P1: +0x22/+0x24 u16 (высоты), +0x18 инт
    w32(0x8d8, AUX + 0x100)
    ab = bytearray(0x100)
    struct.pack_into('<H', ab, 0x22, 2176)
    struct.pack_into('<H', ab, 0x24, 2176)
    uc.mem_write(AUX + 0x100, bytes(ab))
    # [ctx+0x924] -> P2; iVar1 = [P2] (+4 в декомпиле); uVar9 = [P2+0x144]
    w32(0x924, AUX + 0x200)
    pb = bytearray(0x200)
    struct.pack_into('<I', pb, 0, AUX + 0x400)     # iVar1 (объект плиток)
    struct.pack_into('<I', pb, 0x144, 6)           # uVar9 - плиток по строке
    uc.mem_write(AUX + 0x200, bytes(pb))
    ob = bytearray(0x100)
    struct.pack_into('<H', ob, 0x20, 0x0707)       # экспоненты плиток (ниббли)
    struct.pack_into('<I', ob, 4, AUX + 0x500)     # [Q+4] -> R
    uc.mem_write(AUX + 0x400, bytes(ob))
    rb = bytearray(0x100)
    struct.pack_into('<I', rb, 0, AUX + 0x600)     # [R] -> сохраняемое значение
    uc.mem_write(AUX + 0x500, bytes(rb))
    uc.mem_write(AUX + 0x600, bytes(bytearray(0x100)))
    uc.mem_write(CTX, bytes(b))


def run(flag):
    buf = open(sys.argv[1], 'rb').read()
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    init_mem(uc, buf)
    load_scatter(uc)
    uc.mem_write(OUT1, b'\x00' * 0x1E0)
    uc.mem_write(OUT2, b'\x00' * 0x1E0)
    set_ctx(uc, flag)
    uc.reg_write(UC_ARM_REG_SP, STACK_TOP)
    faults = []

    def hook_fault(uc, access, address, size, value, user):
        faults.append((address, size, access, uc.reg_read(UC_ARM_REG_PC)))
        return False
    for ht in (UC_HOOK_MEM_FETCH_UNMAPPED, UC_HOOK_MEM_READ_UNMAPPED,
               UC_HOOK_MEM_WRITE_UNMAPPED):
        uc.hook_add(ht, hook_fault)

    def code_hook(cpu, address, size, ud):
        if address in (0x10127de6, 0x10128634, 0x10127c36, 0x10128438, 0x101300b0, 0x10128e1c):
            print('  call %#x: r0=%#x r1=%#x r2=%#x r3=%#x' % (
                address, cpu.reg_read(UC_ARM_REG_R0), cpu.reg_read(UC_ARM_REG_R1),
                cpu.reg_read(UC_ARM_REG_R2), cpu.reg_read(UC_ARM_REG_R3)))
        if address == 0x10127e42:
            print('    @e42 r0=%#x r1=%#x r2=%#x' % (
                cpu.reg_read(UC_ARM_REG_R0), cpu.reg_read(UC_ARM_REG_R1),
                cpu.reg_read(UC_ARM_REG_R2)))
    uc.hook_add(UC_HOOK_CODE, code_hook)

    before = {}
    for name, a in WATCH:
        before[name] = bytes(uc.mem_read(a, 4))
    uc.reg_write(UC_ARM_REG_R0, CTX)
    uc.reg_write(UC_ARM_REG_R1, OUT1)
    uc.reg_write(UC_ARM_REG_R2, OUT2)
    uc.reg_write(UC_ARM_REG_LR, (BASE + 0x1000) | 1)  # фиктивный возврат
    try:
        uc.emu_start(BUILDER | 1, BASE + 0x1000, count=2_000_000)
    except Exception as e:
        print('останов: %s pc=%#x' % (e, uc.reg_read(UC_ARM_REG_PC)))
    after = {}
    for name, a in WATCH:
        after[name] = bytes(uc.mem_read(a, 4))
    print('--- флаг=%d ---' % flag)
    for name, a in WATCH:
        w = struct.unpack('<I', after[name])[0]
        w0 = struct.unpack('<I', before[name])[0]
        mark = ' <-- ИЗМЕНЕНО' if w != w0 else ''
        print('%-9s %#x: было %08x стало %08x%s' % (name, a, w0, w, mark))
    if faults:
        print('немапленных обращений: %d, первые: %s' % (len(faults),
              ['%#x/%d/%d@%#x' % f for f in faults[:5]]))
    return {k: struct.unpack('<I', v)[0] for k, v in after.items()}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    r0 = run(0)
    r1 = run(1)
    print('--- сравнение ---')
    for name, _ in WATCH:
        if r0[name] != r1[name]:
            print('%-9s: флаг0=%08x флаг1=%08x' % (name, r0[name], r1[name]))


if __name__ == '__main__':
    main()
