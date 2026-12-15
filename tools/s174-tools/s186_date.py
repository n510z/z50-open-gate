# SPDX-License-Identifier: GPL-2.0-or-later
"""Inspect Nikon MOV times or export a dated copy of one S185 trace's MOV.

Pass a MOV for read-only inspection or a run directory containing trace.json.
Export requires --export NEW.mov --offset +03:00 (example camera UTC offset).
No remux, no synthetic Nikon metadata, no edits to the FAT extraction.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import mmap
from pathlib import Path
import re
import struct

EPOCH = datetime(1904, 1, 1, tzinfo=timezone.utc)
CONTAINERS = (b'moov', b'moov/trak', b'moov/trak/mdia', b'moov/udta', b'moov/udta/NCDT')
HEADERS = (b'moov/mvhd', b'moov/trak/tkhd', b'moov/trak/mdia/mdhd')


def atoms(data, pos, end, parent=b''):
    while pos < end:
        if end - pos < 8:
            raise ValueError('truncated MOV box')
        size, kind = struct.unpack_from('>I4s', data, pos)
        start = pos + 8
        if size == 1:
            if end - start < 8:
                raise ValueError('truncated extended size')
            size, = struct.unpack_from('>Q', data, start)
            start += 8
        elif not size:
            size = end - pos
        stop = pos + size
        if not start <= stop <= end:
            raise ValueError('invalid MOV box size')
        name = parent + kind
        yield name, start, stop
        if name in CONTAINERS:
            yield from atoms(data, start, stop, name + b'/')
        pos = stop


def nikon_dates(data, pos, end):
    # Z50 records in reports/usb-pdaf-session/DSC_0295.MOV, confirmed against
    # waiw18/video-to-camera-mov 9eabc3ac, docs/MOV转换指南.md lines 78-80.
    widths = (0, 1, 1, 2, 4, 8, 1, 1, 2, 4, 8, 4, 8)
    result = {}
    while pos < end:
        if end - pos < 8:
            raise ValueError('truncated NCTG record')
        tag, fmt, count = struct.unpack_from('>IHH', data, pos)
        pos += 8
        if not 0 < fmt < len(widths) or count * widths[fmt] > end - pos:
            raise ValueError('invalid NCTG field')
        if fmt == 2 and tag in (0x11, 0x12, 0x19, 0x1002):
            result[hex(tag)] = data[pos:pos + count].rstrip(b'\0').decode('ascii')
        pos += count * widths[fmt]
    return result


def inspect(data):
    out = dict(headers=[], udta_bytes=[], NCDT=False, NCTG=None, handlers=[], mdat_bytes=0, previews={})
    for name, start, end in atoms(data, 0, len(data)):
        if name in HEADERS:
            # FullBox version and flags precede the two QuickTime timestamps.
            if end - start < 4 or data[start] > 1:
                raise ValueError('invalid MOV header')
            width = 8 if data[start] else 4
            if end - start < {b'mvhd': 100, b'tkhd': 84, b'mdhd': 24}[name[-4:]] + 3*(width - 4):
                raise ValueError('short MOV header')
            offset = start + 4
            times = [int.from_bytes(data[p:p + width], 'big') for p in (offset, offset + width)]
            created, modified = [(EPOCH + timedelta(seconds=t)).isoformat() if t else None for t in times]
            out['headers'].append(dict(atom=name[-4:].decode(), offset=offset, width=width,
                                       created_utc=created, modified_utc=modified))
        elif name == b'moov/trak/mdia/hdlr' and end - start >= 12:
            out['handlers'].append(data[start+8:start+12].decode('latin1'))
        elif name == b'moov/udta':
            out['udta_bytes'].append(end - start)
        elif name == b'moov/udta/NCDT':
            out['NCDT'] = True
        elif name == b'moov/udta/NCDT/NCTG':
            out['NCTG'] = nikon_dates(data, start, end)
        elif name in (b'moov/udta/NCDT/NCTH', b'moov/udta/NCDT/NCVW', b'moov/udta/NCDT/NCM1'):
            from PIL import Image
            if start < end:
                if end-start > 32*1024*1024:
                    raise ValueError('oversized Nikon preview')
                with Image.open(io.BytesIO(data[start:end]), formats=['JPEG']) as preview:
                    if preview.width > 8192 or preview.height > 8192:
                        raise ValueError('oversized Nikon JPEG dimensions')
                    preview.load()
                    out['previews'][name[-4:].decode()] = list(preview.size)
        elif name == b'mdat':
            out['mdat_bytes'] += end - start
    if not out['headers']:
        raise ValueError('missing MOV headers')
    return out


def native_dates_match(out):
    """Validate the camera's own metadata separately from FAT directory timing."""
    stamps = out['wi_stamps']
    tags = out.get('NCTG') or {}
    offset = tags.get('0x19', '')
    if (len(stamps) != 1 or stamps != out['descriptors'] or out['dcf_results'] != [1]
            or not re.fullmatch(r'[+-](?:0\d|1[0-3]):[0-5]\d|[+-]14:00', offset)):
        return False
    local = datetime(*stamps[0][:6])
    utc = datetime.fromisoformat(local.isoformat() + offset).astimezone(timezone.utc)
    return (all(tags.get(k) == local.strftime('%Y:%m:%d %H:%M:%S') for k in ('0x11','0x12','0x1002'))
            and sorted(h['atom'] for h in out['headers']) == ['mdhd','mdhd','mvhd','tkhd','tkhd']
            and all(h['created_utc'] == h['modified_utc'] == utc.isoformat() for h in out['headers']))


