# SPDX-License-Identifier: GPL-3.0-or-later
"""USBTRACE4 = exact S148 EG1630WI + USBTRACE3 hooks + a live GEVNTADR write test (EG1630XX.BIN).

Why (mv10/docs/45): the stock DWC3 event-buffer register reads 0 before the cable (USBCLK 1) and SRAM garbage at the
stock USB core init (USBTRACE2/3 hook 6); under SAPP/Linux it never holds a write (Code 43). No readable clock/domain/
RAM_PD word changes in between, so this build tests the register itself on every hook call and records each change
of the result (dead / alive / running / in reset) with the clock requests just before it.

New hooks (all function entries, 8-byte windows, checked like USBTRACE2/3):
  11 0x103303c2 module start: [0x28000000] = 0xF, [0x2B000004] = 0x3C (the DWC3 is unreachable before it)
  12 0x1033175e USB power-up: pin 0x0428101C, reset block 0x2B100000 (0 -> ... -> 0x101)
  13 0x10330308 interrupt 237 handler (external interrupt unit 0x2B000000: the cable)
  14 0x1036a164 USB event dispatcher
  15 0x1036aed8 cable -> USB core init path (calls 0x10369890)
The write test runs only after hooks 11 and 12 (GUARD calls later), only with the reset block at 0x101 and never
while DCTL.RUN_STOP is set; the old value is written back at once (usbtrace4.c probe()).
Logger usbtrace4.c: plain loads/stores only, ring RAM 0xd0387000 (0x5000 bytes) as USBTRACE2/3 (camera-proven by
XV/XW), collected to A:\\USBTR4x.BIN by SNAKE.NKA (collector4.c).
"""
import argparse
import binascii
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
import build_usbtrace as U                  # USBTRACE2: checks, trampolines, source
L, b = U.L, U.b

SOURCE, SOURCE_SHA = U.SOURCE, U.SOURCE_SHA
LOGGER = ROOT / 'usbtrace4.c'
OUTPUT = ROOT / 'out' / 'EG1630XX.BIN'
RING, RING_BYTES, MAGIC, VERSION = 0xd0387000, 0x5000, 0x34525455, 5
HDR_WORDS, REC_WORDS, SIGS, MAX_SAME = 64, 48, 256, 3
PD_WORDS, PD_CAP, PD_FIRST = 32, 32, 24
BMU_WORDS, BMU_CAP, BMU_FIRST = 48, 40, 28
FIRST, STOP_AFTER, GUARD, PATTERN = 12, 10, 8, 0x5aa55a40
CAPACITY = (RING_BYTES - HDR_WORDS * 4 - SIGS * 12 - PD_CAP * PD_WORDS * 4 - BMU_CAP * BMU_WORDS * 4) // (REC_WORDS * 4)

HOOKS = U.HOOKS + [
    (10, 0x101d95d2, 'RAM power-down bit (r0 = desc, r1 = 1 set / 0 clear)', None),
    (11, 0x103303c2, 'USB module start: bus gate 0x28000000 = 0xF', None),
    (12, 0x1033175e, 'USB power-up: pin 0x0428101C, reset block 0x2B100000', None),
    (13, 0x10330308, 'interrupt 237 handler (external interrupt unit, cable)', None),
    (14, 0x1036a164, 'USB event dispatcher', None),
    (15, 0x1036aed8, 'cable -> USB core init path', None),
]
QEMU_MAP = re.compile(r'0x(?:042|2aa|2b0|2b1)[0-9a-f]{5}u')


def qemu_logger():
    """Same code, QEMU-readable address table: QEMU stops on MMIO it does not model, so every address in the head
    part (tables and R_* defines) outside U.QEMU_READABLE becomes 0x04281020. The reset block then never reads
    0x101, so the write test reports 'in reset' and touches nothing (the DWC3 is not modelled)."""
    text = LOGGER.read_text(encoding='utf-8')
    head, tail = text.split('static void reset', 1)
    head = QEMU_MAP.sub(lambda m: m.group(0) if m.group(0) in U.QEMU_READABLE else '0x04281020u', head)
    path = ROOT / 'out' / 'usbtrace4-qemu.c'
    path.parent.mkdir(parents=True, exist_ok=True)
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
        edits.append(b.Edit(entry - b.BASE, original, patch, f'USBTRACE4 hook {hook_id} {name}'))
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
        step='USBTRACE4', source='S148 (EG1630WI)', source_path=str(SOURCE), source_sha256=SOURCE_SHA,
        sha256=b.sha(image), size=len(image), appended_bytes=len(append), logger_bytes=len(logger),
        log_entry=hex(log_entry), camera_verified=False, exclusive_free=True,
        changed_offsets=[hex(b.BASE + i) for i in changed], hooks=layout,
        ring=dict(address=hex(RING), bytes=RING_BYTES, magic=hex(MAGIC), version=VERSION, header_words=HDR_WORDS,
                  signatures=SIGS, max_same=MAX_SAME, pd_words=PD_WORDS, pd_capacity=PD_CAP, pd_first=PD_FIRST,
                  bmu_words=BMU_WORDS, bmu_capacity=BMU_CAP, bmu_first=BMU_FIRST, guard=GUARD,
                  pattern=hex(PATTERN), record_words=REC_WORDS, capacity=CAPACITY, first=FIRST,
                  stop_after=STOP_AFTER),
        purpose='journal of the stock power-up and USB init (as USBTRACE3) plus a write test of the DWC3 event '
                'buffer register on every hook call after the USB power-up, recording when its RAM comes alive; '
                'writes its own RAM ring and, for the test, GEVNTADR (old value restored at once, never while the '
                'controller runs)',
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
