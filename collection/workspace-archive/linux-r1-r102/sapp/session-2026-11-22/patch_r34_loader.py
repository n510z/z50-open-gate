"""linux-r34: loader mode 'clkmbox' = r32 'clkrst' + EG boot mailbox commands 0, 1, 3 at 0x04287000."""
from pathlib import Path

P = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
src = P.read_text(encoding='utf-8')
assert 'MBOX_ASM' not in src

doc_anchor = "Report as r32, marker +140 = 0xc1c20033.\n"
assert src.count(doc_anchor) == 1
src = src.replace(doc_anchor, doc_anchor + '''
linux-r34 (after linux-r33 on camera, 2026-11-22: 0x38 written, the 0x3C run-time bits 1/4/6 killed the
card, 7 flashes): mode 'clkmbox' is r32 (card-safe on the camera) plus the end of EG 0x10053884: commands
0, 1, 3 to 0x04287000 ([+0] = cmd << 12, [+0x10] = 0xA1, wait [+4] bit 0, [+4] = 1; EG waits forever,
here 100 ms each). Stock status words +0xC/+0x14/+0x18 read 0x3C, under SAPP 0x3F (r22: not writable).
0xB7 persisted before, 0xA5 after. Report +192 = 0xc1c20034, +196..+224 words +0..+0x1C before,
+228 = answered bits (bit n = command n), +232..+260 words after. Pin words 0x04281000-14 stay out.
''')

asm_anchor = "\n\n\ndef eg_powerup_asm(mode):"
assert src.count(asm_anchor) == 1
body = ['        movs r1,#0xb7', '        bl checkpoint', '        movw r4,#0x7000', '        movt r4,#0x0428']
for i in range(8):
    body += [f'        ldr r0,[r4,#0x{4 * i:x}]', f'        str r0,[r7,#{196 + 4 * i}]']
body += ['        movs r5,#0']
for n in (0, 1, 3):
    body += [f'        movw r1,#0x{n << 12:x}', '        str r1,[r4]', '        movs r1,#0xa1', '        str r1,[r4,#0x10]',
             '        dsb sy', '        mrrc p15,0,r2,r3,c14',
             f'    mbx{n}_wait:', '        ldr r0,[r4,#4]', '        lsls r0,r0,#31', f'        bne mbx{n}_ok',
             '        mrrc p15,0,r1,r3,c14', '        subs r1,r1,r2', '        ldr r3,=4800000', '        cmp r1,r3',
             f'        blo mbx{n}_wait', f'        b mbx{n}_done',
             f'    mbx{n}_ok:', '        movs r0,#1', '        str r0,[r4,#4]', f'        orr r5,r5,#{1 << n}',
             f'    mbx{n}_done:']
body += ['        str r5,[r7,#228]', '        movw r1,#48000', '        bl eg_delay']
for i in range(8):
    body += [f'        ldr r0,[r4,#0x{4 * i:x}]', f'        str r0,[r7,#{232 + 4 * i}]']
body += ['        ldr r0,=0xc1c20034', '        str r0,[r7,#192]', '        movs r1,#0xa5', '        bl checkpoint']
src = src.replace(asm_anchor, """
# linux-r34: EG 0x10053884 mailbox commands 0, 1, 3 (0x1005392e) with a 100 ms limit each, after r32.
MBOX_ASM = '''
""" + '\n'.join(body) + """
'''
""" + asm_anchor)

old_check = "    if mode not in (False, True, 'domain', 'domain67', 'clocks', 'clkrst', 'clkstock'):"
assert src.count(old_check) == 1
src = src.replace(old_check, "    if mode not in (False, True, 'domain', 'domain67', 'clocks', 'clkrst', 'clkstock', 'clkmbox'):")
old_ret = "            (CLKRST_ASM if mode == 'clkrst' else '') +"
assert src.count(old_ret) == 1
src = src.replace(old_ret, "            (CLKRST_ASM if mode in ('clkrst', 'clkmbox') else '') +\n"
                           "            (MBOX_ASM if mode == 'clkmbox' else '') +")

old_arg = "    modes.add_argument('--eg-clkstock', action='store_true', help='r33: r32 + remaining stock bits of 0x04281038-4C')\n"
assert src.count(old_arg) == 1
src = src.replace(old_arg, old_arg + "    modes.add_argument('--eg-clkmbox', action='store_true', help='r34: r32 + EG boot mailbox commands 0, 1, 3')\n")
old_call = "write_kit(a.bundle, a.output, 'clkstock' if a.eg_clkstock else"
assert src.count(old_call) == 1
src = src.replace(old_call, "write_kit(a.bundle, a.output, 'clkmbox' if a.eg_clkmbox else 'clkstock' if a.eg_clkstock else")
P.write_text(src, encoding='utf-8')

R = Path(r'Z:\proshivka\линукс\sapp\read_z50_card.py')
r = R.read_text(encoding='utf-8')
assert 'r34' not in r
old_names = "    0xa8: 'r33: клоки/сбросы IP как в стоке, пауза 20 мс прошла.',\n"
assert r.count(old_names) == 1
r = r.replace(old_names, old_names + "    0xb7: 'r34: дальше команды 0/1/3 в мейлбокс 0x04287000.',\n")
r = r.replace("0xa5: 'r27: мейлбокс 0x04287000, команды 0/1/3 отправлены.'",
              "0xa5: 'r27/r34: мейлбокс 0x04287000, команды 0/1/3 отправлены.'")
anchor = "    if stage == 0xee or 0x80 <= stage <= 0x8a:\n"
assert r.count(anchor) == 1
r = r.replace(anchor, """    m = struct.unpack_from('<18I', data, 192)
    if m[0] == 0xc1c20034:
        out.append('  r34 мейлбокс 0x04287000: ответ на команды (бит n = команда n) ' + hex(m[9]) +
                   '; +0..+1C до: ' + ' '.join('%x' % v for v in m[1:9]) + '; после: ' + ' '.join('%x' % v for v in m[10:18]) +
                   ' (сток 3110 0 1 3c 0 3c 3c 0)')
""" + anchor)
R.write_text(r, encoding='utf-8')
compile(r, str(R), 'exec')
print('ok')
