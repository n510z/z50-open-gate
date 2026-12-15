"""linux-r30: loader mode 'domain67' = r28 domain probe + power domain bits 6/7 of 0x04281028 (EG table entry 3)."""
from pathlib import Path

P = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
src = P.read_text(encoding='utf-8')
assert 'domain67' not in src

doc_anchor = 'Pin functions 0x04281000-14/24 (EG writes them between 0xA3 and 0xA4) are left as the boot ROM set them.\n'
doc_add = doc_anchor + '''
linux-r30 (after linux-r29c on camera, 2026-11-22: DWC3 RAM and GEVNTADR still dead with the r28 domain
on): mode 'domain67' adds the one domain still off under SAPP and on in stock, 0x04281028 power bit 6 /
isolation bit 7 (EG table 0x11D14298 entry 3; no EG runtime caller turns it on, the boot chain does).
After 0xA3: 0xB4 persisted before the writes, clear bit 6, 1 ms, clear bit 7, 1 ms (EG 0x101D9444 order),
0xA6; report+84/+80 = word before/after, +88 = 0x67000000 marks this mode.
'''
assert src.count(doc_anchor) == 1
src = src.replace(doc_anchor, doc_add)

asm_anchor = "\n\n\ndef eg_powerup_asm(mode):"
assert src.count(asm_anchor) == 1
src = src.replace(asm_anchor, """
# linux-r30: power domain bits 6 (power) / 7 (isolation) of 0x04281028, after the r28 domain step.
DOMAIN67_ASM = '''
        movs r1,#0xb4
        bl checkpoint
        movw r4,#0x1000
        movt r4,#0x0428
        ldr r0,[r4,#0x28]
        str r0,[r7,#84]
        bic r0,r0,#0x40
        str r0,[r4,#0x28]
        dsb sy
        movw r1,#48000
        bl eg_delay
        ldr r0,[r4,#0x28]
        bic r0,r0,#0x80
        str r0,[r4,#0x28]
        dsb sy
        movw r1,#48000
        bl eg_delay
        ldr r0,[r4,#0x28]
        str r0,[r7,#80]
        mov.w r0,#0x67000000
        str r0,[r7,#88]
        movs r1,#0xa6
        bl checkpoint
'''
""" + asm_anchor)

old_check = "    if mode not in (False, True, 'domain'):"
assert src.count(old_check) == 1
src = src.replace(old_check, "    if mode not in (False, True, 'domain', 'domain67'):")
old_ret = """            EG_POWERUP_ASM[domain:clocks] +
            '        pop {r4-r6,pc}\\n\\n' + EG_POWERUP_ASM[delay:])"""
assert src.count(old_ret) == 1, 'ret'
src = src.replace(old_ret, """            EG_POWERUP_ASM[domain:clocks] + (DOMAIN67_ASM if mode == 'domain67' else '') +
            '        pop {r4-r6,pc}\\n\\n' + EG_POWERUP_ASM[delay:])""")

old_arg = "    modes.add_argument('--eg-domain-only', action='store_true', help='r28: PLL and domain only; preserve GPIO and clocks')\n"
assert src.count(old_arg) == 1
src = src.replace(old_arg, old_arg + "    modes.add_argument('--eg-domain67', action='store_true', help='r30: r28 domain + domain bits 6/7')\n")
old_call = "write_kit(a.bundle, a.output, 'domain' if a.eg_domain_only else a.eg_powerup, a.kit)"
assert src.count(old_call) == 1
src = src.replace(old_call, "write_kit(a.bundle, a.output, 'domain67' if a.eg_domain67 else 'domain' if a.eg_domain_only else a.eg_powerup, a.kit)")
P.write_text(src, encoding='utf-8')

R = Path(r'Z:\proshivka\линукс\sapp\read_z50_card.py')
r = R.read_text(encoding='utf-8')
assert 'r30' not in r
old_names = "    0xa5: 'r27: мейлбокс 0x04287000, команды 0/1/3 отправлены.',\n"
assert r.count(old_names) == 1
r = r.replace(old_names, old_names +
              "    0xb4: 'r30: дальше включение домена 0x04281028 биты 6/7.',\n"
              "    0xa6: 'r30: домен 0x04281028 биты 6/7 включён (питание, 1 мс, изоляция).',\n")
old_line = """        out.append(f'  r27 включение EG: 0x04281028 0x{x[0]:08x} -> 0x{x[1]:08x}, ожидание {x[2] & 0x7fffffff:#x} тиков{lim}, '
                   f'0x04281030 0x{x[3]:08x}; клоки 0x04280084 = 0x{x[4]:08x}; 0x04281044 = 0x{x[5]:08x}; '
                   f'мейлбокс ответил на команды (биты 0,1,3) {x[6]:#x}; 0x0426A000 = {x[7]:#x}')
"""
assert r.count(old_line) == 1
r = r.replace(old_line, """        if x[6] == 0x67000000:
            out.append(f'  r28 домен 2/3: 0x04281028 0x{x[0]:08x} -> 0x{x[1]:08x}, ожидание {x[2] & 0x7fffffff:#x} тиков{lim}, '
                       f'0x04281030 0x{x[3]:08x}; 0x0426A000 = {x[7]:#x}')
            out.append(f'  r30 домен 6/7: 0x04281028 0x{x[5]:08x} -> 0x{x[4]:08x} (сток 0x31004110)')
        else:
""" + ''.join('    ' + l + '\n' for l in old_line.splitlines()))
R.write_text(r, encoding='utf-8')
print('ok')
