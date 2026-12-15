"""Contact sheet of frames decoded directly from the two verified QEMU files."""

import hashlib
from fractions import Fraction

import av
from PIL import Image, ImageDraw, ImageFont

from s202_ring import load, require
from s204_guard import OUT


def draw():
    canvas = Image.new("RGB", (1248, 860), "#091420")
    pen = ImageDraw.Draw(canvas)

    def label(x, y, text, size=21, shade="#e9f4ff"):
        pen.text((x, y), text, font=ImageFont.truetype("segoeui.ttf", size), fill=shade)

    label(28, 14, "Nikon Z50    /    Open Gate    /    QEMU", 31)
    label(
        28,
        64,
        "Надпись «4176 × 2784 / 25p» внутри кадров относится к общей мишени. Параметры MOV указаны над рядами.",
        20,
        "#abbfd5",
    )
    for row, (folder, report, rate) in enumerate(
        [
            (OUT / "guard-30/qemu", "clock", Fraction(30000, 1001)),
            (OUT / "transition/counter-run", "ring", Fraction(25, 1)),
        ]
    ):
        data = load(folder, report)
        path = folder / "fat-001.mov"
        n = data["frames"]
        require(
            data["mov"] == hashlib.sha256(path.read_bytes()).hexdigest()
            and not data.get("failures")
            and not data.get("cycle_failures"),
            "Recording rejected",
        )
        chosen = [0, n // 2, n - 1]
        top = 110 + row * 372
        with av.open(str(path)) as mov:
            video = mov.streams.video[0]
            require(video.average_rate == rate and video.frames == n, "MOV clock")
            label(
                28,
                top,
                f"{video.width} × {video.height}     /     {float(rate):.2f} кадр/с     /     {n} кадров".replace(
                    ".", ","
                ),
                25,
                "#7af1d7",
            )
            for i, frame in enumerate(mov.decode(video)):
                if i in chosen:
                    x = 28 + chosen.index(i) * 403
                    canvas.paste(
                        frame.to_image().resize((384, 256), Image.Resampling.LANCZOS), (x, top + 47)
                    )
                    label(
                        x,
                        top + 310,
                        f"Кадр {i + 1}    ·    {float(frame.pts * frame.time_base):.4f} с".replace(
                            ".", ","
                        ),
                        19,
                    )
    canvas.save(OUT / "frames.png")


if __name__ == "__main__":
    draw()
