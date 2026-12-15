"""Offline Z50 WI T1/T2 serializer test. No device, boot, IRQ or filter model.

Compare against W2 RAM captures; transfer only 4/3 coefficients and timing
metadata from Z50's own smaller 1398x932 profile. The b value of that mode
is not calibrated for 4200 columns. Never use these synthetic records on USB.
"""

import json
import struct
from pathlib import Path

from s190_uhd import BASE, STOCK, WI, checked, parameters
from s197_width import ROOT, sp
from z50_native import Context, RAM
from build_open_gate_s131 import envelope, parse_block

EVIDENCE = ROOT / "emulator/reports"
T1, T2 = 0x1136C87C, 0x1136DD50


def align(n, size):
    return (n + size - 1) // size * size


def require(test, reason):
    if not test:
        raise ValueError(reason)


def candidate(stock):
    page = parameters(stock)
    # Preserve the W2 sensor geometry and both 4K header records.
    page[0x1D0:0x278] = stock[T1 - BASE + 0xD0 : T1 - BASE + 0x178]
    page[0x300:0x394] = stock[T2 - BASE : T2 - BASE + 0x94]
    require(envelope(page[0x100:0x278]) == (6, 16, 9), "Unexpected 4/3 T1 filter")
    require(struct.unpack_from("<2H", page, 0x270) == (1398, 1864), "Unexpected T1 donor")
    require(struct.unpack_from("<4H", page, 0x378) == (18, 4, 1638, 3), "Unexpected T2 donor")
    for b, at in ((0xD0, 0x31C), (0x120, 0x344)):
        taps, coefs = parse_block(page[0x100:0x278], b)
        require(
            taps == list(page[at : at + 3]) * 2 and coefs == list(page[at + 16 : at + 24]) * 2,
            "T1/T2 masks or taps disagree",
        )
    struct.pack_into("<2H", page, 0x270, 4200, 5600)
    for i, n in ((0x316, 3780), (0x31A, 4200), (0x36C, 2816)):
        struct.pack_into("<H", page, i, n)
    return page


def serialize(ctx, page):
    ctx.write(RAM, page)
    ctx.write(0x20069000, bytes(4096))
    ctx.call(0x10115578, (1, RAM + 0x1D0))
    ctx.call(0x10115704, (0, RAM + 0x300, RAM + 0x314))

    def words(start, count):
        return [hex(ctx.read_word(start + i * 4)) for i in range(count)]

    return dict(horizontal=words(0x20069E70, 4), vertical=words(0x20069ED0, 8))


def scaler(image, w, h, ow, oh, *, x_start=10, y_start=4):
    cpu, _ = sp.base_context(image)
    cpu.call(sp.GENERIC, (w, h, w, h, x_start, y_start, ow, oh, ow, oh, 1, RAM))
    data = cpu.u.mem_read(RAM, 32)
    x, y = struct.unpack_from("<2i", data)
    fields = struct.unpack_from("<8I", data)
    dx, dy = [(fields[i] & 0xFFFFFF) / 65536 for i in (2, 5)]
    return dict(
        origin=[x / 65536, y / 65536],
        step=[dx, dy],
        end_exclusive=[x / 65536 + ow * dx, y / 65536 + oh * dy],
    )


