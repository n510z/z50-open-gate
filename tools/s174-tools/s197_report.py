"""Compare the two W2 runs directly, independently of the still. Offline only."""

import json
from pathlib import Path
from statistics import median

import av
from PIL import Image, ImageDraw, ImageFont

from s197_crosscheck import measure

ROOT = Path(__file__).resolve().parents[2] / "emulator/reports/s197-evidence"


def frames(folder, indices):
    (path,) = (folder / "video").glob("*.MOV")
    with av.open(str(path)) as src:
        (video,) = src.streams.video
        video.thread_type = "AUTO"
        for i in indices:
            src.seek(int(i / (25 * video.time_base)), stream=video)
            for f in src.decode(video):
                t = f.pts * f.time_base * 25
                if t < i:
                    continue
                if t != i or f.is_corrupt or (f.width, f.height) != (3840, 2560):
                    raise ValueError(f"Invalid frame at {i}")
                yield f
                break
            else:
                raise ValueError(f"Missing frame {i}")


def gray(f):
    return Image.fromarray(f.to_ndarray(format="gray"))


def compare(short, minute):
    a, b = [json.loads(next(p.glob("202*.json")).read_bytes()) for p in (short, minute)]
    if a["applied"]["journal"] != b["applied"]["journal"]:
        raise ValueError("Patch journals differ")
    ref = gray(next(frames(short, [65])))
    report = dict(
        reference="DSC_0312.MOV frame 65", movie="DSC_0313.MOV", same_patch_journal=True, measurements=[]
    )
    for f in frames(minute, [20, 375, 750, 1125, 1490]):
        m = measure(ref, gray(f))
        m["frame"] = round(f.time * 25)
        print(
            m["frame"], m["displacement_affine"], m["support_per_edge"], round(m["rms"], 3), flush=True
        )
        report["measurements"].append(m)
    (ROOT / "direct.json").write_text(json.dumps(report, indent=2))


def chart(folders):
    canvas = Image.new("RGB", (1296, 822), "#101927")
    pen = ImageDraw.Draw(canvas)

    def label(x, y, s, size=20, color="#e5edf7", bold=False):
        font = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        pen.text((x, y), s, font=font, fill=color)

    label(30, 18, "Z50    /    Open Gate    •    3840 × 2560    /    25p", 30, bold=True)
    label(30, 69, "Эталон    DSC_0310.JPG    •    5568 × 3712", 22)
    label(660, 69, "Видео    DSC_0313.MOV    •    кадр 750", 22)
    with Image.open(ROOT / "reference2/photo/DSC_0310.JPG") as im:
        canvas.paste(im.resize((606, 404), Image.Resampling.LANCZOS), (30, 112))
    frame = next(frames(folders[-1], [750]))
    canvas.paste(frame.to_image(width=606, height=404), (660, 112))
    columns = [30, 300, 465, 735, 1000]

    def row(y, items, header=False):
        for i, (x, s) in enumerate(zip(columns, items)):
            color = "#9eb6cf" if header else "#7ae4cc" if i == 2 else "#edf3fa"
            label(x, y, s, 19 if header else 22, color, bold=not header and i == 2)

    row(
        542,
        ["Исходный MOV", "Профиль", "Охват фото, медиана", "Уникальные кадры", "Скачки в конце"],
        True,
    )
    for i, p in enumerate(folders):
        read = lambda name: json.loads((p / (name + ".json")).read_bytes())
        fit, check, stop = read("fit"), read("integrity"), read("stop")
        area = median(m["polygon_percent"] for m in fit["measurements"])
        if fit["movie"] != check["name"] or stop["frames"] != check["decoded"]:
            raise ValueError("Inconsistent reports")
        y = 581 + i * 51
        pen.line((30, y - 6, 1266, y - 6), fill="#2f4054")
        row(
            y,
            [
                fit["movie"],
                p.name.upper(),
                f"{area:.3f} %".replace(".", ","),
                f"{check['distinct']} / {check['decoded']}",
                str(stop["tail_frames"]),
            ],
        )
    label(
        30,
        748,
        "Охват оценён по 3 кадрам каждого короткого ролика и 5 кадрам минутной записи.",
        19,
        "#acbfd6",
    )
    label(30, 778, "Нижняя часть сцены размыта. Точность у границ ограничена.", 19, "#acbfd6")
    canvas.save(ROOT / "comparison.png")


if __name__ == "__main__":
    folders = [ROOT / k for k in ("first/w4", "second/w2", "minute/w2")]
    chart(folders)
    compare(*folders[1:])
