"""Reconcile WI's pending count, IIP jobs and both descriptor owners on each REC."""
import json
import sys
from pathlib import Path

from s202_ring import require

INC, DEC = "0x10149648", "0x1014901c"
SET, CLEAR, REMAIN = "0x10149754", "0x1014904e", "0x10142bbc"
SUBMIT, FINISH, DRAIN = "0x100b0116", "0x1020cc66", "0x10209718"


def reconcile(events):
    drains = [i for i,e in enumerate(events) if e["name"] == DRAIN and e["prep"] == 6]
    require(len(drains) == 1, "need one STOP")
    stop = drains[0]
    starts = [i for i,e in enumerate(events[:stop]) if e["name"] == SET
              and e.get("descriptor_seq") == 1 and e.get("descriptor_mask") == 0
              and e["prep"] in (1,2,3)]
    require(len(starts) == 1, "need a traced REC epoch")
    begin = max((i for i in range(starts[0]) if events[i]["name"] == INC), default=-1)
    require(begin >= 0 and events[begin]["stop_count"] == 0, "missing first allocation")
    end = next((i for i in range(stop+1,len(events)) if events[i]["prep"] != 6),len(events))
    active = {}
    records = []
    pending = 0
    allocation = None
    snapshot = None
    waits = []
    for i in range(begin,end):
        e = events[i]
        pc = e["name"]
        if pc not in (INC,DEC,SET,CLEAR,REMAIN,SUBMIT,FINISH,DRAIN):
            continue
        require(e["stop_count"] == pending and e["error_mask"] == 0, f"counter mismatch at {i}")
        r = e["regs"]
        if pc == INC:
            require(i < stop and allocation is None and e["saved_lr"] == "0x10144f27"
                    and int(r["r4"],16) == pending+1, "unexpected allocation")
            allocation = i
            pending += 1
        elif pc == DRAIN:
            require(allocation is None and len(active) == pending, "unassigned at STOP")
            detached = [v["tag"] for v in active.values() if "finish" in v]
            q = e["wi_iip_queues"]
            require(q == [0,0,pending-len(detached)], "unexplained STOP gap")
            snapshot = dict(event=i, pending=pending, queue=q[2], detached=detached,
                            active=[v["tag"] for v in active.values()])
        elif pc in (SET,CLEAR):
            addr,tag = e["descriptor_addr"],e["descriptor_seq"]
            if pc == SET and e["descriptor_mask"] == 0:
                require(allocation is not None and addr not in active and int(addr,16)
                        and tag == len(records)+1, "lost or reused descriptor")
                item = dict(tag=tag, addr=addr, inc=allocation, mask=0)
                active[addr] = item
                records.append(item)
                allocation = None
            v = active.get(addr)
            require(v and v["tag"] == tag and v["mask"] == e["descriptor_mask"], "stale owner")
            if pc == SET:
                bit = int(r["r1"],16)
                require(bit in (1,2) and v["mask"] == bit-1 and r["r4"] == addr
                        and "add"+str(bit) not in v, "duplicate ownership")
                v["add"+str(bit)] = i
                v["mask"] |= bit
            else:
                bit = int(r["r6"],16)
                require(bit in (1,2) and v["mask"] & bit and "add2" in v
                        and int(r["r4"],16) == v["mask"] and r["r5"] == addr
                        and (bit == 1 or "finish" in v), "invalid release")
                v["clear"+str(bit)] = i
                v["mask"] ^= bit
                if bit == 2:
                    # The callback reports the mask sampled at clear2. The
                    # other task can drop bit 1 before we see that callback.
                    v["after2"] = v["mask"]
        elif pc in (SUBMIT,FINISH):
            j = e["grid_job"]
            v = active.get(hex(j["owner"]))
            stage = "submit" if pc == SUBMIT else "finish"
            require(v and v["tag"] == j["tag"] and v["mask"] & 2
                    and stage == j["stage"] and stage not in v and "finish" not in v,
                    "unexpected IIP job")
            v[stage] = i
        elif pc == REMAIN:
            v = active.get(r["r7"])
            require(v and "clear2" in v and "remaining" not in v
                    and e["return_remaining"] == v["after2"], "incorrect return mask")
            v["remaining"] = v["after2"]
            if v["mask"] == 1 and e["wi_iip_queues"] == [0,0,pending-1]:
                waits.append(dict(event=i, tag=v["tag"], pending=pending, queued=pending-1,
                                  prep=e["prep"], tick=e.get("iip_frame")))
        elif pc == DEC:
            reg = {"0x101427ff":"r5", "0x10142c21":"r7"}.get(e["saved_lr"])
            v = active.get(r.get(reg))
            require(v and v["mask"] == 0 and "remaining" in v
                    and reg == ("r5" if v["remaining"] else "r7")
                    and int(r["r4"],16) == pending-1, "wrong final owner")
            v["dec"] = i
            del active[v["addr"]]
            pending -= 1
    require(snapshot and not active and pending == 0 and events[end-1]["stop_count"] == 0
            and events[end-1]["prep"] == 6, "incomplete STOP")
    require(all("submit" in v for v in records[:-1]), "missing submission before tail")
    return dict(descriptors=len(records), final_by_bit1=sum(v["remaining"] for v in records),
                final_by_bit2=sum(not v["remaining"] for v in records),
                drain=snapshot, zero=True, waiting_for_bit1=waits, records=records)


def audit(trace):
    split = trace["lv_returns"][0]["event_count"]
    return [reconcile(part) for part in (trace["events"][:split],trace["events"][split:])]


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        folder = Path(arg)
        clips = audit(json.loads((folder/"trace.json").read_bytes()))
        (folder/"returns.json").write_text(json.dumps(clips,indent=2)+"\n",encoding="utf8")
        for c in clips:
            print(folder.name, c["descriptors"], c["final_by_bit1"], c["drain"])
