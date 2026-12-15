"""WI capture EVF observations and QEMU-only 4176 STOP fixture."""

import struct

from s190_uhd import replace, write_ram

HASH = {
    False: "4daf73d0dec78b2914877f1eb473f0bf80909a86fa9012957ed583f28ce23d46",
    True: "d0e9669036224ecd763b54fd0ea4652111e8af5809987f479b33767541fe3653",
}
IIP = 0xC2333228
DRAIN = 0xC233F194


def evf_address(table, event):
    n, base = table
    i = event & 0xFFFF
    if not (
        1 <= i <= n <= 4096
        and (event >> 24) & 15 == 1
        and 0x80000000 <= base <= 0xDFFFFFFF - 32 * n
        and not base & 3
    ):
        raise ValueError(f"bad event table {table} {event:#x}")
    return base + 32 * (i - 1)


def events(words):
    table = words(0xC19013A8, 2)
    state = {}
    for name, addr in [("iip", IIP), ("drain", DRAIN)]:
        event = words(addr, 1)[0]
        cb = evf_address(table, event)
        v = words(cb, 8)
        if v[2] != event:
            raise ValueError(f"stale {event:#x} {v}")
        state[name] = {"id": event, "cb": cb, "pattern": v[5], "wait_links": v[:2]}
    return state


def sample(words):
    a = words(0xC1890864, 4)
    v = events(words)
    b = words(0xC1890864, 4)
    return {
        "request": a,
        "stable": a == b,
        "events": v,
        "missing": a[2] & ~v["iip"]["pattern"] if a == b else None,
        "active": words(0xC1890930, 2),
    }


def prepare(data):
    from s213_guest import keep_partial

    keep_partial(data)
    for a, old, new in [
        (
            0x100B2E42,
            "41f25004a0423c46b146a04604d000bf",
            "b0f5706fb146a04606d0b0f5f06f3fd0",
        ),
        (0x100B2E5C, "b0f52e6f", "b0f5076f"),
    ]:
        replace(
            data, a, f"{len(old) // 2}s", (bytes.fromhex(old),), (bytes.fromhex(new),)
        )


def align(remote, addr, ntsc=False, width_control=None):
    if not (0x80000000 <= addr <= 0xDFFFFE00):
        raise ValueError("bad guest parameter pointer")
    raw = remote.memory(addr, 0x68)
    values = (
        *struct.unpack_from("<3H", raw, 2),
        struct.unpack_from("<H", raw, 10)[0],
        struct.unpack_from("<H", raw, 40)[0],
        raw[97],
    )
    if width_control is not None:
        if (ntsc or width_control not in (1984, 2176)
                or values != (4176, width_control, 25, 12, 12, 41 if width_control == 1984 else 51)):
            raise ValueError(f"unexpected width control {values}")
        if values[5] == 41:
            write_ram(remote, addr + 97, bytes([51]))
        return {"addr": hex(addr), "initial": values, "level": 51, "changed": values[5] == 41}
    if values[:5] != (4176, 2784, *((29, 15, 15) if ntsc else (25, 12, 12))) or values[
        5
    ] not in (51, 52):
        raise ValueError(f"unexpected AVC context {values}")
    write_ram(remote, addr + 97, bytes([52]))
    return {"addr": hex(addr), "initial": values, "level": 52}
