"""Checked and reversible WI 148 movie list updates, in idle RAM only."""
import json
import struct
from pathlib import Path
from s229_frect import FIELDS, decode, template, fields

SHA_256MB = "4a57d7b5236db39cc421422bd10b96c4c0a0c23205c6a55d6e7ef94ae467be64"

FIXED_SHA = '49c69297e420b348621630febef0eaf47acbf47c16a0fde18bed34db36eb2938'


def require(ok,why):
    if not ok:
        raise ValueError(why)


def observe(c):
    return [c.word(addr) for addr, *_ in FIELDS]


def stock(values, cold=False):
    return all((v == old if cold else (v & mask) == (old & mask))
               for v,(_,old,mask,_) in zip(values,FIELDS,strict=True))


def prepared(values,pitch=4368):
    require(stock(values), 'non-stock movie widths')
    return [(v & ~mask) | value for v,(_,_,mask,value) in zip(values,fields(pitch),strict=True)]


class MovieWidths:
    """The recorder owns the other bits. Never reinstate previous-frame addresses or heights."""
    def __init__(self,c,save,pitch=4368):
        self.pitch=pitch
        self.fields=fields(pitch)
        self.c,self.save = c,save
        self.dirty = []

    def idle(self):
        from s208_wi import lc
        s = lc.preview_state(self.c)
        require(s['mode']==25 and s['ready']==3 and s['service']==9 and not any(
            s[k] for k in ('rec','prep','error','lock')), 'movie lists not idle')

    def apply(self):
        from s208_wi import wi
        self.idle()
        old = observe(self.c)
        new = prepared(old,self.pitch)
        require(not self.dirty and observe(self.c)==old, 'unstable movie lists')
        for addr, original, *_ in FIELDS:
            require(wi(template(addr),4)==struct.pack('<I',original), 'WI template differs')
        self.save('undo-width', dict(old=old,new=new,addresses=[hex(row[0]) for row in FIELDS]))
        for i,(a,*_) in enumerate(FIELDS):
            require(self.c.word(a)==old[i], 'movie list changed')
            self.dirty.append(i)
            self.c.write(a,struct.pack('<I',new[i]))
            require(self.c.word(a)==new[i], 'movie width readback')
        self.idle()
        require(observe(self.c)==new, 'movie list changed after preparation')

    def restore(self):
        if not self.dirty:
            return
        self.idle()
        for i in reversed(self.dirty.copy()):
            a,old,mask,value = self.fields[i]
            v = self.c.word(a)
            require(v & mask in (value,old & mask), 'unexpected movie width during restore')
            out = (v & ~mask) | (old & mask)
            if v != out:
                self.c.write(a,struct.pack('<I',out))
            require(self.c.word(a)==out, 'movie width restore')
            self.dirty.remove(i)
        values = observe(self.c)
        require(stock(values), 'movie widths not restored')
        self.save('restored-width',values)


def producer(c):
    """Double-check the changing WI descriptor. Never follow a mesh payload pointer."""
    # r4 in the movie callers 1012d398/1012ee8a on this WI. The pointer
    # is valid for one job only. Out-of-range and racing reads are unknown.
    k = 0xc2334b54 + 0x924
    address = c.word(k)
    if address & 3 or not 0xc2b50000 <= address <= 0xc2bc0000 - 0x14c:
        return dict(pointer=hex(address),coherent=False)
    shape = c.words(address+0x144,2)
    same = c.word(k)==address
    return dict(pointer=hex(address),coherent=same,shape=shape if same else None)


def validate_runtime(values,pitch=4368,height=None):
    require(len(values)==6 and all((v & mask)==value for v,(_,_,mask,value) in
            zip(values,fields(pitch),strict=True)), 'movie widths reverted')
    if height is None:
        height = 2688 if pitch == 4240 else 2816
    require((pitch,height) in ((4240,2304),(4240,2560),(4240,2688),(4368,2816)), "unexpected movie geometry")
    expected = ((height//128+1)<<16) | ((pitch+127)//128)
    require(values[0] == values[1] == expected, 'movie grid differs')


def guest_inputs(folder, fixed, *, mode256=False):
    """Measure guest data up to encoder input. No claim about REC, STOP or playable media."""
    from s229_mesh import assess
    from s228_wide import plan
    from s229_planes import slots
    from s190_uhd import GUARD_4224M, GUARD_4224, GUARD_4096M
    from s208_wi import WI
    trace = json.loads((folder/'trace.json').read_bytes())
    require(not mode256 or fixed,'unadjusted 256-MB profile')
    pl = plan('4096m' if mode256 else '4224m' if fixed else '4224g')
    pitch = pl['pitch']
    half_h = (pl['h']+4)//2
    profile = GUARD_4096M if mode256 else GUARD_4224M if fixed else GUARD_4224
    require(trace['uhd25']['profile']==profile, 'wrong guest')
    if fixed:
        require(trace['uhd25']['lab_sha256']==(SHA_256MB if mode256 else FIXED_SHA),'wrong template revision')
    meshes = [e['frect'] for e in trace['events'] if 'frect' in e and e['frect']['mode']==1
              and e['mode']==16 and e['prep']==3]
    require(len(meshes)>1,'missing active mesh')
    layout = assess(pl,meshes[0])
    seen = []
    for m in meshes:
        require(m['shape']==layout['projected'] and [v[8]&0xf0f for v in m['corners']]==[0x707,0x704,0x307,0x304],
                'inconsistent WI tile exponents')
        require(all((sl[0]>>16 & 0x3fff)==pitch-1 for sl in m['sl']), 'SL width')
        words = [m['lists'][k][1] for k in ('8','22')]
        if fixed:
            validate_runtime(words+[s[0] for s in m['half']],pitch)
            if m['lr']=='0x1012ee8f':
                require([s[1] >> 16 & 0x3fff for s in m['half'][:2]] == [half_h-1]*2 and
                        [s[1] & 0x3fff for s in m['half'][2:]] == [half_h]*2,'half-height mismatch')
        seen.append(words)
    from s229_builder import builder
    output = builder(meshes[0],fixed)
    projected = slots(pl,(0x8af00000,0x25464000))
    return dict(stock=WI,guest=trace['uhd25']['lab_sha256'],layout=layout,
                built=output,observed=len(seen),word_pairs=sorted(set(tuple(hex(x) for x in s) for s in seen)),
                first_mesh=meshes[0],coordinates_q8=decode(meshes[0]['corners']),all_slots=projected)


def guest_check(folder, fixed, *, mode256=False):
    from s212_mov import dimensions
    measured = guest_inputs(folder,fixed,mode256=mode256)
    result = json.loads((folder/'movie.json').read_bytes())
    info = dimensions(folder/'fat-001.mov')
    if fixed:
        require(result['cycle']['passed'] and info['geometry_equal'] and info['avc_decoded']==measured['layout']['visible'],
                'guest REC/STOP or MOV geometry failed')
    return dict(measured,geometry=info,
                cycle=result['cycle']['passed'],failures=result['cycle']['failures'])


if __name__=='__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('--original',action='store_true')
    p.add_argument('--mb256',action='store_true')
    a=p.parse_args()
    check = guest_check(a.folder,not a.original,mode256=a.mb256)
    print({k:v for k,v in check.items() if k not in ('first_mesh','all_slots')})
    with (a.folder/'width-audit.json').open('x') as fp:
        json.dump(check,fp,indent=2)
