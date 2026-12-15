"""Physical Z50 WI test of the S203 buffer map with the Open Gate sensor request.

No recording or flash writes. Start with the video selector and stock UHD30.
"""

import argparse
import json
import struct
import sys
import time
from pathlib import Path

from s201_capacity import ROOT, pack, require, run
from s208_sensor import snapshot


def vo(c):
    profile = c.words(0xC18FAE0C, 42)
    data = pack(profile)
    return {
        "words": profile,
        "mode": data[0],
        "correction": struct.unpack_from("<b", data, 0x69)[0],
        "lines": struct.unpack_from("<H", data, 0x9C)[0],
        "ticks": struct.unpack_from("<H", data, 0xA2)[0],
        "timing": snapshot(c),
    }


def inspect(c, state):
    p = state["imp_owner"]
    require(
        p["tag"] == 0x11B0000 and p["child"][:5] == [p["tag"], 0xB0364000, 47824896, 23912448, 2],
        "IMP region mismatch",
    )
    results = []
    for _ in range(8):
        require(c.word(0xC1816A40) == 0 and not c.word(0xC24DFB0C), "Recorder busy or error")
        results.append(vo(c))
        time.sleep(0.1)
    require(all(row["timing"]["rows"] == 3780 for row in results), "Unexpected readout")
    require(results[-1]["timing"]["seq"] > results[0]["timing"]["seq"], "Preview stopped")
    return results


def min_battery():
    """Battery floor for experimental takes. Z50_MIN_BATTERY, default 40, never below 30."""
    import os
    return max(30, int(os.environ.get("Z50_MIN_BATTERY", "40")))


def trial(folder, probe=inspect, *, padded=False, before_probe=None, wt25=False, nr_off=False):
    sys.path.insert(0, str(ROOT / "mv10/apps/live"))
    import c2
    import livecore as lc
    from s181_storage import storage

    folder.mkdir(parents=True, exist_ok=False)

    def save(k, data):
        with (folder / (k + ".json")).open("x") as out:
            json.dump(data, out, indent=2)
        print(k, flush=True)

    def gate(c, state):
        save("gate", probe(c, state))

    with lc.WpdCamera(require_vid="vid_04b0&pid_0444") as cam:
        info = cam.device_info()
        require(
            info["model"].strip() == "Z 50"
            and info["version"] == "V2.60"
            and not c2.HOLD.exists()
            and not lc.load_state()["applied"]
            and storage(cam)[0]["free"] > 4000000000,
            "Camera preflight",
        )
        c = lc.Cam(cam)
        require(
            c.identity() == {"version": 148, "movie_gate": 1} and c.prop(0x5001) >= min_battery(),
            f"USBW 148 and battery >= {min_battery()}% required",
        )
        save("stock", vo(c))
        if before_probe is not None:
            before_probe(c)
        if wt25:
            from contextlib import nullcontext
            from s230_record import reserve_scratch, noise_control
            with (noise_control(c,save) if nr_off else nullcontext()), reserve_scratch(c, save):
                run(c, lc, save, True, reserve=True, gate_probe=gate, padded=padded, wt25=True)
        else:
            run(c, lc, save, True, reserve=True, gate_probe=gate, padded=padded)
    with lc.WpdCamera(require_vid="vid_04b0&pid_0444") as cam:
        c = lc.Cam(cam)
        require(c.identity() == {"version": 148, "movie_gate": 1}, "Camera changed")
        before = json.loads((folder / "before.json").read_bytes())
        require(
            c.prop(0xD0A0) == (1 if wt25 else 0) and c.prop(0xD1F0) == 0
            and c.words(0xD0395EC0, 2) == before["gate"]
            and c.word(0x2006123C) == 3174
            and c.word(lc.P) == before["prm"],
            "Re-open failed",
        )
        save("reopened", {"preview": lc.wait_preview(c), "vo": vo(c), "battery": c.prop(0x5001)})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--camera", type=Path, required=True)
    p.add_argument("--padded-2e", action="store_true", help="S209: two 24 MiB secondary buffers")
    args = p.parse_args()
    trial(args.camera, padded=args.padded_2e)
