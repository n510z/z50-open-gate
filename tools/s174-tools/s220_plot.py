"""The grid tags and decoded markers have different counters. Keep them separate."""

from PIL import Image, ImageDraw, ImageFont
from s220_grid import OUT, read


def plot():
    runs = read(OUT / "comparison.json")
    canvas = Image.new("RGB", (1210, 724), "#101e2d")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, value, size=20, fill="#eaf5ff", bold=False):
        font = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        draw.text((x, y), str(value), font=font, fill=fill, anchor="lm")

    green = "#50d4be"
    red = "#ff8a70"
    sub = "#aec5df"
    label(42, 48, "Nikon Z50   /   4K40 в QEMU", 36, bold=True)
    label(
        42,
        99,
        "15 пропущенных тактов обработки в каждом прогоне. Кадры проверены после декодирования MOV.",
        21,
        sub,
    )
    for x, name in [
        (42, "Лимит и режим"),
        (334, "Чтения сетки по порядку"),
        (806, "Подмены"),
        (940, "Разных"),
        (1060, "Кадр/с"),
    ]:
        label(x, 166, name, 19, sub)
    width = min(8, 450 // max(len(x["grid"]["rows"]) for x in runs.values()))
    for n, (key, row) in enumerate(runs.items()):
        y = 223 + n * 94
        g = row["grid"]
        label(
            42,
            y,
            f"{row['limit']}   /   "
            + ("ждать тройку" if row["mode"] == "pace" else "без ожидания"),
            22,
            bold=True,
        )
        for i, r in enumerate(g["rows"]):
            x = 334 + i * width
            draw.rectangle(
                (x, y - 11, x + width - 2, y + 11),
                fill=green if r["tag"] == r["seen"] else red,
            )
        x = 334 + g["3"]["uses"] * width - 1
        draw.line((x, y - 19, x, y + 19), fill="#ffffff", width=2)
        count = len(g["3"]["bad"]) + len(g["4"]["bad"])
        label(806, y, f"{count} / {len(g['rows'])}", 21, red if count else green, True)
        label(940, y, f"{row['unique']} / {row['frames']}", 21, bold=True)
        label(1060, y, f"{row['fps']:.2f}".replace(".", ","), 22, bold=True)
    label(42, 590, "Метка совпала", 20, green, True)
    label(250, 590, "Чужая метка", 20, red, True)
    label(465, 590, "Белая черта обозначает переход к завершению записи.", 20)
    label(
        42,
        646,
        "Столбец «Разных» показывает число уникальных меток изображения из всех кадров MOV.",
        19,
        sub,
    )
    label(
        42,
        682,
        "Темп рассчитан по виртуальным часам AVC. Синтетическая мишень, программный x264.",
        19,
        sub,
    )
    canvas.save(OUT / "comparison.png")


if __name__ == "__main__":
    plot()
