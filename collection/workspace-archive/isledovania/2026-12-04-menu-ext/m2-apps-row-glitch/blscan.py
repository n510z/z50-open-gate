"""Find BL/BLX immediate call sites to a target across the image (Thumb)."""
import struct
import sys

BASE = 0x10020000


def bl_targets(image, base=BASE):
    """Yield (site, target) for every Thumb BL/BLX immediate in the image."""
    data = image
    n = len(data) - 4
    for i in range(0, n, 2):
        hw1 = data[i] | (data[i + 1] << 8)
        if (hw1 & 0xF800) < 0xF000:
            continue
        hw2 = data[i + 2] | (data[i + 3] << 8)
        if (hw2 & 0xD000) != 0xD000:
            continue
        s = (hw1 >> 10) & 1
        j1 = (hw2 >> 13) & 1
        j2 = (hw2 >> 11) & 1
        i1 = j1                       # empirically matches capstone for BL/BLX here
        i2 = j2
        imm10 = hw1 & 0x3FF
        imm11 = hw2 & 0x7FF
        off = (s << 24) | (i1 << 23) | (i2 << 22) | (imm10 << 12) | (imm11 << 1)
        if s:
            off -= 1 << 25
        target = base + i + 4 + off
        is_blx = not (hw2 & 0x1000)
        yield base + i, target, is_blx


def callers_of(image, target, base=BASE):
    return [site for site, t, blx in bl_targets(image, base) if t == target]


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    img_path = sys.argv[1]
    targets = [int(x, 16) for x in sys.argv[2:]]
    with open(img_path, 'rb') as f:
        image = f.read()
    base = BASE
    for tgt in targets:
        sites = [site for site, t, blx in bl_targets(image, base) if t == tgt]
        print(f'{tgt:#x}: {len(sites)} call sites')
        for s in sites[:80]:
            print(f'  {s:#x}')
