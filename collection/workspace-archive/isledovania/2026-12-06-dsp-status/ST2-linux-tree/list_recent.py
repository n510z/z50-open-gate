import sys, os, datetime
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CUTOFF = datetime.datetime(2026, 12, 5, 0, 0)
MAXROWS = 300

def walk(path, maxdepth):
    rows = []
    base = os.path.abspath(path)
    for root, dirs, files in os.walk(base):
        depth = os.path.relpath(root, base).count(os.sep) if root != base else 0
        if depth >= maxdepth:
            dirs[:] = []
        dirs.sort()
        for name in files:
            p = os.path.join(root, name)
            try:
                m = os.path.getmtime(p)
                s = os.path.getsize(p)
            except OSError:
                continue
            if datetime.datetime.fromtimestamp(m) >= CUTOFF:
                rows.append((m, p, s))
    return rows

for arg in sys.argv[1:]:
    depth_s, _, path = arg.partition(':')
    maxdepth = int(depth_s)
    print('==== %s (maxdepth %d) ====' % (path, maxdepth))
    if os.path.isfile(path):
        rows = [(os.path.getmtime(path), path, os.path.getsize(path))]
    else:
        rows = walk(path, maxdepth)
    rows.sort()
    shown = rows[:MAXROWS]
    for m, p, s in shown:
        stamp = datetime.datetime.fromtimestamp(m).strftime('%Y-%m-%d %H:%M:%S')
        print(stamp, '%9d' % s, os.path.relpath(p, path))
    if len(rows) > len(shown):
        print('... %d more not shown' % (len(rows) - len(shown)))
    print('(%d files newer than 2026-12-05 00:00)' % len(rows))
