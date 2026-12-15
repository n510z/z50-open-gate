# Video-LUT hooks: curves, matrix, `imp_config` and the stage order

[Русская версия](lut-hooks.ru.md)

Up: [README.md](../README.md)

The colour and tone of both live view and recording are produced by **IMP unit 0** (block
`0x20380000`). Screen and file share the same processing (preview = IMP0, record = IMP0+IMP1 from the
same parameter set) — what is on the screen is what lands in the file. Classes: [CAM] camera, [STATIC]
statics, [UNI] Unicorn, [CALC] calculation.

## 1. The two hook points

| Hook | Address | What it loads | Where |
|---|---|---|---|
| **Tone curves** | `0x100e271e(handle, S)` | 6 tables × 103 words (205 nodes × u16 + 2 zero bytes) | `0x20383900…0x203842b8` |
| **Colour block G** | `0x100e279a(handle, G)` | 3×3 matrix A + 9 other fields | matrix → `0x20380b00…b10` |

- **The curve domain is linear 15-bit** (input and output 0…32767; the node grid is denser in the
  shadows: 0,1,2…8,10…16,20… step up to 256 … 32512, 32767). Our LUT is therefore computed in 15 bits
  **before** NV12 8-bit packing — the earliest tone stage of the pipeline [CAM; the TEST:REVERSE
  capture turned live view into a negative, DSC_0242].
- Six tables = 3 channels × 2 sets; channels 0/1/2 → `0x20383900/3aa0`, `3c40/3de0`, `3f80/4120`.
  The IMP unit number is the byte `[handle+4]`; in video only unit 0 loads (`LOADS n/0`), and set 1
  never reaches the picture (SET1 = stock) [CAM].
- The loader is `0x10112a10(handle, set, channel, src)`: a 103-word copy, table base + `[handle+4]<<18`.
- **Matrix A** (RGB→Y/Cb/Cr, unit 512, 13-bit fields): register layout `b00 = m9<<16|m0`,
  `b04 = m1<<16|m2`, `b08 = m3<<16|m4`, `b0c = m5<<16|m6`, `b10 = m7<<16|m8`. The "Standard" snapshot
  `000000bd 01450ffd 0fd50dcc 026001f5 0dfd000e` → row sums 511/1/0. Format check by execution on
  Unicorn: native `0x100e279a` with the Standard matrix — 48 MMIO writes, matrix words matched the
  camera snapshot byte-for-byte [UNI].
- The matrix stands **after** the curves and carries the saturation/hue of the selected Picture
  Control (in "Monochrome" it zeroes the colours). Block B `0x20380b64…` and 9 more G fields are undecoded.

## 2. `imp_config`: the whole configuration from one parameter set P

The whole ISP configuration for the selected PC is assembled by
**`imp_config 0x100e19f2(handle, P, init, p4)`** (P — 53 pointers). Key fields:

| P field | Content | Loader | Registers |
|---|---|---|---|
| `P[0x15]` | block G (4 CSC matrices, MDSEL/alpha `+0x26`, MAXMIN `+0x9a`, OUTCLIP `+0x9e`) | `0x100e279a` (call site `0x100e1c9c`) | `0x20380b00…bbc` |
| `P[0x17]` | 6 curves | `0x100e271e` (site `0x100e1ca4`) | `0x20383900…` |
| `P[0x22]` | a **257-point** curve (candidate for PC gamma/contrast) | `0x10112b68` | `0x203842c0…` |
| `P[0x23…0x27]` | 5 gains × **129** | `0x10112bac` | `0x203844c8…` |
| `P[0x19]` | 6 curves × **65** | `0x10112bfe` | `0x20384a74…` |
| `P[0x10]/[0x11]` | tables of 162/130 | `0x10112928` | — |
| `P[0]+0x26…+0x2b` | 6 step bytes | `FUN_101111c2` | `0x203800f8/fc/100/104/108/10c` |
| — | mono switch | byte `P[0]+0x27` → **`0x203800fc`** (0↔1); `0x20380018` (0↔7) has no writer in the image | |

## 3. Stage order (video)