def budget(raw_slot, w, h, cw, ch, q, num, den):
    # Use conservative estimates, separate actual W2 strides from guesses.
    require(w * num <= 5600 * den and h * num <= 3780 * den, "Resizer outside wire window")
    require(cw + 20 <= w and ch + 16 <= h and q * 4 >= ch + 16, "Insufficient guards")
    pitch = align(w * 3 // 2, 16)
    imp_pitch = align(cw + 4, 16)
    imp = align(imp_pitch * (ch + 4) * 2, 1024)
    # Provisional bytes per pixel from W2 only. No proof of packing on new modes.
    q_pitch = align((w * 9 + 7) // 8, 16)
    e_pitch = align((w * 3 + 7) // 8, 16)
    pyr = align(q_pitch * q, 1024) + align(e_pitch * (q // 2), 1024)
    span = 0xB987D000 - 0xB0364000
    return dict(
        t1_t2_output=[w, h],
        ratio=[num, den],
        visible=[cw, ch],
        raw_pitch=pitch,
        raw_bytes=pitch * h,
        raw_slot=raw_slot,
        raw_slot_left=raw_slot - pitch * h,
        imp_pitch=imp_pitch,
        imp_slot_min=imp,
        imp_excess_per_slot=max(0, imp - 0x146D000),
        pyramid_shape=[[w // 4, q], [w // 8, q // 2]],
        pyramid_pitch_estimate=[q_pitch, e_pitch],
        pyramid_slot_estimate=pyr,
        pyramid_excess_per_slot_estimate=max(0, pyr - 0x35AC00),
        s149_free_after_repacking_estimate=span - 2 * imp - 4 * pyr,
        input_y_edges_at_imp_y2=[26 + i * num / den for i in (4, ch + 4)],
        input_x_span=cw * num / den,
        below_qemu_top_tolerance=(26 + 4 * num / den) < 31.5,
    )


def run():
    wi = bytes(checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI))
    stock = bytes(checked(ROOT / "emulator/firmware/extracted/z50-eg-stock.bin", STOCK))
    ctx = Context(wi)
    ctx.map(0x20069000, 4096)
    ctx.map(0xD0396000, 4096)  # WI override disabled
    pool = ctx.read_word(0x11369B48 + 4 * 0x11)
    raw_slot = ctx.read_word(pool + 8)
    require(raw_slot == 0x11A8000, "Unexpected raw slot")
    baseline = serialize(ctx, parameters(stock))
    path = EVIDENCE / "s197-evidence/minute/w2"
    (take,) = path.glob("202*.json")
    snap = json.loads(take.read_bytes())["snaps"]["rec_1.5s"]
    require(
        int(snap["out_channel"][21], 16) - int(snap["out_channel"][20], 16) == raw_slot,
        "Unexpected camera raw slot spacing",
    )
    diff = {
        key: [i for i, value in enumerate(baseline[key]) if value != snap[key][i]] for key in baseline
    }
    require(diff == {"horizontal": [], "vertical": [3, 5]}, "Unexpected deviations from W2 capture")
    wide = serialize(ctx, candidate(stock))
    require(
        wide["horizontal"] == [hex(n) for n in (4200 << 16 | 5600, 0x90810, 3780 << 16, 4200 << 16)]
        and wide["vertical"][1] == hex(2816),
        "Serializer truncated geometry",
    )
    return dict(
        WI=WI,
        STOCK=STOCK,
        reference=take.name,
        writer_addresses=["0x10115578", "0x10115704"],
        scaler=hex(sp.GENERIC),
        stock_filters=[hex(T1), hex(T2)],
        old_ratio_max_output=[5600 * 5 // 7, 3780 * 5 // 7],
        old_ratio_min_input_for_4116x2768=[(n * 7 + 4) // 5 for n in (4116, 2768)],
        w2=dict(
            serialized=baseline,
            camera={k: snap[k] for k in baseline},
            different_word_indices=diff,
            memory=budget(raw_slot, 4000, 2688, 3980, 2656, 668, 7, 5),
            final_scaler=scaler(wi, 3980, 2656, 3840, 2560),
        ),
        wide=dict(
            serialized=wide,
            memory=budget(raw_slot, 4200, 2816, 4180, 2792, 702, 4, 3),
            final_scaler=scaler(wi, 4180, 2792, 4096, 2736),
        ),
        limitations=[
            "Unicorn runs WI register writers with RAM MMIO. No device behavior or frame completion.",
            "T2 b=1638 belongs to the 1398-wide donor. Timing, vertical words 3/5 and ISP bit 6 unresolved.",
            "S90-S93 found lost frame-end with non-4000 T2 width. Do not send this fixture to hardware.",
            "Packed Bayer and pyramid strides extrapolated. IMP and pyramid buffers would need relocation.",
            "IMP Y=2 violates the S197 QEMU scene boundary on 4/3. Sensor crop not calibrated.",
            "Does not test encoder, image quality, slot ownership, throughput or Live View.",
        ],
    )


if __name__ == "__main__":
    data = run()
    out = EVIDENCE / "s198-evidence/isp.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(data, indent=2), encoding="utf8")
    print(out)
