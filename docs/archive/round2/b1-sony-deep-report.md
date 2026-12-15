# B1 — deep analysis of the Sony/ArcaneLantern repositories: portable techniques for the Z50

[Русская версия](b1-sony-deep-report.ru.md)

> Archival document. Original: [`Z:\proshivka\isledovania\2026-12-03-round2-lut-opengate\b1-sony-deep\REPORT-RU.md`](../../../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/b1-sony-deep/REPORT-RU.md), 2026-12-03.

Tags (the tags of the original are given in Latin form): Tags: [STATIC] statics in the repo files; [CALC] my calculation (in compound forms: [CALC+HYP] calculation plus hypothesis, [HYP+CALC] hypothesis plus calculation, [CALC check] arithmetic check by calculation, [CALC-hypothesis] a calculation-based assumption); [EXT] statement of the authors of a third-party project (not verified by me); [OUR-CAM] a fact of our own project verified by us on our hardware (camera/image); [OUR-BRIEF] a fact taken from our brief; [HYP] hypothesis.
Assistant B1, research series 2026-12-03 “LUT + open gate”. Clones: `<tmp>/z50-r2/dl/` (16 repos, shallow; no executable code from them was run; python only `python -I -B` over JSON). File paths below are given as `<repo>/<path>` inside `<tmp>/z50-r2/dl/`. Tags: [STATIC] statics in the repo files, [CALC] my calculation, [EXT] statement of the authors (not verified by me), [HYP] hypothesis.

---

## Q1. Bitrate and GOP: how 100M→300M is raised, GOP I/P-only, All-Intra, cardspeed

### What they have

**300M design** (`ArcaneLantern_a7iv-open-gate-test/windows/tools/modding/designs/ogfile57r300m1_v4.json`, 310 patches: 296 av-cam.bin + 14 libmpr.so):

- The bitrate is stored as a (shift, value) pair — 8 bytes, the rate = `value << (shift+6)` bit/s:
```json
{"kind": "A2-rate", "file_off": "0x3b5478",
 "old": "0000000068201700", "new": "02000000a2e11100",
 "note": "profile key 101702: bit rate +0xac: 97.0 -> 300.0 million (shift and value 0, 1515624 -> 2, 1171874; the figures of Sony's own 5760x3240 profiles)"}
{"kind": "A2-rate", "file_off": "0x3b5480", "old": "07000000ae2f0000", "new": "0900000086280000",
 "note": "highest bit rate +0xb4: 100.0 -> 339.9 million ..."}
```
  Arithmetic check [CALC]: 1171874·2^(2+6)=300,000,064 ≈300.0 million; 10374·2^(9+6)=339,865,344 ≈339.9 million; 1515624·2^6=97,000,000. The numbers are not “made up” — they are copied from Sony's native 5760×3240 profiles.
- The codec level is raised consistently: `"A2-level": old "96" new "b7", "note": "level 150 -> 183 (Level 6.1: the level of Sony's own 300 Mbps 5760x3240 profiles)"` (HEVC); AVC `"33"->"3d"` (51→61).
- GOP “I/P-only”: not a GOP field but MParam:
```json
{"kind": "A4-mparam", "file_off": "0x3b5463", "old": "03", "new": "01",
 "note": "profile key 101702: MParam 0x97: 3 -> 1 (EncConfig +0x18: I and P pictures only, no picture reordering; NParam/NdParam stay 24/24)"}
```
  plus `A4-pred` PredMode +0x85: 3→1 “(sent at channel creation)”. I.e. N stays 24, the B-frames and reordering are removed. leogenot README: “5.7K uses I and P pictures only, so there are no duplicated (held) frames” + “HEVC recording's edit list starts at frame 0” (L3-elst: `csel w0,w1,w0,ls` → `mov w0,#0`, libmpr 0x11f4e0).
- They consist of tables: `A0-unit` (the unit-type table of the encoder, row 3 → 4K-class blocks: CD 14.2 MB, LD 100.8 MB, multi 50.8 MB, ES 138.7 MB), `A1-desc` (58 descriptors: fields +0x38/+0x3c = 0,1→2,6 “as every two-core descriptor”), `A2-profile` (116), `A2-rate` (33), `A2-level` (29), `A3-clip` (the clip-format row), `L1-comb` (the g_videoParamComb row: `000f7008`→`8016000f` = 3840×2160→5760×3840), `L4-mp4size` (9 places, `mov w6,#0x870`→`#0xa00`, 2160→3840 in tkhd/stsd/PROF).
- **“Too much blocking” at 100M** [EXT]: `ArcaneLantern_a7iv-open-gate-test/README.md` (Issues): “5.7K is now set to 300mbps, **100mbps caused too much blocking**. This is for X-AVC HS 24p NTSC currently. Image is now much cleaner.”
- **All-Intra (S-I)**: `designs/ogfilesi57_v1.json` — a separate step ON TOP of the main one: 4 descriptors (indices 113/114/116/117, keys 105205/105206/105208/209) + 16 profiles; the raster of the descriptor +0x7e and of the profile +0x04 changes; the S-I profiles have their own scheduler rows:
```json
{"note": "profile key 105205: +0x4c: 5760 -> 8640 (1.5 x the width, as every S-I profile); rows for the first core +0x56: 1072 -> 1920 (half the picture in whole macroblock rows; the eight bytes between are written as they are)"}
```
  The Intra budget — from `ArcaneLantern_fx2-open-gate-test/PORT_NOTES.md`: “unit type 4 holds the intra need (CD 44.3 MB at 4K, **99.5 MB of 100.8 MB at 5.7K**)” and “S-I: unit type 4 ... row 2's order would not [hold the codec's need]”.
