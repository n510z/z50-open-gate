"""QEMU only: let WI retire its IMP child before the movie-to-photo layout switch."""

import struct

from s205_release import RUNTIME, require

PID = 27
TAG = 0x11B0000
SWITCH = 0x10121E0C
DELETE = 0x1012652A
CLOSE = 0x100E4F72


def plan(pool, tag, child):
    row = pool["runtime"]
    require(row[1:4] == [0xB0364000, 47824896, 23912448] and pool["base"] == row[1], "Not S203 IMP")
    require(
        pool["fixed_free"] == row[5] == 2 and not row[11] and not row[16] and not row[24], "IMP in use"
    )
    if not row[25]:
        require(not tag, "Stale IMP child")
        return None
    parent = pool["parent_record"]
    require(parent[0] == RUNTIME + 104 * PID and row[25] == 1, "IMP owner")
    if not tag and not parent[11] and not any(parent[1:11]):
        return CLOSE
    require(
        tag == TAG and parent[11] == 1 and parent[1] and not any(parent[2:11]), "Unknown IMP children"
    )
    require(
        child
        and child[0] == tag
        and child[1] == row[1]
        and child[2] == child[3] * child[4]
        and child[2] <= row[2]
        and child[3] == row[3]
        and 0 < child[4] <= 2
        and not child[5],
        "IMP child busy or inconsistent",
    )
    return DELETE


def retire(remote, state, regs):
    # The WI caller has just returned from a BL, under its layout mutex.
    # r0..r3 and lr are volatile. Call WI's destructor with the same stack,
    # returning to the first unexecuted instruction of the pool switch.
    def words(addr, n):
        return list(struct.unpack(f"<{n}I", remote.memory(addr, 4 * n)))

    pool = state["pools"]["27"]
    parent = pool.get("parent_record")
    ptr = parent[1] if parent else 0
    tag = words(0xC261EF4C, 1)[0]
    child = words(ptr, 6) if 0xC0000000 <= ptr < 0xDFFFFFF0 and ptr % 4 == 0 else None
    target = remote.memory(int(regs["r6"], 16), 1)[0]
    details = state["imp_teardown"] = {"tag": tag, "child": child, "target": target}
    require(state["layout"] == 3 and target == 0 and not state["error_mask"], "Unexpected transition")
    entry = plan(pool, tag, child)
    if entry is None:
        return
    require(words(DELETE, 1) == [0x4CF5B510] and int(regs["r15"], 16) == SWITCH, "Not WI teardown")
    packet = bytearray.fromhex(remote.command("g"))
    require(struct.unpack_from("<I", packet, 60)[0] == SWITCH, "Not stopped in layout owner")
    struct.pack_into("<I", packet, 0, PID)
    struct.pack_into("<II", packet, 56, SWITCH | 1, entry)
    require(remote.command("G" + packet.hex()) == "OK", "Cannot call WI")
    details["entry"] = hex(entry)
