"""WI USBW 148: temporary pool capacity test in stock Live View only.

No REC, PRM, sensor, ring instruction, encoder configuration or flash changes.
The S200/S203 guest images are never uploaded. Only three fixed pool descriptors,
the mode table and the child region constructor's data are staged. The
firmware owns the allocation, teardown and all active control blocks.
"""

import argparse
import json
import struct
import sys
import time
from pathlib import Path

from s190_uhd import BASE, ROW5, WI, checked
from s193_pool import COMMON, OLD, POOL, TABLES, layout_for
from s195_switch import (
    BASE_LITERAL,
    BASES,
    LITERAL,
    SHADOW,
    SITES,
    TABLE,
    snapshot,
    valid,
)

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "emulator/reports"
LAB = REPORTS / "s200-evidence/exact-4176"
LAB_SHA = "f133e472b152d3ac9b10e5a64b175b52bf69105160cd7342f47aabef9f62d52d"
RUNTIME = 0xC1F1DBE4
SIZE, APP = 0xD0A0, 0xD1F0
RECS = {27: 0x1136A0E8, 45: 0x1136A94C, 46: 0x1136A964}
OFFSETS = {27: 0x150, 45: 0x170, 46: 0x190}
IMP_LITERAL = 0x101268FC
CHILD = layout_for(704)
DESCS = {
    27: (104, 0x2D9C000, 0x16CE000, 0, 0xB0364000, 0x700),
    45: (104, 0x25464000, 0x18D9800, 24, 0x8AF00000, 0x701),
    46: (104, 0x2144000, 0x10A2000, 0, 0xB96DD000, 0x700),
}
RESERVE_LAB = REPORTS / "s203-evidence/reserve-4176"
RESERVE_SHA = "0f605934a656d105aeaf8951376c8c711805df2af07432c7471fa116cbc42e88"
RESERVE_DESCS = {**DESCS, 46: (104, 0x2C5A000, 0x162D000, 0, 0xB8BC7000, 0x700)}
# S209. Keep the end of 2E fixed. Two 24 MiB slots include row and plane padding.
PADDED_DESCS = {**RESERVE_DESCS, 46: (104, 0x3000000, 0x1800000, 0, 0xB8821000, 0x700)}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def min_battery():
    """Battery floor for experimental takes. Z50_MIN_BATTERY, default 40, never below 30."""
    import os
    return max(30, int(os.environ.get("Z50_MIN_BATTERY", "40")))


def pack(seq):
    return struct.pack(f"<{len(seq)}I", *seq)


def stock(addr, count):
    return struct.unpack_from(f"<{count}I", IMAGE, addr - BASE)


IMAGE = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)


def verify_map(*, reserve=False, padded=False):
    require(not padded or reserve, "Padded map requires S203")
    folder, digest, descs = (
        (RESERVE_LAB, RESERVE_SHA, RESERVE_DESCS) if reserve else (LAB, LAB_SHA, DESCS)
    )
    lab = checked(folder / "uhd25.lab", digest)
    ptrs = stock(TABLES[3], 81)
    for pid, addr in RECS.items():
        require(
            ptrs[pid] == addr and struct.unpack_from("<6I", lab, addr - BASE) == descs[pid],
            f"Unexpected descriptor {pid}",
        )
    if padded:
        descs = PADDED_DESCS
        require(descs[46][2] >= 4320 * 2804 * 2 and descs[46][4] % 4096 == 0,
                "Secondary pool cannot hold padded 4176")
        require(descs[27] == RESERVE_DESCS[27] and descs[45] == RESERVE_DESCS[45]
                and all(descs[46][i] == RESERVE_DESCS[46][i] for i in (0, 3, 5)),
                "Unexpected padded descriptor")
    lo, hi = 0x8AF00000, 0xBB821000
    for tab in (COMMON, TABLES[3]):
        for pid, ptr in enumerate(stock(tab, 81)):
            if not ptr or (tab == TABLES[3] and pid in RECS):
                continue
            _, length, _, _, base, _ = stock(ptr, 6)
            require(not length or base >= hi or base + length <= lo, f"Overlapping pool {pid}")
    end = lo
    for desc, slots in ((descs[45], 24), (descs[27], 2), (CHILD, 4), (descs[46], 2)):
        require(desc[4] >= end and desc[1] == desc[2] * slots, "Invalid pool boundary")
        end = desc[4] + desc[1]
    require(
        end == hi
        and descs[27][2] >= 4192 * 2796 * 2
        and descs[45][1] >= 34 * 18170880
        and descs[46][2] >= 4176 * 2784 * (4 if reserve else 3) // 2,
        "Insufficient capacity",
    )
    return descs


