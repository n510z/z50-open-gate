#!/usr/bin/env python3
"""Summary of the Unicorn LCD-session logs (lcd-probe-20261123/emu-*.json*). Read-only."""
import json, sys, collections
from pathlib import Path

D = Path(r'Z:\proshivka\линукс\usbtrace\runs\lcd-probe-20261123')

def load(name):
    out = []
    for ln in (D / name).read_text(encoding='utf-8', errors='replace').splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            out.append(json.loads(ln))
        except Exception:
            pass
    return out

def keys(e):
    return {k: v for k, v in e.items() if k not in ('ctx_bytes', 'req_bytes', 'buf4', 'bufc', 'stack', 'obj', 'ctx')}

which = sys.argv[1] if len(sys.argv) > 1 else 'all'

if which in ('all', 'types'):
    for name in ('emu-power-i2c.jsonl', 'emu-power-i2c-stack.jsonl', 'emu-pin-calls.jsonl', 'emu-gpio-writes.jsonl'):
        ev = load(name)
        print('=====', name, len(ev))
        c = collections.Counter((e.get('fn'), e.get('lr')) for e in ev)
        for (fn, lr), n in sorted(c.items(), key=lambda x: (str(x[0][0]), int(x[0][1], 16) if x[0][1] else 0)):
            print(f'  {n:6d}  fn={fn!s:22s} lr={lr}')

if which in ('all', 'near'):
    # events around panel_power in log_offset order
    ev = load('emu-power-i2c-stack.jsonl')
    base = None
    for i, e in enumerate(ev):
        if e.get('fn') == 'panel_power':
            base = i
            break
    print('panel_power index', base)
    for i in range(max(0, base - 5), min(len(ev), base + 400)):
        e = ev[i]
        if e.get('fn') == 'i2c':
            if i > base + 60:
                continue
            print(i, keys(e))
        else:
            print(i, keys(e))

if which in ('all', 'seq'):
    # GPIO writes + pin calls interleaved by 'panel_words' (panel word count at time of event)
    gw = load('emu-gpio-writes.jsonl')
    pc = load('emu-pin-calls.jsonl')
    print('gpio-writes panel_words range', min(e['panel_words'] for e in gw), max(e['panel_words'] for e in gw))
    print('pin-calls panel_words range', min(e['panel_words'] for e in pc), max(e['panel_words'] for e in pc))
    for e in gw:
        if e['panel_words'] == 0:
            print('GW', e['value'], 'p%d' % ((int(e['reg'], 16) - 0x04282000) // 4), 'b%d' % e['bit'], e['reg'], e['lr'], e['obj'], e['thread'])
    for e in pc:
        if e['panel_words'] == 0:
            print('PC', e['fn'], e['value'], e['lr'], e['obj_addr'])
