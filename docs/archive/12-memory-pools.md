# 12. Z50 memory pools: where the 2240-row limit comes from and how to remove it (2026-11-15)

[Русская версия](12-memory-pools.ru.md)

> Archival document. Original: Z:\proshivka\mv10\docs\12-MEMORY-POOLS-RU.md.

Evidence classes: [CAM] camera (live reads over USB, S148), [STATIC] static analysis of the S144 image (base `0x10020000`), [HYP] hypothesis. Tools: `../apps/live/` (Z50 LIVE), `../apps/enctest2/` (prober, reading of any memory).

## 1. Why this is needed

The goal — a true Open Gate frame above 2160 rows (3840×2560, 3840×3200 at 25p).

| Link | State | Source |
|---|---|---|
| Sensor | reads 3780 rows (99.96 % of the height) | S131…S144 [CAM] |
| ISP resizer (T1/T2) | outputs 4000×2688 (cascade C1) | LIVE c1 [CAM] |
| IMP0/IMP1 (dual mode) | accept 4000×2688 | LIVE c1 [CAM] |
| **IMP output — pool `0x1B`** | **2 × 3984×2240×2 bytes: the 2240-row limit** | §3 [CAM] |
| Encoder input frames | 6 × `0xC6CC00` (3984×2180×1.5) | §3 [CAM] |
| H.264 encoder | ~1.31 million macroblocks/s, 3840×3200 at 25p without losses | ENCTEST 2 [CAM] |

The bottleneck is the IMP output. Below — how the firmware distributes memory and what needs to be changed.

## 2. How the memory distribution is organized [STATIC]

1. **Pool records in flash — 24 bytes:** `{byte, slot, count, base, attributes, descriptor size}`.
   Attribute `0x700` — fixed blocks, `0x701` — with an explicit block count in the "count" field.
2. **Per-mode sets.** The table `0x1136A518…0x1136AA58` — several layouts in a row (each starts with the
   four common pools `0xECCA7000`, `0xED733000`, `0xE5600000`, `0xE9D31000`). The records of the pools that
   depend on the frame size are stored separately: for 4K recording **pool `0x1B` is `0x1136A0E8`** (`0x68`, `0x220B000`, slot `0x1105800`, base `0xF236AC00`), **pool `0x1D` is `0x1136A100`** (`0x68`, `0x3E1FC00`, slot `0xC6CC00` × 5, base `0xEDE3B000`);
   variants for other modes — `0x11369CA4`, `0x11369E18`, `0x11369F8C`. Pointers to them — `0x1136A184…`.
3. **Pools are created on the fly when the mode changes.** Example (`0x10126A02…0x10126A36`): slot and count are taken from the record;
   if the flag `[ctx+0x4F9] == 1`, the slot is forced to `0xC6CC00`; **the base — from the RAM array `0xC261EDBC[index]`**;
   size = slot × count; creation — `0x100E4FB8`. Readers of the table: `0x101217BE`, `0x10121E64`, `0x1012236C`
   (literal `0x1136A118`), `0x10126500` (`0x1136A0E8`), `0x10126A02` (`0x1136A100`).
4. **Blocks are issued by the T-Kernel kernel** (MPF fixed-size pool; `0x100E50D0` → `0x101907B2`). The "base/slot" fields in the
   working table `0xC1F1DBE4` (a `0x68`-byte record per number) are a copy of the creation parameters: editing them in RAM
   does not propagate to an already created pool.
5. **Overlaps.** Photo and video pools occupy the same memory (for example, the photo pool `0xEF56A800` of 3 × 41 MB
   overlaps the video pools `0x1D…0x33`). The firmware assumes that the modes do not run simultaneously.

## 3. Live map of Open Gate 4K recording [CAM]

Captured 2026-11-15 during recording (the working table `0xC1F1DBE4`, IMP registers, the encoder context).

| Pool | Base | Size | What is inside |
|---|---|---|---|
| `0x2D` (frame area) | `0x8AF00000` | 60 × `0xC6CC00` (782 MB) | encoder input frames, see §8 (the earlier row "static `0x15`, `0x93BC6800`" was an error: it is the `0x2D` record of mode 1) |
| `0x1D` | `0xEDE3B000` | 5 × `0xC6CC00` | frames of the same size (purpose not established) |
| `0x1C` | `0xF1C5AC00` | 4 × `0x1C4000` | — |
| **`0x1B`** | **`0xF236AC00`** | **2 × `0x1105800`** | **IMP output: Y 3984×2240, followed by C (YUV 4:2:2); IMP registers `+0x3DC/+0x3E0`** |
| `0x30` | `0xF4575C00` | 4 MB | **occupied** (the samples change during recording) |
| `0x33` | `0xF4975C00` | 36 MB | encoder: `cfg+0x08` 12.4 MB (**untouched**, pattern `0x55`), 2 reference frames of 12.4 MB each (`0xF5553400`), working 32 KB (`0xF6D0E400`) |
| `0x2F` | `0xD78E2800` | 4 × 48 MB | H.264 stream |
| `0x11` | `0x82800000` | 4 × `0x11A8000` | resizer frames (12-bit Bayer, 6000 × up to 3016 rows) |

The geometry table of the IMP output and of the final cascade — `0x1136941C` (rows of 5 W×H pairs): `+0x78` the `0x1B` buffer
3980×2240, `+0x8C` offset 10/14, `+0xA0` crop 3976×2236, `+0xC8` the encoder input frame 3984×2176,
`+0xDC` 3980×1120. It is read through the literals `0x10123098`, `0x10125408`, `0x101264E4` (base) and
`0x10125404`, `0x101264E0` (`0x1136955C`) — they can be redirected to a copy in RAM.

