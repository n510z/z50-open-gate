"""WI 148 Guard mesh and plane diagnostics. No device writes.

Geometry at 10127de6: the first 40-byte tile supplies the default exponent,
the final tile of the first row supplies the final horizontal exponent.
The vertical movie branch uses four rows in the final cell. Keep the
projected shape distinct from a measured mesh or a hardware DMA result.
"""
import json
from pathlib import Path

from s190_uhd import WI
from s201_capacity import REPORTS, require

OUT = REPORTS / 's229-evidence'


def extent(shape, first, right, mode, bottom):
    nx, ny = shape
    require(0 < nx <= 511 and 0 < ny <= 255 and 40*nx*ny <= 0x80000, "grid size")
    return [(nx-1)*(1 << (first & 15)) + (1 << (right & 15)),
            (ny-1)*(1 << ((first >> 8) & 15)) + (4 if mode else 1 << ((bottom >> 8) & 15))]


def native_extent(mesh):
    """Replay WI itself using captured corner words, with both outputs requested."""
    from s208_wi import IMAGE
    from s228_class import Context, RAM
    nx, ny = mesh['shape']
    require(0 < nx <= 511 and 0 < ny <= 255 and 40*nx*ny <= 0x80000 and len(mesh['corners']) == 4, 'invalid capture')
    ctx = Context(bytes(IMAGE))
    base = RAM + 0x1000
    for index, cell in zip((0, nx-1, nx*(ny-1), nx*ny-1),mesh['corners'],strict=True):
        require(len(cell) == 10, "wrong tile size")
        ctx.word(base+40*index+32,cell[8])
    ctx.call(0x10127de6,(base,nx,ny,mesh['mode'],RAM,RAM+4),limit=160)
    return [ctx.read_word(RAM),ctx.read_word(RAM+4)]


def assess(pl, measured=None):
    w, h, pitch, off, f = (pl[k] for k in ('w','h','pitch','offset','frame'))
    require(w % 128 == h % 128 == 0 and off in (0,128) and pitch == off+w+16,
            "need complete inner cells plus the 16-column right margin")
    shape = [(pitch+127)//128, h//128+1]
    result = dict(projected=shape, sl=[pitch, h+4], visible=[w,h], origin=off)
    if measured is not None:
        grid = measured['corners']
        dims = extent(measured['shape'],grid[0][8],grid[1][8],measured['mode'],grid[2][8])
        require(native_extent(measured) == dims, 'native mesh replay')
        require(measured['shape'] == shape and dims == result['sl'], f"mesh mismatch {dims}")
        result['observed_guest_extent'] = dims
    margins = dict(y=f['uv']-pitch*(h+4), uv=f['slot']-f['uv']-pitch*(h+4)//2,
                   ring=0x25464000-pl['ring']*f['slot'], secondary=0x1800000-2*pitch*(h+20),
                   ref0_estimate=0x17bb000-2*pitch*(h+20),
                   ref1_estimate=0xf4575c00-0xf236b000-2*pitch*(h+20))
    require(min(margins.values()) >= 0 and 1 <= pl['ring'] <= 40, f"capacity {margins}")
    return dict(result, margins=margins)


def quick(c):
    """Small RAM-list reads first. Keep raw heads so offsets can be checked."""
    def read(a, n=4):
        return [hex(w) for w in c.words(a,n)]
    return dict(frect=[read(a+0x50) for a in (0xc18b2d50,0xc18b2dd8)],
                sl=[read(a+0x2c) for a in (0xc18b33d0,0xc18b3470)],
                heads=[read(a,1) for a in (0xc18b2d50,0xc18b2dd8,0xc18b33d0,0xc18b3470)],
                wait=read(0x20100180,2), gen=read(0x201000c8,2),
                avc=c.words(0xc180a808,2), depth=c.word(0xc233f2e8), pending=c.word(0xc18c0650))


def replay(step):
    from s208_wi import IMAGE
    from s226_alt_profiles import replay_encoder_input_select
    from s227_offset import consumer
    from s228_class import classify
    from s228_wide import plan, BASE
    pl=plan(step)
    checks=assess(pl)
    w,h,pitch,x = (pl[k] for k in ('w','h','pitch','offset'))
    data=replay_encoder_input_select(IMAGE,w,h,pitch=pitch,offset_x=x,buf_h=h+16)
    require((data['slot_bytes'],data['delta_uv'])==(pl['frame']['slot'],pl['frame']['uv']),"WI descriptor")
    pairs=[(int(data['y_addr'],16)+x+n*data['slot_bytes'],
            int(data['uv_addr'],16)+x+n*data['slot_bytes']) for n in range(3)]
    with (OUT/'guard72/during.json').open() as fp:
        cfg=[int(n,16) for n in json.load(fp)['movie_cfg'][:8]]
    avc=consumer(bytes(IMAGE),cfg,w,h,pitch,pairs)
    image=bytearray(IMAGE)
    for a,old,new in pl['code']:
        require(image[a-BASE:a-BASE+len(old)]==old,"WI source")
        image[a-BASE:a-BASE+len(old)]=new
    classes={k:classify(image,k)['cls'] for k in (1280,1920,3840,w)}
    require(classes=={1280:0,1920:1,3840:2,w:2},'STOP class')
    return dict(wi=WI,step=step,layout=checks,desc=data,stop_classes=classes,synthetic_queue=avc)


if __name__=='__main__':
    for step in ('guard','3968c','4224g'):
        r=replay(step)
        (OUT/(step+'-replay.json')).write_text(json.dumps(r,indent=2))
        print(step,r['layout'],r['stop_classes'],r['synthetic_queue']['reg480'])
