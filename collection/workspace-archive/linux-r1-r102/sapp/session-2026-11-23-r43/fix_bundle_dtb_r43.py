"""r41 bundle: use the r40 DTB (bootargs ... z50_stages.pgdump=1 z50_stages.rampd=0, the r29c/r39/r40 DTB) so that
only the kernel differs from r40. Updates manifest files + dtb region; records the r41 description."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

r40 = Path(r'Z:\proshivka\линукс\out\release-sapp2-r40')
b = Path(sys.argv[1])
m = json.loads((b / 'manifest.json').read_text(encoding='utf-8'))
m40 = json.loads((r40 / 'manifest.json').read_text(encoding='utf-8'))
for name in ('board.dtb', 'board.dts'):
    shutil.copyfile(r40 / name, b / name)
    data = (b / name).read_bytes()
    m['files'][name] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    assert m['files'][name] == m40['files'][name]
for region in m['regions_end_exclusive']:
    if region[0] == 'dtb':
        region[2] = region[1] + m['files']['board.dtb']['bytes']
assert [r for r in m['regions_end_exclusive'] if r[0] in ('dtb', 'initramfs')] == \
    [r for r in m40['regions_end_exclusive'] if r[0] in ('dtb', 'initramfs')]
m['r43'] = ('r40 loader/DTB (stocknopd, r29c DTB bootargs); kernel = r42 with cable_wait 0 + monitor rewrites GEVNTADR with the dwc3 event buffer while the link runs (0x2aa31108 = 0x40), <= 20 tries; r41 part: RAM_PD 0x04281058 bit 6 only after '
            '0x04280024 = 1 (EG FUN_104e1808), from the USBTRACE3 camera run. USB hardware validation pending.')
m['kernel_stages_source_sha256'] = sys.argv[2]
(b / 'manifest.json').write_text(json.dumps(m, indent=2) + '\n', encoding='utf-8')
print('bundle fixed', m['files']['board.dtb'])
