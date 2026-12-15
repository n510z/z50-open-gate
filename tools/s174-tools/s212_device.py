"""Compare relevant code and the passive TG configuration. No mode changes or writes."""

import json
from pathlib import Path

from s208_sensor import snapshot
from s208_wi import camera, lc, require, wi

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s212-evidence"
SITES = (
    0x1020681A,
    0x10206860,
    0x104D644E,
    0x104D64BE,
    0x102067F0,
    0x10206808,
    0x102F989C,
    0x101BC7F4,
    0x101BC888,
)


def check(c):
    ident = c.identity()
    require(
        ident == {"version": 148, "movie_gate": 1} and c.word(0x11387FF0) == 0x11E18609,
        "WI only",
    )

    def props():
        return {
            "mode": c.prop(0xD0A0),
            "selector": c.prop(0xD1A6),
            "rec": c.word(0xC1816A40),
            "prm": c.word(lc.P),
            "error": c.word(0xC24DFB0C),
        }

    before = props()
    require(
        before["rec"] == before["error"] == 0 and before["prm"] != lc.P_MAGIC, "Busy"
    )
    battery = c.prop(0x5001)
    samples = {}
    for a in SITES:
        data = c.read(a, 16)
        require(data == wi(a, 16), f"Unexpected code at {a:#x}")
        samples[hex(a)] = data.hex()
    tg = snapshot(c)
    after = props()
    require(before == after, "Camera state changed")
    return {
        "identity": ident,
        "battery": battery,
        "before": before,
        "after": after,
        "wi_fragments": samples,
        "tg": tg,
    }


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    with camera() as cam:
        info = cam.device_info()
        require(
            info["model"].strip() == "Z 50" and info["version"] == "V2.60",
            "Wrong camera",
        )
        result = check(lc.Cam(cam))
    print(result)
    (OUT / "device.json").write_text(json.dumps(result, indent=2), "utf8")
