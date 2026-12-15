"""Read-only replay of S214 STOP samples and the two emulator runs. No camera I/O."""

import hashlib
import json
from itertools import groupby, pairwise

from PIL import Image, ImageDraw, ImageFont
from s205_release import photo_exit
from s206_stop import inspect_stop
from s212_mov import dimensions
from s213_analysis import R, control, lines, movie
from s213_guest import setup
from s214_stop import HASH

OUT = R / "s214-evidence"


def require(ok, what):
    if not ok:
        raise ValueError(what)


def load(p):
    return json.loads(p.read_bytes())


def rows(p):
    return [json.loads(l) for l in p.read_text().splitlines()]


def replay(samples):
    valid = []
    lost = None
    for row in samples:
        if isinstance(row, dict):
            require(lost is None and "error" in row, "unexpected diagnostic")
            lost = row["error"]
        else:
            require(lost is None, "samples after lost connection")
            valid.append(row)
    require(len(valid) >= 5, "short log")
    t = [r[0] for r in valid]
    v = [r[1] for r in valid]
    require(all(b > a for a, b in pairwise(t)), "clock")
    q = [r["lists"][2] for r in v]
    pending = [r["pending"] for r in v]
    avc = [r["avc"] for r in v]
    rec = [r["status"]["rec"] for r in v]
    active = all(r["status"]["prep"] == 3 and r["status"]["rec"] == 1 for r in v)
    no_mask = all(r["stable"] and r["request"][2] == 0 for r in v)
    return {
        "samples": len(t),
        "first_s": t[0],
        "last_s": t[-1],
        "transport_error": lost,
        "rec_values": sorted(set(rec)),
        "rec_active_every_sample": active,
        "stop_mask_zero_every_sample": no_mask,
        "iip": [q[0], q[-1]],
        "pending": [pending[0], pending[-1]],
        "iip_growth_per_s": (q[-1] - q[0]) / (t[-1] - t[0]),
        "pending_growth_per_s": (pending[-1] - pending[0]) / (t[-1] - t[0]),
        "avc_first_last": [avc[0], avc[-1]],
        "counter_order_violation": sum(a < b for a, b in avc),
        "output_ring_equal_samples": sum(r["rings"][2] == r["rings"][3] for r in v),
        "mov_first_last": [v[0]["mov"], v[-1]["mov"]],
        "stalled_before_drain": bool(
            lost and active and no_mask and q[-1] > q[0] and pending[-1] > pending[0]
        ),
    }


def preview(events):
    src = [e["preview_source"] for e in events if "preview_source" in e]
    copies = [e["preview_class"]["kind"] for e in events if "preview_class" in e]
    require(
        src == [{"kind": 2, "width": 4176}] and copies and set(copies) == {2},
        "source or copy classification",
    )
    masks = [e["evf"] for e in events if e["name"] == "0x100ac14e" and "evf" in e]
    require(
        all(
            m["stable"]
            and m["request"][2] == 0x190000
            and m["missing"] == 0x190000 & ~m["events"]["iip"]["pattern"]
            for m in masks
        ),
        "event pattern",
    )
    seq = [m for m, _ in groupby(r["missing"] for r in masks)]
    require(seq == [0x190000, 0x180000, 0x100000, 0], "incomplete acknowledgements")
    drain = [e["evf"] for e in events if e["name"] == "0x10209718" and "evf" in e]
    require(
        len(drain) == 1 and drain[0]["stable"] and drain[0]["request"][2] == 0, "drain"
    )
    return {"source": src, "copies": copies, "missing": [hex(m) for m in seq]}


