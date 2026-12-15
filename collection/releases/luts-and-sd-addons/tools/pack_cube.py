"""Compile full .cube grids, no fitting or resampling. R changes fastest."""
import argparse
import binascii
from pathlib import Path
import re
import struct
import numpy as np


def parse(path):
    meta={}
    rows=[]
    with Path(path).open(encoding='utf-8-sig') as f:
        for line_no,line in enumerate(f,1):
            words=line.partition('#')[0].split()
            if not words: continue
            key=words[0]
            if key in ('TITLE','DOMAIN_MIN','DOMAIN_MAX','LUT_3D_SIZE','LUT_3D_INPUT_RANGE'):
                if rows or key in meta: raise ValueError(f'{line_no}: late or duplicate {key}')
                meta[key]=words[1:]
                continue
            if 'LUT_3D_SIZE' not in meta or len(words)!=3 or len(rows)>=65**3:
                raise ValueError(f'{line_no}: expected standalone 3D cube')
            rows.append(tuple(map(float,words)))
    size=meta.get('LUT_3D_SIZE',[])
    if len(size)!=1 or not 2<=int(size[0])<=65: raise ValueError('size must be 2..65')
    n=int(size[0])
    if len(rows)!=n**3: raise ValueError(f'{len(rows)} rows, expected {n**3}')
    if 'LUT_3D_INPUT_RANGE' in meta:
        if 'DOMAIN_MIN' in meta or 'DOMAIN_MAX' in meta: raise ValueError('ambiguous domain')
        lo,hi=meta['LUT_3D_INPUT_RANGE']
        meta.update(DOMAIN_MIN=[lo]*3,DOMAIN_MAX=[hi]*3)
    domain=np.array([meta.get('DOMAIN_MIN',[0]*3),meta.get('DOMAIN_MAX',[1]*3)],float)
    grid=np.array(rows)
    if domain.shape!=(2,3) or not np.all(domain[1]>domain[0]): raise ValueError('bad domain')
    for a in (grid,domain):
        if not np.isfinite(a).all() or np.max(abs(a))>16: raise ValueError('nonfinite or outside [-16,16]')
    return n,domain,grid


def pack(path):
    n,domain,grid=parse(path)
    d=np.rint(domain*65535).astype('<i4')
    if not np.all(d[1]>d[0]): raise ValueError('domain too narrow')
    blob=struct.pack('<4sI',b'Z3D1',n)+d.tobytes()+np.rint(grid*65535).astype('<i4').tobytes()
    return blob+struct.pack('<I',binascii.crc32(blob))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cube',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    if not re.fullmatch(r'[A-Z0-9_]{1,8}\.Z3D',args.out.name): p.error('use NAME.Z3D in uppercase')
    data=pack(args.cube)
    with args.out.open('xb') as f: f.write(data)
    print('cube|'+args.out.name+'|'+args.out.stem+' 3D')
