# SPDX-License-Identifier: GPL-2.0-or-later
"""Summarize sampled C2.60 task waits, IIP frames and the first output decision."""
import argparse
import json
from pathlib import Path

# Return sites of 10173246. Zero includes any RTOS error, not just expiration.
WAITS = {
    '0x100ad52e': 'start_4',
    '0x100ad5c0': 'start_2',
    '0x100ad5ea': 'start_final',
    '0x100af5e8': '04190008',
    '0x100af4f0': '04190006',
    '0x100aee10': '04190009',
    '0x100aeaac': 'stats',
    '0x100b0384': '041a0080_ack',
    '0x100b0770': 'iip_aux',
    '0x100b1046': 'mipu_frame',
    '0x100b13be': 'iip_main',
    '0x100b1fcc': 'input',
    '0x100b2290': 'output',
}


def summarize(report):
    events = report['events']
    waits = {}
    first = {}
    for e in events:
        pc = e['name']
        if pc in WAITS:
            result = int(e['regs']['r0'], 16)
            if result not in (0, 1):
                raise ValueError(f'Invalid wait result at {pc}')
            row = waits.setdefault(WAITS[pc], dict(ok=0, failed=0, first_s=e['t']))
            row['ok' if result else 'failed'] += 1
        if pc in ('0x10209b46', '0x100ad52e', '0x100ad5c0', '0x100ad5ea',
                  '0x10209b4a', '0x102098b8', '0x100b1fa8', '0x100b226a',
                  '0x1020a3bc', '0x1020a432', 'ready_b') and pc not in first:
            first[pc] = {k: e[k] for k in ('t', 'iip_frame', 'ring_masks', 'input_balance',
                        'output_balance', 'stop_count', 'job_seq', 'job_flag') if k in e}
    # Firmware uses a 32-bit subtract at 100b22c0 even if the balance
    # has fallen below the per-job quantity. Retain raw values in "last".
    wraps = {}
    for field in ('input_balance', 'output_balance'):
        high = [e for e in events if e.get(field, 0) >= 0x80000000]
        if high:
            wraps[field] = dict(first_s=high[0]['t'], first_raw=hex(high[0][field]),
                                signed_min=min(e[field] - 2**32 for e in high))
    last = events[-1] if events else {}
    armed = {addr for e in events for addr in e.get('armed', [])}
    return dict(waits=waits, first=first, high_bit=wraps,
                unarmed=[hex(a) for a in report.get('late_points', []) if a not in armed],
                last={key: last.get(key) for key in ('t', 'ready', 'cap_sm', 'lock', 'queue',
                    'card_allowed', 'card_state', 'input_balance', 'output_balance', 'stop_count')},
                scope='Capped observations. Missing sites are inconclusive. Times are host seconds.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(json.loads(args.trace.read_text(encoding='utf8'))), indent=2))
