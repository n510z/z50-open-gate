"""Offline S214 plane audit, no device or firmware writes. Inputs are archived WI/QEMU traces."""

import hashlib
import json
import re
import struct
from pathlib import Path

import av
import numpy as np
from s202_ring import row_fields, secondary
from s206_cycle import programmed_inputs
from s214_stop import HASH

REPORTS = Path(__file__).resolve().parents[2] / "emulator/reports"
OUT = REPORTS / "s215-evidence/planes.json"
BASE = 0x8AF00000
W, H, DX = 4176, 2784, 128


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def geometry(width, height):
    require(
        width > 0 and height > 0 and (width | height) & 15 == 0, "macroblock alignment"
    )
    pitch = width + 144
    padded = pitch * (height + 20)
    delta = (padded + 255) & ~255
    slot = (delta + padded // 2 + 1023) & ~1023
    return {
        "width": width,
        "height": height,
        "pitch": pitch,
        "delta": delta,
        "slot": slot,
        "macroblocks": width * height // 256,
        "pitch_over_4095": pitch > 4095,
        "slot_over_16MiB": slot > 1 << 24,
        "y_to_uv_margin": delta - (DX + (height - 1) * pitch + width),
        "uv_tail_margin": slot - (delta + DX + (height // 2 - 1) * pitch + width),
        "row_margin": pitch - DX - width,
    }


def staged(folder, width):
    # These are intended changes recorded before a trial, not samples while REC is active.
    undo = {
        int(r["address"], 16): bytes.fromhex(r["new"])
        for r in load(folder / "undo-ram.json")
    }
    state = load(folder / "expanded.json")
    geo = geometry(width, width * 2 // 3)
    pitch = geo["pitch"]
    require(
        struct.unpack_from("<4H", undo[0xD038E200], 0x30C)
        == (pitch, geo["height"] + 16) * 2,
        "staged geometry",
    )
    require(int.from_bytes(undo[0x10127690], "little") == geo["slot"], "staged stride")
    count = undo[0x100AE42C][2]
    pools = state["pools"]
    base, total = pools["45"][1:3]
    require(base == BASE and 0 < count <= total // geo["slot"], "staged ring")
    return {
        **geo,
        "slots": count,
        "ring_margin": total - count * geo["slot"],
        "secondary_slot": pools["46"][3],
    }


def layout_check(y, uv, geo, count):
    idx, off = divmod(y - BASE - DX, geo["slot"])
    require(off == 0 and 0 <= idx < count, "ring origin")
    require(uv - y == geo["delta"], "chroma offset")
    require(
        min(geo["y_to_uv_margin"], geo["uv_tail_margin"], geo["row_margin"]) >= 0,
        "plane bounds",
    )
    return idx


def compare_registers(log, height=H):
    expected = {
        0xE00: 0x8000 | W,
        0xE04: height,
        0x480: 0x40000000 | (W + 144),
        0xC80: W * height // 256,
        0x404: 0xF5553400,
        0x408: 0xF236B000,
    }
    for off, value in expected.items():
        values = re.findall(
            rf"^Z50_CAPTURE_OBSERVE W 0x24070{off:03x} size=4 value=0x(\w+) .*?rejected=0$",
            log,
            re.MULTILINE,
        )
        require([int(s, 16) for s in values] == [value], f"AVC {off:#x}")
    return {hex(k): hex(v) for k, v in expected.items()}


def descriptor(raw, geo):
    pitch = geo["pitch"]
    data = struct.unpack("<10HII", bytes.fromhex(raw))
    require(
        data[:10] == (2, pitch, pitch, pitch, geo["height"] + 16, W, geo["height"], DX, 0, 0),
        "WI descriptor fields",
    )
    return data[10] + DX, data[11] + DX


def compare(log, events, geo, count, *, dma_offset=0):
    height = geo["height"]
    regs = compare_registers(log, height)
    pairs = programmed_inputs(log)
    desc = [
        descriptor(e["encoder_input"], geo)
        for e in events
        if e.get("encoder_input") and e["mode"] == 16
    ]
    dma = [
        row_fields(l) for l in log.splitlines() if l.startswith("Z50_IIP_VIDEO_DMA ")
    ]
    require(len(desc) >= len(pairs) >= len(dma) > 0, "input coverage")
    slots = [layout_check(y, uv, geo, count) for y, uv in desc]
    for i, r in enumerate(pairs):
        require((int(r["y"], 16), int(r["uv"], 16)) == desc[i], f"AVC pair {i}")
    # Row diagnostics are capped. Check every visible submission but never assume a full trace.
    submits = [
        row_fields(l)
        for l in log.splitlines()
        if l.startswith("Z50_IIP_VIDEO_SLOT ") and " slot=1 " in l
    ]
    require(submits, "missing IIP submissions")
    for r in submits:
        y = int(r["y"], 16) + DX
        layout_check(y, y + int(r["delta"], 16), geo, count)
    for i, r in enumerate(dma):
        require((int(r["y"], 16), int(r["uv"], 16)) == desc[i], f"DMA pair {i}")
        require(
            int(r["n"]) == dma_offset + i + 1
            and r["repeat"] == "0"
            and r["size"] == f"{W}x{height}"
            and int(r["pitch"]) == geo["pitch"]
            and (r["win"], r["top"], r["rows"], r["sensor"])
            == ("1", "2", "3723", "3780"),
            f"DMA geometry {i}",
        )
    used = sorted(set(slots[: len(dma)]))
    require(used == list(range(count)), "unseen DMA slots")
    return {
        "registers": regs,
        "iip_slot_writes": len(submits),
        "descriptor_count": len(desc),
        "programmed_pairs": len(pairs),
        "dma": len(dma),
        "distinct_slots": len(used),
        "dma_slot_order": slots[: len(dma)],
    }


def top_rows(path, count):
    # Check the counter chart only. It has a flat 16-line top margin in the supplied fixture.
    ranges = []
    with av.open(str(path)) as f:
        for frame in f.decode(video=0):
            require(
                (frame.width, frame.height, frame.format.name) == (W, H, "yuv420p")
                and not frame.is_corrupt,
                "decode",
            )
            row = []
            for plane, lines in zip(frame.planes, (16, 8, 8)):
                pixels = np.frombuffer(
                    plane, dtype=np.uint8, count=lines * plane.line_size
                ).reshape(lines, -1)[:, : plane.width]
                row.append([int(pixels.min()), int(pixels.max())])
            ranges.append(row)
    require(len(ranges) == count, "decoded count")
    result = {
        k: [min(v[i][0] for v in ranges), max(v[i][1] for v in ranges)]
        for i, k in enumerate(("Y", "Cb", "Cr"))
    }
    return {"rows": 16, "frames": count, "ranges": result}


def run(ntsc):
    folder = REPORTS / "s214-evidence" / ("og30" if ntsc else "og25")
    tr = load(folder / "trace.json")
    cfg = tr["uhd25"]
    require(cfg["lab_sha256"] == HASH[ntsc], "unexpected WI guest")
    log = (folder / "devices.log").read_text(errors="replace")
    geo = geometry(W, H)
    ring = cfg["output_experiment"]
    pools = cfg["allocator"]["pools"]
    require(
        pools["45"][1:3] == [BASE, 625360896]
        and (ring["pitch"], ring["offset"], ring["slot"], ring["slots"])
        == (geo["pitch"], DX, geo["slot"], 34),
        "ring layout",
    )
    result = compare(log, tr["events"], geo, ring["slots"])
    path = folder / "fat-001.mov"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    require(
        digest
        == load(folder / ("validate30.json" if ntsc else "decoded.json"))["sha256"],
        "wrong MOV",
    )
    result["mov_sha256"] = digest
    result["top"] = top_rows(path, result["dma"])
    plan = {"secondary": {"start": pools["46"][1], "slot": pools["46"][3]}}
    previews = secondary(tr["events"], plan)
    require(
        previews
        and all(x["output"] == [3840, 2160] and x["margin422"] >= 0 for x in previews),
        "STOP preview",
    )
    result["preview"] = {
        **plan["secondary"],
        "observed_size": previews[0]["output"],
        "min_margin422": min(x["margin422"] for x in previews),
    }
    return result


def hypothetical(delta, pitch):
    # Count lines before the first valid UV byte. All following lines would
    # remain displaced as well. An offset within the 144-byte row gap also
    # predicts a vertical strip, not just a band at the top.
    geo = geometry(W, H)
    early = geo["delta"] - delta
    require(
        pitch == geo["pitch"] and 0 <= early <= 20 * pitch + 255, "outside padded gap"
    )
    whole, extra = divmod(early, pitch)
    require(extra <= pitch - W, "UV reader would span two active rows")
    return {
        "early_bytes": early,
        "full_luma_lines_before_first_valid_chroma": whole * 2,
        "unwritten_chroma_bytes_at_left_each_remaining_row": extra,
    }


def main():
    g = geometry(W, H)
    physical = {
        tag: staged(REPORTS / path, w)
        for tag, path, w in (
            ("S210", "s210-evidence/mid", 3936),
            ("S208", "s208-evidence/width1", 4080),
            ("S214", "s214-evidence/take25", 4176),
        )
    }
    result = {
        "scope": "Archived S214 QEMU descriptor and decoded chart checks. Camera entries are staging data only. No physical 4176 stream.",
        "staged": physical,
        "og25": run(False),
        "og30": run(True),
        "hypothetical_earlier_uv_origin": {
            label: hypothetical(g["pitch"] * (H + pad), g["pitch"])
            for label, pad in (
                ("visible_height", 0),
                ("descriptor_height", 16),
                ("no_align256", 20),
            )
        },
        "pitch_boundary_offline_control": geometry(3984, 2656),
        "analogues": {
            "iip_pitch_and_chroma_offset": "https://github.com/abaeyens/qemu-expeed/blob/2a29e303ead1888c52a3b2e3fcb9c70c4cb2e209/qemu/expeed6_iip.c#L135-L140",
            "z62_width_reader_limited_to_fhd": "https://github.com/xioi/z6iifw_patch/blob/553e0c601c907302ef9938492df01014214d9257/z62_extensions/sdk/raw12_hook_only.h#L166-L172",
        },
        "notes": [
            "Hardware field widths and the pink band on the physical camera are unresolved.",
            "QEMU applies the horizontal 128-byte offset to both planes and consumes the WI UV pointer.",
            "The QEMU STOP preview uses a smaller secondary slot than the physical S214 trial.",
            "Hypothetical UV misalignment would also displace the remaining chroma and expose padding at the left. Padding colour is unknown.",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print({k: result[k]["top"] for k in ("og25", "og30")})


if __name__ == "__main__":
    main()
