"""Keep raw outputs intact. Classify incomplete tails without treating any shorter MOV as a pass."""

import json
import re
import sys
from fractions import Fraction

from s206_verify import check
from s213_analysis import OUT
from s213_guest import consistent, setup


def summarize(d):
    tr = json.loads((d / "trace.json").read_bytes())
    dec = json.loads((d / "decoded.json").read_bytes())
    cycle = (
        json.loads((d / "cycle.json").read_bytes())
        if (d / "cycle.json").exists()
        else None
    )
    log = (d / "devices.log").read_text(errors="replace")
    events = tr["events"]
    last = [e for e in events if "wi_attempt_done" in e][-1]
    counts = [int(e["regs"]["r0"], 16) for e in events if e["pc"] == "0x102776ea"]
    fields = setup(log)
    inputs = list(
        map(
            int,
            re.findall(r"^Z50_IIP_VIDEO_DMA n=\d+ .*?input=(\d+) ", log, re.MULTILINE),
        )
    )
    mov = check(d / "fat-001.mov")
    if not (
        len(inputs) == dec["dma"]
        and mov["frames"] == dec["frames"]
        and Fraction(mov["rate"]) == 40
    ):
        raise ValueError("inconsistent captures")
    n = mov["frames"]
    stop = next(
        e["recorder_irqs"]
        for e in events
        if e.get("key_request", {}).get("queued_pair") == 1
        and e.get("key_request", {}).get("key") == "rec"
    )
    aligned = consistent(fields, len(tr["uhd25"].get("avc_setups", [])))
    return {
        "stop_irq": stop,
        "keep_tail": tr["uhd25"].get("keep_tail", False),
        "setup": fields,
        "verified_setup": aligned,
        "dma": len(inputs),
        "processed_at_last_poll": last["wi_attempt_done"][1],
        "partial_at_last_poll": last["wi_partial"],
        "output_empty_at_last_poll": last["wi_output"][0] == last["wi_output"][1],
        "mov": mov,
        "pcm_targets": counts,
        "decoded_prefix": dec["markers"] == inputs[:n],
        "missing_at_end": inputs[n:] if dec["markers"] == inputs[:n] else None,
        "return_to_lv": bool(tr.get("record_return_s")),
        "intervals_outside_1pct": dec["irq"]["intervals_outside_1pct"],
        "failures": dec["failures"] if cycle is None else cycle["failures"],
        "passed": bool(
            aligned
            and cycle
            and cycle["passed"]
            and n == len(inputs)
            and not mov["delta"]
        ),
    }


if __name__ == "__main__":
    trials = {}
    for name in sys.argv[1:] or ["avc40", "gop40", "tail40"]:
        v = summarize(OUT / name)
        print(name, v)
        trials[name] = v
    (OUT / "comparison.json").write_text(json.dumps(trials, indent=2), "utf8")
