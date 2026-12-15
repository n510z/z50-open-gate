import re,struct
t=open('../camera-runs/run23-20261121-221956/KERNLOG.TXT',encoding='utf-8',errors='replace').read()
sapp={}
for a,ws in re.findall(r'z50: pg: ([0-9a-f]{8}): ([0-9a-f ]+)\n',t):
    for j,x in enumerate(ws.split()): sapp[int(a,16)+4*j]=int(x,16)
PG=[0x2b000000,0x2b100000,0x2b200000,0x2aa0c000,0x2aa20000,0x2aa21000,0x2aa22000,0x2aa23000,0x2aa30000,0x2aa31000,0x2aa32000,0x04200000,0x04220000,0x04230000,0x04250000,0x04251000,0x04264000,0x04266000,0x04268000,0x0426a000,0x0426c000,0x0426f000,0x04280000]
for p in PG:
    b=open('pg-dump6/pg_%08x.bin'%p,'rb').read()
    d=[]
    for o in range(0,0x1000,4):
        s=struct.unpack_from('<I',b,o)[0]; q=sapp.get(p+o,0)
        if s!=q: d.append(f'+{o:03x} st {s:x} sa {q:x}')
    print(hex(p), len(d), '; '.join(d[:40]))