- **cardspeed_apply**: `ArcaneLantern_fx30-open-gate-test/windows/tools/modding/designs/cardspeed_off_fx30_v1.json` + `PORT_NOTES.md` (section 2026-11-27): the decision lives in `libmpr.so` `RateCheck::GetMediaTransferRateInh` (0x103c88); the check types, measured by running the function in Unicorn:
  type1 ≥80 Mbit/s (Class10/U1), type2 >120 (V30), type3 >400+exFAT (V60), type4 >600 (V90), type5 >1350 (VPG200), type6 >2700. The patch = 2 NOPs: `0x103dc8`/`0x103e68` `str w0,[x19]` (`600200b9`→`1f2003d5`). Important for us: **the card speed is taken from the card class**: “UHS U1 → 80, U3 → 240; video speed class V30 → 240, V60 → 480, V90 → 720, **the last two only on a UHS-II bus**”. The same patch was found and emulated on 12 other bodies (media_rate_summary.json). I.e. the on-UHS-I ceiling of the report = 240 Mbit/s (U3), even if the card is physically faster.
- **The card/encoder budget** (methodology): `ArcaneLantern_fx2-open-gate-test/windows/tools/camera_tests/CT6_memory_read_check/og_beyond57k/README.md`: “Record 4:2:0 above about 25 MP. **The encoder's 4:2:2 10-bit reference frames would need about 100.7 MB at 6144 × 4096. Its frame-buffer block holds 100.8 MB.** 4:2:2 was not tried at these sizes” — they compare the need W×H×bytes×N_ref with the size of the memory-manager block; the threshold is chosen as “the last native vendor one” (300M = the figures of Sony's 5760×3240 profiles; 339.9M = their hard cap).

### What we have and integration

Our table `0x106459CC` (30×0x1C: {H<<16|W, freq, duration, 0, GOP N<<16|M, max, avg}) — flat, without shift/value and without a separate level byte [OUR-BRIEF]. A 1:1 transfer: (a) the max/avg fields — analogues of +0xac/+0xb4; (b) GOP N<<16|M — our analogue of NParam: try M→1 (or the field responsible for B-frames) at max ≥180; (c) do not invent numbers: 200/168 are already proven by us [OUR-CAM], the next step is 240/200 (the U3-report ceiling; our cards are UHS-I, the real limit is ~90–95 MB/s ≈ 720–760 Mbit/s, but only 240 is officially guaranteed) [CALC+HYP]. Threshold calculation for open gate 3840×2560: 38400 MB/frame × 24p ≈ 0.92 million MB/s < our encoder limit of 1.28–1.31 million [CALC] — a headroom of ~1.4×, as with Sony 6528×4288 at 300M. Example site — `out/z50-opengate-30p.json`.

---

## Q2. The HEVC codec switch (mov w0,#2 → #7)

### What they have (the exact diff and the method)

`ArcaneLantern_fx2-open-gate-test/windows/tools/camera_tests/CT6_memory_read_check/hevc25p.md` [STATIC] — full documentation:
```text
The app's wrapper `infra_wrapper_mpr::detail::mpr_SetMovieRecParam` (appFw.so 0x390f268) builds
the `mpr::movieRecParam` for each recording. Its file-format switch picks the VideoParamComb
(VPC) from [in+0x24] ...
| File format | 4:2:0 | 4:2:2 10-bit |
| XAVC HS 4K  |   5   | 7 |
| XAVC S 4K   |   0   | 2, mov w0,#2 at 0x390fa3c |
| XAVC S HD   |   1   | 3 |
VPC 2 is AVC ... VPC 7 is the same with HEVC ... libmpr decodes the codec, chroma, bit depth
and GOP from the VPC.
- rdD/rdE change 0x390fa3c: mov w0,#2 -> mov w0,#7
- s25D/s25E change the same value in convert2MovieMainParams (0x390890c). Only
  mpr_GetMovieRecStatus and mpr_GetMovieRemain call that function.
  Alone, this step leaves the file AVC, and the REC button needed several presses to stop.
```
Design: `ArcaneLantern_a7iv-open-gate-test/.../designs/hevc25_v1.json`: `"old": "40008052", "new": "e0008052"` (ARM64 MOVZ imm: 2→7) in two places: vpc-record 0x361df24 (the a7iv address) and vpc-status 0x36183f4. Verification on the camera [EXT]: C056..C059 — HEVC Rext 5760×3840 ~301 Mb/s level 6.1, container hvc1/XAVC.
**A dead end, key for us** [EXT]: “**What did not work:** setting only the codec byte of libmpr's `g_videoParamComb` row 2 (0x2cdc88) made only the encoder HEVC. The camera recorded 3 seconds, showed a red screen and restarted” (hevc25p.md:70; repeated in og_beyond57k/README “Other findings”). I.e. one must patch the selector at the top (the app wrapper), where the VPC is picked by a constant, not a byte in the libmpr table.
The ZV-E1 variant (redirection in libmpr, without patching appFw): `ArcaneLantern_zve1-open-gate-test/contrib/zv-e1/README.md`: “`0xe1bc0` SetMovieRecParam: VPC 0 (AVC 4:2:0 8) with quality 12 (100M) and frame rate 2 (25p) becomes VPC 5; `0xf18bc` HEVC rate check: class 2 (no table row) becomes 3; `0x207aa4` hvcC level: height 2560 treated like 2160” + emulation before the camera: “252 parameter combinations, fps 0..23, hvcC level 0x96, apply/re-apply/put back bit-exact”. jeromykovatana (`designs/pal25_hevc_fx3_702.json`) do the same with cave hooks: `hook-param` = rewriting `bl memcpy` with a stub: “VPC 0 + 100M + 25p → VPC 5 HEVC 4:2:0 10-bit”, struct_offsets: vpc +0x170, quality +0x174, fps +0x178.

