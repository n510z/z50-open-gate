"""Replay the WI H.264 setup against captured parameter blocks, never on USB."""

import json
import struct
import sys
from pathlib import Path

from unicorn import UC_HOOK_MEM_WRITE

from s213_queue import OUT, RAM, ROOT, WI, Context, checked, require

AVC = 0x24070000
SAMPLES = ROOT / "mv10/apps/enctest2/reports"


def config(sample):
    words = [
        int(s, 16) for s in json.loads((SAMPLES / sample).read_bytes())["params_words"]
    ]
    require(len(words) == 104, "parameter layout")
    return struct.pack("<104I", *words)


def probe(image, *, extra_modes=()):
    c = Context(image)
    c.map(AVC, 0x2000)
    writes = []

    def trace(u, access, addr, size, value, data):
        require(size == 4, "register width")
        writes.append((addr - AVC, value))

    c.u.hook_add(UC_HOOK_MEM_WRITE, trace, begin=AVC, end=AVC + 0x1FFF)

    def replay(data, edits):
        p = bytearray(data)
        for i, v in edits.items():
            p[i] = v
        writes.clear()
        c.write(RAM, bytes(p))
        c.call(0x102AAC10, (RAM,), limit=5000)
        require(len(writes) > 50, "incomplete AVC setup")
        return dict(writes)

    def delta(a, b):
        require(a.keys() == b.keys(), "changed register set")
        return {hex(k): [hex(a[k]), hex(b[k])] for k in a if a[k] != b[k]}

    configs = {
        "25": config("20261115-021203-d0a0-1-r2.json"),
        "30": config("20261115-021403-d0a0-0.json"),
    }
    base = {k: replay(v, {}) for k, v in configs.items()}
    changes = {}
    for name, data in configs.items():
        require(data[0xDC] == 3, "stock DC")
        edits = {f"dc{i}": {0xDC: i} for i in range(5)}
        edits.update(
            deblock={12: 1, 13: 1, 14: 1},
            gop1={10: 1, 11: 0},
            gop1_both={10: 1, 11: 0, 40: 1, 41: 0},
            main={0x60: 77},
            baseline={0x60: 66},
            fixed_qp_flag={32: 0, 33: 0, 34: 0, 35: 0},
            level52={0x61: 52},
            fps40={6: 40, 7: 0},
            fps40_level52={6: 40, 7: 0, 0x61: 52},
        )
        changes[name] = {}
        for key, patch in edits.items():
            v = replay(data, patch)
            diff = delta(base[name], v)
            if key.startswith("dc"):
                require(
                    set(diff) <= {"0xe94"} and (v[0xE94] >> 9) & 7 == patch[0xDC],
                    "DC field",
                )
            changes[name][key] = diff
    modes = []
    stock_modes = [
        (3840, 2160, 40),
        (4176, 2784, 25),
        (4176, 2784, 30),
        (3840, 2560, 30),
        (4176, 2784, 29),
        (4096, 2736, 29),
        (4080, 2720, 29),
        (3840, 2560, 29),
        (3744, 2496, 29),
        (3840, 2160, 29),
    ]
    for w, h, fps in [*stock_modes, *extra_modes]:
        require(w > 0 and h > 0 and w % 16 == h % 16 == 0, "macroblock alignment")
        num, den = (30000, 1001) if fps == 29 else (fps, 1)
        require(c.call(0x102AB51C, (fps,)) == (den << 16) | num, "rate decoding")
        for level in (51, 52):
            p = bytearray(configs["25" if fps == 25 else "30"])
            struct.pack_into("<HHH", p, 2, w, h, fps)
            struct.pack_into("<H", p, 10, num // (2 * den) if den == 1 else 15)
            struct.pack_into("<H", p, 40, num // (2 * den) if den == 1 else 15)
            p[0x61] = level
            regs = replay(p, {})
            mb = w * h // 256
            per_second = c.call(0x102BF728, (level,))
            div = c.call(0x102BF6D0, (level,))
            limit = (regs[0xC88] << 16) | regs[0xC84]
            # WI 102ab2a2..102ab2ba uses a floor before division, then
            # shifts back. C80 is not an exact count for odd MB totals.
            rate_base = c.u.mem_read(c.read_word(0x102AB588) + 1, 1)[0]
            require(
                div == 2
                and rate_base == 172
                and limit == per_second * den // (div * num)
                and regs[0xC80] == 2 * (max(mb, per_second // rate_base) // div)
                and ((w, h, fps) not in stock_modes or regs[0xC80] == mb),
                "AVC register accounting",
            )
            modes.append(
                {
                    "size": [w, h],
                    "fps": num / den,
                    "rate_code": fps,
                    "level": level,
                    "blocks": mb,
                    "c80": regs[0xC80],
                    "c84": limit,
                    "twice_c84": 2 * limit,
                    "within_rate": mb * num <= per_second * den,
                    "within_level_frame_size": mb <= 36864,
                }
            )
    require(c.call(0x102BF728, (60,)) == 0, "unexpected level 6 support")
    return {
        "wi": WI,
        "compare_25_to_30": delta(base["25"], base["30"]),
        "variations": changes,
        "modes": modes,
        "scope": "Final register values from WI setup only, no other codec functions, silicon or throughput model.",
    }


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
    )
    res = probe(bytes(checked(path, WI)))
    OUT.mkdir(exist_ok=True)
    (OUT / "codec.json").write_text(json.dumps(res, indent=2), "utf8")
    print(res["compare_25_to_30"], res["variations"]["30"])
