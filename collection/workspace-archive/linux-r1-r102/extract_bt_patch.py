"""Extract the Broadcom Bluetooth patch (BCM4345C0) from the stock C2.60 image.

Usage: python extract_bt_patch.py STOCK_EG_BIN OUTPUT_HCD [--check]

The patch is the first item of the BCM43455 payload of the ARM926 block: a
NUL-terminated version name followed by {opcode, length, parameters} records
that end with Launch RAM (0xFC4E). With --check the output is not written;
the exit status reports whether it already matches.
"""
import argparse
import hashlib
import struct
import sys
from pathlib import Path

ARM926_OFFSET = 0x19cc030
PATCH_OFFSET = 0x10cf94  # inside the ARM926 block, address 0xc110cf94
EXPECTED_SHA256 = '872fe5ae1ea5a71b1074a4884cb78e843a159d4f9e423a84c16ec68ac0f877e6'


def extract(image):
    block = image[ARM926_OFFSET:]
    start = PATCH_OFFSET
    end = block.index(0, start)
    if not 4 <= end - start <= 64 or not all(32 <= c < 127 for c in block[start:end]):
        raise ValueError('patch version name not found')
    off = end + 1
    count = 0
    while off + 3 <= len(block):
        opcode, length = struct.unpack_from('<HB', block, off)
        if off + 3 + length > len(block):
            raise ValueError('truncated record')
        off += 3 + length
        count += 1
        if opcode == 0xfc4e:
            break
    else:
        raise ValueError('no Launch RAM record')
    return block[start:off], block[start:end].decode('ascii'), count


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data, name, count = extract(args.image.read_bytes())
    digest = hashlib.sha256(data).hexdigest()
    print(f'{name}: {count} records, {len(data)} bytes, sha256 {digest}')
    if EXPECTED_SHA256 and digest != EXPECTED_SHA256:
        sys.exit('patch differs from the pinned digest')
    if args.check:
        current = args.output.read_bytes() if args.output.exists() else b''
        sys.exit(0 if current == data else 'output differs')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