### Transfer to the Z50

In our image there are 0 hvc1/hev1 strings [OUR-CAM]. The odds: (a) the search method — find the recording-parameter-setting wrapper, the analogue of mpr_SetMovieRecParam: look for a function that reads our recording request (the index from 0x103542DC / the table 0x106459CC) and writes the descriptor to the encoder 0x24070000; inside it — a “format→code” switch [HYP]. (b) The VPC table at Sony carries codec+chroma+depth+GOP together — for us the role of the VPC may be played by the 0x106459CC row + the code in the descriptor. (c) The presence of the HEVC encoder firmware in the image is a necessary condition; at Sony the codec firmware is one shared file [EXT]. If EXPEED 6 is H.264-only (which agrees with the absence of the strings), **there is no switch — the odds are close to zero**; a 1-day check: disassemble the initialization of 0x24070000 and look for alternative codec_id codes in the descriptor table (the analogue of unit-type/A1-desc) [HYP].

---

## Q3. Screen/monitoring: showing the developed picture with a flat file; de-squeeze

### What they have

- **Screen geometry (the S16 class)**: `ArcaneLantern_fx2-open-gate-test/.../designs/lcd32dsq_fx2_v1.json` (18 words, 33 guards): the fit word `0x1f9eec`: `03000000`→`00000000` (letterbox→fill), three frame tables `0xf796d4/0xf7974c/0xf797c4`: `(0,38,640,404)`→`(0,0,640,480)`; de-squeeze — fractions: “code 5 (2.0x): d 8→3, n 3→1 (1/3: 3:1)”, “code 1 (1.3x): 45/104→20/39”. The panel is determined by a type byte: “rear panel-type byte is RAM 0x19d98cc (3 = 3:2)”. All the logic is in the fit function 0x1f9e98 and the calculator 0x1fa0c0/0x1fa328 — emulated (`emu_lcd_fx2.py`, 30 cases: “live view on 720×480 becomes (0,0,720,480)”).
- **The de-squeeze menu (the Q6 technique)**: `dsqmenu_fx2_v1.json` — 9 variants, the fit word and the ratio constants are patched in conditional form (lines A/B: `words_per_candidate` over 9 states), the frame entries T0–T2 (entry 8) and SS..ST2 (stills). The block, on a choice, writes the preview rows “through Sony's own DMA, then asks for a new layout”.
- **The video monitor-LUT (showing the developed picture while recording log)**: `snowfoxyz_sony-a7m4-pplut-research` — a negative but informative result [STATIC]: the A7M4 contains `VDF monitor-LUT code`, `set_pplut_link`, `model::sequence_set_lut_data`, `mpr::SetLutData`, the selector-11 PPLUT renderer, but “A7M4 lacks the UI/model members `m_monitor_lut_on_msg`, `m_user_lut_binary_data_msg`, `m_lut_embedded_msg` present on A7C2/FX2” and “message table `0x4154–0x4159` has NULL handlers”. A historical probe: “one-byte menu-catalogue probe made PPLUT rows visible but grey/unusable. A single product/menu gate is not sufficient” — i.e. turning on a menu item without a provider chain gives nothing.
- **Panel facts**: `RebornTGW_Sony-Open-Gate-Lab/RESEARCH.md`: “Rear LCD type 3 = 3:2 ... EVF type 2 = 4:3” — the panel table of the screen step directly reports the physics; “panel height word moves 0x0194 (404) → 0x01E0 (480)”.

### Transfer to the Z50

Our plan “the LCD controller LUT 0x2014a000 (33 points)” corresponds to their VDF monitor-LUT. The order of work from their practice: (1) first find the **consumer** of the table (at snowfoxyz the failure happened precisely because of “no static consumer/dispatcher xref”); if the table is read by DMA/a display register — the patch is safe; if it is recomputed every frame from the PC (the analogue of 0x1a39188 LIM28/CAMNR, where “the calculation reads the byte each time”), one must patch the source, not the table. (2) The display gamma: 33 points are few for log→display in 10 bits [HYP], but our format (curves of 205 nodes in the G-block) already gives “development” — for “screen normal / file in log” a separate screen path is needed: at Sony the status path (convert2MovieMainParams) is separated from the recording one — our analogue: the JDS DISP/OSD layer [HYP]. Example plan — `out/z50-lcd-viewlut-plan.json`. De-squeeze: we have no Sony-like fraction calculator; if an anamorphic LUT appears, first find the screen fit function (the panel constants) on the Unicorn stand [HYP].

---

## Q4. Neutralization of the base profile (“an image from scratch”)

### What they have

