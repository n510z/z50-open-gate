"""r45 bundle (as r41..r44): use the r40 DTB (bootargs ... z50_stages.pgdump=1 z50_stages.rampd=0) so that only the
kernel differs from r40. Updates manifest files + dtb region; records the r45 description."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

r40 = Path('Z:/proshivka/\u043b\u0438\u043d\u0443\u043a\u0441/out/release-sapp2-r40')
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
m['r48'] = ('r47 + synthesized End Transfer completion (the Z50 DWC3 never raises EPCMDCMPLT; CLEAR_FEATURE(HALT) delayed status hung COM open); r46 + f_acm SEND_BREAK answered with ACK (upstream STALLs it; on the camera ep0 never recovers from that STALL: COM open timed out 68 s in r46) + ep0 SETUP/STALL card log; r40 loader/DTB (stocknopd); kernel = r45 (0x2b000004 bit 3 clear: USB enumerates on camera 2026-11-23) + dwc3 gadget data path trace (events, queue, giveback) and a 600 s monitor; r45 note: '
            'after the power-up writes (0x2b100004 = 0, +8 = 1, +c = 0) clear bit 3 of 0x2b000004 (0x3c -> 0x34) as stock '
            'USB start 0x10332850(0) -> 0x10330444(h, 2, 0); then GEVNTADR and SRAM 0x2aa10040 write tests ("r45 result"). '
            'USB hardware validation pending.')
m['kernel_stages_source_sha256'] = sys.argv[2]
(b / 'manifest.json').write_text(json.dumps(m, indent=2) + '\n', encoding='utf-8')
print('bundle fixed', m['files']['board.dtb'])



