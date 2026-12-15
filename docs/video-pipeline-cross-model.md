# The EXPEED 6/7 video pipeline across models: Z6 / Z8 / Z9 / Zf / Z50II, and what transfers

[Русская версия](video-pipeline-cross-model.ru.md)

Up: [README.md](../README.md)

Cross-model research, 2026-11: static analysis of the original
images Z50 C2.60, Z6 C3.80, Z8 C3.12, Z9 C5.33, Zf C3.01, Z50II C1.11. The camera was never
connected; the firmwares were never modified. Classes: [STATIC] statics, [CALC] calculation, [EXT] claims
by other projects' authors. See "Provenance" at the end for the workspace stages.

## 1. Why this matters

To know whether the "relatives" can do what the Z50 cannot (10 bit, 4:2:2, HEVC), and where the Z50
encoder-path boundary actually lies. Conclusion for open gate: none of the "big" formats transfers
to the Z50 without a large separate effort, and the open-gate limits
(see [open-gate-limits.md](open-gate-limits.md)) are set by the Z50's own pipeline.

## 2. Z6 (the same EXPEED 6): a donor of encoder knowledge

- Byte-exact matches with the Z50: the H.264 parameter constructor (`0x102aa8b2` ↔ `0x1029515e`),
  the init block (86 bytes), the profile load (`mov.w r3,#0x64` → `strb.w r3,[r4,#0x60]`), the input
  plane address computation (36 bytes). profile_idc/level_idc candidates — fields `+0x60/+0x61`.
- **Z6 internal recording stays profile 100** (8-bit 4:2:0): no ready internal 10-bit mode can be
  extracted. Z6's 10-bit path lives on HDMI (a separate pipeline; the manual: with 10-bit HDMI, 4K is
  not recorded to the card and N-Log goes to an external device).
- The Z50 file-formation chain verified node by node: `encoder_parameters 0x10276bec` →
  `encoder_buffer_layout 0x10276b42` → `encoder_setup 0x10276caa` → `encoder_service_submit
  0x10292d32` → the H.264 constructor → `mux_setup 0x10277d18` → `mux_avc1_write1/2` (they copy
  SPS/PPS as-is). Editing container bytes to make a player show "4:2:2" is pointless without a
  matching stream.

## 3. Z50: input frames and the recording queue (what is proven about the format)

- The input chain: `102939A8` (a 30×20-byte ring, base `C1D77264`) → `10293114` (size =
  `field16_A × field16_B × 3 >> 1`) → `102AA7D4` (a {size, addr1, addr2} list) → address pairs
  written to `0x24070438/0x2407043C` — hardware ports confirmed [STATIC].
- Working buffers: 3840×2160 → stride `0xBDD800` = exactly W×H×1.5; 1920×1088 → `0x2FD000` — **the
  stock pipeline is designed for 1.5 bytes/pixel (NV12 4:2:0)** [STATIC].
- The intermediate queue: `10275D68` → `102772EE` (sub-queues 2×60 records of 32 B) → `10276902`
  (width +0, height +2, strides +8/+0x10, plane addresses +4/+0xC) → `102939A8`. Both strides are
  checked ≥ width and for equality [STATIC].
- The `101271C4` descriptor aligns the first plane to 512 B and builds the second as
  `align256(first + stride × (allocated_height + 4))`; one mode uses stride `0xF90`, height `0x880`,
  offset `0x80`. **Never substitute the visible width for the stride** [STATIC].
- The DMA format: state `C18B2720` (`+0x21` = 6/2/0 by descriptor type, `+0x22` from the second byte
  0/2/5 → 0/1/2), packed into bits 8–11 of the control register, written to
  `0x20100400 + channel×0x40`, commit `0x2010002C`; plane addresses —
  `0x20102200/0x20102300 + frame×0x40 + channel×4` [STATIC, stages 7/9]. The channel number is assigned
  by the resource allocator `10119C94` (occupancy check `20102040 + channel×4`) — **a hardcoded
  channel may belong to another buffer**.
- The diagnostic branch `100B122A`: for descriptor byte +1 = 0/1/2 the size factor is 2/1/0.5 —
  consistent with the 4:4:4/4:2:2/4:2:0 family, but it proves neither the channel order nor encoder
  acceptance [STATIC].
- **Verdict: the ability of the Z50 H.264 block to encode 8-bit 4:2:2 or 10 bit is unproven in either
  direction.** Growing the buffer by a third does not replace format configuration; a working patch
  is unjustified.

## 4. Z8/Z9 (EXPEED 7): HEVC exists, but it is a different chip

- Map restored: ROM base `0x40160000` (the segment table at offsets `0x80A0…0x8158`); the code builds
  addresses with MOVZ/MOVK chains. Found: HEVC semaphore creation `0x40C32D44` (Z8), VPU register
  read/write `0x40C3EF58/0x40C3EF90`, an `ENC_SET_PARAM` reference.
- 10-bit candidates: the `open_params+0xB0` field (validator `40C41A4C` compares it to 10 and checks
  capability flags `+0x64/+0x68`) → the SPS word of register `0x124`
  (profile/level/tier/**bit depth** at shift 14). Cross-checked against the Linux Chips&Media wave5
  driver (a reference, not proof of IP identity).
- The hvc1/hvcC container stubs already exist in the Z8/Z9 EG (plus a ProRes `apch` template); the
  Z50/Z6 have none.
- **None of this transfers to the Z50**: the EXPEED 6 IRQ table has no HEVC block and the image has
  zero hvc1/hev1 strings (see [encoder-limits.md](encoder-limits.md)).

## 5. Zf / Z50II: no decryption found

Both packages: entropy 7.9998+ bits/byte on the checked region, all 65 536 16-byte blocks distinct.
This does not determine the cryptosystem and does not distinguish strong compression from a cipher.
No legacy XOR structure (a negative result ≠ proof of absence of any XOR). The
[nikon-fw-key-tool](https://github.com/WonderLantern/nikon-fw-key-tool) and
[zf-firmware-probe](https://github.com/tonyisgd/nikon-zf-firmware-probe) tools do not recover these
packages either. The Z50II remains "another camera" for feature comparison ([EXT]: the "mono
suppresses colour" source map from the Z30 — the same silicon).

## 6. NP3 and Picture Control (what a Z50-1 takes from the flexible profiles)

Flexible Color NP3 (Z8/Zf/Z6III/Z50II/Z5II) is not a 3D-LUT: a 17-point brightness spline, global
saturation, an 8-colour Blender, 3-band grading. **A Z50-1 takes only the curve from NP3** ([EXT] Z30
experience: a card import puts the parameters into the slot and drops the curve; the reliable channel
is PTP `0x90CD SetPictCtrlData`, read back with `0x90CC`). The Z50 has the same PC subsystem (the
`PICCON` strings @`0x101E943C`, `B:\NIKON\CUSTOMPC\` @`0x101E9448`) — verify before releasing
LUTLAB; also a candidate cause of the "three modes look the same" glitch.

## 7. RAW video on EXPEED 6 (Z7II) — what is realistic for the Z50

Z7II mechanics [EXT]: frames from the stock DMA ring (4 slots, PREVIEW registers), a plugin copies the
frame in ≤60 ms, compression is stock NEF-lossless; needs CFexpress. For the Z50 (UHS-I ≈70–90
MiB/s): 1080p RAW12 at 25p ≈ 78 MiB/s — **on the edge**; 4K RAW (11.8 MiB/frame) is unrealistic.
Priority: research after baking in open gate.

## Provenance

Workspace: the cross-model research, stages 2–9, 2026-11 (working notes of the series; not included
in the repository).
