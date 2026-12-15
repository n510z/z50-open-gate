"""Compare fixed queue observations in archived QEMU and physical WI traces."""

import hashlib
import json
from collections import Counter

from PIL import Image, ImageDraw, ImageFont

from s206_boot import stalled_fe
from s222_hardware import ROOT, TRIAL, analyze, read, require, trial

OUT = ROOT / "s222-evidence"


def guest(path):
    data = path.read_bytes()
    events = json.loads(data)["events"]
    rows = [e for e in events if e.get("prep") == 3 and "wi_iip_queues" in e]
    boots = []
    for e in events:
        if "key_request" in e or "armed_for_keys" in e or e.get("rec_state"):
            break
        if e["name"] == "sample":
            boots.append(e)
    require(
        not any(stalled_fe(boots[i - 2 : i + 1]) for i in range(2, len(boots))),
        "false startup alarm",
    )
    if not rows:
        return None
    diffs = Counter(e["stop_count"] - e["wi_iip_queues"][2] for e in rows)
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "pre_rec_samples": len(boots),
        "polls": len(rows),
        "max_depth": max(e["wi_iip_queues"][2] for e in rows),
        "pending_minus_iip": dict(diffs),
    }


def plot(pts, probes, stock):
    canvas = Image.new("RGB", (1120, 630), "#101e2d")
    draw = ImageDraw.Draw(canvas)
    main, muted, teal, orange = "#eff8ff", "#bacde0", "#63dec2", "#ffa480"

    def label(x, y, text, size=18, color=main, bold=False, anchor="lm"):
        draw.text(
            (x, y),
            text,
            fill=color,
            anchor=anchor,
            font=ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size),
        )

    label(42, 40, "Z50   /   Что произошло после команды STOP", 31, bold=True)
    label(
        42,
        86,
        "S214   •   Камера осталась в REC. Данные USB, 25 опросов за 10 секунд.",
        20,
        muted,
    )
    label(
        42,
        135,
        "Незавершённые задания захвата минус глубина очереди IIP",
        22,
        bold=True,
    )
    for n in (0, 10, 20, 30):
        yy = 400 - 7 * n
        draw.line((88, yy, 1048, yy), fill="#334960")
        label(64, yy, str(n), color=muted, anchor="rm")
    for i in range(6):
        x = 88 + 192 * i
        label(x, 429, f"{2 * i} с", color=muted, anchor="mm")
    draw.rectangle((88, 393, 1048, 407), fill="#235a5d")
    draw.line((88, 400, 1048, 400), fill=teal, width=2)
    xy = [(88 + (t - pts[0][0]) * 96, 400 - v * 7) for t, v in pts]
    draw.line(xy, fill=orange, width=3)
    for x, y in xy:
        draw.ellipse((x - 4, y - 4, x + 4, y + 4), fill=orange)
    label(94, xy[0][1] - 24, str(pts[0][1]), 21, orange, True)
    label(1048, xy[-1][1] - 26, str(pts[-1][1]), 21, orange, True, "rm")

    def span(bounds):
        return "…".join(str(x).replace("-", "−") for x in bounds)

    label(
        42,
        478,
        f"Штатный 4K30   •   {stock['samples']} опросов   •   {span(stock['range']['pending_minus_iip'])}",
        20,
        teal,
        True,
    )
    keys = [k for r in probes.values() for k in r["pending_minus_iip"]]
    label(
        42,
        517,
        f"QEMU   •   {len(probes)} трассы при REC   •   {span([min(keys), max(keys)])}",
        20,
        main,
        True,
    )
    label(
        42,
        565,
        "Полоса показывает диапазон штатных записей. Команда STOP в S214 не завершила запись.",
        18,
        muted,
    )
    label(
        42,
        598,
        "Счётчики считаны по очереди. По их разнице нельзя установить число потерянных кадров.",
        18,
        muted,
    )
    canvas.save(OUT / "gap.png")


if __name__ == "__main__":
    controls = analyze()
    sources = {}
    for stage in (215, 216, 217, 218, 220, 221):
        for path in sorted((ROOT / f"s{stage}-evidence").glob("*/trace.json")):
            if stage == 221 and not path.parent.name.startswith("minute"):
                continue
            result = guest(path)
            if result:
                sources[str(path.relative_to(ROOT))] = result
    values = read(TRIAL + "/stop.jsonl", {})[:-1]
    pts = [(r[0], trial(r)["pending_minus_iip"]) for r in values]
    (OUT / "guest.json").write_text(json.dumps(sources, indent=2) + "\n")
    plot(pts, sources, controls["control_pooled"])
    print(len(sources), sum(r["polls"] for r in sources.values()))
