"""linux-r31: loader mode 'clocks' = r30 'domain67' + EG boot clock enables 0x04280078-88 (never ran on camera)."""
from pathlib import Path

P = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
src = P.read_text(encoding='utf-8')
assert 'CLOCKS_ASM' not in src

doc_anchor = "0xA6; report+84/+80 = word before/after, +88 = 0x67000000 marks this mode.\n"
assert src.count(doc_anchor) == 1
src = src.replace(doc_anchor, doc_anchor + '''
linux-r31 (after linux-r30 on camera, 2026-11-22: 0x04281028 = stock 0x31004110, DWC3 RAM still dead):
mode 'clocks' adds the EG boot clock write 0x04280078-88 (0x73ffffff, ~0, 0x01ffc1ff, 0x31ffffff, 0x4ee)
after 0xA6. EG sets nearly every bit at boot and drivers clear single bits later; the stock USB-mode
dump keeps 0xb1c1f8/0xf0c1c0/0x11f7ffc3/0xee and the TG bits clear, so a set bit most likely means the
clock runs, and under SAPP (all 0) the DWC3 bus master (BMU: GEVNTADR, DEPCMDPAR, GDBGBMU) would have
no clock. 0xB5 persisted before the writes, 1 ms, 0xA4. Report +120..+136 = words before,
+96..+112 = after, +116 = 0xc10c0001 marks this mode. GPIO aliases (r27 A2) and the mailbox stay out.
''')

asm_anchor = "\n\n\ndef eg_powerup_asm(mode):"
assert src.count(asm_anchor) == 1
src = src.replace(asm_anchor, """
# linux-r31: EG boot clock enables (EG 0x10053884 A4 values), after the r30 domain step.
CLOCKS_ASM = '''
        movs r1,#0xb5
        bl checkpoint
        movw r4,#0x0000
        movt r4,#0x0428
        ldr r0,[r4,#0x78]
        str r0,[r7,#120]
        ldr r0,[r4,#0x7c]
        str r0,[r7,#124]
        ldr r0,[r4,#0x80]
        str r0,[r7,#128]
        ldr r0,[r4,#0x84]
        str r0,[r7,#132]
        ldr r0,[r4,#0x88]
        str r0,[r7,#136]
        ldr r0,=0x73ffffff
        str r0,[r4,#0x78]
        mov.w r0,#-1
        str r0,[r4,#0x7c]
        ldr r0,=0x01ffc1ff
        str.w r0,[r4,#0x80]
        ldr r0,=0x31ffffff
        str.w r0,[r4,#0x84]
        movw r0,#0x4ee
        str.w r0,[r4,#0x88]
        dsb sy
        movw r1,#48000
        bl eg_delay
        ldr r0,[r4,#0x78]
        str r0,[r7,#96]
        ldr r0,[r4,#0x7c]
        str r0,[r7,#100]
        ldr r0,[r4,#0x80]
        str r0,[r7,#104]
        ldr r0,[r4,#0x84]
        str r0,[r7,#108]
        ldr r0,[r4,#0x88]
        str r0,[r7,#112]
        ldr r0,=0xc10c0001
        str r0,[r7,#116]
        movs r1,#0xa4
        bl checkpoint
'''
""" + asm_anchor)

old_check = "    if mode not in (False, True, 'domain', 'domain67'):"
assert src.count(old_check) == 1
src = src.replace(old_check, "    if mode not in (False, True, 'domain', 'domain67', 'clocks'):")
old_ret = "EG_POWERUP_ASM[domain:clocks] + (DOMAIN67_ASM if mode == 'domain67' else '') +"
assert src.count(old_ret) == 1
src = src.replace(old_ret, "EG_POWERUP_ASM[domain:clocks] + (DOMAIN67_ASM if mode in ('domain67', 'clocks') else '') +\n"
                           "            (CLOCKS_ASM if mode == 'clocks' else '') +")

old_arg = "    modes.add_argument('--eg-domain67', action='store_true', help='r30: r28 domain + domain bits 6/7')\n"
assert src.count(old_arg) == 1
src = src.replace(old_arg, old_arg + "    modes.add_argument('--eg-clocks', action='store_true', help='r31: r30 + EG boot clock enables 0x04280078-88')\n")
old_call = "write_kit(a.bundle, a.output, 'domain67' if a.eg_domain67 else"
assert src.count(old_call) == 1
src = src.replace(old_call, "write_kit(a.bundle, a.output, 'clocks' if a.eg_clocks else 'domain67' if a.eg_domain67 else")
P.write_text(src, encoding='utf-8')

R = Path(r'Z:\proshivka\линукс\sapp\read_z50_card.py')
r = R.read_text(encoding='utf-8')
assert 'r31' not in r
old_names = "    0xa6: 'r30: домен 0x04281028 биты 6/7 включён (питание, 1 мс, изоляция).',\n"
assert r.count(old_names) == 1
r = r.replace(old_names, old_names +
              "    0xb5: 'r31: дальше запись клоков EG 0x04280078-88.',\n")
r = r.replace("0xa4: 'r27: клоки 0x04280078-88 включены.'", "0xa4: 'r27/r31: клоки 0x04280078-88 включены.'")
old_line = "            out.append(f'  r30 домен 6/7: 0x04281028 0x{x[5]:08x} -> 0x{x[4]:08x} (сток 0x31004110)')\n"
assert r.count(old_line) == 1
r = r.replace(old_line, old_line + """    c = struct.unpack_from('<11I', data, 96)
    if c[5] == 0xc10c0001:
        out.append('  r31 клоки 0x04280078-88: ' + ', '.join(f'+0x{0x78 + 4 * i:02x} 0x{c[6 + i]:08x} -> 0x{c[i]:08x}' for i in range(5)))
""")
R.write_text(r, encoding='utf-8')
print('ok')
