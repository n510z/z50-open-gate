"""linux-r35: loader mode 'usbdom' = r34 'clkmbox' + power domain 8 (0x04281030) as EG FUN_1024d00c(0)."""
from pathlib import Path

P = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
src = P.read_text(encoding='utf-8')
assert 'DOM8_ASM' not in src

doc_anchor = "+228 = answered bits (bit n = command n), +232..+260 words after. Pin words 0x04281000-14 stay out.\n"
assert src.count(doc_anchor) == 1
src = src.replace(doc_anchor, doc_anchor + '''
linux-r35 (after linux-r34 on camera: mailbox answered 0/1/3, status 0x3F -> 0x34; and USBCLK on stock
EG1630WI, 2026-11-22: before the USB power-up the stock DWC3 reads exactly like SAPP (GEVNTADR 0, window 0,
GDBGBMU 0, glue 0x408, PHY 0), so the dead bus master is the normal pre-init state; stock vs SAPP still
differ in 0x04281030 = 0x09032C00 vs 0x3F001303): power domain 8 of the EG table (0x04281030, power bit 0,
isolation bit 1) is turned off by the USB module (0x1036bad2 -> FUN_1024a8b0) and set up by FUN_1024d00c(0):
domain 8 off (bits 0/1 set), FUN_101d93d2 fields &0xfff800fb | 0x32c00 (only while isolated), domain on
(bit 0 clear, 1 ms, bit 1 clear, FUN_101d9444), FUN_101d9418(9): bits 24-29 = 9 (only with bits 0/1 clear).
From the SAPP word this ends at the stock 0x09032C00. 0xB8 before, 0xA9 after. Report +264 = 0xc1c20035,
+268/+272 0x04281030 before/after, +276/+280 0x0426A000 before/after (stock 0x1F, SAPP 0x0F).
''')

asm_anchor = "\n\n\ndef eg_powerup_asm(mode):"
assert src.count(asm_anchor) == 1
src = src.replace(asm_anchor, """
# linux-r35: EG FUN_1024d00c(0) on power domain 8 (0x04281030), after r34.
DOM8_ASM = '''
        movs r1,#0xb8
        bl checkpoint
        movw r4,#0x1000
        movt r4,#0x0428
        movw r5,#0xa000
        movt r5,#0x0426
        ldr r0,[r4,#0x30]
        str.w r0,[r7,#268]
        ldr r0,[r5]
        str.w r0,[r7,#276]
        ldr r0,[r4,#0x30]
        orr r0,r0,#3
        str r0,[r4,#0x30]
        dsb sy
        movw r1,#48000
        bl eg_delay
        ldr r0,[r4,#0x30]
        ldr r1,=0xfff800fb
        ands r0,r1
        ldr r1,=0x00032c00
        orrs r0,r1
        str r0,[r4,#0x30]
        dsb sy
        ldr r0,[r4,#0x30]
        bic r0,r0,#1
        str r0,[r4,#0x30]
        dsb sy
        movw r1,#48000
        bl eg_delay
        ldr r0,[r4,#0x30]
        bic r0,r0,#2
        str r0,[r4,#0x30]
        dsb sy
        ldr r0,[r4,#0x30]
        ldr r1,=0xc0ffffff
        ands r0,r1
        orr r0,r0,#0x09000000
        str r0,[r4,#0x30]
        dsb sy
        movw r1,#48000
        bl eg_delay
        ldr r0,[r4,#0x30]
        str.w r0,[r7,#272]
        ldr r0,[r5]
        str.w r0,[r7,#280]
        ldr r0,=0xc1c20035
        str.w r0,[r7,#264]
        movs r1,#0xa9
        bl checkpoint
'''
""" + asm_anchor)

old_check = "    if mode not in (False, True, 'domain', 'domain67', 'clocks', 'clkrst', 'clkstock', 'clkmbox'):"
assert src.count(old_check) == 1
src = src.replace(old_check, "    if mode not in (False, True, 'domain', 'domain67', 'clocks', 'clkrst', 'clkstock', 'clkmbox', 'usbdom'):")
old_ret = ("            (CLKRST_ASM if mode in ('clkrst', 'clkmbox') else '') +\n"
           "            (MBOX_ASM if mode == 'clkmbox' else '') +")
assert src.count(old_ret) == 1
src = src.replace(old_ret, "            (CLKRST_ASM if mode in ('clkrst', 'clkmbox', 'usbdom') else '') +\n"
                           "            (MBOX_ASM if mode in ('clkmbox', 'usbdom') else '') +\n"
                           "            (DOM8_ASM if mode == 'usbdom' else '') +")

old_arg = "    modes.add_argument('--eg-clkmbox', action='store_true', help='r34: r32 + EG boot mailbox commands 0, 1, 3')\n"
assert src.count(old_arg) == 1
src = src.replace(old_arg, old_arg + "    modes.add_argument('--eg-usbdom', action='store_true', help='r35: r34 + power domain 8 (0x04281030) as FUN_1024d00c')\n")
old_call = "write_kit(a.bundle, a.output, 'clkmbox' if a.eg_clkmbox else"
assert src.count(old_call) == 1
src = src.replace(old_call, "write_kit(a.bundle, a.output, 'usbdom' if a.eg_usbdom else 'clkmbox' if a.eg_clkmbox else")
P.write_text(src, encoding='utf-8')

R = Path(r'Z:\proshivka\линукс\sapp\read_z50_card.py')
r = R.read_text(encoding='utf-8')
assert 'r35' not in r
old_names = "    0xb7: 'r34: дальше команды 0/1/3 в мейлбокс 0x04287000.',\n"
assert r.count(old_names) == 1
r = r.replace(old_names, old_names + "    0xb8: 'r35: дальше включение домена 8 (0x04281030).',\n"
                                     "    0xa9: 'r35: домен 8 включён как FUN_1024D00C.',\n")
anchor = "    if stage == 0xee or 0x80 <= stage <= 0x8a:\n"
assert r.count(anchor) == 1
r = r.replace(anchor, """    d8 = struct.unpack_from('<5I', data, 264)
    if d8[0] == 0xc1c20035:
        out.append(f'  r35 домен 8: 0x04281030 0x{d8[1]:08x} -> 0x{d8[2]:08x} (сток 0x09032c00); '
                   f'0x0426A000 0x{d8[3]:x} -> 0x{d8[4]:x} (сток 0x1f)')
""" + anchor)
R.write_text(r, encoding='utf-8')
compile(r, str(R), 'exec')
print('ok')
