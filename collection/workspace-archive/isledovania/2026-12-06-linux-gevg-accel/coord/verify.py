# Verify that the assembled report contains every source part verbatim.
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
root = Path(sys.argv[1]); final = Path(sys.argv[2])
doc = final.read_text(encoding='utf-8').replace('\u00a0', ' ')
def norm(p):
    return p.read_bytes().decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n').replace('\u00a0', ' ').rstrip('\n')
srcs = [root/'coord'/'PART0-A-RU.md', root/'coord'/'PART0-B-RU.md', root/'coord'/'PART0-C-RU.md',
        root/'L1-linux-state'/'REPORT-RU.md', root/'G1-gevg'/'REPORT-RU.md', root/'H1-hw-blocks'/'REPORT-RU.md',
        root/'B1-boot-speed'/'REPORT-RU.md', root/'X1-gopro'/'REPORT-RU.md', root/'X2-others-milbeaut'/'REPORT-RU.md',
        root/'W1-web'/'REPORT-RU.md']
ok = True
for s in srcs:
    t = norm(s)
    inside = t in doc
    ok &= inside
    print(f"{'OK ' if inside else 'MISSING'} {s.relative_to(root)} lines={t.count(chr(10))+1}")
print('ALL PARTS VERBATIM:', ok)
bad = ['_core', '录像', 'Gujarati', 'TRITRAMPA', 'GEYG', 'bit 2', 'бит 2 регистра']
for b in bad:
    hits = [i+1 for i, l in enumerate(doc.split('\n')) if b in l]
    if hits: print('CHECK', repr(b), 'lines', hits[:8])
print('total lines', doc.count('\n')+1)
print('BOM:', final.read_bytes()[:3] == b'\xef\xbb\xbf')
