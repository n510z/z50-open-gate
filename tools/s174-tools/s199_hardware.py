"""Render the Z50 Field/Guard comparison from the original video planes and scan reports."""

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from s197_report import frames, gray
from s197_crosscheck import measure
from s196_tail import chart


OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s199-evidence"
FIELD = OUT.parent / "s198-evidence/s199field/field"
SHORT = OUT / "trial1/guard"
LONG = OUT / "minute/guard"


def read(f, name):
    return json.loads((f / (name + ".json")).read_bytes())


def register():
    """Isolate the change from Field without relying on alignment to the photograph."""
    (photo,) = (OUT / "reference/photo").glob("*.JPG")
    with Image.open(photo) as still:
        ref = still.convert("L").resize((3840, 2560), Image.Resampling.LANCZOS)
    sources = [gray(next(frames(folder, [30]))) for folder in (FIELD, SHORT, LONG)]
    data = dict(
        photo=photo.name,
        frame=30,
        units="output pixels, positive means missing",
        order=["left", "right", "top", "bottom"],
        scope="Spatial block bootstrap under an affine model. No correction for pose, focus or lens effects.",
        vs_photo=[measure(ref, im) for im in sources],
        vs_field=[measure(sources[0], im) for im in sources[1:]],
    )
    (OUT / "registration.json").write_text(json.dumps(data, indent=2, allow_nan=False))
    for m in data["vs_photo"] + data["vs_field"]:
        print(m["loss"], m["worst_endpoint_loss"], [v[2] for v in m["endpoint_bootstrap_2p5_97p5"]])


def render(folders):
    canvas = Image.new("RGB", (1160, 610 + len(folders) * 52), "#101927")
    draw = ImageDraw.Draw(canvas)
    white, muted, mint, gold = "#f0f5ff", "#b1c7e0", "#76e7c9", "#ffc47c"

    def label(x, y, s, size=19, color=white, bold=False):
        draw.text(
            (x, y),
            s,
            font=ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size),
            fill=color,
        )

    def fmt(n, d=2):
        return f"{n:.{d}f}".replace(".", ",")

    label(28, 16, "Nikon Z50     /     Open Gate     •     3840 × 2560    /    25p", 30, bold=True)
    label(
        28,
        64,
        "Одна сцена. Кадр 30 из каждого оригинала. Под ним — последние 8 строк, растянутые по высоте.",
        19,
        muted,
    )
    rows = []
    for i, folder in enumerate(folders):
        report = read(folder, "summary")
        edge = read(folder, "all-edges")
        if report["decoded"] != edge["frames"] or report["name"] != edge["name"]:
            raise ValueError("Mixed source reports")
        name = "Field" if i == 0 else "Guard"
        color = gold if i == 0 else mint
        if i < 2:
            x = 28 + i * 564
            f = next(frames(folder, [30]))
            label(x, 108, name + "    /    " + report["name"], 21, color, True)
            canvas.paste(f.to_image().resize((540, 360), Image.Resampling.LANCZOS), (x, 146))
            plane = f.planes[0]
            strip = Image.frombytes(
                "L",
                (plane.width, 8),
                bytes(
                    memoryview(plane)[
                        (plane.height - 8) * plane.line_size : plane.height * plane.line_size
                    ]
                ),
                "raw",
                "L",
                plane.line_size,
            )
            strip = strip.resize((540, 8), Image.Resampling.BOX).resize(
                (540, 56), Image.Resampling.NEAREST
            )
            canvas.paste(strip, (x, 515))
        rows.append((name, report, edge, color))
    xs = [28, 202, 342, 505, 708, 933]
    for x, k in zip(
        xs, ["Профиль", "Время", "Кадры", "Скачок Y внизу", "Охват по фото", "Сбоев в конце"]
    ):
        label(x, 586, k, 18, muted)
    for j, (name, r, e, color) in enumerate(rows):
        y = 620 + 52 * j
        draw.line((28, y - 5, 1132, y - 5), fill="#35475b")
        for x, v in zip(
            xs,
            [
                name,
                fmt(r["seconds"]) + " с",
                str(r["decoded"]),
                fmt(e["bottom"]["mean"]),
                fmt(r["min_overlap"], 4) + " %",
                str(r["tail"]),
            ],
        ):
            label(x, y, v, 21, color if x in (28, 505) else white, True)
    canvas.save(OUT / "guard-vs-field.png")
    chart(folders, OUT / "stops.png")


if __name__ == "__main__":
    register()
    render([FIELD, SHORT, LONG])
