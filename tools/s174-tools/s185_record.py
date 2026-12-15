# SPDX-License-Identifier: GPL-2.0-or-later
"""Run a WI REC cycle on a disposable FAT32 image and verify the exported video."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from s180_buffers import live, sequence
from s185_movie import check
from s186_date import analyze as inspect_dates
from s190_uhd import LIVE_ROWS, PROFILES, BIG, WIDER, WIDE_LAB, FIELD_LAB, GUARD_LAB, GUARD_4096, GUARD_4096P
from s190_uhd import OUTPUTS, FULL_MODES, GUARD_4224, GUARD_4224M, GUARD_4096M, GUARD_30, UHD_40, uhd_clock


def arguments(card, folder, stamp, chart, ftz=False, stop_irq=None, paced_ftz=False,
              steady=False, encode_input=False, video=None, m3=True, pace_audio=True):
    if steady or encode_input or video:
        ftz = paced_ftz = True
    if video and chart:
        raise ValueError('Choose one sensor input')
    if paced_ftz and not ftz:
        raise ValueError('Paced FTZ requires the virtual FTZ lens')
    options = [
        str(card), str(folder), '--compact', '--sd-copy', '--wi', '--lv-diagnostics',
        '--virtual-lens', '--attach-ms', '10000' if ftz else '600000', '--mode-dial', 'M',
        '--initial-key-ms', '1900', '--icount-shift', '5', '--iip-jobs', '--require-card',
        '--ready-sequence', '60' if ftz else '40', '--rtc', stamp, '--ready-key', 'rec', '--ready-key', 'rec',
        '--seconds', str(max(480, 270 + 2 * (stop_irq or 0))), '--ready-timeout', '210',
        '--point', '0x101bada4', '--point', '0x100b1fa8', '--point', '0x102098b8',
    ]
    if ftz:
        options.append('--require-lens')
        if paced_ftz:
            options += ['--device', 'Z50_H264_FLOW=1', '--device', 'Z50_PPC_PREROLL_NS=100000000']
            for pc in ('1006b510', '1006b440', '1006b458', '1006b520'):
                options += ['--ready-point', '0x' + pc]
    else:
        for point in ('0x101f3aec', '0x10242d66', '0x10242d9e'):
            options += ['--point', point]
    if stop_irq is None:
        options += ['--record-seconds', '10']
    else:
        options += ['--record-seconds', '1', '--record-irqs', str(stop_irq), '--key-gap', '1']
    if chart:
        options.append('--og-chart')
    if video:
        options += ['--video', str(video)]
    if steady:
        options += ['--device', 'Z50_PPC_LV_PACE=1', '--device', 'Z50_PPC_RECORD_PACE=1']
    if encode_input or video:
        options += ['--device', 'Z50_IIP_VIDEO_DMA=1', '--device', 'Z50_H264_X264=1']
        options += ['--device', 'Z50_LV_CPU_SHIFT=3', '--device', 'Z50_H264_SERIAL_BANKS=1']
        if m3:
            options += ['--device', 'Z50_M3_IPCU=1']
        if pace_audio:
            options += ['--device', 'Z50_AUDIO_FHD60_PACE=1']
    for device in (
        'PPC_FRAME_EDGE=1', 'MVD_MODEL=1', 'PPC_DRAIN_MODEL=1', 'PPC_PAIR_TG=1',
        'PPC_STREAM_PERIOD_NS=66666668', 'IIP_FE_SYNC=1', 'EXMCU_HOLD_MS=250',
        'LENS_PROFILE=ftz', 'IMP_STREAM=1', 'IIP_CH1_LATENCY=1', 'IDMAC_ERROR_IRQ=1',
        'CAPTURE_OBSERVE=h264', 'AUDIO_DMA=1', 'H264_STREAM=1', 'H264_FPS=10' if steady else 'H264_FPS=15', 'H264_PREVIEW=1',
        'JPEG_MODEL=1',
    ):
        options += ['--device', 'Z50_' + device]
    for address in ('102ffc28 1013bc82 1013bfde 10255c44 10368c36 10255c82 1026e104 '
                    '10276caa 102f17d0 1026cf3e 102772ee 104d60aa 10256f12 10294f34 '
                    '104d6062 1026cf94 1026cf9e 1026cfb6 102ffcc6 1014909c 1026e27c '
                    '10148464 10204474 101fd3b2 10202702 101448d2 1040d03a 10277354 '
                    '104d60ba 102bed12 104d57c8 10277360 101491c8 10256a2a 1027cc5a '
                    '10257020 1027700e 10276232 10277fc4 1026e294').split():
        options += ['--ready-point', '0x' + address]
    return options


def state(event):
    """Retain the sampled card, lens and capture state at each stage."""
    if not event:
        return None
    keys = ('t', 'mode', 'ready', 'lock', 'queue', 'cap_sm', 'prep', 'rec_state',
            'input_balance', 'output_balance', 'card_allowed', 'card_state',
            'lens_mount', 'error_mask', 'stop_count', 'stop_acks')
    return dict({k: event.get(k) for k in keys}, service=event['svc15'][2:4],
                workers=event.get('rec_workers'), allocated=event.get('allocated'),
                sequence=sequence(event))


def retry_before_rec(trace, result):
    # Never infer that a retry is safe from a missing MOV. A key may already
    # have been queued even when WI has not reached its first movie command.
    return ((trace.get('ready_timed_out') is True or trace.get('startup_backlog_s') is not None
             or trace.get('startup_queue_full_s') is not None)
            and not trace.get('nor_diagnostic')
            and not trace.get('record_return_s')
            and not trace.get('fat_error') and not trace.get('fat', {}).get('movies')
            and not result['keys'] and not result.get('commands') and not result.get('movies')
            and not any('key_request' in e or 'armed_for_keys' in e or e.get('record_start_observed')
                        or e.get('rec_state') == 1 or e.get('error_mask')
                        for e in trace.get('events', [])))


def start_barrier(events):
    """Measure WI's event wait in guest frames, separate from host wall time."""
    request = next((e for e in events if e['name'] == '0x1006b510'), None)
    if not request:
        return None
    done = next((e for e in events if e['name'] == '0x1006b520' and e['t'] >= request['t']), None)
    if not done:
        return dict(completed=False)
    mask = done.get('start_events', 0)
    return dict(completed=True, events=mask, signalled=(mask & 5) == 5,
                frames=(done['iip_frame'] - request['iip_frame']) % 2**32,
                wall_s=round(done['t'] - request['t'], 3))


