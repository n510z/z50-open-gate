"""linux-r36: loader mode 'stockall' = r35 'usbdom' + the rest of the stock USB-up state (USBCLK 2 snapshot)."""
from pathlib import Path

P = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
src = P.read_text(encoding='utf-8')
assert 'STOCKALL_ASM' not in src

doc_anchor = "+268/+272 0x04281030 before/after, +276/+280 0x0426A000 before/after (stock 0x1F, SAPP 0x0F).\n"
assert src.count(doc_anchor) == 1
src = src.replace(doc_anchor, doc_anchor + '''
linux-r36 (after linux-r35 on camera: 0x04281030 = stock, still dead; USBCLK 2 on stock EG1630WI took the
first full snapshot with USB up, camera-runs/usbclk3-*): mode 'stockall' = r35 plus every remaining
stock-with-USB-up word of the clock blocks, one step per checkpoint: D1 CLKSTOP 0x7C..0x88 = 0xFFFFFFFF,
0x01FFC1FF, 0x11FFFFC3, 0xEE (stock; r31 wrote the EG boot superset safely); D2 0x04280024 |= 1,
0x04280034 |= 0x50000000; D3 0x04281020 = 0x90000 (EG 0x1002c300; stock reads 0x10101); D4 0x04281034 |=
0x20000000 (FUN_101d95a6 style); D5..DA set aliases of 0x38-0x4C up to the stock words except 0x3C bits
1/4/6 (killed the card in r33); DB RAM_PD 0x04281058 = 0x20000000, 0x5C = 0 (stock; last, r29 hung on a
RAM_PD write in the kernel). 0xB9 before. Report +284 = 0xc1c20036, +288.. 18 words after (see reader).
''')

asm_anchor = "\n\n\ndef eg_powerup_asm(mode):"
assert src.count(asm_anchor) == 1
L = ['        movs r1,#0xb9', '        bl checkpoint', '        movw r4,#0x0000', '        movt r4,#0x0428']
for off, val in ((0x7c, 0xffffffff), (0x80, 0x01ffc1ff), (0x84, 0x11ffffc3), (0x88, 0xee)):
    L += [f'        ldr r0,=0x{val:08x}', f'        str.w r0,[r4,#0x{off:x}]']
L += ['        dsb sy', '        movw r1,#48000', '        bl eg_delay', '        movs r1,#0xd1', '        bl checkpoint',
      '        movw r4,#0x0000', '        movt r4,#0x0428',
      '        ldr r0,[r4,#0x24]', '        orr r0,r0,#1', '        str r0,[r4,#0x24]',
      '        ldr r0,[r4,#0x34]', '        orr r0,r0,#0x50000000', '        str r0,[r4,#0x34]',
      '        dsb sy', '        movw r1,#48000', '        bl eg_delay', '        movs r1,#0xd2', '        bl checkpoint',
      '        movw r4,#0x1000', '        movt r4,#0x0428',
      '        mov.w r0,#0x90000', '        str r0,[r4,#0x20]',
      '        dsb sy', '        movw r1,#48000', '        bl eg_delay', '        movs r1,#0xd3', '        bl checkpoint',
      '        movw r4,#0x1000', '        movt r4,#0x0428',
      '        ldr r0,[r4,#0x34]', '        orr r0,r0,#0x20000000', '        str r0,[r4,#0x34]',
      '        dsb sy', '        movw r1,#48000', '        bl eg_delay', '        movs r1,#0xd4', '        bl checkpoint']
for alias, mask, stage in ((0x138, 0x00860b00, 0xd5), (0x13c, 0x00080000, 0xd6), (0x140, 0x110b000f, 0xd7),
                           (0x144, 0x1004108a, 0xd8), (0x148, 0x00000080, 0xd9), (0x14c, 0x1033b1b0, 0xda)):
    L += ['        movw r4,#0x1000', '        movt r4,#0x0428', f'        ldr r0,=0x{mask:08x}',
          f'        str.w r0,[r4,#0x{alias:x}]', '        dsb sy', '        movw r1,#4800', '        bl eg_delay',
          f'        movs r1,#0x{stage:02x}', '        bl checkpoint']
L += ['        movw r4,#0x1000', '        movt r4,#0x0428', '        mov.w r0,#0x20000000', '        str r0,[r4,#0x58]',
      '        movs r0,#0', '        str r0,[r4,#0x5c]', '        dsb sy', '        ldr r1,=960000', '        bl eg_delay',
      '        movw r5,#0x0000', '        movt r5,#0x0428']
REPORT = ([('r5', o) for o in (0x78, 0x7c, 0x80, 0x84, 0x88, 0x24, 0x34)] +
          [('r4', o) for o in (0x20, 0x34, 0x38, 0x3c, 0x40, 0x44, 0x48, 0x4c, 0x58, 0x5c)])
