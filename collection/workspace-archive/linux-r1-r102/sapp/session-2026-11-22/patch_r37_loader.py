"""linux-r37: loader mode 'stockprobe' = r36 without the RAM_PD step + a DWC3 write probe before and after."""
from pathlib import Path

P = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
src = P.read_text(encoding='utf-8')
assert 'DWPROBE_ASM' not in src

doc_anchor = "RAM_PD write in the kernel). 0xB9 before. Report +284 = 0xc1c20036, +288.. 18 words after (see reader).\n"
assert src.count(doc_anchor) == 1
src = src.replace(doc_anchor, doc_anchor + '''
linux-r37 (after linux-r36 on camera, 2026-11-22: every word reached stock, 0x0426A000 = 0x1F for the first
time, then the decompressor died (prefetch abort at 0, decompression slower): a block woken by r36 likely
wrote DDR. USBCLK 3 on stock: GTXTHRCFG does not hold a write even there, so it never was a symptom):
mode 'stockprobe' = r36 without the RAM_PD step (prime suspect, r29 hung on it too) and with a DWC3 write
probe P1 after the r35 part (0xE1 before) and P2 after the stock words (0xE2 before): GEVNTADR before /
after writing 0xA0001000 (Linux-style) / 0xC95C8C00 (the stock EG value) / 0x1000, then 0; GEVNTSIZ before /
after 0x400 (control, restored); DEPCMDPAR1 after 0xC95C7420 (then 0); GDBGBMU; GCTL. 9 words each:
P1 at +364, P2 at +400, +436 = 0xc1c20037.
''')

asm_anchor = "\n\n\ndef eg_powerup_asm(mode):"
assert src.count(asm_anchor) == 1
src = src.replace(asm_anchor, """
# linux-r37: DWC3 write probe, r0 = report byte offset of 9 words (see the module notes).
DWPROBE_ASM = '''
    dwprobe:
        push {r4-r6,lr}
        add r6,r7,r0
        movw r4,#0xc000
        movt r4,#0x2aa0
        ldr.w r0,[r4,#0x400]
        str r0,[r6]
        ldr r0,=0xa0001000
        str.w r0,[r4,#0x400]
        dsb sy
        ldr.w r0,[r4,#0x400]
        str r0,[r6,#4]
        ldr r0,=0xc95c8c00
        str.w r0,[r4,#0x400]
        dsb sy
        ldr.w r0,[r4,#0x400]
        str r0,[r6,#8]
        mov.w r0,#0x1000
        str.w r0,[r4,#0x400]
        dsb sy
        ldr.w r0,[r4,#0x400]
        str r0,[r6,#12]
        movs r0,#0
        str.w r0,[r4,#0x400]
        ldr.w r0,[r4,#0x408]
        str r0,[r6,#16]
        mov.w r0,#0x400
        str.w r0,[r4,#0x408]
        dsb sy
        ldr.w r0,[r4,#0x408]
        str r0,[r6,#20]
        ldr r1,[r6,#16]
        str.w r1,[r4,#0x408]
        ldr r0,=0xc95c7420
        str.w r0,[r4,#0x804]
        dsb sy
        ldr.w r0,[r4,#0x804]
        str r0,[r6,#24]
        movs r0,#0
        str.w r0,[r4,#0x804]
        dsb sy
        ldr.w r0,[r4,#0x16c]
        str r0,[r6,#28]
        ldr.w r0,[r4,#0x110]
        str r0,[r6,#32]
        pop {r4-r6,pc}
'''
""" + asm_anchor)

old = "    if mode not in (False, True, 'domain', 'domain67', 'clocks', 'clkrst', 'clkstock', 'clkmbox', 'usbdom', 'stockall'):"
assert src.count(old) == 1
src = src.replace(old, "    if mode not in (False, True, 'domain', 'domain67', 'clocks', 'clkrst', 'clkstock', 'clkmbox', 'usbdom',\n"
                       "                    'stockall', 'stockprobe'):")
old = ("            (CLKRST_ASM if mode in ('clkrst', 'clkmbox', 'usbdom', 'stockall') else '') +\n"
       "            (MBOX_ASM if mode in ('clkmbox', 'usbdom', 'stockall') else '') +\n"
       "            (DOM8_ASM if mode in ('usbdom', 'stockall') else '') +\n"
       "            (STOCKALL_ASM if mode == 'stockall' else '') +")
assert src.count(old) == 1
probe1 = "'        movs r1,#0xe1\\n        bl checkpoint\\n        movw r0,#364\\n        bl dwprobe\\n'"
probe2 = ("'        movs r1,#0xe2\\n        bl checkpoint\\n        movw r0,#400\\n        bl dwprobe\\n"
          "        ldr r0,=0xc1c20037\\n        str.w r0,[r7,#436]\\n        movs r1,#0xe3\\n        bl checkpoint\\n'")
