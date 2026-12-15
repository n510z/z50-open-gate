#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""mp4build.py — ПРОТОТИП У3: файл видео с ЗАДАННОЙ геометрией + независимая проверка.

Зачем: «эмулятор-рекордер» должен выдать файл, у которого размеры, SPS, уровень, pasp и частота равны плану,
а не тому, что вышло случайно. Критерии — a2b-opengate/notes/OPEN-GATE-PLAN-RU.md §7:
  «tkhd/stsd = план, SPS … макроблоков без обрезки, level_idc 51, pasp 1:1, 24000/1001 или 25 к/с;
   число кадров = stsz, длительность = кадры / частота» и «декодировать поток (PyAV), 0 ошибок,
   без повторов и пропусков».

Режимы:
  build    синтетические кадры -> MP4/MOV (libx264 через PyAV) + JSON-план рядом
  verify   разбор боксов ISO-BMFF СВОИМ парсером (tkhd, mdhd, stts, stsz, stsd/avc1/avcC/SPS, pasp)
           + декодирование PyAV + проверка номеров кадров (штрих-код в кадре) + поиск чёрных полос

Кадр: 8 цветных полос, вертикальный рамп, сетка, бегущий маркер и 12-битный ШТРИХ-КОД номера кадра —
по нему проверка ловит повторы и пропуски. Источник кадров СИНТЕТИЧЕСКИЙ; это не модель кодера Nikon.

Примеры:
  python -I mp4build.py build --size 3840x2560 --fps 24000/1001 --frames 24 --level 51 --container mov --out x.mov
  python -I mp4build.py verify --file x.mov --plan x.json --expect-aspect 3:2 --no-bars
  python -I mp4build.py selftest --out-dir C:/Users/admin/AppData/Local/Temp/a2emu/mp4
