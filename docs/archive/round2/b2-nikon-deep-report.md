# B2 — Deep analysis of Nikon repository updates (research series 2, LUT + open gate)

[Русская версия](b2-nikon-deep-report.ru.md)

> Archival document. Original: [`Z:\proshivka\isledovania\2026-12-03-round2-lut-opengate\b2-nikon-deep\REPORT-RU.md`](../../../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/b2-nikon-deep/REPORT-RU.md), 2026-12-04.

Assistant B2, 2026-12-04. Image under test: `<tmp>\z50-r2\img\EG1630WO.BIN` — debug
build EG1630WO (usbw), base 0x10020000, 31 429 678 B, SHA-256
`39cbfe04bd0a0e62532451f4b7f46474e18b74784a306b267575ce4f44d511ac`.
⚠ **IMPORTANT: this is NOT clean stock.** In it, the bitrate table 0x106459CC carries
the team's experimental values (see §3.4). The stock `eg1630_026000.bi`
(31 404 090 B, SHA-256 `57e834fac8f921c18c99abe0b1469edbaca71cb1957794bb9f138bd223d30fc1`)
is confirmed independently by our log (`a2b-opengate/out/og-rows/*.diff.txt`) and
repo #4; the stock file itself did not survive, so all "stock" bitrate comparisons
below come from project records, while the structural comparisons are made on the debug build (the
code/data layout in it matches stock: literals and templates at the same addresses, [OUR-CAM]).

Clones: `<tmp>\z50-r2\dl\<owner>_<repo>` (18 repos). Scan report:
`out/sig_scan_report.json`. Script: `src/sig_scan.py` (read-only, python -I).

Notation: [STATIC] statics in their repo, [OUR-CAM] verified on our image, [EXT] a statement
of the authors (incl. their "verified on a live camera"), [HYP] my hypothesis.

---

## 1. JKWTCN/z7ii-extensions — RAW video, pixel shift, module format

**What they have (Z7II C1.70, EXPEED 6, 2 processors).** [STATIC]/[EXT]
- RAW video RAW12 "ZRV": UHD 3826×2158 @23.976/25/29.97p, HD 2070×1166 @up to
  59.94p.
  Frames are taken from the STOCK DMA ring: 4 slots from `0x54900000`, step `0x220D000`;
  MMIO block PREVIEW `0x20069A00` (+0x70=3 "frame ready", +0x74 index, +0x78 slot
  address, +0x7C frame tail, +0x50… slot table), GEOMETRY `0x20069500` (+0x14
  format, +0x18 w<<16, +0x1C h<<16, +0x2C==2), CONFIG `0xB26B4984` (+0x1A stride,
  +0x24… slot addresses), CAPTURE_TYPE `0xB1864834`, phases `0xB1811788/0xB181176C`,
  page table `0xB2B74000` (1 MiB sections: word ^ (sec<<20) == 0x14422/0x14426),
  tick function `0x1062E59D`, FS read `0x104D3D83`, CRC32 `0x105AD2D3`.
  The plugin detects a completed frame (a token in the tail), copies it in ≤60 ms and writes it
  to the card. Compression — STOCK hardware NEF-lossless per frame (1080p), "Mixed"
  falls back to packed RAW12 if the encoder is busy. `docs/movie-raw.md` +
  `sdk/movie_raw_source.h` (the whole mechanics is in the code).
- Card speed: "the real sustained CFexpress speed decides what fraction of
  frames gets recorded" — that is, frame skipping is anticipated. Limits: UHD
  NEF-burst 150–750 frames; HD without a hard limit (750 in the config).
- Module format `Z72APP.BIN` ("Z72M"): a 64-B header {magic 'Z72M', ver=1,
  target=0x01700072, file_size, image_size, bss_size, entry, n_reloc, CRC32@0x20} +
  an image (PIC, base 0) + a table of u32 reloc offsets (ABS32/MOVT). Max 4 MiB file /
  12 MiB memory. `z72_main(api{abi,size,target,system_mode,grid_table})`. The host
  is flashed ONCE (entry.S: a call of 0x10361083, an exit to 0x1044E01F); after that
  only replacing the file on the card; settings/resources — nearby on the card (Z72APP.CFG,
  EXTENSIONS/ISO.CFG, fonts, WAV).
- Pixel shift: IBIS moves the sensor, 4/8/16/32 frames, half-step calibration X=11/Y=9
  (configurable and auto-calibrated), in-camera stitching 4/8→8256×5504,
  16/32→16512×11008 (16-bit TIFF/DNG), 16 frames ≈ 4 min JPEG / 8 min DNG. [EXT]

**Transfer to the Z50:**
- The "raw material" for RAW video on the Z50 is the same ring: we look for a 4-slot ring by signature
  (a PREVIEW-like block + {address, tail} pairs + a frame token). The Z50 has less RAM and
  UHS-I (~70–90 MiB/s reliable): 1080p RAW12 = 3.64 MiB/frame ⇒ 24p ≈ 87 MiB/s —
  at the limit; options: a 1920×1080 window (3.1 MiB ⇒ 78 MiB/s @25p), stock
  NEF-lossless (the main path on the Z7II), 12p, or frame skipping. 4K-RAW (11.8 MiB/frame)
  — not realistic. Rank: B (research, after S150). [HYP]
