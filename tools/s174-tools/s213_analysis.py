"""Offline S213. Timed camera reads, historical bursts and QEMU queue depths."""

import hashlib
import json
from pathlib import Path

import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = Path(__file__).resolve().parents[2] / "emulator/reports"
OUT = R / "s213-evidence"


def lines(p):
    return list(map(json.loads, (p / "timeline.jsonl").read_text("utf8").splitlines()))


def limits(x):
    return [int(min(x)), int(max(x))]


def depth(w, r, n):
    if not (0 <= w < n and 0 <= r < n):
        raise ValueError("invalid ring pointer")
    return (w - r) % n


def slope(t, v):
    if len(t) < 5 or np.any(np.diff(t) <= 0) or np.any(np.diff(v) < 0):
        raise ValueError("short interval, reversed timestamp or counter reset")
    return round(float(np.polyfit(t, v, 1)[0]), 4)


def capture(t, a, s, p):
    if np.ptp(s - a) or min(p) < 0:
        raise ValueError("split capture series")
    incoming = slope(t, a)
    retired = slope(t, a - p)
    return {
        "n": len(t),
        "allocated_hz": incoming,
        "retired_proxy_hz": retired,
        "growth_hz": round(incoming - retired, 4),
        "pending": limits(p),
        "seconds": round(float(t[-1] - t[0]), 4),
    }


def movie(folder):
    meta = json.loads((folder / "transfer.json").read_bytes())
    p = folder / "camera.mov"
    with p.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != meta["sha256"]:
            raise ValueError("wrong MOV")
    with av.open(str(p)) as m:
        v = m.streams.video[0]
        avcc = v.codec_context.extradata
        # One SPS, one PPS, both parameter set IDs in PPS equal zero (ue(v) = 1 bit).
        i = 8 + int.from_bytes(avcc[6:8], "big")
        if (
            avcc[0] != 1
            or (avcc[5] & 31) != 1
            or avcc[i] != 1
            or avcc[i + 3] & 31 != 8
            or avcc[i + 4] >> 6 != 3
        ):
            raise ValueError("different avcC layout or parameter set IDs")
        pts = []
        total = 0
        for j, pkt in enumerate(m.demux(v)):
            total += pkt.size
            if pkt.is_keyframe:
                pts.append(j)
        return {
            "profile": v.codec_context.profile,
            "level_idc": avcc[3],
            "pps": avcc[
                i + 3 : i + 3 + int.from_bytes(avcc[i + 1 : i + 3], "big")
            ].hex(),
            "entropy": "CABAC" if avcc[i + 4] & 32 else "CAVLC",
            "keyframes": pts,
            "video_mbps": round(total * 8 / float(v.duration * v.time_base) / 1e6, 3),
        }


def control(rows):
    def column(name, index=0):
        return np.array([r[name][2 + index] for r in rows])

    def t(name):
        return np.array([(r[name][0] + r[name][1]) / 2 for r in rows])

    def ring(name, n):
        return [depth(*r[name][2:], n) for r in rows]

    inc = ring("in_ring", 30)
    out = ring("out_ring", 180)
    a, s, p = [column("capture", i) for i in range(3)]
    attempt, done = column("attempt_done"), column("attempt_done", 1)
    mov = column("mov")
    if np.any(mov % 15) or np.any(column("partial") >= 15) or min(attempt - done) < 0:
        raise ValueError("unexpected stock GOP accounting")
    return {
        "capture": capture(t("capture"), a, s, p),
        "iip": limits(column("iip")),
        "in_ring": limits(inc),
        "out_ring": limits(out),
        "attempt_minus_done": limits(attempt - done),
        "attempt_hz": slope(t("attempt_done"), attempt),
        "done_hz": slope(t("attempt_done"), done),
        "jobs_hz": slope(t("jobs"), column("jobs", 1)),
        "mov_hz": slope(t("mov"), mov),
        "mov_steps": sorted(set(map(int, np.diff(mov)))),
        "max_poll_span_ms": round(
            max(r["mov"][1] - r["capture"][0] for r in rows) * 1000, 2
        ),
    }


