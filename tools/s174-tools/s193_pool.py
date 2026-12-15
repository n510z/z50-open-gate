"""WI QEMU-only experiment. Provision a larger movie noise pyramid.

The 0x22 common pool ends at the exact end of a memory segment. Keep
that segment intact. Use only bytes released by S149 in layout 3.
"""
import struct

BASE = 0x10020000
COMMON = 0x11369b48
TABLES = (0x11369cbc, 0x11369e30, 0x11369fa4, 0x1136a118)
POOL = 0x22
OLD = (0xd98, 0xd46800, 0x351a00, 0, 0x87cb1400, 0x700)
# Reserve both plane tails independently, including a possible aligned gap.
SLOT = sum((size+1023) & ~1023 for size in (666*4512, 333*1504))
NEW = (0xd98, 4*SLOT, SLOT, 0, 0xb2c3e000, 0x700)
RUNTIME = 0xc1f1e9b4
LAB_Q = 704
LAB_BASE = 0xb3100000
LAB_QE = ((1050, LAB_Q, 4736), (525, LAB_Q // 2, 1584))


def layout_for(q):
    if q == LAB_Q:
        # S200, QEMU only. Native WI 10125aa4 and 10125dda emit these
        # pitches for 4200 columns. Both planes need independent padding.
        slot = sum((pitch * h + 1023) & ~1023 for _, h, pitch in LAB_QE)
        if LAB_BASE + 4 * slot > 0xb9811000:
            raise ValueError('Pyramid would overlap the 4096 preview pool')
        return (NEW[0], 4*slot, slot, 0, LAB_BASE, NEW[5])
    if q not in (666, 668, 670):
        raise ValueError('Unknown pyramid height')
    slot = sum((n+1023) & ~1023 for n in (4512*q, 1504*(q//2)))
    if NEW[4] != 0xb0364000+0x28da000 or NEW[4]+4*slot > 0xb987d000:
        raise ValueError('Outside S149 release')
    return (NEW[0], 4*slot, slot, 0, NEW[4], NEW[5])


def move_pyramid(data):
    """Call after the 1B/2D edits, before computing the EG CRC."""
    from s190_uhd import replace
    def words(address, count=1):
        return struct.unpack_from(f'<{count}I', data, address-BASE)

    if (words(0x1136a424, 6) != OLD or words(0x10125c50) != (OLD[2],) or
            words(0x10125c48) != (0xc261edbc,) or len(data)-2+BASE != 0x11e186e0):
        raise ValueError('Unexpected WI pool layout')
    # Non-preset live C2b may place encoder reference 1 after pool 1B.
    # With this experiment the same address belongs to the new pyramid.
    ref1 = (0xf5553400 + words(0x10293954)[0]) & 0xffffffff
    if ref1 != 0xf236b000 or ref1+3840*2560*3//2 > 0xf4575c00:
        raise ValueError('Encoder reference 1 must use the vacated stock region')
    # Append only to the disposable WI image. No writes to a device.
    addr = BASE + len(data)-2
    data[-2:-2] = struct.pack('<6I', *NEW)
    replace(data, COMMON+4*POOL, '<I', (0x1136a424,), (0,))
    for mode, table in enumerate(TABLES):
        replace(data, table+4*POOL, '<I', (0,), (addr if mode == 3 else 0x1136a424,))
    lo, hi = NEW[4], NEW[4]+NEW[1]
    if words(0x1136a0e8, 6)[4]+words(0x1136a0ec)[0] != lo or hi > 0xb987d000:
        raise ValueError('Pyramid is outside the S149 release')
    for table in (COMMON, TABLES[3]):
        for pid, ptr in enumerate(words(table, 0x51)):
            if ptr and pid != POOL:
                _, size, _, _, base, _ = words(ptr, 6)
                if base < hi and lo < base+size:
                    raise ValueError(f'Pyramid overlaps pool {pid:#x}')
    # RAM 0xc18dba88. Mark 34 as mode-dependent, require release before switch.
    replace(data, 0x11de909c, '<4I', (0,0,0,0), (1,0,0,0))
    # Load the actual slot in r1. r0 is overwritten at 10125bde.
    # ldr r1,[pc,#0x78]; ldr r1,[r1]; strd r1,r4,[sp,#8]
    replace(data, 0x10125bd6, '10s', (bytes.fromhex('1e48cde9020401461a48'),),
            (bytes.fromhex('1e490968cde902141a48'),))
    replace(data, 0x10125c50, '<I', (OLD[2],), (RUNTIME+12,))
    return dict(address=addr, base=lo, limit=hi, slot=SLOT, bytes=NEW[1])


def probe(words):
    """Record actual WI allocator state. A table patch alone proves nothing."""
    tag, = words(0xc261ef5c, 1)
    result = dict(runtime=words(RUNTIME, 8), tag=tag, region=None)
    if tag and (tag & 0xffff) < 10:
        ptr, = words(0xc1f210a8+4*(tag & 0xffff), 1)
        if 0x80000000 <= ptr <= 0xd0ffffe8 and not ptr & 3:
            result['region'] = words(ptr, 6)
    return result


def verified(probe, q=666):
    desc = layout_for(q)
    r, h = probe.get('runtime', ()), probe.get('region') or ()
    return (len(r) >= 8 and list(r[1:4]) == [desc[4], desc[1], desc[2]] and
            r[5] == 4 and r[7] == NEW[0] and probe.get('tag') and
            list(h[:5]) == [probe['tag'], desc[4], desc[1], desc[2], 4])
