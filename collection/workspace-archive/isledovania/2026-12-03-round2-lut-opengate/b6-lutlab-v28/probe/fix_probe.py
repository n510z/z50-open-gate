#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fix_probe.py: t28.* -> mod.* в run()."""
import re
PATH = r'Z:\proshivka\isledovania\2026-12-03-round2-lut-opengate\b6-lutlab-v28\probe\probe_keys.py'
s = open(PATH, encoding='utf-8').read()
a = s.find('def run(which, ndowns):')
bb = s.find('\ndef main()', a)
assert a >= 0 and bb > a, 'markers'
body = s[a:bb]
body = body.replace('t28.', 'mod.')
s = s[:a] + body + s[bb:]
open(PATH, 'w', encoding='utf-8', newline='').write(s)
print('fixed t28->mod')
