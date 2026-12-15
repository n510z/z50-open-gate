"""Z50 WI movie pool 34. Only the firmware may release/create regions."""

import struct

from s193_pool import LAB_Q, LAB_QE, NEW, OLD, POOL, RUNTIME, SLOT, TABLES, probe, layout_for

FLAG = 0xC18DBA88
LITERAL = 0x10125C50
MODE = 0xC261EF00
TABLE = 0xD038E000
RECORD = TABLE + 0x190
SITES = (0x1012190C, 0x10121F08, 0x10122750)
PTR = 0x1136A424
RETURN_TABLE = 0xD038EA00


def snapshot(words):
    return dict(
        probe(words),
        flags=words(FLAG, 4),
        layout=words(MODE, 1)[0] & 255,
        slot=words(LITERAL, 1)[0],
        base=words(0xC261EE44, 1)[0],
        active=words(RUNTIME + 100, 1)[0],
    )


def valid(s, large, *, layout=3, external=False, q=666):
    expanded = layout_for(q)
    desc = expanded if large else OLD
    expected = [desc[4], desc[1], desc[2]]
    region = [expanded[4], expanded[1], expanded[2]] if external else expected
    return (
        s["active"] == 1
        and s["base"] == desc[4]
        and s["slot"] == (expanded[2] if external else desc[2])
        and list(s["flags"]) == [int(large), 0, 0, 0]
        and s["layout"] == layout
        and list(s["runtime"][1:4]) == expected
        and s["runtime"][5] == 4
        and s["runtime"][7] == desc[0]
        and s["tag"]
        and s["region"]
        and list(s["region"][:5]) == [s["tag"], *region, 4]
    )


def check_guest_4200(words, table, expanded):
    """Before publishing the guest table, verify S200's wider input and adjacent pools."""
    _, ring_bytes, _, _, ring, _ = words(table[0x2D], 6)
    _, imp_bytes, imp_slot, _, imp, _ = words(table[0x1B], 6)
    _, preview_bytes, _, _, preview, _ = words(table[0x2E], 6)
    if (
        ring != 0x8AF00000
        or ring + ring_bytes != imp
        or imp != 0xB0364000
        or imp_slot < 4192 * 2796 * 2
        or imp_slot * 2 > imp_bytes
        or imp + imp_bytes > expanded[4]
        or expanded[4] + expanded[1] > preview
        or preview + preview_bytes != 0xBB821000
    ):
        raise ValueError("S200 guest memory overlap or incompatible pool layout")
    for addr, (w, h, _) in zip((0x113690E8, 0x11369160), LAB_QE):
        if tuple(words(addr, 5)) != (h << 16 | w,) * 5:
            raise ValueError("S200 guest pyramid dimensions")


def prepare_guest(remote, words, info):
    from s190_uhd import write_ram

    before = snapshot(words)
    info["before_switch"] = before
    if (
        before["active"]
        or before["tag"]
        or any(before["flags"])
        or before["slot"] != OLD[2]
        or any(words(a, 1)[0] != TABLES[3] for a in SITES)
    ):
        raise ValueError(f"Unexpected pre-movie layout {before}")
    table = list(words(TABLES[3], 81))
    if table[POOL] or words(table[27], 6)[4] != 0xB0364000:
        raise ValueError("Expected S149")
    q, e = info.get("pyramid", (666, 333))
    expanded = layout_for(q)
    if e != q // 2:
        raise ValueError("Unexpected pyramid ratio")
    if q == LAB_Q:
        check_guest_4200(words, table, expanded)
    table[POOL] = RECORD
    write_ram(remote, TABLE, struct.pack("<81I", *table))
    write_ram(remote, RECORD, struct.pack("<6I", *expanded))
    for addr in SITES:
        write_ram(remote, addr, struct.pack("<I", TABLE))
    write_ram(remote, LITERAL, struct.pack("<I", expanded[2]))
    write_ram(remote, FLAG, struct.pack("<I", 1))


BASE_LITERAL = 0x10125C48
BASES = 0xC261EDBC
SHADOW = RETURN_TABLE


