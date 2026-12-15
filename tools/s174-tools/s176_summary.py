# SPDX-License-Identifier: GPL-2.0-or-later
"""Summarize a completed S174 trace with virtual lens. No firmware needed."""
import argparse
from collections import Counter
from itertools import groupby
import json
from pathlib import Path
import re


def summarize(folder):
    trace = json.loads((folder / 'trace.json').read_text(encoding='utf-8'))
    events = trace['events']
    provenance = trace['provenance']
    counts = Counter(e['name'] for e in events)
    packets, rejects = Counter(), Counter()
    samples = 0
    errors = Counter()
    first = {}
    with (folder / 'devices.log').open(encoding='utf-8', errors='replace') as log:
        for line in log:
            if line.startswith(('Z50_LENS_PACKET ', 'Z50_LENS_REJECT ')):
                cmd = re.search(r'cmd=(\w+:\w+)', line)[1]
                if line.startswith('Z50_LENS_PACKET '):
                    packets[cmd] += 1
                    first.setdefault(cmd, line.strip())
                else:
                    rejects[cmd] += 1
            elif line.startswith('Z50_LENS_HISTORY '):
                samples = max(samples, int(re.search(r'frame=(\d+)', line)[1]))
            for tag in ('Z50_LENS_DMA_REJECT', 'Z50_EXMCU_LENS_UNMODELED',
                        'Z50_TRACE_UNMODELED', 'Z50_EXMCU_TEST_REJECT'):
                if tag in line:
                    errors[tag] += 1
    def checks(name, reg):
        values = [int(e['regs'][reg], 16) for e in events if e['name'] == name]
        return dict(valid=values.count(1), observed=len(values))
    fields = ('t', 'lens_service', 'lens_mount', 'ready', 'queue', 'lock', 'mode',
              'cap_sm', 'setting', 'lvsvc')
    return dict(run=folder.name, wall_seconds=trace['wall_seconds'],
                sha256={k: provenance[k]['sha256'] for k in ('qemu', 'firmware')},
                manifest={k: provenance[k + '_matches_build_manifest'] for k in ('binary','source')},
                packets=sum(packets.values()), commands=packets, rejected=rejects,
                errors=errors, history_last_logged=samples, first_packet=first,
                spi3_check=checks('lens_validate', 'r0'),
                spi2_check=checks('0x1008e7d6', 'r2'),
                svc15_states=[k for k,_ in groupby(int(e['svc15'][2:4], 16) for e in events)],
                ready_hits=[counts['ready_a'],counts['ready_b']],
                last={k:events[-1].get(k) for k in fields}, hits=counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = json.dumps(summarize(args.folder), indent=2)
    if args.output:
        args.output.write_text(report + '\n', encoding='utf-8')
    else:
        print(report)
