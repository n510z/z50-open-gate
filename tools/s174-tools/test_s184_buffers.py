# SPDX-License-Identifier: GPL-2.0-or-later
import json
import unittest
from s184_buffers import analyze, EVIDENCE


class Samples(unittest.TestCase):
    def setUp(self):
        self.ref = json.loads((EVIDENCE/'s184-fhd.json').read_text(encoding='utf8'))
        self.rows = [dict(e, t=e['start'], name='sample', svc15='0009') for e in self.ref['samples']]

    def analyze(self):
        return analyze({'events': self.rows}, self.ref)

    def test_usb(self):
        result = self.analyze()
        self.assertEqual(result['camera_properties'], [1, 2, 2, 0, 1, 2])
        row, = result['runs']
        self.assertTrue(row['sampled_depth_in_camera_range'])
        self.assertEqual(row['advance'], 338)
        self.assertEqual(row['zero_balances'], 12)

    def test_restart(self):
        self.rows[4]['frame_sequence'] = 1
        self.rows[6]['lock'] = 1
        self.rows[9]['mode'] = 25
        self.assertEqual([r['samples'] for r in self.analyze()['runs']], [4, 2, 2, 2])

    def test_wi_recording_returns_to_preview(self):
        path = EVIDENCE.parents[1]/'reports/s184-evidence/s184-rec/trace.json'
        result = analyze(json.loads(path.read_text(encoding='utf8')), self.ref)
        self.assertEqual(len(result['movie_transitions']), 2)
        for press in result['movie_transitions']:
            changes = press['changes']
            self.assertEqual((changes[0]['mode'], changes[-1]['mode']), (24, 24))
            self.assertTrue(any(e['mode'] == e['output'] == 6 and e['prep'] == 6
                                and e['buffer'] == '0xc3aa25f0' for e in changes))
            self.assertEqual((changes[-1]['prep'], changes[-1]['buffer']), (0, '0x0'))
        pool = result['gui_pool']
        self.assertEqual([p['pool'] for p in pool[-3:]], ['0xd045f200'] * 3)

    def test_no_progress(self):
        for e in self.rows:
            e.update(frame_sequence=54, queue=21)
        row, = self.analyze()['runs']
        self.assertEqual(row['advance'], 0)
        self.assertEqual(row['max_queue'], 21)

    def test_wait(self):
        self.rows[3].update(name='0x100b1046', regs={'r0':'0x00000000'})
        self.rows[4].update(name='0x100b1046', regs={'r0':'0x00000001'})
        w = self.analyze()['waits']['mipu_frame']
        self.assertEqual((w['ok'], w['failed']), (1, 1))

