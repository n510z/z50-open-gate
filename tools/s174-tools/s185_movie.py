# SPDX-License-Identifier: GPL-2.0-or-later
"""Verify the extracted virtual FAT movie, independently of recorder counters."""
import argparse
from datetime import datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys


def matches_directory_time(times, stamps):
    """Compare FAT's two-second creation field with the WI calendar, including midnight."""
    if times is None or not stamps:
        return None
    for stamp in stamps:
        try:
            dt = datetime(*stamp[:6])
            rounded = dt.replace(second=dt.second & ~1)
        except (TypeError, ValueError):
            continue
        if times.get('created') == rounded.isoformat():
            return True
    return False


def creation_delta_ms(times, stamps):
    """FAT creation minus the WI descriptor, without changing the pass criterion."""
    if not times or len(stamps) != 1 or len(stamps[0]) != 8:
        return None
    fraction, stamp = times.get('creation_10ms'), stamps[0]
    if type(fraction) is not int or not 0 <= fraction <= 199:
        return None
    try:
        base = datetime.fromisoformat(times.get('created'))
        if base.second & 1 or base.microsecond or not 0 <= stamp[7] <= 999:
            return None
        delta = base + timedelta(milliseconds=10*fraction) - datetime(*stamp[:6], microsecond=stamp[7]*1000)
        return delta // timedelta(milliseconds=1)
    except (ValueError, TypeError, OverflowError):
        return None


