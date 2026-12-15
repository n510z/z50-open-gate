"""QEMU only. Publish the S203 temporary records before WI builds its movie layout.

Leave the common parent active. Only the constructor for its child sees
the alternate base. Do not write a runtime pool or reclaim it at STOP.
"""

import struct

from s190_uhd import write_ram
from s193_pool import OLD, POOL, TABLES, layout_for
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

IMPLIT = 0x101268FC
RECORDS = {27: (0x1136A0E8, 0x150), 45: (0x1136A94C, 0x170), 46: (0x1136A964, 0x190)}
RUNTIME = 0xC1F1DBE4
STAGES = ("before_rec", "allocator", "after_stop")


def stage(remote, words, info):
    from s201_capacity import RESERVE_DESCS, RESERVE_SHA, stock

    from s214_stop import HASH
    expected = HASH[info.get("shadow30",False)] if info.get("og_stop") else RESERVE_SHA
    if "grid20" in info:
        from s216_jobs import GRID20_HASH
        if expected != HASH[False] or info["grid20"]["limit"] != 20:
            raise ValueError("Unexpected grid retention profile")
        expected = GRID20_HASH
        if "width_control" in info:
            from s224_guest import HASH as WIDTH_HASH
            expected = WIDTH_HASH[info["width_control"]]
    if info["lab_sha256"] != expected:
        raise ValueError("Unexpected S203 image")
    before = snapshot(words)
    if (
        before["active"]
        or before["tag"]
        or any(before["flags"])
        or before["slot"] != OLD[2]
        or any(words(a, 1)[0] != TABLES[3] for a in SITES)
        or words(IMPLIT, 1)[0] != RECORDS[27][0]
        or words(BASE_LITERAL, 1)[0] != BASES
    ):
        raise ValueError(f"Unexpected guest handoff {before}")
    table = list(words(TABLES[3], 81))
    if table[POOL]:
        raise ValueError("Common parent already overridden")
    shadow = list(words(BASES, POOL + 1))
    shadow[POOL] = layout_for(704)[4]
    blob = bytearray(0x1A8)
    for pid, (addr, offset) in RECORDS.items():
        if table[pid] != addr or tuple(words(addr, 6)) != RESERVE_DESCS[pid]:
            raise ValueError("Unexpected S203 guest descriptor")
        struct.pack_into("<6I", blob, offset, *RESERVE_DESCS[pid])
        table[pid] = TABLE + offset
    struct.pack_into("<81I", blob, 0, *table)
    write_ram(remote, TABLE, blob)
    write_ram(remote, SHADOW, struct.pack("<35I", *shadow))
    # Restore the original records in this disposable guest. Stale literals
    # must not silently resolve to pre-patched S203 record contents.
    for addr, _ in RECORDS.values():
        write_ram(remote, addr, struct.pack("<6I", *stock(addr, 6)))
    for addr, value in [
        *((a, TABLE) for a in SITES),
        (IMPLIT, table[27]),
        (BASE_LITERAL, SHADOW),
        (LITERAL, layout_for(704)[2]),
    ]:
        write_ram(remote, addr, struct.pack("<I", value))
    info["before_switch"] = before
    info["shadow_records"] = {str(k): hex(table[k]) for k in RECORDS}


def verified_stage(snap):
    from s201_capacity import RESERVE_DESCS

    return (
        valid(snap, False, external=True, q=704)
        and snap["tag"] == 0x1220000
        and all(
            list(snap["pools"][str(k)][1:4]) == [v[4], v[1], v[2]]
            and snap["pools"][str(k)][5] == v[1] // v[2]
            for k, v in RESERVE_DESCS.items()
        )
    )


def verified_stages(info):
    return all(key in info and verified_stage(info[key]) for key in STAGES)


def observe(remote, words, event, info):
    if event.get("name") == "pool_switch" and "before_switch" not in info:
        stage(remote, words, info)
    key = None
    if event["mode"] == 25 and event["prep"] == 0 and event["ready"] == 3:
        key = "after_stop" if "allocator" in info else "before_rec"
    if event["mode"] == 16 and event.get("prep") == 3:
        key = "allocator"
    if key and key not in info:
        snap = snapshot(words)
        snap["pools"] = {str(pid): words(RUNTIME + 104 * pid, 8) for pid in RECORDS}
        if not verified_stage(snap):
            raise ValueError(f"Invalid temporary pools at {key}: {snap}")
        info[key] = snap


