"""Read-only comparison of the S209 SD test, camera memory and queue measurements."""

import json
from pathlib import Path

import s201_capacity as cap
from PIL import Image, ImageDraw, ImageFont
from s208_budget import budget

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s209-evidence"
BASE = OUT.parent / "s208-evidence"


def read(p):
    return json.loads(p.read_bytes())


def ring_plan():
    """Offline only. Move 1B after the pyramid to avoid overlapping a 25th block."""
    pools = cap.verify_map(reserve=True, padded=True)
    stock = cap.stock(cap.RECS[45], 6)
    old = pools[45]
    cap.require(old[2] == stock[2] and old[4] == stock[4] and stock[3] == 30, "Unexpected 2D")
    ring = (old[0], 25 * stock[2], stock[2], 25, stock[4], stock[5])
    imp = (*pools[27][:4], 0xB4000000, pools[27][5])
    addresses = {}
    end = 0x8AF00000
    for k, r, n in (("2D", ring, 25), ("pyramid", cap.CHILD, 4), ("1B", imp, 2), ("2E", pools[46], 2)):
        cap.require(
            r[4] >= end and r[1] == r[2] * n and r[4] % 4096 == 0, "Pool overlap or bad alignment"
        )
        end = r[4] + r[1]
        addresses[k] = [hex(r[4]), hex(end)]
    cap.require(end == 0xBB821000, "Secondary end")
    sizes = []
    for width in (3840, 4080, 4176):
        h = width * 2 // 3
        slot = budget(width, h)["slot"]
        sizes.append(
            {
                "width": width,
                "height": h,
                "slot": slot,
                "old_max": old[1] // slot,
                "new_max": ring[1] // slot,
            }
        )
    return {"camera_tested": False, "proposed_ranges": addresses, "capacities": sizes}


def evidence():
    live = read(OUT / "gate/expanded.json")
    pool = live["pools"]["46"]
    cap.check_pools({int(k): v for k, v in live["pools"].items()}, cap.PADDED_DESCS)
    cap.require(
        read(OUT / "gate/recheck.json")["restored"]
        and read(OUT / "gate/reopened.json")["preview"][-1]["error"] == 0,
        "restore",
    )
    sd = read(OUT / "sd.json")
    cap.require(
        sd["verified"] and sd["removed"] and sd["bytes"] == len(sd["block_ms"]) * 2**23,
        "Card verification",
    )
    rate = [2**23 / 1000 / t for t in sd["block_ms"]]
    clips = read(BASE / "tg1/verification.json")
    video = {x["name"]: x["size"] / 1e6 / x["video"]["duration"] for x in clips}
    for name in ("burst1", "burst2", "guard1"):
        f = BASE / name
        info = read(f / "transfer.json")
        video[info["name"]] = (
            info["size"]
            / 1e6
            / read(f / ("verified.json" if name == "guard1" else "stock_header.json"))["duration"]
        )
    burst = OUT / "burst40"
    timeline = [json.loads(line) for line in (burst / "timeline.jsonl").read_text().splitlines()]
    rows = [v for k, v in timeline if k in ("40", "normal")]
    cap.require(
        ["clock restored", 720000000] in timeline and read(burst / "reopened.json")["state"]["app"] == 0,
        "timing",
    )
    summary = {
        "slot": pool[3],
        "padded_margin": pool[3] - 4320 * 2804 * 2,
        "clips_MBps": video,
        "reader_MBps": sd["MBps"],
        "worst_block_MBps": min(rate),
        "burst_slots": read(burst / "ring.json")[4],
        "pending": [v[5] for v in rows],
        "iip": [v[13] for v in rows],
        "mov": [v[7] for v in rows],
        "offline_ring": ring_plan(),
    }
    (OUT / "comparison.json").write_text(json.dumps(summary, indent=2))
    return summary, rate


def render():
    s, rate = evidence()
    img = Image.new("RGB", (1050, 450), "#0f1929")
    draw = ImageDraw.Draw(img)
    text, muted, green, gold = "#eef4ff", "#b9cde4", "#68dfc5", "#ffca70"

    def label(x, y, t, size=18, col=text, bold=False):
        f = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        draw.text((x, y), t, font=f, fill=col)

    def fmt(v):
        return f"{v:.1f}".replace(".", ",")

    label(32, 19, "Nikon Z50    /    Карта 64 ГБ в картридере", 30, text, True)
    label(
        32,
        70,
        "Запись 512 МиБ через Apple SD Card Reader    •    Каждый столбец соответствует 8 МиБ",
        19,
        muted,
    )
    for n in (0, 30, 60, 90):
        y = 312 - 2 * n
        draw.line((82, y, 1008, y), "#354255")
        label(35, y - 13, str(n), 17, muted)
    for i, v in enumerate(rate):
        x = 84 + 14.4 * i
        draw.rectangle((x, 312 - 2 * v, x + 10, 312), green)
    peak = max(s["clips_MBps"].values())
    y = 312 - 2 * peak
    draw.line((82, y, 1008, y), gold, 4)
    label(
        32,
        332,
        f"Средняя запись {fmt(s['reader_MBps'])} МБ/с     •     Самый медленный блок {fmt(min(rate))} МБ/с",
        21,
        green,
        True,
    )
    label(32, 373, f"Жёлтая линия — самый высокий средний поток из пяти MOV, {fmt(peak)} МБ/с", 19, gold)
    label(32, 409, "Скорость записи в самой камере и на другой карте может отличаться.", 17, muted)
    img.save(OUT / "sd.png")


if __name__ == "__main__":
    render()