def chart_matches(chart, rows, columns=3976, *, top=None, full_width=4000):
    # Require independent measurements on both axes of the decoded chart.
    # Regression thresholds for this synthetic input, not sensor precision.
    for axis, expected, tolerance in (('x', 100*columns/full_width, .04), ('y', 100*rows/3728, .15)):
        measured = chart.get(axis, {}).get('visible_percent')
        if not isinstance(measured, (float, int)) or not abs(measured - expected) <= tolerance:
            return False
    if top is not None:
        # Equal spans can hide a displaced crop (S191 Y4 vs I8). Compare
        # the decoded boundaries to the experiment, independently of DMA.
        size = chart.get('source_size')
        if not isinstance(size, (list, tuple)) or len(size) != 2:
            return False
        for i, (axis, full, first, span) in enumerate((
                ('x', 5600, (full_width-columns)*2800/full_width, columns*5600/full_width),
                ('y', 3728, top, rows))):
            edges = chart[axis].get('source_edges_px')
            if (not isinstance(size[i], int) or size[i] <= 0 or
                    not isinstance(edges, (list, tuple)) or len(edges) != 2):
                return False
            for value, target in zip(edges, (first, first+span)):
                if not isinstance(value, (float, int)) or not abs(value*full/size[i]-target) <= 4:
                    return False
    return True


