"""Stock S70L page dumps (USB up) vs Linux r43 'z50: pg:' lines: every word that differs."""
import re, struct, sys
from pathlib import Path
L = '\u043b\u0438\u043d\u0443\u043a\u0441'
stock_dir = Path(f'Z:/proshivka/{L}/out/debug-s70l/pg-dump6')
klog = Path(f'Z:/proshivka/{L}/out/camera-runs/run43-20261123-003209/KERNLOG.TXT').read_text(encoding='utf-8', errors='ignore')
lin = {}
for m in re.finditer(r'z50: pg: ([0-9a-f]{8}): ((?:[0-9a-f]+ ?){8})', klog):
    base = int(m.group(1), 16)
    for i, w in enumerate(m.group(2).split()):
        lin[base + 4 * i] = int(w, 16)
pages_lin = sorted({a & ~0xfff for a in lin})
print('linux pages:', [hex(p) for p in pages_lin])
for f in sorted(stock_dir.glob('pg_*.bin')):
    page = int(f.stem[3:], 16)
    data = f.read_bytes()
    words = struct.unpack(f'<{len(data)//4}I', data)
    diffs = []
    for i, w in enumerate(words):
        a = page + 4 * i
        lv = lin.get(a, None)
        if page not in pages_lin:
            if w:
                diffs.append(f'{a:#010x} stock {w:#010x} linux (not dumped)')
            continue
        if lv is None:
            lv = 0          # all-zero rows are skipped in the linux dump
        if lv != w:
            diffs.append(f'{a:#010x} stock {w:#010x} linux {lv:#010x}')
    if diffs:
        print(f'== {page:#010x}: {len(diffs)} differences')
        for d in diffs[:60]:
            print('  ', d)
