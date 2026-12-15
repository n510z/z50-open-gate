"""Read-only stock-mode baseline from original camera logs and MOV files."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from s213_analysis import control, movie

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT/"emulator/reports"
RUNS = ("s213-evidence/control","s214-evidence/control","s219-evidence/stock30",
        "s219-evidence/burst30","s222-evidence/stock30")


def require(ok, what):
    if not ok:
        raise ValueError(what)


def baseline():
    probe = ROOT/"mv10/evidence/camera/HWPROBE-4-2026-11-14.TXT"
    text = probe.read_text(errors="replace")
    values = dict(re.findall(r"^([A-Z0-9_]+)=(\d+)\s*$",text,re.M))
    def number(key):
        return int(values[key])
    freq = [(int(core),int(n)/10) for core,n in re.findall(r"CORE=(\d+) MHZ_X10=(\d+)",text)]
    require(len(freq)==8 and {x[0] for x in freq}=={0,1},"short CPU probe")
    mem = {name:[number(stage+"_"+name+"_4MB_MB_PER_S") for stage in ("STOCK","PREFETCH","BACK")]
           for name in ("MEMCPY","READ")}
    cpu = dict(cores=number("CORES_IN_CLUSTER"),chain_mhz=number("CORE_MHZ_X10_BY_CHAIN")/10,
               pmu_mhz=number("CORE_MHZ_X10_BY_PMU")/10, samples_core_mhz=freq,
               spin_single=number("SPIN_ALONE"),parallel=[number("SPIN_MAIN_WITH_WORKER"),number("SPIN_WORKER")],
               MBps_stock_prefetch_restored=mem,rec_cpu_busy_percent=None,
               scope="Separate HWPROBE microbenchmark. No simultaneous REC idle time or DDR utilization.")
    cpu["spin_ratio"]=round(sum(cpu["parallel"])/cpu["spin_single"],3)
    clips=[]
    distributions = {k:Counter() for k in ("pending","iip","in_ring","out_ring","gap")}
    for name in RUNS:
        folder=REPORTS/name
        raw=(folder/"timeline.jsonl").read_bytes()
        rows=[json.loads(line) for line in raw.splitlines()]
        verify=json.loads((folder/"verified.json").read_bytes())
        info=json.loads((folder/"transfer.json").read_bytes())
        require(verify["rate"]=="30000/1001" and verify["size"]==[3840,2160]
                and verify["decoded"] and verify["all_pts"] and verify["rate_hz"]==48000,
                "not the verified stock UHD control")
        require((folder/"camera.mov").stat().st_size==info["size"],"MOV size")
        avc=movie(folder)  # Re-check SHA-256 and parse original video packets.
        for row in rows:
            pending = row["capture"][4]
            iip = row["iip"][2]
            for k,value in (("pending",pending),("iip",iip),("gap",pending-iip)):
                distributions[k][value]+=1
            for k,n in (("in_ring",30),("out_ring",180)):
                w,r = row[k][2:]
                require(0<=w<n and 0<=r<n,"invalid ring")
                distributions[k][(w-r)%n]+=1
        clips.append(dict(source=name,name=info["name"],mov_sha256=info["sha256"],
                          log_sha256=hashlib.sha256(raw).hexdigest(),frames=verify["frames"],
                          seconds=verify["duration"],mov_MBps=round(info["size"]/verify["duration"]/1e6,3),
                          avc=avc, queues=control(rows)))
    irq=json.loads((REPORTS/"s211-evidence/budget.json").read_bytes())["irq"]
    timing=[]
    for sample in irq:
        if sample["width"]!=3840 or sample["height"]!=2160 or not sample["median_ms"]:
            continue
        ms=sample["median_ms"]
        timing.append(dict(log=sample["log"],event_ms=ms, spacing_ms=sample["completion_spacing_ms"],
                           interval_fraction=round(ms/sample["completion_spacing_ms"],5)))
    return dict(cpu=cpu,clips=clips,histograms={k:dict(sorted(v.items())) for k,v in distributions.items()},
                polls=sum(distributions["pending"].values()),frames=sum(x["frames"] for x in clips),
                seconds=round(sum(x["seconds"] for x in clips),5),separate_enctest2=timing,
                visible_NV12_MBps_per_pass=round(3840*2160*1.5*30000/1001/1e6,3),
                scope="Stock settings on WI with USB instrumentation. Non-atomic samples. "
                      "Per-pass payload excludes padding, rereads and other stages. "
                      "ENCTEST2 event time is not a processor utilization counter.")


if __name__=="__main__":
    data=baseline()
    path=REPORTS/"s227-evidence/stock.json"
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
    print(data["polls"],data["frames"],data["seconds"],data["histograms"])
