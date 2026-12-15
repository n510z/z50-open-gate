"""Offline sampling bound on equal-field monochrome horizontal detail, not an ISP model.

Each band of the 5600x3728 chart has constant rows. Transform one measured
row per band. Keep the same horizontal field of view through both stages.
The ideal case discards frequencies at or above the new Nyquist limit.
The second case deliberately folds frequencies to show the risk of aliasing.
Neither filtering choice is a claim about Nikon, QEMU, Bayer or the codec.
"""

from pathlib import Path
from hashlib import sha256
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s200-evidence"
STAGES = {"Guard": 3988, "Full": 4180}
OUTPUTS = (3840, 4096, 4128, 4176, 4224)
FREQUENCIES = (1910, 1930, 1984, 2004, 2040, 2056, 2060, 2068, 2080, 2089, 2104, 2120)


def chart():
    src = np.empty((3728, 5600), np.uint8)
    x = np.arange(src.shape[1]) / src.shape[1]
    edges = np.linspace(0, src.shape[0], len(FREQUENCIES) + 1, dtype=int)
    for k, freq in enumerate(FREQUENCIES):
        row = np.rint(128 + 100 * np.cos(2 * np.pi * freq * x + 0.37))
        src[edges[k] : edges[k + 1]] = row
    return src, edges