for i, (reg, off) in enumerate(REPORT):
    L += [f'        ldr r0,[{reg},#0x{off:x}]', f'        str.w r0,[r7,#{288 + 4 * i}]']
L += ['        movw r5,#0xa000', '        movt r5,#0x0426', '        ldr r0,[r5]', f'        str.w r0,[r7,#{288 + 4 * len(REPORT)}]',
      '        ldr r0,=0xc1c20036', '        str.w r0,[r7,#284]', '        movs r1,#0xdb', '        bl checkpoint']
src = src.replace(asm_anchor, """
# linux-r36: the remaining stock-with-USB-up words of the clock blocks (USBCLK 2 snapshot), after r35.
STOCKALL_ASM = '''
""" + '\n'.join(L) + """
'''
""" + asm_anchor)

old_check = "    if mode not in (False, True, 'domain', 'domain67', 'clocks', 'clkrst', 'clkstock', 'clkmbox', 'usbdom'):"
assert src.count(old_check) == 1
src = src.replace(old_check, "    if mode not in (False, True, 'domain', 'domain67', 'clocks', 'clkrst', 'clkstock', 'clkmbox', 'usbdom', 'stockall'):")
old_ret = ("            (CLKRST_ASM if mode in ('clkrst', 'clkmbox', 'usbdom') else '') +\n"
           "            (MBOX_ASM if mode in ('clkmbox', 'usbdom') else '') +\n"
           "            (DOM8_ASM if mode == 'usbdom' else '') +")
assert src.count(old_ret) == 1
src = src.replace(old_ret, "            (CLKRST_ASM if mode in ('clkrst', 'clkmbox', 'usbdom', 'stockall') else '') +\n"
                           "            (MBOX_ASM if mode in ('clkmbox', 'usbdom', 'stockall') else '') +\n"
                           "            (DOM8_ASM if mode in ('usbdom', 'stockall') else '') +\n"
                           "            (STOCKALL_ASM if mode == 'stockall' else '') +")
old_arg = "    modes.add_argument('--eg-usbdom', action='store_true', help='r35: r34 + power domain 8 (0x04281030) as FUN_1024d00c')\n"
assert src.count(old_arg) == 1
src = src.replace(old_arg, old_arg + "    modes.add_argument('--eg-stockall', action='store_true', help='r36: r35 + the rest of the stock USB-up clock words')\n")
old_call = "write_kit(a.bundle, a.output, 'usbdom' if a.eg_usbdom else"
assert src.count(old_call) == 1
src = src.replace(old_call, "write_kit(a.bundle, a.output, 'stockall' if a.eg_stockall else 'usbdom' if a.eg_usbdom else")
P.write_text(src, encoding='utf-8')

R = Path(r'Z:\proshivka\линукс\sapp\read_z50_card.py')
r = R.read_text(encoding='utf-8')
assert 'r36' not in r
old_names = "    0xa9: 'r35: домен 8 включён как FUN_1024D00C.',\n"
assert r.count(old_names) == 1
r = r.replace(old_names, old_names +
              "    0xb9: 'r36: дальше стоковые клоки (CLKSTOP).', 0xd1: 'r36: CLKSTOP записан.',\n"
              "    0xd2: 'r36: 0x04280024/34 записаны.', 0xd3: 'r36: 0x04281020 = 0x90000 записан.',\n"
              "    0xd4: 'r36: 0x04281034 бит 29 записан.', 0xd5: 'r36: 0x04281038 (сток).', 0xd6: 'r36: 0x0428103C (сток).',\n"
              "    0xd7: 'r36: 0x04281040 (сток).', 0xd8: 'r36: 0x04281044 (сток).', 0xd9: 'r36: 0x04281048 (сток).',\n"
              "    0xda: 'r36: 0x0428104C (сток), дальше RAM_PD.', 0xdb: 'r36: RAM_PD как в стоке, всё записано.',\n")
anchor = "    if stage == 0xee or 0x80 <= stage <= 0x8a:\n"
assert r.count(anchor) == 1
r = r.replace(anchor, """    sa = struct.unpack_from('<19I', data, 284)
    if sa[0] == 0xc1c20036:
        names = ('80078', '8007C', '80080', '80084', '80088', '80024', '80034', '81020', '81034', '81038', '8103C',
                 '81040', '81044', '81048', '8104C', '81058', '8105C', '6A000')
        out.append('  r36 сток (после): ' + ' '.join(f'042{n}={v:x}' for n, v in zip(names, sa[1:])))
""" + anchor)
R.write_text(r, encoding='utf-8')
compile(r, str(R), 'exec')
print('ok')
