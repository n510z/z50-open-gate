# SPDX-License-Identifier: GPL-3.0-or-later
"""USBTRACE2 = exact S148 EG1630WI + a passive journal of the stock USB power-up (EG1630XV.BIN).

Why (mv10/docs/41-USB-HANDOFF-RU.md): Linux under SAPP gets Code 43 because the DWC3 bus-master side
(GEVNTADR, DEPCMDPAR) does not hold writes; the stock camera does the same before its USB init, so the
missing step is somewhere in what the stock firmware does when the cable is plugged. This build records it.

Hooks (S155/S156 trampoline shape, camera-proven by WO): 1 boot clocks 0x10053884 (once per power-on),
2/3 clock-reset clear/set requests 0x101d9250/0x101d9288, 4/5 power domain on/off 0x101d9444/0x101d94f8,
6 USB core init 0x10369890, 7 DWC3 reset 0x103697ca, 8 event buffer write 0x103698b4, 9 DEVTEN 0x10369966.
Logger usbtrace2.c: plain loads/stores only (USBTRACE1 = EG1630XU used ldrex/strex, the WN brick cause:
REJECTED, never flashed), ring RAM 0xd0387000 (0x5000 bytes), collected to A:\\USBTRC2.BIN by SNAKE.NKA.

Checks: exact WI sha256 and CRC; every displaced window decodes; no branch (narrow near the site, wide in the
whole code region) and no code pointer lands inside a window; mid-function sites: ip is not read later in the
function; no exclusive access instructions in the appended code; no .data/.bss; only declared bytes differ.
"""
import argparse
import binascii
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, r'Z:\proshivka\mv10\apps\fwpatch')
import build_log155 as L                    # read-only: trampoline, relocation, gcc wrapper (camera-proven in WO)
from build_log156 import exclusive_sites    # read-only: the WN lesson
b = L.b

SOURCE = ROOT / 'reference' / 'EG1630WI.BIN'
SOURCE_SHA = '11e4ec2479de6061ac94127063c8c6be94179c89a8d85e17549bec7c0fddd180'
LOGGER = ROOT / 'usbtrace2.c'
OUTPUT = ROOT / 'out' / 'EG1630XV.BIN'
RING, RING_BYTES, MAGIC = 0xd0387000, 0x5000, 0x32525455
HDR_WORDS, REC_WORDS = 64, 48

# (id, site, name, containing function [start, end) for mid-function sites)
HOOKS = [
    (1, 0x10053884, 'boot clocks entry (init task, once per power-on)', None),
    (2, 0x101d9250, 'clock/reset clear request (r1 = idx<<16|bit)', None),
    (3, 0x101d9288, 'clock/reset set request (r1 = idx<<16|bit)', None),
    (4, 0x101d9444, 'power domain on (r1 = domain)', None),
    (5, 0x101d94f8, 'power domain off (r1 = domain)', None),
    (6, 0x10369890, 'USB core init entry (r0 = speed mode)', None),
    (7, 0x103697ca, 'DWC3 reset/PHY setup entry', None),
    (8, 0x103698b4, 'before GEVNTADR write', (0x10369890, 0x1036999a)),
    (9, 0x10369966, 'before DEVTEN write (event buffer programmed)', (0x10369890, 0x1036999a)),
]
CODE_END = 0x10560000


