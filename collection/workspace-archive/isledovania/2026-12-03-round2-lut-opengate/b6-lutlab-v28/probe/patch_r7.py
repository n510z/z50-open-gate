#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""patch_r7.py: раунд 7.
1) Банки PDATA: у каждого P своя область 0x4000 - таблицы и applier одного job не перезаписываются
   другим build_p (общий PDATA был корнем 8 substance-FAIL раунда 6);
2) imp_config выводит банк из p_bytes[0] (p[0] = P_APPLIER банка) и пишет заголовок в базу банка;
3) приложение: при старте меню log_base(0)/log_base(1) по base_have - классы BASE попадают в
   журнал и после перезапуска (на камере ветка простоя делает это при живом меню; в стенде
   захват происходит между сессиями);
4) тест: проверка классов переносится за HASSEY+FROM ZERO ON; G-конъюнкция BASE A читает G банка
   P_FLAT."""
from pathlib import Path

T = Path(r'Z:\proshivka\mv10\apps\lutlab\test_lutlab2_v28.py')
s = T.read_text(encoding='utf-8')

# --- 1: build_p with banks
old = """    def build_p(self, applier, matrix, t65=100, t129=8, t162=0x30, t130=0x40, t257=0, curves=None):
        \"\"\"A synthetic P of a job (53 pointers, only the located slots are non-zero):
        applier = the six bytes +0x26..+0x2b, matrix = the nine signed numbers of the CSC matrix A
        (12-bit, units of 512), the tables are deterministic so the registers can be checked.\"\"\"
        mu = self.mu
        p = [0] * 53
        p[0] = P_APPLIER; p[0x10] = P_10PTRS; p[0x11] = P_11PTRS; p[0x15] = P_G; p[0x17] = P_SPTRS
        p[0x19] = P_19PTRS; p[0x22] = P_22CELL                          # P[0x22] -> a cell with the pointer
        for k in range(5):
            p[0x23 + k] = P_129CELLS + 4 * k                            # one cell each
        mu.mem_write(P_APPLIER, bytes(0x40))
        mu.mem_write(P_APPLIER + 0x26, bytes(applier))
        g = bytearray(0xb0)
        for i, v in enumerate(list(matrix) + [0]):
            struct.pack_into('<H', g, i * 2, v & 0xfff)
        mu.mem_write(P_G, bytes(g))
        if curves is None:
            curves = [make_luts.STOCK] * 3
        mu.mem_write(P_SPTRS, struct.pack('<6I', *[P_STBL + k * 0x200 for k in range(6)]))
        for k in range(6):
            mu.mem_write(P_STBL + k * 0x200, struct.pack('<205H', *curves[k >> 1]) + b'\\0\\0')
        mu.mem_write(P_19PTRS, struct.pack('<6I', *[P_19TBL + k * 0x108 for k in range(6)]))  # direct pointers
        for k in range(6):
            mu.mem_write(P_19TBL + k * 0x108, struct.pack('<66H', *([t65 + k] * 65 + [0])))
        mu.mem_write(P_22CELL, struct.pack('<I', P_T257))
        mu.mem_write(P_T257, struct.pack('<258H', *[t257 + i * 32 for i in range(257)] + [0]))
        for k in range(5):
            mu.mem_write(P_129CELLS + 4 * k, struct.pack('<I', P_129TBL + k * 0x108))
            mu.mem_write(P_129TBL + k * 0x108, struct.pack('<130H', *([t129 + k] * 129 + [0])))
        mu.mem_write(P_10PTRS, struct.pack('<2I', P_10A, P_10B))
        mu.mem_write(P_10A, struct.pack('<162H', *([t162] * 162)))
        mu.mem_write(P_10B, struct.pack('<130H', *([t130] * 130)))
        mu.mem_write(P_11PTRS, struct.pack('<2I', P_11A, P_11B))
        mu.mem_write(P_11A, struct.pack('<162H', *([t162 + 1] * 162)))
        mu.mem_write(P_11B, struct.pack('<130H', *([t130 + 1] * 130)))
        return struct.pack('<53I', *p)"""
assert s.count(old) == 1, 'build_p anchor'
new = """    def build_p(self, applier, matrix, t65=100, t129=8, t162=0x30, t130=0x40, t257=0, curves=None, bank=None):
        \"\"\"A synthetic P of a job (53 pointers, only the located slots are non-zero):
        applier = the six bytes +0x26..+0x2b, matrix = the nine signed numbers of the CSC matrix A
        (12-bit, units of 512), the tables are deterministic so the registers can be checked.
        Every P gets its own PDATA bank of 0x4000 bytes: the tables and the applier of one job are
        not overwritten by another build (round 6: the shared PDATA made every later job read the
        last built P).\"\"\"
        mu = self.mu
        if bank is None:
            bank = self.p_bank
            self.p_bank += 1
        base = PDATA + bank * 0x4000
        p = [0] * 53
        p[0] = base + 0x100; p[0x10] = base + 0x2A00; p[0x11] = base + 0x2E00; p[0x15] = base + 0x200; p[0x17] = base + 0x400
        p[0x19] = base + 0x1100; p[0x22] = base + 0x1C10                # P[0x22] -> a cell with the pointer
        for k in range(5):
            p[0x23 + k] = base + 0x2300 + 4 * k                         # one cell each
        mu.mem_write(base + 0x100, bytes(0x40))
        mu.mem_write(base + 0x100 + 0x26, bytes(applier))
        g = bytearray(0xb0)
        for i, v in enumerate(list(matrix) + [0]):
            struct.pack_into('<H', g, i * 2, v & 0xfff)
        mu.mem_write(base + 0x200, bytes(g))
        if curves is None:
            curves = [make_luts.STOCK] * 3
        mu.mem_write(base + 0x400, struct.pack('<6I', *[base + 0x500 + k * 0x200 for k in range(6)]))
        for k in range(6):
            mu.mem_write(base + 0x500 + k * 0x200, struct.pack('<205H', *curves[k >> 1]) + b'\\0\\0')
        mu.mem_write(base + 0x1100, struct.pack('<6I', *[base + 0x1300 + k * 0x108 for k in range(6)]))  # direct pointers
        for k in range(6):
            mu.mem_write(base + 0x1300 + k * 0x108, struct.pack('<66H', *([t65 + k] * 65 + [0])))
        mu.mem_write(base + 0x1C10, struct.pack('<I', base + 0x1A00))
        mu.mem_write(base + 0x1A00, struct.pack('<258H', *[t257 + i * 32 for i in range(257)] + [0]))
        for k in range(5):
            mu.mem_write(base + 0x2300 + 4 * k, struct.pack('<I', base + 0x2400 + k * 0x108))
            mu.mem_write(base + 0x2400 + k * 0x108, struct.pack('<130H', *([t129 + k] * 129 + [0])))
        mu.mem_write(base + 0x2A00, struct.pack('<2I', base + 0x2B00, base + 0x2D00))
        mu.mem_write(base + 0x2B00, struct.pack('<162H', *([t162] * 162)))
        mu.mem_write(base + 0x2D00, struct.pack('<130H', *([t130] * 130)))
        mu.mem_write(base + 0x2E00, struct.pack('<2I', base + 0x2F00, base + 0x3100))
        mu.mem_write(base + 0x2F00, struct.pack('<162H', *([t162 + 1] * 162)))
        mu.mem_write(base + 0x3100, struct.pack('<130H', *([t130 + 1] * 130)))
        return struct.pack('<53I', *p)"""
s = s.replace(old, new)

# --- 2: imp_config writes the header into the bank of this P
old = """        mu = self.mu
        mu.mem_write(PDATA, p_bytes)"""
assert s.count(old) == 1, 'imp_config anchor'
new = """        mu = self.mu
        bank = (struct.unpack_from('<I', p_bytes, 0)[0] - PDATA) // 0x4000   # p[0] = the applier pointer of its bank
        mu.mem_write(PDATA + bank * 0x4000, p_bytes)"""
s = s.replace(old, new)

# --- the bank counter
old = """        self.imp = {}
        self.lcd_writes = []"""
assert s.count(old) == 1, 'init anchor'
new = """        self.imp = {}
        self.p_bank = 0
        self.lcd_writes = []"""
s = s.replace(old, new)

# --- 3: the BASE A G conjunct reads the G of P_FLAT's bank
old = """          and b.read(block + 0x4cc4 + 0xb0, 6) == bytes([0x20, 0x21, 0x22, 0x23, 0x24, 0x25])
          and b.read(block + 0x4cc4, 0xb0) == b.read(P_G, 0xb0)"""
assert s.count(old) == 1, 'baseA G anchor'
new = """          and b.read(block + 0x4cc4 + 0xb0, 6) == bytes([0x20, 0x21, 0x22, 0x23, 0x24, 0x25])
          and b.read(block + 0x4cc4, 0xb0) == b.read(struct.unpack_from('<I', P_FLAT, 0x15 * 4)[0], 0xb0)"""
s = s.replace(old, new)

# --- 4: the classes check moves behind HASSEY + FROM ZERO ON (both bases captured by then,
#        the app logs them at the menu start)
old = """    log = b.files.get('A:\\\\LUTLAB.TXT', b'').decode('ascii', 'replace')
    print('R6 CLASSES: A', 'BASE A CAPTURED' in log, 'B', 'BASE B CAPTURED' in log,
          'class', 'CLASS LIKELY' in log, 'loglen', len(log))
    check('the log tells the BASE classes (the mono status register as the class hint)',
          'BASE A CAPTURED' in log and 'BASE B CAPTURED' in log and 'CLASS LIKELY' in log)
