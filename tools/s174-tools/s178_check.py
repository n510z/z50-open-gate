# SPDX-License-Identifier: GPL-2.0-or-later
"""Check SDES sequence timing on a captured C2.60 trace, without QEMU."""
import argparse
import json
from pathlib import Path


def check(report):
    events = report['events']

    def hits(name):
        return [e for e in events if e['name'] == name]

    def results(name):
        return [int(e['regs']['r0'], 16) for e in hits(name)]

    sequence = [e for e in hits('cb92') if int(e['regs']['r0'], 16) == 0x41091004
                and int(e['regs']['r1'], 16) & 2]
    wait = hits('0x1010d63c')
    stop = hits('request_stop')
    masks = sorted({e['error_mask'] for e in events if e.get('error_mask')})
    ready = [e['t'] for e in events if e['ready'] == 3 and e['cap_sm'] == 2
             and e['svc15'][2:4] == '09' and e['queue'] == 0 and e['lock'] == 0]
    measured = all('error_mask' in e for e in events) and bool(events)
    ok = bool(sequence and wait and stop and measured
              and sequence[0]['t'] <= wait[0]['t'] <= stop[0]['t']
              and all(results('0x1010d63c'))
              and results('0x100be838') and not any(results('0x100be838'))
              and not any(mask & 0x02000000 for mask in masks))
    return dict(first_end=sequence[0]['t'] if sequence else None,
                first_stop=stop[0]['t'] if stop else None,
                wait_return=results('0x1010d63c'), driver_return=results('0x100be838'),
                masks=[hex(m) for m in masks] if measured else None,
                err_reads=len(hits('err_read')) if report.get('watch_err') else None,
                sequence_pass=ok, first_reference_state=ready[0] if ready else None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path, help='trace.json from s174_trace.py')
    args = parser.parse_args()
    result = check(json.loads(args.trace.read_text(encoding='utf-8')))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['sequence_pass'] else 1)