def wide_branches_into(source, windows):
    """Every Thumb-2 BL/BLX/B.W (T3 and T4) in the code region whose target lies strictly inside a window."""
    end = CODE_END - b.BASE
    hw = struct.unpack_from(f'<{end // 2}H', source, 0)
    hits = []
    for i in range(len(hw) - 1):
        a, c = hw[i], hw[i + 1]
        if (a & 0xF800) != 0xF000 or not (c & 0x8000):
            continue
        s = (a >> 10) & 1
        pc = b.BASE + 2 * i + 4
        kind = c & 0xD000
        if kind in (0xD000, 0xC000, 0x9000):            # BL, BLX, B.W T4
            j1, j2 = (c >> 13) & 1, (c >> 11) & 1
            off = (s << 24) | ((1 - (j1 ^ s)) << 23) | ((1 - (j2 ^ s)) << 22) | ((a & 0x3FF) << 12) | ((c & 0x7FF) << 1)
            off -= (s << 25)
            t = pc + off
            if kind == 0xC000:
                t &= ~3
        elif kind == 0x8000 and ((a >> 6) & 0xF) < 0xE:   # B<cond>.W T3
            j1, j2 = (c >> 13) & 1, (c >> 11) & 1
            off = (s << 20) | (j2 << 19) | (j1 << 18) | ((a & 0x3F) << 12) | ((c & 0x7FF) << 1)
            off -= (s << 21)
            t = pc + off
        else:
            continue
        for entry, size in windows:
            if entry < t < entry + size:
                hits.append((hex(b.BASE + 2 * i), hex(t)))
    return hits


def pointers_into(source, windows):
    hits = []
    for o in range(0, len(source) - 4, 4):
        v = struct.unpack_from('<I', source, o)[0] & ~1
        for entry, size in windows:
            if entry < v < entry + size:
                hits.append((hex(b.BASE + o), hex(v)))
    return hits


def near_branches_into(source, entry, size, function):
    lo = function[0] if function else entry
    hi = function[1] if function else entry + 0x600
    hits = []
    for i in L.cs.disasm(source[lo - b.BASE:hi - b.BASE], lo):
        if i.mnemonic.startswith(('b', 'cb')) and i.op_str.startswith('#'):
            t = int(i.op_str.split('#')[-1], 16)
            if entry < t < entry + size:
                hits.append(hex(i.address))
    return hits + [hex(x) for x in L.branches_into(source, entry, size)]


def ip_read_after(source, entry, size, function):
    """Mid-function sites: the trampoline returns through ip, so ip must be dead after the window."""
    if not function:
        return []
    # conservative: any mention of ip in the rest of the function rejects the site
    return [f'{i.address:#x} {i.mnemonic} {i.op_str}'
            for i in L.cs.disasm(source[entry + size - b.BASE:function[1] - b.BASE], entry + size)
            if 'ip' in i.op_str.replace(' ', '').replace('{', ',').replace('}', ',').split(',')
            or 'r12' in i.op_str]


QEMU_READABLE = ('0x04281020u', '0x04281028u', '0x04281030u', '0x04281034u')


def qemu_logger():
    """Same logger code for the QEMU boot probe: QEMU stops on any MMIO it does not model (Z50_LAB_UNMODELED),
    so every table address outside QEMU_READABLE is replaced by 0x04281020 (same code, other data).
    The real addresses were read on the stock camera by USBCLK 2/3 (0x04281000+0x80, 0x04280000+0x90,
    0x04287000+0x20, 0x0426a000, DWC3 0x2aa0c100..c17c/c200/c2c0/c400..c40c/c700..c71c)."""
    import re
    text = LOGGER.read_text(encoding='utf-8')
    text = re.sub(r'0x(?:042|2aa)[0-9a-f]{5}u', lambda m: m.group(0) if m.group(0) in QEMU_READABLE else '0x04281020u',
                  text.split('static void reset')[0]) + 'static void reset' + text.split('static void reset', 1)[1]
    path = ROOT / 'out' / 'usbtrace2-qemu.c'
    path.write_text(text, encoding='utf-8')
    return path