def fhd_audio(path, ffmpeg, frames, rate=60000, scale=1001):
    """Compare decoded PCM with the requested WI video clock."""
    try:
        pcm = subprocess.run(
            [str(ffmpeg), '-nostdin', '-v', 'error', '-xerror', '-protocol_whitelist', 'file',
             '-f', 'mov', '-i', str(path), '-map', '0:a:0', '-vn', '-sn', '-dn',
             '-ar', '48000', '-ac', '2', '-f', 's16le', '-'],
            capture_output=True, timeout=90, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        return dict(error=str(exc))
    count, extra = divmod(len(pcm.stdout), 4)
    delta = count * rate - frames * 48000 * scale
    # WI truncates the last PCM block to a multiple of eight stereo samples.
    # E.g. 189 frames -> 151351.2 nominal samples -> 151344 in mdhd and PCM.
    expected = frames * 48000 * scale // (rate * 8) * 8
    return dict(decoded_stereo_samples_48k=count, silent=not any(pcm.stdout),
                duration_s=round(count / 48000, 6), video_s=round(frames * scale / rate, 6),
                delta_samples=round(delta / rate, 3), expected_wi_samples=expected,
                length_match=bool(count and not extra and count == expected))


def verify(folder, item, ffmpeg):
    name = item.get('file', '')
    if not re.fullmatch(r'fat-\d{3,}\.(mov|mp4)', name):
        return dict(error='no extracted file')
    path = folder / name
    if not path.is_file() or path.stat().st_size != item['size']:
        return dict(error='FAT size mismatch or missing file')
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != item.get('sha256'):
            return dict(error='FAT digest mismatch')
    if not ffmpeg:
        return dict(error='no ffmpeg')
    try:
        result = subprocess.run(
            [str(ffmpeg), '-nostdin', '-v', 'error', '-xerror', '-protocol_whitelist', 'file',
             '-f', 'mov', '-noautorotate', '-i', str(path), '-map', '0:V:0', '-an', '-sn', '-dn',
             # The S169 reference has non-monotonic presentation times. Hash every
             # decoded picture in order without asking the muxer to repair timing.
             '-vf', 'setpts=N/(FRAME_RATE*TB)', '-fps_mode', 'passthrough', '-f', 'framemd5', '-'],
            capture_output=True, text=True, errors='replace', timeout=180)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return dict(error=str(exc))
    if result.returncode or result.stderr.strip():
        return dict(error=result.stderr.strip()[-512:] or f'ffmpeg exit {result.returncode}')
    hashes = [line.rsplit(',', 1)[-1].strip() for line in result.stdout.splitlines()
              if re.match(r'^\s*\d+\s*,', line)]
    geometry = re.search(r'#dimensions 0:\s*(\d+x\d+)', result.stdout)
    clock = re.search(r'#tb 0:\s*(\d+/\d+)', result.stdout)
    return dict(decoded_frames=len(hashes), distinct_frames=len(set(hashes)),
                decode_time_base=clock.group(1) if clock else None,
                dimensions=geometry.group(1) if geometry else None)


def encoder_timing(log):
    """Measure WI's first H.264 stream from MMIO writes in guest time."""
    start = stop = None
    pictures = 0
    pending = {}
    refill = []
    writes = re.compile(r'^Z50_CAPTURE_OBSERVE W 0x24070(c00|c30|438) size=4 '
                        r'value=(0x[0-9a-f]+) pc=(0x[0-9a-f]+) .*?\bns=(\d+) rejected=0', re.M)
    for reg, value, pc, ns in writes.findall(log):
        value, ns = int(value, 16), int(ns)
        if reg == 'c00' and value == 0x8000:
            if start is not None:
                break
            start = ns
        if start is None:
            continue
        if reg == 'c00' and value == 0x2000:
            stop = ns
        # WI acknowledges twice. Only the IRQ handler counts as a picture.
        if reg == 'c30' and pc == '0x102bed1a' and value & 0x1000:
            pictures += 1
            for bit, bank in ((0x10000, 0), (0x20000, 32)):
                if value & bit:
                    pending[bank] = pictures, ns
        if reg == '438' and value in pending:
            n, ack = pending.pop(value)
            refill.append(dict(irq=n, bank=value, delay_us=round((ns-ack)/1000, 3)))
    if start is None:
        return None
    return dict(frame_irqs=pictures, stop_ms=round((stop-start)/1e6, 3) if stop is not None else None,
                bank_refills=refill)


def input_path(log, uhd_events=None):
    """Check the deferred Y/UV transfers independently of the codec's STOP."""
    rows = re.findall(r'^Z50_IIP_VIDEO_DMA n=(\d+) seq=(\d+) input=(\d+) win=(\d+) '
                      r'y=([0-9a-f]+) uv=([0-9a-f]+) size=(\d+x\d+) pitch=(\d+) '
                      r'top=(\d+) rows=(\d+).*?submitted=(\d+)', log, re.M)
    order = [int(n) for n in re.findall(r'^Z50_IIP_VIDEO_DMA .*? order=(\d+) ', log, re.M)]
    repeats = [int(n) for n in re.findall(r'^Z50_IIP_VIDEO_DMA .*? repeat=(\d+) ', log, re.M)]
    # WI sends (2,0,1) for each three-frame group. Count DMA IDs and
    # submission indices separately so a stale destination cannot pass.
    correct_order = bool(rows) and len(order) == len(repeats) == len(rows) and all(
        n == i - i % 3 + (2, 0, 1)[i % 3] for i, n in enumerate(order))
    if uhd_events is not None:
        # WI UHD submits in display order. Compare the sampled native
        # descriptor addresses with both DMA planes. The first slot can
        # precede REC, so check relative sequence numbers across the clip.
        descriptors = [bytes.fromhex(e['encoder_input']) for e in uhd_events
                       if e.get('encoder_input') and e.get('mode') == 16]
        pairs = []
        offsets = set()
        for desc in descriptors:
            if len(desc) != 28:
                continue
            offset = struct.unpack_from('<H', desc, 14)[0]
            offsets.add(offset)
            y, uv = struct.unpack_from('<II', desc, 20)
            pairs.append((y + offset, uv + offset))
        # S228: the camera step 4096p uses pitch 4096 with x origin 0. Take the
        # origin from the native descriptors; only one origin per clip is valid.
        origin = offsets.pop() if len(offsets) == 1 else 128
        observed = [(int(r[4], 16), int(r[5], 16)) for r in rows]
        count = min(len(observed), len(pairs))
        # The first bank may already be armed when the slot-write
        # observer starts. Require each such row in the scan trace and
        # in the native descriptor samples, before the first write.
        scans = {(int(seq), int(idx), int(base, 16) + 128)
                 for seq, idx, base in re.findall(
                     r'^Z50_IIP_VIDEO_ROW seq=(\d+) ch=0 row=([0-3]) mask=[0-9a-f]+ '
                     r'slots=[0-9a-f]+/([0-9a-f]+)/', log, re.M)}
        scans = {(seq, idx, base - 128 + origin) for seq, idx, base in scans}
        pitches = {'4096x2736': '4240', '4128x2752': '4272', '4176x1984': '4320', '4176x2176': '4320',
                   '4176x2784': '4320', '4224x2816': '4368'}
        if origin == 0:
            pitches['4096x2736'] = '4096'
        loaded = sum(r[10] == '0' for r in rows)
        correct_order = (count >= 2 and observed[:count] == pairs[:count]
                         and len(order) == len(repeats) == len(rows)
                         and all(n == order[0] + i for i, n in enumerate(order))
                         and loaded <= min(count, 4)
                         and all(r[3] == '1' and r[7] == pitches.get(r[6], '3984')
                                 for r in rows)
                         and all(r[10] == '0' and (int(r[1]), order[i], observed[i][0]) in scans
                                 for i, r in enumerate(rows[:loaded]))
                         and all(r[10] == '1' for r in rows[loaded:]))
    handshake = ('Z50_M3_REPLY n=1 boot=1' in log and 'Z50_M3_REPLY n=2 boot=0' in log
                 and 'Z50_M3_IPCU W +134=00000004' in log and 'Z50_M3_UNSUPPORTED' not in log)
    noise = re.findall(r'^Z50_IIP_NOISE order=(\d+) first=(\d+) rows=(\d+) synthetic=1$', log, re.M)
    phases = re.findall(r'^Z50_IIP_PHASE order=(\d+) phase=(\d+) first=2528 rows=32 synthetic=1$', log, re.M)
    return dict(transfers=len(rows), wi_order=correct_order, m3_handshake=handshake,
                phase_frames=len(phases),
                phase_order=bool(phases) and len(phases) == len(rows) and
                    [int(n) for n, _ in phases] == order and
                    all(int(n) == i and int(p) == i % 3 for i, (n, p) in enumerate(phases)),
                synthetic_noise_frames=len(noise),
                noise_bands=sorted({(int(first), int(size)) for _, first, size in noise}),
                noise_order=bool(noise) and [int(n) for n, _, _ in noise] == order,
                repeated_buffers=sum(n > 0 for n in repeats) if repeats else None,
                grids=len(re.findall(r'^Z50_IIP_VIDEO_GRID order=', log, re.M)),
                distinct_slots=len(set(order)) if order else None,
                contiguous=bool(rows) and all(
                    int(row[0]) == i for i, row in enumerate(rows, 1)),
                input_frames=len({row[2] for row in rows}),
                windows=sorted({int(row[3]) for row in rows}),
                geometries=sorted({row[6] for row in rows}),
                sensor_spans=sorted({(int(row[8]), int(row[9])) for row in rows}),
                submitted_only=sum(int(row[10]) for row in rows),
                x264=bool(re.search(r'^Z50_H264_ENCODE frame=0 .*mode=X264_IDR\b', log, re.M)),
                errors=len(re.findall(r'^Z50_(?:IIP_VIDEO_MISS|IIP_VIDEO_STALE|IIP_VIDEO_GRID_ERROR|IIP_NOISE_ERROR|H264_ERROR)\b', log, re.M)))


def measure_chart(path, ffmpeg):
    """Inspect a decoded frame independently of the emulated ISP counters."""
    from io import BytesIO
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'emulator/emulator'))
    try:
        from PIL import Image
        from og_coverage import measure
    finally:
        sys.path.pop(0)
    out = subprocess.run([str(ffmpeg), '-nostdin', '-v', 'error', '-xerror',
                          '-protocol_whitelist', 'file', '-f', 'mov', '-noautorotate',
                          '-i', str(path), '-map', '0:V:0', '-frames:v', '1',
                          '-pix_fmt', 'gray', '-f', 'image2pipe', '-c:v', 'png', '-'],
                         capture_output=True, timeout=60, check=True)
    with Image.open(BytesIO(out.stdout)) as frame:
        return measure(frame)


