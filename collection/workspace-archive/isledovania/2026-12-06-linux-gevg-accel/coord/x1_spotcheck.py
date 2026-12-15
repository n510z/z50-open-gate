# Spot-check the X1 agent's late additions without running git inside the untrusted trees.
# Usage: python -I x1_spotcheck.py <hypoxic_GP2-linux-4.19.124> <hypoxic_gopro-HERO7> <23202_goprofw> [report.md ...]
import os
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
tree, hero7, gp3 = (Path(a) for a in sys.argv[1:4])
reports = [Path(a) for a in sys.argv[4:]]
print('tree exists', tree.is_dir(), '| hero7 exists', hero7.is_dir(), '| gp3 exists', gp3.is_dir())

for rel in ['Makefile', 'drivers/snidsp/sni_dsp_drv_karine.c', 'drivers/snidsp/sni_dsp_reg_karine.h',
            'drivers/snidsp/sni_dsp_drv_karine.h', 'drivers/reset/reset-milbeaut-karine.c',
            'drivers/pinctrl/pinctrl-milbeaut-karine.c', 'drivers/clk/clk-milbeaut-karine.c',
            'drivers/dma/milbeaut-xdmac.c', 'drivers/dma/milbeaut_hdmac.c', 'drivers/block/ipcu.c']:
    p = tree / rel
    print('FILE', 'OK     ' if p.is_file() else 'MISSING', rel, p.stat().st_size if p.is_file() else '')

mk = tree / 'Makefile'
if mk.is_file():
    print('Makefile version lines:', [l.strip() for l in mk.read_text(encoding='utf-8', errors='replace').splitlines()[:6]])

for rel in ['drivers/snidsp', 'include/dt-bindings/clock', 'include/dt-bindings/reset']:
    d = tree / rel
    names = sorted(p.name for p in d.iterdir()) if d.is_dir() else ['<no dir>']
    print('DIR', rel, [n for n in names if 'karine' in n] if 'dt-bindings' in rel else names)

needle = b'gevg'
for rel in ['drivers/gpu', 'drivers/video', 'drivers/media', 'drivers/snidsp', 'drivers/clk',
            'drivers/reset', 'drivers/pinctrl', 'drivers/dma']:
    files = hits = 0
    for dp, dn, fn in os.walk(tree / rel):
        for f in fn:
            files += 1
            p = os.path.join(dp, f)
            if 'gevg' in f.lower():
                print('NAME HIT', p)
            try:
                if needle in open(p, 'rb').read().lower():
                    hits += 1
                    print('CONTENT HIT', p)
            except OSError as e:
                print('ERR', p, e)
    print(f'CONTENT {rel}: files={files} gevg_hits={hits}')

cmd = hero7 / 'cmdline'
if cmd.is_file():
    print('HERO7 cmdline:', cmd.read_text(encoding='utf-8', errors='replace').strip()[:400])
else:
    print('HERO7 cmdline: <no file>')
    print('HERO7 entries:', sorted(p.name for p in hero7.iterdir())[:60])

part = gp3 / 'data' / 'partitions.csv'
if part.is_file():
    for l in part.read_text(encoding='utf-8', errors='replace').splitlines():
        if 'squash' in l.lower() or 'lz4' in l.lower():
            print('GP3 partitions:', l[:300])
else:
    print('GP3 partitions.csv: <no file>')

for rep in reports:
    for i, l in enumerate(rep.read_text(encoding='utf-8-sig').splitlines()):
        low = l.lower()
        if 'xm6' in low or 'ceva' in low or ' t-kernel' in low:
            print(f'{rep.parent.name}:{i + 1}: {l[:260]}')
