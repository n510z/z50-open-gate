"""S226 offline verifier for alternative Open Gate and 32p/40p/48p profiles.

Executes real Nikon Z50 C2.60 (EG1630WI.BIN) code in Unicorn:
  1. `encoder_input_select` (0x101271c4) with stock offset_x=0x80 vs offset_x=0
     (0x10127218: 80 21 -> 00 21), calculating slot sizes and testing
     hypothetical limits separately from the measured descriptor.
  2. `FUN_102aac10` (AVC setup) and `FUN_102bf728` for
     Branch A (32p/35p/40p) and Scope/3.3K 40p/48p candidates.
  3. Compare the historical S226 stock bytes and prepare a complete rate table
     for private memory. The literal S226 list alone leaves its target uninitialized.

Offline only. No USB, no device access, no firmware writes.
"""

from __future__ import annotations

from fractions import Fraction
import json
import struct
import sys
from pathlib import Path

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (
    UC_ARM_REG_LR,
    UC_ARM_REG_PC,
    UC_ARM_REG_R0,
    UC_ARM_REG_R1,
)

from s213_queue import RAM, ROOT, WI, Context, checked, require
from s214_sensor import CLOCK, schedule

BASE = 0x10020000


def resolve_wi_path(wi_path: Path | None = None) -> Path:
    if wi_path is not None:
        return wi_path
    for candidate in (
        ROOT / "mv10/apps/out/usbw/EG1630WI.BIN",
        Path(r"C:\Users\admin\AppData\Local\Temp\s174\WI-ref.bin"),
    ):
        if candidate.exists():
            return candidate
    raise FileNotFoundError("EG1630WI.BIN not found")


def d08_pack(width: int, height: int) -> dict:
    """Model the two-byte event field only, not the AVC input dimension limit."""
    require(width > 0 and height > 0, "invalid geometry")
    w_mb = (width+15) // 16
    h_mb = (height+15) // 16
    reg = ((h_mb - 1) & 0xFF) << 8 | ((w_mb - 1) & 0xFF)
    w_eff = (reg & 0xFF) + 1
    h_eff = ((reg >> 8) & 0xFF) + 1
    return {
        "w_mb": w_mb,
        "h_mb": h_mb,
        "w_mb_eff": w_eff,
        "h_mb_eff": h_eff,
        "exact": (w_eff == w_mb and h_eff == h_mb),
        "reg_hex": hex(reg),
    }

REPORTS = ROOT / "emulator/reports"
OUT_DIR = REPORTS / "s227-evidence"
OUT_PATH = OUT_DIR / "alt_profiles.json"

AVC = 0x24070000
SAMPLES = ROOT / "mv10/apps/enctest2/reports"

# Empirical projections, not measured rates for the new modes.
#   4K30 median 25.2396 ms, maximum 25.372 ms in this sample.
#   4K25..3840x3200 medians           -> 1,309,518..1,315,130 MB/s
MB_RATE_4K30_WORST = 32400.0 / 0.025372
MB_RATE_25P_MIN = 1309518.3626700877
MB_RATE_25P_MAX = 1315129.952205957
H_TICKS = 490  # 6.805556 us/line @ 72 MHz (verified in S208/S214)

# Expanded S214/S209 snapshots. This does not establish live ownership.
POOL_2D_TOTAL = 0x25464000  # 625,360,896 B (pool 45)
POOL_2E_SLOT = 0x01800000   # 25,165,824 B (24 MiB, pool 46 in S209/S214)
REF_REGION = 0x017BB000     # 24,883,200 B (S203 ref0 limit)
REF1_GAP = 0xF4575C00 - 0xF236B000  # 35,695,616 B


def encode_thumb_movw(rd: int, imm16: int) -> bytes:
    """Encode ARMv7-M/Thumb-2 `movw r<rd>, #imm16` (4 bytes, little-endian)."""
    require(0 <= rd <= 12 and 0 <= imm16 <= 0xFFFF, "bad movw operands")
    imm4 = (imm16 >> 12) & 0xF
    i = (imm16 >> 11) & 1
    imm3 = (imm16 >> 8) & 0x7
    imm8 = imm16 & 0xFF
    hw1 = 0xF240 | (i << 10) | imm4
    hw2 = (imm3 << 12) | (rd << 8) | imm8
    return struct.pack("<HH", hw1, hw2)


