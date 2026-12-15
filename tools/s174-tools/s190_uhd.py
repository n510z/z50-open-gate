# SPDX-License-Identifier: GPL-3.0-or-later
"""Disposable C2.60 WI QEMU inputs. No camera, USB or flash operation.

Reproduce the geometry of mv10/apps/live/c2.py b --rh 2688 --ch 2640
--h 2560 --start 26 --pyr 660. Use the same S149 pools as live_layout.py,
with the direct 40-slot count, without the WJ trampoline. This is a
boot-time experiment, not the hardware procedure (which applies in LV).
"""
import binascii
from hashlib import sha256
import struct

WI = '11e4ec2479de6061ac94127063c8c6be94179c89a8d85e17549bec7c0fddd180'
STOCK = '57e834fac8f921c18c99abe0b1469edbaca71cb1957794bb9f138bd223d30fc1'
BASE = 0x10020000
PRM, REQUEST, ISP = 0xd038c000, 0xd0395ec0, 0xc18fa850
ROW5 = (4000, 2268, 6, 8, 3976, 2236, 3976, 2236)
TALL = (4000, 2688, 6, 8, 3976, 2640, 3976, 2640)
# Historical 20261116-133844 take. Retain its original 567/284 pyramid.
Y4 = (4000, 2688, 6, 4, 3976, 2652, 3976, 2652)
# 20261116-134337: both IMP outputs use (10,8). ISP offY stays 8.
I8 = (4000, 2688, 6, 8, 3976, 2652, 3976, 2652)
# QEMU only. Aim at the centred 5568x3712 still reference with a
# two-column margin per edge. Keep the 3984 pitch and 3840 output.
WIDE = (4000, 2688, 5, 5, 3980, 2652, 3980, 2652)
# S197. Keep the ISP Y of S196. Only the IMP origin controls the visible top.
W4 = (4000,2688,5,8,3980,2652,3980,2652)
W2 = (4000,2688,5,8,3980,2656,3980,2656)
WIDE_LAB = 'lab-4096'
FIELD_LAB = 'lab-field'
FIELD = (4000,2688,3,8,3988,2660,3988,2660)
# S199. Shorten the Field window at the bottom only. Retain both pyramid
# heights so a different guard margin is the only change at 3840.
GUARD = (4000,2688,3,8,3988,2656,3988,2656)
GUARD_LAB, GUARD_4096 = 'lab-guard', 'lab-guard-4096'
GUARD_30 = 'lab-guard-30'
GUARD_4096M = 'lab-guard-4096m'
GUARD_4224M = 'lab-guard-4224m'
GUARD_4224 = 'lab-guard-4224'  # S229, same 4000-wide ISP as Guard
GUARD_4096P = 'lab-guard-4096p'  # S228: pitch 4096, offset 0, 36 slots
UHD_40 = 'lab-uhd-40'


def uhd_clock(profile, shadow30=False):
    """WI menu pair and exact MOV clock. The --uhd25 option predates Guard 30p."""
    if shadow30 and profile != SHADOW_MODE:
        raise ValueError('shadow30 requires a 4176 shadow layout')
    if profile == UHD_40:
        return (2, 4), (40, 1)
    return ((2, 4), (30000, 1001)) if profile == GUARD_30 or shadow30 else ((2, 5), (25, 1))


UPSCALED = (WIDE_LAB, GUARD_4096, GUARD_4096P)
FULL = (4200,2816,5,8,4180,2792,4180,2792)
EXACT = (4200,2816,3,8,4188,2792,4188,2792)
EXACT_MODE = 'lab-exact-4176'
RESERVE_MODE = 'lab-reserve-4176'
SHADOW_MODE = 'lab-shadow-4176'
FULL_MODES = {f'lab-full-{w}': (w,h) for w,h in
              ((4096,2736), (4128,2752), (4176,2784), (4224,2816))}
