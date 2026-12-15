"""linux-r27 release: the r26 kernel + initramfs, DTB bootargs + z50_stages.pgdump=1, loader with the EG power-up."""
import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path

OUT = Path(r'Z:\proshivka\линукс\out')
SRC, REL, KIT = OUT / 'release-sapp2-r26', OUT / 'release-sapp2-r27', OUT / 'linux-r27'
EXTRA = b' z50_stages.pgdump=1'


def pad4(n):
    return (n + 3) & ~3


def patch_bootargs(dtb):
    magic, total, off_struct, off_strings, off_rsv, ver, last, cpu, size_strings, size_struct = \
        struct.unpack_from('>10I', dtb)
    assert magic == 0xd00dfeed and off_strings > off_struct and total == len(dtb)
    at = dtb.find(b'rdinit=/init')
    assert at > 0 and dtb.find(b'rdinit=/init', at + 1) < 0
    tok, length, nameoff = struct.unpack_from('>3I', dtb, at - 12)
    assert tok == 3 and dtb[off_strings + nameoff:].split(b'\0')[0] == b'bootargs'
    old = dtb[at:at + length]
    assert old.endswith(b'\0') and b'pgdump' not in old
    new = old[:-1] + EXTRA + b'\0'
    delta = pad4(len(new)) - pad4(len(old))
    out = (dtb[:at - 12] + struct.pack('>3I', 3, len(new), nameoff) + new + bytes(pad4(len(new)) - len(new)) +
           dtb[at + pad4(length):])
    out = bytearray(out)
    struct.pack_into('>10I', out, 0, magic, total + delta, off_struct, off_strings + delta, off_rsv, ver, last, cpu,
                     size_strings, size_struct + delta)
    assert len(out) == total + delta
    return bytes(out), old[:-1].decode(), new[:-1].decode()


def main():
    if REL.exists() or KIT.exists():
        sys.exit('r27 output exists already')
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
    m['r27'] = 'r26 kernel and initramfs unchanged; bootargs + z50_stages.pgdump=1; loader --eg-powerup'
    (REL / 'manifest.json').write_text(json.dumps(m, indent=2) + '\n', encoding='utf-8')
    print('bootargs:', new)

    sys.path.insert(0, r'Z:\proshivka\линукс\sapp')
    import build_sapp_linux as b
    card = b.write_kit(REL, KIT, powerup=True, kit='linux-r27')
    for extra in ('prepare-card.ps1', 'format-card-fat32.ps1'):
        src = OUT / 'linux-r26' / extra
        if src.exists():
            shutil.copyfile(src, KIT / extra)
    for name, data in card.items():
        print(f'{name:12} {len(data):9} {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
