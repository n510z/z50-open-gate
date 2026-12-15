# SPDX-License-Identifier: GPL-2.0-or-later
import json
import unittest
from pathlib import Path

from s174_trace import iip_job_sample
from s182_jobs import summarize


class JobTests(unittest.TestCase):
    def test_wi_queue_depths_are_list_lengths(self):
        class Remote:
            def memory(self, addr, size):
                counts = {0xc233f2a8: 2, 0xc233f2c8: 3, 0xc233f2e8: 5}
                return counts.get(addr, 0).to_bytes(size, 'little')

        event = iip_job_sample(Remote(), 0x102bed12, {})
        self.assertEqual(event['wi_iip_queues'], [2, 3, 5])

    def test_ring_and_job(self):
        class Remote:
            def memory(self, addr, size):
                if addr == 0x20100044:
                    return (47).to_bytes(4, 'little')
                if addr == 0xc0000100:
                    return b''.join(i.to_bytes(4, 'little') for i in (7, 0, 9, 0xc2000000))
                if addr == 0xc0000174:
                    return b'\x01'
                if addr in (0x20102200, 0x201023c0):
                    return b'\x01' + bytes(31) + b'\x02\0\0\0'
                return bytes(size)

        r = Remote()
        a = iip_job_sample(r, 0x100ad52e, {})
        self.assertEqual(a['ring_masks'], [257, 0, 0, 0, 0, 0, 0, 257])
        b = iip_job_sample(r, 0x100b21ea, dict(r0='0xc0000100'))
        self.assertEqual(b, dict(iip_frame=47, job_seq=7, job_desc='0xc2000000',
                                 job_flag=1, job_failed=0))
        self.assertEqual(iip_job_sample(r, 0x100b21ea, dict(r0='0x0')), dict(iip_frame=47))

    def test_waits_and_arming(self):
        rows = [dict(t=i, name='0x100aee10', regs=dict(r0=hex(i))) for i in (0, 1)]
        rows[0]['armed'] = [1]
        s = summarize(dict(events=rows, late_points=[1, 2]))
        self.assertEqual(s['unarmed'], ['0x2'])
        self.assertEqual(s['waits'], {'04190009': dict(ok=1, failed=1, first_s=0)})
        rows[0]['regs']['r0'] = '0x02'
        with self.assertRaises(ValueError):
            summarize(dict(events=rows))

    def test_keep_raw_balances(self):
        event = dict(t=1, name='sample', input_balance=0xfffffffd, output_balance=0xfffffffa)
        s = summarize(dict(events=[event]))
        self.assertEqual(s['high_bit']['input_balance']['signed_min'], -3)
        self.assertEqual(s['high_bit']['output_balance']['signed_min'], -6)
        self.assertEqual(s['last']['output_balance'], 0xfffffffa)

    def test_menu_does_not_imply_a_complete_stop(self):
        folder = Path(__file__).resolve().parents[2] / 'emulator/reports/s182-evidence'
        report = json.loads((folder / 's182-next-trace.json').read_text(encoding='utf8'))
        events = report['events']
        self.assertTrue(report['sd_copy'])
        self.assertTrue(any(e['ready'] == 3 and e['card_allowed'] == 1 and
                            not (e['card_state'] or e['lock'] or e['queue']) and
                            e['svc15'][2:4] == '09' and e['cap_sm'] == 2 for e in events))
        self.assertEqual(events[-1]['stop_acks'], 0x1b)
        self.assertGreater(events[-1]['stop_count'], 0)
        summary = summarize(report)
        self.assertEqual(summary['waits']['output']['failed'], 2)
        self.assertEqual(summary['high_bit']['output_balance']['signed_min'], -6)

    def test_missing_measurements(self):
        s = summarize(dict(events=[]))
        self.assertEqual(s['waits'], {})
        self.assertIsNone(s['last']['input_balance'])


if __name__ == '__main__':
    unittest.main()
