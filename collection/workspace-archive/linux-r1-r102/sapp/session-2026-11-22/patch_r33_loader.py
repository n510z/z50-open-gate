"""linux-r33: loader mode 'clkstock' = r32 'clkrst' + the remaining stock bits of 0x04281038-4C."""
from pathlib import Path

P = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
src = P.read_text(encoding='utf-8')
assert 'CLKSTOCK_ASM' not in src

doc_anchor = "The r30 domain 6/7 and r31 CLKSTOP steps are left out (the link stopped seeing SOFs in r30/r31).\n"
assert src.count(doc_anchor) == 1
src = src.replace(doc_anchor, doc_anchor + '''
linux-r33 (after linux-r32 on camera, 2026-11-22: the four words read back as written, the link saw SOFs,
GEVNTADR and the DWC3 bus master still dead): mode 'clkstock' does r32 and then sets the remaining stock
bits of 0x04281038-4C (the ones EG drivers pulse at run time; several callers load desc from tables, so
the USB bit may be among them), one word per checkpoint: 0x38 0x00860b00 (0xC5), 0x3C 0x52 (0xC6),
0x40 0x11000000 (0xC7), 0x44 0x1004108a (0xC8), 0x48 0x80 (0xC9), 0x4C 0x1003b1b0 (0xCA), 20 ms, 0xA8.
The words end at the stock dump values; bits EG sets at boot and clears later (r27) stay off.
Report as r32, marker +140 = 0xc1c20033.
''')

asm_anchor = "\n\n\ndef eg_powerup_asm(mode):"
assert src.count(asm_anchor) == 1
words = [(0x13c, 0x0f070000, 0xc1), (0x140, 0xcc900100, 0xc2), (0x144, 0xa019a000, 0xc3), (0x14c, 0x20080a0b, 0xc4),
         (0x138, 0x00860b00, 0xc5), (0x13c, 0x00000052, 0xc6), (0x140, 0x11000000, 0xc7), (0x144, 0x1004108a, 0xc8),
         (0x148, 0x00000080, 0xc9), (0x14c, 0x1003b1b0, 0xca)]
body = ['        movs r1,#0xb6', '        bl checkpoint', '        movw r4,#0x1000', '        movt r4,#0x0428']
for i in range(6):
    body += [f'        ldr r0,[r4,#0x{0x38 + 4 * i:x}]', f'        str r0,[r7,#{144 + 4 * i}]']
for alias, mask, stage in words:
    body += [f'        ldr r0,=0x{mask:08x}', f'        str.w r0,[r4,#0x{alias:x}]', '        dsb sy',
             '        movw r1,#4800', '        bl eg_delay', f'        movs r1,#0x{stage:02x}', '        bl checkpoint']
body += ['        ldr r1,=960000', '        bl eg_delay']
for i in range(6):
    body += [f'        ldr r0,[r4,#0x{0x38 + 4 * i:x}]', f'        str r0,[r7,#{168 + 4 * i}]']
body += ['        ldr r0,=0xc1c20033', '        str r0,[r7,#140]', '        movs r1,#0xa8', '        bl checkpoint']
src = src.replace(asm_anchor, """
# linux-r33: 0x04281038-4C up to the stock dump values (r32 boot-only bits first, then the run-time ones).
CLKSTOCK_ASM = '''
""" + '\n'.join(body) + """
'''
""" + asm_anchor)

old_check = "    if mode not in (False, True, 'domain', 'domain67', 'clocks', 'clkrst'):"
assert src.count(old_check) == 1
src = src.replace(old_check, "    if mode not in (False, True, 'domain', 'domain67', 'clocks', 'clkrst', 'clkstock'):")
old_ret = "            (CLKRST_ASM if mode == 'clkrst' else '') +"
assert src.count(old_ret) == 1
src = src.replace(old_ret, old_ret + "\n            (CLKSTOCK_ASM if mode == 'clkstock' else '') +")

old_arg = "    modes.add_argument('--eg-clkrst', action='store_true', help='r32: r28 domain + boot-only clock/reset words 0x04281038-4C')\n"
assert src.count(old_arg) == 1
src = src.replace(old_arg, old_arg + "    modes.add_argument('--eg-clkstock', action='store_true', help='r33: r32 + remaining stock bits of 0x04281038-4C')\n")
old_call = "write_kit(a.bundle, a.output, 'clkrst' if a.eg_clkrst else"
assert src.count(old_call) == 1
src = src.replace(old_call, "write_kit(a.bundle, a.output, 'clkstock' if a.eg_clkstock else 'clkrst' if a.eg_clkrst else")
P.write_text(src, encoding='utf-8')

R = Path(r'Z:\proshivka\линукс\sapp\read_z50_card.py')
r = R.read_text(encoding='utf-8')
assert 'r33' not in r
old_names = "    0xa7: 'r32: клоки/сбросы IP включены, пауза 20 мс прошла.',\n"
assert r.count(old_names) == 1
r = r.replace(old_names, old_names +
              "    0xc5: 'r33: 0x04281038 записан.', 0xc6: 'r33: 0x0428103C (остаток) записан.',\n"
              "    0xc7: 'r33: 0x04281040 (остаток) записан.', 0xc8: 'r33: 0x04281044 (остаток) записан.',\n"
              "    0xc9: 'r33: 0x04281048 записан.', 0xca: 'r33: 0x0428104C (остаток) записан.',\n"
              "    0xa8: 'r33: клоки/сбросы IP как в стоке, пауза 20 мс прошла.',\n")
old_cond = "    if k[0] == 0xc1c20032 or 0xc1 <= stage <= 0xc4 or stage == 0xb6:\n"
assert r.count(old_cond) == 1
r = r.replace(old_cond, "    if k[0] in (0xc1c20032, 0xc1c20033) or 0xc1 <= stage <= 0xca or stage == 0xb6:\n")
R.write_text(r, encoding='utf-8')
compile(r, str(R), 'exec')
print('ok')
