# SPDX-License-Identifier: GPL-2.0-or-later
"""C2.60 REC path. Distinguish EXMCU key delivery from an encoded recording."""
import argparse
import json
from pathlib import Path

from s179_check import check
from s182_jobs import summarize

ROOT = Path(__file__).resolve().parents[2]
CAMERA = ROOT / 'emulator/hardware-evidence/camera/s183-rec.json'
POINTS = {'0x102ffc28', '0x102ffc3c', '0x102ffcb8', '0x10337d96', '0x10337da0',
          '0x10337940', '0x10337db4', '0x10336d48', '0x10336d80', '0x10336d84', '0x102ffcc6'}


def analyze(report, log, reference):
    events = report['events']
    requests = []
    for e in events:
        key = e.get('key_request', {}).get('key')
        if key:
            requests.append(dict(t=e['t'], key=key, queue=e['queue'], ready=e['ready'],
                                 lock=e['lock'], card_allowed=e['card_allowed'],
                                 card_state=e['card_state'], decisions=[]))
        if requests and e['name'] in POINTS:
            row = dict(t=e['t'], pc=e['name'], r0=e['regs']['r0'], r4=e['regs']['r4'])
            if 'rec_path' in e:
                row['rec_path'] = e['rec_path']
                row['differences'] = {field: dict(qemu=value, camera=sorted(observed))
                                      for field, value in e['rec_path'].items()
                                      if value not in (observed := {s[field] for s in reference['samples']})}
            requests[-1]['decisions'].append(row)
    fat = report.get('fat')
    return dict(requests=requests, queue_limit=report.get('ready_queue_limit', 0),
                rec_presses=sum(e['name'] == '0x102ffc28' and int(e['regs']['r4'], 16) == 0x1e for e in events),
                prep=sorted({e['prep'] for e in events}),
                encoder=sum(line.startswith('Z50_H264_ENCODE ') for line in log.splitlines()),
                dma=sum(line.startswith('Z50_FRAME_DMA ') for line in log.splitlines()),
                fat=fat, fat_error=report.get('fat_error'), jobs=summarize(report), live=check(report),
                scope='Decisions grouped by request time. Missing breakpoints or FAT evidence are inconclusive.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    args = parser.parse_args()
    result = analyze(json.loads((args.run / 'trace.json').read_text(encoding='utf8')),
                     (args.run / 'devices.log').read_text(encoding='utf8', errors='replace'),
                     json.loads(CAMERA.read_text(encoding='utf8')))
    print(json.dumps(result, indent=2))
