# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare optional WP SD packages and individual assets without changing the firmware."""
import argparse
import binascii
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory

from pack_cube import pack

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / 'out/library'
ASSETS = {'Z3D': ('LUT', 'cube', 8), 'GDE': ('GRID', 'guide', 4),
          'NKA': ('APP', 'app', 4), 'NES': ('GAME', 'rom', 4)}
DEMO = {'LUT': 'SEA GLASS', 'GRID': 'SQUARE FRAME 16X9', 'APP': 'RGB RAMPS'}
GRID = b'Z50GRID 1|8DEED8\n219,0,219,1000\n781,0,781,1000\n'
MODES = ('OG25', 'OG30', 'UHD25', 'UHD30')


def manifest(scope, title, binding, rows):
    data = (f'Z50MOD 1|{scope}|{title}\nbind|{binding}\n' + ''.join(rows)).encode('ascii')
    if len(data) > 1024:
        raise ValueError('Manifest too large')
    return data


def assets_manifest(color):
    rows = []
    for ext, (stem, command, count) in ASSETS.items():
        if (ext == 'Z3D') != color:
            continue
        for n in range(1, count + 1):
            label = DEMO[stem] if n == 1 and stem in DEMO else f'{stem} {n:02}'
            rows.append(f'{command}|{stem}{n:02}.{ext}|{label}\n')
    if color:
        return manifest('L', 'MY LUTS', 'PICTURE|PAGE', rows)
    return manifest('B', 'MY TOOLS', 'SETUP|PAGE', rows)


def video(mode='OG25', peak=132, avg=104):
    if mode not in MODES or not 60 <= avg <= min(peak, 150) or peak > 180:
        raise ValueError('Expected OG25/30 or UHD25/30, 60 <= average <= 150, average <= peak <= 180')
    label = f'{mode[:-2]} {mode[-2:]}P - {peak} / {avg}'
    return manifest('V', 'MY VIDEO', 'FRAME|MODE', [f'mode|{mode}:{peak}/{avg}|{label}\n'])


def sea_glass():
    """Original 33^3 display-referred look. Cool lower midtones, warm whites, soft chroma."""
    import numpy as np
    b, g, r = np.indices((33, 33, 33), dtype=float) / 32
    rgb = np.stack([r, g, b], axis=-1).reshape(-1, 3)
    y = rgb @ [0.2126, 0.7152, 0.0722]
    tone = 0.022 + 0.951*y + 0.23*y*(1-y)*(2*y-1)
    shadows = 4*y*(1-y)**2
    highlights = y*y
    sat = 0.89 + 0.10*np.clip((rgb[:, 0] - rgb[:, 2])*3, 0, 1)
    out = (tone[:, None] + sat[:, None]*(rgb-y[:, None])
           + shadows[:, None]*[-0.048, 0.036, 0.054]
           + highlights[:, None]*[0.021, 0.006, -0.020])
    with TemporaryDirectory() as tmp:
        src = Path(tmp)/'sea.cube'
        np.savetxt(src, out.clip(0, 1), fmt='%.9f', header='TITLE "Sea Glass"\nLUT_3D_SIZE 33', comments='')
        return pack(src)


def validate(ext, data):
    if ext == 'Z3D' and len(data) >= 36:
        magic, n, *domain = struct.unpack_from('<4sI6i', data)
        if (magic == b'Z3D1' and 2 <= n <= 65 and len(data) == 36 + 12*n**3
                and all(-1048576 <= a < b <= 1048576 for a, b in zip(domain[:3], domain[3:]))
                and binascii.crc32(data[:-4]) == int.from_bytes(data[-4:], 'little')):
            return
    elif ext == 'GDE' and len(data) <= 1024:
        head, *rows = data.replace(b'\r\n', b'\n').split(b'\n')
        rows = [line for line in rows if line]
        path = head.startswith(b'Z50PATH')
        pattern = rb'Z50PATH 1\|[0-9A-F]{6}\|[0-3]' if path else rb'Z50GRID [12]\|[0-9A-F]{6}'
        if re.fullmatch(pattern, head) and (2 if path else 1) <= len(rows) <= (64 if path else 16):
            for line in rows:
                coords = line.split(b',')
                if len(coords) != (2 if path else 4) or not all(v.isdigit() and int(v) <= 1000 for v in coords):
                    break
                if head.startswith(b'Z50GRID 1'):
                    x, y, x1, y1 = map(int, coords)
                    if x > x1 or y > y1 or (x != x1 and y != y1):
                        break
            else:
                return
    elif ext == 'NKA' and len(data) >= 52:
        magic, size, api, length, bss, entry, offset, count, _, _, crc = struct.unpack_from('<4sHH6IHH', data)
        if (magic == b'NKA1' and size == 52 and api == 1 and length == len(data)-size
                and 0 < length <= 512*1024 and bss <= 512*1024 and (entry & ~1) < offset
                and offset % 4 == 0 and offset + 4*count == length
                and binascii.crc_hqx(data[size:], 0) == crc
                and all(i % 4 == 0 and i < offset
                        for i, in struct.iter_unpack('<I', data[size+offset:]))):
            return
    elif ext == 'NES' and len(data) >= 16 and data.startswith(b'NES\x1a'):
        if data[4] and len(data) >= 16 + (512 if data[6] & 4 else 0) + data[4]*16384 + data[5]*8192:
            return
    raise ValueError(f'Invalid or unsupported {ext} file')