def verify_drain(requests, rows, events):
    """Check ordering from key submission to final encoded DMA group.

    The last group can be drained in prep 4 after the key was decoded.
    Do not assume the earlier S203 case of exactly one remaining picture.
    """
    from s202_ring import require

    n = len(rows)
    require(n >= 6 and n % 3 == 0 and len(requests) >= n, "Incomplete final group")
    boundary = next((i for i, e in enumerate(requests) if e["prep"] == 4), len(requests))
    # A late descriptor may cross the phase-6 shutdown barrier. Count it
    # separately, never as an encoded DMA transfer or a phase-4 request.
    closing = next((i for i, e in enumerate(requests) if e["prep"] == 6), len(requests))
    for e in requests[closing:]:
        require(
            e["prep"] == 6
            and e["rec_state"] == 2
            and e.get("prm_magic") == 0
            and any(x["name"] == "0x10209718" and x["prep"] == 6 and x["t"] <= e["t"] for x in events)
            and any("secondary_2e" in x and x["t"] >= e["t"] for x in events),
            "Unverified descriptor during preview shutdown",
        )
    require(
        n - 3 <= boundary <= n <= closing
        and all(e["prep"] == 3 for e in requests[:boundary])
        and all(e["prep"] == 4 and e.get("prm_magic") == 0 for e in requests[boundary:closing]),
        "Unexpected STOP phase",
    )
    require(
        all(e["rec_state"] == 1 for e in requests[boundary:n])
        and len({r["dma_sequence"] for r in rows[-3:]}) == 1,
        "Unexpected DMA group",
    )
    keys = [e for e in events if e.get("key_request", {}).get("key") == "rec"]
    require(
        len(keys) == 2 and keys[1]["prep"] == 3 and keys[1]["rec_state"] == 1, "Missing REC/STOP key"
    )
    stop = keys[1]["t"]
    require(
        requests[n - 6]["t"] <= stop <= requests[n - 1]["t"]
        and all(
            e.get("prm_magic") == (0x314D5250 if e["t"] < stop else 0)
            for e in requests
            if e["t"] != stop
        ),
        "Unexpected PRM transition",
    )
    require(
        boundary < len(requests)
        and any(
            e["name"] == "key_decoded"
            and stop <= e["t"] <= requests[boundary]["t"]
            and e["prep"] == 3
            and e["rec_state"] == 1
            and e.get("prm_magic") == 0
            for e in events
        ),
        "Missing STOP decode",
    )
    return n - boundary


def audit():
    import json

    from s202_ring import audit as check_ring
    from s202_ring import load, require
    from s202_tail import check
    from s203_refs import PLAN203, REPORTS, SHA, register_check

    root = REPORTS / "s204-evidence/transition"
    folder = root / "counter-run"
    info = load(folder, "trace")["uhd25"]
    require(
        info["profile"] == "lab-shadow-4176" and info["lab_sha256"] == SHA and verified_stages(info),
        "Unverified shadow allocation",
    )
    camera = load(REPORTS / "s203-evidence/capacity1", "expanded")
    for key in STAGES:
        snap = info[key]
        require(
            snap["region"][:5] == camera["child"]["region"][:5]
            and snap["runtime"][1:4] == camera["child"]["runtime"][1:4]
            and all(snap["pools"][k][1:4] == row[1:4] for k, row in camera["pools"].items()),
            f"Camera allocation differs at {key}",
        )
    register_check(
        (folder / "devices.log").read_text(errors="replace"),
        load(REPORTS / "s203-evidence", "capacity")["registers"],
    )
    check_ring("counter-run", root=root, plan_dir=PLAN203)
    check(folder)
    ring = load(folder, "ring")
    result = {
        "stages": {k: info[k] for k in STAGES},
        "addresses": info["shadow_records"],
        "decoded": ring["frames"],
        "native_inputs": ring["native_matched_y_uv"],
        "stop": ring["stop"],
        "mov": ring["mov"],
        "qemu": ring["qemu"],
        "scope": "QEMU guest tables from initial mode switch to Live View after STOP. No return to stock pools or physical AVC DMA.",
    }
    (root / "verified.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    audit()
