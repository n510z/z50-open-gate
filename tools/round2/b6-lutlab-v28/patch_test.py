#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""patch_test.py v9: правки ожиданий после переноса GEN/B5 в конец + ключ KeyError + SyntaxWarning."""
PATH = r'Z:\proshivka\mv10\apps\lutlab\test_lutlab2_v28.py'
s = open(PATH, encoding='utf-8').read()
NL = chr(10)

# 1) CONVERT ALL: B5* не на карте во время сессии 2 — их NKC2 проверяется в конце
old1 = ("""    worst = 0
    converted = 0
    for n, tables in reference.items():
        data = b.files.get('A:\\\\LUT\\\\' + n + '.NKC')""")
new1 = ("""    worst = 0
    converted = 0
    convert_keys = [n for n in reference if not n.startswith('B5')]      # B5*.NKC join the card later (checked there)
    for n, tables in reference.items():
        if n.startswith('B5'):
            continue
        data = b.files.get('A:\\\\LUT\\\\' + n + '.NKC')""")
assert old1 in s, 'nf1'
s = s.replace(old1, new1)
old2 = ("""    check('CONVERT ALL: %d of %d .cube saved as .NKC, worst difference to the reference %d' % (converted, len(reference), worst),
          converted == len(reference) and worst <= 3)""")
new2 = ("""    check('CONVERT ALL: %d of %d .cube saved as .NKC, worst difference to the reference %d' % (converted, len(convert_keys), worst),
          converted == len(convert_keys) and worst <= 3)""")
assert old2 in s, 'nf2'
s = s.replace(old2, new2)

# 2) SAVE CAPTURE: без условия BASE (BASE-захваты проверяются в конце)
old3 = """          len(b.files.get('A:\\\\LUTLAB.BIN', b'')) == 0x8054 and len(b.files.get('A:\\\\LUTLAB.LCD', b'')) == 0x400
          and capture[16:16 + 410] == struct.pack('<205H', *STOCK)
          and 'BASE A CAPTURED' in b.files.get('A:\\\\LUTLAB.TXT', b'').decode('ascii', 'replace'))"""
new3 = """          len(b.files.get('A:\\\\LUTLAB.BIN', b'')) == 0x8054 and len(b.files.get('A:\\\\LUTLAB.LCD', b'')) == 0x400
          and capture[16:16 + 410] == struct.pack('<205H', *STOCK))"""
assert old3 in s, 'nf3'
s = s.replace(old3, new3)

# 3) through-hooks: только процессор 0 -> g_have = 1; после firmware_load loads = (2, 1)
old4 = """    b.imp.clear()
    b.imp_config(P_STD, processors=(0,))
    check('imp_config through the hooks: both processors get LOG10, the firmware matrix is left alone, G captured',
          b.imp_table(0, 0)[:205] == log10[0] and b.imp_table(0, 1)[:205] == log10[0] and b.matrix(0) == FW_MATRIX
          and b.read(block + 0x3d20, 20) == b.read(P_G, 20) and b.word(block + 0x3e80) == 3)"""
new4 = """    b.imp.clear()
    b.imp_config(P_STD, processors=(0,))
    check('imp_config through the hooks: processor 0 gets LOG10, the firmware matrix is left alone, G captured',
          b.imp_table(0, 0)[:205] == log10[0] and b.imp_table(0, 1)[:205] == log10[0] and b.matrix(0) == FW_MATRIX
          and b.read(block + 0x3d20, 20) == b.read(P_G, 20) and b.word(block + 0x3e80) == 1)"""
assert old4 in s, 'nf4'
s = s.replace(old4, new4)
old5 = "struct.unpack('<2I', b.read(block + 0xc, 8)) == (1, 1) and struct.unpack('<2I', b.read(block + 0x14, 8)) == (H0, H1)"
new5 = "struct.unpack('<2I', b.read(block + 0xc, 8)) == (2, 1) and struct.unpack('<2I', b.read(block + 0x14, 8)) == (H0, H1)"
assert old5 in s, 'nf5'
s = s.replace(old5, new5)

# 4) KeyError GEN000 + SyntaxWarning
old6 = "    at[0] = index['GEN000.NKC']"
new6 = "    at2[0] = idx2['GEN000.NKC']"
assert old6 in s, 'nf6'
s = s.replace(old6, new6)
old7 = "    log = b.files.get('A:\\LUTLAB.TXT', b'').decode('ascii', 'replace')"
cnt = s.count(old7)
s = s.replace(old7, "    log = b.files.get('A:\\\\LUTLAB.TXT', b'').decode('ascii', 'replace')")
print('fixed \\L x%d' % cnt)

open(PATH, 'w', encoding='utf-8', newline='').write(s)
print('patched v9')