FULL_MODES[EXACT_MODE] = (4176,2784)
FULL_MODES[RESERVE_MODE] = (4176,2784)
FULL_MODES[SHADOW_MODE] = (4176,2784)
OUTPUTS = {GUARD_4096M:(4096,2688), GUARD_4224M:(4224,2816), GUARD_4224:(4224,2816), **FULL_MODES, **dict.fromkeys(UPSCALED,(4096,2736))}
LIVE_ROWS = {'c2-live-p666': I8, 'c2-live-w4': W4, 'c2-live-w2': W2, WIDE_LAB: W2,
             FIELD_LAB: FIELD, GUARD_LAB: GUARD, GUARD_4096: GUARD, GUARD_4096P: GUARD, GUARD_30: GUARD, GUARD_4224: GUARD, GUARD_4224M: GUARD, GUARD_4096M: GUARD,
             **dict.fromkeys(FULL_MODES,FULL), EXACT_MODE: EXACT, RESERVE_MODE: EXACT, SHADOW_MODE: EXACT}
BIG = ('c2-i4-p666','c2-wide-p666','c2-w4-p666',*LIVE_ROWS)
WIDER = ('c2-wide','c2-wide-p666','c2-w4-p666','c2-live-w4','c2-live-w2',WIDE_LAB)
PROFILES = ('control',UHD_40,'c2','c2-y4','c2-i8','c2-stock-pyr','c2-wide','c2-i4',*BIG)


def checked(path, expected):
    data = bytearray(path.read_bytes())
    if sha256(data).hexdigest() != expected:
        raise ValueError(f'Unexpected C2.60 input {path}')
    return data


def replace(image, address, fmt, old, new):
    offset = address - BASE
    if struct.unpack_from(fmt, image, offset) != old:
        raise ValueError(f'Unexpected original at {address:#x}')
    struct.pack_into(fmt, image, offset, *new)


