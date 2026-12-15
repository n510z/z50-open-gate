"""WI setup in Unicorn. Isolate width from frame size at nearly constant AVC work."""

import json

from s213_codec import ROOT, WI, checked, probe, require

WIDTHS = (3840, 4080, 4096, 4160, 4176)
RATES = (32, 35, 40)


def cases():
    # Closest whole number of macroblock rows to the stock 3840x2160 frame.
    controls = [(w, 16 * round(32400 / (w // 16)), 25) for w in WIDTHS]
    return controls + [(3840, 2160, n) for n in RATES]


def matrix(image):
    modes = cases()
    rows = probe(image, extra_modes=modes)["modes"][-2 * len(modes) :]
    result = []
    for (w, h, hz), r51, r52 in zip(modes, rows[::2], rows[1::2], strict=True):
        require(
            [r51["level"], r52["level"]] == [51, 52]
            and all(
                r["size"] == [w, h]
                and r["fps"] == hz
                and r["c80"] == (w * h // 256) & ~1
                and r["within_level_frame_size"]
                and r["within_rate"] == (hz == 25 or r["level"] == 52)
                for r in (r51, r52)
            ),
            "native setup differs",
        )
        blocks = r51["blocks"]
        if hz == 25:
            require(abs(blocks - 32400) <= 144, "width control too far from UHD")
        result.append(
            {
                "size": [w, h],
                "fps": hz,
                "mb_per_row": w // 16,
                "mb_frame": blocks,
                "wi_c80": r51["c80"],
                "exact_block_count": r51["c80"] == blocks,
                "delta_percent": round(100 * (blocks / 32400 - 1), 4),
                "c84_51": r51["c84"],
                "c84_52": r52["c84"],
                "rate_fits_51": r51["within_rate"],
                "rate_fits_52": r52["within_rate"],
                "pcm_pairs_per_frame_48k": f"{48000}/{hz}",
            }
        )
    return {
        "wi": WI,
        "scope": "Isolated setup writes only. No sensor, frame transfer, hardware AVC, ISP, mux or file.",
        "controls": result,
    }


if __name__ == "__main__":
    report = matrix(bytes(checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)))
    (ROOT / "emulator/reports/s222-evidence/width.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    for v in report["controls"]:
        print(
            v["size"],
            v["fps"],
            v["mb_frame"],
            v["delta_percent"],
            v["c84_51"],
            v["c84_52"],
        )
