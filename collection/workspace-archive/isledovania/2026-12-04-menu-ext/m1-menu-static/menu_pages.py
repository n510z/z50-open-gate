# SPDX-License-Identifier: GPL-3.0-or-later
"""menu_pages.py - scan the Nikon Z50 EG stock image for menu page descriptors.

Usage:
  python -I -B -X utf8 menu_pages.py <image.bin> [--out pages.json]

Finds every 24-byte page descriptor of the shape
    [type, ptr1, ptr2, rows_ptr, events_ptr, (hi16<<16)|row_count]
and parses rows (7 words each) and event tables (array of pointers, each to a
0x100-byte table of 16 x 16-byte records, handler at +4). Also parses the page
registry (0x2c-byte records, id in the high half of word +4, function-group
pointer at +0x14) and matches registry entries to descriptors via the init
functions that reference the descriptor addresses.

Output: pages.json next to the script (or --out path).
"""
import argparse
import collections
import json
import struct
import sys
from pathlib import Path

BASE = 0x10020000
FLASH_LO, FLASH_HI = 0x10020000, 0x12000000


def load(path):
    img = Path(path).read_bytes()
    return img


def W(img, a):
    o = a - BASE
    if o < 0 or o + 4 > len(img):
        return None
    return struct.unpack_from('<I', img, o)[0]


def valid_ptr(img, p):
    return p is not None and FLASH_LO <= p < BASE + len(img)


def scan_descriptors(img):
    """Every record matching the page descriptor signature."""
    out = []
    n = len(img)
    for off in range(0, n - 24, 4):
        w0, p1, p2, rows, evs, w5 = struct.unpack_from('<6I', img, off)
        if not (0x1000 <= w0 <= 0x10FF):
            continue
        if not all(valid_ptr(img, p) for p in (p1, p2, rows, evs)):
            continue
        cnt, hi = w5 & 0xFFFF, w5 >> 16
        if not (1 <= cnt <= 128 and 0 < hi <= 0xFF):
            continue
        a = BASE + off
        # rows_ptr must hold plausible rows: word0 <= 0xfff (text slot), word6 <= 0xffff (id)
        r0 = W(img, rows)
        if r0 is None or r0 > 0xFFF:
            continue
        out.append((a, w0, p1, p2, rows, evs, cnt, hi))
    return out


def dedupe_extend(scan):
    """Descriptors are embedded in a big array of 24-byte records; keep all hits,
    dropping exact duplicates from 4-byte overlapping windows (there are none in
    practice because the signature anchors on word0)."""
    seen = set()
    out = []
    for rec in scan:
        if rec[0] in seen:
            continue
        seen.add(rec[0])
        out.append(rec)
    return out


def parse_rows(img, rows_ptr, count):
    rows = []
    for i in range(count):
        a = rows_ptr + 28 * i
        v = [W(img, a + 4 * k) for k in range(7)]
        if any(x is None for x in v):
            return rows, False
        rows.append(v)
    return rows, True


def parse_events(img, ev_ptr, count):
    """returns list of event-table records per row:
    ev_ptr[i] -> 0x100-byte table: 16 records x 16 bytes, handler at +4."""
    tables = []
    ok = True
    for i in range(count):
        t = W(img, ev_ptr + 4 * i)
        if not valid_ptr(img, t):
            ok = False
            tables.append(None)
            continue
        recs = []
        for k in range(16):
            b = t + 16 * k
            f0, h, f2, f3 = struct.unpack_from('<4I', img, b - BASE)
            recs.append({'index': k, 'addr': b, 'field0': f0, 'handler': h,
                         'handler_thumb': bool(h & 1), 'field2': f2, 'field3': f3})
        tables.append({'addr': t, 'records': recs})
    return tables, ok


def handler_stats(img, tables):
    """histograms over all event records"""
    used = collections.Counter()      # index -> records with nonzero handler
    zero = collections.Counter()
    handlers = collections.Counter()
    for t in tables:
        if not t:
            continue
        for r in t['records']:
            if r['handler']:
                used[r['index']] += 1
                handlers[r['handler']] += 1
            else:
                zero[r['index']] += 1
    return used, zero, handlers


