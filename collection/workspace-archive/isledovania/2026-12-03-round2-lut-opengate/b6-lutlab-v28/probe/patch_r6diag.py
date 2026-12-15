#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""patch_r6diag.py: диагностика перед 10 проверками зоны FROM ZERO (значения конъюнктов)."""
from pathlib import Path

P = Path(r'Z:\proshivka\mv10\apps\lutlab\test_lutlab2_v28.py')
s = P.read_text(encoding='utf-8')
n = 0

def ins(anchor, diag):
    global s, n
    assert s.count(anchor) == 1, (anchor[:60], s.count(anchor))
    s = s.replace(anchor, diag + anchor)
    n += 1

ins("""    check('FROM ZERO OFF: every MMIO write equals the stock run byte in byte (the whole imp_config with a MONO-like P on input)',
          got_off == stock_imp)""",
    """    _d = sorted(set(stock_imp) | set(got_off))
    _diff = [(hex(a), stock_imp.get(a), got_off.get(a)) for a in _d if stock_imp.get(a) != got_off.get(a)][:6]
    print('R6 OFF: n_stock', len(stock_imp), 'n_got', len(got_off), 'diffs', _diff)
""")
ins("""    check('B5 NKC2 files (1272 bytes, curves + matrix) accepted by nkc_load: HASSEY and ARCTIC loaded '
          '(SET lines in the log), TEAL_ORANGE applied with its own matrix',""",
    """    print('R6 B5: setH', 'SET B5HASSEY.NKC' in log, 'setA', 'SET B5ARCTIC.NKC' in log,
          'bothTeal', both(reference['B5TEALOR']), 'mx', b.matrix(0) == mixed(colour_yc(m9_teal)),
          'mx0', b.matrix(0))
""")
ins("""    check('SET BASE A: the fields of the Picture Control are captured, the capture job itself stays stock',""",
    """    print('R6 BASEA: have', b.word(block + 0x3f14), 'done', b.word(block + 0x3f18),
          'ap', b.read(block + 0x4cc4 + 0xb0, 6).hex(),
          'g_eq', b.read(block + 0x4cc4, 0xb0) == b.read(P_G, 0xb0),
          'job_ap', b.applier_regs(b.imp), 'mono', b.imp.get(MONO_REG), 'capok', b.word(block + 0x3f38))
""")
ins("""    check('SET BASE B: captured', b.word(block + 0x3f14) & 2 and b.word(block + 0x3f18) == 2""",
    """    print('R6 BASEB: have', b.word(block + 0x3f14), 'done', b.word(block + 0x3f18),
          'ap', b.read(block + 0x4cc4 + 0x19a8 + 0xb0, 6).hex())
""")
ins("""    check('the log tells the BASE classes (the mono status register as the class hint)',""",
    """    print('R6 CLASSES: A', 'BASE A CAPTURED' in log, 'B', 'BASE B CAPTURED' in log,
          'class', 'CLASS LIKELY' in log, 'loglen', len(log))
""")
ins("""    check('FROM ZERO ON with the MONOCHROME PC on input: the chosen PC does not reach the registers',""",
    """    print('R6 MONO: ap', b.applier_regs(imp_mono), 'mono_reg', imp_mono.get(MONO_REG),
          'mono_cnt', b.word(block + 0x3f1c), 'mx', b.matrix(0) == mixed_over(c_hassey, base_a_matrix),
          't1', b.imp_table(0, 1)[:205] == HASSEY_TABLE, 't2', b.imp_table(0, 2)[:205] == HASSEY_TABLE,
          'jobs', b.word(block + 0x3f20))
""")
ins("""    check('the BASE tables in the slots: t257 of BASE A, the 65-point tables are loaded (from our cells)',""",
    """    print('R6 TABLES: c0', b.imp.get(0x203842c0), 't65n', len([a for a in b.imp if 0x203849f0 <= a <= 0x20384c8c]))
""")
ins("""    check('IDENTITY only for the five 129-point gain tables: i * 1024 / 128; t257 and the 65-point stay BASE',""",
    """    print('R6 IDENT: c1', b.imp.get(0x203844c8), 'c2', b.imp.get(0x203844d0), 'c0', b.imp.get(0x203842c0),
          'flat', b.word(block + 0x3f08))
""")
ins("""    check('BASE USE: B - the applier bytes and the matrix of BASE B now',""",
    """    print('R6 USEB: use', b.word(block + 0x3f0c), 'ap', b.applier_regs(imp_b),
          'mx', b.matrix(0) == mixed_over(c_hassey, base_b_matrix), 't', b.imp_table(0, 2)[:205] == HASSEY_TABLE)
""")
ins("""    check('the file beyond 256: GEN270.NKC (the menu entry %d) is read and applied exactly (its curve GAMMA22*271/301)' % idx2['GEN270.NKC'],""",
    """    print('R6 GEN270: r', hex(r) if isinstance(r, int) else r, 'set', 'SET GEN270.NKC' in log,
          'exact', both([gen270] * 3), 'noteq', b.imp_table(0, 0)[:205] != gam22t[1],
          't0first', b.imp_table(0, 0)[:6])
""")

P.write_text(s, encoding='utf-8', newline='')
print('patch_r6diag: applied', n, 'diagnostics')
