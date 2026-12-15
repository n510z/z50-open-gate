import json, sys, os, struct
snap = sys.argv[1]
base = os.path.dirname(snap)
d = json.load(open(snap, encoding='utf-8'))
want = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None
for m in d['measurements']:
    if want and m['name'] not in want: continue
    f = os.path.join(base, m.get('file') or '')
    if not m.get('complete') or not os.path.isfile(f):
        print(m['name'], m['address'], 'INCOMPLETE', m.get('error')); continue
    b = open(f, 'rb').read()
    words = struct.unpack('<%dI' % (len(b) // 4), b[:len(b) // 4 * 4])
    a = int(m['address'], 16)
    print('%-18s %s' % (m['name'], m['address']))
    for i in range(0, len(words), 8):
        print('   %08x: %s' % (a + i * 4, ' '.join('%08x' % w for w in words[i:i + 8])))