- **The image format** (`Erlla_sony-a7m4-custom-firmware/methods/08-custom-lut/FORMAT.md` + `Itinerary200_a7m4-lut/docs/A7M4格式.md`) [STATIC]:
```text
format "camera-look" version 2, engine_abi 131072, mode "photo"
parameters.photo: coefficients.values[3][8] int16; matrices.values[3][16][6] int16;
                  gamma.records[7][572] uint8
parameters.live : same shape, gamma.records[1][572] (context 6)
parameters.grid : {"mode":"custom","encoding":"a7m4-grid405-native-s7-v1",
                   "photo":[3][5][9][9], "live":[3][5][9][9]}  values −64..63
defaults: contrast, highlights, shadows, fade, saturation, sharpness,
          sharpness_range, clarity  (8 integers) + the strength slot (strength)
payload_sha256: sha256(b"CAMLOOK2\0" + canonical JSON(...))
```
  I.e.: **a curve + a matrix + 16 hue blocks + an optional 405-point signed residual 3D grid**, the photo/live branches separate. Not a brute-force 3D-LUT.
- **Where it is applied**: `Itinerary200_a7m4-lut/README.md`: “the camera bakes this grid into a 129³ table, then produces the picture by trilinear interpolation” — the grid is baked into a 129³ table, consumed by trilinear interpolation; and the main limitation, honestly documented: “the in-camera Creative Look applies only to the **photo / normal display path**. The PP values of video mode are not part of this mechanism, therefore it is incompatible with the high dynamic range of S-Log3 —— for stylization shoot straight in the normal mode, for log do not apply the look” [EXT]. Erlla goes deeper: the CP pipeline (`IMPLEMENTATION.md`, the CP VA table): “0x222D34 / 0x222FFE main color processing enter/exit”, “0x22533A/225524, 0x6A4F28/6A4C24 gamma, coefficient and matrix consumers”, “0x22325C / 0x3D2010 native grid upload and consumption boundary” — i.e. their own values are placed into the **native CP color object** with a refcount life cycle (63 banks, atomic state `1 + 2*refs`, CAS on a 64-bit generation).
- **“From scratch”, not on top**: Erlla's approach — the image IS the native Creative Look mechanism (its parameters are the ones replaced), so the “base profile” is not neutralized; instead the **residual grid is fitted to the native base**: Itinerary200: “only fit the 405 grid (photo/live in sync), the native parameters untouched”, and JSON格式说明: “the grid is a residual relative to the camera's native response, not absolute color; the same grid with different native parameters is a different color”. Summary: they have the same limitation as we do with the “Monochrome” PC, but they bypass it by becoming the profile itself; for the video-log path they have no solution (documented by snowfoxyz: PPLUT is not connected).
- **Training** (`docs/custom-lut-training/AGENT_TRAINING.md`, README section III): the goal — .cube/recipe → ARW of a large color chart → 16-bit TIFF → differentiable fitting of the 405 parameters on a frozen “bake+sample” model (mae8 0.00) [EXT].

### Transfer to the Z50

A direct parallel: our NKC2 (3 curves + a 3×3 matrix) ≈ `parameters.photo` without the grid. Integration: (1) add a “grid” field to NKC2 — 405 s7 (Y5×Cb9×Cr9) — and teach LUTLAB to pour it into a new ISP block — we have “no hardware 3D-LUT in the path” [OUR-CAM], so the grid will have to be computed by the hook software 0x100e271e/0x100e279a (a bulk 129³ table will not fit into a hook within one frame — either decimation to 9³ or a precomputed compensating curve) [HYP]; (2) the “Monochrome” problem: Erlla solved the source of the problem by replacing the parameters of the PC object itself (their hooks on the CP color object); our analogue — neutralize the 4 not-yet-reversed tables 0x20382400/0x203842c0/0x203844c8/0x20384a74 and the registers 0x20380018/0x203800fc with NKC2 active (patching their “identity” values, i.e. the image becomes the active PC) — this is exactly their “not on top but instead” trick [HYP].

---

## Q5. The Sony in-camera 3D LUT (a design reference)

`sony-a7r3-research/a7r3-creative-look-lut` [STATIC]:
- **The lattice**: 5×9×9 = 405 points, 1620 bytes. Axes: Y (5): `0, 64, 128, 192, 256`; Cb/Cr (9 each): `−128…+128`, step 32.
- **Bit depth**: a 32-bit LE word: `((high & 0x7F) << 16) | ((mid & 0x7F) << 8) | (low & 0x7F)`, each channel signed 7-bit (−64..+63). This is a **delta grid on top of the native response** + “the black/white endpoint points are protected” (endpoint protection: y=0 negative increments → 0, y=4 positive → 0).
- **How it combines with the curves/matrix**: FL2/FL3 in the donor ARW = `0x780f` (a 276-byte nonlinear hue matrix) + `0x7805` (a tone curve) + the table `0x74c0` (114 tags); on the target they meet the native CC1 coefficients (3×8) and 16 hue blocks (3×16×6), the grid — “残差” (residual) on top (see Q4). The target pipeline: `LutBuildOrCopy @ 0x63ac7d8a → 0x63ac7934` (5×9×9, signed 7-bit) → the permutation table `0x63e5e16e` → 8 SRAM banks (1620 B) → `CamCoreLutUpdate @ 0x63bcf92c`.
- **8-bank parity interleaving** (for single-cycle trilinear interpolation of a 2×2×2 cube): `bank(y,cb,cr) = ((y&1)<<2)|((cb&1)<<1)|(cr&1)`; the bank offsets `0, 0x12c, 0x21c, 0x30c, 0x3cc, 0x494, 0x534, 0x5d4, 0x654`.
- **A reference for “Hasselblad color of >8 bits packed into 8”**: the Sony scheme — computations in native int16/uint16 parameters (coefficients, curves as 572-byte records, gamma_native_129 with values 0..131071 — 17-bit nodes!) and only the residual grid in 7 bits; the camera bakes 129³ and interpolates. Our analogue: keep the LUT in a 16-bit domain (like our linear 15-bit domain of tone tables) and pack into 8 only at the NV12 output [HYP]. A 405-point delta grid is the right exchange format (compact, signed, with endpoint protection) — if we ever find a hardware 3D-LUT or make a software hook.

