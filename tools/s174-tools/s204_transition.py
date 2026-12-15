"""Offline WI layout replay using saved S203 captures. No USB or guest startup."""

import json
import struct

import s201_capacity as cap
from s195_switch import RECORD, TABLE
from s198_refs import BASE, REF0, REF1, REPORTS, STEP, run
from s202_ring import load, require
from s203_refs import PLAN203, RUN, SHA

S203 = REPORTS / "s203-evidence"
OUT = REPORTS / "s204-evidence/transition"


def check_ownership(snapshot, refs, size):
    a, b = refs
    imp, n = snapshot["pools"]["27"][1:3]
    require(a + size <= b or b + size <= a, "AVC references overlap")
    require(b + size <= imp or imp + n <= b, "Ref1 overlaps live IMP")
    require(
        a == REF0 and a + size <= 0xF6D0E400 and b == REF1 and b + size <= 0xF4575C00,
        "Unexpected AVC range",
    )


def simulate():
    # Use the physical captures for allocation and the guest trace for REC and STOP.
    folder = S203 / "capacity1"
    before, live, after = [load(folder, s) for s in ("before", "expanded", "after")]
    require(load(folder, "undo") == load(S203 / "reopened", "undo"), "Restore mismatch")
    plan = load(PLAN203, "plan")
    lab = cap.checked(PLAN203 / "uhd25.lab", SHA)
    trace = load(RUN, "trace")
    info = trace["uhd25"]
    require(info["lab_sha256"] == plan["lab_sha256"] == SHA, "Guest provenance")
    descs = cap.verify_map(reserve=True)
    cap.check_pools({int(k): row for k, row in live["pools"].items()}, descs)
    cap.check_child(live["child"], 3, True)
    for s in (before, after):
        cap.check_child(s["child"], 3, False)
        cap.check_pools(
            {int(k): row for k, row in s["pools"].items()},
            {k: cap.stock(addr, 6) for k, addr in cap.RECS.items()},
        )
    shared = TABLE + cap.OFFSETS[46]
    require(shared == RECORD and descs[46] != cap.CHILD, "Check guest and physical scratch layouts")
    for stage in ("before_rec", "allocator", "after_stop"):
        g = info[stage]
        require(g["region"][:5] == live["child"]["region"][:5], "Child placement")
        require(g["runtime"][1:4] != live["child"]["runtime"][1:4], "Recheck parent placement")
    count = plan["region"]["count"]
    slot = plan["region"]["slot"]
    pool = live["pools"]["45"]
    free = pool[2] - count * slot
    require(free >= 0 and pool[2] - 60 * slot < 0, "Ring sizing")
    old = struct.unpack_from("<I", cap.IMAGE, STEP - BASE)[0]
    new = struct.unpack_from("<I", lab, STEP - BASE)[0]
    require((REF0 + new) & 0xFFFFFFFF == REF1 and old == 0xBDD800, "Reference literal")
    events = [e for e in trace["events"] if e.get("mode") == 16 and e.get("encoder_input")]
    sample = {"movie_cfg": list(map(hex, events[0]["wi_avc_buffers"]))}
    # Execute WI reference construction, input group consumption and register writes.
    # run() uses synthetic service boundaries and also probes the stock STOP selector.
    native = run(cap.IMAGE, sample, 4176, 2784, 4320, moved=True)
    control = run(cap.IMAGE, sample, 4176, 2784, 4320, moved=False)
    size = native["packed_input_bytes"]
    refs = [int(x, 16) for x in native["refs"]]
    check_ownership(live, refs, size)
    require(all(e["wi_avc_buffers"][8:10] == refs for e in events), "Reference array")
    require(native["avc_mmio"] == load(S203, "references")["registers"], "Guest AVC bases")
    overlap = size - old
    require(overlap > 0 and control["pitch_based_margin"][0] == -overlap, "Stock reference overlap")
    ring = load(RUN, "ring")
    require(
        ring["frames"] == ring["native_matched_y_uv"] and ring["stop"] == [ring["frames"]],
        "Incomplete encoded sequence",
    )
    for r in ring["rows"]:
        addr = pool[1] + r["slot"] * slot
        require(
            0 <= r["slot"] < count
            and int(r["y"], 16) == addr + 128
            and int(r["uv"], 16) + 4320 * (2784 // 2 - 1) + 4176 <= addr + slot,
            "Frame outside physical 2D",
        )
    stop = ring["traced_2e"]
    require(
        stop
        and all(
            s["prm"][0] == 0
            and int(s["y"], 16) == live["pools"]["46"][1] + s["index"] * live["pools"]["46"][3]
            and s["margin422"] >= 0
            for s in stop
        ),
        "STOP layout",
    )
    return {
        "source_sha256": cap.WI,
        "guest_sha256": SHA,
        "physical_child": live["child"],
        "guest_child": info["before_rec"],
        "scratch_alias": {"address": hex(shared), "physical": "pool 0x2E", "guest": "pool 0x22"},
        "physical_idle_ring_instruction": hex(live["ring"]),
        "guest_ring_instruction": hex(struct.unpack_from("<I", lab, 0x100AE42C - BASE)[0]),
        "ring_count": count,
        "ring_spare": free,
        "stock_count_shortfall_if_resized": 60 * slot - pool[2],
        "checked_inputs": ring["frames"],
        "reference_samples": len(events),
        "registers": native["avc_mmio"],
        "stock_step": hex(old),
        "guest_step": hex(new),
        "reference_overlap_if_stock_pitch420": overlap,
        "ref1_in_old_imp": REF1 - before["pools"]["27"][1],
        "stop": stop,
        "required_order": [
            "Retire old IMP first",
            "Validate expanded pools and child",
            "Use reduced ring count and separate reference regions before AVC construction",
            "Split preview and retain memory while draining AVC",
            "Only release temporary pools once all clients are idle",
        ],
        "limits": "Joined captures, not a continuous live transition. Physical parent lifetime, reference DMA spans, controller state, T2 timing and STOP release ordering unmeasured.",
        "physical_rec_verified": False,
    }


if __name__ == "__main__":
    result = simulate()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.json").write_text(json.dumps(result, indent=2))
    print(result["checked_inputs"], result["registers"], result["ring_spare"])
