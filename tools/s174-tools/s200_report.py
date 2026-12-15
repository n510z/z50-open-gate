"""Read S200 run artifacts and render decoded MOV comparisons. No USB actions."""

import hashlib
import json

import av
from PIL import Image, ImageDraw, ImageFont

from s190_uhd import WI, checked
from s198_check import plot
from s198_framing import framing
from s198_isp import scaler
from s199_guard import margins
from s200_input import ROOT
from s200_run import OUT


def load(f, key):
    return json.loads((f / (key + ".json")).read_bytes())


CASES = ["full-4096", "full-4128", "full-4176", "full-4224", "exact-4176"]


def predict(img, plan):
    w, h = plan["output"]
    cw, ch = plan["isp_row"][4:6]
    rect = plan["imp"]["rect"]
    x = scaler(img, cw, ch, w, h, x_start=rect[0] + 2, y_start=rect[1] + 2)
    m = margins(x["origin"], x["step"], [w, h], rect)
    f = framing(*x["origin"], w * x["step"][0], h * x["step"][1], 4 / 3)
    return {"profile": plan["profile"], "output": [w, h], "scaler": x, "imp_margin_lrtb": m, "scene": f}


def predictions():
    img = bytes(checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI))
    results = [predict(img, load(OUT / name, "plan")) for name in CASES]
    (OUT / "scaler.json").write_text(
        json.dumps(
            {
                "source": WI,
                "assumption": "Unicorn isolated 10127c8e, preserve_aspect=1, x=IMP+2 y=IMP+2. Use in REC not established.",
                "rows": results,
            },
            indent=2,
        )
    )
    return results


def clip(folder, plan):
    t = load(folder, "trace")
    m = load(folder, "movie")
    if (
        m["cycle"]["failures"]
        or t["uhd25"]["lab_sha256"] != plan["lab_sha256"]
        or t["uhd25"]["prm_sha256"] != plan["prm_sha256"]
    ):
        raise ValueError("Trace mismatch")
    path = folder / "fat-001.mov"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with av.open(str(path)) as src:
        v = src.streams.video[0]
        avcc = v.codec_context.extradata
        if avcc[0] != 1 or avcc[3] != avcc[11] or avcc[8] & 31 != 7:
            raise ValueError("Missing or inconsistent AVC level in avcC and SPS")
        if [v.width, v.height] != plan["output"] or v.average_rate != 25:
            raise ValueError("Unexpected dimensions or rate")
        log = (folder / "devices.log").read_text(errors="replace")
        return {
            "output": [v.width, v.height],
            "frames": v.frames,
            "rate": float(v.average_rate),
            "level_idc": avcc[3],
            "profile": v.profile,
            "duration": float(v.time_base * v.duration),
            "distinct": m["movies"][0]["distinct_frames"],
            "D08_reads": log.count("Z50_H264_RESTART_READ"),
            "qemu": t["provenance"]["qemu"]["sha256"],
            "size": path.stat().st_size,
            "sha256": digest,
            "return_s": m["return_to_live_view_s"],
            "profile_name": plan["profile"],
            "slot_count": plan["slots_checked"],
            "pitch": plan["descriptor"]["pitch"],
            "warnings": [x for x in log.splitlines() if "width_gt_3840" in x][:1],
        }


def report():
    rows = []
    predictions()
    for name in CASES:
        d = OUT / name
        plan = load(d, "plan")
        a = load(d, "audit")
        row = clip(d / "qemu", plan)
        if row["sha256"] != a["sha256"] or row["frames"] != a["decoded"]:
            raise ValueError("Chart audit mismatch")
        row.update(
            lower_bound_contains=a["lower_bound_contains"],
            margins=a["min_slack"],
            tolerance=a["max_error"],
            duplicates=[
                [v["frame"], v["duplicate_of"]] for v in a["frames"] if v["duplicate_of"] is not None
            ],
        )
        rows.append(row)
    f = OUT / "exact-4176/motion"
    motion = clip(f, load(f.parent, "plan"))
    diag = load(f, "pattern")
    if (
        diag["cycle_failures"]
        or diag["sha256"] != motion["sha256"]
        or diag["decoded_phases"] != diag["dma"]
        or len(diag["dma"]) != motion["frames"]
    ):
        raise ValueError("Moving target audit mismatch")
    plot(
        [load(OUT / name, "audit") for name in ("full-4176", "exact-4176")],
        target=OUT / "coverage.png",
        sizes=("4176 × 2784",) * 2,
        windows=("Окно 4180 × 2792", "Окно 4188 × 2792"),
        note="Фото по центру сцены 5600 × 3728. Совпадение границ с матрицей Z50 требует проверки на камере.",
    )
    (OUT / "summary.json").write_text(json.dumps({"grid": rows, "motion": motion}, indent=2))
    img = Image.new("RGB", (1160, 820), "#101927")
    pen = ImageDraw.Draw(img)
    ink, muted, mint, gold = "#eff6ff", "#adc6e0", "#74ead6", "#ffd18a"

    def text(x, y, s, size=20, color=ink, bold=False):
        pen.text(
            (x, y),
            s,
            fill=color,
            font=ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size),
        )

    text(32, 20, "Nikon Z50    /    QEMU    •    Open Gate 25p", 31, bold=True)
    text(
        32,
        74,
        "Вход ISP 4200 × 2816     /     Сетка и движущаяся мишень     /     Кодировщик x264",
        20,
        muted,
    )
    xs = [32, 273, 488, 678, 894]

    def line(y, values, color=ink, bold=False):
        for x, s in zip(xs, values):
            text(x, y, s, 20, color, bold)

    line(132, ["Выход", "Окно ISP", "Буферы", "Кадры MOV", "После STOP"], muted)
    for i, r in enumerate([rows[0], rows[1], rows[4], rows[3]]):
        w, h = r["output"]
        y = 174 + i * 47
        pen.line((32, y - 8, 1128, y - 8), fill="#34465b")
        line(
            y,
            [
                f"{w} × {h}",
                "4188 × 2792" if w == 4176 else "4180 × 2792",
                str(r["slot_count"]),
                str(r["frames"]),
                "Live View",
            ],
            mint if w == 4176 else ink,
            w == 4176,
        )
    text(32, 375, "4176 × 2784    /    Четыре фазы движения из сохранённого MOV", 24, bold=True)
    with av.open(str(f / "fat-001.mov")) as src:
        for i, frame in enumerate(src.decode(video=0)):
            if i >= 4:
                break
            x = 32 + i * 276
            img.paste(frame.to_image().resize((267, 178), Image.Resampling.LANCZOS), (x, 425))
            text(x, 614, f"Кадр {i + 1}    •    Метка {diag['decoded_phases'][i] + 1}", 17, muted)
    text(
        32,
        668,
        f"Порядок подтверждён по изображению и адресам буферов для всех {motion['frames']} кадров.",
        19,
        mint,
    )
    text(
        32, 716, "Серые полосы — частотная мишень. Уменьшенное превью скрывает тонкие линии.", 19, muted
    )
    text(
        32,
        759,
        "Производительность и качество изображения на физической камере пока неизвестны.",
        19,
        gold,
    )
    img.save(OUT / "comparison.png")
    print(rows, motion)


if __name__ == "__main__":
    report()