- The "Z72M"/SDK format — a direct model for our "Z50APP" loader (see §2/§5):
  the ABI+target contract, relocs, limits, settings on the card. [HYP→ready design]

## 2. 11ly322/nextz5-fw — Z5 bitrate, Z5APP.BIN, the "bare module"

**What they have (Z5 C1.50, EXPEED 6).** [STATIC]/[EXT]
- Container: header = SHA1(body[0x20:] || K8); K8 from a KDF with an 8-byte seed in ROM —
  it cannot be recomputed. BUT the camera accepts a "bare" module `EG1650??.BIN` from the card:
  only the module CRC16 is checked; the version is compared BY FILE NAME
  (`??` = minor, must be higher and match the `Ver.` inside). The ladder
  1.50→1.51→1.52 and the code patches — on a live camera. The XOR masks T1/T2/T3
  (3×256 B, period 16 MiB) are COMMON to Z5/Z6/Z7II/Z50/Z6II/Z8:
  `masks/z5_xor_tables.json`. The module is loaded at the VA base 0x10020000 (like ours).
- Z5 bitrate table: file offset 0x6FC844 ⇒ **VA 0x1071C844**, 29 entries
  × 0x1C; fields: +0x00 u32 (h<<16|w), +0x04 timebase, +0x08 frame_duration,
  +0x0C 0, +0x10 u32 = (rate_code<<16 | quality_mask), +0x12 u16 rate code,
  +0x14 max_bps, +0x18 avg_bps. 135 Mbit/s = the ceiling of H.264 Level 5.0 MaxBR:
  one can write 200 into the table — the encoder will still squeeze it to ~135 [EXT, ffprobe].
- ⚠ Run-time WRITES to 0x1071C844 on the Z5 = protection + camera death [EXT]. For US, VTEST
  changes the bitrate/GOP on the fly without consequences — a platform/method divergence. [HYP]
- ⚠ 84 constants of 1 799 000 ms (3 tables of 28, step 0xA8) → blind replacement with 24 h
  KILLS recording immediately (tested, rolled back). On the Z fc they fix "unlock2": the engine
  threshold 0x1029E088 + a duration table.
- Z5APP.BIN (Wonder Lantern Z5 Ext B47, 109 504 B): 105 short hooks in the firmware +
  6 appendages (loader/dual_gates/grid_zebra/vertical_ui/aspect/ptp_usb, ~7 KiB);
  everything else — from the card; no Z5APP.BIN ⇒ stock behavior. Settings SHUTTER/MENU.DAT
  (magic 'Z5SM' + bits), logs Z5LOG/DIAGxx.BIN (20×256 KiB). PTP vendor 0x9FF0–0x9FF7 —
  file access to the card over USB. Build: official 1.50 → 6 appendages → 105 edits →
  their own 23 → version → CRC; an auto-verifier of 29 checks (wl_merge/wl_verify).
- NP3 from the card: their v1.5 — the FILM page reads `\NIKON\CUSTOMPC\*.NP3`, auto-import
  into the slots C-1..C-9; the NP3 must carry a 578-B curve; the firmware takes from the NP3 only
  the curve + global saturation. [EXT]
- Holes/entries: the last 4096 B of the module are zeros (VA 0x1211F238) — stub parking without
  changing the length; the module entry 0xBC88 is ARM code and is NOT called
  by the loader (hang the hooks on real paths); the menu is a compiled finite-state machine,
  new items without code do not happen.

**Transfer to the Z50:** the "bare module" contract already works on our side (EG rebuild + CRC16);
the EG16xx?? name sets the visible version. The Z5APP model = a ready design of "modding without flashing":
one resident EG with hooks + `Z50APP.BIN` on the card (see §5, §8). The 135 Mbit/s ceiling —
the upper bound for our OG rows (180 Mbit/s already lives on ours, which means our encoder is
not hard-wired Level 5.0 or the level is a different one — our fact is stronger than their theory). [OUR-CAM here]

## 3. PuzzleFF/zfc-patchkit — Z fc C1.81 (the same EXPEED 6), v2.0 camera-verified

