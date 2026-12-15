"""Record stock 4K only. PTP controls and read-only USBW sampling, no RAM changes."""

import argparse
import json
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def handles(cam):
    data, resp = cam.read(0x1007, (0xFFFFFFFF, 0, 0))
    require(resp[0] == 0x2001, "GetObjectHandles")
    count = struct.unpack_from("<I", data)[0]
    return set(struct.unpack_from(f"<{count}I", data, 4))


def main(folder, *, timing_probe=None):
    sys.path.insert(0, str(ROOT / "mv10/apps/live"))
    import c2
    import livecore as lc
    from s181_storage import storage

    folder.mkdir(parents=True, exist_ok=False)

    def save(key, out):
        (folder / (key + ".json")).write_text(json.dumps(out, indent=2), encoding="utf8")

    with lc.WpdCamera(require_vid="vid_04b0&pid_0444") as cam:
        info = cam.device_info()
        require(info["model"].strip() == "Z 50" and info["version"] == "V2.60", "device")
        c = lc.Cam(cam)

        def state():
            return {
                "identity": c.identity(),
                "battery": c.prop(0x5001),
                "size": c.prop(0xD0A0),
                "app": c.prop(0xD1F0),
                "selector": c.prop(0xD1A6),
                "space": storage(cam)[0]["free"],
                "tg": c.word(0x2006123C),
                "gate": c.words(0xD0395EC0, 2),
                "prm": c.word(lc.P),
                "preview": lc.wait_preview(c),
            }

        orig = state()
        save("before", orig)
        require(
            orig["identity"] == {"version": 148, "movie_gate": 1}
            and orig["selector"] == 1
            and orig["app"] == orig["size"] == 0
            and orig["tg"] == 3174
            and orig["space"] > 4_000_000_000
            and orig["battery"] >= 40
            and c.prop(0xD1A2) == 0
            and c.word(0x11387FF0) == 0x11E18609
            and not c2.HOLD.exists()
            and not lc.load_state()["applied"]
            and orig["prm"] != lc.P_MAGIC
            and orig["gate"][0] == orig["gate"][1] != 0x3154474F,
            "unexpected camera state",
        )
        before = handles(cam)
        try:
            for mode, duration in [(0, 8 if timing_probe else 62), (1, 8)]:
                require(c.prop(0x5001) >= 40, "Battery below 40% before recording")
                if mode != c.prop(0xD0A0):
                    c.set_prop(0xD0A0, mode)
                    time.sleep(3)
                lc.wait_preview(c)
                require(c.prop(0xD0A0) == mode and c.prop(0xD1A6) == 1, "mode changed")
                c.set_prop(0xD1F0, 1)
                time.sleep(0.6)
                report = {"mode": mode, "seconds": duration, "samples": []}
                key = "stock" + str(mode)
                if timing_probe:
                    report["preview_timing"] = timing_probe(c)
                report["start"] = cam.send(0x920A)[0]
                require(report["start"] == 0x2001, "start refused")
                try:
                    t0 = time.perf_counter()
                    print("REC", mode, flush=True)
                    time.sleep(1.2)
                    report["registers"] = c.snap(("sensor", "resizer", "encoder"))
                    report["tg"] = c.word(0x2006123C)
                    if timing_probe:
                        report["rec_timing"] = [timing_probe(c)]
                    while time.perf_counter() - t0 < duration:
                        ta = time.perf_counter() - t0
                        seq = c.word(0xC1890980)
                        tb = time.perf_counter() - t0
                        counts = c.words(0xC18C0648, 4)
                        tc = time.perf_counter() - t0
                        rec = c.words(0xC1F77890, 3)
                        td = time.perf_counter() - t0
                        report["samples"].append([ta, seq, tb, *counts, tc, *rec, td])
                        if len(report["samples"]) % 25 == 1:
                            require(
                                not c.word(0xC24DFB0C) and c.word(0xC1816A40) == 1,
                                "recording interrupted",
                            )
                            if timing_probe:
                                report["rec_timing"].append(timing_probe(c))
                        time.sleep(0.07)
                finally:
                    report["elapsed"] = time.perf_counter() - t0
                    report["stop"] = cam.send(0x920B)[0]
                    save(key, report)
                    print("STOP", mode, report["stop"], flush=True)
                require(report["stop"] == 0x2001, "stop refused")
                report["preview"] = lc.wait_preview(c, 15)
                if timing_probe:
                    report["after_timing"] = timing_probe(c)
                c.set_prop(0xD1F0, 0)
                save(key, report)
        finally:
            if not c.word(0xC1816A40) and not c.word(0xC18C0608) & 0xFF00:
                if c.prop(0xD1F0) != orig["app"]:
                    c.set_prop(0xD1F0, orig["app"])
                if c.prop(0xD0A0) != orig["size"]:
                    c.set_prop(0xD0A0, orig["size"])
                    time.sleep(3)
                after = state()
                save("after", after)
                require(
                    all(
                        orig[k] == after[k]
                        for k in ("identity", "size", "app", "selector", "tg", "gate", "prm")
                    ),
                    "restoration",
                )
                print("Restored", flush=True)
    with lc.WpdCamera(require_vid="vid_04b0&pid_0444") as cam:
        added = handles(cam) - before
        objects = []
        for h in sorted(added):
            data, resp = cam.read(0x1008, (h,))
            require(resp[0] == 0x2001, "GetObjectInfo")
            objects.append(
                {
                    "handle": h,
                    "name": data[53 : 53 + 2 * data[52]].decode("utf-16le").strip("\0"),
                    "size": struct.unpack_from("<I", data, 8)[0],
                }
            )
        save("objects", objects)
        print(objects)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--stock-takes", type=Path, required=True)
    main(p.parse_args().stock_takes)