def build(source, logger=LOGGER):
    if b.sha(source) != SOURCE_SHA or binascii.crc_hqx(source, 0):
        raise ValueError('Requires the exact S148 image EG1630WI.BIN')
    body = source[:-2]
    append_at = (b.BASE + len(body) + 3) & ~3
    logger, log_entry = L.compile_logger(append_at, logger)
    logger += bytes(-len(logger) % 4)
    at = append_at + len(logger)
    blobs, edits, layout, windows = [logger], [], {}, []
    for hook_id, entry, name, function in HOOKS:
        code, size, displaced = L.trampoline(source, hook_id, entry, None, at, log_entry)
        windows.append((entry, size))
        near = near_branches_into(source, entry, size, function)
        if near:
            raise ValueError(f'{name}: branches into the window from {near}')
        ip = ip_read_after(source, entry, size, function)
        if ip:
            raise ValueError(f'{name}: ip read after a mid-function window: {ip}')
        patch = L.hook_bytes(entry, at)
        if len(patch) > size:
            raise ValueError(f'{name}: patch longer than the displaced window')
        patch += source[entry - b.BASE + len(patch):entry - b.BASE + size]
        original = source[entry - b.BASE:entry - b.BASE + size]
        edits.append(b.Edit(entry - b.BASE, original, patch, f'USBTRACE2 hook {hook_id} {name}'))
        layout[name] = dict(id=hook_id, entry=hex(entry), trampoline=hex(at), window=size, displaced=displaced)
        blobs.append(code)
        at += len(code)
    wide = wide_branches_into(source, windows)
    if wide:
        raise ValueError(f'wide branches into hook windows: {wide}')
    pointers = pointers_into(source, windows)
    if pointers:
        raise ValueError(f'code pointers into hook windows: {pointers}')
    append = bytes(append_at - (b.BASE + len(body))) + b''.join(blobs)
    hits = exclusive_sites(b''.join(blobs), append_at)
    if hits:
        raise ValueError(f'exclusive access in the appended code at {[hex(x) for x in hits]}')
    image, report = b.apply_patch(source, edits, append, expected_sha256=SOURCE_SHA, base=b.BASE,
                                  capacity=len(body) + len(append))
    if binascii.crc_hqx(image, 0):
        raise ValueError('CRC failed')
    allowed = {e.offset + i for e in edits for i in range(len(e.expected)) if e.expected[i] != e.replacement[i]}
    changed = [i for i, (x, y) in enumerate(zip(body, image[:len(body)])) if x != y]
    if any(i not in allowed for i in changed):
        raise ValueError('Unexpected binary difference')
    report.update(
        step='USBTRACE2', source='S148 (EG1630WI)', source_path=str(SOURCE), source_sha256=SOURCE_SHA,
        sha256=b.sha(image), size=len(image), appended_bytes=len(append), logger_bytes=len(logger),
        log_entry=hex(log_entry), camera_verified=False, exclusive_free=True,
        changed_offsets=[hex(b.BASE + i) for i in changed], hooks=layout,
        ring=dict(address=hex(RING), bytes=RING_BYTES, magic=hex(MAGIC), header_words=HDR_WORDS,
                  record_words=REC_WORDS, signatures=96, max_same=3, version=3,
                  capacity=(RING_BYTES - HDR_WORDS * 4 - 96 * 12) // (REC_WORDS * 4), first=40, stop_after=24),
        purpose='passive journal of the stock USB power-up: clock/reset requests, power domains, DWC3 init '
                'with the 0x0428xxxx words and the DWC3 registers at each step; writes only its own RAM ring',
        unchanged='every S148 function (NKA loader, FEE0..FEE4 USB sub-commands, menus, open gate)',
        rejected='USBTRACE1 EG1630XU (ldrex/strex, ring inside the image) - never flash it',
        risk='A wrong byte in a firmware patch can stop the camera from starting; boot-tested in QEMU first.',
        rollback='Flash EG1630WI.BIN (S148) again from the menu; if the camera does not start, the SAPP '
                 'card path can run a RAM copy as in the WN recovery (resume-r12).')
    return image, report


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--output', type=Path, default=OUTPUT)
    p.add_argument('--force', action='store_true', help='overwrite an existing output (not yet given out)')
    a = p.parse_args()
    image, report = build(SOURCE.read_bytes())
    if a.output.exists() and not a.force:
        p.error('Refusing to overwrite an existing artifact')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_bytes(image)
    a.output.with_suffix('.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(artifact=str(a.output), sha256=report['sha256'], bytes=len(image),
                          appended=report['appended_bytes'], changed_body_bytes=len(report['changed_offsets']))))
    for name, h in report['hooks'].items():
        print(h['id'], h['entry'], h['trampoline'], h['window'], name, h['displaced'])


if __name__ == '__main__':
    main()