def tall_geometry(data, row=TALL, stock_pyramid=False, *, imp_y=None, large=False):
    # S149 pool 2D shrinks to 24 units, freeing space for two 1B slots.
    replace(data, 0x1136a94c, '<6I', (104, 0x2e97d000, 0x18d9800, 30, 0x8af00000, 0x701),
            (104, 0x25464000, 0x18d9800, 24, 0x8af00000, 0x701))
    replace(data, 0x1136a0e8, '<6I', (104, 0x220b000, 0x1105800, 0, 0xf236ac00, 0x700),
            (104, 0x28da000, 0x146d000, 0, 0xb0364000, 0x700))
    for addr, old, new in (
        (0x100ae42c, 0x213cb929, 0x2128b929),
        (0x101247ac, 0xcfa440, 6000 * 2688),
        (0x10127224, 0x84220280, 0x84222210),
        (0x10127690, 0xc6cc00, (3984 * 2580 * 3 // 2 + 1023) & ~1023),
        (0x10293954, 0xbdd800, (0xf236b000 - 0xf5553400) & 0xffffffff),
    ):
        replace(data, addr, '<I', (old,), (new,))
    cw, ch = row[4:6]
    sizes = {(3980, 2240): (cw+4, ch+4), (3976, 2236): (cw, ch),
             (3980, 1120): (cw+4, (ch+4)//2), (3984, 2176): (3984, 2576)}
    if row == I8 or imp_y is not None:
        # c2.py --impy changes exactly the five IMP origins, leaving
        # the other three (10,14) pairs in the geometry table alone.
        for addr in range(0x113694a8, 0x113694bc, 4):
            x = 4 if row in (FIELD, GUARD) else 8 if row in (W4, W2) else 10
            replace(data, addr, '<2H', (10, 14), (x, 8 if imp_y is None else imp_y))
    if row == WIDE:
        # Two guard pixels on each side before the final crop.
        sizes[10, 14] = (2*row[2]-2, 2*row[3]-2)
        if cw+4 > 3984 or ch+4 > 2688:
            raise ValueError('IMP allocation too small')
    count = 0
    for addr in range(0x1136941c + 0x78, 0x1136941c + 0x140, 4):
        pair = struct.unpack_from('<2H', data, addr - BASE)
        if pair in sizes:
            replace(data, addr, '<2H', pair, sizes[pair])
            count += 1
    if count != (31 if row == WIDE else 23):
        raise ValueError(f'C2 geometry changed {count} pairs')
    if (row in (Y4, I8) or stock_pyramid) and not large:
        return
    q = 670 if row in (FIELD, GUARD) else 668 if row == W2 else 666 if large else 660
    for k in range(5):
        replace(data, 0x113690e8 + 4*k, '<2H', (1000, 567), (1000, q))
        replace(data, 0x11369160 + 4*k, '<2H', (500, 284), (500, q//2))


def lab4096(data, page, row=W2, width=4096):
    """Disposable QEMU experiment only. Preserve the selected ISP and IMP.

    Input pitch keeps 128 bytes before and 16 bytes after the visible row.
    The native code aligns chroma to 256 and ring slots to 1024.
    """
    # Thumb MOVW pitch/height and CMP.W at the three STOP branches.
    height, count, pitch_op, rows_op, cmp_w, cmp_h = {
        4096: (2736,35,'41f29000','40f6c022','805f','2b6f'),
        4128: (2752,35,'41f2b000','40f6d022','815f','2c6f'),
        4176: (2784,34,'41f2e000','40f6f022',None,'2e6f'),
        4224: (2816,33,'41f21010','40f61032','845f','306f'),
    }[width]
    pitch = width + 144
    plane = pitch * (height + 20)
    slot = (((plane + 255) & ~255) + plane // 2 + 1023) & ~1023
    if slot * count > 0x25464000:
        raise ValueError('Ring exceeds pool 2D')
    replace(data, 0x1012721c, '4s', (bytes.fromhex('40f69070'),), (bytes.fromhex(pitch_op),))
    replace(data, 0x10127222, '4s', (bytes.fromhex('40f61022'),), (bytes.fromhex(rows_op),))
    replace(data, 0x10127690, '<I', (0xeb4400,), (slot,))
    replace(data, 0x100ae42e, '<H', (0x2128,), (0x2100 | count,))
    for off in (0xd0, 0xd4):
        replace(data, 0x1136941c + off, '<2H', (3984, 2576), (pitch, height+16))
    # Classify the recording as UHD at STOP. Keep the original stock
    # NCVW generation after the PRM1 transition. The first run without
    # these edits selected FHD. Reserve two full frames even if 2E is
    # requested before the transition, within the released S149 area.
    if width == 4176:
        # 4176 cannot fit a modified Thumb immediate. Both 1920 checks
        # jump to the same default as other non-1280 widths. Reuse their
        # space for MOVW + CMP and restore scratch regs without writing flags.
        replace(data,0x100b2e42,'16s',(bytes.fromhex('b0f5706fb146a04606d0b0f5f06f3fd0'),),
                (bytes.fromhex('41f25004a0423c46b146a04604d000bf'),))
        replace(data,0x100b2f56,'12s',(bytes.fromhex('b1f5f06f02d0b1f5706f01d0'),),
                (bytes.fromhex('41f25006b142264602d000bf'),))
    else:
        for addr, old, new in ((0x100b2e42, 'b0f5706f','b0f5'+cmp_w),
                               (0x100b2f5c, 'b1f5706f','b1f5'+cmp_w)):
            replace(data,addr,'4s',(bytes.fromhex(old),),(bytes.fromhex(new),))
    replace(data,0x100b2e5c,'4s',(bytes.fromhex('b0f5076f'),),(bytes.fromhex('b0f5'+cmp_h),))
    secondary = (width*height*3//2+2047)&~2047
    replace(data,0x1136a964,'<6I',(104,0x1fa4000,0xfd2000,0,0xb987d000,0x700),
            (104,2*secondary,secondary,0,0xbb821000-2*secondary,0x700))
    struct.pack_into('<4H', page, 0x400, width, height, width, height)
    struct.pack_into('<2I', page, 0xbe0, width, height)
    return dict(pitch=pitch, offset=128, slot=slot, slots=count, scaled_from=list(row[4:6]),
                camera_verified=False, reference_capacity_verified=False)


def lab_s228_4096p(data, page):
    """QEMU twin of the S228 camera step 4096p (s228_wide.py): applied on top
    of lab-guard. Pitch 4096 with x origin 0, plane 2752, slot 16 932 864,
    36 slots, STOP source class via 0x100B2F54 only (the copy check at
    0x100B2E3A stays stock), PRM 4096x2736. Pool 46 is left as on camera."""
    for addr, old, new in (
        (0x100ae42c, '29b92821', '29b92421'),
        (0x1012721c, '40f69070', '41f20000'),
        (0x10127218, '8021e184', '0021e184'),
        (0x10127224, '10222284', 'c0222284'),
        (0x10127690, '0044eb00', '00600201'),
        (0x100b2f54, '09d0b1f5f06f02d0b1f5706f01d00470', '09d0b1f5805f04d0b1f5706f01d00470'),
    ):
        replace(data, addr, f'{len(old)//2}s', (bytes.fromhex(old),), (bytes.fromhex(new),))
    for off in (0xd0, 0xd4):
        replace(data, 0x1136941c + off, '<2H', (3984, 2576), (4096, 2752))
    struct.pack_into('<4H', page, 0x400, 4096, 2736, 4096, 2736)
    struct.pack_into('<2I', page, 0xbe0, 4096, 2736)
    return dict(pitch=4096, offset=0, slot=16932864, slots=36, scaled_from=[3988, 2656],
                camera_step='s228 4096p', camera_verified=False)


def lab_s229(data, page, mode256=False):
    # The camera stages these fields in RAM. Apply only to the temporary
    # guard guest, retaining the stock STOP copy class and the 3840 test.
    width, height, count = (4096,2688,36) if mode256 else (4224,2816,33)
    pitch = width+144
    y = pitch * (height + 20)
    slot = (((y + 255) & ~255) + y//2 + 1023) & ~1023
    if slot != (17223680 if mode256 else 18582528) or slot * count > 0x25464000 or 2*y > 0x17bb000:
        raise ValueError('S229 capacity')
    for a, old, new in (
        (0x100ae42c, '29b92821', '29b92421' if mode256 else '29b92121'),
        (0x1012721c, '40f69070', '41f29000' if mode256 else '41f21010'),
        (0x10127224, '10222284', '90222284' if mode256 else '10322284'),
        (0x100b2f54, '09d0b1f5f06f02d0b1f5706f01d00470', '09d0b1f5805f04d0b1f5706f01d00470' if mode256 else '09d0b1f5845f04d0b1f5706f01d00470'),
    ):
        replace(data, a, f'{len(old)//2}s', (bytes.fromhex(old),), (bytes.fromhex(new),))
    replace(data, 0x10127690, '<I', (0xeb4400,), (slot,))
    for addr in (0x113694ec,0x113694f0):
        replace(data, addr, '<2H', (3984,2576), (pitch,height+16))
    replace(data, 0x1136a964, '<6I', (104,0x1fa4000,0xfd2000,0,0xb987d000,0x700),
            (104,0x3000000,0x1800000,0,0xb8821000,0x700))
    # Same 3840 marker as the verified S210 camera recording, not 4224.
    row = (0x08700c90,25000,1000,0,0xc0001,180000000,150000000)
    replace(data, 0x10645a04, '<7I', row, (0x08700f00,*row[1:]))
    struct.pack_into('<4H',page,0x400,width,height,width,height)
    struct.pack_into('<2I',page,0xbe0,width,height)
    struct.pack_into('<3I',page,0xa00,72000000,60000000,0)
    return dict(pitch=pitch, offset=128, slot=slot, slots=count, scaled_from=[3988,2656],
                camera_verified=False, physical_frect_simulated=False)


def parameters(stock):
    page = bytearray(4096)
    struct.pack_into('<II3H', page, 0, 0x314d5250, 15, 6000, 4000, 2688)
    for addr, offset, n in ((0x1136d14c, 0x100, 0x178), (0x1136e0c8, 0x300, 0x94)):
        page[offset:offset+n] = stock[addr-BASE:addr-BASE+n]
    if (page[0x37a], page[0x37e]) != (7, 5):
        raise ValueError('T2 ratio')
    for off, value in ((0x100, 3780), (0x316, 3780), (0x36c, 2688)):
        struct.pack_into('<H', page, off, value)
    struct.pack_into('<4H', page, 0x400, 3840, 2560, 3840, 2560)
    struct.pack_into('<2I', page, 0xbe0, 3840, 2560)
    struct.pack_into('<I', page, 0x900, 4)
    for k, value in enumerate(struct.pack('<2H', 26, 3780)):
        struct.pack_into('<4H', page, 0x904 + 8*k, 0, 13+k, value, 0)
    return page


def write_ram(remote, addr, data):
    for off in range(0, len(data), 128):
        part = data[off:off+128]
        if (remote.command(f'M{addr+off:x},{len(part):x}:{part.hex()}') != 'OK' or
                remote.memory(addr+off, len(part)) != part):
            raise RuntimeError(f'QEMU RAM verification failed at {addr+off:#x}')


class Fixture:
    def __init__(self, root, source, work, profile, *, keep_tail=False, shadow30=False, grid20=False, uhd_grid=None, width_control=None):
        if uhd_grid is not None and (profile != UHD_40 or not keep_tail or grid20 or shadow30):
            raise ValueError('UHD grid requires a disposable UHD40 keep-tail guest')
        if shadow30 and not keep_tail:
            raise ValueError('shadow30 requires keep_tail')
        if keep_tail and profile not in (UHD_40,SHADOW_MODE):
            raise ValueError('keep_tail requires a supported disposable guest')
        if profile not in PROFILES:
            raise ValueError(profile)
        data = checked(source, WI)
        menu, clock = uhd_clock(profile, shadow30)
        replace(data, 0x11324248, '<4I', (1, 2, 0, 0), (*menu, 0, 0))
        self.page = None
        self.info = dict(profile=profile, source_sha256=WI)
        if shadow30:
            self.info['shadow30'] = True
        if profile in (GUARD_30,UHD_40) or shadow30:
            self.info.update(menu=menu, video_clock=clock)
        if profile == UHD_40:
            from s205_40 import patch_guest
            data = patch_guest(data)
            if keep_tail:
                from s213_guest import keep_partial
                keep_partial(data)
                self.info['keep_tail'] = True
        if profile not in ('control',UHD_40):
            self.row = {'c2-y4': Y4, 'c2-i8': I8, 'c2-wide': WIDE}.get(profile, TALL)
            large = profile in BIG
            imp_y = 4 if profile in ('c2-i4', 'c2-i4-p666','c2-live-p666') else None
            if large:
                self.row = LIVE_ROWS.get(profile, WIDE if profile in WIDER else I8)
                if self.row in (FULL, EXACT):
                    self.row = W2  # expand the complete W2 geometry below
                if self.row in (W4, W2, FIELD, GUARD):
                    imp_y = 4 if self.row == W4 else 2
                    self.info.update(imp_x=4 if self.row in (FIELD, GUARD) else 8, experimental=True,
                                     photo_alignment_verified=False)
            stock_pyramid = profile in ('c2-y4', 'c2-i8', 'c2-stock-pyr')
            if self.row == WIDE:
                self.info.update(experimental=True, photo_alignment_verified=False,
                                 pyramid_shortfall_rows=max(0,self.row[5] - 4*(666 if large else 660)))
            self.info.update(isp_row=self.row, pyramid=(567, 284) if stock_pyramid else (660, 330))
            tall_geometry(data, self.row, stock_pyramid, imp_y=imp_y, large=large)
            if profile == 'c2-w4-p666':
                # Keep all WIDE settings except the five IMP origins.
                imp_y = 4
                for addr in range(0x113694a8,0x113694bc,4):
                    replace(data,addr,'<2H',(8,8),(8,4))
            if imp_y is not None:
                self.info.update(experimental=True, imp_y=imp_y, photo_alignment_verified=False)
            if profile in LIVE_ROWS:
                from s193_pool import layout_for
                q = 670 if self.row in (FIELD, GUARD) else 668 if self.row == W2 else 666
                desc = layout_for(q)
                self.info.update(pyramid=(q,q//2),pool34=dict(base=desc[4],slot=desc[2],bytes=desc[1]))
            elif large:
                from s193_pool import move_pyramid
                self.info.update(pyramid=(666, 333), pool34=move_pyramid(data))
            self.page = parameters(checked(root/'emulator/firmware/extracted/z50-eg-stock.bin', STOCK))
            if profile in FULL_MODES:
                from s200_input import expand
                self.info.update(expand(data,self.page,exact=LIVE_ROWS[profile]==EXACT))
                self.row = LIVE_ROWS[profile]
                if self.info['isp_row'] != self.row:
                    raise ValueError('Expanded WI row mismatch')
                desc = layout_for(704)
                self.info['pool34'] = dict(base=desc[4],slot=desc[2],bytes=desc[1])
            if profile in (GUARD_4224, GUARD_4224M, GUARD_4096M):
                self.info['output_experiment'] = lab_s229(data,self.page,profile==GUARD_4096M)
                if profile in (GUARD_4224M, GUARD_4096M):
                    from s229_frect import guest
                    self.info['movie_width_fields'] = guest(data,self.info['output_experiment']['pitch'])
            elif profile == GUARD_4096P:
                self.info['output_experiment'] = lab_s228_4096p(data, self.page)
            elif profile in OUTPUTS and OUTPUTS[profile][0] > 3840:
                self.info['output_experiment'] = lab4096(data, self.page, self.row, OUTPUTS[profile][0])
            if profile in (RESERVE_MODE, SHADOW_MODE):
                # S203. Guest only. Permit a full-height UV plane even if
                # the preview constructor runs before split STOP.
                w, h = OUTPUTS[profile]
                slot = (w*h*2 + 2047) & ~2047
                start = 0xbb821000 - 2*slot
                pyramid = self.info['pool34']
                if start < pyramid['base'] + pyramid['bytes']:
                    raise ValueError('Secondary overlaps the pyramid')
                replace(data, 0x1136a964, '<6I', (104,0x2144000,0x10a2000,0,0xb96dd000,0x700),
                        (104,2*slot,slot,0,start,0x700))
                self.info['full_uv_reserve'] = dict(slot=slot,start=start,margin=slot-w*h*2)
            self.info.update(stock_sha256=STOCK, prm_sha256=sha256(self.page).hexdigest())
        if keep_tail and profile == SHADOW_MODE:
            from s214_stop import prepare
            prepare(data)
            self.info.update(og_stop=True,keep_tail=True)
        data[-2:] = binascii.crc_hqx(data[:-2], 0).to_bytes(2, 'big')
        if grid20:
            from s216_jobs import extend_fifo
            self.info['grid20'] = extend_fifo(data)
        if uhd_grid is not None:
            from s216_jobs import extend_fifo
            self.info['uhd_grid'] = extend_fifo(data, uhd_limit=uhd_grid)
        if width_control is not None:
            from s224_guest import resize
            resize(data, self.page, self.info, width_control)
        self.path = work/'uhd25.lab'
        self.path.write_bytes(data)
        self.info.update(lab_sha256=sha256(data).hexdigest())

    def disarm(self, remote, event):
        # QEMU uses direct EG table edits for GEO/PYR/ref1. Leave these
        # in the disposable image and only restore the preview inputs.
        frame = 0x101247ac
        if (self.info['profile'] not in LIVE_ROWS or 'disarmed' in self.info
                or event['mode'] != 16 or event['prep'] != 3 or event['row5'] != LIVE_ROWS[self.info['profile']]
                or event['prm_magic'] != 0x314d5250
                or remote.memory(frame, 4) != struct.pack('<I', self.info.get('raw_size',6000*2688))):
            raise ValueError('S196 expected active C2b 666')
        write_ram(remote, ISP, struct.pack('<8I', *ROW5))
        write_ram(remote, frame, struct.pack('<I', 6000*2268))
        write_ram(remote, PRM, bytes(4))
        self.info['disarmed'] = dict(t=event['t'], hits=event['prm_hits'])

    def observe(self, remote, event):
        def words(addr, n):
            return struct.unpack(f'<{n}I', remote.memory(addr, 4*n))

        event.update(movie_ui=words(0xc24e96fc, 4), og=words(REQUEST, 2), row5=words(ISP, 8))
        if self.page is None:
            return
        if self.info.get('split_stop'):
            event['prm_magic'] = words(PRM, 1)[0]
        event['prm_hits'] = words(PRM + 0x14, 4)
        if self.info['profile'] in LIVE_ROWS:
            from s195_switch import prepare_guest, snapshot, valid
            if self.info['profile']==SHADOW_MODE:
                from s204_shadow import observe
                observe(remote, words, event, self.info)
                if event['mode']!=2:
                    return
            else:
                if event.get('name')=='pool_switch' and 'before_switch' not in self.info:
                    prepare_guest(remote,words,self.info)
                if event['mode']==25 and event['prep']==0 and event['ready']==3:
                    key = 'after_stop' if 'allocator' in self.info else 'before_rec'
                    if key not in self.info:
                        snap = self.info[key] = snapshot(words)
                        if not valid(snap,True,q=self.info['pyramid'][0]):
                            raise ValueError(f'Live pool not confirmed {snap}')
        if ('pool34' in self.info and event['mode'] == 16 and event.get('prep') == 3
                and 'allocator' not in self.info):
            from s193_pool import probe, verified
            snap = probe(words)
            self.info['last_allocator'] = snap
            if verified(snap, self.info['pyramid'][0]):
                self.info['allocator'] = snap
        if event['mode'] != 2 or 'requested_at' in self.info:
            return
        if event['row5'] != ROW5 or any(event['og']):
            raise ValueError('Unexpected QEMU ISP row or OGT1 before request')
        if self.info.get('mov_4176'):
            # WI checks 3840 before it will apply the PRM output dimensions.
            # Only the disposable guest's 25p descriptor is affected.
            ntsc = self.info.get('shadow30',False)
            addr = 0x106459cc if ntsc else 0x10645a04
            rate_fields = (30000,1001,0,0xf0001) if ntsc else (25000,1000,0,0xc0001)
            if (self.info['profile'] != SHADOW_MODE or
                    struct.unpack_from('<2I', self.page, 0xbe0) != (4176, self.info.get('width_control',2784)) or
                    words(addr, 7) != (0x08700c90, *rate_fields, 180000000, 150000000)):
                raise ValueError('Unexpected MOV row or output dimensions')
            write_ram(remote, addr, struct.pack('<H', 3840))
            self.info['mov_row'] = words(addr, 7)
        write_ram(remote, PRM, bytes(4))
        write_ram(remote, PRM + 4, self.page[4:])
        write_ram(remote, ISP, struct.pack('<8I', *self.row))
        write_ram(remote, PRM, self.page[:4])
        # Guest must latch ACT itself. Do not write REQUEST+4.
        write_ram(remote, REQUEST, b'OGT1')
        self.info['requested_at'] = event['t']
