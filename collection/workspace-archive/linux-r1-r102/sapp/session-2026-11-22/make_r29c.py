"""linux-r29c: r29 kernel/initramfs/loader mode, DTB bootargs + z50_stages.rampd=0 (skip the RAM_PD clear)."""
import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path

OUT = Path(r'Z:\proshivka\линукс\out')
SRC, REL, KIT = OUT / 'release-sapp2-r29', OUT / 'release-sapp2-r29c', OUT / 'linux-r29c'
EXTRA = b' z50_stages.rampd=0'


def pad4(n):
    return (n + 3) & ~3


def patch_bootargs(dtb):
    hdr = list(struct.unpack_from('>10I', dtb))
    magic, total, off_struct, off_strings = hdr[:4]
    assert magic == 0xd00dfeed and off_strings > off_struct and total == len(dtb)
    at = dtb.find(b'rdinit=/init')
    tok, length, nameoff = struct.unpack_from('>3I', dtb, at - 12)
    assert tok == 3 and dtb[off_strings + nameoff:].split(b'\0')[0] == b'bootargs'
    old = dtb[at:at + length]
    assert old.endswith(b'\0') and b'rampd' not in old
    new = old[:-1] + EXTRA + b'\0'
    delta = pad4(len(new)) - pad4(len(old))
    out = bytearray(dtb[:at - 12] + struct.pack('>3I', 3, len(new), nameoff) + new +
                    bytes(pad4(len(new)) - len(new)) + dtb[at + pad4(length):])
    hdr[1] += delta
    hdr[3] += delta
    hdr[9] += delta
    struct.pack_into('>10I', out, 0, *hdr)
    assert len(out) == total + delta
    return bytes(out), old[:-1].decode(), new[:-1].decode()


if REL.exists() or KIT.exists():
    sys.exit('r29c output exists already')
shutil.copytree(SRC, REL)
dtb, old, new = patch_bootargs((SRC / 'board.dtb').read_bytes())
(REL / 'board.dtb').write_bytes(dtb)
dts = (SRC / 'board.dts').read_text(encoding='utf-8')
assert dts.count(old) == 1
(REL / 'board.dts').write_text(dts.replace(old, new), encoding='utf-8')
m = json.loads((SRC / 'manifest.json').read_text(encoding='utf-8'))
for row in m['regions_end_exclusive']:
    if row[0] == 'dtb':
        row[2] = row[1] + len(dtb)
for name in ('board.dtb', 'board.dts'):
    data = (REL / name).read_bytes()
    m['files'][name] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
m['r29c'] = 'r29 kernel unchanged; bootargs + z50_stages.rampd=0 (r29 died twice at the RAM_PD clear)'
(REL / 'manifest.json').write_text(json.dumps(m, indent=2) + '\n', encoding='utf-8')
print('bootargs:', new)

sys.path.insert(0, r'Z:\proshivka\линукс\sapp')
import build_sapp_linux as b  # noqa: E402
card = b.write_kit(REL, KIT, powerup='domain', kit='linux-r29c')
s = (OUT / 'linux-r29' / 'prepare-card.ps1').read_text(encoding='utf-8-sig').replace('linux-r29', 'linux-r29c')
(KIT / 'prepare-card.ps1').write_text(s, encoding='utf-8-sig')
for name, data in card.items():
    print(f'{name:12} {len(data):9} {hashlib.sha256(data).hexdigest()}')