---

## Q6. Adding menu items in RAM

### What they have

**The RAM variant (our case)** — `ArcaneLantern_fx2-open-gate-test/.../designs/dsqmenu_fx2_v1.json` [STATIC]. Structure:
- a leaf: `{"number": 1057, "descriptor": "0x59e1960", "menu_id": 1045}`; the descriptor fields: `+0x18/+0x1c` press/release events, `+0x24` screen, `+0x54` **row count** (“written last”), `+0x58` pointer to the string array, `+0x78/+0x80/+0x88` getter/setter/commit, availability;
- rows of `row_bytes: 184` (0xB8) each; in a row the value/setting at `+0x60`: “option 1551 +0x60: value 23 -> 8, setting 0x63f -> 0x7ef”;
- **donor rows of a hidden leaf**: they take 6 rows of the invisible “Angle” leaf (1551..1556) and re-face them (“re-labelled: value 0..8, setting 0x7ef, group 1045 in the start-up option map”);
- the option→group tree: `{"container": "0x7cb77b0", "key": 1556, "old": 418, "new": 1045}` (by alias);
- the events are borrowed from a hidden leaf: “the events: Viewfinder Magnifi.'s pair, a leaf that is hidden on the FX2”;
- the custom key: “slot 5 of the Display Option group (data index 0x421)” + the group counter (last);
- all the logic is a separately loaded **6120-byte block** (magic `0x50515344` “DQSP”, a header with the offsets of the entries avail/get/set/commit/cond, a data page with staged/gets/commits); the leaf pointers are moved into the block: `{"old_target": "0x1ee31dc", "new": {"block": 168}, "role": "getter"}`.
The application order (apply_order): “first segment: custom-key item and its count (last) → tree values → block → pointers → data segment: rows, label slots, leaf events, key screen, then the count +0x54 (last)”. The texts — “runtime text records, made through libObj” (12 label slots).
**The flash variant (Erlla)** [STATIC]: `IMPLEMENTATION.md`: registration in the custom-key leaf: “Color/tone group 0x03F44A14 (group 21) | at 0x03F44A1C change the count from 6 to 7. The seventh row starts at 0x03F450C8, row length 0x11C. The first little-endian u32 holds the menu number 1589”; the tables “menu group table and event reverse-lookup table”: a 0x31A8-byte copy with the addition of `(1589, 21)` and `(0x021600FD, 1589)`, plus an update of the two constructors `0x0173212C`/`0x01732170` (table address+length). leogenot went simpler — took someone else's page wholesale: “The Open Gate page is the custom firmware's Custom Shutter Sound page, taken over: renamed, moved ... with one setting whose callbacks go into the module”.

### Transfer to the Z50

For us, menu rows were added in S136 [OUR-CAM]. Their row-count extension trick consists of three mandatory parts that we probably lack: (1) the row counter of the leaf is patched **last** (so that the menu does not read a half-written array); (2) every new row must be entered into the start-up option→group map (our analogue — the events/groups table, looked up by the alias of an existing row); (3) getter/setter/commit pointed at our own mini-functions (for us an NKA helper or a RAM block with Thumb code — a direct analogue of their 6120-byte “DQSP” block with a fixed ABI and a data page). Donor rows: if the Z50 menu has hidden rows (for us they are “absent” [OUR-CAM]) — reuse them; otherwise extend the array with a copy in our own RAM area and a replacement of the +0x58-analogue pointer. Pseudo-step: “after allocating the block: fill in N rows (text-id, value, setting-id, events) → retarget the 4 pointers → tree → count=old+K as the last byte” [HYP].

---

## Q7. Infrastructure: designs/*.json, emu_*, port_addr.py

### What they have

