# SPDX-License-Identifier: GPL-3.0-or-later
"""Decode A:\\USBTRC2.BIN (USBTRACE2 ring, usbtrace2.c) -> <file>.json and <file>.txt.

Sampled hook points, not a bus trace: each record = one call of a hooked stock function with its
arguments, the clock/reset/power words at that moment and (DWC3 init hooks only) the DWC3 registers.
Usage: python read_usbtrace.py E:\\USBTRC2.BIN
"""
import json
import struct
import sys
from pathlib import Path

MAGIC, HDR_WORDS, REC_WORDS, RING_BYTES, VERSION, SIGS = 0x32525455, 64, 48, 0x5000, 3, 96
REC_BASE = HDR_WORDS * 4 + SIGS * 12
# clock/reset requests: word = (r1 >> 16) & 15 -> SET alias 0x04281138 + 4*word (request 3) / CLR alias +0x200
# (request 2); bit = r1 & 0x1f; r1 >> 28 = reference-count flags (0x101d91f6). Table 0xc1806d14 in EG1630WI.
CLK_WORD = {i: 0x04281038 + 4 * i for i in range(6)}
NAMES = {1: 'boot clocks 0x10053884', 2: 'clk/rst CLEAR 0x101d9250', 3: 'clk/rst SET 0x101d9288',
         4: 'domain ON 0x101d9444', 5: 'domain OFF 0x101d94f8', 6: 'USB core init 0x10369890',
         7: 'DWC3 reset 0x103697ca', 8: 'before GEVNTADR write 0x103698b4', 9: 'before DEVTEN 0x10369966'}
SYS = (0x04281020, 0x04281028, 0x04281030, 0x04281034, 0x04281038, 0x0428103c, 0x04281040, 0x04281044,
       0x04281048, 0x0428104c, 0x04281058, 0x0428105c,
       0x04280024, 0x04280034, 0x0428007c, 0x04280080, 0x04280084, 0x04280088,
       0x0426a000, 0x0428700c, 0x04287010, 0x04287014, 0x04287018,
       0x04281000, 0x04281004, 0x04281008, 0x0428100c)
DWC = {0x2aa0c100: 'GSBUSCFG0', 0x2aa0c110: 'GCTL', 0x2aa0c16c: 'GDBGBMU', 0x2aa0c200: 'GUSB2PHYCFG',
       0x2aa0c2c0: 'GUSB3PIPECTL', 0x2aa0c400: 'GEVNTADRLO', 0x2aa0c404: 'GEVNTADRHI', 0x2aa0c408: 'GEVNTSIZ',
       0x2aa0c40c: 'GEVNTCOUNT', 0x2aa0c700: 'DCFG', 0x2aa0c704: 'DCTL', 0x2aa0c70c: 'DSTS'}
assert len(SYS) + len(DWC) + 9 == REC_WORDS


