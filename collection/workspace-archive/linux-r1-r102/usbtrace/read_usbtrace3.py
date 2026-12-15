# SPDX-License-Identifier: GPL-3.0-or-later
"""Decode A:\\USBTR3x.BIN (USBTRACE3 ring, usbtrace3.c) -> <file>.json and <file>.txt.

Two streams, ordered by the global call number: main records (as USBTRACE2: clock/domain requests, DWC3 init) and
RAM power-down records (0x101d95d2: bit set/clear in 0x04281058 / 0x0428105C with the 4 clock/domain requests just
before it, kept even when those were repeats and not stored as main records).
Usage: python read_usbtrace3.py E:\\USBTR3A.BIN
"""
import json
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_usbtrace as R2          # noqa: E402  SYS, DWC, NAMES, CLK_WORD of USBTRACE2

MAGIC, VERSION, RING_BYTES, HDR_WORDS, SIGS = 0x33525455, 4, 0x5000, 64, 256
PD_WORDS, REC_WORDS = 32, 48
SIG_BASE = HDR_WORDS * 4
PD_BASE = SIG_BASE + SIGS * 12
SYS, DWC, CLK_WORD = R2.SYS, R2.DWC, R2.CLK_WORD
NAMES = {**R2.NAMES, 10: 'RAM_PD 0x101d95d2'}
PDW = (0x04281058, 0x0428105c, 0x04281060, 0x04281038, 0x0428103c, 0x04281040, 0x04281044, 0x04281048,
       0x0428104c, 0x04281030)


def xor(words):
    x = 0
    for v in words:
        x ^= v
    return x


def clock_text(hook_id, r1):
    if hook_id in (2, 3):
        reg = CLK_WORD.get((r1 >> 16) & 15)
        what = f"{'SET' if hook_id == 3 else 'CLR'} {reg:#010x} bit {r1 & 31}" if reg else f'word {(r1 >> 16) & 15}'
        return what + (f' flags {r1 >> 28}' if r1 >> 28 else '')
    if hook_id in (4, 5):
        return f"domain {'ON' if hook_id == 4 else 'OFF'} {r1}"
    return f'id {hook_id} r1={r1:#x}'


def pd_text(r0, r1):
    reg = 0x0428105c if (r0 >> 16) & 15 else 0x04281058
    return f"{'SET' if r1 else 'CLR'} {reg:#010x} bit {r0 & 31}"


def decode(data):
    if len(data) != RING_BYTES:
        raise ValueError(f'expected {RING_BYTES} bytes, got {len(data)}')
    h = struct.unpack_from(f'<{HDR_WORDS}I', data)
    if h[0] != MAGIC or h[3] != REC_WORDS or h[11] != VERSION or h[42] != PD_WORDS:
        raise ValueError('not a USBTRACE3 journal (magic/layout)')
    capacity, pd_cap = h[2], h[41]
    rec_base = PD_BASE + pd_cap * PD_WORDS * 4
    header = dict(stored=h[1], capacity=capacity, first=h[4], cursor=h[5], frozen=h[6], stop_at=h[7],
                  repeats_skipped=h[8], calls_after_stop=h[9], boots=h[10], signature_table_full=h[12],
                  calls_total=h[15], calls={NAMES.get(i, i): h[16 + i] for i in range(1, 11)},
                  pd_stored=h[40], pd_capacity=pd_cap, pd_first=h[43], pd_cursor=h[44], pd_repeats_skipped=h[45])
    records, bad = [], []
    for slot in range(capacity):
        w = struct.unpack_from(f'<{REC_WORDS}I', data, rec_base + slot * REC_WORDS * 4)
        if not w[0]:
            continue
        if xor(w[1:-1]) != w[-1] or w[0] > h[1] or not 1 <= w[1] <= 9:
            bad.append(('main', slot))
            continue
        dwc = w[8 + len(SYS):8 + len(SYS) + len(DWC)]
        records.append(dict(seq=w[0], number=w[7], slot=slot, id=w[1], name=NAMES[w[1]], r0=w[2], r1=w[3],
                            r2=w[4], r3=w[5], lr=w[6], sys=dict(zip(SYS, w[8:8 + len(SYS)])),
                            dwc=dict(zip(DWC, dwc)) if 6 <= w[1] <= 9 else None))
    records.sort(key=lambda r: r['seq'])
    pd = []
    for slot in range(pd_cap):
        w = struct.unpack_from(f'<{PD_WORDS}I', data, PD_BASE + slot * PD_WORDS * 4)
        if not w[0]:
            continue
        if xor(w[1:-1]) != w[-1] or w[0] > h[15] or not 1 <= w[29] <= h[40]:
            bad.append(('pd', slot))
            continue
        recent = [dict(number=w[15 + 3 * k], id=w[16 + 3 * k] >> 28 ^ 1, lr=(w[16 + 3 * k] & 0x0fffffff) | 0x10000000,
                       r1=w[17 + 3 * k]) for k in range(4) if w[15 + 3 * k]]
        pd.append(dict(number=w[0], pd_seq=w[29], slot=slot, r0=w[1], r1=w[2], lr=w[3], r2=w[27], r3=w[28],
                       main_stored=w[14], regs=dict(zip(PDW, w[4:14])), recent=recent))
    pd.sort(key=lambda r: r['pd_seq'])
    sigs = [struct.unpack_from('<3I', data, SIG_BASE + 12 * i) for i in range(SIGS)]
    sigs = sorted((dict(id=(s[0] >> 28) ^ 1, lr=(s[0] & 0x0fffffff) | 0x10000000, arg=s[1], calls=s[2])
                   for s in sigs if s[2]), key=lambda s: -s['calls'])
    return dict(header=header, records=records, pd=pd, invalid_slots=bad, signatures=sigs)