**What they have.** [STATIC]/[EXT] (everything below — with the owner's live camera)
- Mode table 0x10717144, 30×0x1C — the field semantics are confirmed by EXPERIMENTS:
  +0x10 low halfword = the quality mask (bit0=High, bit1=Standard):
  1→3 adds a grey "Standard" to the menu, but a second prohibition (in the UI subsystem) does not let
  one select it; +0x10 high and +0x12 = the rate code (fps/2, for 50/100 −1);
  the 4K/120p/slow-mo rows have mask=1. Mapper `void map(in[3],out)` 0x103543DC
  (group/class/quality → index), entry copier 0x103544C4 (6 callers:
  5 in 0x102A96xx–0x102ABxxx — the capacity/remaining-time calculation), u16
  getter 0x103544E6 → 0x102A9800, value-getter 0x104EE468 → the only consumer
  0x104E55D8 (divides by the rate code to estimate time).
- Bitrates verified with MediaInfo: bitrate-a (1080p Standard: 56/48 and 28/24) and
  bitrate-b (1080p High 84/70 — "a Z30-verified value"; 4K was not touched —
  the control showed honest 131 Mbit/s on stock). File offsets of the patches:
  rec7 max 0x6F721C, rec9 0x6F7254, rec11 0x6F728C etc. (step 0x38 within a pair).
- Durations: slow-mo 3→25 min = 1 u32 @0x102A0470; the 125-min "unlock2" = 84
  constants + threshold 0x1029E088.
- v2.0 architecture: 48 edits — trampolines `LDR.W PC,[PC,#0]` + `.word 0x1218xxxx`
  (Thumb literal), an appendage of 39 276 B at the end of the module (VA 0x1218xxxx), `append_recipe`
  {copy_stock from the stock + write}, `expected_sha256` on every window. The photo-zebra
  gate:
  `cbz r5,reject → nop` (2×2 bytes @0x101765DE/0x1017670A).
- KEY LESSONS (everything verified by them on camera):
  1) **grow-probe**: stock + 64 bytes of zeros at the end, CRC recomputed — the camera accepted it;
  2) **ARM/Thumb trap**: `blx <imm>` in their case calls ARM code (memcpy); when calling
     through a register — Thumb addr|1, ARM addr&~1, otherwise fault+reboot;
  3) **there are no holes in the code** (0 of 76 inter-function paddings ≥64 B) — only the appendage;
  4) **address deltas between models are NOT constants** (Z30→Z fc ≈ −0x29xx, its own
     one for each function) — transfer only by signatures;
  5) video-rot anchors of the Z fc: the tkhd matrix 0x102EB50C, the orientation getter 0x10218AD6,
     the mux config 0x102ECAE2 (Z30: 0x102EDE28/0x1021B5F6/0x102EF402);
  6) Z fc JPEG quantization: 0x115EAC70/0x115EACB0, the quality scaler 0x1012D962.

**Transfer to the Z50 (with a run, see §11):** our table 0x106459CC = the same structure;
our selector 0x103542DC (brief) and the table literal in the code 0x10354408 [OUR-CAM] fall
into the neighborhood of their 0x103543DC/0x103544C4 (the deltas 0x100/0xBC are not constants, exactly as
they warn). For "OG into firmware" their recipe of trampolines + appendage is a ready template
together with our make_og_rows (we edit only data, they edit code as well).

## 3.4 Cross-check of our table 0x106459CC (30 rows, [OUR-CAM], in the debug build)

Fields confirmed: +0x00 u32 capture window (h<<16|w), +0x04 tb, +0x08 dur, +0x0C 0,
+0x10 (rate_code<<16|mask), +0x14 max_bps, +0x18 avg_bps. Rows 0–5 (4K):
window **3216×2160** (the Z50 4K sensor window!), mask=1; rows 6–19 (1080p):
window 1920×1080, mask=3; rows 20–23 (720p): mask=3; rows 24–29 — slow-mo
(capture 120000/100000 tb, output code 0x0F/0x0C = 30p/25p), mask=1.
The bitrate values in THIS build are NOT stock: 4K 180/150 and 72/60 (stock 144/120),
1080p60/50 High 84/70 (stock 56/48), 1080p30–24 High 48/40 (stock 28/24) —
these are the team's past experiments (usbw). Rows 20–23 — stock 720p.
**The meaning of +0x00 as a capture window is an important finding for OG: baking OG in = adding
rows with their own window, not only the bitrate.** [OUR-CAM-structure / HYP-window interpretation]

## 4. Origami-Forever/nikon-z50-3x3-grid — cross-check against our image: MATCHED

- Grid template 6×32 B @0x106627B8; the X counters @+0x0A, Y @+0x16 of entries 0–2;
  stock `03 00` (4×4), patch `02 00` (3×3). Code: literal 0x10355C2C,
  ldr 0x103558DA, add.w 0x103558DC, ldrh 0x103558E0, builder 0x1035580C,
  mode-selection wrapper 0x103559D2. [STATIC]
- CHECK ON OUR IMAGE: all 6 addresses contain the stock `03 00`; the literal
  0x10355C2C = `b8 27 66 10` → 0x106627B8; the entry tags (09000100/09000400/0a000200)
  match their dump. No discrepancies. [OUR-CAM]
- Their "69745c9e…542e49" is the full package Z_50_0260.bin (31 972 272 B), not a module. [EXT]
- Package: header 0x20, catalog, modules, a 768-B XOR mask (the same as nextz5), the CRC16
  of each module BE in the tail. Decode/build/verify tools (nikon_legacy.py).

## 5. WonderLantern z30 / z7 / tylermcm nikon-z7-extensions

