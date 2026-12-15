import json
for n in ('base', 'ppc', 'sdes', 'bank7'):
    d = json.load(open(r'C:\tmp\z50-sessions\s173-t51-%s.json' % n))
    print('===', n, d.get('extra_env'))
    for k, v in d.items():
        if k in ('samples', 'extra_env', 'config'):
            continue
        s = json.dumps(v)
        print('  ', k, s[:400])
    last = d['samples'][-1]
    print('   last sample', json.dumps(last))