def publish(folder, files):
    """Create missing files only. Existing identical bytes are a no-op."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    occupied = {p.name.upper(): p for p in folder.iterdir()}
    todo = {}
    for name, data in files.items():
        dest = occupied.get(name, folder / name)
        if name in occupied:
            if not dest.is_file() or dest.stat().st_size != len(data) or dest.read_bytes() != data:
                raise FileExistsError(f'Already in use: {dest}')
        else:
            todo[dest] = data
    for dest, data in todo.items():
        with dest.open('xb') as out:
            out.write(data)
        if dest.read_bytes() != data:
            raise OSError(f'Verification failed: {dest}')
    return list(todo)


def bundle(folder):
    ramps = (HERE/'out/addon/RAMPS.NKA').read_bytes()
    cube = sea_glass()
    validate('NKA', ramps)
    validate('Z3D', cube)
    validate('GDE', GRID)
    return publish(folder, {'GRID01.GDE': GRID, 'APP01.NKA': ramps, 'LUT01.Z3D': cube,
                            'MOD08.Z50': assets_manifest(False), 'MOD10.Z50': assets_manifest(True)})


def add(folder, src, slot=None):
    folder = Path(folder)
    src = Path(src)
    ext = src.suffix.upper().lstrip('.')
    if ext not in (*ASSETS, 'CUBE'):
        raise ValueError('Expected .cube, .Z3D, .GDE, .NKA or .NES')
    if ext == 'CUBE':
        data = pack(src)
        ext = 'Z3D'
    else:
        with src.open('rb') as inp:
            data = inp.read(4*1024*1024 + 1)
        if len(data) > 4*1024*1024:
            raise ValueError('Binary input exceeds 4 MiB')
    validate(ext, data)
    stem, _, count = ASSETS[ext]
    first = 2 if stem in DEMO else 1
    occupied = {p.name.upper(): p for p in folder.iterdir()} if folder.exists() else {}
    color = ext == 'Z3D'
    module = 'MOD10.Z50' if color else 'MOD08.Z50'
    if module in occupied and occupied[module].read_bytes() != assets_manifest(color):
        raise FileExistsError(f'{module} belongs to another package. Use a separate staging directory.')
    free = None
    for n in range(first, count + 1):
        if slot is not None and n != slot:
            continue
        name = f'{stem}{n:02}.{ext}'
        p = occupied.get(name)
        if p is None:
            free = free or name
        elif p.is_file() and p.stat().st_size == len(data) and p.read_bytes() == data:
            return p
    if free is None:
        raise ValueError(f'Choose a free {stem} slot in {first}..{count}')
    return publish(folder, {free: data})[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    init = commands.add_parser('bundle', help='Create the five-file WP extension')
    init.add_argument('--out', type=Path, default=OUTPUT)
    asset = commands.add_parser('add', help='Prepare one asset for MY LUTS or MY TOOLS')
    asset.add_argument('file', type=Path)
    asset.add_argument('--slot', type=int)
    asset.add_argument('--out', type=Path, default=OUTPUT)
    movie = commands.add_parser('video', help='Prepare an alternative module for the fifth profile')
    movie.add_argument('mode', choices=MODES)
    movie.add_argument('peak', type=int)
    movie.add_argument('average', type=int)
    movie.add_argument('--slot', type=int, default=8, choices=range(1, 11))
    movie.add_argument('--out', type=Path, default=OUTPUT/'video')
    args = parser.parse_args()
    try:
        if args.action == 'add':
            print(add(args.out, args.file, args.slot))
            return
        if args.action == 'bundle':
            created = bundle(args.out)
        else:
            created = publish(args.out, {f'MOD{args.slot:02}.Z50': video(args.mode, args.peak, args.average)})
        for path in created:
            print(path)
        if not created:
            print('Identical files already present')
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()

