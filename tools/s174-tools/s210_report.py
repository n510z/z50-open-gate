"""Offline measurements for verified recordings only."""

import itertools
import json
from pathlib import Path

import av
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s210-evidence"


def read(p):
    return json.loads(p.read_bytes())


def clips():
    report = []
    for name in (
        "../s209-evidence/guard3",
        "ab/normal",
        "ab/off",
        "low",
        "guard-rate",
        "override",
        "guard72",
    ):
        root = OUT / name
        meta = read(root / "transfer.json")
        result = read(root / "verified.json")
        with av.open(str(root / "camera.mov")) as m:
            v = m.streams.video[0]
            packets = [(p.size, p.is_keyframe) for p in m.demux(v) if p.size]
            if (
                len(packets) != v.frames
                or v.frames != result["frames"]
                or not result["all_pts"]
                or abs(result["delta"]) > 16
            ):
                raise ValueError("Invalid video")
            keys = [i for i, p in enumerate(packets) if p[1]]
            report.append(
                {
                    "name": meta["name"],
                    "size": result["size"],
                    "rate": result["rate"],
                    "duration": result["duration"],
                    "frames": v.frames,
                    "GOP": sorted({b - a for a, b in itertools.pairwise(keys)}),
                    "profile": v.codec_context.profile,
                    "video_mbps": sum(p[0] for p in packets) * 8e-6 / result["duration"],
                    "depth": result.get("depth"),
                }
            )
    return report


def render():
    rows = clips()
    (OUT / "comparison.json").write_text(json.dumps(rows, indent=2))
    img = Image.new("RGB", (1080, 550), "#101b2c")
    d = ImageDraw.Draw(img)
    white, muted, green, gold = "#f5f7ff", "#b1c3db", "#66dfc9", "#ffbf77"

    def txt(x, y, s, n=20, color=white, bold=False):
        d.text(
            (x, y), s, font=ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", n), fill=color
        )

    txt(34, 20, "Nikon Z50    /    Битрейт видеопотока H.264", 32, white, True)
    txt(35, 74, "Измерен по пакетам исходных MOV без аудио. Единица измерения — Мбит/с.", 20, muted)
    for i, (title, pair) in enumerate(
        [("3840 × 2160    /    29,97 кадр/с", (3, 5)), ("3840 × 2560    /    25 кадр/с", (4, 6))]
    ):
        y = 127 + 180 * i
        txt(35, y, title, 22, white, True)
        for k, j in enumerate(pair):
            v = rows[j]
            rate = v["video_mbps"]
            col = green if k else gold
            line = y + 54 + 50 * k
            txt(36, line - 5, v["name"], 18, muted)
            txt(211, line - 5, f"{v['frames']} к.", 18, white)
            stop = 310 + 4.25 * rate
            d.rounded_rectangle((310, line, stop, line + 21), 5, col)
            txt(stop + 14, line - 6, f"{rate:.1f}".replace(".", ","), 21, col, True)
    txt(
        35,
        491,
        "В обеих парах частота и число кадров сохранены. Изменение битрейта не измеряет скорость ISP.",
        18,
        muted,
    )
    img.save(OUT / "rate.png")


if __name__ == "__main__":
    render()
