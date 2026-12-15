from pathlib import Path
R = Path(r'Z:\proshivka\линукс\sapp\read_z50_card.py')
r = R.read_text(encoding='utf-8')
block = """    c = struct.unpack_from('<11I', data, 96)
    if c[5] == 0xc10c0001:
        out.append('  r31 клоки 0x04280078-88: ' + ', '.join(f'+0x{0x78 + 4 * i:02x} 0x{c[6 + i]:08x} -> 0x{c[i]:08x}' for i in range(5)))
"""
assert r.count(block) == 1
r = r.replace(block, '')
anchor = "    if stage == 0xee or 0x80 <= stage <= 0x8a:\n"
assert r.count(anchor) == 1
r = r.replace(anchor, block + anchor)
R.write_text(r, encoding='utf-8')
compile(r, str(R), 'exec')
print('ok')
