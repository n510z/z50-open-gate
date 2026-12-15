"""Offline timing audit. Runs WI writers in Unicorn on archived inputs only."""

import hashlib
import itertools
import json
import re
import statistics
import struct

from s190_uhd import BASE, STOCK, WI, checked, parameters
from s198_isp import EVIDENCE, ROOT, Context, candidate, require, serialize

OUT = EVIDENCE / "s205-evidence/sensor"
RUNS = (
    "s200-evidence/exact-4176/qemu",
    "s203-evidence/counter-run",
    "s204-evidence/transition/counter-run",
)
CAMERAS = ("s197-evidence/minute/w2", "s199-evidence/minute/guard")
T1, T2 = 0x1136E4DC, 0x1136E564


def budget(width, height, rows, n, d, fps):
    require(min(width, height, rows, n, d, fps) > 0, "invalid dimensions")
    require(width * n == 5600 * d and height * n <= rows * d, "resizer exceeds source")
    return {
        "input_pixel_rate_min": 5600 * rows * fps,
        "output_pixel_rate": width * height * fps,
        "period_ns": 1e9 / fps,
        "line_ns_upper_bound_without_blanking": 1e9 / fps / rows,
        "excess_wire_rows": (rows * d - height * n) / d,
        "excess_output_rows": rows * d // n - height,
    }


def stock_pages(stock, ctx):
    """Catalog all WI records. Avoid inferring a clock from a single scalar."""
    result = []
    for index in range(17):
        (a, n), (b, m) = [
            struct.unpack_from("<2I", stock, table - BASE + 8 * index) for table in (T1, T2)
        ]
        require(n == m and n <= 3, "T1/T2 shape")
        for k in range(n):
            page = bytearray(4096)
            p, q = a + 0x178 * k - BASE, b + 0x94 * k - BASE
            page[0x100:0x278] = stock[p : p + 0x178]
            page[0x300:0x394] = stock[q : q + 0x94]
            h, w = struct.unpack_from("<2H", page, 0x270)
            rows, _, columns = struct.unpack_from("<3H", page, 0x316)
            out = struct.unpack_from("<H", page, 0x36C)[0]
            control, num, value, den = struct.unpack_from("<4H", page, 0x378)
            result.append(
                {
                    "type": index,
                    "sub": k,
                    "T1": [w, h],
                    "T2": [rows, columns, out],
                    "ratio": [num, den],
                    "control": control,
                    "b": value,
                }
            )
            if index in (3, 4, 8) and k == 0:
                result[-1]["serialized"] = serialize(ctx, page)
    return result


def compare_camera(folder, reference):
    (path,) = (folder).glob("*c2b*.json")
    capture = json.loads(path.read_bytes())
    require(capture["steps"]["d0a0"] == 1 and capture["during"]["tg"] == 3780, "not 25p TG")
    out = {}
    for stage in ("rec_0.5s", "rec_1.5s"):
        snap = capture["snaps"][stage]
        require(reference["horizontal"] == snap["horizontal"], "horizontal register mismatch")
        diff = [
            i
            for i, (x, y) in enumerate(zip(reference["vertical"], snap["vertical"], strict=True))
            if x != y
        ]
        require(diff == [3, 5], "vertical deviation outside observed set")
        out[stage] = {hex(0x20069ED0 + i * 4): snap["vertical"][i] for i in diff}
    return {
        "source": path.name,
        "tg": 3780,
        "dynamic_words": out,
        "vertical_b": int(snap["vertical"][7], 16) >> 16,
    }


def cadence(log, expected, fps=25):
    irq = [
        int(t)
        for v, t in re.findall(
            r"^Z50_CAPTURE_OBSERVE R 0x24070c28 size=4 value=(0x[0-9a-f]+) .*? ns=(\d+) rejected=0",
            log,
            re.MULTILINE,
        )
        if int(v, 16) & 4096
    ]
    require(len(irq) == expected and len(irq) >= 3, "missing completion IRQ")
    delta = [b - a for a, b in itertools.pairwise(irq)]
    require(min(delta) > 0, "non-monotonic IRQ")
    return {
        "events": len(irq),
        "min_ns": min(delta),
        "median_ns": statistics.median(delta),
        "max_ns": max(delta),
        "mean_ns": statistics.mean(delta),
        "intervals_outside_1pct": sum(abs(t * fps - 1000000000) > 10000000 for t in delta),
        f"cadence_{fps}p_within_1pct": all(abs(t * fps - 1000000000) <= 10000000 for t in delta),
    }