"""
assert s.count(old) == 1, 'classes anchor'
s = s.replace(old, '')
old2 = """          and b.word(block + 0x3f20) > 0)
"""
assert s.count(old2) == 1, 'mono tail anchor'
new2 = old2 + """    log = b.files.get('A:\\\\LUTLAB.TXT', b'').decode('ascii', 'replace')
    check('the log tells the BASE classes (the mono status register as the class hint); '
          'the app logs them at the menu start after the captures',
          'BASE A CAPTURED' in log and 'BASE B CAPTURED' in log and 'CLASS LIKELY' in log)
"""
s = s.replace(old2, new2)
T.write_text(s, encoding='utf-8', newline='')

# --- 5: the app: log_base at the menu start
C = Path(r'Z:\proshivka\mv10\apps\lutlab\lutlab2_v28.c')
c = C.read_text(encoding='utf-8')
old = """    log_value("CARD FILES", file_count);
    if (files_skipped) { log_value("NAMES TOO LONG OR NOT ASCII", files_skipped); }"""
assert c.count(old) == 1, 'app anchor'
new = """    log_value("CARD FILES", file_count);
    if (files_skipped) { log_value("NAMES TOO LONG OR NOT ASCII", files_skipped); }
    if (block && block->base_have) {                                /* the classes of the captured BASEs:
                                                                       the capture may have happened while the menu was closed */
        if (block->base_have & 1u) { log_base(0); }
        if (block->base_have & 2u) { log_base(1); }
    }"""
c = c.replace(old, new)
C.write_text(c, encoding='utf-8', newline='')
print('patch_r7: applied (banks + imp_config bank + app log_base + classes check moved)')