def evaluate(trace, result):
    """Check one WI cycle independently of the command-line exit code."""
    events = trace.get('events', [])
    keys = result['keys']
    startup = [e for e in events if not keys or e['t'] <= keys[0]]
    end = events[-1] if events else None
    started = next((e['t'] for e in events if e.get('record_start_observed')), None)
    reasons = []
    if trace.get('early_stop'):
        reasons.append('firmware_stopped_before_requested_irq')
    if trace.get('uhd25'):
        profile = trace['uhd25']['profile']
        if trace['uhd25'].get('split_stop'):
            from s190_uhd import ROW5
            stop = trace['uhd25'].get('disarmed')
            if not stop or len(keys) != 2 or stop['t'] != keys[1] or not any(
                    e['t'] > keys[1] and e['mode'] == 25 and e['prep'] == 0
                    and e.get('prm_magic') == 0 and e.get('row5') == list(ROW5)
                    for e in events):
                reasons.append('split_stop_unverified')
        c2 = profile in PROFILES and profile not in ('control', UHD_40)
        size = '%dx%d' % OUTPUTS[profile] if profile in OUTPUTS else '3840x2560' if c2 else '3840x2160'
        if trace['uhd25'].get('width_control'):
            size = '4176x%d' % trace['uhd25']['width_control']
        shadow30 = trace['uhd25'].get('shadow30',False)
        menu, (rate, scale) = uhd_clock(profile,shadow30)
        field_width = profile in (FIELD_LAB, GUARD_LAB, GUARD_4096, GUARD_4096P, GUARD_4224, GUARD_4224M, GUARD_4096M, GUARD_30)
        span = {**dict.fromkeys(FULL_MODES,(2,3723)),
                GUARD_LAB: (0,3718), GUARD_4096: (0,3718), GUARD_4096P: (0,3718), GUARD_4224: (0,3718), GUARD_4224M: (0,3718), GUARD_4096M: (0,3718), GUARD_30: (0,3718), UHD_40: (298,3131),
                FIELD_LAB: (0,3724), WIDE_LAB: (0,3718), 'c2': (16, 3696), 'c2-stock-pyr': (16, 3696),
                'c2-i4': (2, 3696), 'c2-i4-p666': (2, 3713), 'c2-wide-p666': (8, 3713),
                'c2-w4-p666': (2, 3713), 'c2-live-p666': (2,3713), 'c2-live-w4': (2,3713), 'c2-live-w2': (0,3718),
                'c2-y4': (16, 3713), 'c2-i8': (8, 3713), 'c2-wide': (8, 3713), 'control': (298, 3131)}[profile]
        path = result.get('input_path', {})
        if profile in BIG:
            from s193_pool import verified
            q = 704 if profile in FULL_MODES else 670 if field_width else 668 if profile in ('c2-live-w2', WIDE_LAB) else 666
            if profile == 'lab-shadow-4176':
                from s204_shadow import verified_stages
                if not verified_stages(trace['uhd25']):
                    reasons.append('shadow_layout_unconfirmed')
            elif not verified(trace['uhd25'].get('allocator', {}), q):
                reasons.append('pyramid_allocator_unconfirmed')
        if path.get('geometries') != [size] or list(map(tuple, path.get('sensor_spans', []))) != [span]:
            reasons.append('uhd_isp_window_unconfirmed')
        if not any(e['mode'] == 25 and live(e) for e in startup):
            reasons.append('uhd_live_view_unconfirmed')
        if not any(e['mode'] == 16 and e.get('prep') == 3 and
                   e.get('movie_ui') == [*menu, 0, 0] and
                   e.get('og', [None, None])[1] == (0x3154474f if c2 else 0) for e in events):
            reasons.append('uhd_record_profile_unconfirmed')
        for movie in result.get('movies', []):
            if profile in (GUARD_LAB, GUARD_4096P, GUARD_4224, GUARD_4224M, GUARD_4096M) and not movie.get('container_geometry', {}).get('geometry_equal'):
                reasons.append('mov_tkhd_avc1_avc_mismatch_or_unverified')
            if movie.get('dimensions') != size or movie.get('decode_time_base') != f'{scale}/{rate}':
                reasons.append('uhd_stream_geometry_or_rate_unconfirmed')
            if not movie.get('audio', {}).get('length_match'):
                reasons.append('uhd_audio_length_unconfirmed')
            if profile in (GUARD_30,UHD_40) or shadow30:
                from fractions import Fraction
                key = 'uhd40' if profile == UHD_40 else 'uhd30'
                if movie.get('sps_rate') != str(Fraction(rate,scale)):
                    reasons.append(key+'_h264_clock_unconfirmed')
                if not movie.get(key+'_audio_pace'):
                    reasons.append(key+'_pcm_clock_unconfirmed')
            if trace.get('target', {}).get('chart') == 'OG1':
                columns = LIVE_ROWS[profile][4] if profile in FULL_MODES else 3988 if field_width else 3980 if profile in WIDER else 3976
                if not chart_matches(movie.get('chart', {}), span[1], columns,
                                     top=span[0],full_width=4200 if profile in FULL_MODES else 4000):
                    reasons.append('uhd_chart_crop_unconfirmed')
    options = trace.get('provenance', {}).get('device_options', {})
    if options.get('Z50_IIP_PHASE_FILE'):
        path = result.get('input_path', {})
        if (not path.get('phase_order') or path.get('phase_frames') != path.get('transfers')
                or trace.get('uhd25', {}).get('profile') != 'c2'):
            reasons.append('phase_replay_unconfirmed')
    if options.get('Z50_PYRAMID_NOISE') == '1':
        path = result.get('input_path', {})
        profile = trace.get('uhd25', {}).get('profile')
        expected = {'c2-stock-pyr': (2188, 372), 'c2': (2548, 12)}.get(profile)
        if (not expected or not path.get('noise_order')
                or list(map(tuple, path.get('noise_bands', []))) != [expected]
                or path.get('synthetic_noise_frames') != path.get('transfers')):
            reasons.append('pyramid_noise_not_confirmed')
    if options.get('Z50_LV_CPU_SHIFT'):
        barrier = start_barrier(events)
        if not barrier or not barrier.get('signalled'):
            reasons.append('rec_barrier_not_confirmed')
    if options.get('Z50_H264_X264') == '1':
        path = result.get('input_path', {})
        if (not path.get('contiguous') or not path.get('x264') or path.get('errors')
                or [path.get('transfers')] != result.get('encoder_stops')):
            reasons.append('iip_to_x264_not_confirmed')
        if path.get('repeated_buffers'):
            reasons.append('repeated_iip_buffers')
        if not path.get('wi_order'):
            reasons.append('wi_input_order_not_confirmed')
        if options.get('Z50_M3_IPCU') == '1' and not path.get('m3_handshake'):
            reasons.append('m3_handshake_not_confirmed')
        if path.get('geometries') == ['1920x1080'] and any(
                not m.get('audio', {}).get('length_match') for m in result.get('movies', [])):
            reasons.append('fhd_audio_length_not_confirmed')
        if options.get('Z50_IIP_GRID') == '1' and path.get('grids') != path.get('transfers'):
            reasons.append('missing_wi_grid')
    if trace.get('startup_backlog_s') is not None:
        reasons.append('startup_backlog')
    if trace.get('startup_queue_full_s') is not None:
        reasons.append('startup_queue_full')
    if trace.get('ready_timed_out'):
        reasons.append('ready_timeout')
    if trace.get('nor_diagnostic'):
        reasons.append('firmware_fault')
    if trace.get('fat_error'):
        reasons.append('fat_error')
    if len(keys) != 2 or started is None or not keys[0] <= started < keys[1]:
        reasons.append('recording_not_bracketed_by_rec')
    if result.get('commands') != [1, 2, 3, 4, 5, 6, 7, 0]:
        reasons.append('incomplete_command_cycle')
    if end and end.get('prep') == 4 and end.get('rec_workers') == [2, 0, 3, 5, 1, 1]:
        reasons.append('mux_wait_after_encoder_error')
    if (end and end.get('prep') == 4 and end.get('rec_workers') == [2, 0, 3, 1, 1, 1]
            and result.get('encoder_stops')):
        reasons.append('mux_wait_after_encoder_stop')
    if (end and end.get('prep') == 6 and end.get('stop_count') and
            end.get('svc15', '')[2:4] == '0e' and result.get('encoder_stops')):
        reasons.append('capture_stop_ack_pending')
    timing = result.get('encoder_timing')
    if timing and timing['stop_ms'] is None and not result.get('encoder_stops') and len(keys) == 2:
        reasons.append('encoder_stop_not_observed')
    if result.get('dcf_results') != [1]:
        reasons.append('dcf_not_confirmed')
    if 'native_dates_match' in result and result['native_dates_match'] is not True:
        reasons.append('native_mov_date_not_confirmed')
    preview_size = [int(n) for n in size.split('x')] if trace.get('uhd25') else [1920, 1080]
    # Original DSC_0018 and DSC_0019 both have a stock-size NCVW JPEG
    # after PRM disarm. The H.264 dimensions above must still be 3840x2560.
    if trace.get('uhd25', {}).get('split_stop'):
        preview_size = [3840, 2160]
    if 'previews' in result and (result['previews'].get('NCVW') != preview_size
                                 or result['previews'].get('NCTH') != [160, 120]):
        reasons.append('missing_wi_previews')
    movies = result.get('movies', [])
    if len(movies) != 1 or not movies[0]['path'].lower().endswith('.mov'):
        reasons.append('expected_one_new_mov')
    else:
        movie = movies[0]
        if movie.get('created_matches_wi') is not True:
            reasons.append('fat_date_not_confirmed')
        if movie.get('decoded_frames', 0) < 2:
            reasons.append('mov_decode_failed')
        elif result.get('encoder_stops') != [movie['decoded_frames']]:
            reasons.append('encoder_decode_count_mismatch')
    # Two identical snapshots of a frozen VM also pass the basic idle flags.
    # Verify forward progress across the last two idle samples after STOP.
    step = None
    stopped = keys[1] if len(keys) == 2 else (trace.get('early_stop') or {}).get('t')
    idle = [e for e in events if stopped is not None and e['t'] > stopped and e['name'] == 'sample'][-2:]
    if (len(idle) == 2 and trace.get('record_return_s') == idle[-1]['t']
            and all(live(e) and e['mode'] == (25 if trace.get('uhd25') else 24)
                    and e['queue'] == e['prep'] == e['rec_state'] == 0
                    and e['card_allowed'] == 1 and e['card_state'] == 0 for e in idle)):
        step = (sequence(idle[1]) - sequence(idle[0])) % 2**32
    if not step or step >= 2**31:
        reasons.append('live_view_progress_not_confirmed')
    return dict(passed=not reasons, failures=reasons, idle_frame_advance=step,
                start_barrier=start_barrier(events),
                startup_last=state(startup[-1]) if startup else None,
                startup_peak_queue=max((e['queue'] for e in startup), default=None),
                observed_start_s=started,
                rec_to_start_s=round(started - keys[0], 3) if started is not None and keys else None,
                last=state(end))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('output', type=Path)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--og-chart', action='store_true')
    source.add_argument('--video', type=Path, help='Movie or folder of frames, implies --encode-input')
    parser.add_argument('--full-scene', action='store_true', help='Input directory with four 5600x3728 chart frames')
    parser.add_argument('--encode-input', action='store_true',
                        help='Encode IIP planes using x264, implies --paced-ftz')
    parser.add_argument('--iip-grid', action='store_true',
                        help='Require the calibrated WI movie grid, implies --encode-input')
    parser.add_argument('--split-stop', action='store_true',
                        help='S196: restore the ISP row and disarm PRM just before the STOP key')
    parser.add_argument('--uhd25', choices=PROFILES,
                        help='Run disposable WI UHD or C2 profiles with IIP and x264')
    parser.add_argument('--pyramid-noise', action='store_true',
                        help='Synthetic luma residuals calibrated on Z50 C2 2640/25p only')
    parser.add_argument('--pyramid-luma', action='store_true',
                        help='Include the measured tone shift in the noise model, implies --pyramid-noise')
    parser.add_argument('--phase-file', type=Path,
                        help='Replay measured DSC_0306 luma residual on flat Y=92 input in C2')
    parser.add_argument('--no-m3', action='store_true',
                        help='Control run without the experimental M3 transport (no AF computation)')
    parser.add_argument('--unpaced-audio', action='store_true',
                        help='Control run with 48 kHz per virtual second independent of H.264 pacing')
    parser.add_argument('--sd-busy-us', type=int,
                        help='Enable SD trace and set virtual write completion delay (0..100000 us)')
    parser.add_argument('--record-queue-probe', action='store_true',
                        help='Sample the WI work queue from encoder IRQ80')
    parser.add_argument('--wi-frect-probe', action='store_true', help='Sample actual WI first/last mesh cells')
    parser.add_argument('--wi-afn-probe', action='store_true',
                        help='Observe native affine tables on return from WI 10127c8e')
    parser.add_argument('--wi-stop-probe', action='store_true',
                        help='Trace firmware callbacks and pending mask on STOP')
    lens = parser.add_mutually_exclusive_group()
    lens.add_argument('--ftz', action='store_true', help='Experimental FTZ instead of delayed mount')
    lens.add_argument('--steady', action='store_true', help='Pace Live View and recording together at 10 Hz')
    lens.add_argument('--paced-ftz', action='store_true',
                      help='FTZ with 10 Hz video preparation and H.264 input/IRQ flow control')
    parser.add_argument('--stop-irq', type=int, default=12,
                        help='Request stop after N encoder IRQs (default 12, WI drains at least one second)')
    parser.add_argument('--ffmpeg', default=os.environ.get('TEST_FFMPEG') or shutil.which('ffmpeg'))
    parser.add_argument('--native-cadence', action=argparse.BooleanOptionalAction, default=None,
                        help='Set nominal PPC and AVC periods in virtual time (default on for 4K40)')
    parser.add_argument('--photo-exit', action='store_true',
                        help='S205: restore constructor inputs and test a photo switch after movie LV returns')
    parser.add_argument('--repeat-rec', action='store_true', help='Check two clips in a single WI session')
    parser.add_argument('--direct-iip', action='store_true', help='Model single-shot IIP completion IRQs (control only)')
    parser.add_argument('--picture-clock', action='store_true', help='Log each virtual AVC timer callback')
    parser.add_argument('--selector-cycle', action='store_true', help='Switch to photo and back before second UHD40 REC')
    parser.add_argument('--pace-preview', action=argparse.BooleanOptionalAction, default=None,
                        help='Run preview at 15 Hz before capture (default on with --native-cadence)')
    parser.add_argument('--grid20',action='store_true',help='QEMU-only FIFO retention experiment')
    parser.add_argument('--uhd-grid', type=int, choices=(16, 20), help='QEMU-only UHD40 grid retention')
    parser.add_argument('--iip-epoch', action='store_true', help='Retire prior IIP destinations on PPC restart after AVC STOP')
    parser.add_argument('--grid-jobs', action='store_true',help='Trace WI grid jobs in QEMU (4176 25p or scheduled UHD 40p)')
    parser.add_argument('--fast-movie-cpu', action='store_true',
                        help='Experimental 4K40 or grid jobs: double TCG instruction budget after 32 preview frames')
    parser.add_argument('--keep-tail', action='store_true', help='QEMU only, retain partial GOP at STOP')
    parser.add_argument('--stop-on-repeat',action='store_true',
                        help='QEMU S215 only: send the existing STOP key at the first cached AVC input during REC')
    faults = parser.add_mutually_exclusive_group()
    faults.add_argument('--iip-rec-hold', type=int, choices=range(1,9),
                        help='S215 hold IIP processing for N-1 out of N periods on REC ticks 15 to 44 only')
    faults.add_argument('--iip-divisor', type=int, choices=range(1,9),
                        help='S215 fault injection, every Nth IIP output with FE still running. Adds input probes.')
    parser.add_argument('--iip-bursts', type=int, choices=range(2, 17),
                        help='S222 repeat a 30-tick late episode every 60 ticks in the first REC')
    parser.add_argument('--iip-schedule', choices=('late', 'pace', 'baseline'),
                        help='S218 WI timing diagnostic, one late IIP row or bounded bank pacing')
    parser.add_argument('--avc-wait-iip', action='store_true',
                        help='QEMU only: allow two periods for an unpublished IIP slot')
    parser.add_argument('--avc40', action='store_true', help='Align WI AVC setup with 40p and level 5.2 in QEMU')
    parser.add_argument('--mov-4176', action='store_true', help='Enable WI dimension selection for 4176 in QEMU')
    parser.add_argument('--shadow30', action='store_true', help='QEMU 4176 at 30000/1001')
    parser.add_argument('--width-control', type=int, choices=(1984,2176),
                        help='QEMU-only 4176 width test with a shorter output plane')
    parser.add_argument('--trace-returns', action='store_true', help='Trace WI capture owner masks and releases')
    args = parser.parse_args()
    if args.trace_returns and not (args.repeat_rec and args.grid_jobs and args.mov_4176):
        parser.error('--trace-returns requires paired WI 4176 grid jobs')
    if args.width_control and not (args.grid20 and args.mov_4176 and args.keep_tail and not args.shadow30):
        parser.error('--width-control requires disposable 4176 25p, --grid20 and --keep-tail')
    if args.iip_bursts and not (args.iip_schedule == 'late' and args.iip_rec_hold == 2
                               and args.stop_irq and args.stop_irq >= 44 + 60 * (args.iip_bursts - 1)):
        parser.error('--iip-bursts requires late, hold 2 and enough IRQs for the final episode')
    if args.shadow30 and not (args.mov_4176 and args.keep_tail and args.native_cadence):
        parser.error('--shadow30 requires --mov-4176 --keep-tail --native-cadence')
    if args.stop_on_repeat and not (args.iip_rec_hold and args.iip_rec_hold>1 and args.split_stop and not args.repeat_rec):
        parser.error('--stop-on-repeat requires a single split-stop IIP hold experiment')
    # Divisor one records the same probes without withholding any IIP row.
    control = (args.iip_rec_hold == 1 and args.iip_schedule == 'baseline'
               and (not args.repeat_rec or args.iip_epoch))
    if args.iip_schedule and not ((args.iip_rec_hold == 2 or control) and args.avc_wait_iip
            and args.grid_jobs and args.picture_clock and not args.stop_on_repeat):
        parser.error('S218 requires --iip-rec-hold 2 --grid-jobs --avc-wait-iip --picture-clock')
    # S221: inject the S218 delay only in the first take, then check that
    # the same guest can restart and deliver a clean second stream.
    repeat_grid = (args.repeat_rec and (args.iip_schedule == 'late' or control) and args.direct_iip
                   and not args.selector_cycle and (args.uhd_grid or args.grid20))
    if args.iip_epoch and not repeat_grid:
        parser.error('--iip-epoch needs a paired WI grid experiment')
    hold40 = (args.iip_rec_hold and args.avc40 and (not args.grid_jobs or args.iip_schedule)
              and not args.grid20 and
              (not args.repeat_rec or repeat_grid) and not args.steady and args.native_cadence is not False)
    if (args.iip_divisor or args.iip_rec_hold) and not (args.keep_tail and args.wi_stop_probe and
            (hold40 or (args.uhd25 == 'lab-shadow-4176' and args.mov_4176))):
        parser.error('IIP experiments require shadow 4176 MOV or single AVC40 hold, keep-tail and WI STOP probe')
    if args.avc_wait_iip and not (args.iip_rec_hold and (args.mov_4176 or args.avc40)):
        parser.error('--avc-wait-iip requires a WI IIP hold experiment')
    if args.keep_tail and not (args.avc40 or (args.mov_4176 and args.wi_stop_probe and args.stop_irq)):
        parser.error('--keep-tail requires --avc40 or --mov-4176 with STOP probe and IRQ')
    if args.avc40 and (args.uhd25 != 'lab-uhd-40' or not args.stop_irq):
        parser.error('--avc40 requires lab-uhd-40 and --stop-irq')
    if args.mov_4176 and (args.uhd25 != 'lab-shadow-4176' or not args.split_stop):
        parser.error('--mov-4176 requires lab-shadow-4176 and --split-stop')
    if args.native_cadence is None:
        args.native_cadence = args.uhd25 == UHD_40 and not args.steady
    if args.pace_preview is None:
        args.pace_preview = args.native_cadence
    if args.selector_cycle and not (args.repeat_rec and args.uhd25 == UHD_40):
        parser.error('--selector-cycle requires --repeat-rec and lab-uhd-40')
    if args.repeat_rec and not (args.native_cadence and args.stop_irq and args.video and args.wi_stop_probe
                                and (args.uhd25 == UHD_40 or (args.split_stop and args.photo_exit))):
        parser.error('--repeat-rec needs native cadence, video, STOP IRQ and WI probe, plus split STOP and photo exit for 4176')
    if args.grid20 and not args.grid_jobs:
        parser.error('--grid20 requires --grid-jobs')
    if args.uhd_grid is not None and not (args.iip_schedule and hold40 and args.keep_tail):
        parser.error('--uhd-grid requires a scheduled WI UHD40 hold experiment')
    if args.grid_jobs and not (args.iip_rec_hold and args.native_cadence and not args.shadow30
                               and (not args.repeat_rec or repeat_grid)):
        parser.error('--grid-jobs needs native WI hold, repeat requires late or epoch control, direct IIP and a grid limit')
    if args.fast_movie_cpu and (not args.native_cadence or (args.uhd25 != UHD_40 and not args.grid_jobs)):
        parser.error('--fast-movie-cpu requires lab-uhd-40 with native cadence')
    if args.photo_exit and (args.uhd25 != 'lab-shadow-4176' or not args.split_stop):
        parser.error('--photo-exit requires lab-shadow-4176 and --split-stop')
    if args.native_cadence and (args.uhd25 not in (UHD_40,'lab-shadow-4176') or args.steady):
        parser.error('--native-cadence needs lab-uhd-40 or lab-shadow-4176, without --steady')
    if args.pyramid_luma:
        args.pyramid_noise = True
    if args.split_stop and args.uhd25 not in LIVE_ROWS:
        parser.error('--split-stop requires a live UHD25 profile')
    if args.phase_file and (not args.phase_file.is_file() or args.uhd25 != 'c2'
                            or not args.video or args.pyramid_noise):
        parser.error('--phase-file requires --uhd25 c2 with --video and without synthetic noise')
    if args.pyramid_noise and args.uhd25 not in ('c2', 'c2-stock-pyr'):
        parser.error('--pyramid-noise requires --uhd25 c2 or c2-stock-pyr')
    if args.uhd25:
        if args.iip_grid or args.unpaced_audio:
            parser.error('UHD25 requires paced audio and the sensor/ISP crop path')
        args.encode_input = True
        args.og_chart = not args.video
    if args.iip_grid:
        args.encode_input = True
    if args.video and not args.video.exists():
        parser.error('Missing input video or directory')
    if args.full_scene and (not args.video or not args.video.is_dir()):
        parser.error('--full-scene requires --video with an image directory')
    if args.sd_busy_us is not None and not 0 <= args.sd_busy_us <= 100000:
        parser.error('--sd-busy-us must be in 0..100000')
    if args.record_queue_probe and args.stop_irq < 80:
        parser.error('--record-queue-probe needs --stop-irq >= 80')
    if args.steady or args.encode_input or args.video:
        args.paced_ftz = True
    if args.paced_ftz:
        args.ftz = True
    if args.stop_irq is not None and not 1 <= args.stop_irq <= 2400:
        parser.error('--stop-irq must be in 1..2400')
    if not args.ffmpeg or not shutil.which(args.ffmpeg):
        parser.error('Provide --ffmpeg or put ffmpeg on PATH')
    args.output.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, TEST_FFMPEG=args.ffmpeg, Z50_MMIO_QUIET='1')
    env['Z50_TEST_PHOTO_EXIT'] = env['Z50_RESTORE_PHOTO_INPUTS'] = '1' if args.photo_exit else '0'
    for attempt in (1, 2):
        # s174_trace keeps its writable SD copy under the output directory.
        if args.image.is_file() and shutil.disk_usage(args.output).free < args.image.stat().st_size:
            parser.error(f'Insufficient free space for the virtual SD copy under {args.output}')
        folder = args.output / f'run-{attempt}'
        # WI's clean calibration profile reports +00:00 in NCTG tag 0x19.
        stamp = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec='seconds')
        cmd = [sys.executable, '-B', '-u', str(Path(__file__).with_name('s174_trace.py')),
               *arguments(args.image, folder, stamp, args.og_chart, args.ftz, args.stop_irq,
                          args.paced_ftz, args.steady, args.encode_input, args.video, not args.no_m3,
                          not args.unpaced_audio and not args.uhd25)]
        if args.pace_preview:
            cmd += ['--device','Z50_PPC_PREVIEW_NS=66666668']
            cmd[cmd.index('--ready-timeout')+1] = '420'
        if args.fast_movie_cpu:
            cmd[cmd.index('Z50_LV_CPU_SHIFT=3')] = 'Z50_LV_CPU_SHIFT=2'
        if args.uhd25:
            if args.native_cadence:
                hz, scale = uhd_clock(args.uhd25,args.shadow30)[1]
                fps = str(hz) if scale == 1 else f'{hz/scale:.12f}'
                cmd[cmd.index('Z50_H264_FPS=15')] = f'Z50_H264_FPS={fps}'
                cmd[cmd.index('Z50_PPC_STREAM_PERIOD_NS=66666668')] = f'Z50_PPC_STREAM_PERIOD_NS={1000000000*scale//hz}'
                if args.uhd25 == UHD_40:
                    # Limit the transition to two frame periods. At 100 ms
                    # the first AVC banks can consume a slot twice at 40 Hz.
                    cmd[cmd.index('Z50_PPC_PREROLL_NS=100000000')] = 'Z50_PPC_PREROLL_NS=50000000'
            if (args.uhd25 in FULL_MODES or args.uhd25 == UHD_40) and args.stop_irq:
                # Host time only. Allow for full-size software render and
                # trace overhead without changing guest cadence or STOP.
                cmd[cmd.index('--seconds') + 1] = str(max(480, 360 + 6 * args.stop_irq))
            if args.split_stop:
                cmd += ['--split-stop']
            if args.mov_4176:
                cmd += ['--mov-4176']
                if args.width_control:
                    cmd += ['--width-control', str(args.width_control)]
            if args.avc40:
                cmd += ['--avc40']
            if args.keep_tail:
                cmd += ['--keep-tail']
            clock_option = {GUARD_30:'Z50_UHD30=1',UHD_40:'Z50_UHD40=1'}.get(args.uhd25,'Z50_UHD25=1')
            if args.shadow30:
                cmd.append('--shadow30')
                clock_option = 'Z50_UHD30=1'
            if args.uhd25 == UHD_40:
                for address in ('102762d6','104f50fe','104d0f6e','101cf494','10277e2a',
                                '10297578','102975e0','10463a98','104b2d14','104f22ae','102559ee',
                                '102776ea','10463ac4'):
                    cmd += ['--point', '0x'+address]
            cmd += ['--uhd25', args.uhd25, '--device', clock_option,
                    '--device', 'Z50_SFLT_MODEL=1', '--device', 'Z50_DAFI_MODEL=1']
            if args.pyramid_noise:
                cmd += ['--device', 'Z50_PYRAMID_NOISE=1']
            if args.pyramid_luma:
                cmd += ['--device', 'Z50_PYRAMID_LUMA=1']
            if args.phase_file:
                cmd += ['--device', 'Z50_IIP_PHASE_FILE='+str(args.phase_file.resolve())]
        if args.sd_busy_us is not None:
            cmd += ['--sd-trace', '--device', f'Z50_SD_WRITE_BUSY_US={args.sd_busy_us}']
        if args.record_queue_probe:
            cmd += ['--record-queue-probe']
        if args.wi_stop_probe:
            cmd += ['--wi-stop-probe']
        if args.trace_returns:
            cmd += ['--trace-returns']
        if args.avc_wait_iip:
            cmd += ['--device', 'Z50_AVC_WAIT_IIP=1']
            # Give the host time to observe the return to live view under
            # concurrent TCG traces. This does not extend any guest deadline.
            wall = cmd.index('--seconds') + 1
            cmd[wall] = str(max(960, int(cmd[wall])))
        if args.iip_schedule:
            cmd += ['--ready-point', '0x10292dfe']
            if args.iip_schedule == 'late':
                cmd += ['--device', 'Z50_IIP_RECOVER=1']
                if args.iip_bursts:
                    cmd += ['--device', f'Z50_IIP_REC_BURSTS={args.iip_bursts}']
            if args.iip_schedule == 'pace':
                cmd += ['--device', 'Z50_WI_PACE_BANK=1']
        if args.iip_divisor or args.iip_rec_hold:
            option = (f'Z50_IIP_REC_HOLD={args.iip_rec_hold}' if args.iip_rec_hold
                      else f'Z50_IIP_OUTPUT_DIVISOR={args.iip_divisor}')
            cmd += ['--device', option]
            if args.grid_jobs:
                cmd.append('--grid-jobs')
                if args.grid20:
                    cmd.append('--grid20')
                if args.uhd_grid is not None:
                    cmd += ['--uhd-grid', str(args.uhd_grid)]
            if args.stop_on_repeat:
                cmd += ['--stop-on-repeat']
            for branch in ('0x1029317e','0x102931ce','0x1012ee80'):
                cmd += ['--ready-point', branch]
        if args.picture_clock:
            cmd += ['--device', 'Z50_H264_TRACE_CLOCK=1']
        if args.direct_iip:
            cmd += ['--device', 'Z50_IIP_DIRECT_IRQ=1']
        if args.iip_epoch:
            cmd += ['--device', 'Z50_IIP_EPOCH=1']
        if args.selector_cycle:
            cmd.append('--selector-cycle')
        if args.repeat_rec:
            cmd += ['--repeat-rec']
            cmd[cmd.index('--seconds')+1] = str(2*int(cmd[cmd.index('--seconds')+1])+240)
        if args.wi_frect_probe:
            # Host wall limits only. No change to the guest clock or the STOP IRQ.
            for flag, lower in (('--seconds', 1800), ('--ready-timeout', 900)):
                idx = cmd.index(flag) + 1
                cmd[idx] = str(max(int(cmd[idx]), lower))
            cmd += ['--ready-point', '0x10127de6']
        if args.wi_afn_probe:
            cmd += ['--ready-point', '0x10127de2']
        if args.full_scene:
            cmd += ['--full-scene']
        if args.iip_grid:
            cmd += ['--device', 'Z50_IIP_GRID=1']
        print(f'WI, FTZ={args.ftz}, attempt {attempt}, output {folder}', flush=True)
        trace_exit = 0
        with (args.output / f'events-{attempt}.log').open('xb') as log:
            try:
                subprocess.run(cmd, stdout=log, env=env, check=True)
            except subprocess.CalledProcessError as exc:
                # The tracer writes its partial evidence in finally. Preserve
                # it, but never retry a failed process or accept it as a pass.
                if not (folder / 'trace.json').is_file() or not (folder / 'devices.log').is_file():
                    raise
                trace_exit = exc.returncode
        trace = json.loads((folder / 'trace.json').read_text(encoding='utf8'))
        result = check(folder, args.ffmpeg)
        if args.sd_busy_us is not None:
            from s189_sd import measure
            with (folder / 'devices.log').open(encoding='utf8', errors='replace') as log:
                summary = measure(log)
            (folder / 'sd.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf8')
        if result['multiple_frames'] and not args.repeat_rec:
            result.update(native_dates_match=False, previews={})
            try:
                dates = inspect_dates(folder)
            except (OSError, ValueError, KeyError, OverflowError) as exc:
                result['metadata_error'] = str(exc)
            else:
                (folder / 'dates.json').write_text(json.dumps(dates, indent=2) + '\n', encoding='utf8')
                result.update(native_dates_match=dates['native_dates_match'], previews=dates['previews'])
        if args.repeat_rec:
            from s207_repeat import evaluate_pair
            result['cycle'] = evaluate_pair(folder, trace, result)
        else:
            result['cycle'] = evaluate(trace, result)
        if args.iip_divisor or args.iip_rec_hold:
            result['iip_experiment'] = option
            result['avc_wait_iip'] = args.avc_wait_iip
            if args.iip_schedule:
                result['iip_schedule'] = args.iip_schedule
                if args.iip_bursts:
                    result['iip_bursts'] = args.iip_bursts
            if (args.iip_divisor or args.iip_rec_hold) > 1:
                result['cycle']['passed'] = False
                result['cycle']['failures'].append('diagnostic_fault_injection')
        if args.photo_exit:
            from s205_release import photo_exit
            result['photo_exit'] = photo_exit(trace)
            if not result['photo_exit']['confirmed'] or not trace['uhd25'].get('restored_inputs'):
                result['cycle']['passed'] = False
                result['cycle']['failures'].append('photo_memory_not_restored')
        if trace_exit:
            result['cycle']['passed'] = False
            result['cycle']['failures'].append('trace_process_failed')
            result['trace_exit'] = trace_exit
        result['attempt'] = attempt
        result['will_retry'] = (not trace_exit and attempt == 1 and not args.iip_divisor
                                and not args.iip_rec_hold and retry_before_rec(trace, result))
        summary = json.dumps(result, indent=2)
        (folder / 'movie.json').write_text(summary + '\n', encoding='utf8')
        print(summary, flush=True)
        if result['cycle']['passed']:
            return 0
        if not result['will_retry']:
            break
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
