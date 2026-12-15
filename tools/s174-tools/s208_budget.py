"""Offline Guard/width comparison. Do not install calculated layouts on hardware."""

import json
from pathlib import Path

from s201_capacity import CHILD, RESERVE_DESCS, verify_map
from s203_refs import LIMITS

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s208-evidence"


def budget(w, h):
    if w % 16 or h % 16 or w * 2 != h * 3 or not (3840 <= w <= 4176):
        raise ValueError("Expected aligned 3:2")
    pitch = w + 144
    y = pitch * (h + 20)
    chroma = (y + 255) & ~255
    slot = (chroma + y // 2 + 1023) & ~1023
    need = (2 * y + 4095) & ~4095
    ring, preview = RESERVE_DESCS[45], RESERVE_DESCS[46]
    end = preview[4] + preview[1]
    start = end - need * 2
    free = start - (CHILD[4] + CHILD[1])
    slack = min(b - a for a, b in LIMITS) - y * 2
    if free < 0 or slack < 0 or slot * 34 > ring[1] or end != 0xBB821000:
        raise ValueError("Proposed bounds fail")
    return {
        "width": w,
        "height": h,
        "pitch": pitch,
        "macroblocks": (w // 16) * (h // 16),
        "available_slots": ring[1] // slot,
        "slot": slot,
        "input_bytes": pitch * h * 3 // 2,
        "above_16_mib": slot > 2**24,
        "pitch_above_4096": pitch > 4096,
        "visible_422_margin": preview[2] - w * h * 2,
        "padded_422_margin": preview[2] - y * 2,
        "reference_padded_margin": slack,
        "alternative_2e": {"slot": need, "base": hex(start), "gap": free, "margin": need - y * 2},
    }


def run():
    verify_map(reserve=True)
    guard = json.loads((OUT / "guard1/during.json").read_bytes())
    base = budget(3840, 2560)
    if (
        int(guard["refs"][3], 16) != base["input_bytes"]
        or int(guard["regions_2d"][0][3], 16) != base["slot"]
        or int(guard["input3"][20], 16) != base["pitch"]
    ):
        raise ValueError("Guard run differs from model")
    report = {
        "camera_verified": [3840, 2560],
        "note": "2E pitch and padding are conservative scenarios only. Neither threshold is proven.",
        "modes": [budget(w, w * 2 // 3) for w in (3840, 3936, 3984, 4032, 4080, 4176)],
    }
    (OUT / "budget.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    run()
