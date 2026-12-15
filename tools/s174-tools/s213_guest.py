"""QEMU GDB only. Adjust the disposable WI encoder context at function entry."""

import re
import struct

from s190_uhd import replace, write_ram


def keep_partial(image):
    # Disposable 40p guest. Skip the store of 3*floor(n/3), retain n.
    # Keep the zero-length guard and WI's existing formatter / releases.
    replace(image, 0x102939F8, "<H", (0x2803,), (0x2801,))
    replace(image, 0x10293A0C, "<HH", (0xF8C4, 0x07C8), (0xBF00, 0xBF00))


EXPECTED = {
    "e0c": 40,
    "e10": 20,
    "e14": 20,
    "e34": 52,
    "c80": 32400,
    "c84": 25920,
    "c88": 0,
}


def setup(log):
    fields = {k: [] for k in EXPECTED}
    for off, value in re.findall(
        r"^Z50_CAPTURE_OBSERVE W 0x24070([0-9a-f]{3}) size=4 value=0x([0-9a-f]+) .*?rejected=0$",
        log,
        re.MULTILINE,
    ):
        if off in fields:
            fields[off].append(int(value, 16))
    return fields


def consistent(fields, count):
    return count > 0 and all(
        fields[k] == [expected] * count for k, expected in EXPECTED.items()
    )


def align(remote, addr):
    if not 0x80000000 <= addr <= 0xDFFFFE00:
        raise ValueError(f"AVC context outside guest RAM {addr:#x}")
    x = remote.memory(addr, 0x68)
    fields = (
        *struct.unpack_from("<3H", x, 2),
        struct.unpack_from("<H", x, 10)[0],
        struct.unpack_from("<H", x, 40)[0],
        x[97],
    )
    if fields not in [(3840, 2160, 29, 20, 20, 51), (3840, 2160, 40, 20, 20, 52)]:
        raise ValueError(f"unexpected WI AVC context {addr:#x} {fields}")
    if fields[2] == 29:
        write_ram(remote, addr + 6, struct.pack("<H", 40))
        write_ram(remote, addr + 97, bytes([52]))
    return {"addr": hex(addr), "initial": fields, "rate": 40, "level": 52}
