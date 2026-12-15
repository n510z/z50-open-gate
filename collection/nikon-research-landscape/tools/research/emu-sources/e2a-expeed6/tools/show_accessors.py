import json, sys, re
sys.stdout.reconfigure(encoding='utf-8')
rows = json.load(open(r"C:\tmp\z50-r3\work\e2a-expeed6\out\accessors_raw.json", encoding='utf-8'))
def off(a):
    if not a: return None
    s = a[0]
    try:
        v = int(s, 0)
        return f"0x{v:x}({v})"
    except ValueError:
        return s
cur = None
for r in rows:
    key = (r['file'], r['fn'])
    if key != cur:
        print(f"\n== {r['file']} :: {r['fn']}")
        cur = key
    args = ' , '.join(r['args'])
    print(f"  {r['kind']:>14}  ({args})")
