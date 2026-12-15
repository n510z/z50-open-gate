"""WI 148 movie FRECT list templates. Pure geometry, no device access."""
import struct

INIT = (0x11d0d614,0xc1800000,0x101a00,0x1002006c)
FIELDS = (
    # address, boot value, mask, value for a 4368-wide, 35-column output
    (0xc18b2da4,0x00110020,0x1ff,35),
    (0xc18b2e2c,0x00110020,0x1ff,35),
    (0xc18b2e8c,0x07c70000,0x3fff0000,2183 << 16),
    (0xc18b2f2c,0x07c70000,0x3fff0000,2183 << 16),
    (0xc18b2fc8,0x07c80002,0xffff0000,2184 << 16),
    (0xc18b3000,0x07c80002,0xffff0000,2184 << 16),
)


def template(addr):
    if not INIT[1] <= addr <= INIT[1]+INIT[2]-4:
        raise ValueError('outside copied WI data')
    return addr-INIT[1]+INIT[0]


def fields(pitch):
    if pitch not in (4368,4240):
        raise ValueError('unsupported movie pitch')
    half = pitch//2
    cols = (pitch+127)//128
    sizes = [cols,cols,(half-1)<<16,(half-1)<<16,half<<16,half<<16]
    return tuple((a,old,mask,x) for (a,old,mask,_),x in zip(FIELDS,sizes,strict=True))


def guest(data,pitch=4368):
    from s190_uhd import BASE, replace
    if struct.unpack_from('<4I',data,0x10034000-BASE) != INIT:
        raise ValueError('WI startup data copy')
    for addr, old, mask, value in fields(pitch):
        replace(data,template(addr),'<I',(old,),((old & ~mask)|value,))
    return [hex(template(x[0])) for x in FIELDS]


def decode(corners):
    """M10V comparison only. Coordinates are signed 23-bit Q8."""
    def number(x):
        return (((x & 0x7fffff) ^ 0x400000)-0x400000)/256
    return [[[number(v[i]),number(v[i+1])] for i in range(0,8,2)] for v in corners]