"""
import argparse
import json
import math
import struct
import sys
import time
from fractions import Fraction
from pathlib import Path

import av
import numpy as np
from av.video.frame import VideoFrame

BARS = np.array([[191, 191, 191], [191, 191, 0], [0, 191, 191], [0, 191, 0],
                 [191, 0, 191], [191, 0, 0], [0, 0, 191], [20, 20, 20]], dtype=np.float64)
CODE_BITS = 12


def parse_size(text):
    w, h = text.lower().split('x')
    return int(w), int(h)


def parse_ratio(text):
    a, b = text.replace(':', '/').split('/')
    return Fraction(int(a), int(b))


def make_frame(w, h, index, pillar=False):
    """Тестовый кадр. pillar=True — содержимое 3:2 вписано в кадр с чёрными полями по бокам (для контроля)."""
    xs = np.arange(w)
    ramp = 0.35 + 0.65 * np.arange(h)[:, None] / max(1, h - 1)
    img = np.clip(BARS[np.minimum(xs * len(BARS) // w, len(BARS) - 1)][None, :, :] * ramp[:, :, None], 0, 255)
    xx, yy = np.meshgrid(xs, np.arange(h))
    img[(xx % 200) < 2] *= 0.45                         # сетка
    img[(yy % 200) < 2] *= 0.45
    mx = (index * 37) % max(1, w - 120)                  # бегущий маркер
    img[h // 2 - 40:h // 2 + 40, mx:mx + 120] = 255
    cell = max(12, min(w, h) // 24)                      # штрих-код номера кадра: 12 бит
    for bit in range(CODE_BITS):
        if (index >> (CODE_BITS - 1 - bit)) & 1:
            img[2 * cell:3 * cell, (1 + bit) * cell:(2 + bit) * cell] = 255
    if pillar:
        cw = h * 3 // 2
        side = (w - cw) // 2
        img[:, :side] = 0
        img[:, side + cw:] = 0
        img = img.copy()
        img[:, side:side + cw] = img[:, side:side + cw]
    b = max(4, min(w, h) // 240)
    img[:b] = 255
    img[-b:] = 255
    if not pillar:
        img[:, :b] = 255
        img[:, -b:] = 255
    return np.rint(img).astype(np.uint8)


def cmd_build(a):
    w, h = a.size
    fps = a.fps
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    opts = {}
    if a.faststart:
        opts['movflags'] = '+faststart'
    t0 = time.time()
    container = av.open(str(out), 'w', format='mov' if a.container == 'mov' else 'mp4', options=opts)
    stream = container.add_stream('libx264', rate=fps)
    stream.width, stream.height, stream.pix_fmt = w, h, 'yuv420p'
    stream.time_base = 1 / fps
    stream.options = {'preset': a.preset, 'crf': str(a.crf), 'level': str(a.level),
                      'g': str(a.gop), 'bf': '0', 'scenecut': '0', 'threads': str(a.threads)}
    if a.profile == 'high':
        # x264 пишет profile_idc 100 (High) только при включённых CABAC и 8x8dct; опция «profile» на SPS не влияет
        # (проверено: ultrafast -> 66 Constrained Baseline; fast/veryfast -> 100; ultrafast+cabac+8x8dct -> 100).
        stream.options.update(cabac='1', **{'8x8dct': '1'})
    if a.pasp != 1:
        stream.sample_aspect_ratio = a.pasp                 # libavformat пишет бокс pasp
    for i in range(a.frames):
        for pkt in stream.encode(VideoFrame.from_ndarray(make_frame(w, h, i, a.pillar), format='rgb24')):
            container.mux(pkt)
    for pkt in stream.encode(None):
        container.mux(pkt)
    container.close()
    plan = dict(file=str(out.resolve()), size=[w, h], fps=[fps.numerator, fps.denominator], frames=a.frames,
                level_idc=a.level, profile=a.profile, pasp=[a.pasp.numerator, a.pasp.denominator],
                container=a.container, faststart=a.faststart, gop=a.gop, crf=a.crf, preset=a.preset,
                pillar=a.pillar, source='synthetic test pattern', barcode_bits=CODE_BITS,
                build_seconds=round(time.time() - t0, 2), bytes=out.stat().st_size)
    Path(a.plan).write_text(json.dumps(plan, indent=1), encoding='utf-8')
    print(json.dumps({k: plan[k] for k in ('file', 'size', 'fps', 'frames', 'level_idc', 'pasp', 'build_seconds', 'bytes')}))
    return 0


# ---------------------------------------------------------------- разбор ISO-BMFF
def iter_boxes(data, start, end):
    pos = start
    while pos + 8 <= end:
        size, typ = struct.unpack_from('>I4s', data, pos)
        hdr = 8
        if size == 1:
            size = struct.unpack_from('>Q', data, pos + 8)[0]
            hdr = 16
        elif size == 0:
            size = end - pos
        if size < hdr or pos + size > end:
            break
        yield typ, pos + hdr, pos + size
        pos += size


def child(data, start, end, typ):
    for t, s, e in iter_boxes(data, start, end):
        if t == typ:
            return s, e
    return None


def parse_sps(nal):
    """SPS (без старт-кода) -> словарь полей, нужных для проверки геометрии."""
    body = np.frombuffer(nal[1:], dtype=np.uint8)
    keep = np.ones(len(body), bool)
    zeros = 0
    for i, v in enumerate(body):                          # emulation prevention
        if zeros >= 2 and v == 3:
            keep[i] = False
            zeros = 0
            continue
        zeros = zeros + 1 if v == 0 else 0
    rbsp = body[keep]
    bits = np.unpackbits(rbsp)
    pos = 0

    def u(n):
        nonlocal pos
        v = int(''.join('1' if b else '0' for b in bits[pos:pos + n]), 2) if n else 0
        pos += n
        return v

    def ue():
        nonlocal pos
        n = 0
        while pos < len(bits) and bits[pos] == 0:
            n += 1
            pos += 1
        pos += 1
        return (1 << n) - 1 + (u(n) if n else 0)

    s = dict(nal_type=nal[0] & 0x1F, profile_idc=u(8), constraint=u(6), reserved=u(2), level_idc=u(8), sps_id=ue())
    s['chroma_format_idc'] = 1
    if s['profile_idc'] in (100, 110, 122, 244, 44, 83, 86, 118, 128, 138, 139, 134, 135):
        s['chroma_format_idc'] = ue()
        if s['chroma_format_idc'] == 3:
            u(1)
        s['bit_depth_luma'] = 8 + ue()
        s['bit_depth_chroma'] = 8 + ue()
        u(1)
        s['scaling_matrix'] = u(1)
        if s['scaling_matrix']:
            raise ValueError('scaling list parsing not implemented')
    ue()
    poc = ue()
    if poc == 0:
        ue()
    elif poc == 1:
        u(1)
        ue()
        ue()
        for _ in range(ue()):
            ue()
    ue()
    u(1)
    w_mbs = ue() + 1
    h_map = ue() + 1
    frame_mbs_only = u(1)
    if not frame_mbs_only:
        u(1)
    u(1)
    s.update(width_mbs=w_mbs, height_map_units=h_map, frame_mbs_only=frame_mbs_only,
             coded_size=[w_mbs * 16, (2 - frame_mbs_only) * h_map * 16])
    crop = [0, 0, 0, 0]
    if u(1):
        crop = [ue(), ue(), ue(), ue()]
    cx = 1 if s['chroma_format_idc'] in (0, 3) else 2
    cy = (2 - frame_mbs_only) * (2 if s['chroma_format_idc'] == 1 else 1)
    s.update(crop_units=crop, crop_left=crop[0] * cx, crop_right=crop[1] * cx, crop_top=crop[2] * cy, crop_bottom=crop[3] * cy,
             display_size=[s['coded_size'][0] - (crop[0] + crop[1]) * cx, s['coded_size'][1] - (crop[2] + crop[3]) * cy])
    s['vui_present'] = u(1)
    return s


def parse_file(path):
    data = Path(path).read_bytes()
    top = [t.decode('latin1').strip() for t, _, _ in iter_boxes(data, 0, len(data))]
    r = dict(top_order=top, boxes={}, checks={}, ok=True)

    def need(name, res):
        if res is None:
            r['checks'][name] = 'MISSING'
            r['ok'] = False
        return res

    moov = need('moov', child(data, 0, len(data), b'moov'))
    if not moov:
        return r
    trak = need('trak', child(data, moov[0], moov[1], b'trak'))
    if not trak:
        return r
    tkhd = need('tkhd', child(data, trak[0], trak[1], b'tkhd'))
    mdia = need('mdia', child(data, trak[0], trak[1], b'mdia'))
    if not (tkhd and mdia):
        return r
    p = data[tkhd[0]:tkhd[1]]
    ver = p[0]
    off = 4
    if ver == 0:
        off += 4 + 4 + 4 + 4 + 4                                # creation, modification, track_ID, reserved, duration
    else:
        off += 8 + 8 + 4 + 4 + 8
    off += 8 + 2 + 2 + 2 + 2                                    # reserved, layer, alternate_group, volume, reserved
    off += 36                                                   # matrix
    r['tkhd'] = dict(version=ver, width=struct.unpack_from('>I', p, off)[0] / 65536.0,
                     height=struct.unpack_from('>I', p, off + 4)[0] / 65536.0)
    mdhd = need('mdhd', child(data, mdia[0], mdia[1], b'mdhd'))
    if not mdhd:
        return r
    p = data[mdhd[0]:mdhd[1]]
    ver = p[0]
    if ver == 0:
        timescale, duration = struct.unpack_from('>II', p, 12)
    else:
        timescale, duration = struct.unpack_from('>IQ', p, 20)
    r['mdhd'] = dict(timescale=timescale, duration=duration)
    minf = need('minf', child(data, mdia[0], mdia[1], b'minf'))
    stbl = need('stbl', child(data, minf[0], minf[1], b'stbl')) if minf else None
    if not stbl:
        return r
    stts = need('stts', child(data, stbl[0], stbl[1], b'stts'))
    p = data[stts[0]:stts[1]]
    n = struct.unpack_from('>I', p, 4)[0]
    r['stts'] = [dict(count=struct.unpack_from('>I', p, 8 + 8 * i)[0], delta=struct.unpack_from('>I', p, 12 + 8 * i)[0]) for i in range(n)]
    stsz = need('stsz', child(data, stbl[0], stbl[1], b'stsz'))
    p = data[stsz[0]:stsz[1]]
    fixed, count = struct.unpack_from('>II', p, 4)
    r['stsz'] = dict(sample_size=fixed, count=count, sizes=[struct.unpack_from('>I', p, 12 + 4 * i)[0] for i in range(count)])
    stco = child(data, stbl[0], stbl[1], b'stco') or child(data, stbl[0], stbl[1], b'co64')
    r['chunk_offsets'] = 0 if not stco else struct.unpack_from('>I', data, stco[0] + 4)[0]
    stsd = need('stsd', child(data, stbl[0], stbl[1], b'stsd'))
    if not stsd:
        return r
    entries = []
    for t, s, e in iter_boxes(data, stsd[0] + 8, stsd[1]):
        ent = dict(type=t.decode('latin1'), width=struct.unpack_from('>H', data, s + 24)[0],
                   height=struct.unpack_from('>H', data, s + 26)[0], children=[])
        for ct, cs, ce in iter_boxes(data, s + 78, e):
            ent['children'].append(ct.decode('latin1'))
            if ct == b'pasp':
                hs, vs = struct.unpack_from('>II', data, cs)
                ent['pasp'] = [hs, vs]
            if ct == b'avcC':
                q = data[cs:ce]
                sps_n = q[5] & 0x1F
                pos = 6
                sps = []
                for _ in range(sps_n):
                    ln = struct.unpack_from('>H', q, pos)[0]
                    sps.append(q[pos + 2:pos + 2 + ln])
                    pos += 2 + ln
                ent['avcC'] = dict(profile=q[1], level=q[3], sps=[parse_sps(x) for x in sps])
        entries.append(ent)
    r['stsd'] = entries
    return r


def read_barcode(frame, w, h):
    cell = max(12, min(w, h) // 24)
    arr = frame.to_ndarray(format='gray')
    v = 0
    for bit in range(CODE_BITS):
        c = arr[2 * cell + cell // 2, (1 + bit) * cell + cell // 2]
        v = (v << 1) | (1 if c > 128 else 0)
    return v


def cmd_verify(a):
    plan = json.loads(Path(a.plan).read_text(encoding='utf-8')) if a.plan else {}
    rep = dict(file=str(Path(a.file).resolve()), checks={}, passed=True)

    def chk(name, ok, **kw):
        rep['checks'][name] = dict(ok=bool(ok), **kw)
        if not ok:
            rep['passed'] = False

    info = parse_file(a.file)
    rep['top_order'] = info['top_order']
    rep.update(tkhd=info.get('tkhd'), mdhd=info.get('mdhd'), stts=info.get('stts'), stsz_count=(info.get('stsz') or {}).get('count'),
               chunk_offsets=info.get('chunk_offsets'), stsd=info.get('stsd'))
    chk('boxes_parsed', info['ok'])
    w, h = (plan.get('size') if plan else list(parse_size(a.expect))) if (plan or a.expect) else (None, None)
    ent = (info.get('stsd') or [{}])[0]
    if w:
        chk('tkhd_equals_plan', abs(info['tkhd']['width'] - w) < 0.01 and abs(info['tkhd']['height'] - h) < 0.01,
            tkhd=[info['tkhd']['width'], info['tkhd']['height']], plan=[w, h])
        chk('stsd_equals_plan', ent.get('width') == w and ent.get('height') == h, stsd=[ent.get('width'), ent.get('height')])
    sps = (ent.get('avcC') or {}).get('sps', [{}])[0]
    rep['sps'] = sps
    if w and sps:
        chk('sps_coded_size', sps['coded_size'] == [((w + 15) // 16) * 16, ((h + 15) // 16) * 16], coded=sps['coded_size'],
            plan=[w, h])
        if w % 16 == 0 and h % 16 == 0:
            chk('sps_no_crop', not any(sps['crop_units']), crop=sps['crop_units'])
        chk('sps_display_size', sps['display_size'] == [w, h], display=sps['display_size'], crop=sps['crop_units'])
    if plan.get('level_idc') and sps:
        chk('level_idc', sps.get('level_idc') == plan['level_idc'], sps=sps.get('level_idc'), avcC=ent['avcC']['level'], plan=plan['level_idc'])
        want_profile = {'high': 100, 'baseline': 66, 'main': 77}.get(plan.get('profile'))
        if want_profile:
            chk('sps_profile', sps.get('profile_idc') == want_profile, sps=sps.get('profile_idc'),
                avcC=ent['avcC'].get('profile'), plan=plan['profile'])
    pasp = ent.get('pasp', [1, 1])
    rep['pasp'] = pasp
    if plan.get('pasp'):
        chk('pasp', pasp == plan['pasp'], file=pasp, plan=plan['pasp'])
    fps = Fraction(*plan['fps']) if plan else a.expect_fps
    stts = info.get('stts') or []
    ts = info['mdhd']['timescale']
    if fps:
        chk('constant_frame_rate', len(stts) == 1, stts=stts)
        if stts:
            rate = Fraction(ts, stts[0]['delta'])
            rep['fps_from_stts'] = str(rate)
            chk('fps_equals_plan', abs(rate - fps) <= fps * 0.001, from_stts=str(rate), plan=str(fps))
    frames = plan.get('frames') or getattr(a, 'expect_frames', 0)
    chk('stsz_count', info['stsz']['count'] == frames, stsz=info['stsz']['count'], plan=frames)
    if stts and frames and fps:
        dur = sum(e['count'] * e['delta'] for e in stts)
        chk('duration_is_frames_over_fps', abs(dur / ts - frames / fps) <= 1.0 / ts, duration_s=round(dur / ts, 6), expected=round(frames / fps, 6))
    # декодирование
    dec = av.open(a.file)
    st = dec.streams.video[0]
    rep['decoder'] = dict(codec=st.codec_context.name, profile=st.codec_context.profile, level=st.codec_context.level, pix_fmt=st.codec_context.pix_fmt,
                          width=st.width, height=st.height, average_rate=str(st.average_rate),
                          sample_aspect_ratio=str(st.sample_aspect_ratio), display_aspect_ratio=str(st.display_aspect_ratio))
    n, bad, errs, bars_frames = 0, [], 0, 0
    sizes = set()
    w2, h2 = st.width, st.height
    for frame in dec.decode(st):
        try:
            idx = read_barcode(frame, w2, h2)
            if idx != n:
                bad.append([n, idx])
            sizes.add((frame.width, frame.height))
            g = frame.to_ndarray(format='gray').astype(np.int32)
            b = max(4, min(w2, h2) // 240)
            edges = [float(g[:b].mean()), float(g[-b:].mean()), float(g[:, :b].mean()), float(g[:, -b:].mean())]
            if n == 0:
                rep['first_frame_edge_means_top_bottom_left_right'] = [round(x, 1) for x in edges]
            if min(edges) < 24:                       # любая тёмная кромка = чёрное поле (сверху/снизу или сбоку)
                bars_frames += 1
        except Exception as exc:                      # ошибка декодирования — сразу неуспех
            errs += 1
            rep['decoder']['error'] = repr(exc)
            break
        n += 1
    dec.close()
    rep['decoded_frames'] = n
    rep['barcode_mismatches'] = bad[:10]
    rep['frames_with_black_bars'] = bars_frames
    chk('decode_no_errors', errs == 0, errors=errs)
    chk('decoded_equals_stsz', n == info['stsz']['count'], decoded=n, stsz=info['stsz']['count'])
    chk('no_repeats_no_skips', not bad, mismatches=bad[:10])
    chk('decoded_size_constant', len(sizes) == 1 and next(iter(sizes), None) == (w2, h2), sizes=sorted(sizes))
    if a.expect_aspect:
        dar = Fraction(w2 * pasp[0], h2 * pasp[1])
        chk('display_aspect', abs(dar - a.expect_aspect) <= a.expect_aspect * 0.005, dar=str(dar), expect=str(a.expect_aspect))
    if a.no_bars:
        chk('no_black_bars', bars_frames == 0, frames_with_bars=bars_frames)
    if a.expect_bars:
        chk('black_bars_detected', bars_frames > 0, frames_with_bars=bars_frames)
    (Path(a.file).with_suffix('.verify.json')).write_text(json.dumps(rep, indent=1, default=str), encoding='utf-8')
    for k, v in rep['checks'].items():
        print(('PASS ' if v['ok'] else 'FAIL ') + k + ' ' + json.dumps({x: y for x, y in v.items() if x != 'ok'}, default=str))
    print(json.dumps(dict(passed=rep['passed'], checks=len(rep['checks']), top_order=rep['top_order'], decoded=rep['decoded_frames'],
                          stsz=rep['stsz_count'], mdhd=rep['mdhd'], sps=rep.get('sps'), pasp=rep.get('pasp'))))
    return 0 if rep['passed'] else 1


def cmd_selftest(a):
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rows = []

    def run(name, size, fps, frames, level, container, pasp='1:1', pillar=False, expect_bars=False):
        f = out / (name + ('.mov' if container == 'mov' else '.mp4'))
        p = out / (name + '.json')
        t0 = time.time()
        ns = argparse.Namespace(size=parse_size(size), fps=parse_ratio(fps), frames=frames, level=level, container=container,
                                pasp=parse_ratio(pasp), pillar=pillar, profile='high', gop=15, crf=23, preset='veryfast',
                                threads=4, faststart=True, out=str(f), plan=str(p))
        cmd_build(ns)
        argv = sys.argv
        sys.argv = ['x']
        ns2 = argparse.Namespace(file=str(f), plan=str(p), expect=None, expect_fps=None, expect_frames=0,
                                 expect_aspect=parse_ratio('3:2') if name.startswith('og') else None,
                                 no_bars=not expect_bars, expect_bars=expect_bars)
        code = cmd_verify(ns2)
        sys.argv = argv
        v = json.loads(f.with_suffix('.verify.json').read_text(encoding='utf-8'))
        rows.append(dict(name=name, build_and_verify_exit=code, passed=v['passed'], bytes=f.stat().st_size,
                         seconds=round(time.time() - t0, 1), failed=[k for k, c in v['checks'].items() if not c['ok']],
                         top_order=v['top_order'], decoded=v['decoded_frames']))
        return code

    run('plan-3840x2560-23976', '3840x2560', '24000/1001', 24, 51, 'mov')
    run('og-3240x2160-2997', '3240x2160', '30000/1001', 30, 51, 'mov')
    run('anamorphic-3840x2160-pasp56x65', '3840x2160', '30000/1001', 30, 51, 'mov', pasp='56:65')
    run('stock-1920x1080-2997', '1920x1080', '30000/1001', 30, 41, 'mp4')
    run('control-3x2-with-black-bars', '3840x2160', '30000/1001', 12, 51, 'mp4', pillar=True, expect_bars=True)
    res = dict(passed=all(r['passed'] for r in rows), rows=rows, source='synthetic', encoder='libx264 via PyAV ' + av.__version__)
    (out / 'selftest.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    for r in rows:
        print(('PASS ' if r['passed'] else 'FAIL ') + json.dumps(r))
    print(json.dumps(dict(passed=res['passed'], scenarios=len(rows))))
    return 0 if res['passed'] else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--size', type=parse_size, required=True)
    b.add_argument('--fps', type=parse_ratio, required=True)
    b.add_argument('--frames', type=int, required=True)
    b.add_argument('--level', type=int, default=51)
    b.add_argument('--profile', default='high', choices=('high', 'baseline', 'main'))
    b.add_argument('--pasp', type=parse_ratio, default=Fraction(1))
    b.add_argument('--container', choices=('mov', 'mp4'), default='mov')
    b.add_argument('--gop', type=int, default=15)
    b.add_argument('--crf', type=int, default=23)
    b.add_argument('--preset', default='veryfast')
    b.add_argument('--threads', type=int, default=4)
    b.add_argument('--faststart', action='store_true', help='moov перед mdat, как у камеры')
    b.add_argument('--pillar', action='store_true', help='контроль: 3:2 вписать в кадр с чёрными полями')
    b.add_argument('--out', required=True)
    b.add_argument('--plan', required=True)
    v = sub.add_parser('verify')
    v.add_argument('--file', required=True)
    v.add_argument('--plan')
    v.add_argument('--expect', help='WxH, если нет плана')
    v.add_argument('--expect-fps', type=parse_ratio, default=None)
    v.add_argument('--expect-frames', type=int, default=0)
    v.add_argument('--expect-aspect', type=parse_ratio, default=None)
    v.add_argument('--no-bars', action='store_true')
    v.add_argument('--expect-bars', action='store_true')
    s = sub.add_parser('selftest')
    s.add_argument('--out-dir', required=True)
    a = ap.parse_args()
    return {'build': cmd_build, 'verify': cmd_verify, 'selftest': cmd_selftest}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
