"""Compare actual Wi AFN calls with isolated scaler predictions and decoded OG1 charts.

All reads are offline. A file from the model is not a sensor exposure.
"""

import argparse
import json
from s190_uhd import GUARD_LAB, GUARD_4096, WI, checked
from s198_ring import REPORTS, ROOT, run
from s198_isp import scaler
from s198_check import verify

DEST = REPORTS / "s199-evidence"
CASES = {"guard": GUARD_LAB, "large": GUARD_4096}


def signed(value, bits):
    high = 1 << (bits - 1)
    return ((value & (2 * high - 1)) ^ high) - high


def table(words):
    """WI 10127db2..10127dda packs signed Q16 origins and steps."""
    if len(words) != 8 or any(words[i] & 0xFFFFFF for i in (3, 4)):
        raise ValueError("Expected axis-aligned AFN table")
    origin = [signed(words[i], 31) / 65536 for i in (0, 1)]
    step = [signed(words[i], 24) / 65536 for i in (2, 5)]
    output = [words[6] & 0x7FFF, (words[6] >> 16) & 0x3FFF]
    return dict(output=output, origin=origin, step=step)


def margins(origin, step, output, rect):
    """Distances from first/last sample centres to outermost IMP pixel centres."""
    result = []
    for i in range(2):
        if not (step[i] > 0 and output[i] > 0 and rect[2 + i] > 0):
            raise ValueError("Invalid dimensions")
        last = origin[i] + step[i] * (output[i] - 1)
        result.extend([origin[i] - rect[i], rect[i] + rect[i + 2] - 1 - last])
    return result


def project(old, new, margins_lrtb):
    """Hold the scene fixed. Reproject S198 margins under the isolated AFN hypothesis."""
    if old["output"] != new["output"] or len(margins_lrtb) != 4:
        raise ValueError("Only compare equal output formats")
    result = []
    for i in (0, 1):
        for side in (0, 1):
            j = 2 * i + side
            sign = 1 - 2 * side
            p = side * (old["output"][i] - 1)
            ref = old["origin"][i] + (p + sign * margins_lrtb[j]) * old["step"][i]
            result.append(round(sign * ((ref - new["origin"][i]) / new["step"][i] - p), 4))
    return result


def plans():
    image = bytes(checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI))
    field = dict(output=[3840, 2560], **scaler(image, 3988, 2660, 3840, 2560, x_start=6))
    previous = json.loads((REPORTS / "s198-evidence/hardware.json").read_bytes())
    results = {}
    for name, profile in CASES.items():
        data = run(profile, DEST / name)
        w, h = data["isp_row"][4:6]
        x, y = data["imp"]["rect"][:2]
        model = dict(
            output=list(data["output"]),
            **scaler(image, w, h, *data["output"], x_start=x + 2, y_start=y + 2),
        )
        data["isolated_scaler"] = model
        data["sample_margin_lrtb"] = margins(
            model["origin"], model["step"], model["output"], data["imp"]["rect"]
        )
        if name == "guard":
            data["projected_lrtb"] = {
                r["name"]: project(field, model, r["min_margin_lrtb"]) for r in previous
            }
        results[name] = data
        print(name, data["slots_checked"], data["sample_margin_lrtb"], data.get("projected_lrtb"))
    results["limits"] = [
        "WI allocator and locks are fixtures. No DMA in the isolated test.",
        "Isolated 10127c8e with preserve_aspect=1 and origin IMP+2 is a hypothesis.",
        "Projected margins are in 3840 output pixels. No optical or filter model.",
        "Sample margins are in IMP pixels. Positive does not imply all filter taps are valid.",
    ]
    (DEST / "plans.json").write_text(json.dumps(results, indent=2))


def inspect(folder, plan):
    result = verify(folder, plan)
    events = json.loads((folder / "trace.json").read_bytes())["events"]
    observations = []
    for e in events:
        if "afn" in e:
            a = e["afn"]
            m = table(a["table"])
            observations.append(
                dict(
                    t=e["t"],
                    mode=e["mode"],
                    prep=e["prep"],
                    caller=a["caller"],
                    args=a["stack"][:7],
                    **m,
                )
            )
    result["afn_observed"] = observations
    result["afn_output_matches"] = [a for a in observations if a["output"] == plan["output"]]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", choices=list(CASES), nargs="+")
    args = parser.parse_args()
    if not args.check:
        plans()
    else:
        ready = json.loads((DEST / "plans.json").read_bytes())
        for name in args.check:
            result = inspect(DEST / ("qemu-" + name), ready[name])
            (DEST / (name + "-frames.json")).write_text(json.dumps(result, indent=2))
            print(
                name,
                result["decoded"],
                result["distinct"],
                result["min_slack"],
                len(result["afn_output_matches"]),
            )
