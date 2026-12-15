"""Replay part of the original case 9 movie builder. No hardware, DMA or REC."""
import json
import struct
from s229_frect import FIELDS, template
from s229_width import prepared, require
from s229_mesh import OUT


def builder(mesh,fixed):
    from s208_wi import IMAGE,wi
    from s228_class import Context,RAM
    from unicorn.arm_const import UC_ARM_REG_R4,UC_ARM_REG_SP,UC_ARM_REG_PC
    ctx=Context(bytes(IMAGE))
    # Native code at 1012D326 dereferences the descriptor and calls the
    # WI size function with the horizontal output pointer explicitly null.
    ctx.map(0xc18b2000,0x2000)
    ctx.write(0xc18b2d50,wi(template(0xc18b2d50),0x800))
    originals=[ctx.read_word(k) for k,*_ in FIELDS]
    require(originals==[old for _,old,*_ in FIELDS],'copy mismatch')
    pitch,height = {(35,23):(4368,2820),(34,22):(4240,2692),(34,19):(4240,2308),(34,21):(4240,2564)}[tuple(mesh['shape'])]
    if fixed:
        for (k,*_),v in zip(FIELDS,prepared(originals,pitch),strict=True):
            ctx.word(k,v)
    nx,ny=mesh['shape']
    require(mesh['mode']==1,'unexpected case')
    data = RAM+0x4000
    ctx.word(RAM+0x924,RAM+0x2000)
    ctx.word(RAM+0x2000,RAM+0x3000)
    ctx.word(RAM+0x3004,RAM+0x3100)
    ctx.word(RAM+0x3100,data)
    ctx.word(RAM+0x2144,nx)
    ctx.word(RAM+0x2148,ny)
    for i,row in zip((0,nx-1,nx*(ny-1),nx*ny-1),mesh['corners'],strict=True):
        ctx.write(data+40*i,struct.pack('<10I',*row))
    for a,row in zip((0xc18b33fc,0xc18b349c),mesh['sl'],strict=True):
        ctx.write(a,struct.pack('<4I',*row))
    u=ctx.u
    u.reg_write(UC_ARM_REG_R4,RAM)
    u.reg_write(UC_ARM_REG_SP,RAM+0xf0000)
    u.emu_start(0x1012d327,0x1012d422,count=150)
    require(u.reg_read(UC_ARM_REG_PC)==0x1012d422,'builder did not reach end of sample')
    def shape(k,shift):
        return [((ctx.read_word(k)>>16)&0x3fff)+shift,((ctx.read_word(k+4)>>16)&0x3fff)+shift]
    result = dict(counts=[[ctx.read_word(a)&511,(ctx.read_word(a)>>16)&4095]
                          for a in (0xc18b2da4,0xc18b2e2c)],
                  outvs=[ctx.read_word(a)>>16 for a in (0xc18b2dac,0xc18b2e34)],
                  sl=[shape(a,1) for a in (0xc18b33fc,0xc18b349c)],
                  half_sl=[shape(a,1) for a in (0xc18b2e8c,0xc18b2f2c)],
                  half_desc=[[ctx.read_word(a)>>16,ctx.read_word(a+4)&0xffff]
                             for a in (0xc18b2fc8,0xc18b3000)])
    require(result['sl']==[[pitch,height]]*2 and result['outvs']==[height]*2,'output range')
    require(result['counts']==[[nx if fixed else 32,ny]]*2,'horizontal count')
    require(result['half_sl']==result['half_desc']==[[pitch//2 if fixed else 1992,height//2]]*2,'half size')
    return result


def run():
    source = json.loads((OUT/'frect4224/run-1/width-audit.json').read_bytes())
    mesh=source['first_mesh']
    return dict(wi=source['stock'],source=source['guest'],entry='0x1012d326',end='0x1012d422',
                original=builder(mesh,False),corrected=builder(mesh,True))


if __name__=='__main__':
    r=run()
    print(r)
    with (OUT/'builder.json').open('x') as f:
        json.dump(r,f,indent=2)