def check_layout(c, layout, expanded, q=666):
    if q == LAB_Q:
        raise ValueError("4200 is QEMU only")
    s = snapshot(c.words)
    # The common pool remains registered. Only its child region changes.
    if (
        s["tag"] != 0x1220000
        or not valid(s, False, layout=layout, external=expanded, q=q)
        or c.word(BASE_LITERAL) != (SHADOW if expanded else BASES)
        or c.word(0xC18DB680)
    ):
        raise ValueError(f"Unexpected pyramid layout {s}")
    if expanded:
        if (
            layout != 3
            or c.word(SHADOW + 4 * POOL) != NEW[4]
            or c.prop(0xD0A0) != 1
            or c.word(0x2006123C) != 3780
            or c.word(0x100AE42C) != 0x2128B929
            or list(c.words(RUNTIME - 7 * 104 + 4, 3)) != [0xB0364000, 0x28DA000, 0x146D000]
            or list(c.words(RUNTIME + 11 * 104 + 4, 2)) != [0x8AF00000, 0x25464000]
        ):
            raise ValueError("Expected S149 buffers at 25p")
    return s


class Trial:
    """Stage only the constructor inputs, never edit a live region.
    The original mode controller cannot release a common pool with active
    subregions. The LV restart instead rebuilds its own four-slot region.
    """

    def __init__(self, c, alias, save, switch, q=666):
        if q == LAB_Q:
            raise ValueError("4200 is QEMU only")
        self.q, self.slot = q, layout_for(q)[2]
        self.c, self.alias, self.save, self.switch = c, alias, save, switch
        self.undo = {}
        self.armed = False

    def put(self, addr, values):
        data = struct.pack("<%dI" % len(values), *values)
        addr = self.alias(addr)
        if addr not in self.undo:
            self.undo[addr] = self.c.read(addr, len(data))
            self.save("switch-undo", {hex(a): v.hex() for a, v in self.undo.items()})
        self.c.write(addr, data)
        if self.c.read(addr, len(data)) != data:
            raise ValueError(f"Write verification failed at {addr:#x}")

    def revert_inputs(self):
        for a, v in reversed(list(self.undo.items())):
            self.c.write(a, v)
            if self.c.read(a, len(v)) != v:
                raise ValueError(f"Failed to restore {a:#x}")
        if self.c.word(LITERAL) != OLD[2] or self.c.word(BASE_LITERAL) != BASES:
            raise RuntimeError("Literal restoration not coherent")
        self.undo.clear()

    def prepare(self):
        c = self.c
        self.save("before-switch", check_layout(c, 2, False))
        if (
            c.prop(0xD0A0) != 7
            or c.word(TABLE + 4 * POOL)
            or c.word(TABLE + 27 * 4) != TABLE + 0x150
            or c.word(TABLE + 45 * 4) != TABLE + 0x170
            or any(c.word(a) != TABLE or c.word(a - 4) != TABLES[2] for a in SITES)
            or tuple(c.words(PTR, 6)) != OLD
            or list(c.words(TABLE + 0x150 + 4, 2)) != [0x28DA000, 0x146D000]
            or c.word(TABLE + 0x150 + 16) != 0xB0364000
            or c.word(TABLE + 0x170 + 4) != 0x25464000
            or c.word(TABLE + 0x170 + 16) != 0x8AF00000
        ):
            raise ValueError("Unexpected S149 configuration")
        n = POOL + 1
        if sum((x ^ 0x55555555).bit_count() for x in c.words(SHADOW, n)) > 10 * n:
            raise ValueError("Scratch not free")
        # Other readers of the shared literal use common pools 22 and 26.
        shadow = list(c.words(BASES, n))
        if (shadow[22], shadow[26], shadow[34]) != (0x8708C000, 0x88A14400, OLD[4]):
            raise ValueError("Unexpected common bases")
        shadow[POOL] = NEW[4]
        self.put(SHADOW, shadow)
        self.put(BASE_LITERAL, [SHADOW])
        self.put(LITERAL, [self.slot])
        if c.word(LITERAL) != self.slot or c.word(BASE_LITERAL) != SHADOW:
            raise ValueError("Literal not coherent")
        self.armed = True
        self.switch(1)
        self.save("constructed", snapshot(c.words))
        # REC and STOP each may rebuild the region again. Keep the inputs
        # until the last STOP is confirmed.
        self.save("expanded", check_layout(c, 3, True, self.q))

    def restore(self):
        c = self.c
        if c.word(0xC18C0608) & 0xFF00 or c.word(0xC24DFB0C):
            raise RuntimeError("Cannot switch a busy camera")
        self.revert_inputs()
        if self.armed and c.prop(0xD0A0) != 7:
            self.switch(7)
        self.save("returned", check_layout(c, 2, False))
        self.armed = False
