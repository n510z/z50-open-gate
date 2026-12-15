"""Decode Nikon Z50 BTU5 register/frame traces (BTUP0x.BIN).

Usage: python -I btup.py FILE [--from N] [--src ID,...]
Record: {u32 time_us, u32 source, data words...}; the data length is found by
looking for the next plausible (time, source) pair.
"""
import struct, sys

KNOWN = {0, 1, 2, 0x0e, 0x0f, 0x10, 0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x19, 0x1a, 0x1b, 0x1c}


def chain(w, i, last, out):
    while i < len(w) - 2:
        t, src = w[i], w[i + 1]
        if src not in KNOWN or t < last:
            return out
        for cand in (8, 9, 7, 6, 5, 10, 4, 3, 2, 1):
            j = i + 2 + cand
            if j + 1 < len(w):
                nt, nsrc = w[j], w[j + 1]
                if nsrc in KNOWN and t <= nt <= t + 60000:
                    out.append((t, src, list(w[i + 2:i + 2 + cand])))
                    i, last = j, t
                    break
        else:
            if i + 2 + 8 >= len(w):  # final record
                out.append((t, src, list(w[i + 2:i + 10])))
            return out
    return out


def parse(path):
    d = open(path, 'rb').read()
    assert d[:4] == b'BTU5', d[:4]
    desc, off = [], 0x1c
    while True:
        e = struct.unpack_from('<10I', d, off)
        if e[0] in KNOWN and e[9] == 0 and e[2] <= 0x101:
            desc.append(e)
            off += 40
        else:
            break
    w = struct.unpack_from('<%dI' % ((len(d) - off) // 4), d, off)
    best = []
    for start in range(0, 12):
        got = chain(w, start, 0, [])
        if len(got) > len(best):
            best = got
    return desc, best


if __name__ == '__main__':
    args = [a for a in sys.argv[2:] if not a.startswith('--')]
    desc, recs = parse(sys.argv[1])
    if '--desc' in sys.argv:
        for e in desc:
            print('desc %02x: %s' % (e[0], ' '.join('%08x' % x for x in e[1:9])))
    only = None
    for a in sys.argv[2:]:
        if a.startswith('--src='):
            only = {int(x, 16) for x in a[6:].split(',')}
    for t, src, data in recs:
        if only and src not in only:
            continue
        print('%5d.%03d s  src %02x  %s' % (t // 1000, t % 1000, src, ' '.join('%08x' % x for x in data)))
    if '--count' in sys.argv:
        print(len(recs), 'records')
