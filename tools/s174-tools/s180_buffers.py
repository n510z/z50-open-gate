# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare the reference Live View counter span with a single continuous C2.60 run."""
import argparse
import json
from pathlib import Path
from itertools import groupby

ROOT = Path(__file__).resolve().parents[2]
CAMERA = ROOT/'emulator/hardware-evidence/camera/s181-with-card.json'


def live(e):
    svc = e['svc15']
    if isinstance(svc, str):
        svc = int(svc[2:4], 16)
    return (svc == 9 and e['cap_sm'] == 2 and e['ready'] == 3 and
            e['lock'] == 0 and e['error_mask'] == 0)


def sequence(e):
    if 'frame_control' in e:
        return int.from_bytes(bytes.fromhex(e['frame_control'])[0x50:0x54], 'little')
    return e['frame_sequence']


def span(rows):
    seq = [sequence(x) for x in rows]
    steps = [(b-a) % 2**32 for a,b in zip(seq, seq[1:])]
    if any(n >= 2**31 for n in steps):
        raise ValueError('Frame numbering went backwards or restarted')
    n = [e['stop_count'] for e in rows]
    return dict(samples=len(rows), advance=sum(steps), first=seq[0], last=seq[-1],
                min_pending=min(n), max_pending=max(n), growth=n[-1]-n[0],
                max_queue=max(e['queue'] for e in rows), modes=sorted({e['mode'] for e in rows}))


def output_events(events):
    # C2.60 100b226a compares R1 (pending events) and R0 (events per job).
    # 100b227a skips a job. The first job has a separate path at 100b2274.
    comparisons = [e['regs'] for e in events if e.get('name') == '0x100b226a']
    def count(addr):
        return sum(e.get('name') == addr for e in events)
    def balance(key):
        observed = [e[key] for e in events if key in e]
        return max(observed) if observed else None
    pending = False
    skips = waits = 0
    for e in events:
        if e.get('name') == '0x100b226a':
            pending = True
        elif pending and e.get('name') in ('0x100b227a', '0x100b2290'):
            skips += e['name'] == '0x100b227a'
            waits += e['name'] == '0x100b2290'
            pending = False
    return dict(comparisons=len(comparisons), matched_skips=skips, matched_waits=waits,
                excess=sum(int(r['r1'],16) > int(r['r0'],16) for r in comparisons),
                skip_hits=count('0x100b227a'), wait_hits=count('0x100b2290'),
                output_callback_hits=count('0x1020a444'),
                max_input_balance=balance('input_balance'), max_output_balance=balance('output_balance'),
                scope='Breakpoint counts are capped. Zero hits can also mean a probe was not armed.')


def compare(report, reference):
    samples = reference['samples']
    if not samples or not all(map(live, samples)):
        raise ValueError('Expected uninterrupted camera Live View')
    target = span(samples)
    if target['advance'] < 30:
        raise ValueError('Insufficient camera frames')
    runs = []
    for active, group in groupby(report['events'], key=live):
        if not active:
            continue
        rows = list(group)
        r = span(rows)
        r.update(start=rows[0]['t'], end=rows[-1]['t'])
        r['within_reference_span'] = (r['advance'] >= 30 and r['samples'] >= 3 and
                                      r['min_pending'] >= target['min_pending'] and
                                      r['max_pending'] <= target['max_pending'] and
                                      r['max_queue'] == 0)
        runs.append(r)
    return dict(camera=target, runs=runs, output_events=output_events(report['events']), scope='Sampled C2.60 counters only. Different modes can have different buffer depths.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('trace', type=Path)
    p.add_argument('--camera', type=Path, default=CAMERA)
    a = p.parse_args()
    print(json.dumps(compare(json.loads(a.trace.read_text(encoding='utf8')),
                             json.loads(a.camera.read_text(encoding='utf8'))), indent=2))
