# SPDX-License-Identifier: GPL-3.0-or-later
"""USBTRACE4 collector (out/v4/SNAKE.NKA) as compiled ARM code on the S140 application fixture (Unicorn).
Covers the application logic only (firmware services, card and screen are fixtures)."""
import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, r'Z:\proshivka\линукс\sapp\session-2026-11-22')
import test_usbclk as fx            # noqa: E402  ClkMachine: card files, busy card, keys, OSD planes
from unicorn import UC_HOOK_MEM_WRITE  # noqa: E402

M = json.loads((ROOT / 'out' / 'EG1630XX.json').read_text(encoding='utf-8'))
FW = (ROOT / 'out' / 'EG1630XX.BIN').read_bytes()
APP = (ROOT / 'out' / 'v4' / 'SNAKE.NKA').read_bytes()
RING = 0xd0387000


def journal(usb=True):
    data = bytearray(0x5000)
    struct.pack_into('<12I', data, 0, 0x34525455, 3, M['ring']['capacity'], 48, 12, 13, 0, 30 if usb else 0, 0, 0, 1, 5)
    struct.pack_into('<6I', data, 4 * 34, 4, 28, M['ring']['bmu_capacity'], 48, 28, 0x5aa55a40)
    struct.pack_into('<4I', data, 160, 7, M['ring']['pd_capacity'], 32, 24)
    struct.pack_into('<4I', data, 4 * 60, 900, 300 if usb else 0, 2, 4)
    data[256:256 + 192] = bytes(range(192))
    return data


def run(mode, files=()):
    t = fx.ClkMachine(APP, press='menu')
    t.files.update({name: b'old' for name in files})
    u = t.u
    u.mem_map(0x10053000, 0x1000)
    site = FW[0x10053884 - 0x10020000:0x10053884 - 0x10020000 + 8]
    if mode == 'xw-firmware':
        xw = (ROOT / 'out' / 'EG1630XW.BIN').read_bytes()
        site = xw[0x10053884 - 0x10020000:0x10053884 - 0x10020000 + 8]
    u.mem_write(0x10053884, site if mode != 'wrong-firmware' else bytes.fromhex('2de9f0412e482f49'))
    u.mem_map(RING, 0x5000)
    ring = journal(mode != 'no-usb')
    if mode == 'no-journal':
        ring[0:4] = b'UTR3'
    u.mem_write(RING, bytes(ring))
    writes = []
    u.hook_add(UC_HOOK_MEM_WRITE, lambda uc, a, addr, n, v, d: writes.append((addr, v)), begin=RING, end=RING + 0x4fff)
    t.busy = mode == 'busy'
    before = t.osd()
    rc = t.run()
    return t, rc & 0xffffffff, writes, bytes(ring), before


class Collector(unittest.TestCase):
    def test_saves_journal(self):
        for mode in ('ok', 'no-usb'):
            t, rc, writes, ring, before = run(mode)
            self.assertEqual(rc, 0x600d)
            saved = bytearray(ring)
            saved[24:28] = struct.pack('<I', 1)                              # written while frozen
            self.assertEqual(t.card, {'A:\\USBTR4A.BIN': bytes(saved)})
            self.assertEqual(writes, [(RING + 24, 1), (RING + 24, 0)])      # freeze, then released
            self.assertEqual(t.osd(), before)                                # camera picture put back

    def test_next_free_name(self):
        t, rc, _, ring, _ = run('ok', ('A:\\USBTR4A.BIN', 'A:\\USBTR4B.BIN'))
        self.assertEqual(rc, 0x600d)
        self.assertEqual(list(t.card), ['A:\\USBTR4C.BIN'])
        self.assertEqual(t.position, {})                                     # every probe closed
        names = [f'A:\\USBTR4{chr(c)}.BIN' for c in range(ord('A'), ord('Z') + 1)]
        t, rc, _, _, _ = run('ok', names)
        self.assertEqual(list(t.card), ['A:\\USBTR4Z.BIN'])

    def test_refuses(self):
        for mode, code in (('wrong-firmware', 0xffffffff), ('xw-firmware', 0xffffffff), ('no-journal', 0xfffffffd)):
            t, rc, writes, _, before = run(mode)
            self.assertEqual(rc, code, mode)
            self.assertEqual(t.card, {})
            self.assertEqual(writes, [])
            self.assertEqual(t.osd(), before)

    def test_card_busy(self):
        t, rc, writes, _, before = run('busy')
        self.assertEqual(rc, 0xfffffffe)
        self.assertEqual(writes, [(RING + 24, 1), (RING + 24, 0)])
        self.assertEqual(t.osd(), before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
