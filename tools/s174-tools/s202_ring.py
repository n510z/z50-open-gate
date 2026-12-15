"""Reconcile WI's frame descriptors, IIP DMA, decoded markers and the S201 pool sizes."""

import argparse
import hashlib
import json
import re
import struct
from collections import Counter

import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from s202_chart import OUT, PERIOD, read_marker

PLAN = OUT.parent / "s200-evidence/exact-4176"
CAM = OUT.parent / "s201-evidence/capacity1"


def load(folder, name):
    return json.loads((folder / f"{name}.json").read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def row_fields(line):
    return dict(re.findall(r"(\w+)=([^ ]+)", line))


def inspect_ring(log, events, plan, period):
    region = plan["region"]
    pitch = plan["descriptor"]["pitch"]
    w, h = plan["output"]
    base, slot, count = (region[k] for k in ("base", "slot", "count"))
    dx = plan["output_experiment"]["offset"]
    dy = plan["descriptor"]["chroma_delta"]
    require((w, h, pitch, dx, count) == (4176, 2784, 4320, 128, 34), "Unexpected profile")
    require(base + slot * count <= base + region["capacity"], "Overcommitted ring")
    pairs = []
    for e in events:
        if e.get("encoder_input") and e.get("mode") == 16:
            raw = bytes.fromhex(e["encoder_input"])
            parts = struct.unpack("<10HII", raw)
            require(parts[:10] == (2, pitch, pitch, pitch, h + 16, w, h, dx, 0, 0), "Changed WI format")
            pairs.append((parts[10] + dx, parts[11] + dx))
    rows = []
    scanned = set()
    pending = set()
    loaded = set()
    for line in log.splitlines():
        if line.startswith("Z50_IIP_VIDEO_ROW ") and " ch=0 " in line:
            r = row_fields(line)
            addr = int(r["slots"].split("/")[1], 16)
            if not rows and base <= addr < base + region["total"]:
                scanned.add(addr)
        elif line.startswith("Z50_IIP_VIDEO_SLOT ") and " slot=1 " in line:
            r = row_fields(line)
            addr = int(r["y"], 16)
            if base <= addr < base + region["total"]:
                require(addr not in pending, "Overwritten submission")
                pending.add(addr)
        elif line.startswith("Z50_IIP_VIDEO_DMA "):
            r = row_fields(line)
            y, uv = int(r["y"], 16), int(r["uv"], 16)
            idx, off = divmod(y - dx - base, slot)
            order = int(r["order"])
            n = len(rows)
            require(
                0 <= idx < count
                and off == 0
                and uv == y + dy
                and y + (h - 1) * pitch + w <= uv - dx
                and uv + (h // 2 - 1) * pitch + w <= base + (idx + 1) * slot,
                f"Plane outside slot at {n}",
            )
            require(
                int(r["n"]) == n + 1
                and int(r["pitch"]) == pitch
                and r["win"] == "1"
                and r["size"] == f"{w}x{h}"
                and r["repeat"] == "0"
                and (not rows or order == rows[-1]["order"] + 1)
                and int(r["input"]) == order % period,
                f"DMA order or geometry at {n}",
            )
            if n < len(pairs):
                require(pairs[n] == (y, uv), f"WI/DMA disagreement at {n}")
            preload = r["replaced_unread"] == "1"
            if preload:
                require(
                    y - dx in scanned - loaded and r["submitted"] == "1" and y - dx in pending,
                    f"Unexpected replacement at {n}",
                )
            if r["submitted"] == "1":
                # The device intentionally caps SLOT diagnostics. Only verify
                # the replacement above with those auxiliary lines.
                pending.discard(y - dx)
            loaded.add(y - dx)
            rows.append(
                {
                    "frame": n,
                    "order": order,
                    "phase": int(r["input"]),
                    "dma_sequence": int(r["seq"]),
                    "slot": idx,
                    "y": hex(y),
                    "uv": hex(uv),
                    "preload_replaced": preload,
                }
            )
    require(len(pairs) >= min(16, len(rows)), "Not enough actual descriptors")
    return rows, len(pairs)


def secondary(events, plan):
    result = []
    for e in events:
        if "secondary_2e" not in e:
            continue
        data = e["secondary_2e"]
        raw = bytes.fromhex(data["descriptor"])
        yp, cp, stride, lines, w, h, x, y = struct.unpack_from("<8H", raw, 0x1A)
        luma, chroma = struct.unpack_from("<II", raw, 0x2C)
        s = plan["secondary"]
        idx, off = divmod(luma - s["start"], s["slot"])
        require(
            idx in (0, 1)
            and off < 512
            and luma + yp * h == chroma
            and yp == cp == stride >= w > 0
            and lines == h > 0
            and not (x or y),
            "Secondary descriptor",
        )
        tail = s["start"] + (idx + 1) * s["slot"] - chroma
        result.append(
            {
                "t": e["t"],
                "output": [w, h],
                "stride": stride,
                "index": idx,
                "prm": data["prm"],
                "y": hex(luma),
                "uv": hex(chroma),
                "margin420": tail - cp * (h // 2),
                "margin422": tail - cp * h,
            }
        )
    return result


def verify_stop(requests, rows, *, allow_drain=False, events=(), shadow=False):
    """The STOP key may precede the last input of the three-picture DMA group."""
    n = len(rows)
    require(n > 0 and len(requests) >= n, "Incomplete native descriptor trace")
    if shadow:
        from s204_shadow import verify_drain

        return verify_drain(requests, rows, events)
    drain = requests[n - 1]["prep"] == 4
    if drain:
        require(
            allow_drain
            and n >= 3
            and n % 3 == 0
            and requests[n - 3].get("prm_magic") == 0x314D5250
            and len({r["dma_sequence"] for r in rows[-3:]}) == 1
            and requests[n - 2].get("prm_magic") == 0
            and requests[n - 1].get("rec_state") == 1
            and any(
                e.get("name") == "key_decoded"
                and e.get("prep") == 3
                and e.get("rec_state") == 1
                and e.get("prm_magic") == 0
                and requests[n - 3]["t"] <= e["t"] <= requests[n - 2]["t"]
                for e in events
            ),
            "Unverified STOP transition",
        )
    boundary = n - int(drain)
    require(
        all(e["prep"] == 3 for e in requests[:boundary])
        and all(e["prep"] == 4 and e.get("prm_magic") == 0 for e in requests[boundary:]),
        "Unmatched input before stop",
    )
    return int(drain)


def audit(name, *, root=OUT, plan_dir=PLAN):
    folder = root / name
    plan = load(plan_dir, "plan")
    camera = load(CAM, "expanded")["pools"]
    baseline = load(PLAN, "plan")
    require(
        camera["45"][1:3] == [plan["region"]["base"], plan["region"]["capacity"]]
        and camera["46"][1:4] == [baseline["secondary"][k] for k in ("start", "total", "slot")],
        "S201 mismatch",
    )
    if plan_dir != PLAN:
        require(
            plan["profile"] == "lab-reserve-4176"
            and plan["secondary"] == {"start": 0xB8BC7000, "total": 46505984, "slot": 23252992}
            and plan["region"] == baseline["region"],
            "Unverified guest reserve",
        )
    tr = load(folder, "trace")
    m = load(folder, "movie")
    require(all(tr["uhd25"][k] == plan[k] for k in ("lab_sha256", "prm_sha256")), "Wrong lab image")
    log = (folder / "devices.log").read_text(errors="replace")
    phases = PERIOD if name == "counter-run" else 4
    rows, observed = inspect_ring(log, tr["events"], plan, phases)
    desc = secondary(tr["events"], plan)
    path = folder / "fat-001.mov"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    require(digest == tr["fat"]["movies"][0]["sha256"], "Different FAT extraction")
    expected = None
    if phases == 4:
        pattern = load(folder, "pattern")
        require(pattern["sha256"] == digest, "Stale marker audit")
        expected = pattern["decoded_phases"]
    shots = {}
    unique = set()
    chosen = {0, 31, 32, 33, 34, 35, 65, 66, 67, 68, len(rows) - 2, len(rows) - 1}
    with av.open(str(path)) as mov:
        v = mov.streams.video[0]
        require((v.width, v.height, v.average_rate) == (4176, 2784, 25), "Wrong video")
        for i, f in enumerate(mov.decode(v)):
            require(
                i < len(rows) and not f.is_corrupt and f.pts * f.time_base * 25 == i, "Invalid timestamp"
            )
            p = f.planes[0]
            y = np.frombuffer(p, dtype=np.uint8).reshape(f.height, p.line_size)[:, : f.width]
            marker = read_marker(y) if phases == PERIOD else expected[i]
            require(marker == rows[i]["phase"], f"Wrong image at {i}")
            unique.add(hashlib.sha256(y.tobytes()).digest())
            rows[i]["decoded"] = marker
            if i in chosen and phases == PERIOD:
                shots[i] = f.to_image().resize((340, 227), Image.Resampling.LANCZOS)
        require(
            i + 1 == v.frames == len(rows) == m["encoder_timing"]["frame_irqs"], "Incomplete transfer"
        )
    usage = Counter(r["slot"] for r in rows)
    require(len(usage) == 34 and len(rows) >= 68, "Ring did not wrap")
    slots = [r["slot"] for r in rows]
    recurrence = next((p for p in range(1, len(rows) // 2 + 1) if slots[4:-p] == slots[4 + p :]), None)
    require(
        m["input_path"]["transfers"] == len(rows)
        and m["input_path"]["wi_order"]
        and not m["input_path"]["errors"],
        "Invalid input pipeline",
    )
    movie = m["movies"][0]
    requests = [e for e in tr["events"] if e.get("encoder_input") and e.get("mode") == 16]
    phases_by_stage = Counter(e["prep"] for e in requests)
    post_stop = requests[len(rows) :]
    drain = (
        verify_stop(
            requests,
            rows,
            allow_drain=plan_dir != PLAN,
            events=tr["events"],
            shadow=tr["uhd25"]["profile"] == "lab-shadow-4176",
        )
        if phases == PERIOD
        else None
    )
    result = {
        "frames": len(rows),
        "seconds": len(rows) / 25,
        "distinct_y": len(unique),
        "native_descriptors": observed,
        "native_by_prep": dict(phases_by_stage),
        "native_matched_y_uv": min(len(rows), observed),
        "after_last_encoded_input": len(post_stop),
        "encoded_during_prep4": drain,
        "last_input_prm": requests[min(len(rows), observed) - 1].get("prm_magic"),
        "traced_2e": desc,
        "stop": m["encoder_stops"],
        "per_slot": dict(sorted(usage.items())),
        "unique_slots": len(usage),
        "steady_slot_period": recurrence,
        "replaced_preloads": [r["frame"] for r in rows if r["preload_replaced"]],
        "cycle_failures": m["cycle"]["failures"],
        "audio": movie["audio"],
        "preview": m["previews"],
        "qemu": tr["provenance"]["qemu"]["sha256"],
        "lab": plan["lab_sha256"],
        "mov": digest,
        "rows": rows,
    }
    (folder / "ring.json").write_text(json.dumps(result, indent=2))
    print({k: v for k, v in result.items() if k not in ("rows", "per_slot")})
    require(
        not m["cycle"]["failures"]
        and m["encoder_stops"] == [len(rows)]
        and movie["audio"]["length_match"],
        "WI recording cycle failed",
    )
    if shots:
        plot(shots, rows, root)
    if phases == PERIOD:
        require(
            desc
            and all(
                min(x["margin420"], x["margin422"]) >= 0
                and x["prm"][0] == 0
                and x["output"] == [3840, 2160]
                for x in desc
            ),
            "STOP capacity unknown",
        )


def plot(shots, rows, root=OUT):
    img = Image.new("RGB", (1460, 966), "#09111d")
    d = ImageDraw.Draw(img)

    def label(x, y, text, size, color="#f2f7fb"):
        d.text((x, y), text, font=ImageFont.truetype("segoeui.ttf", size), fill=color)

    label(26, 10, "Z50   /   QEMU   /   4176 × 2784   /   25p", 32)
    label(
        26,
        57,
        "Кадры из MOV. Число в центре — метка входа по модулю 59. Нумерация с нуля.",
        20,
        "#a4bad4",
    )
    for n, (i, frame) in enumerate(shots.items()):
        x, y = 26 + n % 4 * 356, 103 + n // 4 * 280
        img.paste(frame, (x, y))
        label(x, y + 230, f"Кадр {i:03}     Буфер {rows[i]['slot']:02}", 21, "#86efdd")
    img.save(root / "wrap.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=["full-run", "counter-run"])
    audit(parser.parse_args().name)
