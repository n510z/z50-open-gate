"""Isolated WI scheduling experiment. No device access or changes to WI bytes."""

import json

from s215_counters import (
    ATTEMPTS,
    COUNT,
    INPUT,
    QUEUED,
    ROOT,
    WI,
    Replay,
    load_wi,
    require,
)

OUT = ROOT / "emulator/reports/s217-evidence"
MODES = {25: (4176, 2784, 4320), 40: (3840, 2160, 3984)}


def arrival(tick, schedule):
    if schedule == "burst":
        return not (15 <= tick <= 44 and tick % 2)
    if schedule == "sustained":
        return tick % 5 != 0
    if schedule == "normal":
        return True
    raise ValueError("unknown schedule")


def exercise(image, fps, schedule, extra=0, wait=False, frames=60):
    require(0 <= extra <= 20 and frames > 0 and frames % 3 == 0, "invalid run")
    w, height, pitch = MODES[fps]
    gop = fps // 2
    r = Replay(image, geometry=MODES[fps], gop=gop)
    r.start()
    c = r.c
    for _ in range(extra):
        r.push()
    ticks = 0
    peak = 0
    delays = []

    def feed():
        nonlocal ticks, peak
        ticks += 1
        if arrival(ticks, schedule):
            r.push()
        depth = c.read_word(ATTEMPTS) - r.fresh
        require(depth == (c.read_word(INPUT) - c.read_word(INPUT + 4)) % 30, "ring")
        peak = max(peak, depth)
        return depth

    for frame in range(1, frames + 1):
        depth = feed()
        r.notify(4)
        if frame % 3 == 0:
            # Hold the bank notification at the test boundary only.
            # Do not inject another IRQ after a failed refill.
            while wait and depth < 3:
                require(ticks < frames * 3, "no progress")
                delays.append(frame)
                depth = feed()
            r.refill()
    require(
        c.read_word(COUNT) == frames and c.read_word(QUEUED) == frames + 6,
        "output count",
    )
    require(r.events.count(0x420C0003) == frames // gop, "GOP")
    tags = []
    for bank in r.submissions:
        for size, y, uv in bank:
            require(size == pitch * height * 3 // 2 and uv == y + 10000, "planes")
            tags.append(y)
    require(len(tags) == frames + 6 and len(set(tags)) == r.fresh, "tag count")
    require(len(tags) - r.fresh == r.reused, "cache count")
    if not r.reused:
        require(
            all(
                tags[i : i + 3] == [i + 3, i + 1, i + 2] for i in range(0, len(tags), 3)
            ),
            "bank order",
        )
    return {
        "fps": fps,
        "size": [w, height],
        "schedule": schedule,
        "extra": extra,
        "wait": wait,
        "notifications": frames,
        "queued": len(tags),
        "cached": r.reused,
        "ticks": ticks,
        "delays": delays,
        "peak_depth": peak,
        "extra_bytes": extra * pitch * height * 3 // 2,
        "elapsed_ms": ticks * 1000 / fps,
    }


def wake(image, fps, trigger):
    r = Replay(image, allow=False, geometry=MODES[fps], gop=fps // 2)
    r.start()
    r.refill()
    require(r.fresh == 6, "unexpected partial submission")
    r.push()
    if trigger == "done":
        r.notify(4)
    elif trigger == "bank":
        r.notify(2)
    elif trigger != "push":
        raise ValueError("trigger")
    return r.fresh


def main():
    image = load_wi()
    rows = []
    wakeups = {}
    for fps in MODES:
        wakeups[fps] = {k: wake(image, fps, k) for k in ("push", "done", "bank")}
        for schedule, extra, wait, n in [
            ("normal", 0, False, 60),
            ("burst", 0, False, 60),
            ("burst", 0, True, 60),
            ("burst", 12, False, 60),
            ("burst", 13, False, 60),
            ("sustained", 13, False, 120),
            ("sustained", 0, True, 120),
        ]:
            rows.append(exercise(image, fps, schedule, extra, wait, n))
    OUT.mkdir(exist_ok=True)
    (OUT / "refill.json").write_text(
        json.dumps(
            {
                "wi": WI,
                "wakeups": wakeups,
                "rows": rows,
                "scope": "Unicorn WI code, synthetic tags, state 4 and IRQs. Six lookahead tags included. "
                "No DMA, timing model, buffer allocation, storage or proof of physical throughput. "
                "Extra bytes exclude padding, references and metadata.",
            },
            indent=2,
        )
        + "\n",
        encoding="utf8",
    )
    for row in rows:
        print(
            *(
                row[k]
                for k in (
                    "fps",
                    "schedule",
                    "extra",
                    "wait",
                    "cached",
                    "ticks",
                    "peak_depth",
                )
            )
        )


if __name__ == "__main__":
    main()
