# SPDX-License-Identifier: GPL-2.0-or-later
import json
import unittest
from s180_buffers import CAMERA, ROOT, compare, span


class BufferTests(unittest.TestCase):
    def setUp(self):
        self.camera = json.loads(CAMERA.read_text(encoding='utf8'))

    def test_reference_and_leak(self):
        trace = ROOT/'emulator/reports/s179-evidence/s179-sync32-trace.json'
        result = compare(json.loads(trace.read_text(encoding='utf8')), self.camera)
        self.assertEqual(result['camera']['advance'], 99)
        self.assertEqual(result['camera']['max_pending'], 5)
        self.assertEqual(result['runs'][0]['growth'], 88)
        self.assertFalse(result['runs'][0]['within_reference_span'])

    def test_first_job_is_not_a_skip(self):
        trace = ROOT/'emulator/reports/s180-evidence/s180-balance-trace.json'
        stats = compare(json.loads(trace.read_text(encoding='utf8')), self.camera)['output_events']
        self.assertEqual(stats['comparisons'], 16)
        self.assertEqual(stats['excess'], 16)
        self.assertEqual(stats['matched_skips'], 15)
        self.assertEqual(stats['matched_waits'], 1)
        self.assertEqual(stats['skip_hits'], 16)  # One extra hit after the comparison limit.

    def test_release_and_restart_split(self):
        rows = [dict(s, t=s['start']) for s in self.camera['samples']]
        self.assertTrue(compare(dict(events=rows), self.camera)['runs'][0]['within_reference_span'])
        rows[2]['lock'] = 1
        result = compare(dict(events=rows), self.camera)
        self.assertEqual(len(result['runs']), 2)
        self.assertFalse(result['runs'][0]['within_reference_span'])

    def test_wrap_and_reset(self):
        row = self.camera['samples'][0]
        sample = lambda n: dict(row, frame_sequence=n)
        self.assertEqual(span([sample(0xffffffff), sample(2)])['advance'], 3)
        with self.assertRaises(ValueError):
            span([sample(160), sample(1)])


if __name__ == '__main__':
    unittest.main()