- **WL z30 — side-load with fallback (docs/card-loader.md, camera-verified):** a resident EG
  (stock + loader + persistent CJK fonts) + a file on the card `Z30/WL.PATCH`:
  header 24 B {'WLCP', fmt 2, resident-id, link-base, len, CRC32}, segments
  {type u16, flags u16, len u32, body}: 1 TAIL (code, link 0x20000000), 2 RELOCS
  (u32: type in the high nibble 0=ABS32/1=MOVT, offset in 28 bits), 3 EDITS (address,
  length, n_reloc, expected bytes, new bytes, relocs), 4 INIT (a function from the tail, called
  after writing). Flags bit0=REQUIRED: an unknown required ⇒ rejection of the whole file;
  EDITS: code 0x10020000–0x106FFFFF is written via the DRAM alias with a cache sync, main-RAM
  0xC1800000–0xC79FFFFF directly, everything else ⇒ rejection. plan.ram_edit(..., expected,...)
  — a mismatch ⇒ we do not load; on_load(f(info,tail,tail_size)), info = {version, length,
  cross-core cache sync, status, alloc, free} from the pool (their tail lived at 0xC2C70000,
  118 KiB, 120 edits). No card / a corrupt file ⇒ stock; verified with a cold start.
  Loading at startup ~0.5–3 s. [EXT]
