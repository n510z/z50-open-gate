# SPDX-License-Identifier: GPL-2.0-or-later
import json
import sys
import unittest
from s183_rec import analyze, CAMERA, ROOT
sys.path.insert(0, str(ROOT/'emulator/tools/z50_usb'))
from s179_display import FIELDS, REC_FIELDS, sample


class RecordTests(unittest.TestCase):
    def test_dispatch_without_movie(self):
        folder = ROOT/'emulator/reports/s183-evidence/s183-card'
        report = json.loads((folder/'trace.json').read_text())
        log = (folder/'devices.log').read_text(errors='replace')
        camera = json.loads(CAMERA.read_text())
        result = analyze(report, log, camera)
        self.assertEqual([r['key'] for r in result['requests']], ['rec', 'rec', 'menu', 'down'])
        self.assertEqual(result['rec_presses'], 2)
        self.assertEqual((result['encoder'], result['dma']), (0, 0))
        self.assertEqual(result['fat']['movies'], [])
        self.assertEqual(result['prep'], [0])
        self.assertTrue(all(r['card_allowed'] == 1 and not r['card_state']
                            for r in result['requests'][:2]))
        del report['fat']
        self.assertIsNone(analyze(report, log, camera)['fat'])

    def test_rec_matches_usb_without_passing_live_check(self):
        folder = ROOT/'emulator/reports/s183-evidence/s183-gate'
        report = json.loads((folder/'trace.json').read_text())
        log = (folder/'devices.log').read_text(errors='replace')
        result = analyze(report, log, json.loads(CAMERA.read_text()))
        self.assertEqual(result['queue_limit'], 1)
        self.assertFalse(result['live']['live_view_observed'])
        self.assertEqual(result['rec_presses'], 2)
        for request in result['requests'][:2]:
            self.assertEqual(request['key'], 'rec')
            decisions = request['decisions']
            self.assertEqual(len(decisions[0]['rec_path']), 9)
            self.assertEqual(decisions[0]['differences'], {})
            self.assertEqual([int(d['r0'], 16) for d in decisions[:7]], [0, 0, 0, 1, 0, 0, 0])
            self.assertEqual(decisions[6]['pc'], '0x102ffcc6')
        self.assertEqual(result['fat']['movies'], [])

    def test_optional_usb_words(self):
        camera = json.loads(CAMERA.read_text())
        fields = FIELDS | REC_FIELDS
        self.assertEqual({k:hex(a) for k,(a,n) in fields.items()}, camera['addresses'])
        self.assertNotIn('rec_assignment', FIELDS)
        for row in camera['samples']:
            blocks = {}
            for key, (addr, size) in fields.items():
                base = addr & ~15
                offset = addr - base
                block = blocks.setdefault(base, bytearray(16))
                block[offset:offset+size] = row[key].to_bytes(size, 'little')
            class Usb:
                def words(self, base):
                    return blocks.pop(base)
            self.assertEqual(sample(Usb(), fields), {k:row[k] for k in fields})
            self.assertFalse(blocks)


if __name__ == '__main__':
    unittest.main()
