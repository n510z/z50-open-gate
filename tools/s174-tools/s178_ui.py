# SPDX-License-Identifier: GPL-2.0-or-later
"""Use live_camera's key path in QEMU. This is an interactive test, unlike s174_trace."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import time

from s174_trace import ROOT, boot_health, session_z50, snapshot, z50_input
import fat_list


def chart_source(out):
    from og_coverage import chart
    folder = out/'og-input'
    folder.mkdir()
    path = folder/'OG1.png'
    chart().save(path)
    return folder, dict(chart='OG1', seed=0, file=path.relative_to(out).as_posix(),
                        sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def inspect_frame(path, scope):
    from PIL import Image
    from og_coverage import measure
    result = dict(scope=scope, frame=path.name)
    try:
        with Image.open(path) as frame:
            result['geometry'] = measure(frame)
    except (ValueError, OSError) as exc:
        result['geometry_error'] = str(exc)
    return result


def decode_first(movie, ffmpeg):
    """Decode the first non-cover video frame with its stored raster dimensions."""
    if not ffmpeg:
        return dict(decode_error='No ffmpeg on PATH. Supply --ffmpeg or decode the saved movie separately.')
    frame = movie.with_suffix('.png')
    try:
        subprocess.run([str(ffmpeg), '-nostdin', '-v', 'error', '-n', '-protocol_whitelist', 'file',
                        '-f', 'mov', '-noautorotate', '-i', str(movie), '-map', '0:V:0',
                        '-frames:v', '1', '-an', '-sn', '-dn', str(frame)],
                       timeout=60, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as exc:
        return dict(decode_error=exc.stderr.decode('utf8', errors='replace')[-1000:] or str(exc))
    except (OSError, subprocess.TimeoutExpired) as exc:
        return dict(decode_error=str(exc))
    if not frame.is_file() or not frame.stat().st_size:
        return dict(decode_error='ffmpeg produced no video frame')
    return inspect_frame(frame, 'First decoded frame from virtual FAT. No verification of motion or physical sensor.')


def inspect_card(original, before, card, out, *, og_chart=False, ffmpeg=None):
    """Inspect only after QEMU closes its temporary writable image."""
    timestamps = {}
    # Older sessions can already have the directory reader loaded at boot.
    if og_chart and hasattr(fat_list, 'directory_time'):
        after = fat_list.entries(card, timestamps=timestamps)
    else:
        after = fat_list.entries(card)
    prior = {e['path']: e for e in before}
    paths = {e['path'] for e in after}
    result = dict(changed=[e for e in after if e not in before],
                  removed=[e for e in before if e['path'] not in paths])
    if not og_chart:
        return result
    movies = result['movies'] = []
    result['unchanged_movies'] = []
    for row in after:
        path = row['path']
        if row['directory'] or not path.upper().endswith(('.MOV', '.MP4')):
            continue
        old = prior.get(path)
        record = dict(path=path, size=row['size'], fat_times=timestamps.get(path))
        try:
            # A file can be overwritten without changing cluster or size.
            if old and not old['directory'] and old['size'] == row['size']:
                digest = hashlib.sha256(fat_list.read_file(original, path)).hexdigest()
                record['previous_sha256'] = digest
            data = fat_list.read_file(card, path)
            record['sha256'] = hashlib.sha256(data).hexdigest()
            if record['sha256'] == record.get('previous_sha256'):
                result['unchanged_movies'].append(path)
                continue
            if row not in result['changed']:
                result['changed'].append(row)
            if not data:
                raise ValueError('Empty movie entry')
            # Never use a guest file name as a host path.
            movie = out / f"fat-{len(movies)+1:03d}.{path[-3:].lower()}"
            with movie.open('xb') as output:
                output.write(data)
            del data
            record['file'] = movie.name
            record.update(decode_first(movie, ffmpeg))
        except (OSError, ValueError, StopIteration, struct.error) as exc:
            record['extraction_error'] = str(exc) or type(exc).__name__
        movies.append(record)
    return result


def card_available(state):
    return state.get('card_allowed') == 1 and state.get('card_state') == 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--wi', action='store_true')
    parser.add_argument('--wait-card', action='store_true',
                        help='Also require Live View and card_allowed=1, card_state=0 before sending keys')
    parser.add_argument('--ftz', action='store_true')
    parser.add_argument('--mcu', action='store_true', help='Send keys as family-2 SPI frames')
    parser.add_argument('--attach-ms', type=int, help='Virtual lens insertion time in EXMCU ms')
    parser.add_argument('--icount-shift', type=int, choices=range(7), default=6)
    parser.add_argument('--key-seconds', type=int, help='Wall seconds to run the guest after each press')
    parser.add_argument('--wait-ready', action='store_true',
                        help='Wait for camera reference readiness or the boot deadline before pressing keys')
    parser.add_argument('--og-chart', action='store_true',
                        help='Use static OG1 input and measure preview and newly written MOV/MP4 frames separately')
    parser.add_argument('--ffmpeg', type=Path, help='Optional decoder executable for --og-chart')
    parser.add_argument('--device', action='append', default=[], metavar='Z50_NAME=VALUE',
                        help='Override a virtual device option, e.g. Z50_MVD_MODEL=1')
    parser.add_argument('--keys', nargs='+', choices=z50_input.KEYS, default=['menu', 'down', 'menu', 'rec', 'rec'])
    args = parser.parse_args()
    if args.wait_card:
        args.wait_ready = True
    if args.key_seconds is not None and args.key_seconds <= 0:
        parser.error('--key-seconds must be positive')
    for option in args.device:
        key, sep, value = option.partition('=')
        if not sep or not key.startswith('Z50_') or len(key) <= 4:
            parser.error('expected --device Z50_NAME=VALUE')
    if not args.image.is_file() or args.image.suffix.lower() != '.img' or args.image.stat().st_size != 2**32:
        parser.error('expected a regular 4 GiB .img')
    fw = ROOT / 'mv10/apps/out/usbw' / ('EG1630WI.BIN' if args.wi else 'EG1630WO.BIN')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    env = z50_input.shooting_env(full_battery=True, tft_normal=True, mode_dial='M', selector='movie')
    env.update(boot_health.calibration_nor()[0])
    env.update(z50_input.lv_diagnostic_env())
    z50_input.attach_virtual_lens(env, attach_ms=args.attach_ms)
    env['Z50_PPC_FRAME_EDGE'] = '1'
    if args.ftz:
        env['Z50_LENS_PROFILE'] = 'ftz'
    env.update(option.split('=', 1) for option in args.device)
    report = dict(events=[], ui_keys='live_key', firmware=fw.name, ftz=args.ftz)
    report['key_seconds'] = args.key_seconds or (12 if args.mcu else 6)
    report['icount_shift'] = args.icount_shift
    report['wait_card'] = args.wait_card
    source = 'synthetic'
    if args.og_chart:
        source, report['input'] = chart_source(out)
    before = fat_list.entries(args.image)
    with tempfile.TemporaryDirectory(prefix='s178-ui-') as temp:
        work = Path(temp)
        card = work / 'ui.img'
        if args.mcu:
            env['Z50_EXMCU_KEY_FILE'] = str(work/'key-pairs.bin')
            report['ui_keys'] = 'EXMCU'
            if set(args.keys) - z50_input.MCU_KEYS.keys():
                parser.error('Unsupported EXMCU key')
        shutil.copyfile(args.image, card)
        s = session_z50.Session('s178-ui', firmware=fw, sd_image=card, sd_writable=True,
                                frame_video=source, h264_model=True, lcd_live_bridge=env.get('Z50_JDSDISP_MODEL') != '1',
                                copy_fill_model=True, device_env=env, output=work, icount_shift=args.icount_shift)
        report['provenance'] = s.provenance
        start = time.monotonic()

        def sample(name, result=None):
            item = dict(t=round(time.monotonic()-start, 3), name=name,
                        power=z50_input.power_state(s)[0], key_result=result, **snapshot(s.remote))
            if (s.graphics/'gui-latest.ppm').exists():
                shutil.copyfile(s.frame(name), out/(name+'.png'))
                item['lcd'] = z50_input.lcd(s)
                if args.og_chart:
                    item['preview'] = inspect_frame(out/(name+'.png'), 'Host preview only. No movie evidence.')
            report['events'].append(item)
            (out/'ui.json').write_text(json.dumps(report, indent=2))
            print(name, item['power'], item['svc15'][:8], item['ready'], item['lock'], result, flush=True)
            return item

        try:
            started = False
            deadline = 100 if args.wait_ready else 29
            for i in range(deadline):
                s.run_for(3)
                if z50_input.power_state(s)[0] == 4 and (s.graphics/'gui-latest.ppm').exists():
                    state = snapshot(s.remote)
                    started = state['svc15'][2:4] == '09'
                    if args.wait_ready:
                        started = (started and state['ready'] == 3 and state['cap_sm'] == 2 and
                                   not (state['lock'] or state['error_mask'] or state['queue']))
                    if args.wait_card:
                        started = started and card_available(state)
                    if started:
                        break
            report['boot_criterion_met'] = bool(started)
            if sample('00-boot')['power'] == 4 and (started or not args.wait_ready):
                for i, key in enumerate(args.keys, 1):
                    result = z50_input.queue_mcu_key(env, key) if args.mcu else z50_input.live_key(s, key)
                    s.run_for(report['key_seconds'])
                    sample(f'{i:02d}-{key}', result)
        finally:
            s.close()
            log = (work/'devices.log').read_text(errors='replace')
            (out/'device-events.log').write_text('\n'.join(line for line in log.splitlines() if
                line.startswith(('Z50_IIP_', 'Z50_PPC_FRAME_START', 'Z50_EXMCU_KEY ', 'Z50_H264_ENCODE ',
                                 'Z50_FRAME_DMA ', 'Z50_FRAME_BLOCKED '))) + '\n', encoding='utf8')
            report['mcu_edges'] = log.count('Z50_EXMCU_KEY ')
            report['frame_dma'] = log.count('Z50_FRAME_DMA ')
            report['h264_calls'] = log.count('Z50_H264_ENCODE ')
            report['mvd_stage_log_entries'] = log.count('Z50_MVD_STAGE ')
            report['lens_rejects'] = log.count('Z50_LENS_REJECT ')
            try:
                report.update(inspect_card(args.image, before, card, out, og_chart=args.og_chart,
                                           ffmpeg=args.ffmpeg or shutil.which('ffmpeg')))
            except (ValueError, OSError, struct.error) as exc:
                report['fat_error'] = str(exc)
            (out/'ui.json').write_text(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
