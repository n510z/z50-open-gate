"""Offline only: native WI scaler coefficients and hypothetical H.264 frame allocations.

No camera, peripheral or codec calls. No change to the on-device width limits.
"""

import json
from pathlib import Path
import struct
import sys

from s190_uhd import WI, checked

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "emulator/tools"))
sys.path.insert(0, str(ROOT / "emulator/emulator"))
from encoder_geometry_lab import trace
import s125_scaler_probe as sp
from z50_native import RAM


def avc_budget(w, h, fps=25):
    """Table A-1 limits for a progressive sequence. Not a hardware ceiling.

    https://github.com/FFmpeg/FFmpeg/blob/e31778ac9ca14d76061f2bc23517a3e0824094e3/libavcodec/h264_levels.c#L44-L46
    """
    blocks = ((w + 15) // 16) * ((h + 15) // 16)
    return dict(
        blocks=blocks,
        per_second=blocks * fps,
        exceeds_51_frame=blocks > 36864,
        exceeds_51_rate=blocks * fps > 983040,
        exceeds_52_frame=blocks > 36864,
    )


def plan(w, h, offset=128):
    if min(w, h) <= 0 or offset < 0 or w % 2 or h % 2:
        raise ValueError("Expected positive even 4:2:0 dimensions and nonnegative offset")
    stride = max(3984, (w + offset + 15) & ~15)
    height = ((h + 15) & ~15) + 20
    chroma = (stride * height + 255) & ~255
    slot = (chroma + stride * height // 2 + 1023) & ~1023
    return dict(
        width=w,
        height=h,
        ratio_error_percent=round(100 * (2 * w / (3 * h) - 1), 5),
        offset=offset,
        stock_row_overflow=max(0, w + offset - 3984),
        proposed_pitch=stride,
        slot=slot,
        max_slots=0x25464000 // slot,
        macroblock_aligned=w % 16 == h % 16 == 0,
        avc_25p=avc_budget(w, h),
        pre_scaler_upscale=[w > 3980, h > 2656],
    )


def coefficients(image, w, h, x, y):
    cpu, _ = sp.base_context(image)
    cpu.call(sp.GENERIC, (3980, 2656, 3980, 2656, x, y, w, h, w, h, 1, RAM))
    fields = struct.unpack("<8I", cpu.u.mem_read(RAM, 32))
    step = [(fields[i] & 0xFFFFFF) / 65536 for i in (2, 5)]
    origin = [v / 65536 for v in struct.unpack("<2i", cpu.u.mem_read(RAM, 8))]
    end = [a + n * b for a, n, b in zip(origin, (w, h), step)]
    return dict(
        input_origin=[x, y],
        origin=origin,
        step=step,
        end=end,
        within_4000x2688=min(origin) >= 0 and end[0] <= 4000 and end[1] <= 2688,
    )


if __name__ == "__main__":
    image = bytes(checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI))
    result = dict(
        input_sha256=WI,
        scaler=hex(sp.GENERIC),
        assumed_crop=[3980, 2656],
        note="Synthetic scaler and AVC parameter inputs. RAM-backed MMIO, no codec or hardware test.",
        cases=[],
    )
    for w, h in [
        (3744, 2496),
        (3840, 2560),
        (3888, 2592),
        (4080, 2720),
        (4096, 2720),
        (4096, 2730),
        (4096, 2736),
    ]:
        item = plan(w, h)
        item["encoder"] = trace(image, w, h, 25)
        item["macroblocks_per_second_25p"] = 25 * item["encoder"]["macroblocks_per_frame"]
        if item["macroblocks_per_second_25p"] != item["avc_25p"]["per_second"]:
            raise ValueError("Macroblock count mismatch")
        item["native"] = [coefficients(image, w, h, 10, y) for y in (4, 16)]
        result["cases"].append(item)
        print(w, h, item["max_slots"], item["native"][0]["origin"])
    (ROOT / "emulator/reports/s197-evidence/width.json").write_text(json.dumps(result, indent=2))
