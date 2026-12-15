"""Verify the decoder reservation on the running camera without touching MMIO."""
import json
from pathlib import Path
import re
import struct
import sys


def check(tree, iomem):
    pool = tree / "reserved-memory/h264-dma-pool"
    codec = tree / "video-codec@24070000"
    base, span = struct.unpack(">II", (pool / "alloc-ranges").read_bytes())
    size, = struct.unpack(">I", (pool / "size").read_bytes())
    assert pool.joinpath("no-map").is_file() and span == size
    assert (base, size) == (0xa9000000, 0x14000000)
    assert (codec / "memory-region").read_bytes() == (pool / "phandle").read_bytes()
    system_ram = [(int(a, 16), int(b, 16) + 1) for a, b in re.findall(
        r"^\s*([0-9a-fA-F]+)-([0-9a-fA-F]+)\s*:\s*System RAM\s*$", iomem, re.M)]
    # Confirm the tested RAM window exists on both sides. Its absence on
    # an upper-only fallback boot is not evidence of a successful reservation.
    end = base + size
    overlap = any(lo < end and base < hi for lo, hi in system_ram)
    bounded = any(hi == base for lo, hi in system_ram) and any(lo == end for lo, hi in system_ram)
    return dict(reserved=bounded and not overlap, start=hex(base), end_exclusive=hex(end),
                bytes=size, overlaps_system_ram=overlap, bounded_by_ram=bounded)


if __name__ == "__main__":
    result = check(Path("/proc/device-tree"), Path("/proc/iomem").read_text())
    print(json.dumps(result))
    sys.exit(0 if result["reserved"] else 1)