src = src.replace(old,
    "            (CLKRST_ASM if mode in ('clkrst', 'clkmbox', 'usbdom', 'stockall', 'stockprobe') else '') +\n"
    "            (MBOX_ASM if mode in ('clkmbox', 'usbdom', 'stockall', 'stockprobe') else '') +\n"
    "            (DOM8_ASM if mode in ('usbdom', 'stockall', 'stockprobe') else '') +\n"
    f"            ({probe1} if mode == 'stockprobe' else '') +\n"
    "            (STOCKALL_ASM if mode == 'stockall' else '') +\n"
    "            (STOCKALL_ASM.split('        movw r4,#0x1000\\n        movt r4,#0x0428\\n        mov.w r0,#0x20000000')[0]"
    " + STOCKPROBE_TAIL if mode == 'stockprobe' else '') +\n"
    f"            ({probe2} if mode == 'stockprobe' else '') +")
# the r36 block without RAM_PD ends with its own report readout and checkpoint 0xDB
src = src.replace("\n\n\ndef eg_powerup_asm(mode):", """
STOCKPROBE_TAIL = '''
        movw r4,#0x1000
        movt r4,#0x0428
        ldr r1,=960000
        bl eg_delay
        movs r1,#0xdb
        bl checkpoint
'''


def eg_powerup_asm(mode):""", 1)
# dwprobe must come after the main block (inside the delay/ltorg tail)
old = "    return (EG_POWERUP_ASM[:start] +"
assert src.count(old) == 1
src = src.replace(old, "    tail = EG_POWERUP_ASM[delay:]\n    if mode == 'stockprobe':\n"
                       "        tail = DWPROBE_ASM + tail\n    return (EG_POWERUP_ASM[:start] +")
old = "            '        pop {r4-r6,pc}\\n\\n' + EG_POWERUP_ASM[delay:])"
assert src.count(old) == 1, 'pop tail'
src = src.replace(old, "            '        pop {r4-r6,pc}\\n\\n' + tail)")
# end-of-stage placement also for stockprobe
for a, b in (("('' if powerup == 'stockall' else eg_powerup_asm(powerup))", "('' if powerup in ('stockall', 'stockprobe') else eg_powerup_asm(powerup))"),
             ("eg_powerup_asm(powerup) if powerup == 'stockall' else '')", "eg_powerup_asm(powerup) if powerup in ('stockall', 'stockprobe') else '')")):
    assert src.count(a) == 1, a
    src = src.replace(a, b)
old = "    modes.add_argument('--eg-stockall', action='store_true', help='r36: r35 + the rest of the stock USB-up clock words')\n"
assert src.count(old) == 1
src = src.replace(old, old + "    modes.add_argument('--eg-stockprobe', action='store_true', help='r37: r36 without RAM_PD + DWC3 write probes')\n")
old = "write_kit(a.bundle, a.output, 'stockall' if a.eg_stockall else"
assert src.count(old) == 1
src = src.replace(old, "write_kit(a.bundle, a.output, 'stockprobe' if a.eg_stockprobe else 'stockall' if a.eg_stockall else")
P.write_text(src, encoding='utf-8')

R = Path(r'Z:\proshivka\линукс\sapp\read_z50_card.py')
r = R.read_text(encoding='utf-8')
assert 'r37' not in r
old = "    0xda: 'r36: 0x0428104C (сток), дальше RAM_PD.', 0xdb: 'r36: RAM_PD как в стоке, всё записано.',\n"
assert r.count(old) == 1
r = r.replace(old, old + "    0xe1: 'r37: проба записи DWC3 P1 (после r35).', 0xe2: 'r37: проба записи DWC3 P2 (после стоковых слов).',\n"
                         "    0xe3: 'r37: пробы записаны.',\n")
anchor = "    if stage == 0xee or 0x80 <= stage <= 0x8a:\n"
assert r.count(anchor) == 1
r = r.replace(anchor, """    pr = struct.unpack_from('<19I', data, 364)
    if pr[18] == 0xc1c20037 or stage in (0xe1, 0xe2, 0xe3):
        for name, w in (('P1 после r35', pr[0:9]), ('P2 после стоковых слов', pr[9:18])):
            out.append(f'  r37 {name}: GEVNTADR было {w[0]:x}, A0001000 -> {w[1]:x}, C95C8C00 -> {w[2]:x}, 1000 -> {w[3]:x}; '
                       f'GEVNTSIZ {w[4]:x} -> 400 -> {w[5]:x}; DEPCMDPAR1 C95C7420 -> {w[6]:x}; GDBGBMU {w[7]:x}; GCTL {w[8]:x}')
""" + anchor)
R.write_text(r, encoding='utf-8')
compile(r, str(R), 'exec')
print('ok')
