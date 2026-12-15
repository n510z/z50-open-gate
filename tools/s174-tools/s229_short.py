"""4096-pixel physical experiments. Verify the WI data path offline before USB.

The projected mesh uses recorded corner exponents, not a fresh QEMU trace.
No simulation of physical FRECT addresses or of H.264 throughput is implied.
"""
import json
from s229_mesh import OUT, assess, replay
from s229_builder import builder
from s229_planes import slots
from s229_width import SHA_256MB, require, validate_runtime


def preflight(step):
    from s228_wide import plan
    from s208_wi import WI
    pl = plan(step)
    h, step_bytes = {'4096s':(2304,14781440),'4096t':(2560,16409600)}[step]
    require([pl[k] for k in ('w','h','pitch','ring','offset')]==[4096,h,4240,36,128], 'profile drift')
    r = replay(step)
    require(r['desc']['slot_bytes']==step_bytes < 2**24 and
            r['synthetic_queue']['input_bytes']==4240*h*3//2, 'WI slot size')
    src = json.loads((OUT/'4096m/guest-check.json').read_bytes())
    require(src['stock']==WI and src['guest']==SHA_256MB, 'different mesh reference')
    m = src['first_mesh']
    require(m['shape']==[34,22] and [v[8]&0xf0f for v in m['corners']]==[0x707,0x704,0x307,0x304],
            'different corner exponents')
    m['shape']=[34,h//128+1]
    for row in m['sl']:
        require(row[1] == (2688+15)<<16, 'reference plane')
        row[1] = (h+15)<<16
    require(assess(pl,m)['observed_guest_extent']==[4240,h+4], 'projected output')
    proj = builder(m,True)
    validate_runtime([((h//128+1)<<16)|34]*2+[s[0] for s in m['half']],4240,h)
    ring = slots(pl,(0x8af00000,0x25464000))
    a = ring['projected_slots']
    require(r['synthetic_queue']['reg43c'] == [hex(a[i][k]+128) for i in (2,0,1) for k in ('y','uv')],
            'encoder Y/UV pairs')
    return dict(scope='WI replay and projection only. Direct hardware diagnostic.',
                replay=r,projected_builder=proj,ring=ring)


if __name__ == '__main__':
    for step in ('4096s','4096t'):
        obj=preflight(step)
        print(step,obj['projected_builder'],obj['ring']['slack'])
