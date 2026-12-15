"""Measure every synthetic OG1 frame against a centred still, with uncertainty."""

import hashlib
import json
import sys
from pathlib import Path

import av
from PIL import Image, ImageDraw, ImageFont
from s191_edges import axis_edges

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "emulator/emulator"))
from og_coverage import measure

E = ROOT / "emulator/reports/s198-evidence"


def verify(folder, plan):
    trace = json.loads((folder / "trace.json").read_bytes())
    report = json.loads((folder / "movie.json").read_bytes())
    if (
        trace["uhd25"]["lab_sha256"] != plan["lab_sha256"]
        or report["cycle"]["failures"]
        or report["input_path"]["repeated_buffers"]
        or report["input_path"]["errors"]
    ):
        raise ValueError("Bad recording cycle or image mismatch")
    frames = []
    used = {}
    with av.open(str(folder / "fat-001.mov")) as src:
        v = src.streams.video[0]
        if [v.width, v.height] != plan["output"] or v.average_rate != 25:
            raise ValueError("Unexpected track")
        for i, f in enumerate(src.decode(v)):
            if f.pts * f.time_base * 25 != i or f.is_corrupt:
                raise ValueError("Corrupt frame or missing timestamp")
            digest = hashlib.sha256(f.to_ndarray(format="yuv420p").tobytes()).hexdigest()
            chart = measure(Image.fromarray(f.to_ndarray(format="gray")))
            edges = []
            errors = []
            for axis, n, total, photo in zip(
                ("x", "y"), chart["source_size"], (5600, 3728), (5568, 3712)
            ):
                a = axis_edges(chart[axis], n, total, photo)
                edges.extend([round((total - photo) / 2 - m, 3) for m in a["scene_missing"]])
                errors.extend([a["tolerance"]] * 2)
            frames.append(
                dict(
                    frame=i,
                    duplicate_of=used.get(digest),
                    slack_lrtb=edges,
                    tolerance=errors,
                    contains=min(edges) >= 0,
                    lower_bound_contains=all(x >= e for x, e in zip(edges, errors)),
                )
            )
            used[digest] = i
        if not frames or len(frames) != v.frames or len(frames) != report["input_path"]["transfers"]:
            raise ValueError("Incomplete decode")
    return dict(
        profile=plan["profile"],
        decoded=len(frames),
        distinct=len(used),
        contains=sum(x["contains"] for x in frames),
        lower_bound_contains=sum(x["lower_bound_contains"] for x in frames),
        min_slack=[min(v) for v in zip(*(x["slack_lrtb"] for x in frames))],
        max_error=[max(v) for v in zip(*(x["tolerance"] for x in frames))],
        frames=frames,
    )


def plot(results, *, target=E / "coverage.png", sizes=("4096 × 2736", "3840 × 2560"),
         windows=("Вход W2", "Вход Field"),
         note="Фото предполагается по центру сцены 5600 × 3728. На реальной камере Field ещё не проверен."):
    canvas = Image.new("RGB", (1152, 582), "#101927")
    d = ImageDraw.Draw(canvas)

    def label(x, y, s, size=19, color="#edf3fa", bold=False):
        d.text(
            (x, y),
            s,
            fill=color,
            font=ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size),
        )

    label(30, 18, "Nikon Z50    /    Охват фото в эмуляторе", 30, bold=True)
    label(30, 70, "Минимальный запас у каждой границы фото 5568 × 3712 по всем кадрам MOV", 22)
    label(
        30,
        111,
        "Шкала в пикселях сцены OG1. Белая метка показывает границу условного фото.",
        18,
        "#b4c7df",
    )
    for i, s in enumerate(("Слева", "Справа", "Сверху", "Снизу")):
        label(287 + 211 * i, 163, s, 21, bold=True)
    for j, row in enumerate(results):
        y = 218 + j * 130
        label(30, y, sizes[j], 22, bold=True)
        label(30, y + 37, windows[j], 19, "#afd4f6")
        label(30, y + 68, f"Вписалось {row['contains']} из {row['decoded']}", 18)
        for i, (v, e) in enumerate(zip(row["min_slack"], row["max_error"])):
            x = 287 + 211 * i
            color = "#74e1c7" if v >= e else "#ffad82" if v < 0 else "#f3d981"
            label(x, y, f"{v:+.2f}".replace(".", ","), 23, color, True)
            zero = x + 45
            d.line((x, y + 54, x + 175, y + 54), fill="#34475e", width=9)
            d.line((zero, y + 54, zero + v * 14, y + 54), fill=color, width=9)
            d.line((zero, y + 40, zero, y + 68), fill="white", width=3)
            label(x, y + 74, f"Допуск ±{e:.2f}".replace(".", ","), 16, "#b4c7df")
    d.line((30, 484, 1122, 484), fill="#384d66")
    label(30, 504, "Минус означает потерю края. Плюс означает запас за границей фото.", 19)
    label(
        30,
        538,
        note,
        18,
        "#b4c7df",
    )
    canvas.save(target)


if __name__ == "__main__":
    plans = json.loads((E / "ring.json").read_bytes())["cases"]
    results = []
    for name, plan in zip(("qemu-b", "qemu-field"), plans[1:], strict=True):
        row = verify(E / name, plan)
        print({k: v for k, v in row.items() if k != "frames"}, flush=True)
        results.append(row)
    plot(results)
    (E / "all-frames.json").write_text(
        json.dumps(
            dict(
                note="OG1 only. Positive values are estimated margins in scene pixels. Centred still hypothetical.",
                physical_coverage_verified=False,
                results=results,
            ),
            indent=2,
        )
    )
