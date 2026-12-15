#!/usr/bin/env python3
"""Compile pin table from lcd-probe-20261123 emu logs.
Pin object: {id, pin, data_reg, dir_reg, func_reg, pull_reg(?), pull_table_ptr}.
Usage: pintab.py [filter ...]   (filter matches 'Pp.b' like 'P9.5' or substring of callers)"""
import json, struct, sys, collections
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


def build():
    pc = load('emu-pin-calls.jsonl')
    gw = load('emu-gpio-writes.jsonl')
    pins = collections.OrderedDict()
    for e in pc:
        if 'obj' not in e:
            continue
        a = e['obj_addr']
        w = struct.unpack_from('<7I', bytes.fromhex(e['obj']), 0)
        d = pins.setdefault(a, {'calls': set(), 'w': w, 'bits': set(), 'gw': []})
        d["calls"].add((e['fn'], e['value'], e['lr']))
    for e in gw:
        if e['obj'] in pins:
            pins[e['obj']]['bits'].add(e['bit'])
            pins[e['obj']]['gw'].append((e['bit'], e['value'], e['lr']))
    rows = []
    for a, d in pins.items():
        w = d['w']
        port = (w[2] - 0x04282000) // 4
        pin = w[1]
        rows.append((port, pin, w[0], a, d, w))
    rows.sort()
    return rows


if __name__ == '__main__':
    want = [x.lower() for x in sys.argv[1:]]
    for port, pin, pid, a, d, w in build():
        tag = f'P{port}.{pin}'
        calls = ' '.join(f"{k}={v}@{lr}" for k, v, lr in d['calls'])
        gw = ' '.join(f"{b}:{v}@{lr}" for b, v, lr in d['gw'])
        if want and not any(x == tag.lower() or x in calls.lower() or x in gw.lower() for x in want):
            continue
        print(f'{tag:6s} id={pid:#04x} obj={a} regs={w[2]:08x}/{w[3]:08x}/{w[4]:08x}/{w[5]:08x}/{w[6]:08x} | {calls} | W {gw}')
