#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""patch_r5.py: раунд 5 - модель теста синхронизируется с приложением.
A) сдвиг модели после del MYLOOK.NKC (меню теряет пункт);
B) обновление адреса resident-блока после переустановки (ADD LUTS);
C) sync(at2/at) - стартовый курсор по правилу приложения (slot_for_now, то же в 2.8);
D) постоянная проверка 300 файлов (GEN270 = пункт 299)."""
from pathlib import Path

P = Path(r'Z:\proshivka\mv10\apps\lutlab\test_lutlab2_v28.py')
s = P.read_text(encoding='utf-8')

# --- A: the shift after the deletion
old = """    del b.files['A:\\\\LUT\\\\MYLOOK.NKC']"""
assert s.count(old) == 1, s.count(old)
new = old + """
    # the app's menu drops the deleted file at the next scan (one entry fewer, everything after
    # MYLOOK shifts one up) - the model mirrors the application, it does not weaken anything
    shown.remove('MYLOOK.NKC'); index.pop('MYLOOK.NKC', None)
    unbind -= 1; convert -= 1; save -= 1; window -= 1; install -= 1; remove -= 1
    colour -= 1; ctest -= 1; preview -= 1
    zero -= 1; basea -= 1; baseb -= 1; baseuse -= 1; flat -= 1; pcbind -= 1; view -= 1; ramp -= 1
    total -= 1"""
s = s.replace(old, new)

# --- B: the resident block moves on the re-install
old = """    at[0] = index['LOG8']
    r = b.session(go(index['LOG8']) + ['OK'] + go(install) + ['OK'])
    check('ADD LUTS: the hook is disarmed for the camera test (armed 0, bindings cleared)',"""
assert s.count(old) == 1
new = """    at[0] = index['LOG8']
    r = b.session(go(index['LOG8']) + ['OK'] + go(install) + ['OK'])
    block = b.word(CELL + 4)     # the re-install moves the resident block: the checks read the new one
    check('ADD LUTS: the hook is disarmed for the camera test (armed 0, bindings cleared)',"""
s = s.replace(old, new)

# --- C1: sync() after the second model (idx2)
old = """    idx2 = {}
    for i, n in enumerate(shown2):
        idx2[n] = first_file + i"""
assert s.count(old) == 1
new = old + """

    SIG_NEAR = 64                                                   # the tolerance of the application

    def sig_near(a, c):
        return all(abs(x - y) <= SIG_NEAR for x, y in zip(a, c))

    def sync(t):
        \"\"\"The menu start cursor by the rule of the application (slot_for_now + the start loop;
        the identical rule exists in 2.8, so this is the intended behaviour, the model mirrors it):
        the bound curve of the current Picture Control, the curve for all in mode ALL/FROM ZERO,
        otherwise OFF.\"\"\"
        slot = -1
        if b.word(block + 0x3f04) or b.word(block + 4) == 0:        # FROM ZERO or mode ALL
            slot = 0 if b.word(block + 0x38) else -1                # armed: the curve for all
        else:
            sig = struct.unpack('<4H', b.read(block + 0x40, 8))
            found = -1
            for i in range(8):
                if b.word(block + 0x50 + 12 * i + 8) and sig_near(sig, struct.unpack('<4H', b.read(block + 0x50 + 12 * i, 8))):
                    found = i
            slot = found + 1 if found >= 0 else -1
        t[0] = 3                                                    # OFF
        if slot >= 0:
            nm = b.read(block + 0xb0 + 28 * slot, 28).split(b'\\0')[0].decode('ascii', 'replace')
            t[0] = idx2.get(nm, index.get(nm, 3))"""
s = s.replace(old, new)

# --- C2: the FROM ZERO zone sessions go through sync()
old = """    at[0] = 3
    r = b.session(go2(3) + ['OK', 'MENU'])                                # OFF: armed 0, no binding"""
assert s.count(old) == 1
s = s.replace(old, """    sync(at2)
    r = b.session(go2(3) + ['OK', 'MENU'])                                # OFF: armed 0, no binding""")

old = """    r = b.session(go2(idx2['B5HASSEY.NKC']) + ['OK'] + go2(idx2['B5ARCTIC.NKC']) + ['OK'] +
                  go2(idx2['B5TEALOR.NKC']) + ['OK', 'MENU'])"""
assert s.count(old) == 1
s = s.replace(old, """    sync(at2)
    r = b.session(go2(idx2['B5HASSEY.NKC']) + ['OK'] + go2(idx2['B5ARCTIC.NKC']) + ['OK'] +
                  go2(idx2['B5TEALOR.NKC']) + ['OK', 'MENU'])""")

old = """    r = b.session(go2(basea) + ['OK', 'MENU'])                            # SET BASE A: waits for a job"""
assert s.count(old) == 1
s = s.replace(old, """    sync(at2)
    r = b.session(go2(basea) + ['OK', 'MENU'])                            # SET BASE A: waits for a job""")

old = """    r = b.session(go2(baseb) + ['OK', 'MENU'])"""
assert s.count(old) == 1
s = s.replace(old, """    sync(at2)
    r = b.session(go2(baseb) + ['OK', 'MENU'])""")

old = """    at[0] = index['HASSEY']
    r = b.session(go(index['HASSEY']) + ['OK'] + go(zero) + ['OK'] + ['MENU'])   # HASSEY armed, FROM ZERO ON"""
assert s.count(old) == 1
s = s.replace(old, """    sync(at)
    r = b.session(go(index['HASSEY']) + ['OK'] + go(zero) + ['OK'] + ['MENU'])   # HASSEY armed, FROM ZERO ON""")

old = """    r = b.session(go2(flat) + ['OK', 'MENU'])                              # FLAT TABLES: IDENTITY"""
assert s.count(old) == 1
s = s.replace(old, """    sync(at2)
    r = b.session(go2(flat) + ['OK', 'MENU'])                              # FLAT TABLES: IDENTITY""")

old = """    r = b.session(go2(baseuse) + ['OK', 'MENU'])                           # BASE USE: B"""
assert s.count(old) == 1
s = s.replace(old, """    sync(at2)
    r = b.session(go2(baseuse) + ['OK', 'MENU'])                           # BASE USE: B""")

old = """    at2[0] = idx2['GEN000.NKC']
    r = b.session(go2(idx2['GEN005.NKC']) + ['OK', 'MENU'])"""
assert s.count(old) == 1
s = s.replace(old, """    sync(at2)
    r = b.session(go2(idx2['GEN005.NKC']) + ['OK', 'MENU'])""")

old = """    r = b.session(go2(pcbind) + ['OK', 'MENU'])"""
assert s.count(old) == 1
s = s.replace(old, """    sync(at2)
    r = b.session(go2(pcbind) + ['OK', 'MENU'])""")

old = """    r = b.session(go2(view) + ['OK', 'MENU'])"""
assert s.count(old) == 1
s = s.replace(old, """    sync(at2)
    r = b.session(go2(view) + ['OK', 'MENU'])""")

old = """    r = b.session(go2(ramp) + ['OK', 'MENU'])                              # DISP LUT TEST: RAMP"""
assert s.count(old) == 1
s = s.replace(old, """    sync(at2)
    r = b.session(go2(ramp) + ['OK', 'MENU'])                              # DISP LUT TEST: RAMP""")

old = """    r = b.session(go2(0) + ['OK', 'MENU'])                                 # MODE BY PICTURE CONTROL"""
assert s.count(old) == 1
s = s.replace(old, """    sync(at2)
    r = b.session(go2(0) + ['OK', 'MENU'])                                 # MODE BY PICTURE CONTROL""")

# --- D: 300 GEN files, the entry 260..299 check (the coordinator's test)
old = """    for i in range(6):
        b.files['A:\\\\LUT\\\\GEN%03d.NKC' % i] = b'NKC1' + ('GEN%03d' % i).ljust(12, chr(0)).encode() + \\
            b''.join(struct.pack('<206H', *gam22 + [0]) for _ in range(3))"""
assert s.count(old) == 1, s.count(old)
new = """    for i in range(300):    # GEN000..GEN299: FILES_MAX 512, the entries beyond the old 255
        gen = gam22 if i <= 5 else [(v * (i + 1)) // 301 for v in gam22]   # every file its own curve
        b.files['A:\\\\LUT\\\\GEN%03d.NKC' % i] = b'NKC1' + ('GEN%03d' % i).ljust(12, chr(0)).encode() + \\
            b''.join(struct.pack('<206H', *gen + [0]) for _ in range(3))"""
s = s.replace(old, new)

# the constant check itself, after the digest check
old = """    r = b.session(go2(pcbind) + ['OK', 'MENU'])"""
assert s.count(old) == 1
new = """    # ---- the coordinator's check: an entry with the index 260..299 is read and applied exactly
    sync(at2)
    r = b.session(go2(idx2['GEN270.NKC']) + ['OK', 'MENU'])               # the entry 299 of the menu
    gen270 = [(v * 271) // 301 for v in gam22t[1]]
    log = b.files.get('A:\\\\LUTLAB.TXT', b'').decode('ascii', 'replace')
    check('the file beyond 256: GEN270.NKC (the menu entry %d) is read and applied exactly (its curve GAMMA22*271/301)' % idx2['GEN270.NKC'],
          r == 0x600d and 'SET GEN270.NKC' in log and both([gen270] * 3) and b.imp_table(0, 0)[:205] != gam22t[1])

    r = b.session(go2(pcbind) + ['OK', 'MENU'])"""
s = s.replace(old, new)

P.write_text(s, encoding='utf-8', newline='')
print('patch_r5: applied')
