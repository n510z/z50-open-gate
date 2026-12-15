"""WI 148 temporary TG timing survey. No REC, no mode change and no flash I/O."""

import argparse
import json
import struct
import sys
import time
from pathlib import Path

import numpy as np
from s206_camera import ROOT, require
from s206_sensor import estimate

CLOCK = 0x1011FC68
ORIGINAL = 720000000
TEST = 29970 * 18000
VO = 0xC18FAE0C
MASK = (4901, 4903)
FAST = (3671, 3673)


def sample(c):
    before = time.perf_counter()
    seq = c.word(0xC1890980)
    after = time.perf_counter()
    tg = c.words(0x20063000, 2)
    v = c.words(VO + 0x9C, 5)
    return [before, seq, after, *tg, *v]


def state(c, lc):
    x = struct.pack("<46I", *c.words(VO, 46))
    return {
        "mode": x[0],
        "code": x[0x5F],
        "alt": x[0x60],
        "ticks": struct.unpack_from("<H", x, 0xA2)[0],
        "lines": struct.unpack_from("<H", x, 0x9C)[0],
        "remainder": struct.unpack_from("<H", x, 0xA8)[0],
        "literal": c.word(CLOCK),
        "alias": c.word(lc.alias(CLOCK)),
        "seq": lc.wait_preview(c)[-1],
        "size": c.prop(0xD0A0),
        "selector": c.prop(0xD1A6),
        "app": c.prop(0xD1F0),
        "tg": c.words(0x20063000, 2),
        "rows": c.word(0x2006123C),
        "gate": c.words(0xD0395EC0, 2),
        "prm": c.word(lc.P),
        "battery": c.prop(0x5001),
    }


def stock(s, magic):
    require(
        (s["mode"], s["code"], s["alt"], s["ticks"], s["remainder"]) == (5, 4, 0, 490, 420)
        and s["lines"] in (4902, 4904)
        and s["literal"] == s["alias"] == ORIGINAL
        and s["size"] == s["app"] == 0
        and s["selector"] == 1
        and s["rows"] == 3174
        and s["tg"][0] == 32047593
        and s["tg"][1] in MASK
        and s["prm"] != magic
        and s["gate"][0] == s["gate"][1] != 0x3154474F,
        "Not stock WI 4K30 preview",
    )


def observe(c, duration, allowed):
    rows = []
    end = time.perf_counter() + duration
    while time.perf_counter() < end:
        r = sample(c)
        require(
            r[3] == 32047593 and r[4] in allowed and r[6] >> 16 == 490 and r[8] == 420,
            f"Unexpected timing {r[3:]}",
        )
        if len(rows) % 6 == 0:
            require(
                c.word(0xC24DFB0C) == c.word(0xC1816A40) == 0 and c.word(0x2006123C) == 3174,
                "Unexpected camera state",
            )
        rows.append(r)
        if len(rows) > 5:
            require(rows[-1][1] > rows[-6][1], "Preview stalled")
        time.sleep(0.025)
    return rows


def survey(c, lc, save):
    before = state(c, lc)
    save("before", before)
    stock(before, lc.P_MAGIC)
    require(
        before["battery"] >= 40 and c.prop(0xD1A2) == 0 and c.word(0x10120838) == ORIGINAL,
        "Battery or clock",
    )
    baseline = observe(c, 3, MASK)
    save("baseline", baseline)
    base = estimate(np.array(baseline), 0, 2, 1)
    require(abs(base["hz"] - 29.97) < 0.6, "Wrong baseline")
    target = lc.alias(CLOCK)

    def put(value):
        c.write(target, struct.pack("<I", value))
        require(c.word(target) == c.word(CLOCK) == value, "Literal did not match")

    stock(state(c, lc), lc.P_MAGIC)
    try:
        put(TEST)
        time.sleep(0.3)
        fast = observe(c, 4, MASK + FAST)
    finally:
        try:
            put(ORIGINAL)
        except (RuntimeError, OSError):
            put(ORIGINAL)
        time.sleep(0.45)
        after = state(c, lc)
        save("after", after)
        stock(after, lc.P_MAGIC)
        require(
            all(
                before[k] == after[k]
                for k in ("prm", "gate", "selector", "size", "app", "literal", "alias")
            ),
            "Settings changed",
        )
    save("trial", fast)
    restored = observe(c, 3, MASK)
    save("restored", restored)
    measured = estimate(np.array(fast), 0, 2, 1)
    actual = sorted({v[4] + 1 for v in fast})
    post = estimate(np.array(restored), 0, 2, 1)
    require(abs(post["hz"] - 29.97) < 0.6, "Wrong restored rate")
    return {
        "stock": base,
        "trial": measured,
        "after": post,
        "vtotals": actual,
        "live_40": all(n in (3672, 3674) for n in actual) and abs(measured["hz"] - 40) < 0.35,
        "recorded": False,
        "restored": True,
    }


def main(folder):
    sys.path.insert(0, str(ROOT / "mv10/apps/live"))
    import c2
    import livecore as lc

    folder.mkdir(parents=True, exist_ok=False)

    def save(k, data):
        with (folder / (k + ".json")).open("x") as out:
            json.dump(data, out, indent=2)
        print(k, flush=True)

    with lc.WpdCamera(require_vid="vid_04b0&pid_0444") as cam:
        info = cam.device_info()
        require(
            info["model"].strip() == "Z 50"
            and info["version"] == "V2.60"
            and not c2.HOLD.exists()
            and not lc.load_state()["applied"],
            "Not idle V2.60",
        )
        c = lc.Cam(cam)
        require(
            c.identity() == {"version": 148, "movie_gate": 1} and c.word(0x11387FF0) == 0x11E18609,
            "Not WI",
        )
        result = survey(c, lc, save)
        save("result", result)
        print(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--camera", type=Path, required=True)
    main(p.parse_args().camera)
