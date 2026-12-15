#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""patch_dbg.py: временная диагностика — журнал cursor/kind/idx при каждом OK."""
PATH = r'Z:\proshivka\mv10\apps\lutlab\lutlab2_v28.c'
s = open(PATH, encoding='utf-8').read()
old = """        const entry_t *e = &entries[cursor];
        if (down & Z50_OK) {"""
new = """        const entry_t *e = &entries[cursor];
        if (down & Z50_OK) {
            {
                char dbg[24], *o = put_s(dbg, "cur ");
                o = put_xn(o, cursor, 3);
                o = put_s(o, " kind ");
                o = put_xn(o, e->kind, 2);
                o = put_s(o, " idx ");
                put_xn(o, e->index, 3);
                log_two("DBG OK", dbg);
            }"""
assert old in s, 'nf'
s = s.replace(old, new)
open(PATH, 'w', encoding='utf-8', newline='').write(s)
print('patched dbg')