Free memory according to measurements [CAM]: in the gaps between the pools there are no contiguous 42 MB (at most 21 MiB
near `0xE7600000`); the image area `0x8AF00000…0xBAE37C00` is written over entirely (from its contents one cannot tell whether it is occupied).
By static analysis [HYP], the video layout occupies `0x8AF00000…0xA3B10000` of it; `0xA3B10000…0xBAE37C00` (~371 MB) is a
donor candidate, **not verified**.

## 4. How much memory is needed

The IMP output slot = 3984 × (IMP rows) × 2; the encoder input = 3984 × (height + 20) × 1.5 (like `0xC6CC00`).

| Frame | IMP rows | `0x1B` slot | ×2 | Encoder input | ×6 (rings) | Reference frames ×2 |
|---|---|---|---|---|---|---|
| 3840×2160 (now) | 2240 | 17.8 MB | 35.7 MB | 13.0 MB | 78 MB | 24.9 MB |
| 3840×2560 | 2656 | 21.2 MB | 42.3 MB | 15.4 MB | 92 MB | 29.5 MB |
| 3840×2880 | 2988 | 23.8 MB | 47.6 MB | 17.3 MB | 104 MB | 33.2 MB |
| 3840×3200 | 3320 | 26.5 MB | 52.9 MB | 19.2 MB | 115 MB | 36.9 MB |

The pool `0x15` (234 MB) holds 6 frames of any of these sizes — it is enough to change the slot and the count in the record.

## 5. Plan: a firmware build with a different layout (S149)

Live interception of the block issuance by the kernel is not done (stopped). Instead — editing the **data in flash**, as
in all previous S-builds:

1. **Record `0x1136A0E8` (pool `0x1B`):** slot and bytes for the desired height, **the base — into a free area**
   (candidate `0xA3B10000+`, after the check of §6). Pool `0x30` and the encoder pool `0x33` stay in their places.
2. **Record of the input-frame pool** (static `0x15` and, if needed, `0x1136A100`/`0x1D`): slot for the new height,
   the count such that the pool boundary is not exceeded.
3. **Geometry table `0x1136941C`:** `+0x78` the buffer height, `+0xA0` the crop, `+0xC8` the input frame, `+0xDC`
   the half — in the firmware or by a live literal substitution.
4. The rest — the already working LIVE live cascades: T1/T2 7/5, the resizer descriptor, row 5, the 4K size table,
   the encoder size and the reference frames (ENCTEST 2 phase B).

Mandatory build checks: photos (full frame, burst), preview, 1080p, viewing of clips on the camera;
first an "empty" build where only the `0x1B` base changes at the same size (a check of the mechanism).

## 6. Open questions (next steps)

1. Who fills the base array `0xC261EDBC[]` and from where (`0x101217BE…` is the reader of `0x1136A118`): from the records, or
   does it compute them in sequence? If in sequence — changing the `0x1B` slot will shift `0x30`.
2. Is `0xA3B10000…0xBAE37C00` used in video mode: live sampling in preview and recording
   (`apps/live/scout_mem.py` with the new areas).
3. The purpose of the `cfg+0x08` buffer (12.4 MB in the encoder pool, untouched in 4K recording): possibly the 1080p B-frames.
4. The purpose of pool `0x1D` (5 frames of the encoder input size).

## 7. Checks of 2026-11-15 (continued)

**The pool bases are taken from the records [STATIC].** `0x1012177A` for each of the 0x51 numbers takes a pointer from the common table
`0x11369B48`, then from the mode table (`0x11369CBC` / `0x11369E30` / `0x11369FA4` / `0x1136A118` by the mode byte
0…3) and writes `record+0x10` (the base) into `0xC261EDBC[index]`. Record = `{descriptor, byte, slot, count, base, attributes}`.
Nothing is computed in sequence: moving one pool does not shift the neighbors. There is an area-overlap check
(`0x1012180C`). The layout of mode 3 (4K video): `apps/live/reports/mode3-pools.json` (the decoder, the `zmodepools` logic,
is described in this section).

**In 4K video mode the image area is occupied entirely [STATIC]:** pool `0x2D` `0x8AF00000…0xB987D000` — 30 slots of
`0x18D9800` (26 MB, attribute `0x701`) each, then `0x2E` and `0x26`; there are no free gaps (the 371 MB assumption of §3 is
withdrawn). The encoder input frames go with a step of `0xC6CC00` = half of the `0x2D` slot.

**Live sampling [CAM]** (`apps/live/scout_img.py`, one word per MiB, Open Gate 4K25):

| Stage | What changed |
|---|---|
| preview, 1 s | 0 of 783 MiB |
| the first ~2.6 s of recording | slots 2…14 of pool `0x2D` |
| the next ~2.6 s of recording | **all 30 slots** (~780 MB) + 4 MiB in `0x2E`/`0x26` |

