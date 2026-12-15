"""Show actual decoded MOV frames at the duplicated descriptor and at STOP."""

import json
from fractions import Fraction

import av
from PIL import Image, ImageDraw, ImageFont

from s206_cycle import OUT


def thumbnails(path, fps, indices):
    with av.open(str(path)) as mov:
        stream = mov.streams.video[0]
        for index in indices:
            stamp = Fraction(index, fps) / stream.time_base
            mov.seek(int(stamp), stream=stream)
            frame = next(f for f in mov.decode(stream) if f.pts >= stamp)
            if frame.pts != stamp or frame.is_corrupt:
                raise ValueError("Unexpected seek result")
            im = frame.to_image()
            im.thumbnail((312, 210), Image.Resampling.LANCZOS)
            yield im


def render(keys, dest):
    height = 145 + len(keys) * 325
    sheet = Image.new("RGB", (1340, height), "#0b1524")
    draw = ImageDraw.Draw(sheet)

    def label(x, y, text, size, fill="#e4edf8", bold=False):
        font = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        draw.text((x, y), text, font=font, fill=fill, anchor="lm")

    label(28, 42, "Nikon Z50   /   Проверка кадров MOV в QEMU", 32, bold=True)
    for row, key in enumerate(keys):
        folder = OUT / key / "qemu"
        info = json.loads((folder / "cycle.json").read_bytes())
        data = json.loads((folder / "decoded.json").read_bytes())
        fps = info["fps"]
        n = info["frames"]
        y = 104 + row * 325
        indices = [486, 487, 488, 489] if fps == 40 and n >= 490 else [0, n // 2, n - 2, n - 1]
        title = "4176 × 2784   /   25p" if fps == 25 else "3840 × 2160   /   40p"
        label(28, y, title, 24, "#86efdd", True)
        label(328, y, f"{n} кадров   ·   {n / fps:.2f} с   ·   TCG shift {info['cpu_shift']}", 21)
        repeats = data["repeated"]
        badge = (
            "Проверка пройдена"
            if info["passed"]
            else f"MOV цел · {len(info['guest_reads']['outliers'])} вне допуска"
            if data["movie_and_input_verified"] and "virtual_interval" in info["failures"]
            else "MOV цел · при старте +1"
            if info["failures"] == ["pending_at_start_reset"] and data["movie_and_input_verified"]
            else "Повтор № " + ", ".join(map(str, repeats))
            if repeats
            else "Проверка не пройдена"
        )
        label(957, y, badge, 20, "#86efdd" if info["passed"] else "#ffb47f", True)
        for k, (i, im) in enumerate(
            zip(indices, thumbnails(folder / "fat-001.mov", fps, indices), strict=True)
        ):
            x = 28 + k * 324
            top = y + 30 + (210 - im.height) // 2
            sheet.paste(im, (x, top))
            color = "#ffb47f" if i + 1 in repeats else "#e4edf8"
            if i + 1 in repeats:
                draw.rectangle(
                    (x - 3, top - 3, x + im.width + 2, top + im.height + 2), outline=color, width=3
                )
            text = f"№ {i + 1}   ·   {i / fps:.3f} с"
            if i == n - 1:
                text += "   ·   STOP"
            label(x, y + 268, text, 20, color)
        draw.line((28, y + 296, 1310, y + 296), fill="#2a3d55")
    label(
        28,
        height - 34,
        "Синтетическая мишень повторяется через 59 кадров. Номер под кадром — его позиция в MOV.",
        21,
        "#acbdd4",
    )
    sheet.save(OUT / dest)


if __name__ == "__main__":
    render(["25-minute", "40-long", "40-fast"], "frames.png")