def trace_info(run):
    trace = json.loads((run / 'trace.json').read_text(encoding='utf8'))
    movies = trace['fat']['movies']
    if len(movies) != 1 or not re.fullmatch(r'fat-\d{3,}\.mov', movies[0].get('file', '')):
        raise ValueError('expected one extracted MOV')
    item = movies[0]
    return item, event_dates(item, trace['events'])


def event_dates(item, events):
    stamps = [e['fat_timestamp'] for e in events if 'fat_timestamp' in e]
    descriptors = [e['descriptor_timestamp'] for e in events if 'descriptor_timestamp' in e]
    results = [int(e['regs']['r0'], 16) for e in events if e['name'] == '0x10255c82']
    times = item.get('fat_times') or {}
    dt = None
    if len(stamps) == 1 and len(stamps[0]) == 8 and descriptors == stamps and results == [1]:
        candidate = datetime(*stamps[0][:6])
        if times.get('created') == candidate.replace(second=candidate.second & ~1).isoformat():
            dt = candidate
    info = dict(fat_path=item['path'], fat_times=times, wi_stamps=stamps, descriptors=descriptors,
                dcf_results=results, verified_local=dt.isoformat() if dt else None)
    return info


def export_copy(data, out, target, offset):
    if not offset or not re.fullmatch(r'[+-](?:0\d|1[0-3]):[0-5]\d|[+-]14:00', offset):
        raise ValueError('specify the camera UTC offset as +HH:MM or -HH:MM')
    if not out.get('verified_local'):
        raise ValueError('no unique timestamp confirmed by the WI descriptor, DCF and FAT')
    headers = out['headers']
    if (sorted(h['atom'] for h in headers) != ['mdhd', 'mdhd', 'mvhd', 'tkhd', 'tkhd']
            or sorted(out['handlers']) != ['soun', 'vide'] or not out['mdat_bytes']
            or out['udta_bytes'] != [0] or any(h['created_utc'] or h['modified_utc'] for h in headers)):
        raise ValueError('expected S185 audio/video with empty udta and all dates unset')
    utc = datetime.fromisoformat(out['verified_local'] + offset).astimezone(timezone.utc)
    seconds = int((utc - EPOCH).total_seconds())
    patches = [(h['offset'], seconds.to_bytes(h['width'], 'big') * 2) for h in headers]
    # Write only to an exclusively created copy. Every other byte, including
    # sample offsets, composition times and all mdat payloads, stays intact.
    with target.open('xb') as dest:
        pos = 0
        with memoryview(data) as view:
            for start, patch in patches:
                dest.write(view[pos:start])
                dest.write(patch)
                pos = start + len(patch)
            dest.write(view[pos:])
    return dict(path=str(target), offset=offset, utc=utc.isoformat(),
                source='WI recording timestamp used for creation and modification')


def analyze(path, export=None, offset=None):
    out = {}
    item = None
    if path.is_dir():
        item, out = trace_info(path)
        path = path / item['file']
    with path.open('rb') as src, mmap.mmap(src.fileno(), 0, access=mmap.ACCESS_READ) as data:
        if item and (len(data) != item['size'] or hashlib.sha256(data).hexdigest() != item['sha256']):
            raise ValueError('extracted MOV does not match trace')
        out.update(inspect(data))
        if item:
            out['native_dates_match'] = native_dates_match(out)
        if export:
            out['export'] = export_copy(data, out, export, offset)
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--export', type=Path)
    parser.add_argument('--offset', help='camera UTC offset, e.g. +03:00 or --offset=-05:00')
    args = parser.parse_args()
    try:
        print(json.dumps(analyze(args.source, args.export, args.offset), indent=2))
    except (ValueError, OSError, KeyError, OverflowError) as exc:
        parser.error(str(exc))
