# The "12-bit inside → 8-bit to card" branch: the `ctx+0x964` flag

[Русская версия](bitdepth-12bit.ru.md)

Up: [README.md](../README.md)

Statuses: statics — [STATIC], executing the native builder on Unicorn — [UNI]; **never tested on camera**.
The file stays 8-bit 4:2:0.

## 1. What was found

The Z50 (like the Z6 II — the same EXPEED 6) image-processing job builder has a live depth branch:

| Z6 II C1.70 landmark | Z50 C2.60 | Result |
|---|---|---|
| job dispatcher `0x102BB45C` | `0x1012C058` — a switch over id 0..0x1A, buffers `0xC2353xxx`, message `0x42183009` | the same machine [STATIC] |
| job builder `0x102B9EA2` | module-0x1012 builders (e.g. `0x10128E40`, job 0x16) | found [STATIC] |
| depth flag `job+7CC` | **`ctx+0x964`**; writer `0x100AC450` (write at `0x100AC594`): 1 for op codes {7, 9, B, D, 11, 13, 14, 15, 16, 17} | found [STATIC] |
| "max and mid" 255/128 ↔ 4095/2048 | built into the builders: the branch over `ctx+0x964` | live [STATIC+UNI] |
| the `+68[7:4]` = 4 field on output records | same — at **all three** Z50 output records | [STATIC+UNI] |
| IIP driver, banks `0x201009D0/9F0/BB0` | channels 0x35/36/37 → banks `0x201009C0/9E0/BA0`; current channel `0x2010002C` | addresses match [STATIC] |
| depth callback, N-Log/HLG properties (126D/126E/12A4) | **not found** — the Z50 has no depth selection layer | nobody can enable the branch from a menu |

Unicorn execution [UNI]: the native builder `0x10128E40` with flag 0 and 1. The differences — exactly
four kinds:

```
clip maximum (14 fields):  0x000000FF -> 0x00000FFF
mid 0xC18BA0DC:            0x00000080 -> 0x00000800
output records +0x68:      0x00000000 -> 0x00000040   (nibble 4 in bits 7-4, three records)
descriptor bytes:          0x18 -> 0x10               (meaning unknown)
job queue:                 0 differing words
```

The flag does not change surface strides, formats or the job queue — the card surface keeps stride
3984, the encoder input stays NV12 8 bit. The Z50 has no N-Log/N-Log-selector layer, so the branch
always takes flag 0 — but it executes on every job build, i.e. it is **reachable with a single RAM
edit**.

## 2. What it could give

If confirmed on camera: every stage after the first ISP nodes computes in 12 bits instead of 8, and
the compression to 8 bits happens once — at the last port. Look for the gain where tone changes
**after** quantization: PC contrast curves, log curves, smooth gradients (today every stage rounds to
8 bits). HDMI: no depth-selection layer, stock HDMI is 8-bit (the silicon can do 10 — a separate
track).

## 3. What is unknown

Which of the 27 jobs builds the stock 4K recording (13 builders read the flag); the meaning of the
nibble in hardware (shift, rounding or dithering) — unproven even for the Z6 II; the purpose of the
`0x18↔0x10` byte; which of the three output records feeds the card, HDMI and display; whether the
gain survives H.264.

## 4. The camera experiment plan (RAM only, rollback = power off)

The USB read route `0xC18B5000..0xC18B8000` is already verified. The decision on the steps below has
not been made yet; if and when it is, they follow [safety.md](safety.md):

1. **Read only** during a stock 4K recording: the live ctx address (slot `0xC23530B0 + id·0x1E0`),
   the message at `ctx+0x938` (expect `0x42183009`), `ctx+0x960/0x964/0x968` (expect 1/0/0), the
   words `0xC18BA064` (255), `0xC18BA0DC` (128), `0xC18BA440` (0). Record a baseline clip with a log
   curve and a gradient.
2. In the same ctx write 1 to `+0x964`, a short 5–10 s recording, power the camera off. Expect: the
   SPS unchanged, 4095/2048 in the templates and nibble 4, less banding in deep shadows.
3. If there is no effect — read which job actually ran and repeat the edit before the
   `0x42183009` message is sent, or in sibling flag-reading builders.
