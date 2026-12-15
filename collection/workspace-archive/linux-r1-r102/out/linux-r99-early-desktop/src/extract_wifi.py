"""Extract the C2.60 WLAN images and Nikon Type 1MW board settings from a local EG.

The ARM926 image uses a pointer/length table for the two radio images. The
stock WLANID capture contains the CRC measured on the camera for each span.
"""
import argparse
import hashlib
import struct
import zlib
from pathlib import Path

ARM926_FILE = 0x19CC030
ARM926_BASE = 0xC1000000
FW_TABLE = 0xF2554
CALIBRATION = 0x226EE5
DIGESTS = (
    "c1fb99067b0070cb45238099596a53568dcbbc3612bce67fc9ba45c55930023e",
    "3cca3516131a12472fe940ea4b0417720b645b38c49b46e7818a921677fec93b",
)
BOARD_DIGEST = "9e54d29e84fab95c834f567642dc0ba6fc80f99bb0c896aa0cdf07c4db20644c"


def extract(eg, report):
    magic, version, crc0, crc1, observed0, observed1, size0, size1 = struct.unpack("<8I", report)
    if (magic, version) != (0x314E4C57, 1) or (observed0, observed1) != (crc0, crc1):
        raise ValueError("invalid stock WLANID capture")
    arm = eg[ARM926_FILE:ARM926_FILE + 0x246ec0]
    files = {}
    for index, (size, observed) in enumerate(((size0, observed0), (size1, observed1))):
        length, address = struct.unpack_from("<II", arm, FW_TABLE + index * 8)
        start = address - ARM926_BASE
        if size != length or start < 0 or start + length > len(arm):
            raise ValueError("firmware table does not match stock capture")
        blob = arm[start:start + length]
        if zlib.crc32(blob) != observed or hashlib.sha256(blob).hexdigest() != DIGESTS[index]:
            raise ValueError("stock firmware checksum mismatch")
        files[("brcmfmac43455-sdio.bin", "43455-sdio-apcs.bin")[index]] = blob
    end = arm.index(b"\0\0", CALIBRATION) + 1
    board = arm[CALIBRATION:end]
    if hashlib.sha256(board).hexdigest() != BOARD_DIGEST:
        raise ValueError("unexpected Nikon board data")
    rows = board[:-1].split(b"\0")
    if any(b"=" not in r or not r.isascii() for r in rows):
        raise ValueError("invalid board setting")
    files["brcmfmac43455-sdio.nikon,z50.txt"] = b"\n".join(rows) + b"\n"
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("eg", "wlanid", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    blobs = extract(args.eg.read_bytes(), args.wlanid.read_bytes())
    args.output.mkdir(parents=True, exist_ok=True)
    for name, blob in blobs.items():
        dest = args.output / name
        if dest.exists() and dest.read_bytes() != blob:
            raise SystemExit(f"existing file differs: {dest}")
        dest.write_bytes(blob)
        if dest.read_bytes() != blob:
            raise SystemExit(f"read-back failed: {dest}")
        print(name, len(blob), hashlib.sha256(blob).hexdigest())
