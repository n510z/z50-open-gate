# SPDX-License-Identifier: GPL-2.0-or-later
"""WI preview counters, split by capture restart. A pending count alone cannot prove progress."""
import argparse
import json
from pathlib import Path

from s180_buffers import sequence, span, live
from s182_jobs import summarize

EVIDENCE = Path(__file__).resolve().parents[2]/'emulator/hardware-evidence/camera'
KEYS = ('mode', 'output_live', 'wait_mask')
PROPERTIES = ('151f', '1521', '1573', '151c', '158e', '1525')


def movie_transitions(events):
    """Observed changes after each virtual REC request. Missing states are unknown."""
    presses = []
    current = previous = None
    for e in events:
        key = e.get('key_request', {}).get('key')
        if key:
            current = None
            if key == 'rec':
                current = dict(t=e['t'], sequence=sequence(e), changes=[], commands=[])
                presses.append(current)
                previous = None
        if current is None:
            continue
        if e['name'] == '0x1013bfde':
            regs = e['regs']
            current['commands'].append(dict(t=e['t'], command=int(regs['r0'], 16),
                                            byte8=int(regs['r2'], 16)))
        state = (e['mode'], e['output_live'], e['prep'], e.get('movie_buffer'))
        if state != previous:
            current['changes'].append(dict(t=e['t'], pc=e['pc'], mode=e['mode'],
                                           output=e['output_live'], prep=e['prep'],
                                           buffer=hex(state[3]) if state[3] is not None else None))
        previous = state
    return presses


def analyze(trace, camera):
    ref = camera['samples']
    profile = tuple(ref[0][key] for key in KEYS)
    props = [ref[0]['property_' + code] for code in PROPERTIES]
    if not all(live(e) and tuple(e[k] for k in KEYS) == profile and
               [e['property_' + code] for code in PROPERTIES] == props for e in ref):
        raise ValueError('Mixed camera profiles')
    target = span(ref)
    events = trace['events']
    runs = []
    rows = []

    def finish():
        if not rows:
            return
        block = span(rows)
        balances = [[e[k] for e in rows] for k in ('input_balance', 'output_balance')]
        matching = [e['movie_properties'] == props for e in rows if 'movie_properties' in e]
        block.update(start_s=rows[0]['t'], end_s=rows[-1]['t'],
                     max_input=max(balances[0]), max_output=max(balances[1]),
                     zero_balances=sum(not (i or o) for i, o in zip(*balances)),
                     cache_matches=all(matching) if matching else None,
                     sampled_depth_in_camera_range=(block['min_pending'] >= target['min_pending']
                                                and block['max_pending'] <= target['max_pending']))
        runs.append(block)
        rows.clear()

    for e in events:
        if (not live(e) or tuple(e[k] for k in KEYS) != profile or e['prep'] or
                e['card_allowed'] != 1 or e['card_state']):
            finish()
            continue
        if rows and (sequence(e) - sequence(rows[-1])) % 2**32 >= 2**31:
            finish()
        rows.append(e)
    finish()
    def status(e):
        return dict(t=e['t'], sequence=sequence(e), pending=e['stop_count'],
                    service=e['svc15'][2:4], lock=e['lock'], queue=e['queue'],
                    balances=[e['input_balance'], e['output_balance']])
    samples = [status(e) for e in events if e['name'] == 'sample']
    job = summarize(trace)
    seen = sorted({tuple(e['movie_properties']) for e in events if 'movie_properties' in e
                   and tuple(e[k] for k in KEYS) == profile})
    return dict(camera=target, camera_properties=props, observed_properties=seen, runs=runs,
                movie_transitions=movie_transitions(events),
                gui_pool=[dict(t=e['t'], pc=e['pc'], pool=e['gui_pool'], r0=e['regs']['r0'])
                          for e in events if 'gui_pool' in e],
                waits=job['waits'], high_bit=job['high_bit'], samples=samples,
                end=status(events[-1]) if events else None,
                limits='Sampled WI preview only. Runs require a matching mode, output, wait mask, '
                       'live service, no lock, no preparation and writable card. Waits are capped '
                       'and may include earlier startup phases. No pixel or recording validation.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('trace', type=Path)
    p.add_argument('--camera', type=Path, default=EVIDENCE/'s184-fhd.json')
    args = p.parse_args()
    print(json.dumps(analyze(json.loads(args.trace.read_text(encoding='utf8')),
                             json.loads(args.camera.read_text(encoding='utf8'))), indent=2))

