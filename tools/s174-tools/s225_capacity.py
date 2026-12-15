"""Compare archived physical Guard recordings and WI input sizes in QEMU. No USB."""
import json
import sys
from pathlib import Path

from s203_refs import LIMITS
from s204_transition import check_ownership
from s202_ring import require

REPORTS = Path(__file__).resolve().parents[2]/"emulator/reports"
GUARDS = ("s208-evidence/guard1", "s209-evidence/guard3",
          "s210-evidence/guard-rate", "s210-evidence/guard72")
REFS = tuple(a for a,b in LIMITS)
GUARD = 3984*2560*3//2


def load(folder, name):
    return json.loads((folder/(name+".json")).read_bytes())


def overlap(snapshot, size):
    start, length = snapshot["pools"]["27"][1:3]
    end = start+length
    for addr in REFS:
        if addr < end and start < addr+size:
            return True
    check_ownership(snapshot, REFS, size)
    return False


def physical(folder, size, guard):
    states = ["before", "expanded", "after"] if guard else ["before", "expanded"]
    snapshots = [load(folder,k) for k in states]
    flags = [overlap(s,size) for s in snapshots]
    require(flags == [True, False, True][:len(states)], "unexpected IMP ownership")
    result = dict(imp_conflict=dict(zip(states,flags)),
                  ref1_offset_before=REFS[1]-snapshots[0]["pools"]["27"][1])
    if guard:
        data = load(folder,"during")
        cfg = [int(x,16) for x in data["movie_cfg"]]
        refs = [int(x,16) for x in data["refs"]]
        require(tuple(cfg[8:10]) == tuple(refs[:2]) == REFS and refs[3] == GUARD
                and data["coded"] == [3840,2560], "unexpected live references")
        verify = load(folder,"verified")
        require(verify["size"] == data["coded"] and verify["decoded"] and verify["all_pts"]
                and verify["rate"] == "25/1" and verify["frames"] == 150, "Guard clip")
        result.update(frames=verify["frames"], input_bytes=refs[3])
    return result


def inspect(rows, size):
    buffers = [e["wi_avc_buffers"] for e in rows if e["name"] == "0x102772ee"
               and e["mode"] == 16 and "encoder_input" in e]
    require(buffers and all(tuple(v[8:10]) == REFS and v[4]+v[5] == LIMITS[0][1]
                            and v[4] == REFS[0] for v in buffers), "WI reference mismatch")
    first = next((i for i,v in enumerate(buffers) if v[11]),len(buffers))
    require(first < len(buffers) and all(v[11] == size for v in buffers[first:]),
            "unstable WI input size")
    return dict(samples=len(buffers), initializing=first, valid_size=len(buffers)-first)


def report(folder):
    tr = load(folder,"trace")
    h = tr["uhd25"]["width_control"]
    require(h in (1984,2176), "not a width control")
    # The 4:2:2 +20 scenario is a budget, not an observation of reference DMA.
    need = 4320*(h+20)*2
    size = 4320*h*3//2
    split = tr["lv_returns"][0]["event_count"]
    return dict(qemu_height=h, input_bytes=size, input_reduction_vs_guard=GUARD-size,
                references=[hex(v) for v in REFS], estimated_bytes_422_plus20=need,
                estimated_slack=[b-a-need for a,b in LIMITS], hardware_dma_extent_measured=False,
                archive={name:physical(REPORTS/name, need, name in GUARDS)
                         for name in (*GUARDS,"s214-evidence/take25")},
                qemu=[inspect(rows,size) for rows in (tr["events"][:split],tr["events"][split:])])


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        folder = Path(arg)
        result = report(folder)
        (folder/"capacity.json").write_text(json.dumps(result,indent=2)+"\n","utf8")
        print(folder.name, result["qemu"], result["estimated_slack"])