def session_stamps(report, index):
    """Do not match MOV 1 against the timestamp of MOV 2, even on the same card."""
    events = report['events']
    if report.get('repeat_rec'):
        ends = [e['event_count'] for e in report.get('lv_returns', [])]
        if index > len(ends):
            return []
        start = ends[index-1] if index else 0
        end = ends[index] if index < len(ends) else len(events)
        if not 0 <= start < end <= len(events):
            return []
        events = events[start:end]
    return [e['fat_timestamp'] for e in events if 'fat_timestamp' in e]


def check(folder, ffmpeg):
    report = json.loads((folder / 'trace.json').read_text(encoding='utf8'))
    events = report['events']
    diagnostic = report.get('nor_diagnostic', '')
    fault = re.search(r'task\s*:\s*\[(\w+)\]', diagnostic)
    pc = re.search(r'\(PC\)\s*=([0-9A-Fa-f]+)', diagnostic)
    log = (folder / 'devices.log').read_text(encoding='utf8', errors='replace')
    files = report.get('fat', {}).get('movies', [])
    stamps = [e['fat_timestamp'] for e in events if 'fat_timestamp' in e]
    movies = [dict(path=m['path'], size=m['size'], fat_times=m.get('fat_times'),
                   created_matches_wi=matches_directory_time(m.get('fat_times'), clip_stamps),
                   creation_delta_ms=creation_delta_ms(m.get('fat_times'), clip_stamps),
                   **verify(folder, m, ffmpeg))
              for i, m in enumerate(files) for clip_stamps in [session_stamps(report, i)]]
    path = input_path(log, events if report.get('uhd25') else None)
    if path['x264'] and (path['geometries'] == ['1920x1080'] or report.get('uhd25')):
        for movie, item in zip(movies, report.get('fat', {}).get('movies', [])):
            if movie.get('decoded_frames'):
                from s190_uhd import GUARD_30, UHD_40, uhd_clock
                profile = report.get('uhd25', {}).get('profile')
                shadow30 = bool((report.get('uhd25') or {}).get('shadow30'))
                rate = uhd_clock(profile, shadow30)[1] if report.get('uhd25') else (60000, 1001)
                movie['audio'] = fhd_audio(folder/item['file'], ffmpeg, movie['decoded_frames'], *rate)
                if profile in ('lab-guard','lab-guard-4096p','lab-guard-4224','lab-guard-4224m','lab-guard-4096m'):
                    try:
                        from s212_mov import dimensions
                        movie['container_geometry'] = dimensions(folder/item['file'])
                    except (ImportError, OSError, ValueError, KeyError, struct.error) as exc:
                        movie['geometry_error'] = str(exc)
                if profile in (GUARD_30, UHD_40) or shadow30:
                    from s204_guard import sps
                    key = 'UHD40' if profile == UHD_40 else 'UHD30'
                    movie[key.lower()+'_audio_pace'] = f'Z50_AUDIO_{key}_PACE ' in log
                    try:
                        movie['sps_rate'] = str(sps(folder/item['file'], ffmpeg))
                    except (OSError, ValueError, ArithmeticError, subprocess.SubprocessError) as exc:
                        movie['sps_error'] = str(exc)
                if report.get('uhd25') and report.get('target', {}).get('chart') == 'OG1':
                    try:
                        movie['chart'] = measure_chart(folder/item['file'], ffmpeg)
                    except (ImportError, ValueError, OSError, subprocess.SubprocessError) as exc:
                        movie['chart_error'] = str(exc)
    return dict(input_path=path,
                keys=[e['t'] for e in events if e.get('key_request', {}).get('key') == 'rec'],
                return_to_live_view_s=report.get('record_return_s'),
                ready_timed_out=bool(report.get('ready_timed_out')),
                fault_task=fault[1] if fault else None, fault_pc=pc[1] if pc else None,
                stop_irq=next((e['recorder_irqs'] for e in events
                               if 'key_request' in e and 'recorder_irqs' in e), None),
                timestamps=stamps,
                dcf_results=[int(e['regs']['r0'], 16) for e in events if e['name'] == '0x10255c82'],
                commands=[int(e['regs']['r0'], 16) for e in events if e['name'] == '0x1013bfde'],
                drained_from=[int(n) for n in re.findall(r'^Z50_H264_DRAIN frames=(\d+)', log, re.M)],
                encoder_stops=[int(n) for n in re.findall(r'^Z50_H264_STOP frames=(\d+)', log, re.M)],
                encoder_timing=encoder_timing(log),
                fat_error=report.get('fat_error'), movies=movies,
                multiple_frames=any(m.get('decoded_frames', 0) >= 2 for m in movies),
                scope='Full video decode with normalized PTS. PCM checked for length. '
                      'OG1 measures a test scene only. Physical sensor coverage is unverified.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--ffmpeg', default=os.environ.get('TEST_FFMPEG') or shutil.which('ffmpeg'))
    args = parser.parse_args()
    result = check(args.run, args.ffmpeg)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['multiple_frames'] else 1)
