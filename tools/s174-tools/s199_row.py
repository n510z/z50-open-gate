"""Compare the bottom edge of original Z50 MOVs. Offline, native 8-bit planes."""

import json
from pathlib import Path

import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2] / "emulator/reports"
OUT = ROOT / "s199-evidence"
CASES = [
    ("S195 P660", "s195-evidence/pair/p660"),
    ("S195 P666", "s195-evidence/pair/p666"),
    ("S196 P666", "s195-evidence/196a/p666"),
    ("S196 P666", "s195-evidence/196b/p666"),
    ("S197 W4", "s197-evidence/first/w4"),
    ("S197 W2", "s197-evidence/second/w2"),
    ("S197 W2", "s197-evidence/minute/w2"),
    ("S198 Field", "s198-evidence/trial1/field"),
    ("S198 Field", "s198-evidence/minute/field"),
]
N = 60


def sample(path, prefix):
    with av.open(str(path)) as src:
        (v,) = src.streams.video
        if v.average_rate != 25 or prefix > v.frames or prefix < 36:
            raise ValueError((v.average_rate, v.frames, prefix))
        v.thread_count = 3
        for start in (12, prefix // 6 * 3, prefix - 3):
            src.seek(int(start / (25 * v.time_base)), stream=v)
            i = start
            for f in src.decode(v):
                t = f.pts * f.time_base * 25
                if t < start:
                    continue
                if (
                    t != i
                    or f.is_corrupt
                    or (f.width, f.height) != (3840, 2560)
                    or f.format.name not in ("yuvj420p", "yuv420p")
                    or f.color_range != 2
                ):
                    raise ValueError(f"Unexpected video frame {i} in {path}")
                planes = []
                for p in f.planes:
                    a = np.frombuffer(p, dtype=np.uint8).reshape(p.height, p.line_size)
                    planes.append(a[-12:, : p.width].copy())
                yield i, planes
                i += 1
                if i == start + 3:
                    break
            if i != start + 3:
                raise ValueError(f"Missing frame {i}")


def rounded(x):
    return np.asarray(x).round(4).tolist()


def relation(x, y):
    if x.std() < 1e-9 or y.std() < 1e-9:
        return None
    slope, offset = np.polyfit(x, y, 1)
    return {
        "r": rounded(np.corrcoef(x, y)[0, 1]),
        "slope": rounded(slope),
        "intercept": rounded(offset),
        "residual_sd": rounded((y - slope * x - offset).std()),
    }


def stats(raw, nums):
    rows = raw.astype(float).reshape(len(raw), 12, N, -1).mean(axis=-1)
    dy = rows[:, -1] - rows[:, -2]
    mean_dy = dy.mean(axis=0)
    # Keep the local brightness predictor independent of both rows in the difference.
    background = rows[:, -6:-2].mean(axis=(0, 1))
    return {
        "delta": rounded(dy.mean()),
        "delta_by_frame": rounded(dy.mean(axis=1)),
        "delta_by_zone": rounded(mean_dy),
        "delta_by_zone_range": rounded([mean_dy.min(), mean_dy.max()]),
        "delta_frame_zone_range": rounded([dy.min(), dy.max()]),
        "delta_by_phase": rounded([dy[np.array(nums) % 3 == k].mean() for k in range(3)]),
        "positive_zones": int((mean_dy > 0).sum()),
        "row_means": rounded(rows.mean(axis=(0, 2))),
        "last_minus_third_last": rounded((rows[:, -1] - rows[:, -3]).mean()),
        "local_background_range": rounded([background.min(), background.max()]),
        "versus_local_background": relation(background, mean_dy),
        "versus_horizontal_position": relation((np.arange(N) + 0.5) / N, mean_dy),
    }


def measure(key, folder):
    (path,) = (folder / "video").glob("*.MOV")
    stop = json.loads((folder / "stop.json").read_bytes())
    data = sorted(sample(path, stop["clean_prefix"]))
    nums = [i for i, _ in data]
    result = {
        "profile": key,
        "source": path.relative_to(ROOT).as_posix(),
        "frames": nums,
        "excluded_tail": stop["tail_frames"],
    }
    for p, name in enumerate(("Y", "Cb", "Cr")):
        raw = np.stack([planes[p] for _, planes in data])
        result[name] = stats(raw, nums)
    print(path.name, *(result[k]["delta"] for k in ("Y", "Cb", "Cr")), flush=True)
    return result, data[3][1][0]


def chart(results, strips):
    w2, short, minute = results[-3:]
    canvas = Image.new("RGB", (1040, 552), "#101927")
    draw = ImageDraw.Draw(canvas)
    light, gray, mint, gold, peach = "#eef5ff", "#b2c8dd", "#6ce2c8", "#ffcf76", "#fd9989"

    def label(x, y, s, size=19, color=light, bold=False):
        f = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        draw.text((x, y), s, fill=color, font=f)

    label(28, 14, "Nikon Z50     /     Светлая строка у нижней границы", 28, bold=True)
    label(
        28, 60, "Последние 12 строк кадра 750 на всю ширину. По вертикали увеличено в 6 раз.", 19, gray
    )
    for j, (record, raw, color) in enumerate(zip((w2, minute), (strips[-3], strips[-1]), (mint, gold))):
        y = 103 + j * 90
        label(28, y + 5, record["profile"], 19, color, True)
        label(28, y + 37, Path(record["source"]).stem, 17, gray)
        im = Image.fromarray(raw).resize((840, 12), Image.Resampling.BOX)
        canvas.paste(im.resize((840, 72), Image.Resampling.NEAREST), (168, y))
    label(28, 282, "Разница яркости двух нижних строк по участкам шириной 64 пикселя", 21, bold=True)
    for level in (0, 10, 20, 30, 40):
        y = 451 - level * 3
        draw.line((68, y, 1008, y), fill="#394a62")
        label(31, y - 13, str(level), 17, gray)
    for j, (record, color) in enumerate(((w2, mint), (short, peach), (minute, gold))):
        pts = [(68 + i * 940 / (N - 1), 451 - 3 * v) for i, v in enumerate(record["Y"]["delta_by_zone"])]
        draw.line(pts, fill=color, width=3)
        v = f"{record['Y']['delta']:+.2f}".replace(".", ",")
        label(70 + j * 312, 466, Path(record["source"]).stem + "    " + v + " Y", 20, color, True)
    label(
        28,
        510,
        "Среднее по 9 кадрам каждого ролика. У W2 и Field разные сцены. Диапазон Y от 0 до 255.",
        18,
        gray,
    )
    canvas.save(OUT / "row.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    reports, strips = zip(*(measure(key, ROOT / folder) for key, folder in CASES))
    payload = {
        "notes": [
            "Native full-range 8-bit Y, Cb, Cr. Last row minus penultimate in EACH plane, without RGB conversion.",
            "4:2:0 chroma rows span two luma lines. Their deltas cannot localize shifts to a single luma line.",
            "Three consecutive frames near start, middle and end of clean prefix per original. Previous stop.json identifies excluded tails.",
            "60 equal columns left to right. Regressions use 60 temporal means, predictor is mean of rows -6 through -3 or normalized X.",
            "Between sessions scenes differ. Slopes and correlations are descriptive only, not evidence for a particular ISP implementation.",
        ],
        "clips": reports,
    }
    (OUT / "row.json").write_text(json.dumps(payload, indent=2, allow_nan=False), encoding="utf-8")
    chart(reports, strips)
