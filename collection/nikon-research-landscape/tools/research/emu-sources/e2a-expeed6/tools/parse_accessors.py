import re, os, sys, json
sys.stdout.reconfigure(encoding='utf-8')
ROOT = r"C:\tmp\z50-r3\work\z50-fw-decomp"
# wrapper -> kind
WR = {
 'FUN_102bed0a':'read', 'thunk_102bf616_FUN_102bed0a':'read',
 'FUN_102bf612':'write',
 'FUN_102bf4b8':'read0x4f0_ptr',
}
CALLRE = re.compile(r'(FUN_102bed0a|thunk_102bf616_FUN_102bed0a|FUN_102bf612|FUN_102bf4b8)\s*\(\s*([^;]*?)\s*\)\s*;')
FNRE = re.compile(r'^(?:undefined4|undefined|int|uint|void|char|bool)[^\n{]*?(FUN_[0-9a-f]+|thunk_[^\s(]+)\s*\(', re.M)

def args_of(s):
    # split top-level commas
    out, depth, cur = [], 0, ''
    for ch in s:
        if ch in '(': depth += 1
        if ch in ')': depth -= 1
        if ch == ',' and depth == 0:
            out.append(cur.strip()); cur = ''
        else:
            cur += ch
    if cur.strip(): out.append(cur.strip())
    return out

rows = []
for dirpath, _, files in os.walk(ROOT):
    for fn in files:
        if not fn.endswith('.c'): continue
        p = os.path.join(dirpath, fn)
        txt = open(p, encoding='utf-8', errors='replace').read()
        if 'FUN_102bed0a' not in txt and 'FUN_102bf612' not in txt and 'FUN_102bf4b8' not in txt and 'thunk_102bf616' not in txt:
            continue
        # find enclosing function: text from last signature before call
        fns = list(FNRE.finditer(txt))
        for m in CALLRE.finditer(txt):
            kind = WR[m.group(1)]
            a = args_of(m.group(2))
            enc = None
            for f in fns:
                if f.start() < m.start(): enc = f.group(1)
            rows.append({'file': os.path.relpath(p, ROOT), 'fn': enc, 'kind': kind,
                         'site_line': txt[:m.start()].count('\n')+1,
                         'args': a[:3]})
json.dump(rows, open(r"C:\tmp\z50-r3\work\e2a-expeed6\out\accessors_raw.json", 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(rows), "accesses")