```
linear 15-bit input
  → curves (0x100e271e → 0x20383900…, our hook point)
  → CSC matrix (0x100e279a → 0x20380b00…)
  → monochrome stage (0x203800fc / 0x20380018)
  → PC tables (P[0x22]/P[0x19]/P[0x23..27]/P[0x10/11])
  → NV12 8-bit packing → encoder
```

Consequence: the selected Picture Control acts in **four places after** our curves — matrix, mono
stage and four PC tables. That is why Monochrome stays B/W under any curve of ours, and PC
"gamma/contrast" lives outside our table (its signature `CHANGES 1` — one for all PCs, 49 loads [CAM]).
PC records live at `0x11384c1c` (stride 0xB0), class byte `+2`: 0 colour, 1 Monochrome,
2 toned mono (8 variants).

## 4. Hardware capabilities and honest limits

- **No hardware 3D-LUT**: the SDK IIP = 6 banks of 1D × 1024 + 4 matrices 3×3 [STATIC]. The camera model
  is "3 curves + matrix": it transfers tone, shadow/highlight tint, saturation, hue rotation, channel
  mixing; it does NOT transfer hue-selective edits or brightness-dependent saturation.
- Soft 3D on the CPU is dead for video: ≈652 instructions/pixel → 4K30 ≈162 Ginst/s vs measured
  ≈224 Minst/s [UNI/CALC].
- IMP table RAM reads back as zeros over USB (write-only) — an existing curve cannot be dumped from
  outside; capture only at the hook (SAVE CAPTURE).
- ADL/AE do not pass through `0x100e271e` (1053 calls/session, only 20 with tables) — they act above
  or in other tables; hence the "impure" log (see [log-and-screen.md](log-and-screen.md)).

## 5. The NKC2 format (1272 bytes)

`'NKC1'` + 12-byte name + R, G, B tables of 206 `u16` each (205 grid values + zero) + a 3×3 matrix
(`9 × int16`, Y/Cb/Cr coordinates, clamp ±2047) + flag. Curves enter the camera as
`f(stock(x))·29271` (the stock curve maximum 29271 = file code 255, proven by dissecting DSC_0242);
the matrix as `C = K·M·K⁻¹` (BT.709). The older NKC1 (1252 bytes, no matrix) is also accepted.

## 6. The LCD gamma LUT `0x2014a000` — a free block

- Format per SDK `im_disp.h`: 32 × u16 per R/G/B channel, two surfaces A/B, three application points
  (anti-gamma, main gamma for the video layer, dcore to the panel); control register **LTBLASET**
  {IGTAEN.0, IGEN.1, IGTSL.2, GTAEN.8, GMEN.9, GMTSL.10}; the observed "33 points" = 32 nodes + the
  boundary.
- **The firmware never touches this block** (0 literals, 0 MOVW/MOVT in the image) — it is free, but
  also never configured (reads zeros). The LTBLASET address on the Z50 is unknown; it affects the
  LCD/viewfinder, not HDMI [HYP].
- Usage — the `DISP LUT TEST: RAMP` experiment in LUTLAB v28 (see
  [log-and-screen.md](log-and-screen.md) and [lutlab-app.md](lutlab-app.md)).

## 7. Hook mechanics (what LUTLAB does)

The first 10 bytes of `0x100e271e` (`70 b5 0c 00 05 46 38 d0 23 68`) are replaced by
`ldr.w pc,[pc,#4]` + the stub address inside a resident block; before writing, the stock bytes are
verified; after — `cache_clean`, ICIALLUIS, BPIALLIS. The stub counts loads, copies the stock tables
(capture), substitutes its own — and after loading the curves writes the matrix `C × firmware matrix`
via the stock loader `0x10112960`. The block address lives in free words `0xd0395ef0/ef4` (`LUT2`).
Nothing is written to flash; powering the camera off removes everything. Lessons from the "from
scratch" hook (v28): a call from a function copy must use an address computed from the block pointer;
resume only at `0x100e19ff` (Thumb); the `imp_config` epilogue reads a 24-byte frame.
