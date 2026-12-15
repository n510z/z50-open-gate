"""r44 bundle (as r41..r43): use the r40 DTB (bootargs ... z50_stages.pgdump=1 z50_stages.rampd=0, the r29c/r39/r40 DTB) so that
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
m['r44'] = ('r40 loader/DTB (stocknopd, r29c DTB bootargs); kernel = r43 + r44 matrix before the driver: GDB port '
            'readout, page dumps, RAM_PD 0x58 bits 19/22/23/24/30 and 0x5c bit 0 one by one, power domain 0x04281028 bits 6/7 '
            '(EG 0x101d9444 order), glue 0x2aa20800 = 0, 0x04281280 = 1 (kept only if it reads back), M8M EXS 0x2b110000 read, '
            'NIC remap bits 4..7, 0x3c bits 1/4/6 via SET alias; after each step GEVNTADR and SRAM 0x2aa10040 write tests, '
            'stop at the first that holds. USB hardware validation pending.')
m['kernel_stages_source_sha256'] = sys.argv[2]
(b / 'manifest.json').write_text(json.dumps(m, indent=2) + '\n', encoding='utf-8')
print('bundle fixed', m['files']['board.dtb'])