def text(result):
    h = result['header']
    out = [f"USBTRACE3: calls {h['calls_total']}, main stored {h['stored']} (capacity {h['capacity']}, first "
           f"{h['first']} kept), repeats skipped {h['repeats_skipped']}, after stop/freeze {h['calls_after_stop']}, "
           f"stop at {h['stop_at']}, boots {h['boots']}, signature table full {h['signature_table_full']}",
           f"RAM_PD: stored {h['pd_stored']} (capacity {h['pd_capacity']}, first {h['pd_first']} kept), "
           f"repeats skipped {h['pd_repeats_skipped']}, invalid slots {result['invalid_slots']}",
           'calls per hook: ' + ', '.join(f'{k}={v}' for k, v in h['calls'].items()),
           'most frequent (hook/lr/arg=calls): ' + ', '.join(
               f"{s['id']}/{s['lr']:#x}/{s['arg']:#x}={s['calls']}" for s in result['signatures'][:12]),
           '', '== RAM_PD requests (stock order; "before" = the last clock/domain requests, newest first) ==']
    last = None
    for p in result['pd']:
        regs = p['regs']
        out.append(f"PD{p['pd_seq']:<3} call {p['number']:<7} {pd_text(p['r0'], p['r1']):<30} r0={p['r0']:#x} "
                   f"lr={p['lr']:#x}  58={regs[0x04281058]:#010x} 5C={regs[0x0428105c]:#010x} "
                   f"60={regs[0x04281060]:#010x}  (main #{p['main_stored']})")
        out.append('      before: ' + '; '.join(
            f"{p['number'] - c['number']} calls ago {clock_text(c['id'], c['r1'])} lr={c['lr']:#x}" for c in p['recent']))
        changes = [f'{a:#010x}={v:#010x}' for a, v in regs.items() if a not in (0x04281058, 0x0428105c, 0x04281060)
                   and (last is None or last[a] != v)]
        if changes:
            out.append('      clk ' + ' '.join(changes))
        last = regs
    out += ['', '== main records (as USBTRACE2) ==']
    if result['records'] and result['records'][0]['seq'] > 1:
        out.append(f"NOTE: first record seq {result['records'][0]['seq']} (older ones overwritten)")
    last, prev = {}, 0
    for r in result['records']:
        if prev and r['seq'] != prev + 1:
            out.append(f'  ... {r["seq"] - prev - 1} records overwritten ...')
        prev = r['seq']
        arg = f"r0={r['r0']:#x} r1={r['r1']:#x}"
        if 2 <= r['id'] <= 5:
            arg += f"  ({clock_text(r['id'], r['r1'])})"
        out.append(f"#{r['seq']:<4} call {r['number']:<7} {r['name']:<32} {arg}  lr={r['lr']:#x}")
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
    hx = lambda d: {hex(a): hex(v) for a, v in d.items()}
    js = dict(result,
              signatures=[{k: hex(v) if k in ('lr', 'arg') else v for k, v in s.items()} for s in result['signatures']],
              pd=[dict(q, regs=hx(q['regs']), r0=hex(q['r0']), lr=hex(q['lr']), what=pd_text(q['r0'], q['r1']),
                       recent=[dict(c, lr=hex(c['lr']), r1=hex(c['r1']), what=clock_text(c['id'], c['r1']))
                               for c in q['recent']]) for q in result['pd']],
              records=[dict(r, sys=hx(r['sys']), dwc=None if r['dwc'] is None else
                            {DWC[a]: hex(v) for a, v in r['dwc'].items()}) for r in result['records']])
    p.with_suffix('.json').write_text(json.dumps(js, indent=1), encoding='utf-8')
    t = text(result)
    p.with_suffix('.txt').write_text(t, encoding='utf-8')
    print(t)


if __name__ == '__main__':
    main(sys.argv[1])
