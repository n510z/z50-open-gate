# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare WI FEE2 replies with matching RSP reads and physical Z50 observations."""
import argparse
import json
import struct
from pathlib import Path

from s181_ptp import ROOT, BLOCKS, FIELDS, verify


def compare(probe, camera):
    if (camera['model'].strip(), camera['version'], camera.get('protocol', camera.get('monitor'))) != ('Z 50', 'V2.60', 'S70R'):
        raise ValueError('Camera reference must be Z 50 V2.60 S70R')
    blocks = {}
    for request in probe['requests']:
        base = int(request['address'], 16)
        if base not in BLOCKS or base in blocks:
            raise ValueError('Unexpected or duplicate address')
        if len(request['responses']) != 1 or not request['matches']:
            continue
        response = request['responses'][0]
        if verify(response['params'], bytes.fromhex(response['rsp'])):
            blocks[base] = struct.pack('<4I', *(int(w, 16) for w in response['params'][1:]))
    rows = {}
    for name, (addr, size) in FIELDS.items():
        if int(camera['addresses'][name], 16) != addr:
            raise ValueError('Unexpected reference address for ' + name)
        observed = sorted({row[name] for row in camera['samples']})
        data = blocks.get(addr & ~15)
        value = int.from_bytes(data[addr % 16:addr % 16 + size], 'little') if data else None
        rows[name] = dict(camera=observed, qemu_before_call=probe.get('pre_call', {}).get(name),
                          qemu_fee2=value)
    return dict(status=probe['status'], matched_blocks=len(blocks), total_blocks=len(BLOCKS),
                verified=probe['passed'] and len(blocks) == len(BLOCKS),
                scope='Each FEE2 block is compared at its own SEND_RESP halt. Both PTP series are sequential. '
                      'Changing counters need not equal camera values. No physical USB transport in QEMU.',
                fields=rows)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('probe', type=Path)
    p.add_argument('--camera', type=Path, default=ROOT/'emulator/hardware-evidence/camera/s181-with-card.json')
    args = p.parse_args()
    print(json.dumps(compare(json.loads(args.probe.read_text(encoding='utf8')),
                             json.loads(args.camera.read_text(encoding='utf8'))), indent=2))