def guest(ntsc):
    p = OUT / ("og30" if ntsc else "og25")
    tr = load(p / "trace.json")
    a = load(p / ("validate30.json" if ntsc else "decoded.json"))
    outcome = a if ntsc else load(p / "cycle.json")
    path = p / "fat-001.mov"
    require(tr["uhd25"]["lab_sha256"] == a["guest"] == HASH[ntsc], "guest")
    require(hashlib.sha256(path.read_bytes()).hexdigest() == a["sha256"], "movie")
    m = dimensions(path)
    require(
        m["geometry_equal"]
        and list(m["avc_decoded"]) == [4176, 2784]
        and m["rate"] == ("30000/1001" if ntsc else "25/1"),
        "geometry",
    )
    regs = setup((p / "devices.log").read_text(errors="replace"))
    expected = (
        [29, 15, 15, 52, 45414, 34594, 0] if ntsc else [25, 12, 12, 52, 45414, 41472, 0]
    )
    require(
        regs
        == {
            k: [v]
            for k, v in zip(["e0c", "e10", "e14", "e34", "c80", "c84", "c88"], expected)
        },
        "setup",
    )
    require(
        a["dma"] == a["frames"] == len(a["markers"])
        and all(b == a0 + 1 for a0, b in zip(a["markers"], a["markers"][1:])),
        "DMA sequence",
    )
    return {
        "preview": preview(tr["events"]),
        "stop": inspect_stop(tr),
        "released": photo_exit(tr)["confirmed"],
        "frames": a["frames"],
        "geometry": m,
        "registers": regs,
        "pcm": a["pcm_pairs"],
        "irq": a["irq"],
        "strict_pass": outcome["passed"],
        "failures": outcome["failures"],
    }


def graph(samples, reference):
    # Same physical counters, independent windows. Times begin at the end of the STOP call.
    im = Image.new("RGB", (1150, 590), "#f7fafc")
    d = ImageDraw.Draw(im)
    ink = "#122f47"

    def label(x, y, s, size=20, fill=ink, bold=False, anchor="la"):
        font = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        d.text((x, y), s, font=font, fill=fill, anchor=anchor)

    label(50, 22, "Z50   /   4176 × 2784  25p   ·   После команды STOP", 32, bold=True)
    label(
        50,
        74,
        f"До потери USB камера показывала REC во всех {len(samples)} замерах.",
        22,
    )
    colors = ["#b54718", "#15609b"]
    for x, s, col in [
        (55, "Незавершённые задания", colors[0]),
        (435, "Очередь IIP", colors[1]),
    ]:
        d.rectangle((x, 134, x + 24, 140), fill=col)
        label(x + 35, 120, s, 21, col, True)
    X = lambda t: 95 + 89 * t
    Y = lambda n: 456 - 2.06 * n
    for n in range(0, 141, 20):
        d.line((X(0), Y(n), X(10.3), Y(n)), fill="#d9e2ec", width=1)
        label(75, Y(n), str(n), 17, anchor="rm")
    for n in range(0, 11, 2):
        label(X(n), 470, str(n), 17, anchor="ma")
    label(1050, 465, "сек.", 18)
    for col, fn in zip(colors, [lambda r: r["pending"], lambda r: r["lists"][2]]):
        coords = [(X(t), Y(fn(r))) for t, r in samples if isinstance(r, dict)]
        d.line(coords, fill=col, width=4)
        for x, y in coords:
            d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=col)
        label(1020, coords[-1][1], str(fn(samples[-1][1])), 24, col, True, "lm")
    label(
        50,
        519,
        f"Для сравнения, во время штатной записи 4K 29,97p очередь IIP составляла {reference['iip'][0]}–{reference['iip'][1]} заданий.",
        21,
    )
    im.save(OUT / "stop.png")


if __name__ == "__main__":
    p = OUT / "take25"
    samples = rows(p / "stop.jsonl")
    reference = control(lines(OUT / "control"))
    analysis = {
        "control": reference,
        "video": movie(OUT / "control"),
        "physical": replay(samples),
        "before_stop": rows(p / "record.jsonl")[0][1]["lists"],
        "og25": guest(False),
        "og30": guest(True),
    }
    print(analysis["physical"])
    (OUT / "analysis.json").write_text(json.dumps(analysis, indent=2) + "\n")
    graph([r for r in samples if isinstance(r, list)], reference)
