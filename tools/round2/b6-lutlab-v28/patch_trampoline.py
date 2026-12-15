#!/usr/bin/env python3
import sys

PATH = r'Z:\proshivka\mv10\apps\lutlab\lutlab2_v28.c'
NL = chr(10)
BS = chr(92)

def instr(t):
    return '"' + t + BS + 'n"' + NL

def last(t):
    return '"' + t + BS + 'n");'

IND = '                     '
s = open(PATH, encoding='utf-8').read()
start = s.find('void imp_trampoline(void)')
assert start >= 0, 'no trampoline'
a = s.find('__asm__ volatile(', start)
b = s.find(');\n}', a)
assert b >= 0, 'no end'
body = (
    '    __asm__ volatile('
    + IND + instr('push {r4, r5, r6, r7, r8, r10, r11, lr}')
    + IND + instr('mov r10, r2') + IND + instr('mov r11, r3')
    + IND + instr('mov r4, r0') + IND + instr('mov r5, r1') + IND + instr('mov.w r7, #0')
    + IND + instr('adr ip, Lresume')
    + IND + instr('push {ip}')
    + IND + instr('push {r4, r5, r6, r7, r8}')
    + IND + instr('movw r6, #0x5ef4') + IND + instr('movt r6, #0xd039') + IND + instr('ldr r6, [r6]')
    + IND + instr('add.w r6, r6, #0x4100') + IND + instr('adds r6, #1')
    + IND + instr('mov r0, r4') + IND + instr('mov r1, r5')
    + IND + instr('blx r6')
    + IND + instr('mov r0, r4') + IND + instr('mov r1, r5') + IND + instr('mov r2, r10') + IND + instr('mov r3, r11')
    + IND + instr('movw ip, #0x19fe') + IND + instr('movt ip, #0x100e') + IND + instr('bx ip')
    + IND + 'Lresume:'
    + IND + instr('pop {r4, r5, r6, r7, r8, r10, r11, lr}') + IND + last('bx lr'))
new = s[:a] + body + s[b:]
open(PATH, 'w', encoding='utf-8', newline='').write(new)
print('patched v5')
