# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare archived Z 50 movie profiles. Offline analysis only, no camera commands."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
USB = ROOT / 'emulator/reports/usb-captures'
REC = ROOT / 'emulator/hardware-evidence/camera/s177-usb/rec-061525'
RUNS = ('s112-lv-4kprev', 's112-lv-1080prev', 's112-lv-4k30rec', 's112-p1-1080p30',
        's112-p1-4k30', 's112-p1-4k30b', 's112-p1-4k30w')
PROFILES = {0: '4K30', 7: '1080p30'}


def load(path):
    return json.loads(path.read_text(encoding='utf8'))


def checked(path, block, address):
    raw = path.read_bytes()
    if int(block['address'], 16) != address or block['length'] != len(raw):
        raise ValueError(f'Wrong block address or length for {path}')
    if hashlib.sha256(raw).hexdigest() != block['sha256']:
        raise ValueError(f'SHA-256 mismatch for {path}')
    return raw


def decode(stage, state, tg):
    if len(state) < 18 or (tg is not None and len(tg) < 16):
        raise ValueError(f'Truncated snapshot at {stage}')
    return dict(stage=stage, svc15=state[1], mode=state[3], adjacent=state[4], prep=state[17],
                tg_2006123c=int.from_bytes(tg[12:16], 'little') if tg is not None else None)


def archive(folder):
    report = load(folder / 'report.json')
    steps = {s['step']: s['value'] for s in report['steps']}
    camera = report['camera']
    if (camera['model'].strip(), camera['version'], steps['identify']['build']) != ('Z 50', 'V2.60', 'S70R'):
        raise ValueError(f'Unexpected camera in {folder}')
    size = steps['D0A0']
    if steps['set_D0A0'] != [size, '0x2001']:
        raise ValueError(f'Movie profile change failed or did not match readback in {folder}')
    rows = []
    for snap in report['snapshots']:
        blocks, stage = snap['blocks'], snap['stage']
        if 'driver_state' not in blocks:
            continue
        state = checked(folder / f'{stage}-driver_state.bin', blocks['driver_state'], 0xc18c05f8)
        tg = checked(folder / f'{stage}-tg.bin', blocks['tg'], 0x20061230)
        row = decode(stage, state, tg)
        if int(blocks['tg']['words']['0x2006123c'], 16) != row['tg_2006123c']:
            raise ValueError(f'TG readback mismatch in {folder} at {stage}')
        rows.append(row)
    return dict(source=folder.relative_to(ROOT).as_posix(), prior_d0a0=steps['props_before']['0xd0a0'],
                d0a0=size, verified_sha256_blocks=2*len(rows), samples=rows)


def fee2(audit):
    """The S177 monitor returned 4 words in each response, without a data phase or block digest."""
    for event in audit:
        if event['operation'] == '0x94fd' and event['params'][:1] == [0xfee2]:
            words = event['response_params']
            if event['response'] != 0x2001 or len(words) != 5 or words[0] != 0x2001:
                raise ValueError('Failed S177 monitor response')
            yield event['params'][1], b''.join(x.to_bytes(4, 'little') for x in words[1:])


def recording(folder):
    steps = {s['tag']: s['value'] for s in load(folder / 'steps.json')}
    reads = list(fee2(load(folder / 'audit.json')))
    states = []
    for i, (address, _) in enumerate(reads):
        if address == 0xc18c05f0:
            block = reads[i:i+4]
            if len(block) != 4 or [a for a, _ in block[:3]] != [0xc18c05f0, 0xc18c0600, 0xc18c0610]:
                raise ValueError('Incomplete S177 driver response')
            # Only the full snapshots also read the ready word at 0xc18c0658.
            if block[3][0] == 0xc18c0650:
                states.append(b''.join(b for _, b in block[:3])[8:])
    tg_reads = iter([b for a, b in reads if a == 0x20061230])
    stages = ('before', 'remote', 'starting', 'record', 'running', 'last', 'stopped', 'final')
    size = steps['before'][3]['0xd0a0']
    samples = []
    for stage, audit_state in zip(stages, states, strict=True):
        snap = load(folder / f'{stage}.json')
        state = bytes.fromhex(snap['ram']['0xc18c05f8'])
        props = snap['props']
        if (state != audit_state[:len(state)] or state[:8].hex() != steps[stage][0]
                or props != steps[stage][3] or props['0xd0a0'] != size):
            raise ValueError(f'S177 snapshot and journal disagree at {stage}')
        tg = None
        if '0x20061230' in snap.get('words', {}):
            tg = bytes.fromhex(snap['words']['0x20061230'])
            if tg != next(tg_reads, None):
                raise ValueError(f'S177 TG audit mismatch at {stage}')
        samples.append(dict(**decode(stage, state, tg), d1f0=props['0xd1f0'], d1a2=props['0xd1a2']))
    if next(tg_reads, None) is not None:
        raise ValueError('Unmatched S177 TG response')
    track = next(t for t in load(folder / 'object.json')['tracks'] if t['type'] == 'vide')
    return dict(source=folder.relative_to(ROOT).as_posix(), d0a0=size, verified_fee2_states=len(states),
                dimensions=track['dimensions'], samples=samples)


def analyze():
    runs = [archive(USB / name) for name in RUNS] + [recording(REC)]
    profiles = []
    for size in sorted({run['d0a0'] for run in runs}):
        samples = [s for run in runs if run['d0a0'] == size for s in run['samples']]
        def codes(prep):
            return sorted({s['mode'] for s in samples if s['prep'] == prep})
        profiles.append(dict(d0a0=size, label=PROFILES[size], samples=len(samples),
                             prep0_modes=codes(0), prep3_modes=codes(3)))
    return dict(scope='Archived camera observations only. No D0A0=5 (1080p60) sample in this set. '
                      'TG values vary across sessions. Prep and mode alone do not verify a saved movie.',
                addresses=dict(mode='0xc18c05fb', adjacent='0xc18c05fc', prep='0xc18c0609'),
                profiles=profiles, runs=runs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    output = json.dumps(analyze(), indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output+'\n', encoding='utf8', newline='\n')
    else:
        print(output)