def decode(data):
    if len(data) != RING_BYTES:
        raise ValueError(f'expected {RING_BYTES} bytes, got {len(data)}')
    h = struct.unpack_from(f'<{HDR_WORDS}I', data)
    if h[0] != MAGIC or h[3] != REC_WORDS or h[11] != VERSION:
        raise ValueError('not a USBTRACE2 journal (magic/layout)')
    capacity = h[2]
    header = dict(stored=h[1], capacity=capacity, first=h[4], cursor=h[5], frozen=h[6], stop_at=h[7],
                  repeats_skipped=h[8], calls_after_stop=h[9], boots=h[10], signature_table_full=h[12],
                  calls={NAMES.get(i, i): h[16 + i] for i in range(1, 10)})
    records, bad = [], []
    for slot in range(capacity):
        w = struct.unpack_from(f'<{REC_WORDS}I', data, REC_BASE + slot * REC_WORDS * 4)
        if not w[0]:
            continue
        x = 0
        for v in w[1:REC_WORDS - 1]:
            x ^= v
        if x != w[-1] or w[0] > h[1] or not 1 <= w[1] <= 9:
            bad.append(slot)
            continue
        dwc = w[8 + len(SYS):8 + len(SYS) + len(DWC)]
        records.append(dict(seq=w[0], slot=slot, id=w[1], name=NAMES[w[1]], r0=w[2], r1=w[3], r2=w[4], r3=w[5],
                            lr=w[6], sp=w[7], sys=dict(zip(SYS, w[8:8 + len(SYS)])),
                            dwc=dict(zip(DWC, dwc)) if 6 <= w[1] <= 9 else None))
    records.sort(key=lambda r: r['seq'])
    sigs = [struct.unpack_from('<3I', data, HDR_WORDS * 4 + 12 * i) for i in range(SIGS)]
    sigs = sorted((dict(id=(s[0] >> 28) ^ 1, lr=(s[0] & 0x0fffffff) | 0x10000000, r1=s[1], calls=s[2])
                   for s in sigs if s[2]), key=lambda s: -s['calls'])
    return dict(header=header, records=records, invalid_slots=bad, signatures=sigs)


def text(result):
    h = result['header']
    out = [f"USBTRACE2: stored {h['stored']} (capacity {h['capacity']}, first {h['first']} kept, rest circular), "
           f"repeats skipped {h['repeats_skipped']}, after stop {h['calls_after_stop']}, stop at {h['stop_at']}, "
           f"boots {h['boots']}, invalid slots {result['invalid_slots']}",
           'calls per hook: ' + ', '.join(f'{k}={v}' for k, v in h['calls'].items()),
           'most frequent clock/domain calls (hook/lr/r1=calls): ' + ', '.join(
               f"{s['id']}/{s['lr']:#x}/{s['r1']:#x}={s['calls']}" for s in result['signatures'][:12])]
    if result['records'] and result['records'][0]['seq'] > 1:
        out.append(f"NOTE: first record seq {result['records'][0]['seq']} (older ones overwritten)")
    last, prev = {}, 0
    for r in result['records']:
        if prev and r['seq'] != prev + 1:
            out.append(f'  ... {r["seq"] - prev - 1} records overwritten ...')
        prev = r['seq']
        arg = f"r0={r['r0']:#x} r1={r['r1']:#x}"
        if r['id'] in (2, 3):
            word = (r['r1'] >> 16) & 15
            reg = CLK_WORD.get(word)
            arg += (f"  ({'SET' if r['id'] == 3 else 'CLR'} {reg:#010x} bit {r['r1'] & 31}" if reg else f"  (word {word}")
            arg += f" flags {r['r1'] >> 28})" if r['r1'] >> 28 else ')'
        out.append(f"#{r['seq']:<4} {r['name']:<32} {arg}  lr={r['lr']:#x}")
        changes = [f'{a:#010x}={v:#010x}' for a, v in r['sys'].items() if last.get(a) != v]
        if changes:
            out.append('      sys ' + ' '.join(changes))
        last = r['sys']
        if r['dwc']:
            out.append('      dwc ' + ' '.join(f'{DWC[a]}={v:#x}' for a, v in r['dwc'].items()))
    return '\n'.join(out) + '\n'


def main(path):
    p = Path(path)
    result = decode(p.read_bytes())
    js = dict(result, signatures=[{k: hex(v) if k in ('lr', 'r1') else v for k, v in s.items()} for s in result['signatures']],
              records=[dict(r, sys={hex(a): hex(v) for a, v in r['sys'].items()},
                                    dwc=None if r['dwc'] is None else {DWC[a]: hex(v) for a, v in r['dwc'].items()})
                               for r in result['records']])
    p.with_suffix('.json').write_text(json.dumps(js, indent=1), encoding='utf-8')
    t = text(result)
    p.with_suffix('.txt').write_text(t, encoding='utf-8')
    print(t)


if __name__ == '__main__':
    main(sys.argv[1])