def history():
    result = {}
    series = {}
    for name, tag in [
        ("s208-evidence/burst2", "32"),
        ("s208-evidence/burst1", "35"),
        ("s209-evidence/burst40", "40"),
    ]:
        v = np.array([r for k, r in lines(R / name) if k == tag])
        t = (v[:, 2] + v[:, 10]) / 2
        a, s, p = v[:, 3:6].T
        series[tag] = (t, p)
        if tag == "40":
            data = {
                "n": len(t),
                "pending": list(map(int, p)),
                "depth": list(map(int, v[:, 13])),
                "max_gap_s": round(float(max(np.diff(t))), 4),
                "rate": None,
            }
        else:
            data = capture(t, a, s, p)
            if tag == "35":
                first = int(np.flatnonzero(p > 6)[0])
                data["onset_s"] = round(float(t[first]), 4)
                data["tail"] = [
                    capture(t[i:], a[i:], s[i:], p[i:])
                    for i in range(first - 1, first + 1)
                ]
            else:
                data["depth"] = limits(v[:, 13])
        result[tag] = data
    return result, series


def qemu(name):
    events = json.loads((R / name / "qemu/trace.json").read_bytes())["events"]
    rows = [e for e in events if "wi_banks" in e and e["prep"] == 3]
    return {
        "n": len(rows),
        "in_ring": limits([depth(*e["wi_banks"][:2], 30) for e in rows]),
        "out_ring": limits([depth(*e["wi_output"], 180) for e in rows]),
        "iip": limits([e["wi_iip_queues"][2] for e in rows]),
    }


def graph(rows, series, path):
    pic = Image.new("RGB", (1150, 664), "#101d30")
    d = ImageDraw.Draw(pic)
    white = "#edf6ff"
    grey = "#a5b9d0"
    green = "#4fe3b5"
    orange = "#ffb15e"
    blue = "#87c5ff"

    def label(x, y, value, size=18, color=white, bold=False, anchor="la"):
        d.text(
            (x, y),
            value,
            font=ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size),
            fill=color,
            anchor=anchor,
        )

    label(38, 24, "Nikon Z50   /   Очереди во время записи UHD", 31, white, True)
    label(
        40,
        70,
        "Слева — штатные 29,97 кадра/с. Справа — ускорение входа в прошлых опытах S208.",
        20,
        grey,
    )

    def panel(x, title, end, ymax, ys, ticks, traces):
        label(x, 131, title, 22, white, True)

        def point(t, y):
            return (x + 35 + 450 * t / end, 470 - 253 * y / ymax)

        for y in ys:
            a, b = point(0, y)
            d.line((a, b, a + 450, b), fill="#324662")
            label(a - 10, b, str(y), 16, grey, anchor="rm")
        for t in ticks:
            a, b = point(t, 0)
            label(a, b + 11, f"{t:g}".replace(".", ","), 16, grey, anchor="ma")
        label(x + 494, 481, "с", 16, grey)
        for i, (t, v, col, legend) in enumerate(traces):
            pts = [point(u, y) for u, y in zip(t, v)]
            d.line(pts, fill=col, width=3)
            if len(pts) < 100:
                for a, b in pts:
                    d.ellipse((a - 3, b - 3, a + 3, b + 3), fill=col)
            label(x + 10, 529 + 29 * i, legend, 19, col, True)

    def series1(k, n):
        return [(r[k][0] + r[k][1]) / 2 for r in rows], [
            depth(*r[k][2:], n) for r in rows
        ]

    panel(
        40,
        "Задания в очередях H.264",
        10,
        6,
        [0, 2, 4, 6],
        [0, 2, 4, 6, 8, 10],
        [
            (*series1("in_ring", 30), green, "Вход   2–5 из 29"),
            (
                *series1("out_ring", 180),
                blue,
                "Готовые результаты   0 во всех 145 замерах",
            ),
        ],
    )
    panel(
        595,
        "Незавершённые задания захвата",
        5,
        12,
        [0, 3, 6, 9, 12],
        [0, 1, 2, 3, 4, 5],
        [
            (*series["32"], green, "Вход 32 кадра/с   ·   5–6 заданий"),
            (*series["35"], orange, "Вход 35 кадров/с   ·   рост с 6 до 11"),
        ],
    )
    label(
        40,
        613,
        "Время от начала REC слева и от смены частоты справа. USB считывает счётчики по очереди.",
        18,
        grey,
    )
    pic.save(path)


def main():
    folder = OUT / "control"
    rows = lines(folder)
    history_data, series = history()
    result = {
        "control": control(rows),
        "movie": movie(folder),
        "bursts": history_data,
        "qemu": {
            p: qemu(p)
            for p in ("s206-evidence/40-fast", "s206-evidence/40-long", "s212-evidence")
        },
        "scope": "Host USB read midpoints. A - pending is a retirement proxy, not encoded frames. QEMU sampled only at PC 102bed12 with prep 3.",
    }
    (OUT / "analysis.json").write_text(json.dumps(result, indent=2), "utf8")
    graph(rows, series, OUT / "queues.png")
    print(result)


if __name__ == "__main__":
    main()
