"""Compare two DMA placements on one boot using the same verified UHD stream."""
import argparse
import json
import re
from pathlib import Path
from statistics import median

from test_h264_power_usb import test


def measurement(log, alternate):
    text = log.read_text(encoding="utf-8")
    boot = re.search(r"cat /proc/sys/kernel/random/boot_id\n([0-9a-f-]{36})", text)
    placement = re.findall(r"codec layout: alternate=(\d) input=(0x[0-9a-f]+) pictures=(0x[0-9a-f]+) tail=(0x[0-9a-f]+)", text)
    timings = re.findall(r"picture waits \(us\): ((?:\d+ ){7}\d+)", text)
    if not boot or len(placement) != 1 or len(timings) != 1:
        raise ValueError(f"Incomplete hardware timing in {log}")
    mode, stream, pictures, tail = placement[0]
    waits = list(map(int, timings[0].split()))
    if bool(int(mode)) != alternate or not min(waits):
        raise ValueError(f"Unexpected DMA placement or frame time in {log}")
    return dict(boot=boot[1], input=stream, pictures=pictures, tail=tail,
                waits_us=waits, mean_ms=sum(waits) / 8000)


def profile(directory):
    directory.mkdir(parents=True, exist_ok=False)
    runs = []
    for name, alternate in (("baseline", False), ("alternate", True), ("repeat", False)):
        log = directory / (name + ".txt")
        test(log, sequence=True, alternate=alternate)
        runs.append(measurement(log, alternate))
    a, b, repeat = runs
    if (a["boot"] != b["boot"] or a["boot"] != repeat["boot"]
            or any(a[k] != repeat[k] for k in ("input", "pictures", "tail"))
            or a["tail"] != b["tail"] or a["input"] == a["pictures"]
            or (a["input"], a["pictures"]) != (b["pictures"], b["input"])):
        raise RuntimeError("Boot or physical DMA addresses differ from the intended A/B/A comparison")
    normal = median(a["waits_us"] + repeat["waits_us"])
    alternate = median(b["waits_us"])
    result = dict(runs=runs, normal_median_ms=normal / 1000,
                  alternate_median_ms=alternate / 1000, speed_ratio=normal / alternate)
    (directory / "comparison.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Normal {normal/1000:.2f} ms, alternate {alternate/1000:.2f} ms per picture")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for USB transcripts and timings")
    profile(parser.parse_args().output)
