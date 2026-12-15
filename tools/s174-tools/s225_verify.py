"""Cross-check the QEMU binary, MOV audit, WI owners, and archived IMP allocations."""
import json
import sys
from pathlib import Path

import s224_validate
import s225_capacity
import s225_returns
from s202_ring import require


def verify(folder):
    session = json.loads((folder / "session.json").read_bytes())
    origin = session["audit"][0]["provenance"]
    require(origin["binary_matches_build_manifest"] and origin["source_matches_build_manifest"],
            "build manifest mismatch")
    trace = json.loads((folder / "trace.json").read_bytes())
    h = trace["uhd25"]["width_control"]
    owners = s225_returns.audit(trace)
    capacity = s225_capacity.report(folder)
    result = s224_validate.audit(folder)
    for name, data in (("returns",owners),("capacity",capacity),("audit225",result)):
        (folder / (name+".json")).write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
    log = (folder/"devices.log").read_text(errors="replace")
    require("Z50_H264_ERROR" not in log and "Z50_AVC_IIP_TIMEOUT" not in log, "encoder failed")
    require(log.count("Z50_IIP_DEFER ") == log.count("Z50_IIP_RESCAN "), "lost deferred slot")
    final = dict(height=h, qemu_sha256=origin["qemu"]["sha256"],
                 firmware_sha256=origin["firmware"]["sha256"], camera=False,
                 session_verified=result["session_verified"],
                 deferred=log.count("Z50_IIP_DEFER "), rescans=log.count("Z50_IIP_RESCAN "),
                 clips=[])
    for c,r in zip(result["clips"],owners,strict=True):
        require(r["zero"] and c["stop"]["drain_gap"] == len(r["drain"]["detached"]),
                "unknown outstanding descriptor")
        final["clips"].append(dict(frames=c["frames"], descriptors=r["descriptors"],
            drain=r["drain"], final_by_bit1=r["final_by_bit1"], final_by_bit2=r["final_by_bit2"],
            fat_delta_ms=c["fat_delta_ms"], file_sha256=c["sha256"]))
    (folder/"summary225.json").write_text(json.dumps(final,indent=2)+"\n",encoding="utf8")
    return final


if __name__ == "__main__":
    for name in sys.argv[1:]:
        summary = verify(Path(name))
        print(name,summary["session_verified"],[c["frames"] for c in summary["clips"]])
        require(summary["session_verified"], "failed original session checks")
