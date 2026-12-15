# helper: query INDEX.csv for an address
import csv, sys, struct

IDX = r'Z:/proshivka/firewere/firmware/INDEX.csv'
FW = r'Z:/proshivka/firewere/'

def load():
    m = {}
    with open(IDX, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            m[int(r['addr'], 16)] = r
    return m

def near(m, a, back=3):
    ks = sorted(m)
    import bisect
    i = bisect.bisect_left(ks, a)
    for k in ks[max(0, i-back):i+back+1]:
        r = m[k]
        print(f"{k:#x} {r['module']} {r['name']} callers={r['callers'][:120]} callees={r['callees'][:120]} status={r['status']} sig={r['signature'][:80]} file={r['file']}")

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    m = load()
    for arg in sys.argv[1:]:
        print('=== query', arg)
        near(m, int(arg, 16))
