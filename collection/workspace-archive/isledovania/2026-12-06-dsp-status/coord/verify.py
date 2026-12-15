# Verify that the assembled report contains every source part verbatim.
# Usage: python -I verify.py <round_dir> <final.md>
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
root = Path(sys.argv[1]); final = Path(sys.argv[2])
doc = final.read_text(encoding='utf-8').replace('\u00a0', ' ')
def norm(p):
    return p.read_bytes().decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n').replace('\u00a0', ' ').rstrip('\n')
srcs = [root/'coord'/'PART0-RU.md',
        root/'ST1-h264-state'/'REPORT-RU.md', root/'ST2-linux-tree'/'REPORT-RU.md',
        root/'DS1-stock'/'REPORT-RU.md', root/'DS2-vendor'/'REPORT-RU.md', root/'DS3-web'/'REPORT-RU.md']
ok = True
for s in srcs:
    t = norm(s)
    inside = t in doc
    ok &= inside
    print(f"{'OK ' if inside else 'MISSING'} {s.relative_to(root)} lines={t.count(chr(10))+1}")
print('ALL PARTS VERBATIM:', ok)
bad = ['третий_core', 'о录像', 'выдав кадры', 'гибернация-гибернация', 'TRITRAMPA', 'GEYG']
for b in bad:
    hits = [i+1 for i, l in enumerate(doc.split('\n')) if b in l]
    if hits: print('CHECK', repr(b), 'lines', hits[:8])
print('total lines', doc.count('\n')+1)
raw = final.read_bytes()
print('BOM:', raw[:3] == b'\xef\xbb\xbf', 'CR:', raw.count(b'\r'), 'bytes:', len(raw))