- **WL z30 — LUT/live view (docs/lut-liveview-research.md)** — a map of the color
  pipeline (Z30 C1.20; the ISP space 0x2038xxxx — the SAME chip as ours):
  - parameter applier `0x100C93B6(ctx, params)` → per-field writers
    0x1011B812–0x1011E5CE; fields: +0x40/+0x44→0x20382400-2A94; +0x48→0x20382890/2A94;
    +0x5C→6 gammas 0x20383900/3AA0/3C40/3DE0/3F80/4120; +0x60→0x20384D14/4E1C;
    +0x64→65-point 0x20384A74/4C8C; +0x70/74→0x20384FA4; +0x78→257-curves
    0x20385134/533C/5544/574C + 0x20385954; +0x84→0x20385AE4; +0x88→0x203842C0;
    +0x8C-9C→0x203844C8/45D0/46D8/47E0/48E8; +0xA8-B0→36-segment tone 0x20381F90;
    +0xB4/B8→0x20382080; +0xBC→0x20385C80/5D80; +0xC0→0x20381F48.
  - producers: 0x100AA6B2/BE → 0x100AAD52 → 0x100AA084/0x100A94FC; the table storage sb+0x360,
    the validators +0x39A8.
  - **Picture Control selector `0x101B9ABC(index, out_a, out_b, out_c)`**: 29 rows
    (9 standard + 20 creative), table pointers: A@0x117FFF3C (×0x20), B@0x118002DC
    (×0x54), C@0x118005D0; callers 0x101B9E48 (the index from [ctx+0x144]+3; the custom
    path 0x101B9B26) and 0x101C0480 (from [ctx+0x28]+0x23). ROM group tables:
    A0 6×u16, A1 33×u16 Q8, A2 32×6×s16 (a 2×2 Q8 matrix per hue!), A4 25×u16 Q10,
    A6/A7 3×257 u16 (tone → 0x20385544/574C), B0 129, B1 8×33, B2 32×8 s16, B15 4×32,
    B16-B20 2×257. "Monochrome" (row 8) = A2 ones, B2/B5-B14 zeros, gains 1.0
    — this is WHO crushes the color in mono. The WL idea: **swap the table pointers in
    out_a/out_b/out_c AFTER the selector** — the PC dependency is bypassed, CPU = 0.
  - firmware NP3 scanner: the strings `PICCON` 0x1020F358, `B:\NIKON\CUSTOMPC\` 0x1020F364,
    versions 0100/0200/0210/0300 @0x1020E21C–0x1020EE9C, limits 30 files/1000 entries;
    the settings slot 0x248 B, IDs 0x900–0x911.
  - the IPU has a 6-bank LUT unit: the unit table 0x1068B2C0 (42), unit 31 MMIO
    0x20100A40, config +0xB0+8i {length, pointer}, LUT-RAM 0x24000000/2000/4000/
    1000/3000/5000, up to 1024×u16 per bank, 3 channels independently — there are no hardware
    3D grids, but 3×1D per channel exists (used by the generic service, not the LV path).
- **WL z30 — post-processing (docs/lut-postprocess-research.md)**: a full analysis of the
  retouch pipeline (decode→effect→codec→save as a copy): messages
  0x04160004/0x0416000C, dispatcher 0x10347B04 → handler 0x10344828, effect
  settings 0x1038F64A (table 0x115CD6CC), worker task 0x100CC910, the effect
  function (mono family) 0x1025FB8E; the image descriptor: +0 format
  (1≈4:2:2, 2≈4:2:0), +2/+4 stride, +0xA/0xC w/h, +0x14/+0x18 plane bases,
  chroma = base + 2*(x>>1) + stride*y. A 17³ LUT = 29 KiB, 33³ = 211 KiB; a frame
  of 5568×3712 RGB888 ≈ 59 MiB.
- **WL z7 v2.0**: the same side-load scheme (EG161080.BIN ABI-4 + Z7APP.BIN + Z7MENU.DAT,
  a fallback if Z7APP.BIN is not readable), camera-verified. **tylermcm z7-extensions**:
  a mass of reports (grids, shutter curtains, zebra), pixel-shift merge on the host (fixing
  banding: fractional shifts + brightness alignment by patches) — useful for
  pixel-shift post-processing.

**Transfer to the Z50:** the Z30 0x2038xxxx map is confirmed in OUR image by a signature
run (§11): the literal pools 0x10112C24–0x10112C7C and 0x1011307C–0x101130B4
contain almost all their addresses + 0x20380B64 (our "block B"!), 0x20380D00, 0x203820D8,
0x20381DF8, 0x20381378, 0x203809B4, 0x2038278C, 0x20382544, 0x20382688, 0x203848E8,
0x20384B80, 0x20384FA4. [OUR-CAM] Which means: (a) the "swap tables after the PC selector"
approach ports to the Z50 through our hook 0x100E271E/0x100E279A — the points are the same (the 0x1011xxxx
pools are the writers on the Z50); (b) for the problem "Monochrome crushes color" the right layer is
the PC selector + its out-pointers (on the Z50, find by the signature of the 29-row index);
(c) 0x20380B64 — there is now an xref: the code at 0x1011307C-0x101130B4.

## 6. NP3/LUT repositories (Picture Control formats)

- **NP3 format (Flexible Color '0310')** — NOT a 3D-LUT container: the parametrics =
  a 17-point cubic spline luminance curve, global saturation, an 8-color
  Color Blender, 3-band Color Grading (shadows/mids/highlights) + sharpness/clarity.
  [EXT, YCX81/RdWing — with NX Studio measurements]. The file onto the card: `NIKON/CUSTOMPC/
  PICCON01.NP3..PICCON99.NP3`, the import "Picture Control management → load".
  Flexible Color support: Z8 C3.00+, Z6III, Zf 2.0+, Z50II, Z5II. **Z50-1 and Z30
  take from NP3 ONLY the curve** (our brief) or only the parameters (the Z30 experience below).
- **Slot format (Z30, camera-verified, 1dlut-z30-filters)**: a payload of 614 B =
  a 46-B header ('NCP\0', version, a name ≤19 ASCII) + 200 B (20 entries with ids 0x03–0x16:
  sharpness/clarity/saturation etc.) + 72 B of control points (7 x,y pairs) +
  a 512-B curve (256×u16, **big-endian**) + a 4-B terminator. PTP opcodes:
  `0x90CC` GetPictCtrlData(slot), `0x90CD` SetPictCtrlData(slot, 614 B),
  `0x90CE` DelCstPicCtrl(slot) — direct writing into C1–C9 over USB, byte-for-byte
  verification by reading. [EXT]
- ⚠ **Negative result (Z30, important for the owner)**: NP3 import from the card
  PUTS ONLY 36 B OF PARAMETERS INTO THE SLOT (2 status + 20 name + 14 …) — **the curve
  is discarded by the import path**; an NP3 with a curve imports "successfully", but the slot
  is empty, and "adjusting" the slot in the menu hangs the camera and the slot gets deleted. The only
  reliable channel for the curve into the C slots is PTP 0x90CD. [EXT]
- **RdWing/nikon-lut-to-np3**: a browser fitter .cube→NP3 (a joint fit of the
  curve+Blender+Grading+saturation to the NX response model; the model is 59 MB,
  the normalization constant +1.207630378 EV, the Flexible Color TRC is compensated);
  non-matching LUTs are honestly discarded. **YCX81/lut-to-np3**: a single-file
  offline tool, 39 built-in MIT presets, reverse-engineering a 17³ LUT from NEF/JPG,
  the Standard/ZeroFC base (BT.601 chroma 1/0.799≈1.252×), two-layer blending
  of .cube/.NP3. **MJ-best/np3-lab**: a card manager for NP3 (import/export/rename,
  PICCON numbering), a Flexible editor (a curve ≤20 points; NP3 format: the curve
  overwrites the contrast/highlights/shadows/white-black levels), verified on Zf 3.01.
- **What is portable to our LUTLAB:** (1) the target form = "a 257×u16 curve + parameters"
  for the Z50-1 (matches our brief); (2) the delivery channel — either NP3 from the card for
  the parameters (the curve may get lost — must be checked on the Z50; on the Z30 it is lost!),
  or PTP 0x90CD; (3) in OUR image the NP3 scanner IS PRESENT: the strings `PICCON` @0x101E943C,
  `B:\NIKON\CUSTOMPC\` @0x101E9448 and 0x101E9894 (two paths = scanner and import),
  `NP3` @0x101E8F90/0x101E9438/0x104B1AF6, `NCP` @0x101E8700, version strings
  '0100'/'0200'/'0210' @0x101E8B00… [OUR-CAM]. ⇒ the Z50 has the same mechanism as the Z30:
  "LUTs visible from Picture Control, unlimited from a flash drive" is implemented as an NP3/curve
  generator (our LUTLAB) + import into C1–C9 via the stock menu; the limit is not 9 slots, but
  30 files per scan (Z30) — to be confirmed on the Z50. Full color (3D) does not fit into PC —
  only via our LUTLAB hooks into the ISP (see §5).

## 7. papepopa/d7200fw — bitrate table, co64, PTP 0x90D0

- HQ 64 Mbit/s (max/avg 64/60) — a slot-for-slot port of Nikon-Patch. **co64 v2b**
  (camera-proven): clips >4 GiB on exFAT get 64-bit chunk-offsets in MOV;
  co64 v2a had a write bug (it corrupts clips >4 GiB, confirmed by the camera) —
  the lesson: fix both the clip index and the offset records. **xl**: extended
  "clip index size + clip lengths" tables → up to 9:00:00 per clip. The FAT32-guard stays.
  [STATIC]/[EXT]
- **debugbridge** (camera-verified v2): a read-only RAM-peek as a vendor PTP opcode
  `0x90D0` (2×u32 parameters: address, length ≤0x7FFF4), the hook — the "OperationNotSupported"
  POINT of the PTP executor (on the D7200 the fall-through @0x901057f8): an unknown opcode → our handler,
  otherwise the stock 0x2005. Outside the range 0x10000000–0x27FFFFFF ⇒ Invalid_Parameter.
  Works over USB and over Wi-Fi/PTP-IP; risk: reading a faulting address hangs the PTP task
  until the battery is pulled out. [EXT]
- **Transfer to the Z50:** co64 — relevant for OG (3840×2560@180 Mbit/s = 4 GiB in ~3 min):
  we look in the EG for the MOV writer (the tkhd/stco context from the §3.4 video-rot anchors) and the point
  where the chunk offset is written. The PTP 0x9xxx-peek — a model for our bridge: our FEE2/FEE3 (WinUSB)
  is more powerful (writes!), but the 0x90D0-style goes through the STOCK PTP stack without driver substitution
  and over Wi-Fi; on the Z50 we look for the "unknown opcode" point of the PTP executor via the opcode dispatcher
  (opcodes as u16 comparands: a raw scan gives noise of 125/64/81/373/867 occurrences —
  a disasm filter is needed). [OUR-CAM-noise / HYP-method]

## 8. South-Bridge/z8-single-point-subject-detection — a hole as a storage

- Patch (Z8 C3.11, camera-verified): single-point AF enables the existing detection
  engine; **the checkbox persistence — "an unused aligned gap inside the stock
  settings block"** (group 0x12, block 0xA03D5BFFC, stride 0x2D0, several
  bank copies): the AF mask moves into the gap, the stock save/restore carries it through
  power-off/sleep. Writing markers into the gap survives battery pulling.
  No flash driver of their own. [EXT]
- The hole-search method (from their docs): in the RAM copy of the settings block look for
  aligned areas that (a) are not touched by the defaults filler, (b) survive
  a restart, (c) are read by nothing (no xref pointers). The technique is borrowed
  from NikonFirmwarePatch (§9).
- **Transfer to the Z50:** the same block structures exist on the E6; we look for the block
  descriptor (group/id/stride) and the gap on ours; we put the LUT-slot/OG-flag
  config there — "settings survive a reboot without own flash". Rank: A for the LUTLAB config. [HYP-method]

## 9. XinmiaoZhao/NikonFirmwarePatch (Z8) + Anasshlaibi/nikon-zr-opengate-lab (ZR)

- **Z8 (EXPEED 7) v0.5.1** [STATIC]: N-RAW 12-bit 3:2 as a separate "file type": 8.3K 30p
  (active 8256×5504, coded 8268×5512, full readout), 4.1K 120→24p (a direct
  readout of 4128×2752) and 4.1K 30p (a 2:1 oversample from full); N-RAW tiers High/Fine/
  Normal/Basic = a 3.0/2.0/1.5/1.0 bit-per-pixel budget; ProRes HQ/422/LT/Proxy; H.265
  5 levels; a Log menu (N-Log/BT.2020, S-Log3, Log3G10 with matrices from measurements);
  SDR HEIF; photo crops 4:3/2.39:1/65:24; pixel-shift stitching in camera; C15/C30
  precapture. The 65³ F-LUT .cube — for post. The thermal/AF side effects are described.
- **ZR (EXPEED 7, lab, EMULATOR-ONLY)** [STATIC]: the sensor envelope is proven from the metadata
  of real R3Ds: the NCTG tag 0x0200001b = `[6, 6064, 4040, 6064, 3416, 0, 312]` —
  the full window 6064×4040 (3:2), 16:9 cuts off 312 rows top/bottom. I.e. the sensor
  window is described by **a mode table of the form {mode, W, H, active W, active H,
  ?, cropped rows}** + a sensor register write function. Their framework:
  `sensor_mode_table_ptr` (ZR C1.10: 0x4125AEF8), `sensor_write_reg_fn` (0x4136ACDC),
  a 144-B FxCaptureProfile, the `.wlm` card module Fenestra (37 chunks, a buffered
  single-mode config of 18 880 B), an NRAW ring budget of 7 763 456 B/frame.
- **Transfer to the Z50:** our live recipe (OGT1 0xD0395EC0, D0A0 7→1, start 26,
  ch 2640) = the run-time analogue of their "sensor mode entry". To bake OG into the firmware:
  (a) find in the EG the sensor mode table (signature: {window W×H} pairs, next to
  the code writing the 0xD0395xxx literals) and add an entry; (b) or keep
  the OG data patches in data (rows of the 0x106459CC table, the window field +0x00 — see §3.4)
  + a hook on mode selection. Wider than 3840 via the H.264 path will NOT work: resize 4000
  columns / IMP 3976 / encoder ≥2688 rows — "100% of the matrix" on the Z50 is realistic
  only as RAW (the ring from §1) or as crop+scale (our current OG). [HYP]

## 10. WonderLantern/z63-qemu, zr-qemu, abaeyens/qemu-expeed

- **abaeyens/qemu-expeed** [STATIC]: a ready EXPEED 6 model for QEMU (GPL-2.0+):
  `qemu/expeed6_h264.c` — the encoder @0x24070000 (SIZE 0x1000; CMD 0xC00, IRQ_EN 0xC24,
  STATUS 0xC28, ACK 0xC30, ENABLE 0x454, ST_SYNC 0x80, GIC IRQ 110; an optional
  soft-encode in access units via the EXPEED_H264_ENCODE env); 30+ more models:
  iip/ipu/raw (fe_model/fe_regs — the sensor front-end), sflt, mipu, mvd, jpeg,
  idmac/hdmac/xdmac/lli, dafi, disp, hdmi, sd, audio, dsp, sysctl, timer…
  ~13.5 thousand lines of C + demo programs (doom, z6ii bare-metal). Exactly our chip.
- **WonderLantern/z63-qemu** [STATIC]: 57 patches on QEMU 10.2.4 → the `nikon-z63` machine
  (EXPEED 7: an RTOS on 3×A53 + Linux on the 4th one; an STM32F4 MCU model alongside, buttons/clock/
  top LCD via a real frame-link). GUI up to the menu, touch/pinch, live view from
  a Bayer file, JPEG onto an emulated CFexpress. z63ui — a desktop wrapper.
- **WonderLantern/zr-qemu** [STATIC]: the ZR (EXPEED 7 AArch64) — a "debug-assisted" model:
  a host peer substitutes the sensor (Bayer input, receiving gates/rings from the guest, NV12/NV16
  output), full ownership of the guest descriptor banks ("the last full bank"),
  documented service events, recording qualifications,
  shared-memory protocols per firmware versions (shared138/144/146/221/441).
- **Transfer to our Z50 emulator:** take from abaeyens the expeed6_h264.c (registers/IRQ
  already reconciled with the real Z6II behavior), fe_model/raw + iip + sflt + disp for
  the "sensor→ISP→(H.264/MOV)" pipeline, from z63 — the MCU-peer approach and "buttons via the MCU",
  from zr — the host-assisted sensor peer and the bank ownership (this is exactly how to
  run "OG config → encoder → MOV" without a camera). TCG tracing plugins — in
  z63-tools. Rank: A for the emulator. [STATIC]

## 11. Signature transfer: a run on our image (the script src/sig_scan.py)

A scan of u32 literals and strings in `EG1630WO.BIN` (base 0x10020000):
- Mode table 0x106459CC: a literal in code @**0x10354408** [OUR-CAM] (Z fc: the mapper
  0x103543DC, the accessor 0x103544C4 — our neighbors with the deltas 0xBC/0x100).
- Grid template 0x106627B8: literal @**0x10355C2C** [OUR-CAM] (= their data, §4).
- **The Z30 ISP map transfers whole**: pool A `0x10112C24–0x10112C7C`:
  0x20381378, 0x203809B4, 0x2038278C, 0x20382544, **0x20382400**, 0x20382688,
  0x20382A94, 0x20382890, **0x20380B00** (the G matrix, our hook), 0x20384120,
  0x20383AA0, 0x20383900, 0x20383DE0, 0x20383C40, 0x20383F80, **0x203842C0**,
  0x203848E8, **0x203844C8**, 0x203845D0, 0x203846D8, 0x203847E0, 0x20384C8C,
  **0x20384A74**; pool B `0x1011307C–0x101130B4`: 0x20384B80, **0x20380B64**
  (our unanalyzed "block B" — there is now an xref!), 0x20384E1C, 0x20384D14,
  0x20384FA4, 0x2038574C, 0x2038533C, 0x20385134, 0x20385544, 0x20385954,
  0x20381DF8, 0x20385AE4, 0x20380D00, 0x203820D8. In total, 192 unique
  0x2038xxxx ISP literals in the image. [OUR-CAM] Bold — the addresses known on the Z30/ours.
- Z50 NP3 scanner [OUR-CAM]: `PICCON` @0x101E943C, `B:\NIKON\CUSTOMPC\` @0x101E9448 and
  @0x101E9894, `NP3` @0x101E8F90/0x101E9438/0x104B1AF6, `NCP` @0x101E8700,
  versions '0210'/'0200' @0x101E8B00/0x101E8B08 (cf. Z30 0x1020E21C–EE9C).
- Table entries by the known (h<<16|w, tb, dur, 0) pairs are found exactly at
  0x10645A74/A90 (1080p60) and 0x10645BFC/C18 (720p60) — the 0x1C layout is confirmed.
  The 4K rows do not match (3840×2160), because the Z50 window = **3216×2160** (§3.4).
- The 29:59 limit: **there are NO 1 799 000 constants in the EG Z50** (on the Z5/Z fc — 84
  of them) — the mechanics is different; candidates: 180000×15, 1500000×3 — they require
  a disasm check. [OUR-CAM-negative]
- PTP opcodes by a u16 scan: 0x90CC×125, 0x90CD×64, 0x90CE×81, 0x90D0×373, 0x9FF0×867 —
  noise without disasm; the conclusion is only indirect (the PICCON strings confirm the presence
  of a PC-PTP subsystem). [OUR-CAM-noise]
- The scalar values of the OG recipe (26/2640/3976/2652/2560/4000/3840) in code — hundreds
  of false hits; for "baking in" the right path is not literals, but the window table fields
  (+0x00, §3.4) and the mode-selection hook. [HYP]

**Conclusion on the method:** the "same chip" address transfer works at the ISP DATA
level (0x2038xxxx — hardware) and at the row level; the code addresses transfer only
by signatures with a local search in the neighborhood (the deltas 0x100…0xBC at the selector,
not constants between functions) — exactly as PuzzleFF warns.

---

## 12. The "integration candidates" table

| # | Candidate | Source | Where | Rank | Evidence |
|---|---|---|---|---|---|
| 1 | Swapping the PC tables after the PC selector (solves "Monochrome crushes color") | WL z30 §5 | LUTLAB firmware (a hook next to our 0x100E271E/0x100E279A; the writer pools 0x10112C24/0x1011307C) | **A** | [EXT at WL]+[OUR-CAM pools here] |
| 2 | The xref of "block B" 0x20380B64 → code 0x1011307C–0x101130B4 | our scan | LUTLAB (analyze block B) | **A** | [OUR-CAM] |
| 3 | The 3×3 grid: 12 B + CRC across 6 addresses (0x106627C2…0E) | Origami §4 | firmware (ready to build) | **A** | [OUR-CAM]+[EXT camera-verified] |
| 4 | An NP3 generator + C1–C9 import from the card; check whether the Z50 loses the curve on import (on the Z30 it loses it!) | §6 | the LUTLAB application | **A** | [EXT]+[OUR-CAM scanner strings] |
| 5 | A WL.PATCH-style side-load (EDITS with expected + INIT, fallback to stock) for risk-free OG+LUT | WL z30 §5 / Z5APP §2 | firmware+card | **A** | [EXT camera-verified ×3 projects] |
| 6 | OG into firmware: rows of the 0x106459CC table with the window field +0x00 (the 4K window is 3216×2160 — so the field is live) | §3.4 | firmware (after S150) | **B** | [OUR-CAM-structure] |
| 7 | The encoder model 0x24070000 + fe/iip/sflt/disp for our QEMU | abaeyens §10 | emulator | **A** | [STATIC] |
| 8 | Trampolines + an appendage at the end of the module (grow-probe: +64 B accepted by the camera) | zfc §3 | firmware | **B** | [EXT camera-verified] |
| 9 | A hole in the settings block for the LUT/OG config (persistence without own flash) | §8 | firmware/LUTLAB | **B** | [EXT camera-verified Z8] |
| 10 | co64 (64-bit chunk offsets >4 GiB) for long OG recording | d7200 §7 | firmware | **B** | [EXT camera-verified D7200] |
| 11 | PTP 0x9xxx RAM-peek via the stock stack (no driver substitution, over Wi-Fi) as a second diagnostics channel to our FEE2/FEE3 | §7 | tools | **C** | [EXT camera-verified D7200] |
| 12 | 1080p RAW video via the stock DMA ring (looking for an analogue of the PREVIEW block) | z7ii §1 | research | **C** | [EXT Z7II]+[HYP Z50] |
| 13 | The shutter WAV/zebra/menu tab from the Z5APP/Z72APP plugins | §1/§2 | application (NKA) | **C** | [EXT] |
| 14 | A 900-s exposure (3 getters → movs r0,#1) — a pattern, the addresses to be looked for on ours | nextz5 §2 | firmware | **C** | [EXT logic/not confirmed by them] |

## 13. What does NOT transfer / traps
- The Z8/ZR addresses (EXPEED 7, AArch64) — concepts only. [STATIC]
- A blind replacement of the 84×1 799 000 ms (Z5) — crashes recording; on the Z50 these constants do not even exist. [EXT/VERIFIED]
- Run-time writes to the bitrate table on the Z5 = death (VTEST works on ours — do not transfer their fear). [EXT/HYP]
- `blx <imm>` can call ARM code — check the mode before registering calls. [EXT]
- There are no holes in the code — only an appendage at the end of the module. [EXT]
- NP3 import from the card can discard the curve (a Z30 fact; check on the Z50 before the LUTLAB release). [EXT]

## Assistant files
- [`b2-nikon-deep/REPORT-RU.md`](../../../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/b2-nikon-deep/REPORT-RU.md) (this one), [`b2-nikon-deep/INTERIM-RU.md`](../../../collection/workspace-archive/isledovania/2026-12-03-round2-lut-opengate/b2-nikon-deep/INTERIM-RU.md)
- `b2-nikon-deep/src/sig_scan.py`, `b2-nikon-deep/out/sig_scan_report.json`
- Locally: `<tmp>\z50-r2\img\EG1630WO.BIN`, clones `<tmp>\z50-r2\dl\`

## Provenance

- `<workspace>` — the research workspace [`Z:\proshivka`](../../../collection/README.md) (not included in the repository); `<tmp>` — the workstation temporary directory `C:\tmp`.
