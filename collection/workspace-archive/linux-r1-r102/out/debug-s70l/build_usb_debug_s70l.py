# SPDX-License-Identifier: GPL-3.0-or-later
"""S70L: S70R + FEE2 word reads allowed in the blocks needed for the Linux (SAPP) bring-up.

Under SAPP Linux every DWC3 register at 0x2AA00000 aborts even after the stock USB reset release
(FUN_1033175e). With the stock firmware USB works, so a read-only dump of the system/GPIO blocks, the USB
control blocks and the display pipeline, compared with the same addresses under SAPP Linux, shows what
differs. Exactly like S86: the FEE2 range table loaded by `movw r2,#0x3a30; movt r2,#0x11e1` at
0x11e13b42 (its only reference) is replaced by a larger appended table; only those two instructions
change. FEE0 ranges and the video-mode gate are unchanged. Unverified on hardware.
"""
import argparse, binascii, json, sys
from pathlib import Path
sys.path.insert(0, r'Z:\proshivka\emulator\tools')
import build_z50 as b
import build_usb_debug_s69 as dbg
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
from video_profiles_lab import assemble

SOURCE = b.ROOT/'firmware-builds/usb-debug-s70r/EG1630UC.BIN'
EXPECTED = '1c3f76fbbc65246ccae8aebc7fbdbeaa65b1385f985e51ede5394838c0fc70db'
OLD_TABLE, REF = 0x11e13a30, 0x11e13b42
OLD_RANGES = ((0x10020000, 0x12000000), (0x20060000, 0x20070000), (0x20380000, 0x20400000),
              (0x80000000, 0xc0000000), (0xc0000000, 0xd1000000))
# 0x2016, 0x2017, 0x202c stay out: a 32-bit read there dropped USB on the camera (2026-11-04)
ADDED = ((0x04000000, 0x04010000), (0x04200000, 0x04300000), (0x10000000, 0x10020000),
         (0x28000000, 0x28010000), (0x2a100000, 0x2a110000), (0x2aa00000, 0x2aa40000),
         (0x2b000000, 0x2b300000),
         (0x20000000, 0x20160000), (0x20180000, 0x202c0000), (0x202d0000, 0x20380000))
NEW_RANGES = OLD_RANGES + ADDED


def build():
    source = SOURCE.read_bytes()
    if b.sha(source) != EXPECTED or binascii.crc_hqx(source, 0):
        raise ValueError('Require exact S70R')
    old = dbg.ranges_bytes(OLD_RANGES)
    if source[OLD_TABLE-b.BASE:OLD_TABLE-b.BASE+len(old)] != old:
        raise ValueError('Unexpected FEE2 range table')
    cs = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    ins = list(cs.disasm(source[REF-b.BASE:REF-b.BASE+8], REF))
    if [(i.mnemonic, i.op_str) for i in ins] != [('movw', 'r2, #0x3a30'), ('movt', 'r2, #0x11e1')]:
        raise ValueError(f'Unexpected table reference: {[(i.mnemonic, i.op_str) for i in ins]}')
    body = source[:-2]; at = (b.BASE+len(body)+3) & ~3
    table = dbg.ranges_bytes(NEW_RANGES)
    append = bytes(at-b.BASE-len(body)) + dbg.pad4(table)
    new_ref = assemble(f'movw r2,#{at & 0xffff};movt r2,#{at >> 16}', REF)
    if len(new_ref) != 8:
        raise ValueError('Reference must stay 8 bytes')
    edits = [b.Edit(REF-b.BASE, source[REF-b.BASE:REF-b.BASE+8], new_ref, 'FEE2 range table -> S70L')]
    image, patch = b.apply_patch(source, edits, append, expected_sha256=EXPECTED, base=b.BASE,
                                 capacity=len(body)+len(append))
    allowed = {e.offset+i for e in edits for i in range(8)}
    changed = {i for i in range(len(body)) if body[i] != image[i]}
    if not changed <= allowed or binascii.crc_hqx(image, 0):
        raise ValueError('Invalid output changes or CRC')
    chk = list(cs.disasm(image[REF-b.BASE:REF-b.BASE+8], REF))
    imm = [int(i.op_str.split('#')[1], 16) for i in chk]
    if (imm[1] << 16 | imm[0]) != at or image[at-b.BASE:at-b.BASE+len(table)] != table:
        raise ValueError('Re-pointed reference does not reach the new table')
    previous = json.loads(SOURCE.with_suffix('.json').read_text(encoding='utf8'))
    report = dict(previous); report.update(patch)
    report.update(step='S70L', base='S70R EG1630UC', source_path=str(SOURCE), source_sha256=EXPECTED,
                  sha256=b.sha(image), size=len(image), camera_verified=False, table_at=hex(at),
                  word_ranges=[[hex(lo), hex(hi)] for lo, hi in NEW_RANGES],
                  changed_offsets=[hex(b.BASE+i) for i in sorted(changed)],
                  purpose='Linux SAPP bring-up: USB clock enable and display registers (read-only dump)')
    return image, report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    image, report = build()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_bytes(image)
    a.output.with_suffix('.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print(a.output, report['sha256'], report['size'], 'table', report['table_at'], report['changed_offsets'])


if __name__ == '__main__':
    main()