def trace(folder, prm):
    tr = json.loads((folder / "trace.json").read_bytes())
    cfg = tr["uhd25"]
    require(cfg["prm_sha256"] == prm and cfg["source_sha256"] == WI, "different WI input")
    log = (folder / "devices.log").read_text(errors="replace")
    frames = sum(l.startswith("Z50_IIP_VIDEO_DMA ") for l in log.splitlines())
    require("Z50_H264_TIMING coded=4176x2784 fps=25/1" in log, "coded clock")
    good = "Z50_IIP_CROP sensor=26+3780 T2=4/3 in=3780 out=2816 ISP=4200/2816/8/2792 valid=1 T1=5600/4200 cycle=16 offX=3 width=4188"
    require(good in log, "missing active resizer")
    opt = tr["provenance"]["device_options"]
    return {
        "profile": cfg["profile"],
        "qemu": tr["provenance"]["qemu"]["sha256"],
        "crop_valid": log.count(good),
        "crop_invalid": log.count(good.replace("valid=1", "valid=0")),
        "configured_ppc_ns": int(opt["Z50_PPC_STREAM_PERIOD_NS"]),
        "configured_encoder_fps": int(opt["Z50_H264_FPS"]),
        "coded_fps": 25,
        "completion": cadence(log, frames),
    }


def run():
    stock = checked(ROOT / "emulator/firmware/extracted/z50-eg-stock.bin", STOCK)
    image = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
    ctx = Context(bytes(image))
    ctx.map(0x20069000, 4096)
    ctx.map(0xD0396000, 4096)
    catalog = stock_pages(stock, ctx)
    control = serialize(ctx, parameters(stock))
    page = candidate(stock)
    struct.pack_into("<3H", page, 8, 6304, 4200, 2816)
    struct.pack_into("<4H", page, 0x400, 4176, 2784, 4176, 2784)
    struct.pack_into("<2I", page, 0xBE0, 4176, 2784)
    digest = hashlib.sha256(page).hexdigest()
    wide = serialize(ctx, page)
    sweep = {}
    for b in (0, 492, 1195, 1638, 65535):
        alt = bytearray(page)
        struct.pack_into("<H", alt, 0x37C, b)
        result = serialize(ctx, alt)
        require(
            result["horizontal"] == wide["horizontal"]
            and result["vertical"][:7] == wide["vertical"][:7]
            and int(result["vertical"][7], 16) == (b << 16 | 7),
            "unexpected b coupling",
        )
        sweep[b] = result["vertical"][7]
    return {
        "wi": WI,
        "stock": STOCK,
        "prm_sha256": digest,
        "stock_profiles": catalog,
        "baseline": control,
        "expanded": wide,
        "camera": {path: compare_camera(EVIDENCE / path, control) for path in CAMERAS},
        "register_20069eec_sweep": sweep,
        "wire_budget": {
            "guard": budget(4000, 2688, 3780, 7, 5, 25),
            "wide": budget(4200, 2816, 3780, 4, 3, 25),
        },
        "qemu": {path: trace(EVIDENCE / path, digest) for path in RUNS},
        "sensor_timing_verified": False,
        "limits": [
            "No physical TG line clock or vertical blanking measured.",
            "The WI serializer places T2+0x7c in 0x20069eec bits 31:16. No proof of temporal units.",
            "AVC completion timestamps are guest virtual time, not sensor measurements.",
            "S93 lost frame-end bit 6 with non-4000 T2 width. Hardware 4200 remains unverified.",
        ],
    }


if __name__ == "__main__":
    report = run()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "timing.json").write_text(json.dumps(report, indent=2))
    print(report["wire_budget"], [r["completion"] for r in report["qemu"].values()])
