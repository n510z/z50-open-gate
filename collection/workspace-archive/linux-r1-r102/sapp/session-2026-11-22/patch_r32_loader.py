"""linux-r32: loader mode 'clkrst' = r28 'domain' + boot-only clock/reset enables of 0x04281038-4C."""
from pathlib import Path

P = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
src = P.read_text(encoding='utf-8')
assert 'CLKRST_ASM' not in src

doc_anchor = "+96..+112 = after, +116 = 0xc10c0001 marks this mode. GPIO aliases (r27 A2) and the mailbox stay out.\n"
assert src.count(doc_anchor) == 1
src = src.replace(doc_anchor, doc_anchor + '''
linux-r32 (after linux-r30/r31 on camera, 2026-11-22: domains and CLKSTOP at stock, DWC3 bus master still
dead): 0x04281038-4C are IP clock-enable/reset-release words with set (+0x100) and clear (+0x200) aliases,
like Sony CXD90045 CLKRST (IPCLKEN1 USB30DRD_ACLK, IPRESET2 PRST_USB30); EG drivers pulse their own bits
(clear, then set) through gpio_power_bits 0x101D9250/0x101D9288, the USB modules never do, and SAPP has
only 0x40 bit 11 and 0x44 bit 21. Mode 'clkrst' sets, through the set aliases, the stock bits that no EG
driver toggles (EG sets them once at boot in 0x10053884): 0x3C 0x0f070000, 0x40 0xcc900100,
0x44 0xa019a000, 0x4C 0x20080a0b, one word per checkpoint (0xC1..0xC4, 0xB6 before), then 20 ms.
Report +144..+164 = words 0x38-4C before, +168..+188 = after, +140 = 0xc1c20032 marks this mode.
The r30 domain 6/7 and r31 CLKSTOP steps are left out (the link stopped seeing SOFs in r30/r31).
''')

asm_anchor = "\n\n\ndef eg_powerup_asm(mode):"
assert src.count(asm_anchor) == 1
words = [(0x13c, 0x0f070000, 0xc1), (0x140, 0xcc900100, 0xc2), (0x144, 0xa019a000, 0xc3), (0x14c, 0x20080a0b, 0xc4)]
body = ['        movs r1,#0xb6', '        bl checkpoint', '        movw r4,#0x1000', '        movt r4,#0x0428']
for i in range(6):
    body += [f'        ldr r0,[r4,#0x{0x38 + 4 * i:x}]', f'        str r0,[r7,#{144 + 4 * i}]']
for alias, mask, stage in words:
    body += [f'        ldr r0,=0x{mask:08x}', f'        str.w r0,[r4,#0x{alias:x}]', '        dsb sy',
             '        movw r1,#4800', '        bl eg_delay', f'        movs r1,#0x{stage:02x}', '        bl checkpoint']
body += ['        ldr r1,=960000', '        bl eg_delay']
for i in range(6):
    body += [f'        ldr r0,[r4,#0x{0x38 + 4 * i:x}]', f'        str r0,[r7,#{168 + 4 * i}]']
body += ['        ldr r0,=0xc1c20032', '        str r0,[r7,#140]', '        movs r1,#0xa7', '        bl checkpoint']
src = src.replace(asm_anchor, """
# linux-r32: boot-only IP clock/reset enables 0x04281038-4C through the set aliases (EG 0x10053884 A2 subset).
CLKRST_ASM = '''
""" + '\n'.join(body) + """
'''
""" + asm_anchor)

old_check = "    if mode not in (False, True, 'domain', 'domain67', 'clocks'):"
assert src.count(old_check) == 1
src = src.replace(old_check, "    if mode not in (False, True, 'domain', 'domain67', 'clocks', 'clkrst'):")
old_ret = "            (CLOCKS_ASM if mode == 'clocks' else '') +"
assert src.count(old_ret) == 1
src = src.replace(old_ret, old_ret + "\n            (CLKRST_ASM if mode == 'clkrst' else '') +")

old_arg = "    modes.add_argument('--eg-clocks', action='store_true', help='r31: r30 + EG boot clock enables 0x04280078-88')\n"
assert src.count(old_arg) == 1
src = src.replace(old_arg, old_arg + "    modes.add_argument('--eg-clkrst', action='store_true', help='r32: r28 domain + boot-only clock/reset words 0x04281038-4C')\n")
old_call = "write_kit(a.bundle, a.output, 'clocks' if a.eg_clocks else"
assert src.count(old_call) == 1
src = src.replace(old_call, "write_kit(a.bundle, a.output, 'clkrst' if a.eg_clkrst else 'clocks' if a.eg_clocks else")
P.write_text(src, encoding='utf-8')

R = Path(r'Z:\proshivka\линукс\sapp\read_z50_card.py')
r = R.read_text(encoding='utf-8')
assert 'r32' not in r
old_names = "    0xb5: 'r31: дальше запись клоков EG 0x04280078-88.',\n"
assert r.count(old_names) == 1
r = r.replace(old_names, old_names +
              "    0xb6: 'r32: дальше включение клоков/сбросов IP 0x04281038-4C.',\n"
              "    0xc1: 'r32: 0x0428103C записан.', 0xc2: 'r32: 0x04281040 записан.',\n"
              "    0xc3: 'r32: 0x04281044 записан.', 0xc4: 'r32: 0x0428104C записан.',\n"
              "    0xa7: 'r32: клоки/сбросы IP включены, пауза 20 мс прошла.',\n")
anchor = "    if stage == 0xee or 0x80 <= stage <= 0x8a:\n"
assert r.count(anchor) == 1
r = r.replace(anchor, """    k = struct.unpack_from('<13I', data, 140)
    if k[0] == 0xc1c20032 or 0xc1 <= stage <= 0xc4 or stage == 0xb6:
        out.append('  r32 клоки/сбросы IP: ' + ', '.join(f'0x{0x04281038 + 4 * i:08x} 0x{k[1 + i]:08x} -> 0x{k[7 + i]:08x}' for i in range(6)))
""" + anchor)
R.write_text(r, encoding='utf-8')
compile(r, str(R), 'exec')
print('ok')
