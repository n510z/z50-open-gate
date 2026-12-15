"""Check the first closed MOV of an interrupted S224 guest using the retained logs."""
import hashlib
import json
from pathlib import Path

from s202_ring import require
from s206_cycle import check_writes, correlate
from s207_repeat import decode, picture_clock
from s212_mov import dimensions
from s213_guest import setup
from s215_planes import compare, geometry
from s220_grid import lifetime
from s224_validate import borders


def recovered(folder):
    raw = (folder/"events-1.log").read_text("utf8").splitlines()
    events = [json.loads(line) for line in raw if line.startswith("{") and line.endswith("}")]
    rec = [i for i,e in enumerate(events) if e.get("key_request", {}).get("key") == "rec"]
    require(len(rec) == 3, "unfinished second take expected")
    events = events[:rec[2]]
    log = (folder/"devices.log").read_text(errors="replace").split("Z50_IIP_NEW_CAPTURE ",1)[0]
    path = folder/"fat-001.mov"
    fat = json.loads((folder/"fat.json").read_bytes())["movies"][0]
    require(hashlib.sha256(path.read_bytes()).hexdigest() == fat["sha256"], "FAT mismatch")
    meta = dimensions(path)
    require(meta["geometry_equal"] and meta["avc_decoded"] == [4176,2176], "MOV sizes")
    require(meta["previews"]["NCVW"] == [3840,2160], "preview")
    markers, audio = decode(path,25,57,height=2176)
    dma = correlate(log,markers)
    require(not dma["anomalies"] and markers == list(range(57)), "unexpected delivery")
    grid = lifetime(events,20,shape=(35,18))
    del grid["rows"]
    lv = [e["t"] for e in events[rec[1]:] if e["mode"] == 25 and e["prep"] == 0
          and e["ready"] == 3 and e["lock"] == e["error_mask"] == e.get("rec_state") == 0]
    require(lv and "Z50_H264_STOP frames=57 " in log, "STOP not observed")
    return dict(scope="First MOV recovered from interrupted QEMU pair only. No second STOP or photo exit.",
                sha256=fat["sha256"], mov=meta, pcm_pairs=audio, chart=borders(path,2176,57),
                dma=dma, grid=grid, planes=compare(log,events,geometry(4176,2176),34),
                wi=check_writes(log,57), clock=picture_clock(log,25,57),
                setup=setup(log), first_idle_lv_s=lv[0])


if __name__ == "__main__":
    folder = Path(__file__).resolve().parents[2]/"emulator/reports/s224-evidence/recovered"
    result = recovered(folder)
    (folder/"first.json").write_text(json.dumps(result, indent=2)+"\n", "utf8")
    print(result["clock"], result["chart"])