def inputs(c, *, reserve=False, padded=False):
    """Verify the live WI tables, including the two unmodified layouts."""
    descs = verify_map(reserve=reserve, padded=padded)
    for tab in (COMMON, TABLES[2], TABLES[3]):
        require(tuple(c.words(tab, 81)) == stock(tab, 81), "Unexpected pool table")
    for addr in (*RECS.values(), stock(COMMON, 81)[POOL]):
        require(tuple(c.words(addr, 6)) == stock(addr, 6), "Unexpected WI descriptor")
    for site in SITES:
        require(tuple(c.words(site - 4, 2)) == TABLES[2:], "Unexpected mode pointers")
    require(
        c.word(IMP_LITERAL) == RECS[27] and c.word(BASE_LITERAL) == BASES and c.word(LITERAL) == OLD[2],
        "Unexpected constructor inputs",
    )
    table = list(stock(TABLES[3], 81))
    blob = bytearray(0x1A8)
    for pid, offset in OFFSETS.items():
        table[pid] = TABLE + offset
        blob[offset : offset + 24] = pack(descs[pid])
    blob[:324] = pack(table)
    shadow = list(c.words(BASES, POOL + 1))
    require(
        (shadow[22], shadow[26], shadow[34]) == (0x8708C000, 0x88A14400, OLD[4]),
        "Unexpected shared bases",
    )
    shadow[POOL] = CHILD[4]
    for addr, count in ((TABLE, len(blob) // 4), (SHADOW, len(shadow))):
        require(
            sum((x ^ 0x55555555).bit_count() for x in c.words(addr, count)) <= 10 * count,
            "Scratch in use",
        )
    return {
        TABLE: bytes(blob),
        SHADOW: pack(shadow),
        **{a: pack([TABLE]) for a in SITES},
        IMP_LITERAL: pack([TABLE + OFFSETS[27]]),
        BASE_LITERAL: pack([SHADOW]),
        LITERAL: pack([CHILD[2]]),
    }


def pools(c):
    return {k: c.words(RUNTIME + 104 * k, 8) for k in RECS}


def check_pools(data, desc):
    for k, item in desc.items():
        row = data[k]
        require(
            row[1:4] == [item[4], item[1], item[2]] and row[5] == item[1] // item[2],
            f"Pool {k:#x} shape mismatch: {row}",
        )


def check_child(s, layout, large):
    require(
        valid(s, False, layout=layout)
        if not large
        else (
            s["layout"] == 3
            and s["active"] == 1
            and s["slot"] == CHILD[2]
            and s["base"] == OLD[4]
            and s["runtime"][1:4] == [OLD[4], OLD[1], OLD[2]]
            and s["runtime"][5] == 4
            and s["runtime"][7] == OLD[0]
            and not any(s["flags"])
            and s["region"]
            and s["region"][:5] == [s["tag"], CHILD[4], CHILD[1], CHILD[2], 4]
        ),
        f"Child region mismatch: {s}",
    )
    require(s["tag"] == 0x1220000, "Unexpected region tag")


def wait_child(read,layout,attempts=36):
    # On a cancelled REC Wi may switch the layout before the active
    # child pointer. Never restore the table while the old pool is live.
    for attempt in range(attempts):
        state=read()
        try:
            check_child(state,layout,False)
        except ValueError:
            if attempt+1==attempts:
                raise
            time.sleep(0.2)
        else:
            return state
    raise ValueError('empty wait')


def run(c, lc, save, change, *, reserve=False, gate_probe=None, padded=False, wt25=False):
    # S208 owns the gate request and observes the expanded preview. The
    # regular S201/S203 capacity-only CLI never enables that path.
    if gate_probe is not None:
        require(reserve and change and c.prop(0x5001) >= min_battery(), "S208 needs the full reserve and battery")
    if wt25:
        from s230_record import check_wt
        require(gate_probe is not None and padded, "WT only supported for padded trials")
        check_wt(c, paused=True)
    initial_size = 1 if wt25 else 0
    require(
        c.identity() == {"version": 148, "movie_gate": 1}
        and c.prop(0xD1A6) == 1
        and c.word(0x11387FF0) == (0x11E18E01 if wt25 else 0x11E18609)
        and c.prop(0x5001) >= 30
        and c.prop(0xD1A2) == 0
        and c.prop(SIZE) == initial_size
        and c.prop(APP) == 0
        and c.word(lc.P) != lc.P_MAGIC
        and c.word(0xD0395EC0) == c.word(0xD0395EC4)
        and c.word(0xD0395EC4) != 0x3154474F
        and not c.word(0xC18DB680),
        "Not stock idle video",
    )

    def idle():
        st = lc.preview_state(c)
        for _ in range(40):
            if st["rec"] or st["error"] or (st["ready"] == 3 and not st["prep"] and not st["lock"]):
                break
            time.sleep(0.15)
            st = lc.preview_state(c)
        require(
            c.prop(0xD1A6) == 1
            and not any(st[k] for k in ("prep", "rec", "error", "lock"))
            and st["ready"] == 3,
            f"Not idle: {st}",
        )

    def switch(size):
        idle()
        c.set_prop(SIZE, size)
        time.sleep(3)
        idle()
        require(c.prop(SIZE) == size, "Mode switch failed")

    def readback():
        imp_id = 0x1B
        imp = c.words(0xC1F20934 + 56*imp_id, 14)
        imp_region = None
        if imp[11] == 1 and 0xC0000000 <= imp[1] <= 0xDFFFFFE8 and not imp[1] % 4:
            imp_region = c.words(imp[1], 6)
        return {
            "imp_owner": {"parent": imp, "child": imp_region,
                          "tag": c.word(0xC261EF4C), "busy": c.word(RUNTIME+104*imp_id+100)},
            "size": c.prop(SIZE),
            "app": c.prop(APP),
            "child": snapshot(c.words),
            "pools": pools(c),
            "gate": c.words(0xD0395EC0, 2),
            "row": c.words(0xC18FA850, 8),
            "tg": c.word(0x2006123C),
            "ring": c.word(0x100AE42C),
            "prm": c.word(lc.P),
            "preview": lc.wait_preview(c),
        }

    idle()
    before = readback()
    save("before", before)
    check_pools(before["pools"], {k: stock(a, 6) for k, a in RECS.items()})
    check_child(before["child"], 3, False)
    require(
        before["tg"] == 3174 and before["ring"] == 0x213CB929 and tuple(before["row"]) == ROW5,
        "Unexpected geometry",
    )
    staged = inputs(c, reserve=reserve, padded=padded)
    originals = {a: c.read(lc.alias(a), len(b)) for a, b in staged.items()}
    require(all(c.read(a, len(b)) == b for a, b in originals.items()), "Alias mismatch")
    save("undo", {hex(lc.alias(a)): b.hex() for a, b in originals.items()})
    if not change:
        return
    dirty = []
    request = 0xD0395EC0
    gate_dirty = False

    def put(a, data):
        c.write(lc.alias(a), data)
        require(
            c.read(lc.alias(a), len(data)) == data and c.read(a, len(data)) == data,
            f"Readback failed {a:#x}",
        )

    def undo(addresses):
        for a in reversed(dirty.copy()):
            if a in addresses:
                try:
                    put(a, originals[a])
                except (OSError, RuntimeError):
                    # An ACK may be lost after a successful write. Continue only
                    # if both views match the saved bytes from this session.
                    old = originals[a]
                    if c.read(lc.alias(a), len(old)) != old or c.read(a, len(old)) != old:
                        raise
                dirty.remove(a)

    try:
        c.set_prop(APP, 1)
        switch(7)
        check_child(snapshot(c.words), 2, False)
        current = inputs(c, reserve=reserve, padded=padded)
        # BASES contains mode-dependent entries. The three shared bases
        # were checked in inputs(). Take the complete copy while in FHD.
        require(
            all(staged[a] == current[a] for a in staged if a != SHADOW),
            "Inputs changed during mode switch",
        )
        staged = current
        for a, data in staged.items():
            require(c.read(lc.alias(a), len(data)) == originals[a], "Changed before write")
            dirty.append(a)
            put(a, data)
        if gate_probe is not None:
            require(c.words(request, 2) == before["gate"], "Gate changed during staging")
            gate_dirty = True
            c.write(request, b"OGT1")
            require(c.word(request) == 0x3154474F, "Gate request rejected")
        switch(1)
        live = readback()
        save("expanded", live)
        check_pools(live["pools"], PADDED_DESCS if padded else RESERVE_DESCS if reserve else DESCS)
        check_child(live["child"], 3, True)
        require(
            all(live[k] == before[k] for k in ("ring", "row", "prm"))
            and live["gate"] == ([0x3154474F] * 2 if gate_probe is not None else before["gate"]),
            "Unexpected change to recording inputs",
        )
        if gate_probe is not None:
            require(live["tg"] == 3780 and live["size"] == live["app"] == 1, "Gate not active")
            gate_probe(c, live)
    finally:
        idle()
        if gate_dirty:
            try:
                c.write(request, pack(before["gate"][:1]))
            except (OSError, RuntimeError):
                if c.word(request) != before["gate"][0]:
                    raise
            require(c.word(request) == before["gate"][0], "Gate restore failed")
        undo((BASE_LITERAL, LITERAL))
        if dirty and c.prop(SIZE) != 7:
            switch(7)
        if dirty:
            wait_child(lambda: snapshot(c.words),2)
            idle()
            require(c.prop(SIZE)==7 and c.prop(APP)==1, "Unexpected state during pool restore")
        undo((*SITES, IMP_LITERAL))
        if c.prop(SIZE) != initial_size:
            switch(initial_size)
        if c.prop(APP) != 0:
            c.set_prop(APP, 0)
        undo((TABLE, SHADOW))
        after = readback()
        save("after", after)
        check_child(after["child"], 3, False)
        check_pools(after["pools"], {k: stock(a, 6) for k, a in RECS.items()})
        require(
            all(after[k] == before[k] for k in ("size", "app", "ring", "row", "prm", "gate", "tg"))
            and all(c.read(lc.alias(a), len(b)) == b for a, b in originals.items()),
            "Restore mismatch",
        )
        save("recheck", {"restored": True, "battery": c.prop(0x5001), "preview": lc.wait_preview(c)})


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--capacity-only", action="store_true")
    ap.add_argument(
        "--reserve-4176", action="store_true", help="Use the fixed S203 secondary allocation"
    )
    args = ap.parse_args()
    args.folder.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(ROOT / "mv10/apps/live"))
    import c2
    import livecore as lc
    from s181_storage import storage

    def save(name, data):
        with (args.folder / (name + ".json")).open("x") as f:
            json.dump(data, f, indent=2)
        print(name, flush=True)

    with lc.WpdCamera(require_vid="vid_04b0&pid_0444") as cam:
        info = cam.device_info()
        require(
            info["model"].strip() == "Z 50"
            and info["version"] == "V2.60"
            and not c2.HOLD.exists()
            and not lc.load_state()["applied"]
            and storage(cam)[0]["free"] > 3000000000,
            "Camera preflight",
        )
        run(lc.Cam(cam), lc, save, args.capacity_only, reserve=args.reserve_4176)
