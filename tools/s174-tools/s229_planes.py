"""Offline audit of every proposed Y/UV slot, sampled queue entries and decoded edges."""
import argparse
import hashlib
import json
from pathlib import Path


def require(ok, what):
    if not ok:
        raise ValueError(what)


def slots(pl, pool, during=None):
    """Check exclusive end addresses of producer and consumer against each next plane."""
    start, capacity = pool
    slot, delta = (pl['frame'][k] for k in ('slot', 'uv'))
    n, pitch, w, h, x = (pl[k] for k in ('ring', 'pitch', 'w', 'h', 'offset'))
    require(0 < n <= 60 and 0 < w <= pitch-x and x >= 0 and h > 0 and h % 2 == 0,
            'invalid dimensions')
    require(start >= 0 and start + capacity <= 2**32 and slot > delta > 0 and slot % 1024 == 0
            and delta % 256 == 0, 'layout')
    rows = []
    for i in range(n):
        y = start + i * slot
        uv, end = y + delta, y + slot
        y_end = max(y + pitch*(h+4), y + x + (h-1)*pitch + w)
        uv_end = max(uv + pitch*(h//2+2), uv + x + (h//2-1)*pitch + w)
        require(y < y_end <= uv < uv_end <= end <= start+capacity, f'overrun at slot {i}')
        rows.append(dict(index=i, y=y, y_end=y_end, uv=uv, uv_end=uv_end, end=end))
    measured = {}
    if during is not None:
        ring = [int(s,16) for s in during['regions_2d'][0]]
        require(ring[1:5] == [start,n*slot,slot,n] and during['coded'] == [w,h], 'observed ring')
        for key in ('input3','input5'):
            words = [int(s,16) for s in during[key]]
            require(words[0] == 3 and words[-2] == pitch, f'{key} descriptor')
            measured[key] = []
            for k in (1,4,7):
                size,ya,ua = words[k:k+3]
                i = (ya - start)//slot
                require(0 <= i < n and ya == rows[i]['y']+x and ua == rows[i]['uv']+x
                        and size == pitch*h*3//2, f'{key} invalid entry {k}')
                measured[key].append(i)
    return dict(projected_slots=rows, observed_indices=measured, slack=start+capacity-rows[-1]['end'])


def edges(path):
    """Raw, per-frame edge statistics. Scene changes can affect all of these."""
    import av
    import numpy as np
    hashes = set()
    records = []
    with av.open(str(path)) as mov:
        stream = mov.streams.video[0]
        for f in mov.decode(stream):
            require(not f.is_corrupt and f.format.name in ('yuv420p','yuvj420p'), 'format/decode')
            md = hashlib.blake2b(digest_size=16)
            entry = {'pts':f.pts}
            for name,plane in zip('YUV',f.planes,strict=True):
                a = np.frombuffer(plane,dtype=np.uint8).reshape((-1,plane.line_size))[:plane.height,:plane.width]
                md.update(a.tobytes())
                band = 16 if name == 'Y' else 8
                def stats(b):
                    return [round(float(b.mean()),3),round(float(b.std()),3)]
                entry[name] = {key:stats(b) for key,b in
                               [('top',a[:band]),('bottom',a[-band:]),('right',a[:,-band:]),
                                ('left',a[:,:band]),('above_bottom',a[-band*2:-band])]}
            entry['digest'] = md.hexdigest()
            hashes.add(entry['digest'])
            records.append(entry)
        require(0 < len(records) == stream.frames, 'incomplete decode')
    stats = {}
    for name in 'YUV':
        diffs = [abs(m[name]['bottom'][0]-m[name]['above_bottom'][0]) for m in records]
        stats[name] = dict(max_bottom_delta=round(max(diffs),3),
                           max_frame=diffs.index(max(diffs)),median=round(float(np.median(diffs)),3),
                           flat={k:[i for i,m in enumerate(records) if m[name][k][1] == 0]
                                 for k in ('top','bottom','left','right')})
    return dict(frames=len(records),distinct=len(hashes),bands=stats,per_frame=records)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    ap.add_argument('--step',choices=('guard','4224g','4224m','4096m','4096s','4096t'),default='guard')
    args = ap.parse_args()
    from s228_wide import plan
    def read(filename):
        return json.loads((args.folder/filename).read_bytes())
    info = slots(plan(args.step),read('expanded.json')['pools']['45'][1:3],read('during.json'))
    result = edges(args.folder/'camera.mov')
    print(info['observed_indices'], {k:v for k,v in result.items() if k!='per_frame'})
    with (args.folder/'planes-edges.json').open('x') as out:
        json.dump(dict(layout=info,decode=result),out,indent=1)


if __name__ == '__main__':
    main()
