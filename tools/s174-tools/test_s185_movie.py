# SPDX-License-Identifier: GPL-2.0-or-later
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import Mock, patch
import sys

from s185_movie import creation_delta_ms, matches_directory_time, verify
import s185_record


class MovieTests(unittest.TestCase):
    def test_pcm_length_and_silence(self):
        from s185_movie import fhd_audio
        with patch('s185_movie.subprocess.run') as run:
            run.return_value.stdout = bytes(48048*4)
            result = fhd_audio('video.mov', 'ffmpeg', 60)
            self.assertTrue(result['silent'] and result['length_match'])
            self.assertEqual(result['video_s'], 1.001)
            self.assertFalse(fhd_audio('video.mov', 'ffmpeg', 61)['length_match'])
            run.return_value.stdout = bytes(48048*4) + b'x'
            self.assertFalse(fhd_audio('video.mov', 'ffmpeg', 60)['length_match'])
            run.return_value.stdout = bytes(151344*4)
            self.assertTrue(fhd_audio('video.mov', 'ffmpeg', 189)['length_match'])
            run.return_value.stdout = bytes(151336*4)
            self.assertFalse(fhd_audio('video.mov', 'ffmpeg', 189)['length_match'])

    def test_sd_trace_separates_close_from_input_stall(self):
        from s189_sd import measure
        block = 'sdcard_write_block addr 0x100 size 0x200'
        self.assertIsNone(measure([])['phases'])
        report = measure(['Z50_SD_WRITE_BUSY delay_ns=0', 'sdhci_send_command CMD05 ARG[0]',
                          'sdhci_error timeout', block,
                          'Z50_CAPTURE_OBSERVE W 0x24070c00 size=4 value=0x00008000 ns=123',
                          'Z50_IIP_VIDEO_DMA n=1 repeat=0', 'Z50_IIP_VIDEO_DMA n=2 repeat=1',
                          'Z50_H264_STOP frames=2', 'sdhci_send_command CMD25 ARG[1]', block, block])
        self.assertEqual(report['first_repeat'], 2)
        self.assertEqual(report['busy_ns'], 0)
        self.assertEqual(report['phases']['stream']['bytes'], 0)
        self.assertEqual(report['phases']['after'], dict(commands=1, blocks=2, bytes=1024))
        self.assertEqual(report['logged_sdhci_errors'], 1)

    def test_sensor_input_and_barrier(self):
        from s185_movie import input_path
        args = s185_record.arguments('sd.img', 'out', '2026-12-12T12:00:00', False, video='input.mp4')
        self.assertEqual(args[args.index('--video')+1], 'input.mp4')
        for flag in ('Z50_H264_X264=1', 'Z50_IIP_VIDEO_DMA=1', 'Z50_H264_SERIAL_BANKS=1', 'Z50_M3_IPCU=1'):
            self.assertIn(flag, args)
        self.assertNotIn('Z50_M3_IPCU=1', s185_record.arguments('sd.img', 'out', '', False,
                                                               video='input.mp4', m3=False))
        self.assertIn('Z50_AUDIO_FHD60_PACE=1', args)
        self.assertNotIn('Z50_AUDIO_FHD60_PACE=1', s185_record.arguments(
            'sd.img', 'out', '', False, video='input.mp4', pace_audio=False))
        with self.assertRaises(ValueError):
            s185_record.arguments('sd.img', 'out', '', True, video='input.mp4')
        events = [dict(name='0x1006b510', t=1, iip_frame=0xffffffff),
                  dict(name='0x1006b520', t=2, iip_frame=1, start_events=5)]
        self.assertEqual(s185_record.start_barrier(events),
                         dict(completed=True, events=5, signalled=True, frames=2, wall_s=1))
        events[-1]['start_events'] = 4
        self.assertFalse(s185_record.start_barrier(events)['signalled'])
        self.assertEqual(s185_record.start_barrier(events[:1]), dict(completed=False))
        log = ('Z50_H264_ENCODE frame=0 size=1920x1080 mode=X264_IDR\n'
               'Z50_IIP_VIDEO_DMA n=1 seq=150 input=2 win=3 y=80000000 uv=801ffe00 '
               'size=1920x1080 pitch=1920 top=276 rows=3174 sensor=1058 submitted=1 order=2 age=14 repeat=0 more=0\n')
        self.assertTrue(input_path(log)['contiguous'])
        self.assertTrue(input_path(log)['wi_order'])
        self.assertFalse(input_path(log.replace('order=2', 'order=0'))['wi_order'])
        self.assertTrue(input_path(log)['x264'])
        self.assertEqual(input_path(log)['repeated_buffers'], 0)
        self.assertFalse(input_path(log.replace(' n=1 ', ' n=3 '))['contiguous'])
        self.assertEqual(input_path(log+'Z50_IIP_VIDEO_STALE seq=1')['errors'], 1)

    def test_paced_ftz_is_opt_in(self):
        base = ('card.img', 'out', '2026-12-12T12:00:00', False)
        self.assertNotIn('Z50_H264_FLOW=1', s185_record.arguments(*base, ftz=True))
        args = s185_record.arguments(*base, ftz=True, paced_ftz=True)
        for option in ('--require-lens', 'Z50_H264_FLOW=1', 'Z50_PPC_PREROLL_NS=100000000'):
            self.assertIn(option, args)
        with self.assertRaises(ValueError):
            s185_record.arguments(*base, paced_ftz=True)

    def test_fat_fraction_at_rollover_keeps_strict_comparison(self):
        times = dict(created='2026-12-13T00:00:00', creation_10ms=3)
        stamps = [[2026, 12, 12, 23, 59, 59, 0, 999]]
        self.assertEqual(creation_delta_ms(times, stamps), 31)
        self.assertFalse(matches_directory_time(times, stamps))
        self.assertEqual(creation_delta_ms(dict(times, creation_10ms=131), stamps), 1311)
        self.assertIsNone(creation_delta_ms(dict(times, creation_10ms=200), stamps))
        self.assertIsNone(creation_delta_ms(dict(times, created=None), stamps))
        self.assertIsNone(creation_delta_ms(times, []))

    def test_wi_irq_and_bank_refill_timing(self):
        from s185_movie import encoder_timing
        def write(reg, value, ns, pc='0x102bed06'):
            return (f'Z50_CAPTURE_OBSERVE W 0x24070{reg} size=4 value=0x{value:08x} '
                    f'pc={pc} cpu=1 seq=1 ns={ns} rejected=0')
        log = '\n'.join([write('c00', 0x8000, 100),
                         write('c30', 0x11080, 1100, '0x102bed1a'),
                         write('c30', 0x11080, 1200),
                         write('438', 32, 1300), write('438', 0, 3100)])
        self.assertIsNone(encoder_timing(''))
        timing = encoder_timing(log)
        self.assertIsNone(timing['stop_ms'])
        self.assertEqual(timing['frame_irqs'], 1)
        self.assertEqual(timing['bank_refills'], [dict(irq=1, bank=0, delay_us=2)])
        self.assertEqual(encoder_timing(log+'\n'+write('c00', 0x2000, 3000100))['stop_ms'], 3)

    def test_default_profile_and_optional_ftz(self):
        default = s185_record.arguments('card.img', 'out', '2026-12-12T12:00:00', False)
        self.assertNotIn('--require-lens', default)
        self.assertNotIn('--record-irqs', default)
        self.assertEqual(default[default.index('--record-seconds')+1], '10')
        self.assertEqual(default[default.index('--attach-ms')+1], '600000')
        ftz = s185_record.arguments('card.img', 'out', '2026-12-12T12:00:00', True, True, 47)
        self.assertIn('--require-lens', ftz)
        self.assertIn('--og-chart', ftz)
        self.assertEqual(ftz[ftz.index('--record-irqs')+1], '47')
        self.assertEqual(ftz[ftz.index('--attach-ms')+1], '10000')
        self.assertIn('Z50_JPEG_MODEL=1', ftz)
        self.assertEqual(ftz[ftz.index('--ready-timeout')+1], '210')

    def test_fat_creation_time_matches_wi(self):
        stamps = [[2026, 12, 12, 12, 35, 39, 0, 10]]
        times = dict(created='2026-12-12T12:35:38')
        self.assertTrue(matches_directory_time(times, stamps))
        self.assertFalse(matches_directory_time(times, [[0] * 8]))
        self.assertFalse(matches_directory_time(dict(created=None), stamps))
        self.assertIsNone(matches_directory_time(None, stamps))

    def test_stop_after_40_irqs_and_two_idle_samples(self):
        import s174_trace as trace
        s = Mock()
        remote = s.remote
        irq = 0x102bed12
        regs = {f'r{i}': '0' for i in range(16)}
        irq_regs = dict(regs, r0='0x6e', r15=hex(irq))
        remote.command.return_value = 'OK'
        remote.registers.side_effect = [regs] + [irq_regs] * 40 + [regs, regs, regs]
        # One breakpoint stop and one single-step per interrupt, including
        # those beyond the usual 16-hit limit. Idle samples use Ctrl+C.
        remote.receive.side_effect = ['T02'] + ['T05'] * 80 + ['T02', 'T02', 'T02']
        idle = dict(prep=0, ready=3, lock=0, cap_sm=2, svc15='0009', queue=0,
                    card_allowed=1, card_state=0, error_mask=0, mode=24)
        active = dict(idle, prep=3, mode=6)
        def memory(address, n):
            if address == 0xc1816a18 and 2 <= remote.registers.call_count <= 41:
                self.assertEqual(n, 0x40)
                block = bytearray(n)
                block[0x28] = block[0x18] = 1
                return bytes(block)
            return bytes(n)
        remote.memory.side_effect = memory
        report = dict(events=[], ready_keys=['rec', 'rec'], ready_points=[irq],
                      rtc=True, record_seconds=1, record_irqs=40, key_gap=1)
        after = [dict(idle, frame_sequence=n) for n in (12, 12, 13)]
        with patch.object(trace, 'snapshot', side_effect=[idle] + [active]*40 + after), \
             patch.object(trace.time, 'monotonic', side_effect=range(200)), \
             patch.object(trace.z50_input, 'queue_mcu_key', return_value={'key': 'rec'}), \
             patch('builtins.print'):
            trace.observe(s, 180, {}, report)
        self.assertEqual([e.get('recorder_irqs') for e in report['events'] if 'key_request' in e],
                         [None, 40])
        self.assertEqual(report['record_return_s'], report['events'][-1]['t'])
        self.assertEqual(report['events'][-1]['frame_sequence'], 13)
        self.assertEqual(report['events'][1]['rec_workers'], [0, 0, 1, 0, 0, 0])

    def test_retry_only_before_first_rec(self):
        for keys, attempts in (([], 2), ([60], 1)):
            with self.subTest(keys=keys), tempfile.TemporaryDirectory() as tmp:
                def simulate(cmd, **kwargs):
                    self.assertIn('--sd-copy', cmd)
                    self.assertIn('--require-lens', cmd)
                    self.assertEqual(cmd[cmd.index('--record-irqs')+1], '12')
                    folder = Path(cmd[5])
                    folder.mkdir()
                    (folder / 'trace.json').write_text(json.dumps(dict(ready_timed_out=True)))
                with patch.object(sys, 'argv', ['record', 'card.img', str(Path(tmp)/'output'), '--ftz',
                                                '--ffmpeg', sys.executable]), \
                     patch.object(s185_record.subprocess, 'run', side_effect=simulate) as run, \
                     patch.object(s185_record, 'check', return_value=dict(keys=keys, multiple_frames=False)):
                    self.assertEqual(s185_record.main(), 1)
                    self.assertEqual(run.call_count, attempts)

    def test_missing_or_changed_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            item = dict(file='../other.mov', size=3)
            self.assertIn('error', verify(folder, item, None))
            item['file'] = 'fat-001.mov'
            self.assertIn('error', verify(folder, item, None))
            (folder / item['file']).write_bytes(b'abc')
            self.assertIn('digest', verify(folder, item, None)['error'])

    def test_full_decode_and_truncation(self):
        ffmpeg = os.environ.get('TEST_FFMPEG') or shutil.which('ffmpeg')
        source = Path(__file__).resolve().parents[2] / 'emulator/reports/s169-evidence/DSC_0001_1080p_colorbars.MOV'
        if not ffmpeg or not source.is_file():
            self.skipTest('Need FFmpeg and S169 reference MOV')
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / 'fat-001.mov'
            def decode(data):
                path.write_bytes(data)
                item = dict(file=path.name, size=len(data), sha256=hashlib.sha256(data).hexdigest())
                return verify(folder, item, ffmpeg)
            data = source.read_bytes()
            result = decode(data)
            self.assertEqual(result['decoded_frames'], 15)
            self.assertEqual(result['dimensions'], '1920x1080')
            self.assertIn('error', decode(data[:32776]))
