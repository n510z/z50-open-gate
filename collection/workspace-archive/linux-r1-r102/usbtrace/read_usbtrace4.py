# SPDX-License-Identifier: GPL-3.0-or-later
"""Decode A:\\USBTR4x.BIN (USBTRACE4 ring, usbtrace4.c) -> <file>.json and <file>.txt.

Three streams, ordered by the global call number: BMU records (every change of the GEVNTADR write test: dead /
alive / running / in reset, with the DWC3/glue/PHY words, RAM_PD/clock words, the interrupt unit and the 4 clock/
domain requests just before it), RAM power-down records (as USBTRACE3) and main records (as USBTRACE3, hooks 1..15).
Usage: python read_usbtrace4.py E:\\USBTR4A.BIN
"""
import json
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_usbtrace as R2          # noqa: E402  SYS, DWC, NAMES, CLK_WORD of USBTRACE2
import read_usbtrace3 as R3         # noqa: E402  PDW, clock_text, pd_text, xor

MAGIC, VERSION, RING_BYTES, HDR_WORDS, SIGS = 0x34525455, 5, 0x5000, 64, 256
PD_WORDS, BMU_WORDS, REC_WORDS = 32, 48, 48
SIG_BASE = HDR_WORDS * 4
PD_BASE = SIG_BASE + SIGS * 12
SYS, DWC, CLK_WORD, PDW = R2.SYS, R2.DWC, R2.CLK_WORD, R3.PDW
NAMES = {**R3.NAMES, 11: 'module start (gate) 0x103303c2', 12: 'USB power-up 0x1033175e',
         13: 'IRQ 237 handler 0x10330308', 14: 'USB event dispatcher 0x1036a164', 15: 'cable->core init 0x1036aed8'}
STATES = {0: 'unknown', 1: 'DEAD', 2: 'ALIVE', 3: 'in reset', 4: 'running'}
BMW = (0x2aa0c704, 0x2b100000, 0x2aa20000, 0x2aa31100, 0x2aa31108, 0x2aa0c16c, 0x2aa0c110, 0x2aa0c408)
BMW_NAMES = ('DCTL', 'RST', 'GLUE', 'PHY1100', 'PHY1108', 'GDBGBMU', 'GCTL', 'GEVNTSIZ')
EXW = (0x2b000000, 0x2b000008)
xor, clock_text, pd_text = R3.xor, R3.clock_text, R3.pd_text


def recent_list(w, at):
    return [dict(number=w[at + 3 * k], id=w[at + 1 + 3 * k] >> 28 ^ 1,
                 lr=(w[at + 1 + 3 * k] & 0x0fffffff) | 0x10000000, r1=w[at + 2 + 3 * k])
            for k in range(4) if w[at + 3 * k]]


def decode(data):
    if len(data) != RING_BYTES:
        raise ValueError(f'expected {RING_BYTES} bytes, got {len(data)}')
    h = struct.unpack_from(f'<{HDR_WORDS}I', data)
    if h[0] != MAGIC or h[3] != REC_WORDS or h[11] != VERSION or h[42] != PD_WORDS or h[37] != BMU_WORDS:
        raise ValueError('not a USBTRACE4 journal (magic/layout)')
    capacity, pd_cap, bmu_cap = h[2], h[41], h[36]
    bmu_base = PD_BASE + pd_cap * PD_WORDS * 4
    rec_base = bmu_base + bmu_cap * BMU_WORDS * 4
    header = dict(stored=h[1], capacity=capacity, first=h[4], cursor=h[5], frozen=h[6], stop_at=h[7],
                  repeats_skipped=h[8], calls_after_stop=h[9], boots=h[10], signature_table_full=h[12],
                  calls_total=h[15], calls={NAMES.get(i, i): h[16 + i] for i in range(1, 16)},
                  gate_call=h[32], power_call=h[33], bmu_stored=h[34], bmu_capacity=bmu_cap, bmu_first=h[38],
                  pattern=h[39], pd_stored=h[40], pd_capacity=pd_cap, pd_first=h[43], pd_cursor=h[44],
                  pd_repeats_skipped=h[45], probes=h[60], probes_alive=h[61], last_state=h[62], changes=h[63])
    records, bad = [], []
    for slot in range(capacity):
        w = struct.unpack_from(f'<{REC_WORDS}I', data, rec_base + slot * REC_WORDS * 4)
        if not w[0]:
            continue
        if xor(w[1:-1]) != w[-1] or w[0] > h[1] or not 1 <= w[1] <= 15 or w[1] == 10:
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
        pd.append(dict(number=w[0], pd_seq=w[29], slot=slot, r0=w[1], r1=w[2], lr=w[3], r2=w[27], r3=w[28],
                       main_stored=w[14], regs=dict(zip(PDW, w[4:14])), recent=recent_list(w, 15)))
    pd.sort(key=lambda r: r['pd_seq'])
    bmu = []
    for slot in range(bmu_cap):
        w = struct.unpack_from(f'<{BMU_WORDS}I', data, bmu_base + slot * BMU_WORDS * 4)
        if not w[0]:
            continue
        if xor(w[1:-1]) != w[-1] or w[0] > h[15] or not 1 <= w[30] <= h[34] or not 1 <= w[1] <= 15:
            bad.append(('bmu', slot))
            continue
        bmu.append(dict(number=w[0], bmu_seq=w[30], slot=slot, id=w[1], name=NAMES[w[1]], r0=w[2], r1=w[3],
                        lr=w[4], state=w[5] & 0xff, prev=(w[5] >> 8) & 0xff, readback=w[6], old=w[7],
                        dwc=dict(zip(BMW, w[8:16])), regs=dict(zip(PDW, w[16:26])), exiu=dict(zip(EXW, w[26:28])),
                        probes=w[28], probes_alive=w[29], recent=recent_list(w, 31), r2=w[43], r3=w[44],
                        main_stored=w[45]))
    bmu.sort(key=lambda r: r['bmu_seq'])
    sigs = [struct.unpack_from('<3I', data, SIG_BASE + 12 * i) for i in range(SIGS)]
    sigs = sorted((dict(id=(s[0] >> 28) ^ 1, lr=(s[0] & 0x0fffffff) | 0x10000000, arg=s[1], calls=s[2])
                   for s in sigs if s[2]), key=lambda s: -s['calls'])
    return dict(header=header, records=records, pd=pd, bmu=bmu, invalid_slots=bad, signatures=sigs)


