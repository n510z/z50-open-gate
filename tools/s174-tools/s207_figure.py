"""Plot measured WI service backlog on the same host-time axis."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def plot(folder):
    image = Image.new("RGB", (1190, 620), "#0c1728")
    pen = ImageDraw.Draw(image)
    white, dim, grid = "#f2f6ff", "#a7bbd3", "#304058"
    mint, orange = "#72ebcb", "#ffb880"

    def label(x, y, text, size=18, color=dim, bold=False, anchor="la"):
        font = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        pen.text((x, y), text, color, font=font, anchor=anchor)

    label(46, 23, "Nikon Z50   /   Повторный REC в QEMU", 34, white, True)
    label(47, 81, "Состояние службы захвата после первого STOP и возврата в Live View", 21)
    for left, run, title in [
        (42, "207diag25", "4176×2784   ·   25p"),
        (615, "207clock40", "3840×2160   ·   40p"),
    ]:
        tr = json.loads((folder / run / "trace.json").read_bytes())
        keys = [v for v in tr["events"] if v.get("key_request", {}).get("key") == "rec"]
        t0 = keys[2]["t"]
        rows = [v for v in tr["events"] if v["name"] == "sample" and v["t"] >= t0]
        label(left, 142, title, 25, white, True)
        x = left + 39
        for i in range(0, 61, 15):
            y = 449 - i * 4
            pen.line((x, y, x + 465, y), grid)
            label(x - 11, y - 1, str(i), 17, anchor="rm")
        for i in range(0, 151, 30):
            label(x + i * 3.1, 458, str(i), 17, anchor="ma")
        for field, color in [("queue", mint), ("stop_count", orange)]:
            pts = [(x + (v["t"] - t0) * 3.1, 449 - v[field] * 4) for v in rows]
            pen.line(pts, color, 4)
            for a, b in pts:
                pen.ellipse((a - 3, b - 3, a + 3, b + 3), fill=color)
        label(x, 490, "Секунды на ПК после второго REC", 17)
    for x, color, caption in [
        (46, mint, "Очередь службы  ·  предел 60"),
        (615, orange, "Счётчик незавершённых заданий"),
    ]:
        pen.line((x, 565, x + 37, 565), color, 5)
        label(x + 51, 563, caption, 21, color, True, "lm")
    image.save(folder / "queue.png")


def clips(folder, runs):
    """Extract the two endpoints of each original MOV, including the second take."""
    from s206_figure import thumbnails

    height = 148 + 329 * len(runs)
    image = Image.new("RGB", (1340, height), "#0c1728")
    pen = ImageDraw.Draw(image)

    def text(x, y, caption, size, color="#d8e6fb", bold=False):
        font = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        pen.text((x, y), caption, color, font=font, anchor="lm")

    text(30, 42, "Nikon Z50   /   Два дубля без перезагрузки QEMU", 32, bold=True)
    for row, name in enumerate(runs):
        root = folder / name
        tr = json.loads((root / "trace.json").read_bytes())
        report = json.loads((root / "verified.json").read_bytes())
        fps = 25 if name.endswith("25") else 40
        mode = "4176 × 2784   ·   25p" if fps == 25 else "3840 × 2160   ·   40p"
        y = 104 + row * 329
        text(30, y, mode, 23, "#72ebcb", True)
        for i, movie in enumerate(tr["fat"]["movies"]):
            n = report["movies"][i]["decoded_frames"]
            x = 30 + i * 650
            text(x + 322, y, f"Дубль {i + 1}    /    {n} кадр.    /    {n / fps:.3f} с", 20)
            for j, frame in enumerate(thumbnails(root / movie["file"], fps, [0, n - 1])):
                xx = x + j * 319
                image.paste(frame, (xx, y + 24 + (210 - frame.height) // 2))
                label = "Начало" if j == 0 else "Конец"
                text(xx, y + 260, f"{label}   ·   {movie['file']}   ·   №{n if j else 1}", 19)
        pen.line((30, y + 294, 1309, y + 294), "#324b60")
    text(
        30,
        height - 33,
        "Кадры из исходных MOV на виртуальной карте. Синтетическая мишень с периодом 59 кадров.",
        20,
    )
    image.save(folder / "clips.png")


if __name__ == "__main__":
    plot(Path(__file__).resolve().parents[2] / "emulator" / "reports" / "s207-evidence")
