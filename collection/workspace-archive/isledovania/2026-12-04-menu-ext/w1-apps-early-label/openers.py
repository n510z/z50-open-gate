# -*- coding: utf-8 -*-
"""Which pages open page X (any handler, by event param) and which handler is used. Usage: openers.py IMAGE [target ...]"""
import collections, struct, sys
sys.stdout.reconfigure(encoding='utf-8')
BASE = 0x10020000
ARRAY = 0x11d87f74
data = open(sys.argv[1], 'rb').read()
targets = {int(t, 0) for t in sys.argv[2:]}
def w(at, n=1):
    return [struct.unpack_from('<I', data, at - BASE + 4 * i)[0] for i in range(n)]
def ok(p):
    return BASE <= p < BASE + len(data) and not p & 1
handlers = collections.Counter()
refs = collections.defaultdict(list)
for pid in range(1024):
    m = w(ARRAY + pid * 24, 6)
    count = m[5] & 0xffff
    if not 0x1000 <= m[0] < 0x1100 or not ok(m[3]) or not ok(m[4]) or not 1 <= count <= 128:
        continue
    for i in range(count):
        ev = w(m[4] + 4 * i)[0]
        if not ok(ev):
            continue
        rec = w(ev + 12 * 16, 4)
        h = rec[1] & ~1
        if 0 < rec[3] < 0x400 and h not in (0, 0x1041ce9c):
            handlers[h] += 1
            if rec[3] in targets or not targets:
                refs[rec[3]].append((pid, i, h))
print('handlers used with page-id params:', ' '.join('%s:%d' % (hex(h), n) for h, n in handlers.most_common(12)))
for t in sorted(refs):
    if targets and t in targets:
        print('page %#x opened from: %s' % (t, ' '.join('page %#x row %d (%s)' % r for r in refs[t])))
if not targets:
    # pages that open 0x3c-like Picture Control list or are opened by nobody
    pass
