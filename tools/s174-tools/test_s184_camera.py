# SPDX-License-Identifier: GPL-2.0-or-later
import unittest

from s184_camera import USB, analyze, checked, fee2, load


class CameraModes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = analyze()

    def test_verified_profiles(self):
        runs = self.report['runs']
        self.assertEqual(sum(r.get('verified_sha256_blocks', 0) for r in runs), 42)
        self.assertEqual([(p['d0a0'], p['prep0_modes'], p['prep3_modes'])
                          for p in self.report['profiles']], [(0, [25], [16]), (7, [24], [10])])
        self.assertEqual([(r['prior_d0a0'], r['d0a0'], r['samples'][0]['mode'])
                          for r in runs[1:3]], [(0, 7, 24), (7, 0, 25)])

    def test_record_stop_and_usb(self):
        rec = self.report['runs'][-1]
        self.assertEqual(rec['verified_fee2_states'], 8)
        self.assertEqual(rec['dimensions'], [3840, 2160])
        rows = rec['samples']
        self.assertEqual([(s['d1f0'], s['d1a2'], s['mode']) for s in rows[:2]], [(0, 0, 25), (1, 1, 25)])
        self.assertEqual([(s['mode'], s['adjacent'], s['prep']) for s in rows[5:7]],
                         [(16, 16, 3), (25, 16, 0)])
        fhd = self.report['runs'][3]
        self.assertEqual([(s['mode'], s['prep']) for s in fhd['samples']], [(24, 0), (10, 3), (10, 3), (24, 0)])

    def test_invalid_evidence(self):
        folder = USB / 's112-lv-1080prev'
        block = load(folder / 'report.json')['snapshots'][0]['blocks']['driver_state']
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            checked(folder / 'preview-driver_state.bin', dict(block, sha256='0'*64), 0xc18c05f8)
        with self.assertRaisesRegex(ValueError, 'Failed'):
            list(fee2([dict(operation='0x94fd', params=[0xfee2], response=0x200f, response_params=[])]))


if __name__ == '__main__':
    unittest.main()
