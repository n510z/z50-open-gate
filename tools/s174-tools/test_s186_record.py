# SPDX-License-Identifier: GPL-2.0-or-later
"""WI recorder checks using synthetic snapshots only."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from s185_record import evaluate, main, retry_before_rec


def sample(t, sequence, **kwargs):
    return dict(t=t, name='sample', frame_sequence=sequence, svc15='0009',
                ready=3, lock=0, cap_sm=2, error_mask=0, mode=24, queue=0,
                card_allowed=1, card_state=0, prep=0, rec_state=0, **kwargs)


def successful_cycle():
    trace = dict(events=[sample(60, 62, key_request={'key': 'rec'}),
                         dict(sample(130, 15), record_start_observed=True, mode=6, prep=3, rec_state=1),
                         dict(sample(140, 48), key_request={'key': 'rec'}, mode=6, prep=3, rec_state=1),
                         sample(180, 60), sample(184, 90)], record_return_s=184)
    result = dict(keys=[60, 140], dcf_results=[1], commands=[1, 2, 3, 4, 5, 6, 7, 0],
                  movies=[dict(path='/DCIM/100NZ_50/DSC_0001.MOV', created_matches_wi=True,
                               decoded_frames=60)], encoder_stops=[60])
    return trace, result


class RecordTests(unittest.TestCase):
    def test_early_stop_recovers_but_does_not_pass(self):
        trace, result = successful_cycle()
        trace['early_stop'] = dict(t=140, irqs=60)
        del trace['events'][2]['key_request']
        result['keys'].pop()
        cycle = evaluate(trace, result)
        self.assertFalse(cycle['passed'])
        self.assertEqual(cycle['idle_frame_advance'], 30)
        self.assertEqual(cycle['failures'], ['firmware_stopped_before_requested_irq',
                                             'recording_not_bracketed_by_rec'])
        self.assertFalse(retry_before_rec(trace, result))

    def test_saturated_boot_needs_no_progress_and_no_rec(self):
        from s174_trace import saturated_boot
        events = [dict(sample(i*4, 0), mode=2, ready=0, svc15='0002',
                       cap_sm=1, allocated=1, queue=60) for i in range(6)]
        self.assertTrue(saturated_boot(events))
        self.assertFalse(saturated_boot(events[:-1]))
        for fields in (dict(frame_sequence=1), dict(error_mask=1), dict(allocated=2),
                       dict(ready=3), dict(queue=59), dict(mode=24), dict(rec_state=1),
                       dict(prep=1), dict(t=19.99), dict(svc15='0009')):
            self.assertFalse(saturated_boot(events[:-1]+[dict(events[-1], **fields)]))
        self.assertFalse(saturated_boot([dict(e, virtual_ms=i*1000) for i,e in enumerate(events)]))
        trace = dict(events=events, startup_queue_full_s=20)
        self.assertIn('startup_queue_full', evaluate(trace, dict(keys=[]))['failures'])
        self.assertTrue(retry_before_rec(trace, dict(keys=[])))
        self.assertFalse(retry_before_rec(trace, dict(keys=[10])))
        events[1]['key_request'] = dict(key='rec')
        self.assertFalse(retry_before_rec(trace, dict(keys=[])))

    def test_stop_waiting_on_mux_is_visible(self):
        trace, result = successful_cycle()
        trace['events'][-1].update(prep=4, rec_workers=[2, 0, 3, 5, 1, 1], allocated=304)
        result.update(encoder_stops=[], encoder_timing=dict(stop_ms=None, frame_irqs=244))
        summary = evaluate(trace, result)
        self.assertIn('mux_wait_after_encoder_error', summary['failures'])
        self.assertIn('encoder_stop_not_observed', summary['failures'])
        self.assertEqual(summary['last']['allocated'], 304)
        self.assertFalse(retry_before_rec(trace, result))
        trace['events'][-1]['rec_workers'] = [2, 0, 3, 1, 1, 1]
        result.update(encoder_stops=[63], encoder_timing=dict(stop_ms=4197.645, frame_irqs=63))
        errors = evaluate(trace, result)['failures']
        self.assertIn('mux_wait_after_encoder_stop', errors)
        self.assertNotIn('encoder_stop_not_observed', errors)
        self.assertNotIn('mux_wait_after_encoder_error', errors)

    def test_capture_stop_pending_after_avc(self):
        trace, result = successful_cycle()
        trace['events'][-1].update(prep=6, svc15='000e05', stop_count=1, stop_acks=27)
        result['encoder_stops'] = [36]
        summary = evaluate(trace, result)
        self.assertIn('capture_stop_ack_pending', summary['failures'])
        self.assertEqual(summary['last']['stop_acks'], 27)
        trace['events'][-1].update(stop_count=0, svc15='000f05')
        self.assertNotIn('capture_stop_ack_pending', evaluate(trace, result)['failures'])

    def test_metadata_checks_are_independent_of_fat_and_decoding(self):
        trace, result = successful_cycle()
        result.update(native_dates_match=False, previews={})
        self.assertEqual(evaluate(trace, result)['failures'],
                         ['native_mov_date_not_confirmed', 'missing_wi_previews'])
        result.update(native_dates_match=True, previews=dict(NCVW=[1920, 1080], NCTH=[160, 120]))
        self.assertTrue(evaluate(trace, result)['passed'])

    def test_startup_backlog_is_sustained_and_before_rec_only(self):
        from s174_trace import stalled_start
        events = [dict(sample(30+i*4, 20+i), queue=i+1, ready=1,
                       input_balance=n, output_balance=3*n)
                  for i, n in enumerate((34, 95, 149))]
        self.assertTrue(stalled_start(events))
        trace = dict(events=events, startup_backlog_s=38)
        self.assertTrue(retry_before_rec(trace, dict(keys=[])))
        self.assertFalse(retry_before_rec(trace, dict(keys=[29])))
        self.assertFalse(stalled_start(events[:2]))
        for change in (dict(t=35), dict(ready=3), dict(prep=1), dict(input_balance=0),
                       dict(output_balance=3), dict(queue=0), dict(rec_state=1)):
            self.assertFalse(stalled_start(events[:2] + [dict(events[2], **change)]))

    def test_failed_trace_preserves_partial_report_without_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'out'

            def failed(cmd, **kwargs):
                folder = out/'run-1'
                folder.mkdir()
                (folder/'trace.json').write_text(json.dumps(dict(ready_timed_out=True, events=[])))
                (folder/'devices.log').touch()
                raise subprocess.CalledProcessError(3, cmd)

            with patch.object(sys, 'argv', ['record', 'card.img', str(out), '--ffmpeg', sys.executable]), \
                 patch('s185_record.subprocess.run', side_effect=failed) as run, patch('builtins.print'):
                self.assertEqual(main(), 1)
            run.assert_called_once()
            report = json.loads((out/'run-1/movie.json').read_text())
            self.assertFalse(report['will_retry'])
            self.assertEqual(report['trace_exit'], 3)
            self.assertIn('trace_process_failed', report['cycle']['failures'])

    def test_not_enough_room_for_disposable_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            card = Path(tmp)/'card.img'
            card.write_bytes(b'123')
            with patch.object(sys, 'argv', ['record', str(card), str(Path(tmp)/'out'),
                                            '--ffmpeg', sys.executable]), \
                 patch('s185_record.shutil.disk_usage') as usage, \
                 patch('s185_record.subprocess.run') as run, patch('sys.stderr'):
                usage.return_value.free = 2
                with self.assertRaises(SystemExit):
                    main()
            run.assert_not_called()

    def test_delayed_recording_and_forward_progress(self):
        trace, result = successful_cycle()
        cycle = evaluate(trace, result)
        self.assertTrue(cycle['passed'])
        self.assertEqual(cycle['rec_to_start_s'], 70)
        self.assertEqual(cycle['idle_frame_advance'], 30)
        self.assertEqual(cycle['startup_last']['sequence'], 62)
        self.assertFalse(retry_before_rec(trace, result))

    def test_frozen_or_restarted_live_view(self):
        trace, result = successful_cycle()
        for sequence in (60, 5):
            trace['events'][-1]['frame_sequence'] = sequence
            self.assertIn('live_view_progress_not_confirmed', evaluate(trace, result)['failures'])
        trace['events'][-2]['frame_sequence'] = 0xffffffff
        self.assertTrue(evaluate(trace, result)['passed'])
        trace['events'][-1]['lock'] = 1
        self.assertFalse(evaluate(trace, result)['passed'])

    def test_complete_decode_and_fat_calendar_required(self):
        trace, result = successful_cycle()
        movie = result['movies'][0]
        for changes, reason in ((dict(created_matches_wi=False), 'fat_date_not_confirmed'),
                                (dict(decoded_frames=57), 'encoder_decode_count_mismatch'),
                                (dict(decoded_frames=0), 'mov_decode_failed'),
                                (dict(path='/DCIM/test.mp4'), 'expected_one_new_mov')):
            with self.subTest(changes=changes):
                bad = dict(result, movies=[dict(movie, **changes)])
                self.assertIn(reason, evaluate(trace, bad)['failures'])

    def test_partial_cycle_is_not_success(self):
        trace, result = successful_cycle()
        result.update(commands=[1, 2, 3, 4], dcf_results=[])
        trace['nor_diagnostic'] = 'CAPSVC'
        failures = evaluate(trace, result)['failures']
        self.assertIn('incomplete_command_cycle', failures)
        self.assertIn('dcf_not_confirmed', failures)
        self.assertIn('firmware_fault', failures)

    def test_before_rec_timeout_keeps_peak_queue_and_last_blockers(self):
        trace = dict(ready_timed_out=True, events=[
            dict(sample(60, 0), queue=54, ready=1),
            dict(sample(120, 0), lock=1, ready=1, svc15='0008', input_balance=321, output_balance=963)])
        result = dict(keys=[])
        summary = evaluate(trace, result)
        self.assertEqual(summary['startup_peak_queue'], 54)
        self.assertEqual(summary['startup_last']['service'], '08')
        self.assertEqual(summary['startup_last']['output_balance'], 963)
        self.assertIn('ready_timeout', summary['failures'])
        self.assertTrue(retry_before_rec(trace, result))
        for field in ('nor_diagnostic', 'fat_error', 'record_return_s'):
            self.assertFalse(retry_before_rec(dict(trace, **{field: True}), result))
        self.assertFalse(retry_before_rec(trace, dict(result, commands=[1])))
        self.assertFalse(retry_before_rec(trace, dict(result, movies=[{}])))
        for event in (dict(key_request={'key': 'rec'}), dict(armed_for_keys=[]),
                      dict(record_start_observed=True), dict(rec_state=1), dict(error_mask=1)):
            self.assertFalse(retry_before_rec(dict(trace, events=[event]), result))


if __name__ == '__main__':
    unittest.main()