def resize(samples, width, filtering):
    """Ideal periodic interpolation with optional prefilter before subsampling."""
    n = len(samples)
    freq = np.rint(np.fft.fftfreq(n) * n).astype(int)
    coeff = np.fft.fft(samples) / n
    # Split the self-conjugate source Nyquist bin between both signs.
    if n % 2 == 0:
        coeff[n // 2] *= 0.5
        coeff = np.append(coeff, coeff[n // 2])
        freq = np.append(freq, n // 2)
    keep = (np.abs(freq) * 2 < width) if filtering else np.ones(len(freq), bool)
    bins = np.zeros(width, complex)
    np.add.at(bins, freq[keep] % width, coeff[keep])
    return np.fft.ifft(bins * width).real


def peak(signal):
    spectrum = np.abs(np.fft.rfft(signal)) * 2 / len(signal)
    spectrum[0] = 0
    spectrum[-1] *= 0.5
    idx = int(spectrum.argmax())
    return idx, float(spectrum[idx]), spectrum


def calculate():
    src, edges = chart()
    rows = []
    examples = {}
    for k, freq in enumerate(FREQUENCIES):
        row = src[edges[k]].astype(float)
        f0, a0, _ = peak(row)
        if f0 != freq:
            raise ValueError("Chart frequency mismatch")
        for name, mid in STAGES.items():
            passed = resize(row, mid, True)
            unfiltered = resize(row, mid, False)
            for width in OUTPUTS:
                clean = resize(passed, width, True)
                dirty = resize(unfiltered, width, False)
                pc, ac, spec = peak(clean)
                pa, aa, _ = peak(dirty)
                gain = float(spec[freq] / a0) if freq < len(spec) else 0.0
                retained = gain > 0.99
                if retained != (freq * 2 < min(mid, width)) or (retained and pc != freq):
                    raise ValueError("Unexpected passband")
                if not retained and ac / a0 > 0.01:
                    raise ValueError("Excess residual after ideal band limitation")
                if freq == 2040 and width == 4096:
                    examples[name] = (clean, dirty, pa)
                rows.append(
                    dict(
                        cycles=freq,
                        stage=name,
                        intermediate=mid,
                        output=width,
                        ideal_retained=retained,
                        ideal_gain=round(gain, 7),
                        ideal_peak_amplitude_ratio=round(ac / a0, 7),
                        unfiltered_peak=pa,
                        unfiltered_alias=pa != freq,
                        unfiltered_peak_amplitude_ratio=round(aa / a0, 7),
                    )
                )
    report = dict(
        source=[5600, 3728],
        source_u8_sha256=sha256(src.tobytes()).hexdigest(),
        band_edges=edges.tolist(),
        phase_rad=0.37,
        units="cycles per full image width, identical field of view",
        assumptions=[
            "Single horizontal monochrome sinusoid per band. Row-invariant in Y.",
            "Periodic DFT at each stage, ideal prefilter vs deliberate aliasing.",
            "No optical, Bayer, ISP, compression, camera or QEMU measurements.",
        ],
        strict_nyquist_bounds={
            name: {str(w): min(mid, w) / 2 for w in OUTPUTS} for name, mid in STAGES.items()
        },
        cases=rows,
    )
    return report, examples


def render(report, examples):
    canvas = Image.new("RGB", (1240, 854), "#101927")
    d = ImageDraw.Draw(canvas)
    white, gray, green, gold = "#eef5ff", "#afc5df", "#72e5bf", "#ffbc80"
    fonts = {}

    def label(x, y, text, size=18, color=white, bold=False, center=False):
        if (size, bold) not in fonts:
            fonts[size, bold] = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        d.text((x, y), text, fill=color, font=fonts[size, bold], anchor="mm" if center else "la")

    label(30, 18, "Предел горизонтальной детализации", 32, white, True)
    label(
        30,
        69,
        "Синтетический расчёт для одного поля зрения. Без измерений на камере или в QEMU.",
        21,
        gray,
    )
    label(30, 117, "Вход → выход", 19, white, True)
    label(307, 108, "Пар светлых и тёмных линий по ширине исходной таблицы 5600 × 3728", 18, gray)
    for j, f in enumerate(FREQUENCIES):
        label(340 + j * 74, 154, str(f), 18, white, True, True)
    passed = {(r["stage"], r["output"], r["cycles"]): r["ideal_retained"] for r in report["cases"]}
    for i, w in enumerate(OUTPUTS):
        for k, (name, mid) in enumerate(STAGES.items()):
            y = 176 + i * 68 + k * 31
            label(30, y + 1, f"{name}   {mid} → {w}", 18, white, k == 1)
            for j, f in enumerate(FREQUENCIES):
                x = 306 + j * 74
                ok = passed[name, w, f]
                d.rounded_rectangle(
                    (x, y, x + 68, y + 26), radius=5, fill="#196253" if ok else "#28384d"
                )
                if ok:
                    d.line([(x + 27, y + 15), (x + 32, y + 20), (x + 42, y + 10)], fill=green, width=3)
                else:
                    d.line([(x + 28, y + 15), (x + 40, y + 15)], fill=gray, width=2)
    label(
        30,
        518,
        "Зелёный — частота сохранена после идеального фильтра. Серый — частота удалена.",
        19,
        gray,
    )
    label(30, 566, "2040 пар линий   /   выход 4096   /   фрагменты по 144 пикселя", 23, white, True)
    for i, (name, idx, desc, col) in enumerate(
        [
            ("Guard", 0, "Guard с фильтром", gray),
            ("Guard", 1, "Guard без фильтра", gold),
            ("Full", 0, "Full с фильтром", green),
        ]
    ):
        x = 30 + 397 * i
        label(x, 611, desc, 19, col, True)
        row = np.rint(np.clip(examples[name][idx][:144], 0, 255)).astype("uint8")
        patch = Image.fromarray(row.reshape(1, 144)).resize((288, 66), Image.Resampling.NEAREST)
        canvas.paste(patch, (x, 650))
    label(30, 730, "Ровное поле", 18, gray)
    label(427, 730, f"Ложный узор, {examples['Guard'][2]} пар", 18, gold)
    label(824, 730, "Исходный узор, 2040 пар", 18, green)
    label(
        30,
        797,
        "При входе 4180 верхняя граница — менее 2090 пар, даже если записать файл шириной 4224.",
        20,
        white,
    )
    canvas.save(OUT / "detail.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    report, examples = calculate()
    (OUT / "detail.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    render(report, examples)
    print(len(report["cases"]), "measurements", report["strict_nyquist_bounds"])
