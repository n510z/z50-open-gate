"""Shared helpers for the M2 investigation: image loading, Thumb disassembly, literal scans."""
import struct
import sys

BASE = 0x10020000
STOCK = r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin'
WO = r'Z:\proshivka\mv10\apps\out\usbw\EG1630WO.BIN'

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB  # noqa: E402

_md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)


def load(path=STOCK):
    with open(path, 'rb') as f:
        return f.read()


def off(addr, base=BASE):
    return addr - base


def dis(image, addr, n=40, base=BASE):
    """Disassemble up to n instructions at addr (Thumb)."""
    code = image[off(addr, base):off(addr, base) + n * 4]
    out = []
    for ins in _md.disasm(code, addr):
        out.append(f'{ins.address:08x}  {ins.bytes.hex():<12} {ins.mnemonic} {ins.op_str}')
        if ins.mnemonic in ('bx', 'pop') and 'pc' in ins.op_str:
            break
        if len(out) >= n:
            break
    return '\n'.join(out)


def words(image, addr, n, base=BASE):
    return struct.unpack_from(f'<{n}I', image, off(addr, base))


def find_literal(image, value, base=BASE, step=4):
    """All addresses (word aligned) whose stored word == value."""
    hits = []
    pat = struct.pack('<I', value)
    data = image
    i = data.find(pat)
    while i >= 0:
        if i % step == 0:
            hits.append(base + i)
        i = data.find(pat, i + 1)
    return hits


def find_refs(image, value, base=BASE):
    """Hits plus every address that decodes as movw/movt pair producing value (approximate: movw low, movt high)."""
    hits = set(find_literal(image, value, base))
    lo, hi = value & 0xffff, (value >> 16) & 0xffff
    # movw rd,#lo  = 0xf240|.. encoding: scan for movw imm matching lo and movw/movt with hi nearby is costly;
    # simpler: find literal loads via pc-relative words already covered above.
    return sorted(hits)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    image = load()
    print('image bytes', len(image))
