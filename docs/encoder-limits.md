# The H.264 encoder `0x24070000`: limits, the size ladder, bitrate and GOP

[Русская версия](encoder-limits.ru.md)

Up: [README.md](../README.md)

Statuses: live session and ladder on camera — **[CAM]**; Unicorn benches — **[UNI]**; statics — **[STATIC]**.

## 1. Driver and hardware block

- Block `0x24070000`; the "H264EV1" task, interrupt **110** (`0x6E`), handler `0x102BED12`.
- The stock parameter constructor `0x102AA8B2` and serializer `0x102AAC10` accept **any size from
  3840×2160 to 8192×8192** on the bench: the level stays 51, 89 register writes. Size-dependent:
  `0x24070E00 = 0x8000|W`, `0x24070E04 = H`, `0x24070C80 = macroblock count`, crops
  `0x24070E38/E44` for non-multiple-of-16 widths. The limit is hardware and buffers only [UNI].
- Frames are submitted via index port `0x24070438` / data port `0x2407043C`; the input size is
  computed as `stride × height × 3/2` (NV12, stride 3984) — confirmed in machine code [STATIC].
- The M10V SDK describes a different codec ("Ribery"), whose size list ends at 4096×2304 — not
  applicable to the Z50.

## 2. The size ladder on camera (ENCTEST, 2026-11-14)

An app fed the encoder its own frame through the PRM1-block traps. Result across all clips' SPS
(DSC_0208…0216, all decoded by PyAV, 0 errors):

| SPS size | MB rows | Result |
|---|---|---|
| 3840×2160 | 135 | works |
| 3456×2304 | 144 | works |
| 3584×2304 | 144 | works |
| 3328×2480 | 155 | works |
| 3072×2688 | 168 | **works — the encoder accepts ≥2688 rows** |
| 3216×2160 (control) | 135 | clean |

![ENCTEST frame: 3216×2160 frame and the UV plane below.](../images/encoder-enctest-2688-rows.jpg)
*The real frame is the top-left 3216×2160; below it the UV plane read by the encoder as luma: the
encoder reads past the ISP frame edge, so it does not know about the frame border.*

The frames of all ENCTEST clips (both series) are collected in the gallery
[gallery-raw.md](gallery-raw.md), group 1.

**Conclusion: open-gate height is limited by the ISP pipeline (the 4000×2688 buffer), not the
encoder.** The hardware speed limit is ≈1.28–1.31 M macroblocks/s (enctest2 measurement) [CAM]:
3840×2560 24p/25p (0.92–0.96 M) passes, 30p (1.151 M) is marginal, 50p/60p (1.62/1.94 M) is not.

## 3. Bitrate and GOP: the mode table and VTEST

Bitrate and GOP come from the `0x106459CC` table row (see
[mode-table-patch.md](mode-table-patch.md)). The VTEST app edits rows in RAM live: group (4K/1080),
bitrate 8…480 Mbps in steps of 8, GOP KEEP/1/3/6/12/15/24/30/60, CARD SPEED (128 × 1 MiB, worst
megabyte), pre-record checks. Bench 16/16; **never ran on camera** (v1 refused with "MODE TABLE NOT
STOCK" — open-gate builds already carry 180/150 in the table).

Facts:

- stock 4K High 144/120 Mbps; **180/150 camera-proven** [CAM]; 200/168 → 177 real Mbps (the flashed
  z50-HighBitrate patch) [CAM];
- level 5.1 (`+0xE34 = 51`): 240 Mbps by spec — do not exceed without raising the level;
- keep GOP 12; N=1 (all-intra) triples the stream — UHS-I will not survive; the encoder does not care;
- safe bitrate = worst 1 MiB × 8 × 0.75 (VTEST CARD SPEED);
- deliver only as a flashed module (see [safety.md](safety.md): a live write to the table killed a Z5).

## 4. HEVC, 10 bit, 4:2:2 — the honest verdict

- **The Z50 has no HEVC.** The EXPEED 6 IRQ table has no HEVC block; zero `hvc1/hev1/hvcC/HEVC/H265`
  strings in the image; the muxer pool holds only `avc1/avcC`. HEVC appears in EXPEED 7 (Z8/Z9: code
  at `0x40C32D44…`, ROM base `0x40160000` verified by MOVZ/MOVK references) — a different generation,
  nothing to port [STATIC].
- **The file is always 8-bit 4:2:0**: NV12 `W×H×1.5` measured on the live camera; SPS
  `chroma_format_idc=1`, `bit_depth=0` [CAM/STATIC]. Whether the Z50 block supports H.264 High 4:2:2/High 10
  is unproven either way, but the stock pipeline is designed for 1.5 bytes/pixel (the input queue
  computes `stride*height*3/2`), and a single profile byte is not enough — buffers, DMA and SPS must
  agree [STATIC].
- A "12-bit inside" layer exists (`ctx+0x964`) — see [bitdepth-12bit.md](bitdepth-12bit.md).
- The Z6 (same EXPEED 6) records the same profile 100 internally; its 10-bit path lives only on HDMI.
  No ready internal 10-bit mode can be extracted from the Z6 [STATIC]. Z6/Z8/Z9 details —
  [video-pipeline-cross-model.md](video-pipeline-cross-model.md).

## 5. Driver: working addresses

| Item | Address |
|---|---|
| Register write (offset, value) | `0x102BF612`, read `0x102BED0A` |
| Params/context | `*(0xC180A7E8)` / `*(0xC180A7F0)`; live session: params `0xC1D83174`, context `0xC1D834D4` |
| Record start | `0x10293A8C` → `0x104D5F92(ctx)`; then `0x102AB4C0` (reference frame) |
| Frame serializer | `0x102AB3D6(ctx, port, flag)` |
| Readiness | event flag `0xC1D4477C` bit 1; IRQ 110 → ring `0xC1D44808` |

Live 4K30 session: width 3840, height 2160, fps code 29, bitrate 117 187/140 625 ×1024 bit/s
(120/144 Mbps), frame descriptor 0x58 bytes (3 buffers, stride 3984, size `0xC4F680` =
3984×2160×1.5).