def call_text(hook_id, r0, r1):
    if 2 <= hook_id <= 5:
        return clock_text(hook_id, r1)
    if hook_id == 10:
        return pd_text(r0, r1)
    return f'r0={r0:#x} r1={r1:#x}'


def text(result):
    h = result['header']
    out = [f"USBTRACE4: calls {h['calls_total']}, gate hook at call {h['gate_call']}, USB power-up at call "
           f"{h['power_call']}, probes {h['probes']} (held {h['probes_alive']}), result changes {h['changes']}, "
           f"last result {STATES.get(h['last_state'], h['last_state'])}, boots {h['boots']}",
           f"main stored {h['stored']} (capacity {h['capacity']}, first {h['first']} kept), repeats skipped "
           f"{h['repeats_skipped']}, stop at {h['stop_at']}, signature table full {h['signature_table_full']}; "
           f"RAM_PD stored {h['pd_stored']}; BMU stored {h['bmu_stored']} (capacity {h['bmu_capacity']}, first "
           f"{h['bmu_first']} kept); invalid slots {result['invalid_slots']}",
           'calls per hook: ' + ', '.join(f'{k}={v}' for k, v in h['calls'].items()),
           '', '== GEVNTADR write test: every change (newest clock/domain requests first) ==']
    for m in result['bmu']:
        d = m['dwc']
        out.append(f"B{m['bmu_seq']:<3} call {m['number']:<7} {STATES.get(m['prev'], m['prev'])} -> "
                   f"{STATES.get(m['state'], m['state'])}  at {m['name']} ({call_text(m['id'], m['r0'], m['r1'])}) "
                   f"lr={m['lr']:#x}  old={m['old']:#010x} read={m['readback']:#010x}  probes {m['probes']}")
        out.append('      ' + ' '.join(f'{n}={d[a]:#x}' for n, a in zip(BMW_NAMES, BMW)) +
                   f"  EXIU +0={m['exiu'][0x2b000000]:#x} +8={m['exiu'][0x2b000008]:#x}")
        out.append('      ' + ' '.join(f'{a:#010x}={v:#010x}' for a, v in m['regs'].items()))
        out.append('      before: ' + '; '.join(
            f"{m['number'] - c['number']} calls ago {clock_text(c['id'], c['r1'])} lr={c['lr']:#x}" for c in m['recent']))
    out += ['', '== RAM_PD requests (as USBTRACE3) ==']
    for p in result['pd']:
        regs = p['regs']
        out.append(f"PD{p['pd_seq']:<3} call {p['number']:<7} {pd_text(p['r0'], p['r1']):<30} lr={p['lr']:#x}  "
                   f"58={regs[0x04281058]:#010x} 5C={regs[0x0428105c]:#010x}")
    out += ['', '== main records ==']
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
        out.append(f"#{r['seq']:<4} call {r['number']:<7} {r['name']:<34} {arg}  lr={r['lr']:#x}")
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
    rc = lambda lst: [dict(c, lr=hex(c['lr']), r1=hex(c['r1']), what=clock_text(c['id'], c['r1'])) for c in lst]
    js = dict(result,
              signatures=[{k: hex(v) if k in ('lr', 'arg') else v for k, v in s.items()} for s in result['signatures']],
              bmu=[dict(m, dwc=hx(m['dwc']), regs=hx(m['regs']), exiu=hx(m['exiu']), lr=hex(m['lr']), old=hex(m['old']),
                        readback=hex(m['readback']), state=STATES.get(m['state']), prev=STATES.get(m['prev']),
                        recent=rc(m['recent'])) for m in result['bmu']],
              pd=[dict(q, regs=hx(q['regs']), r0=hex(q['r0']), lr=hex(q['lr']), what=pd_text(q['r0'], q['r1']),
                       recent=rc(q['recent'])) for q in result['pd']],
              records=[dict(r, sys=hx(r['sys']), dwc=None if r['dwc'] is None else
                            {DWC[a]: hex(v) for a, v in r['dwc'].items()}) for r in result['records']])
    p.with_suffix('.json').write_text(json.dumps(js, indent=1), encoding='utf-8')
    t = text(result)
    p.with_suffix('.txt').write_text(t, encoding='utf-8')
    print(t)


if __name__ == '__main__':
    main(sys.argv[1])
