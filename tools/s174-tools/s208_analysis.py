"""Offline analysis of physical camera logs. No WPD or device imports."""

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2] / "emulator/reports/s208-evidence"


def load(folder, name):
    return json.loads((ROOT / folder / (name + ".json")).read_bytes())


def phases(folder):
    rows = {}
    for line in (ROOT / folder / "timeline.jsonl").read_text().splitlines():
        k, v = json.loads(line)
        if k in ("base", "32", "35", "normal"):
            rows.setdefault(k, []).append(v)
    return rows


def measure(rows):
    a = np.array(rows)
    t = (a[:, 0] + a[:, 2]) / 2
    if len(rows) < 3 or not np.all(np.diff(t) > 0):
        raise ValueError("Not enough ordered data")
    return {
        "hz": round(float(np.polyfit(t, a[:, 1], 1)[0]), 3),
        "seconds": round(float(t[-1] - t[0]), 3),
        "polls": len(t),
        "min_pending": min(x[5] for x in rows),
        "max_pending": max(x[5] for x in rows),
        "max_iip": max(x[13] for x in rows) if a.shape[1] > 13 else None,
        "mov_delta": rows[-1][7] - rows[0][7],
        "sequence_delta": rows[-1][1] - rows[0][1],
    }


def frames(folder):
    import av

    path = ROOT / folder / "camera.mov"
    with path.open("rb") as fp:
        if hashlib.file_digest(fp, "sha256").hexdigest() != load(folder, "transfer")["sha256"]:
            raise ValueError("Recording hash")
    unique = set()
    count = 0
    with av.open(str(path)) as mov:
        v = mov.streams.video[0]
        for f in mov.decode(v):
            if f.is_corrupt or f.pts is None or f.pts * f.time_base != count / v.average_rate:
                raise ValueError("Frame or timestamp")
            y = np.frombuffer(f.planes[0], dtype=np.uint8).reshape(-1, f.planes[0].line_size)
            unique.add(hashlib.sha256(y[: f.height, : f.width].tobytes()).digest())
            count += 1
        if count != v.frames or not count:
            raise ValueError("Missing frames")
        result = {
            "decoded": count,
            "distinct_luma": len(unique),
            "size": [v.width, v.height],
            "fps": str(v.average_rate),
        }
    (ROOT / folder / "luma.json").write_text(json.dumps(result, indent=2))
    return result


def render():
    img = Image.new("RGB", (1120, 600), "#101b2c")
    draw = ImageDraw.Draw(img)
    white, muted, green, gold, red = "#f0f4fa", "#b1c4dc", "#55ddbb", "#ffca68", "#ff9782"

    def label(x, y, txt, sz=19, color=white, bold=False):
        font = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", sz)
        draw.text((x, y), txt, font=font, fill=color)

    label(36, 22, "Nikon Z50    /    Очередь при записи 4K", 33, white, True)
    label(
        36,
        77,
        "Меняли только частоту поступления кадров. Оба файла записаны с разметкой 29,97 кадр/с.",
        21,
        muted,
    )
    for i, folder in enumerate(("burst1", "burst2")):
        y = 137 + 198 * i
        rows = phases(folder)
        name = load(folder, "transfer")["name"]
        label(36, y, name, 19, white, True)
        label(36, y + 39, "Счётчик", 18, muted)
        label(36, y + 65, "обработки", 18, muted)
        left = 246
        for n in (5, 8, 11):
            h = y + 139 - (n - 5) * 16
            draw.line((left, h, 1076, h), "#304258")
            label(205, h - 14, str(n), 17, muted)
        for k, rr in rows.items():
            m = measure(rr)
            c = gold if k == "32" else red if k == "35" else green
            label(left, y, f"{m['hz']:.2f} кадр/с".replace(".", ","), 19, c, True)
            label(left + 145, y, f"{m['seconds']:.1f} с".replace(".", ","), 18, muted)
            dt = rr[-1][0] - rr[0][0]
            draw.line(
                [(left + 251 * (v[0] - rr[0][0]) / dt, y + 139 - (v[5] - 5) * 16) for v in rr], c, 4
            )
            left += 287
    label(
        36,
        535,
        "Горизонтальная шкала своя для каждого отрезка. Счётчик не показывает объём свободной памяти.",
        19,
        muted,
    )
    img.save(ROOT / "queue.png")


if __name__ == "__main__":
    render()
    for folder in ("burst1", "burst2"):
        data = {k: measure(v) for k, v in phases(folder).items()}
        (ROOT / folder / "rates.json").write_text(json.dumps(data, indent=2))
    for folder in ("guard1", "burst1", "burst2"):
        print(folder, frames(folder), flush=True)
