# SPDX-License-Identifier: GPL-2.0-or-later
"""Regression on autonomous Live View observations without starting QEMU."""
import json
import unittest
from s179_check import ROOT, check


class LiveViewTraceTests(unittest.TestCase):
    def load(self, name='s179-output'):
        return json.loads((ROOT/f'emulator/reports/s179-evidence/{name}-trace.json').read_text(encoding='utf8'))

    def test_guest_output(self):
        result = check(self.load())
        self.assertTrue(result['live_view_observed'])
        self.assertEqual(result['output_numbers'], list(range(1, 17)))
        self.assertFalse(result['recording_verified'])
        self.assertFalse(result['coverage_verified'])

    def test_card_permission_is_independent_of_movie_and_menu(self):
        report = self.load('s179-sync32')
        result = check(report)
        self.assertTrue(result['live_view_observed'])
        self.assertIn(result['first_verified_s'], result['card_allowed_times_s'])
        self.assertFalse(result['recording_verified'])
        self.assertEqual(result['pending_stop']['missing'], '0x4')
        self.assertGreater(result['pending_stop']['count'], 0)
        report['events'] = [e for e in report['events'] if e['svc15'][2:4] != '0b']
        self.assertIsNone(check(report)['pending_stop'])

    def test_order_and_counter_progress(self):
        report = self.load()
        for e in report['events']:
            if e['name'] == '0x102098b8':
                e['frame_sequence'] = (int(e['frame_sequence'][:2], 16)*2).to_bytes(4, 'little').hex()
        self.assertFalse(check(report)['live_view_observed'])
        report = self.load()
        for e in report['events']:
            if e['name'] == 'ready_b':
                e['t'] = 0
        self.assertIsNone(check(report)['first_verified_s'])

    def test_numbering_alone_is_insufficient(self):
        self.assertFalse(check(self.load('s179-tg66'))['live_view_observed'])

    def test_needs_callback_unlock_and_empty_queue(self):
        for drop in ['ready_b', '0x1020a3bc', 'applv_release']:
            report = self.load()
            report['events'] = [e for e in report['events'] if e['name'] != drop]
            self.assertFalse(check(report)['live_view_observed'])
        report = self.load()
        for e in report['events']:
            e['queue'] = 1
        self.assertFalse(check(report)['live_view_observed'])


if __name__ == '__main__':
    unittest.main()
