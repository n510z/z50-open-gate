# SPDX-License-Identifier: GPL-3.0-or-later
"""USBTRACE3 = exact S148 EG1630WI + USBTRACE2 hooks + RAM power-down hook 0x101d95d2 (EG1630XW.BIN).

Why (camera run 1 of USBTRACE2, camera-runs/run1-*/ANALYSIS-RU.md): stock clears RAM_PD 0x04281058 bit by bit,
each after a clock request of its block, and the DWC3 RAM then holds GEVNTADR; SAPP/Linux keep 0x61C80040. The
exact order (which clock, then which RAM bit) fell into the overwritten part of the USBTRACE2 ring.

Hook 10 = 0x101d95d2(r0 = desc: bit, (desc>>16)&15 != 0 -> 0x0428105C; r1 = 1 set / 0 clear), reached only by
the wrappers 0x101d9616 (set) / 0x101d961c (clear) with b, so lr is the real caller (28 call sites, no pointers).
Window: push.w {r4-r8,lr}; mov r6,r0; mov r7,r1 (8 bytes); r12 unused in the function.
Logger usbtrace3.c: plain loads/stores only, ring RAM 0xd0387000 (0x5000 bytes) as in USBTRACE2 (camera-proven by
XV), collected to A:\\USBTR3x.BIN by SNAKE.NKA. All checks of build_usbtrace (USBTRACE2) apply to every hook.
"""
import argparse
import binascii
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
import build_usbtrace as U                  # USBTRACE2: checks, trampolines, source
L, b = U.L, U.b

SOURCE, SOURCE_SHA = U.SOURCE, U.SOURCE_SHA
LOGGER = ROOT / 'usbtrace3.c'
OUTPUT = ROOT / 'out' / 'EG1630XW.BIN'
RING, RING_BYTES, MAGIC, VERSION = 0xd0387000, 0x5000, 0x33525455, 4
HDR_WORDS, REC_WORDS, SIGS, MAX_SAME = 64, 48, 256, 3
PD_WORDS, PD_CAP, PD_FIRST, FIRST, STOP_AFTER = 32, 64, 48, 20, 16
CAPACITY = (RING_BYTES - HDR_WORDS * 4 - SIGS * 12 - PD_CAP * PD_WORDS * 4) // (REC_WORDS * 4)

HOOKS = U.HOOKS + [
    (10, 0x101d95d2, 'RAM power-down bit (r0 = desc, r1 = 1 set / 0 clear)', None),
]


def qemu_logger():
    """Same code, QEMU-readable address table (see build_usbtrace.qemu_logger)."""
    import re
    text = LOGGER.read_text(encoding='utf-8')
    head, tail = text.split('static void reset', 1)
    head = re.sub(r'0x(?:042|2aa)[0-9a-f]{5}u',
                  lambda m: m.group(0) if m.group(0) in U.QEMU_READABLE else '0x04281020u', head)
    path = ROOT / 'out' / 'usbtrace3-qemu.c'
    path.write_text(head + 'static void reset' + tail, encoding='utf-8')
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
        near = U.near_branches_into(source, entry, size, function)
        if near:
            raise ValueError(f'{name}: branches into the window from {near}')
        ip = U.ip_read_after(source, entry, size, function)
        if ip:
            raise ValueError(f'{name}: ip read after a mid-function window: {ip}')
        patch = L.hook_bytes(entry, at)
        if len(patch) > size:
            raise ValueError(f'{name}: patch longer than the displaced window')
        patch += source[entry - b.BASE + len(patch):entry - b.BASE + size]
        original = source[entry - b.BASE:entry - b.BASE + size]
        edits.append(b.Edit(entry - b.BASE, original, patch, f'USBTRACE3 hook {hook_id} {name}'))
        layout[name] = dict(id=hook_id, entry=hex(entry), trampoline=hex(at), window=size, displaced=displaced)
        blobs.append(code)
        at += len(code)
    wide = U.wide_branches_into(source, windows)
    if wide:
        raise ValueError(f'wide branches into hook windows: {wide}')
    pointers = U.pointers_into(source, windows)
    if pointers:
        raise ValueError(f'code pointers into hook windows: {pointers}')
    append = bytes(append_at - (b.BASE + len(body))) + b''.join(blobs)
    hits = U.exclusive_sites(b''.join(blobs), append_at)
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
        step='USBTRACE3', source='S148 (EG1630WI)', source_path=str(SOURCE), source_sha256=SOURCE_SHA,
        sha256=b.sha(image), size=len(image), appended_bytes=len(append), logger_bytes=len(logger),
        log_entry=hex(log_entry), camera_verified=False, exclusive_free=True,
        changed_offsets=[hex(b.BASE + i) for i in changed], hooks=layout,
        ring=dict(address=hex(RING), bytes=RING_BYTES, magic=hex(MAGIC), version=VERSION, header_words=HDR_WORDS,
                  signatures=SIGS, max_same=MAX_SAME, pd_words=PD_WORDS, pd_capacity=PD_CAP, pd_first=PD_FIRST,
                  record_words=REC_WORDS, capacity=CAPACITY, first=FIRST, stop_after=STOP_AFTER),
        purpose='passive journal of the stock power-up and USB init: clock/reset requests, power domains, every RAM '
                'power-down bit request with the clock requests just before it, DWC3 init; writes only its own RAM ring',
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