- **The patch-site schema** (two styles) [STATIC]: ArcaneLantern: `{design, build, title, sites|patches:[{ram_address|file_off/va, old, new, note, kind, code}], guards:[{ram_address, hex, note}], summary:{sites,bytes,...}, while_applied:[...]}`. An example of guards (`lim28off_v1.json`): `{"ram_address": "0x843b8a", "hex": "49f28006c0f2a316", "note": "movw r6,#0x9080; movt r6,#0x1a3 ..."}` — a guard = neighboring code/data with an exact hex. jeromykovatana: `{schema_version, ordered_apply, cave_range, entry, struct_offsets, elf_segment_check, patches[{id,kind:cave|hook-*}], guards}` — a signed application order and an ELF-segment check.
- **Emulation stands** [STATIC]: `helper_fx2/emu_fx2.py` — Unicorn ARM64, loads the built helper (or a reading dumper), the camera model = the `sen_dma_transfer` hook: “only a transfer of one whole page, direction 0, into the allocated buffer is accepted” + the CP address range `CP_RANGE=(0xC0000,0x9B00000)`; the `dmm_alloc/dmm_free` hooks for the memory manager; the case set: stock→READY, applied→TARGET, foreign firmware→DIFFERS. `emu_fx2_write.py` (783 lines): apply/apply-again/putback byte-by-byte, foreign bytes, lost write undo, refusal on a wrong guard (“every one of the 2+33 guards wrong”). Separate function stands (mentioned in PORT_NOTES): `emu_rcinput_fx2.py` (the resize setup 0x51fbc0 alone), `emu_mp4_meta.py` (416 MP4 requests), `emu_elst_site_v3.py` (336 cases), `emu_lcd_fx2.py` (30), `emu_fx30_cardspeed.py` (27).
- **Helper generation from a design**: `helper_fx2/gen_fx2.py`: takes `work/extracted/<build>/0700_part_image/dev` + `modding/designs/*.json` and writes `fx2_expected.h/.json/.reference.json` for `fx2read.c`; the camera constants in one place (MATRIX, RECS, SIZE_TABLE, ID_PAGES: “four 4 KB pages of coprocessor CODE that no design touches ... each differs from every other kit's body” — body identification by 4 code pages!). `readcheck.c` (3817 lines) — one C file built at 38 “levels” (1=reading /proc/sys, 3=reading the CP by pages, 13=4 DMM words, 16/19=RAM words/av-cam, 29/30=code+data, 37/38=menu block): an “apply/putback” pair = an even/odd level with the old/new exchange.
- **port_addr.py** [EXT]: NOT published in the public repos; PORT_NOTES: “FX2 0x15cd7e0 by build/port_addr.py (6 of 6 references)” — the method: a search for all MOVW/MOVT pairs forming the address and “voting” by the number of agreeing references (after finding the wrong 0x15cd7e0 against the real 0x15cdef8 — a dramatic lesson: the vote lost; reading the getter pointer on the camera saved the day).

### What to take into our Unicorn stands (Cortex-A7 Thumb-2)

The difficulty of porting their ARM64 scripts is low, because what is ported is the **method, not the code**: (1) the camera model as “the only valid DMA transaction = reading a page” → our analogue is the SAPP/USB peek; (2) the case sets (stock/applied/foreign/refuse) and byte-by-byte putback — directly to our RAM edits of 0x106459CC; (3) the “expected” generator from a JSON design + a stock dump; (4) body identification by the 4 untouched code pages; (5) the Thumb specifics for a port_addr analogue: our addresses are loaded as `movw/movt` pairs (Thumb `movw/movt` 32-bit) — the vote is the same, but the pairing must account for the literal pools `ldr rX, =const` (in Nikon Thumb code an address is more often a literal than a movw/movt pair) — this is a simplification [HYP]. Difficulty estimate: 2–3 days for the generator + case runner on top of the existing Unicorn stand [CALC].

---

## Q8. Buffer sizes and crash forensics

### What they have (the calculation method)

- **largest_rows_that_fit** [STATIC]: `ArcaneLantern_a7iv-open-gate-test/.../designs/dmmwb4688_v1.json`: `{unit_size: 33003520, stock_unit_size: 27864320, parent_key: "0x6fa", parent_size: 73400320, left_free_in_the_parent: 7393280, largest_rows_that_fit: 5213}` [CALC check]: 73,400,320/2 records = 36,700,160; /7040 columns = 5213.09 → 5213 rows. I.e. the capacity calculation = parent_size / N_units / stride.
- **Buffer rows vs the sensor window** [STATIC]: `RebornTGW_Sony-Open-Gate-Lab/RESEARCH.md`: “raw buffer size = 0x016D5A00 = 23,943,680 bytes; row stride = 6016 bytes (= 5952 active + 64 padding, one cache line); buffer rows = 3980; the true 3:2 window needs 3968 rows → it fits (12 rows to spare)”.
- **What actually limits the size** [STATIC]: og_beyond57k/README: “**Width: a multiple of 128... Height: a multiple of 64.** Every height that worked is one: 3840..4288. 4320 failed twice ... So **the failure follows the height, not the memory**” (6528×4320: units 35.5 MB, hangs on REC; 6144×4320: live view froze); at the same time 3 output units of key 0x5f2 (30,824,400 B each, region key 0x39 ~106,954,752 B) were enlarged to 35,258,368 and worked. The encoder limitation is a separate one: the 4:2:2 references > the LD-block size (see Q1).
- **The memory manager, unit keys** [STATIC]: PORT_NOTES: the raw write buffer id “chosen at run time by 0xbc557c ... into +0x3c0: 0x43e (key 0x57f, enlarged by L13) by default; 0x63d (key 0x704, 73.4 MB) under one condition; 0x608 (key 0x6a3, ...) when setting byte 0x18f62d8+0x7d is 1”; output buffers: type 1: id 0x4c3 <3,317,761 B else 0x4c4 (13,271,040); type 2: 0x69c else 0x2d9 (13,271,040) with the log “FW: error! rc_out[%d] image data size excerrd mem size”; “otherwise ... 13,271,041 bytes or more gives 0x43f”. The enlarge combination: “steer 0x8c, grow 0x8d, parent key 0x6fa (4 × 73,400,320)”, unit records in the RAM copy of DmmCfg (addresses 0x2483860/74/8c8/dc).
- **Crash forensics** [STATIC]: kprint: “task CAM_VD_SEQUENCE, data abort at pc 0x507dae, lr 0x507da1, DFAR 0” → static analysis: “0x507d28 ... asks 0xba2500(8,5,4), "still busy at sync 4", and counts frames in 0x190cfc0. At 11 it prints "FW: S-Ele Refresh ng force exception" (0x507e4c), clears the counters and **stores to address 0**” — i.e. a stage synchronization failure after 11 frames → an intentional exception; images were compared before/after: “The camera's stored record of 0x8c0 differs from the emulated one only in flag bytes (+0xe7, +0xef, ...), none of them a design byte”; snapshot: “/cp/tomco.txt saves a "snapshot debug image" ... snapshotdbg_addr=0x09A21E00, tag SOLID_SSHOT ... survives a restart without power loss”.
- **The “diagnostic ladder” trick** [STATIC]: bisection over steps with dumps on MOVIE between the steps: test2 = L13+L5 (works) → test3 = +L16 (fails) → the conclusion “L16 is the first failing step” and then the desynchronization model: “the second scaler is handed 2,560 rows that never arrive, its stage is still busy after 11 frames” + a table of emulated states (stock/L5/L5+L16/H5+L16/L5+L16+F16) with the first dimension “first scaler in the view / by the records / output”.

### Application to our width limit of 3840 [HYP+CALC]

Our crash (>3840 within the first 0.5 s) — by their classification it resembles “the output row of the final scaler” or a stage desynchronization: their equivalent — “hand N rows that never arrive”/“size excerrd mem size”. A concrete plan: (1) compute the stride/rows of our raw write buffer (the analogue of 6016+64: our window width is 3780 → the stride is a multiple of 64 [CALC-hypothesis]) and the row limit; (2) on a rectangle with width>3840 check the alignment: for them the width is a multiple of 128 and the height a multiple of 64 — our 3840 is also 128×30; attempts at 3856/3968 (a multiple of 128) instead of an arbitrary width; (3) find in our image the analogue of the “rc_out[%d] image data size excerrd mem size”/“busy at sync” kprint strings and the 11-frame counter; (4) look for the id-selection-by-size table (the analogue of 0x51cb38 loop 0x51cc58 with the thresholds 3,317,760/13,271,040): for us the threshold may sit on the 3840 row of the final scaler [HYP]; (5) the ladder: T1 = the resizers only (without the IMP crop), T2 = +buffers, T3 = +encoder — with a kprint dump after each.

---

## Q9. AGENTS.md — the security policy (as is)

`ArcaneLantern_fx2-open-gate-test/AGENTS.md` [STATIC]. The trigger of the rules: “code that is installed on a camera's own storage and runs by itself when the camera powers on”; the occasion: 2026-11-28 — a loader without emulation caused a restart-loop, the camera was lost.
**The forbidden (section 2, the full list of categories)**: formatting/partition tools (`mkdosfs`, `uc_mkfs.elf`, `pformat.elf`, `edisx.elf`, `ud_fsys_format.elf`, `ud_lerase.elf`, `ud_wbi_drop.elf`, `ud_nor_pformat.elf`); raw block writes (`/dev/nflasha*`, `/dev/pnflasha*`, `/dev/cnflasha*`, `/dev/mmcb*` for writing); “Firmware and loader writers” (`loader_writer.sh`, `nor_loader_writer.sh`, `ud_*_firmup.elf`, NOR-write path); boot configuration (`/setting/mode/dmode`, `preload`, `tmode`, `/setting/kemco.txt`, `/setting/sen/smode`, `/setting/updater/*`, `up.sh`, `change_mode.sh`, `ud_send_lsi.elf`); Backup.bin/`Backup_write`/`NsBkSet.elf`/`bk.elf`; any other flash file (`/etc`, `/var`, `/setting`, `/cert`, `/lens`, `/log`, `/cp`, `/system`); overwriting our own hook/`ld.so.preload` (except removal on uninstall); mounts (remount rw, mount flash, mount cards rw); kernel/process (`insmod`, `rmmod`, `reboot`, `poweroff`, `kill`, sysrq, sysctl, `/dev/mem`, `/proc/udm/*`); running anything from the card; network/USB (`sshd`, `dhcpd`, changing the USB mode, service commands); a second helper/shell with external arguments (“This is what caused the restart loop”).
**The mandatory protections**: a white-list of actions (section 1: read everything; write own files to a RAM disk; write memory only with SHA-256-pinned libraries with guards; 2 counter files; self-deletion). Rules A–E: (A) 2 cold boots in a row without a card → self-deletion (the power switch ≠ a cold boot — suspend); (B) 2 crashes in a row (a note before the first step, cleared after a minute of uptime) → self-deletion and apply nothing; (C) any counter failure is treated as “two” (“A wrong count must cost the user a reinstall, never a camera”); (D) one helper per boot by the claim “create a file that does not exist yet” (not hours/uptime); (E) run nothing before reading A/B. The counters are empty files, not numbers. The card is data: the plan name is checked against a built-in list, a size limit, anything unrecognized = “file absent”. Before installation: full emulation of exactly these files, a storm test (exactly one helper), a broken-claim test → deletion, power-on sequences, a trace test of all writes, “RAM-only first”, an explicit go-ahead from the owner. Section 6: “Do not relax a check... Say plainly what has been emulated, what has run on a camera, and what has not”.

---

## Ranking: what to integrate first of all

### For the emulator (our Unicorn stands)

1. **An “expected” generator from a design + a stock dump** (a port of gen_fx2.py to our addresses) and a stock/applied/refuse/putback case runner for the 0x106459CC edits — the foundation for everything else.
2. **Emulation of the consumer function of the mode table** (the analogue of emu_rcinput: one setup function on the image, 10–30 cases) — for checking open-gate rows before the camera and for hunting the width limit of 3840.
3. **An analogue of the cardspeed emulation**: find our GetMediaTransferRateInh equivalent and run the thresholds (U3=240) in Unicorn — predict the maximum bitrate without a card.
4. **A port_addr analogue** with Thumb literals (movw/movt + ldr =const voting) — for finding all references to the tables.
5. **Build identification by the 4 untouched code pages** — cheap and saves one from “the wrong firmware”.

### For the firmware (NKA/VTEST/RAM edits on the camera)

1. **VTEST: GOP M→1 (I/P-only) at 200/168** — a direct analogue of A4-mparam, it will probably remove the “held frames” and raise the perceived quality; then 240/200 (the U3 ceiling).
2. **Disabling the card-speed check** (if we find a RateCheck analogue; search by the recording inhibitor strings) — the risks are lower than they seem: at Sony the patch = 2 NOPs, and recording on a speed shortage honestly stops with a write error.
3. **The ladder for diagnosing width >3840** (Q8): the buffer stride calculation + the search for “busy at sync” logs + bisection of steps — the main unsolved question of the open gate track.
4. **The LCD LUT 0x2014a000**: a dump at two PCs + a search for the consumer (the plan in `out/z50-lcd-viewlut-plan.json`).
5. **Neutralizing the Monochrome PC** (instead of on top): patching the 4 tables + 2 registers with NKC2 active.
6. Menu row extension (the count last + the option→group map + own getter/setter) — after 1–5.

### NOT portable (or portable only partially)

- **The HEVC switch as such**: requires HEVC in the encoder/image; we probably do not have it — only the METHOD itself is applicable (look for the selector in the wrapper, not in the codec table; the two-place record+status patch).
- **Sony's shift+value bitrate format** and the level_idc bytes — we have flat table fields; only “take neighboring vendor numbers” transfers.
- **The Erlla persistent-firmware stack** (fastboot, overwriting appFw.so/cpapp-b.bin, a signature) — we have a different mechanism (EG modules from the card); the idea “DmmCfg at build time” transfers = our edits in the module parameters.
- **The CamCore 405-pt LUT hardware path** (a7r3) — we have no found hardware 3D-LUT; we port only the data format, as a design.
- **dsqmenu as a whole** (the Sony-specific leaf/libObj/DMA rows); the structure transfers (count/pointers/block/tree).
- **The S-I/XAVC descriptors** — specific to Sony's av-cam.bin; the analogue — the rows of our table 0x106459CC.
- **RebornTGW's PTP/USB routes** (PC Remote PID 0x0E78) — we have the SAPP loader; their transport does not exist for us.

## Key files (local clones, <tmp>/z50-r2/dl/)

- `ArcaneLantern_fx2-open-gate-test/PORT_NOTES.md` — the main document (buffers, crashes, screen, 5.7K, menu, PAL)
- `ArcaneLantern_fx2-open-gate-test/AGENTS.md` — the security policy
- `ArcaneLantern_fx2-open-gate-test/windows/tools/camera_tests/CT6_memory_read_check/hevc25p.md` — the HEVC diff
- `ArcaneLantern_fx2-open-gate-test/windows/tools/camera_tests/CT6_memory_read_check/og_beyond57k/README.md` — >5.7K sizes, width_model
- `ArcaneLantern_a7iv-open-gate-test/windows/tools/modding/designs/*.json` — 300M, S-I, hevc25, lim28off, dmmwb4688, lcdfill, lcdcycle, dsqmenu_v7
- `ArcaneLantern_fx2-open-gate-test/windows/tools/modding/designs/*.json` — the fx2 ports + dsqmenu_fx2_v1 (the leaf/row structure)
- `ArcaneLantern_fx30-open-gate-test/windows/tools/modding/designs/cardspeed_off_fx30_v1.json` + PORT_NOTES.md
- `ArcaneLantern_zve1-open-gate-test/contrib/zv-e1/README.md` — the libmpr HEVC route, the burst table
- `Erlla_sony-a7m4-custom-firmware/methods/08-custom-lut/{FORMAT,IMPLEMENTATION,INTEGRATION}.md`
- `Itinerary200_a7m4-lut/{README.md,docs/A7M4格式.md,docs/JSON格式说明.md}`
- `sony-a7r3-research_a7r3-creative-look-lut/README.md`
- `snowfoxyz_sony-a7m4-pplut-research/docs/{STATIC-ANALYSIS-2026-11-22.md,2026-11-25/README.md}`
- `RebornTGW_Sony-Open-Gate-Lab/RESEARCH.md`
- `jeromykovatana_opengate-studio/designs/pal25_hevc_fx3_702.json`
- `leogenot_sony-a7m4-custom-firmware-open-gate/{README.md,methods/11-open-gate/README.en.md}`
- `leogenot_sony-a7iv-feature-research/docs/OPEN_GATE.md`

## Provenance

- `<workspace>` — the research workspace [`Z:\proshivka`](../../../collection/README.md) (not included in the repository); `<tmp>` — the workstation temporary directory `C:\tmp`.