Conclusion: during recording pool `0x2D` works as a large ring queue (frames or data in flight) and fills up in
a few seconds. There is no "free photo memory" that can simply be taken away. A possible path — reduce the number of `0x2D` slots
(for example, 30 → 27, −78 MB) and give the space to the IMP buffer: this will shorten the queue; whether this is acceptable
(dropped frames, a recording error on a slow card) needs to be found out — who allocates from `0x2D` during recording and how many
slots are occupied at once (the kernel's MPF free-block counter).

## 8. Who occupies pool `0x2D` during recording (2026-11-15)

**Three accounting layers [STATIC].** (1) The Nikon managers `0x101ABAB8` (simple) and `0x101ABDD8` (variable size; the object
`0xC1D8A96C + idx·32128`, free chunks by classes at `+0x3C + n·32`, occupied at `+0x7D5C`, the list = `{first, last,
count}`). (2) The wrapper `0x100E4DCC`/`0x100E50D0` (issue) and `0x100E4E16` (return) on top of them. (3) The **area manager**
`0x1019083E` (create) / `0x1019091E` (delete): the table `0xC1F20934 + number·56` — `[0]` the pool descriptor, `[4…0x28]`
up to 10 areas, `[0x2C]` the count, `[0x30]`/`[0x34]` the free remainder; an area = `{handle 0x01PPiiii, base, size, slot,
count, references}`. An area does not allocate blocks — frames are addressed as `base + k·slot`.

**Recording takes the whole pool as one area [STATIC]+[CAM].** `0x101272AA(descriptor, count)` creates an area in pool `0x2D`
(or `0x50`, if `[0xC18DB65C+0xC] ≠ 0`): base `0xC261EDBC[index]`, slot `0xC6CC00` for mode byte 2, otherwise
`0x339800`; the handle — in `0xC261EF24+0x44`; deletion — `0x10127322`. Calls: **`0x100AE434` — count `0x3C` (60),
the literal `movs r1,#0x3c` at address `0x100AE42E`**; `0x100B3742` — count `0x12` (18).
Live measurement (`apps/live/scout_region.py`, `scout_pool2d_raw.py`, Open Gate 4K25):

| Stage | Manager of `0x2D` (layer 1) | Area (layer 3) |
|---|---|---|
| preview | 30 units free, 0 occupied | none |
| recording | unchanged | `0x012D0000`: base `0x8AF00000`, size `0x2E97D000`, slot `0xC6CC00`, **count 60** |
| after the stop | unchanged | deleted |

Bottom line: in 4K recording the whole pool `0x2D` (782 MB) is a ring of **60 encoder input frames** of 13 MB each (2.4 s at 25p).
The six calls of `0x100E4DCC` with number `0x2D` (150/50/30 MB, subpools `0x4C…0x50`) do not fire in this mode.

**Consequence for S149.** There is memory for a larger frame — the ring length provides it (one code byte):

| Frame | Encoder input | Frames in 782 MB with headroom for IMP and the reference frames (+11 / +29 MB) |
|---|---|---|
| 3840×2560 | 15.4 MB | up to 50 |
| 3840×3200 | 19.2 MB | up to 39 |

Not established: how many ring frames are actually "in flight" (the encoder lagging behind the capture) and whether the number 60
is hardcoded somewhere else (the ring indexing). The check — first a live test with a smaller count at stock 4K.

## 9. Live test: a ring of 40 frames instead of 60 (2026-11-15) [CAM]

The frame count is used only through the area descriptor: frame address = `base + (index mod count)·slot`
(`0x10190AD8`), the queue prefill goes up to `count` (`0x100ABC3E`). There is no other literal 60 in the chain
(`subs r0,#0x3c` in `0x100ADECA` — mutex addresses).

The test `apps/live/ring_test.py 40 8`: the word `0x100AE42C` (`0x213CB929` → `0x2128B929`) is edited in the RAM copy of the code through
the physical alias `0xCC4AE42C`, the line is evicted from the data cache, and after the stop the word is restored.

| What | Result |
|---|---|
| the area in recording | `0x012D0000`, base `0x8AF00000`, size `0x1F0FE000` (521 MB), slot `0xC6CC00`, **count 40** |
| free in pool `0x2D` | `0xAA0FE000…0xB987D000` — **260 MB** |
| start / stop | `0x2001` / `0x2001`, the camera did not hang |
| file `DSC_0239.MOV` | 3216×2160, 25p, 207 frames, 0 decoding errors |
| repeated frames | none: the difference of neighboring frames (noise) 1.50…2.93, like the control `DSC_0237` with the ring of 60 (1.48…2.41) |

`analyze_movie_frames.py` on both files returns "not_live_video" — the scene is static, the tool is not applicable here;
the comparison was done by the full-resolution noise. Not checked: a long take, motion, a slow card, recording at
the encoder limit. Files: [`emulator/reports/ring40-camera/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/reports/ring40-camera).

## 10. S149-MEM: a new memory layout (2026-11-15)

**Build** `apps/fwpatch/build_s149.py` → `apps/out/s149/EG1630WJ.BIN` (sha `a2df7e42…`, based on S148, **was not flashed**):

| Edit | Was | Became |
|---|---|---|
| the entry `0x101272AA` (10 bytes, `ldr.w pc,[pc,#4]` → trampoline `0x11E186E4`) | frame count 60 | for the 4K slot and count 60 — the word `RING` (`0x11E186E0`, 40); the other calls unchanged |
| pool `0x2D` record `0x1136A94C` | 30 units, `0x2E97D000` | 24 units, `0x25464000` |
| pool `0x1B` record `0x1136A0E8` | base `0xF236AC00`, slot `0x1105800` (2240 rows) | base `0xB0364000`, slot `0x146D000` (2688 rows), 2 slots |

The picture geometry is not changed. Free after `0x1B`: `0xB2C3E000…0xB987D000` (108 MB). The behavior check —
`apps/test_s149.py` (Unicorn, 7/7): the real function entry in S148 and S149, comparison of all registers and the stack.

**The same layout live, without flashing [CAM]** (`apps/live/live_layout.py`, before the camera was powered off). The pool tables reside in
flash (only the first 7 MB of code are copied into RAM, alias `0xCC400000`), but the code in RAM reads them. The literals
`0x1136A118` (`0x1012190C`, `0x10121F08`, `0x10122750`) are redirected to a copy of the mode 3 table in RAM
(`0xD038CD00`), the literal `0x1136A0E8` (`0x101268FC`) — to a copy of the `0x1B` record; the ring — by the word `0x100AE42C`.
The pools are recreated when the video size changes (`D0A0` 1 → 7 → 1):

| Stage | Pool `0x1B` | Pool `0x2D` |
|---|---|---|
| before | `0xF236AC00`, slot `0x1105800` | `0x2E97D000` |
| after | **`0xB0364000`, `0x28DA000`, slot `0x146D000`** | **`0x25464000`** |
| recording | area `0x011B0000` at the new base, 2 slots | area 40 × `0xC6CC00` |

Start/stop `0x2001`, `DSC_0240.MOV` 3216×2160 25p, 150 frames, 0 decoding errors, no repeats
([`emulator/reports/s149-live/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/reports/s149-live)). Conclusion: the IMP buffer can be moved and enlarged, and the `0x8…0xB…` memory is suitable for
the IMP output. Reflashing to raise the height is not needed yet — the next step is done live on top of this layout.

## 11. Cascade C2: a frame height above 2240 rows (2026-11-15)

The script [`mv10/apps/live/c2.py`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/apps/live/c2.py), runs on top of the live layout of §10 (`live_layout.py`), Open Gate mode.

### Step a — the IMP outputs 2656 rows [CAM]

- c1 (T1/T2 7/5, resizer 4000×2688) + ISP row 5: crop and output at height 2652.
- The post-ISP geometry table (flash `0x113691E0..0x11369700`, the 4K rows from `0x1136941C`) is copied into RAM
  `0xD038E200`; the code literals `0x10123098 / 0x10125408 / 0x101264E4` are redirected to the copy (logged, rolled back at the stop).
  In the copy: the IMP buffer (3980, 2240) → (3980, 2656), the crop (3976, 2236) → (3976, 2652), the half (3980, 1120) → (3980, 1328).
- Camera: the IMP rectangle y 14, height 2656; the output `0xB0364000`; both IMPs; `DSC_0241.MOV` 3216×2160, 75 frames,
  clean; the preview after the stop is alive.

### Step b — an encoder frame of 3840×2560 [EMU, not verified on camera]

What was established statically (S144):

| What | Where | Stock | For 2560 rows |
|---|---|---|---|
| Central size table, index 2 | `0x101E6118` → `0x1136B1B4`, `0x101E6124` → `0x1136B1C0`; PRM1 hook, flag 4 | 3840×2160 | `P+0x400`, `P+0x404` = 3840×2560 |
| Encoder input frame descriptor | `0x101271C4` (called on every frame): stride `movw r0,#0xf90`, plane height `movw r2,#0x880`; Y = the slot address, C = Y + stride·(plane+4), aligned to 256 | 3984 / 2176 | code word `0x10127224`: `0x84220280` → `0x84222210` (plane 2576) |
| Frame ring slot | literal `0x10127690` (read at `0x1012731E`) | `0xC6CC00` = 3984·2180·1.5 | `0xEB4400` = 3984·2580·1.5; 40 × slot = `0x24C2A000` ≤ pool `0x2D` `0x25464000` |
| The pair (3984, 2176) in the geometry table | `+0xC8`, columns 2 and 3; the second size pair in the IMP descriptor (`+0x44/+0x46`) | 2176 | 2576 |
| Encoder size | PRM1 `P+0xBE0/0xBE4` (S105) | 3216×2160 in Open Gate | 3840×2560 |
| Encoder reference frames | the stride — literal `0x10293954`; frame 0 at `0xF5553400` grows in place (area `0x17BB000`) | `0xBDD800` | frame 1 in the free memory after pool `0x1B` (`0xB2C3E000`), stride `0xBD6EAC00` |

The second descriptor `0x10127B68` (pool `0x2E`, slot `0xFD2000` = 3840·2880·1.5) takes the size from the same table, and it fits
into the slot.

The code word is an instruction, not a literal. It is written through the alias, and the line is evicted from the data cache by reads
(as in §9); the function is not executed before the recording starts, so it is not in the instruction cache. The descriptor is built on every
frame, so the code word and the slot literal are held until the recording stops (`c2-hold.json`, `c2.py restore`), the rest
is rolled back to `920B`.

Steps: `c2.py b1` — only the scaler output 3840×2560 (the encoder remains 3216×2160: the upper-left piece of the frame with a square pixel
is expected); `c2.py b` — plus the encoder and the reference frames. The test stand `test_c2b.py` 4/4 (real S144 code in
Unicorn: the descriptor, the size accessors, the arguments of the ring region).

### Step b on camera (2026-11-15) [CAM]

| Attempt | Result |
|---|---|
| `c2.py b1` | `DSC_0258.MOV` 3216×2160, 75 frames, 0 errors. Ring region 40 × `0xEB4400`; for the encoder input frames C − Y = `0x9CD800` — the instruction edit through the alias took hold. The colors are correct: the encoder takes the C address from the descriptor. |
| `c2.py b`, reference frame 1 at `0xB2C3E000` (the image area, right after pool `0x1B`) | Failure: the encoder did not produce a single frame, the recording stopped by itself after about a second, the file `DSC_0259.MOV` is empty (no track, `mdat` 8 bytes). The preview restarted with PRM1 still armed → the resizer hung, pink bands, a reboot is needed. |
| `c2.py b --ref1 0xF236B000` (the freed space of the stock pool `0x1B`, next to the encoder pools) | **Works**: `DSC_0260.MOV` 3840×2560, 25p, 75 frames, 0 decoding errors, no repeats, the whole frame, the preview after the stop is alive. |

Conclusion: the encoder reference frames must not be placed in the image area `0x8AF00000..0xB987D000`; the heap (`0xC3A9…`, ENCTEST 2)
and the `0xF2…` area are suitable. The cause is not established.

After power-off the service page `0xD038E000` reads as noise (~7 bits per word on average against `0x55555555`),
so the "page is free" check is now done by the average (threshold 10).

Not done: 24p, the container header (the mode rows `0x106459CC`), viewing on the camera, a long recording, the menu line, baking into
the firmware. In the frames a thin horizontal line near the lower edge is visible (~row 2380) — not analyzed.

## 12. 24p, the 3968 failure, and the analysis of "pyramid and width" (2026-11-15, without the camera)

Classes: [CAM] — the camera or a file from the camera, [STATIC] — code/Unicorn, [HYP] — a hypothesis.

### 12.1 What was added on camera [CAM]

| Attempt | Result |
|---|---|
| `c2.py b --ref1 0xF236B000 --d0a0 2`, 10 s | `DSC_0261.MOV` 3840×2560, 24p, 0 decoding errors. A band in rows 2364–2375. |
| `c2.py b --w 3968 --h 2656 --ch 2660 --ring 39 --ref1 0xF236B000` | The camera rebooted during the recording, there is no file. |
| `c2.py b1 --w 3968 --h 2656 --ch 2660 --ring 39` (three times, once with `--class`) | Distortions during recording, a hang or a reboot. |

All the 3968 attempts changed four quantities at once: the width 3968, the height 2656, the IMP crop 2660 and the ring 39 × `0xF40400`.
The width alone was never checked on camera separately. The conclusion "the limit is the width" is therefore not proven.

### 12.2 The band in rows 2364–2375 is not the pyramid

Measured on `DSC_0261.MOV` (the scripts `apps/live/analysis/seam*.py`) [CAM]:
- Two groups of 4 rows: 2364–2367 and 2372–2375. Between them 4 clean rows.
- The brightness in neighboring rows changes with an alternating sign (±10…±18 at the edges of the frame).
- The error is mostly in Cb: +27 at the left edge, 0 in the center, −52 at the right. Cr is almost untouched.
- The error stays in place in all frames, including the first one.
- The same pair of rows is present in `DSC_0161.MOV` (S131, the flashed Open Gate 3216×2160): rows 1984–1986 and 1990–1993.
  So the band appeared not from today's live edits, but together with the window on the full matrix.

Recalculation into matrix rows: the step between the groups, 8 file rows = 8 × 2652/2560 × 7/5 ≈ 11.6 matrix rows;
in S131 ≈ 7 × 2236/2160 × 5/3 ≈ 12. The position — near matrix rows 3444 and 3456 (accuracy ±20).

Conclusion [HYP, strong]: these are two rows of autofocus phase pixels (a step of 12 matrix rows; the same step produced the known
ripple of 7.14 rows). The sign — the error changes sign from left to right and is zero in the center: this is how
half-covered pixels behave. The firmware does not correct these two rows. Weak twins exist at the top of the frame
(chroma rows 82–86). Apparently the correction covers only the stock 16:9 window [HYP]. Where it is set was not found.

`DSC_0258.MOV` (attempt b1) does not show this area: the encoder took the upper-left corner 3216×2160, rows up to 2160.

### 12.3 The pyramid: the width is fine, the height is not

- The quarter and eighth tables (`0x113690E8` 1000×567, `0x11369160` 500×284) in S144/S148 equal the stock ones [STATIC].
- The pyramid width follows the T2 output (4000/4, 4000/8). The encoder frame width does not affect it.
  The pyramid cannot be the cause of the 3968 failure [STATIC].
- The height is declared for 2268 T2 rows (567 × 4). Currently T2 outputs 2688.
- Measured over 40 frames of `DSC_0261.MOV` (`noise.py`) [CAM]: the temporal luma noise is 2.3–2.6 in rows 1840–2160,
  then 2.9 and 3.3–3.4 from row ~2200 to the end of the frame. The scene there is the same (a countertop).
  The boundary coincides with the end of the pyramid: 2268 × 2560/2652 ≈ 2190.
- Conclusion [HYP, strong]: in the lower ~14 % of the frame the pyramid-based noise reduction does not work, or works on foreign data.
  A quarter of 672 rows and an eighth of 336 rows are needed.
- Risk [HYP]: the ch2 channel slot is `0x353A00` bytes. By a rough estimate (the quarter stride 4512, the eighth 2256) it holds
  about 618 quarter rows, not 672. The slot layout must be captured from the camera before the tables are edited.

### 12.4 Width 3968: what was verified against the code

The final scaler, the native coefficient function `0x10127C8E` in Unicorn on the S148 image (`scaler_cases.py`) [STATIC].
The source origin (12, 16) = the ISP row 5 offsets (6, 8) × 2.

| Source → destination | Origin x / y | Last source row | Assessment |
|---|---|---|---|
| 3976×2236 → 3840×2160 (stock) | 12.02 / 16.02 | 2253.05 of 2268 | works |
| 3976×2652 → 3840×2560 | 10.99 / 16.02 | 2668.01 of 2688 | works on camera |
| 3976×2660 → 3968×2656 (all the failures) | 12.00 / 15.00 | 2677.00 of 2688 | the coefficients are fine |
| 3976×2652 → 3968×2560 (width only) | **negative x, overflow** | — | this must not be tried |

Conclusion: the scaler setup for 3968×2656 is correct. The "origin overflow" hypothesis for the failed attempt is refuted.
But changing only the width or only the height is not possible: with a common step (aspect preservation) the origin goes
negative. The width and the height must be changed together, preserving the aspect ratio of the source.

The only structural violation found [STATIC]:
- `0x10127218`: `movs r1,#0x80; strh r1,[r4,#0x26]` — the encoder frame sits in the buffer row at offset x = 128.
- The row stride is 3984 (`0x1012721C`). Stock: 128 + 3840 = 3968 ≤ 3984.
- At width 3968: 128 + 3968 = 4096 > 3984. Each row spills 112 bytes into the beginning of the next one.
- With this offset the largest width is 3856.
- The camera confirms the offset itself: the Y addresses of the input frames end in `…80` (the report `c2b1-…-3968x2656.json`).

Whether this is the cause of the failure is not proven [HYP]: by the calculation the spilling falls into the left margin of the next row and
should not corrupt the picture. Candidate edit: `movs r1,#0` in `0x10127218` (2 bytes, the same function as the plane height word).
Then widths up to 3984 fit into the 3984 stride.

### 12.5 Attempts that will separate the causes (one quantity at a time)

| No. | Command | What changes against the working 3840×2560 | What it will show |
|---|---|---|---|
| 1 | `c2.py b --w 3856 --ref1 0xF236B000` | width only: 3856 = the limit at x = 128 (128 + 3856 = 3984) | whether a width above 3840 works at all |
| 2 | `c2.py b1 --ch 2660` | the IMP crop 2660 only | whether the crop is to blame |
| 3 | `c2.py b1 --ring 39` with the plan for height 2656 | the ring 39 and the slot `0xF40400` only | whether the ring is to blame |
| 4 | 3968×2656 with x = 0 | width beyond the 3856 limit | whether the offset-128 hypothesis is correct |

Attempt 1 was checked dry (`--dry`) and in Unicorn [STATIC]: the height, crop, ring and slot remain workable
(2560, 2652, 40 × `0xEB4400`); the common step is 1.03595, the origin x 2.71 (not negative), y 16.02.
Expected side effect: about 9 columns on the left and on the right are taken from the buffer margins beyond the crop (narrow dirty edges).
Attempts 3 and 4 require reworking `c2.py` (currently the ring and the plan are tied to `--h`, and there is no x edit).

### 12.6 Attempt 1 on camera: width 3856 (2026-11-15) [CAM]

`c2.py b --w 3856 --ref1 0xF236B000 --d0a0 2 --seconds 3`, preceded by `c2.py restore` and `live_layout.py` (the layout installed,
a normal 4K recording went through). Height 2560, crop 2652, ring 40 × `0xEB4400` — as in the working 3840×2560 attempt.

Result: failure. The camera disappeared from USB in the first 0.5 s of recording (the WPD error `0x800703E3` on the first register snapshot),
the rollback of the edits did not go through, the report was not written.

Conclusions:
- A width above 3840 breaks the recording by itself, even by 16 pixels.
- The offset x = 128 is not the cause: 128 + 3856 = 3984 fits into the row stride.
- The crop 2660, the height 2656 and the ring 39 in the 3968 failures were not involved (or were not the only cause).
- The main suspect is now [HYP]: comparisons of the width with 3840 (`cmp #0xf00`, about 20 places in the code). At a width
  above 3840 the code takes a different branch. The `--class` key patched only three places in the stop path.
  Attempts 2–4 of §12.5 lose their meaning until these comparisons are analyzed.

### 12.7 Comparisons with 3840 in the code: not the cause (2026-11-15) [STATIC]

The S148 image, the code area `0x10020000..0x10560000`, the script `apps/live/analysis/cmpscan.py`: 85 instructions with the constant
`0xF00`, 21 of them `cmp`. Breakdown:

| Group | Addresses | What is compared | Conclusion |
|---|---|---|---|
| Nominal clip size: `== 3840` and `== 2160`, otherwise 1920/1280 | `0x10296AF8`, `0x1029D91C`, `0x10342B0A`, `0x1027B8FE`, `0x104F233A` | recording service fields (+0xA0/+0xA2, +0x2A/+0x2C, +0xB2/+0xB4) | not the encoded size: the working 3840×**2560** attempt would pass these checks only at a height of 2160 |
| Our 3216 insertions (`cmp #0xc90`) | `0x104F2528`, `0x104F29AA` | the frame size menu | not the recording path |
| The stop frame, pool `0x2E` | `0x100B2E42`, `0x100B2F5C` | the width of the frame class | fires at the stop, while the failure occurs in the first 0.5 s |
| The range `0x300..0xF00` with a step of `0xC0` | `0x101B765E`, `0x101BEDB6`, `0x102468B8`, `0x101DDF38`, `0x101DE6DC` | not a frame size (looks like the lens scale) | not video |
| HDMI and the interface | `0x1036DBBA`, `0x1031EC04`, `0x10320F50`, `0x103213FE`, `0x101E86AE`, `0x101E8B6A`, `0x104F20DE`, `0x1052CE3E` | output sizes | not the recording path |

Conclusion: there is no software comparison "width ≤ 3840" on the recording path. The hypothesis from §12.6 is refuted.

What is known about the hardware from the working 3840×2560 recording (the report `20261115-174213-…-3840x2560.json`) [CAM]:
- IMP0 and IMP1 do not scale: input 4000×2688, 6 tiles 736/736/720, output 3980×2656 with the offset (10, 14).
- So the compression 3976 → 3840 is done by a separate final scaler after the IMP. Its registers were never read during recording.

The remaining explanations [HYP]: a width limit of the output row of the final scaler (3840), or the builder of its command list.
No further progress statically: the list is built through run-time pointers.

The next risk-free step: a working 3840×2560 recording with reads of the scaler register image `0xC18B6600` (0x100 bytes) and of
the command list of unit `0x2020` at `0xC920B200` (0x300 bytes). `c2.py` has been extended: these reads go into the `during` of every report.
The list address was taken from the S88 dump and has not been verified in the current layout.

### 12.8 Reads during a working 3840×2560 recording (2026-11-15, evening) [CAM]

Three recordings `c2.py b --ref1 0xF236B000 --d0a0 2`, all went through (start and stop `0x2001`, the encoded size 3840×2560).
Reports `reports/20261115-225812…`, `…225858…`, `…225947…`.

| What was read | What was found there |
|---|---|
| `0xC18B6630` (the scaler register image) | The picture task of a 320×240 clip: origin (0.5; −59.5), step 2.0. This is not the recording path. |
| `0xC920B200`, 0x300 bytes (the command list of unit `0x2020`) | The pyramid chain: 1000×567 (row stride 4512) → 500×284 → 250×142 → 125×71 → 63×36 → 32×18 → 16×9. There is no final scaler here. |
| IMP0 and IMP1 in full, `0x20380000` and `0x203C0000`, 0x800 bytes each | Input 4000×2688, 6 tiles. Outputs: the main 3980×2656 (stride 3984, pool `0x1B`), two pyramid channels (strides 4512 and 1504), the screen channel (stride 1392). The number 3840 is nowhere. |
| RAM `0xC18B5000..0xC18B8000` | No words with the size 3840×2560 or a step of ~1.036 were found. |

Conclusions:
- On the live camera the pyramid height is indeed declared as 567 rows with 2688 resizer rows. §12.3 confirmed.
- The IMP does not compress the frame to 3840; unit `0x2020` is the pyramid, not the final scaler.
- Where the 3976 → 3840 compression for recording is done is still not found. The cause of the failure at a width above 3840 is not established.

What was not tried: reading hardware blocks outside the IMP (for example `0x2020xxxx`). Reading unfamiliar blocks used to
hang the camera before (S21, S39), so it was not done without a separate decision.

### 12.9 The M10V SDK sources (`sources/m10v_ca7_rtos`, `m10v_mono`): what they provide (2026-11-15)

What it is: the Socionext Milbeaut M10V SDK for T-Kernel (2204 files): drivers of the image-processing blocks
(`basefw/MILB_API`), register headers (`MILB_Header`), the photo and video paths (`basefw/fj`), the PDAF library (`ip/fj_ip/PDAF`).
Read selectively: the address map, the PRO/SRO, R2Y, IIP headers, the descriptions in `im_pro.h`, `im_r2y.h`, `im_iip.h`.

The check "is this the same chip" [CAM + STATIC]. The camera registers (a read by `scout_sro.py`, the block `0x20068000..0x2006A000`, and the IMP
dumps from §12.8) were compared with the SDK headers:

| Block | M10V SDK | Z50 camera | Match? |
|---|---|---|---|
| Base address | `0x28xxxxxx` | `0x20xxxxxx` | no |
| Memory-write channel (PWCH) | +0x1C address, +0x20 row size | +0x08 row stride, +0x50 slots | no |
| R2Y, the output channel area | `+0xC100…` | IMP outputs at `+0x218…+0x4DC` | no |
| SDC (pixel correction) | `+0x8800`: TRG, PAEN, CTL… | `0x20068808` = `0x3F0`, `0x20068814` = the window start row | no |

Conclusion: EXPEED 6 is a related but different chip. The SDK has no ready-made addresses and no ready-made correction.
Only the concepts and the structure of the blocks can be carried over.

The vocabulary the SDK provides (the correspondences are [HYP], based on a match of the structure):

| Our name | SDK block | What it is based on |
|---|---|---|
| T1 / T2 (Bayer resizers) | HRB / VRB in the SRO block | both have an "S cycle" register (`HRBSCYC`, `VRBSCYC`) — this is our "S cycle" from the T1 law |
| IMP0 / IMP1 | R2Y, the pipe1 / pipe2 / pipe12 modes | 4 output channels (YYW0, 1, 2, 0a), 4 address banks, built-in channel resizers (Q14 step, `0x4000` = 1.0) |
| Unit `0x2020` and its command list | IIP | units with parameter tables in RAM; frame size up to 16383 pixels |
| Phase pixel correction | SRO: SDC, DPC, AFPB, FFSH | SDC builds the phase pixel pattern from programmable templates and corrects the neighbors; DPC extracts and corrects; AFPB packs with a window (start and size in the vertical direction) |

What follows from this:
- **The band (§12.2).** In this architecture the phase pixel correction area is set by registers (the SDC templates, the AFPB window),
  not hardcoded into the hardware. So the band is correctable by configuration [HYP]. But the Nikon registers for this were not found.
- **Width above 3840 (§12.6–12.8).** In the M10V IIP there is no 3840 limit (up to 16383). If the final compression at Nikon is done by
  a similar block, the failure is a configuration error, not a silicon limit [HYP]. The block itself is still not found on the camera.
- M10V limits worth remembering: the PAS block (phase pixel processing) — up to 3825×3825; B2B — 2496 in width per pass;
  the encoder motion estimation — up to 256 macroblocks in width (4096 pixels).

The next step on the band (read-only): capture the block `0x20068000..0x2006A000` in stock 4K and in Open Gate during recording,
compare them and find the registers with the vertical range. Currently there is only an Open Gate snapshot in preview
(`reports/scout-sro-230614.json`).

### 12.10 The band: comparison of stock 4K and Open Gate (2026-11-15) [CAM]

Two ordinary clips were captured without live edits (`scout_sro_rec.py`): Open Gate (`DSC_0265.MOV`, 3216×2160, 3780 sensor rows)
and stock 4K (`DSC_0266.MOV`, 3840×2160, 3174 rows). During recording the block `0x20068000..0x2006A000` was read.
Reports `reports/scout-sro-rec-og-231059.json`, `…-stock4k-231153.json`; the clips are in [`emulator/reports/sro-pdaf`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/reports/sro-pdaf).

Registers. Only the following differ: the RAW window (`0x20068508/0C`), the start row `0x20068814` (186 / 190), the resizers
`0x20069D00..0x20069EEC`, the counters and pointers (`0x20068900`, `0x20069548`, `0x20069374..7C`, `0x20069A74..7C`), the status
word `0x20068140`. Among the differences there is no register with the vertical correction range.

Frame alignment (`analysis/vreg.py`, row profiles of one scene, correlation 0.945):
the Open Gate row = 172.0 + 0.8400 × the stock 4K row. The scale matched the calculated value (0.83997).

| Band rows in Open Gate | Where this is in the stock 4K frame (rows 0…2159) |
|---|---|
| 1984–1986 | 2157–2159.5 — the very bottom edge of the frame |
| 1991–1993 | 2165.5–2168 — already outside the frame |

In the stock clip the band is not visible (the last rows are clean).

Conclusions:
- Both bad rows lie exactly on the lower boundary of the stock 16:9 frame and immediately beyond it. Recalculated to the sensor, these are
  the last two phase pixel rows inside the stock window (about 24 and 12 rows before its end, rows ~3458 and ~3470).
- Below them there are no bands in the Open Gate frame, so the phase pixel area on the sensor ends there [HYP].
- The firmware does not correct the last two phase pixel rows in video: in stock 4K they fall under the crop
  (16 resizer rows at the bottom), which is why Nikon did not touch them [HYP].
- The correction range is the same in both modes, so the register comparison did not reveal it. It is either set by data
  (a table of rows from the sensor block, read by the ISP from memory), or lies outside the block that was read. Not found.

Correction options:
1. Find the table or the register of the range and add two rows. The place is unknown; a separate search is needed.
2. Fix the finished frame with own code: before the encoder, replace 8 luma rows and 4 chroma rows with the average of the neighbors.
   The volume is ~50 KB per frame — trivial for the processor. Requires a firmware build and a hook point "the frame is ready, the encoder has not
   started yet" — it has not been found so far. Not done by a live edit over USB.
3. Fix in post-editing: the rows are known and stationary (2364–2367 and 2372–2375 for 3840×2560).

### 12.11 Why there is no band in the "small" Open Gate (2026-11-16)

The old clips were checked (`analysis/seam5.py`) [CAM]:

| Build | Sensor window | Clip | Band |
|---|---|---|---|
| S126 (98 % of the height) | start 26, 3728 rows | `DSC_0151.MOV` 3248×2160 | none (row alternation ≤ 0.2) |
| S131 / S148 (100 %) | start 2, 3780 rows | `DSC_0161.MOV`, `DSC_0265.MOV` | present, rows 1984–1986 and 1991–1993 |
| live 3840×2560 | start 2, 3780 rows | `DSC_0260/0261.MOV` | present, rows 2364–2367 and 2372–2375 |

The only difference on the sensor side is the window start: S128 moved it from 26 to 2 (`0x11E139CE`, `movs r3,#2`).
The last two phase pixel rows of the sensor (~3458 and ~3470) in window rows:

| Window start | Window rows | Corrected? |
|---|---|---|
| 26 (S126) | 3432 and 3444 | yes |
| 2 (S131 and later) | 3456 and 3468 | no |

Hypothesis [HYP]: the ISP corrects the phase rows only at window rows below 3456 (= 288 × 12, the phase row step is 12).
In the stock window of 3174 rows and in S126 this limit is not reached.

Correction method: return the window start to 26. The row phase law (start + 190 + 285 ≡ 9 modulo 12, S97) admits
2, 14, 26. At start 14 the second row lands exactly on 3456 — most likely it will remain.

The cost of start 26:
- The frame shifts down by 24 sensor rows.
- The baked Open Gate 3216×2160 (T2 5/3 takes all 3780 rows): visible sensor rows 53…3779, the lower ~25 go beyond
  the verified area (up to 3754, brighter below) — about 15 file rows at the bottom.
- Live 3840×2560 (T2 7/5): visible rows 48…3761, ~7 sensor rows beyond the verified area (5 file rows).
  Removed by reducing the ISP crop offset (row 5, offY 8 → 4); this has not been tried yet.
- Whether the sensor reads rows below 3782 is unknown: at start 26 the window reaches 3806.

An attempt is prepared: `apps/live/pdaf_start.py 26` — changes one byte in the stub through the linear alias
(`0xCE2139CC`; the alias for this area has not been verified yet, the script checks it by a read before writing), switches
the clip size back and forth to reconfigure the sensor and records an ordinary clip. `pdaf_start.py 2` restores the byte.
Not launched on the camera: the camera is off.

### 12.12 Attempt: sensor window start 26 (2026-11-16) [CAM]

Method. The stub byte could not be edited: the area `0x11E1xxxx` is not mapped in RAM (the linear alias did not match,
a search over the sections `0x800…0xD0F` found nothing). Instead, the sensor edit table from S96, which already exists
in the firmware (`0x11E15778`), was used: with PRM1 armed and the counter at `P+0x900`, the sensor setup frame with a register from the table
`P+0x904` ({register, halfword number, value, 0}) is sent from the corrected copy. Register `0x0000`: halfwords
13/14 — the window start, 15/16 — the number of rows. Script `apps/live/pdaf_start.py`; the keys `--start` and `--offy` were added to `c2.py`.

Result 1, ordinary Open Gate 3216×2160 with start 26 (`DSC_0268.MOV`, the table fired 3 times, 2268 resizer rows):
- **There is no band in rows 1984–1993.** The hypothesis of §12.11 is confirmed: the band is produced by the window start 2.
- The lower 12 file rows are black, above them one bright row (rows 2147–2159). The sensor ends near row 3756:
  there is no data below.

Result 2, live 3840×2560 with start 26 (`c2.py b --start 26`): failure.
- Already in the snapshot taken before the recording started, the resizer block reads as one value `0x0EC40000`, the row counter 0 — the resizer was stalled.
  That is, the stop happened after the first attempt (when returning to preview or when changing the clip size), not because of `c2.py`.
- The T2 handler did not fire (0 firings instead of 1). After the recording the camera responds over USB, but `D0A4` = `0x400`,
  the clip size change is rejected (`0x200F`), the resizer is stalled. The camera needs to be powered off and on.
- The file of this recording was not checked.

What follows from this:
- The cause of the band is established: the correction limit for the phase rows is 3456 rows from the window start.
- Available sensor rows: up to about 3756. At start 26 the window keeps ~3730 usable rows.
  For 3840×2560 (2652 × 1.4 = 3713 rows are needed) this is enough if the ISP crop is raised (offY 8 → 5):
  sensor rows 40…3753. For the baked 3216×2160 (3727 rows are needed) — at the limit, 1–2 rows.
- Unresolved: why with start 26 the resizer stalls after a recording. Without this the correction cannot be applied.
