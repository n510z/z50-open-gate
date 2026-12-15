#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""patch_entdump.py: дамп пунктов меню (16..40) после CARD FILES в обоих пробниках."""
from pathlib import Path

HERE = Path(__file__).resolve().parent

DUMP = (
    '    {   /* ENT: the menu entries 16..40 with names (round 4 diagnostics) */\n'
    '        char dbg[64], *o;\n'
    '        for (uint32_t i = 16u; i < entry_count && i < 41u; i++) {\n'
    '            o = put_s(dbg, "e"); o = put_xn(o, i, 2); o = put_s(o, " k"); o = put_xn(o, entries[i].kind, 2);\n'
    '            o = put_s(o, " i"); o = put_xn(o, entries[i].index, 3); o = put_s(o, " ");\n'
    '            put_s(o, entry_name(&entries[i]));\n'
    '            log_two("ENT", dbg);\n'
    '        }\n'
    '        o = put_s(dbg, "count "); put_xn(o, entry_count, 3); log_two("ENT", dbg);\n'
    '    }\n'
)

for name in ('lutlab_probe28.c', 'lutlab_probe_v28.c'):
    p = HERE / name
    s = p.read_text(encoding='utf-8')
    anchor = '    log_value("CARD FILES", file_count);\n'
    assert s.count(anchor) == 1, (name, s.count(anchor))
    assert 'ENT: the menu entries' not in s, name + ': already patched'
    s = s.replace(anchor, anchor + DUMP)
    p.write_text(s, encoding='utf-8', newline='')
    print(name, ': patched')