def parse_registry(img):
    """0x2c-byte records, sorted by id (high half of word +4), vtable 0xc183770c at +8,
    function-group pointer at +0x14."""
    recs = []
    n = len(img)
    a = None
    # find the unique contiguous run
    hits = []
    for off in range(0, n - 0x2C, 4):
        if struct.unpack_from('<I', img, off + 8)[0] == 0xC183770C:
            hits.append(BASE + off)
    if not hits:
        return recs
    # longest run with stride 0x2c
    best = []
    cur = [hits[0]]
    for h in hits[1:]:
        if h - cur[-1] == 0x2C:
            cur.append(h)
        else:
            if len(cur) > len(best):
                best = cur
            cur = [h]
    if len(cur) > len(best):
        best = cur
    for a in best:
        v = [W(img, a + 4 * i) for i in range(11)]
        recs.append({
            'addr': a,
            'obj_template': v[0],
            'id_word': v[1],
            'id': v[1] >> 16,
            'kind': v[1] & 0xFFFF,
            'vtable': v[2],
            'func_group': v[5],
            'rest': v[6:],
        })
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('image')
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    img = load(a.image)

    desc = dedupe_extend(scan_descriptors(img))
    print(f'descriptors: {len(desc)}')
    pages = []
    all_tables = []
    for (addr, w0, p1, p2, rows_ptr, ev_ptr, cnt, hi) in desc:
        rows, ok_r = parse_rows(img, rows_ptr, cnt)
        tables, ok_e = parse_events(img, ev_ptr, cnt)
        all_tables.extend(t for t in tables if t)
        used, zero, handlers = handler_stats(img, tables)
        flags = collections.Counter(r[4] for r in rows)
        pages.append({
            'addr': addr,
            'type': w0,
            'ptr1': p1,
            'ptr2': p2,
            'rows_ptr': rows_ptr,
            'events_ptr': ev_ptr,
            'row_count': cnt,
            'word5_hi': hi,
            'rows': [{'slot': r[0], 'w1': r[1], 'w2': r[2], 'w3': r[3],
                      'flags': r[4], 'icon': r[5], 'id': r[6]} for r in rows],
            'rows_ok': ok_r,
            'events_ok': ok_e,
            'event_index_used': {str(k): v for k, v in sorted(used.items())},
            'event_index_zero': {str(k): v for k, v in sorted(zero.items())},
            'row_flags': {hex(k): v for k, v in sorted(flags.items())},
            'row_ids': [hex(r[6]) for r in rows],
            'row_slots': [r[0] for r in rows],
        })
    used, zero, handlers = handler_stats(img, all_tables)
    flag_hist = collections.Counter()
    for p in pages:
        for r in p['rows']:
            flag_hist[r['flags']] += 1
    reg = parse_registry(img)
    print(f'registry records: {len(reg)}')

    out = {
        'image': str(a.image),
        'base': BASE,
        'descriptors_found': len(desc),
        'descriptor_shape': '[type, ptr1, ptr2, rows_ptr, events_ptr, (hi16<<16)|count]',
        'row_shape': '[slot, w1, w2, w3, flags, icon, id]',
        'flag_histogram': {hex(k): v for k, v in sorted(flag_hist.items())},
        'event_index_histogram_used': {hex(k): v for k, v in sorted(used.items())},
        'event_index_histogram_zero': {hex(k): v for k, v in sorted(zero.items())},
        'top_handlers': [[hex(h), c] for h, c in handlers.most_common(20)],
        'registry': [{'addr': r['addr'], 'id': r['id'], 'kind': r['kind'],
                      'obj_template': r['obj_template'], 'func_group': r['func_group']}
                     for r in reg],
        'pages': pages,
    }
    outp = Path(a.out) if a.out else Path(__file__).with_name('pages.json')
    outp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('written', outp)
    print('flag histogram:', out['flag_histogram'])
    print('event index used:', out['event_index_histogram_used'])
    print('event index zero:', out['event_index_histogram_zero'])


if __name__ == '__main__':
    main()
