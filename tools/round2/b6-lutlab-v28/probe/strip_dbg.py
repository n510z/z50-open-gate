#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""strip_dbg.py: убрать отладочные вставки из lutlab2_v28.c для финальной сборки (раунд 5, п.4)."""
from pathlib import Path

P = Path(r'Z:\proshivka\mv10\apps\lutlab\lutlab2_v28.c')
s = P.read_text(encoding='utf-8')

# 1. the declaration
old = 'static uint32_t dbg_moves;                                         /* DBG: cursor moves this run (round 3 diagnostics) */\n'
assert s.count(old) == 1
s = s.replace(old, '')

# 2. the cursor/ms stores in the menu loop (round 3 diagnostics; the probes keep their own)
old = '''        *(volatile uint32_t *)0xC7000900 = cursor;
        *(volatile uint32_t *)0xC7000904 = now_ms;
'''
assert s.count(old) == 1
s = s.replace(old, '')

# 3. the moves counter increments
old = 'if (down & Z50_DOWN) { cursor = (cursor + 1u) % entry_count; dbg_moves++; }'
assert s.count(old) == 1
s = s.replace(old, 'if (down & Z50_DOWN) { cursor = (cursor + 1u) % entry_count; }')
old = 'if (down & Z50_UP) { dbg_moves++; }'
assert s.count(old) == 1
s = s.replace(old, '')

# 4. the DBG OK block
old = '''            {
                char dbg[48], *o = put_s(dbg, "cur ");
                o = put_xn(o, cursor, 3);
                o = put_s(o, " kind ");
                o = put_xn(o, e->kind, 2);
                o = put_s(o, " idx ");
                o = put_xn(o, e->index, 3);
                o = put_s(o, " moves ");
                put_xn(o, dbg_moves, 3);
                log_two("DBG OK", dbg);
            }
'''
assert s.count(old) == 1
s = s.replace(old, '')

# 5. the DBG CHOOSE block
old = '''    {
        char dbg[48], *o = put_s(dbg, "name ");
        o = put_n(o, entry_name(e), 24);
        put_s(o, " (choose)");
        log_two("DBG CHOOSE", dbg);
    }
'''
assert s.count(old) == 1
s = s.replace(old, '')

P.write_text(s, encoding='utf-8', newline='')
print('strip_dbg: applied,', len(s), 'bytes')