def replay_encoder_input_select(
    base_image: bytes,
    width: int,
    height: int,
    *,
    offset_x: int,
    pitch: int,
    buf_h: int,
    ring_base: int = 0x8AF00000,
) -> dict:
    """Execute real WI `encoder_input_select` (0x101271c4) with patched UHD branch."""
    img = bytearray(base_image)
    off_x_addr = 0x10127218
    pitch_addr = 0x1012721C
    bufh_addr = 0x10127222

    # Verify exact stock instructions before patching
    require(
        img[off_x_addr - BASE : off_x_addr - BASE + 2] == bytes.fromhex("8021"),
        "unexpected stock 0x10127218 (movs r1, #0x80)",
    )
    require(
        img[pitch_addr - BASE : pitch_addr - BASE + 4] == bytes.fromhex("40f69070"),
        "unexpected stock 0x1012721C (movw r0, #0xf90)",
    )
    require(
        img[bufh_addr - BASE : bufh_addr - BASE + 4] == bytes.fromhex("40f68002"),
        "unexpected stock 0x10127222 (movw r2, #0x880)",
    )
    require(0 <= offset_x <= 255 and offset_x%2 == 0, "invalid NV12 offset")
    require(0 < width <= pitch and 0 < height <= buf_h
            and not (width | height | pitch | buf_h) & 1, "invalid NV12 geometry")
    img[off_x_addr - BASE : off_x_addr - BASE + 2] = struct.pack("<BB", offset_x, 0x21)
    img[pitch_addr - BASE : pitch_addr - BASE + 4] = encode_thumb_movw(0, pitch)
    img[bufh_addr - BASE : bufh_addr - BASE + 4] = encode_thumb_movw(2, buf_h)

    c = Context(bytes(img))
    desc = RAM + 0x1000
    ptr_holder = RAM + 0x1200
    size_tbl = RAM + 0x1300
    mode_arg = RAM + 0x1400

    c.word(ptr_holder, ring_base)
    c.word(desc + 4, ptr_holder)
    c.write(size_tbl, struct.pack("<HH", width, height))
    c.write(mode_arg, bytes([2]))  # UHD mode code = 2

    def hook_vsize(u, pc, size, data):
        u.reg_write(UC_ARM_REG_R0, size_tbl)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    c.u.hook_add(UC_HOOK_CODE, hook_vsize, begin=0x101E6118, end=0x101E6118)
    c.call(0x101271C4, (desc, mode_arg), limit=5000)

    raw = bytes(c.u.mem_read(desc + 0x18, 0x20))
    # Exact struct layout matching 101271c4_encoder_input_select.c:
    # +0x18: u8 fmt=2, +0x1a: u16 pitch_y, +0x1c: u16 pitch_uv, +0x1e: u16 stride,
    # +0x20: u16 buf_h, +0x22: u16 w, +0x24: u16 h, +0x26: u16 off_x, +0x28: u16 off_y,
    # +0x2c: u32 y_addr, +0x30: u32 uv_addr
    fmt = raw[0]
    pitch_y, pitch_uv, stride, out_bh, out_w, out_h, out_ox, out_oy = struct.unpack_from(
        "<8H", raw, 2
    )
    y_addr, uv_addr = struct.unpack_from("<II", raw, 0x14)
    require(
        fmt == 2
        and pitch_y == pitch_uv == stride == pitch
        and out_bh == buf_h
        and (out_w, out_h) == (width, height)
        and (out_ox, out_oy) == (offset_x, 0),
        "descriptor field mismatch",
    )

    delta_uv = uv_addr - y_addr
    y_end = offset_x + (height - 1) * pitch + width
    uv_bytes = pitch * (buf_h + 4) // 2
    slot = (delta_uv + uv_bytes + 1023) & ~1023
    uv_end = delta_uv + offset_x + (height // 2 - 1) * pitch + width
    require(y_end <= delta_uv and uv_end <= slot, "plane overflow")
    require(offset_x + width <= pitch, "row exceeds pitch")

    padded_422_2x = 2 * pitch * (buf_h + 4)
    d08 = d08_pack(width, height)
    mb = d08["w_mb"] * d08["h_mb"]
    require(y_addr == ring_base and y_addr + slot <= 1 << 32, "slot address overflow")
    return {
        "width": width,
        "height": height,
        "offset_x": offset_x,
        "pitch": pitch,
        "buf_h": buf_h,
        "y_addr": hex(y_addr),
        "uv_addr": hex(uv_addr),
        "delta_uv": delta_uv,
        "slot_bytes": slot,
        "slot_mib": round(slot / (1 << 20), 4),
        "slot_under_16_mib": slot < (1 << 24),
        "row_slack": pitch-offset_x-width,
        "exact_3_2": 2*width == 3*height,
        "pool_2d_bytes": POOL_2D_TOTAL,
        "guard_40_slot_slack": POOL_2D_TOTAL-40*slot,
        "pitch_le_4096": pitch <= 4096,
        "width_le_4096": width <= 4096,
        "d08_exact_8bit": d08["exact"],
        "d08_w_mb_eff": d08["w_mb_eff"],
        "d08_reg_hex": d08["reg_hex"],
        "macroblocks": mb,
        "max_ring_slots_in_2d": POOL_2D_TOTAL // slot,
        "pool_2e_422_slack_bytes": POOL_2E_SLOT - padded_422_2x,
        "ref0_422_slack_bytes": REF_REGION - padded_422_2x,
        "ref1_gap_422_slack_bytes": REF1_GAP - padded_422_2x,
        "est_h264_ms_25p_rate": [
            round(mb * 1000.0 / MB_RATE_25P_MAX, 2),
            round(mb * 1000.0 / MB_RATE_25P_MIN, 2),
        ],
        "est_h264_ms_4k30_worst": round(mb * 1000.0 / MB_RATE_4K30_WORST, 2),
        "avc_reg_0x480": hex(0x40000000 | pitch),
        "avc_reg_0xe00": hex(0x8000 | width),
        "avc_reg_0xe04": hex(height),
        "patch_bytes": {
            "0x10127218": struct.pack("<BB", offset_x, 0x21).hex(),
            "0x1012721C": encode_thumb_movw(0, pitch).hex(),
            "0x10127222": encode_thumb_movw(2, buf_h).hex(),
        },
    }


def analyze_open_gate_ladder(image: bytes) -> list[dict]:
    """Evaluate ranked Open Gate candidates through native WI code."""
    specs = [
        ("OG-0 Guard 3840x2560 (stock off=128)", 3840, 2560, 128, 3984, 2576, "4000x2688", "proven"),
        ("OG-1 3936x2624 STOP unresolved", 3936, 2624, 128, 4080, 2640, "4000x2688", "s210_hung_at_stop"),
        ("OG-2 3984x2656 off=0 (stock pitch)", 3984, 2656, 0, 3984, 2672, "4000x2688", "new_s226"),
        ("OG-3 4096x2176 off=0 (clean width probe on 4000x2688)", 4096, 2176, 0, 4096, 2192, "4000x2688", "probe_s226"),
        ("OG-4 4176x2176 off=128 (clean >4096 probe on 4000x2688)", 4176, 2176, 128, 4320, 2192, "4000x2688", "probe_s226"),
        ("OG-5a 4096x2704 off=0 (<16 MiB w/+16, pitch=4096, d08=0xFF)", 4096, 2704, 0, 4096, 2720, "4000x2688_or_4200", "new_s226"),
        ("OG-5b 4096x2720 off=0 (16.05 MiB w/+16, pitch=4096, d08=0xFF)", 4096, 2720, 0, 4096, 2736, "4000x2688_or_4200", "new_s226"),
        ("OG-6 4096x2736 off=0 (256:171)", 4096, 2736, 0, 4096, 2752, "4000x2688_or_4200", "new_s226"),
        ("OG-7 4176x2784 off=0 (pitch=4176, d08 overflows!)", 4176, 2784, 0, 4176, 2800, "4200x2816_uncal", "new_s226"),
        ("OG-8 4176x2784 off=128 (S214 layout, d08 overflows!)", 4176, 2784, 128, 4320, 2800, "4200x2816_uncal", "s214_failed"),
    ]
    out = []
    for label, w, h, ox, pitch, bh, t2_input, status in specs:
        res = replay_encoder_input_select(image, w, h, offset_x=ox, pitch=pitch, buf_h=bh)
        res["label"] = label
        res["t2_input"] = t2_input
        res["status"] = status
        res["fits_40ms_25p"] = res["est_h264_ms_4k30_worst"] < 40.0
        res["estimated_layout_fits_34_slots"] = (
            res["max_ring_slots_in_2d"] >= 34
            and res["pool_2e_422_slack_bytes"] >= 0
            and res["ref0_422_slack_bytes"] >= 0
            and res["ref1_gap_422_slack_bytes"] >= 0
        )
        res["input_geometry_executed"] = False
        out.append(res)
    return out


def analyze_high_fps_and_scope(image: bytes) -> list[dict]:
    """Replay WI `0x102AAC10` + TG schedule + 48 kHz PCM exactness for high-FPS modes."""
    c = Context(image)
    c.map(AVC, 0x2000)
    writes: list[tuple[int, int]] = []

    def trace(u, access, addr, size, value, data):
        writes.append((addr - AVC, value))

    c.u.hook_add(UC_HOOK_MEM_WRITE, trace, begin=AVC, end=AVC + 0x1FFF)

    words30 = [
        int(s, 16)
        for s in json.loads((SAMPLES / "20261115-021403-d0a0-0.json").read_bytes())["params_words"]
    ]
    base_cfg = struct.pack("<104I", *words30)

    candidates = [
        ("FPS-0 3840x2160 29.97p (stock)", 3840, 2160, 29, Fraction(30000, 1001), 15, 51, 3174),
        ("FPS-1 3840x2160 32.00p (candidate)", 3840, 2160, 32, Fraction(32), 16, 52, 3174),
        ("FPS-2 3840x2160 35.00p (non-integer PCM!)", 3840, 2160, 35, Fraction(35), 18, 52, 3174),
        ("FPS-3 3840x2160 36.00p", 3840, 2160, 36, Fraction(36), 18, 52, 3174),
        ("FPS-4 3840x2160 40.00p (full UHD target)", 3840, 2160, 40, Fraction(40), 20, 52, 3174),
        ("FPS-5 3840x1600 40.00p (2.40:1 Scope, L5.1!)", 3840, 1600, 40, Fraction(40), 20, 51, 3174),
        ("FPS-6a 3840x1600 48.00p (stock 3174 rows -> TG -114!)", 3840, 1600, 48, Fraction(48), 24, 52, 3174),
        ("FPS-6b 3840x1600 48.00p (cropped 2400-row readout -> TG +660!)", 3840, 1600, 48, Fraction(48), 24, 52, 2400),
        ("FPS-7 3840x1632 40.00p (2.35:1 Scope, L5.1!)", 3840, 1632, 40, Fraction(40), 20, 51, 3174),
        ("FPS-8 3328x1872 40.00p (16:9 3.3K, L5.1!)", 3328, 1872, 40, Fraction(40), 20, 51, 3174),
        ("FPS-9 3840x1920 40.00p (2.00:1 Univisium)", 3840, 1920, 40, Fraction(40), 20, 52, 3174),
        ("FPS-10 3584x2016 40.00p (16:9 3.6K)", 3584, 2016, 40, Fraction(40), 20, 52, 3174),
    ]

    results = []
    for label, w, h, code, rate, gop, level, sensor_rows in candidates:
        p = bytearray(base_cfg)
        struct.pack_into("<HHH", p, 2, w, h, code)
        struct.pack_into("<H", p, 10, gop)
        struct.pack_into("<H", p, 40, gop)
        p[0x61] = level

        writes.clear()
        c.write(RAM, bytes(p))
        c.call(0x102AAC10, (RAM,), limit=5000)
        regs = dict(writes)

        mb = (w * h) // 256
        mb_per_s = float(mb * rate)
        per_sec_limit = c.call(0x102BF728, (level,))
        c84_full = (regs[0xC88] << 16) | regs[0xC84]
        tg = schedule(rate, H_TICKS, sensor_rows)

        pcm_pairs_per_frame = Fraction(48000, 1) / rate
        pcm_exact_per_frame = pcm_pairs_per_frame.denominator == 1
        pcm_bytes_per_gop = pcm_pairs_per_frame * gop * 4
        timer_50mhz = round(50_000_000 / float(rate))

        est_ms_worst = mb * 1000.0 / MB_RATE_4K30_WORST
        est_ms_25p = mb * 1000.0 / MB_RATE_25P_MAX
        period_ms = float(1000 / rate)

        results.append(
            {
                "label": label,
                "size": [w, h],
                "rate": str(rate),
                "fps": round(float(rate), 4),
                "gop": gop,
                "level": level,
                "macroblocks": mb,
                "mb_per_s": round(mb_per_s, 1),
                "level_max_mbps": per_sec_limit,
                "within_level_mbps": mb_per_s <= per_sec_limit,
                "period_ms": round(period_ms, 3),
                "est_h264_ms_4k30_worst": round(est_ms_worst, 2),
                "est_h264_ms_25p_fast": round(est_ms_25p, 2),
                "h264_margin_ms_worst": round(period_ms - est_ms_worst, 2),
                "tg_even_lines": tg["even_total_lines"],
                "tg_margin_lines": tg["short_frame_margin_lines"],
                "assumed_window_lines": sensor_rows,
                "window_fits_before_blanking": tg["window_fits_before_blanking"],
                "tg_fits_3174": min(tg["even_total_lines"]) >= 3174,
                "pcm_pairs_per_frame": str(pcm_pairs_per_frame),
                "pcm_exact_integer_frame": pcm_exact_per_frame,
                "pcm_bytes_per_gop": (
                    int(pcm_bytes_per_gop)
                    if pcm_bytes_per_gop.denominator == 1
                    else round(float(pcm_bytes_per_gop), 2)
                ),
                "timer_50mhz_reload": timer_50mhz,
                "avc_regs": {
                    "0xe00": hex(regs[0xE00]),
                    "0xe04": hex(regs[0xE04]),
                    "0xe0c": hex(regs[0xE0C]),
                    "0xe10": hex(regs[0xE10]),
                    "0xe14": hex(regs[0xE14]),
                    "0xe34": hex(regs[0xE34]),
                    "0xc80": regs[0xC80],
                    "0xc84_full": c84_full,
                    "twice_c84_ge_mb": 2 * c84_full >= mb,
                },
                "d08_exact_8bit": d08_pack(w, h)["exact"],
                "note_height_lt_2160_level_hook": h < 2160,
            }
        )
    return results


def verify_minimal_32p_patch_table(image: bytes) -> list[dict]:
    """Byte-verify every single stock address in the minimal consistent 32.00p patch table."""
    checks = [
        ("sensor_tg_period", 0x1011FC68, struct.pack("<I", 720_000_000), struct.pack("<I", 674_325_000)),
        ("sensor_dither_rem", 0x10120838, struct.pack("<I", 720_000_000), struct.pack("<I", 674_325_000)),
        ("mov_row_uhd30_high", 0x106459D0, struct.pack("<IIIHH", 30000, 1001, 0, 1, 15), struct.pack("<IIIHH", 32000, 1000, 0, 1, 16)),
        ("mov_row_uhd30_norm", 0x106459EC, struct.pack("<IIIHH", 30000, 1001, 0, 1, 15), struct.pack("<IIIHH", 32000, 1000, 0, 1, 16)),
        ("rate_tbl_entry2", 0x11382F54 + 16, struct.pack("<II", 30000, 1001), struct.pack("<II", 32000, 1000)),
        ("rate_tbl_ptr", 0x10255BFC, struct.pack("<I", 0x11382F54), struct.pack("<I", 0xD038EA00)),
        ("frame_to_ms_case2", 0x10463A98, bytes.fromhex("47f2305205e0"), bytes.fromhex("47f6005201e0")),
        ("avc_fps_code_case2", 0x10293638, bytes.fromhex("1d20"), bytes.fromhex("2020")),
        ("avc_level_52", 0x102AA906, bytes.fromhex("4ff0330c"), bytes.fromhex("4ff0340c")),
        ("pcm_chunk_audio_svc", 0x101CF720, struct.pack("<I", 96096), struct.pack("<I", 96000)),
        ("pcm_chunk_rec_1", 0x10276414, struct.pack("<I", 96096), struct.pack("<I", 96000)),
        ("pcm_chunk_rec_2", 0x104D10A8, struct.pack("<I", 96096), struct.pack("<I", 96000)),
        ("pcm_chunk_rec_3", 0x104F5484, struct.pack("<I", 96096), struct.pack("<I", 96000)),
        ("pcm_den1000_guard", 0x104F50F8, bytes.fromhex("01d1"), bytes.fromhex("01e0")),
        ("pcm_sample_formula", 0x102776CC, bytes.fromhex("9eb1"), bytes.fromhex("00bf")),
        ("timer_50mhz_reload", 0x1048CFC0, struct.pack("<I", 1_668_333), struct.pack("<I", 1_562_500)),
        ("ae_shutter_ceiling", 0x1011F752, bytes.fromhex("40f2ae3a"), bytes.fromhex("40f2c03a")),
    ]
    rows = []
    for name, addr, expected_stock, target_32p in checks:
        off = addr - BASE
        actual = image[off : off + len(expected_stock)]
        matched = actual == expected_stock
        require(
            matched,
            f"32p stock byte mismatch at {name} ({addr:#x}): actual={actual.hex()} expected={expected_stock.hex()}",
        )
        rows.append(
            {
                "name": name,
                "address": hex(addr),
                "size": len(expected_stock),
                "stock_hex": actual.hex(),
                "patch_32p_hex": target_32p.hex(),
                "verified_in_wi": matched,
            }
        )
    return rows


def shadow_table_32(image):
    """Construct all seven entries for the redirected pointer before use in Unicorn."""
    table = image[0x11382F54-BASE:0x11382F54-BASE+56]
    require(len(table)==56 and struct.unpack_from("<II",table,16)==(30000,1001), "stock rate table")
    return bytes(table[:16])+struct.pack("<II",32000,1000)+bytes(table[24:])


def run(wi_path: Path | None = None, *, out_path=OUT_PATH) -> dict:
    path = resolve_wi_path(wi_path)
    image = bytes(checked(path, WI))
    result = {
        "wi_sha256": WI,
        "open_gate_ladder": analyze_open_gate_ladder(image),
        "high_fps_and_scope": analyze_high_fps_and_scope(image),
        "minimal_32p_patch_verification": verify_minimal_32p_patch_table(image),
        "literal_17_rows_complete": False,
        "offline_shadow_table_pairs": list(struct.iter_unpack("<II",shadow_table_32(image))),
        "scope": (
            "Offline Unicorn execution of real EG1630WI.BIN `encoder_input_select` "
            "(0x101271c4) and AVC setup (0x102aac10), plus byte verification of "
            "17 stock regions only. Historical changes alone are incomplete. "
            "Throughput numbers use archived per-block estimates; physical "
            "camera verification is still required."
        ),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2) + "\n", "utf8")
    return result


if __name__ == "__main__":
    arg = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    res = run(arg)
    print(f"Wrote {OUT_PATH}")
    print(f"Open Gate candidates: {len(res['open_gate_ladder'])}")
    print(f"High-FPS/Scope candidates: {len(res['high_fps_and_scope'])}")
    print(
        "Minimal 32p stock bytes verified:",
        sum(1 for r in res["minimal_32p_patch_verification"] if r["verified_in_wi"]),
        "/",
        len(res["minimal_32p_patch_verification"]),
    )
