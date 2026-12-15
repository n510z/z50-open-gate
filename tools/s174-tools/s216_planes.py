"""Identify which side of IIP slot publication first requested both video planes."""

import json
import re

import av
from s216_analyze import OUT, require


def first_pair(log, y, uv):
    # S214 WI UHD buffers have a 128-byte prefix. Use the actual channel 1
    # stride between planes rather than guessing UV from the width.
    slots = []
    reads = []
    programmed = []
    last = None
    index = None
    status = None
    indexed = []
    for i, line in enumerate(log.splitlines(), 1):
        if line.startswith("Z50_CAPTURE_OBSERVE R 0x24070c28 "):
            status = {"line": i, "value": line.split("value=")[1].split()[0]}
        elif line.startswith("Z50_CAPTURE_OBSERVE W 0x24070438 "):
            index = (
                int(line.split("value=")[1].split()[0], 16)
                if "rejected=0" in line
                else None
            )
        elif line.startswith("Z50_CAPTURE_OBSERVE W 0x2407043c "):
            m = re.search(r"value=0x([\da-f]+).*rejected=0", line)
            if not m or index is None:
                last = index = None
                continue
            v = int(m[1], 16)
            if last == (index - 1, y) and v == uv and index % 4 == 1:
                programmed.append(i)
                indexed.append(
                    {"y_index": index - 1, "uv_index": index, "last_status": status}
                )
            last = (index, v)
            index = None
        elif line.startswith("Z50_IIP_VIDEO_SLOT "):
            m = re.search(r"slot=1 mask=2 y=([\da-f]+) delta=([\da-f]+)", line)
            if m and int(m[1], 16) + 128 == y and int(m[2], 16) == uv - y:
                slots.append(i)
        elif (
            line.startswith(("Z50_IIP_VIDEO_DMA ", "Z50_IIP_VIDEO_MISS "))
            and f" y={y:08x} uv={uv:08x} " in line
        ):
            reads.append((i, line.split()[0], line))
    require(slots and reads and programmed, "missing one side of IIP/AVC exchange")
    n, kind, row = reads[0]
    require(programmed[0] < n, "missing prior plane pair")
    require(" size=4176x2784 pitch=4320" in row, "wrong geometry")
    return {
        "Y": hex(y),
        "UV": hex(uv),
        "pair_programmed_line": programmed[0],
        "index_pairs": indexed,
        "first_slot_line": slots[0],
        "first_request_line": n,
        "kind": kind,
        "requested_before_slot": n < slots[0],
        "pitch": 4320,
        "min_linear_10_bit_luma": (4176 * 10 + 7) // 8,
    }


def stream(path):
    with av.open(str(path)) as media:
        video = media.streams.video[0]
        frame = next(media.decode(video))
        return {
            "width": frame.width,
            "height": frame.height,
            "fps": str(video.average_rate),
            "codec": video.codec_context.name,
            "profile": video.profile,
            "format": frame.format.name,
            "bits": [c.bits for c in frame.format.components],
        }


def measure():
    results = {
        "Z50_S214_control": stream(OUT.parent / "s214-evidence/control/camera.mov")
    }
    for name in ["base", "fast", "grid20"]:
        d = OUT / name
        results[name] = {
            "QEMU": first_pair(
                (d / "devices.log").read_text(errors="replace"), 0xA4EE6080, 0xA5A73680
            ),
            "stream": stream(d / "fat-001.mov"),
        }
    return results


if __name__ == "__main__":
    (OUT / "planes.json").write_text(
        json.dumps(measure(), indent=2) + "\n", encoding="utf8"
    )
