# Z50 LIVE — live editing of the ISP / IMP / encoder path over USB (2026-11-15)

[Русская версия](live-readme.ru.md)

> Archival document. Original: Z:\proshivka\mv10\apps\live\README-RU.md.

Tags (the tags of the original are given in Latin form): [CAM] — camera: the result was obtained on the live camera over USB.

Firmware: S148-USBW (based on S144). The flash is not written; everything is in RAM and disappears at power-off.

## What is already flashed and what the program uses

S144 contains the live parameter system of S84–S106: the block `P = 0xD038C000`, the magic `'PRM1'`, the flags at `P+4`.

| Flag | Parameter | Field |
|---|---|---|
| 1 | a type 8 T1 record (horizontal filter) | `P+0x100` (0x178 B), counter `P+0x14` |
| 2 | a type 8 T2 record (vertical) | `P+0x300` (0x94 B), `P+0x18` |
| 4 | the 4K size table | `P+0x400/0x404` {W,H}, `P+0x1C` |
| 8 | the resizer buffer descriptor | `P+8/0xA/0xC` stride/width/height, `P+0x20` |
| 16 | the IMP tile count | `P+0x28/0x2A`, `P+0x2C` |
| 32 | the `0x2020` block record | `P+0x420`, `P+0x30` |
| 64 | the IMP output rectangle | `P+0x34`, `P+0x38` |
| 128 | the quarter buffers | `P+0x3C`, `P+0x40` |
| — | the encoder width/height (S105, 14 places) | `P+0xBE0/0xBE4` |

Verified by the test stand on real S144 code (Unicorn): the type 8 T1/T2 selection through `0x10100EFA/0x10100F24` (the S144 →
S106 → S84 hook) with an armed page returns `P+0x100/P+0x300` both in Open Gate and in ordinary 4K; the buffer
descriptor gives 6000/4000/H.

Beyond this the program edits:
- RAM words (the ISP rows — the RAM copy `0xC18FA7B0`, row 5 `0xC18FA850`);
- literals in the RAM copy of the code through the physical alias `VA − 0x10000000 + 0xCC400000` (PIPT data cache), for example
  the resizer frame size `0x101247AC = 0xCFA440`, the stride of the encoder reference frames `0x10293954`.
Every word is first verified against the expected stock value; the old value is written to the log for rollback.

## The goal and the cascades (`profiles.py`)

3:2 3840×2560, a square pixel, the native Nikon 7/5 filter on both axes:
sensor 5600×3780 (the Open Gate window) → T1 7/5 → 4000 → T2 7/5 → up to 2700 rows → row 5: crop 3976×2652 →
3840/3976 → 3840×2560 → encoder (≈29 ms/frame, 24/25p with headroom).

- `c0` — T1/T2 = the 7/5 records with input 3780 (output 4000×2268). Data only: a check of the substitution path.
- `c1 --h 2688` — c0 + the T2 output H + the buffer descriptor 6000/4000/H + the frame size literal 6000·H + the row 5 input.
  The crop and the output stay the same (2236 → 2160). The resizer row counter = H and a normal 2160 clip are expected.
- further: row 5 (crop 2652), the 3840×2560 size table, the encoder 3840×2560 + the reference frames (ENCTEST 2 phase B),
  the encoder input buffers larger than 0xC6CC00.

The cascades run in **Open Gate** mode (the frame size menu): only there does the sensor read 3780 rows. In ordinary 4K
the stock records are in place (input 3174).

## Commands

```
python -B z50_live.py status
python -B z50_live.py show c1 --h 2688
python -B z50_live.py record c0 --seconds 3
python -B z50_live.py record c1 --h 2688 --seconds 3 --groups resizer imp prm rows sensor
python -B z50_live.py apply c1 --h 2688   /  revert   /  hits   /  snap resizer imp
python -B z50_live.py peek C18FA850 8     /  poke ADDR VALUE --yes
python -B z50_live.py setup               # ENCTEST 2 prober for --timing (the USB screen in VDLAB)
```
`record` applies the profile, records 3 s over USB, captures the registers (the row counter, the resizer output configuration,
the IMP0/IMP1 sizes/tiles/rows/rectangle, the IMP service, row 5, the PRM1 counters), stops, rolls back,
saves `reports/<время>-<профиль>.json`.

## Safety

- Never call FEE4 at an address in the heap without checking by a read that our image is there: after a reboot someone else's
  data is there, and the call crashes the camera (on 2026-11-15 this caused a reboot twice). `encprobe.resident()` performs this
  check; all prober calls happen only after it.
- A non-standard clip may crash the camera after recording (preview/viewing, a hypothesis after DSC_0224) — the battery
  and the flash are intact.

Test stands: `test_live.py` 10/10, `../enctest2/test_encprobe.py` 13/13.

## Camera 2026-11-15 [CAM] (S148, Open Gate, 4K25)

| Attempt | Result |
|---|---|
| plain (the control) | the clip is OK, after the stop the resizer is alive |
| c0 (rollback 1 s after the stop) | the clip DSC_0225 3216×2160 is clean, larger (7/5); **after the stop the resizer hung** (the block `0x20069E70…` reads as a single `0x0EC40000`, the row counter 0), the screen — garbage/frozen frame, A004, a D0A0 change over USB 0x200F; cured only by powering off |
| the cause | T1 is looked up **twice per frame during the whole recording and after the stop** (hits 39 → 89 → 201), T2 — once at the start; on the preview restart with PRM1 armed the T1 of the 4K recording got mixed with the preview |
| the fix | `record()` rolls everything back **before** `920B` (the sizes are read only at the start) |
| c0 repeat | the clip is OK, after the stop the resizer is alive |
| **c1 --h 2688** | the resizer row counter **0xA80 = 2688**, the IMP0/IMP1 input **4000×2688** (`0x0FA00A80`, the dual mode picked up the descriptor), the row 5 input 2688, descriptor hits 84; the clip DSC_0228 3216×2160, 75 frames, 0 errors; after the stop the preview is alive |

The next cascade (c2): row 5 crop 3976×2652, the 4K size table 3840×2560 (flag 4), the encoder 3840×2560
(`P+0xBE0/0xBE4`) + the reference frames (the stride `0x10293954` + a block of pool 1), the encoder frame input buffers larger than
`0xC4F680` (3984×2560×1.5 = 15.3 MB; the slots of pool `0x1D` are `0xC6CC00` each).
