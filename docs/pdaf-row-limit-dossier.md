# 29. Dossier: where the ISP PDAF-row correction limit is set (a summary for another AI)

[Русская версия](pdaf-row-limit-dossier.ru.md)

> Archival document. Original: [`Z:\proshivka\mv10\docs\29-PDAF-ROW-LIMIT-DOSSIER-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/29-PDAF-ROW-LIMIT-DOSSIER-RU.md), 2026-11-20.

Date: 2026-11-20 (early morning). Answers question No. 1 of doc 28 «[28-ITOG-20-11-I-VOPROSY-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/28-ITOG-20-11-I-VOPROSY-RU.md)»
(document not included in the repository).
It brings together: doc 24 §3 «[24-GITHUB-EMULATOR-OPENGATE-S161-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/24-GITHUB-EMULATOR-OPENGATE-S161-RU.md)», doc 25
«[25-OPEN-GATE-TALL-CLEAN-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/25-OPEN-GATE-TALL-CLEAN-RU.md)» (neither is included in the repository),
the Ghidra atlas of stock C2.60 (`emulator/reports/eg-atlas/57e834fac8f9.sqlite`), sedirk's Z6
write-ups,
the Socionext IQ SDK (`sources/m10v_ca7_rtos`), z6-qemu/z30-qemu/qemu-expeed, Nikon/Sony patents.
Tags: **[CAM]** confirmed on the camera, **[STATIC]** static analysis (atlas/disassembly), **[UNI]** Unicorn, **[QEMU]** executed in QEMU, **[CALC]** calculation, **[HYP]** hypothesis, **[DOC]** external source (third-party write-ups/documentation). Forms **[X: …]** — the same tag with a clarification of the source, **[X+Y]** / **[X + Y]** — facts of both types at once; all addresses are from the stock C2.60 image unless stated otherwise.

---

## 0. How to use this dossier

**The current order: §10.5 first, and doc 34 «[34-OPEN-GATE-PDAF-AUDIT-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/34-OPEN-GATE-PDAF-AUDIT-RU.md)» (document not
included in the repository).**
§1, §4.3, §6, §10 and §10.3 keep their historical hypotheses: the conclusion about the
3780/88 scale, the confirmation of H2 and the mandatory binding of coverage to the setup moment are withdrawn.
The check below confirms the choice of group 1, but not its connection with the phase band.
Register fields must not be interpreted as heights on a single numeric coincidence alone.

The historical order before §10.5: §1 → §6 hypotheses → §7 point instructions
(A offline → B read → C live probes). Do not repeat the withdrawn H2 checks. Flash nothing: everything is read-only or
RAM, roll back to record stop. The fuses — §7-E.

## 1. A refined problem statement and the "limit ruler" (fresh conclusion, the most important)

Band observations (all [CAM], docs 12/25):

| Window start s | Phase rows (window) | Sensor (≈) | Corrected? |
|---|---|---|---|
| 2 (stock OG) | 3451.5 and 3463 | 3453.5 / 3465 | **NO** (band 2364–2375 in 3840×2560) |
| 2 | 3439.5 | 3441.5 | yes (no third band above) |
| 14 | 3439.5 and 3451 | 3453.5 / 3465 | **NO** (DSC_0281, rows 2363–2368) |
| 26 (the recipe) | 3427.5 and 3439 | 3453.5 / 3465 | **YES** (DSC_0282/0283, no band) |
| stock 4K (s=308) | — | all up to 3465 | yes (stock 4K gives no band) |

The contradiction to keep in mind: **3441.5 is always corrected; 3453.5/3465 are corrected at
s=26 but not at s=2/14; in stock 4K (s=308) they are corrected.** So the limit is NOT "from the
window start" (otherwise at s=2 window row 3439.5 would be corrected, and at s=14 — not; the
opposite is observed) and NOT "absolute in sensor coordinates" (otherwise s=26 would not have
saved us, and stock 4K would contradict it). The only model explaining all five
rows: **the correction coverage is computed/latched at the moment the mode is set up, with the
window parameters in effect AT THAT MOMENT** (probably on mode entry / list generation — and the
native OG mode lives with start 26, hence "the list is computed for start 26", doc 25 §3.3: coverage ≈ down to sensor 3465 at s=26;
at s=2 the last rows fall outside the coverage, at s=14 — right at the edge). The `c2.py --start` edits
change the window AFTER the coverage has been latched.
Geometry: NEF phase rows 285..3441 step 12 (264 rows), NEF→sensor shift ≈24 → sensor ≈309..3465;
**264 = 3 × 88** — a coincidence with the number 88 in the PixelMappingServ group table (see §4) is hardly accidental [CALC].

## 2. What is already excluded (do not spend time on it)

- The block `0x20068000..0x2006A000`: in the stock-4K ↔ OG diff there is no vertical-range register [CAM: doc 12 §12.10].
- The numbers 3456/3455/3457/288/287/1728/432/144/3444/3458/3468/3470 in two recording snapshots — no matches [CAM+STATIC, doc 25 §3.1].
- 19 places with the constant 0xD80 in code — all far from the video setup [STATIC].
- S125: the group `0x2006b370` was rejected as the cause of the 7.14-row RIPPLE (a periodic gain pattern) — but as
  the cause of the BAND LIMIT it was not checked (doc 25:249). Do not confuse two different effects.

  ![The 7.14-row ripple on S125: ×30 modulation boost](../images/og-pdaf-band-x30.png)
  *S125, DSC_0138, diagnostics (analysis only): the 20–40-row band with a ×30 modulation boost —
  the ripple shows as regular horizontal stripes [CALC].*
- The hypothesis "exactly 3456 = 288×12" is rejected [CAM]: the limit is 3439.5 < L ≤ 3451.5 and a start of 14 leaves the band.

## 3. Candidate 1: the PdAf engine, block `0x2006B300..0x2006B3FF`

### 3.1 Who writes (atlas of stock C2.60) [STATIC]

All writers of `0x10116336 / 0x10116342 / 0x10116406 / 0x1011643A / 0x10116566` are parts of ONE function
**0x1011630A** (inside it, 8 calls of the register-write wrapper 0x1020673C). It is called by:
- **0x100C725A** (literals 0xC261EB10 ×4, 0xC261EBD4 ×2; movw 0xD00) ← the call sites at 0x100C7408 and 0x100C9740 (0x100C9838);
- **0x100C7408** — IMPORTANT: the literal **0x11368B68** (a table in FLASH — a candidate source of parameters!) and 0xC18DB5C0, 0xC261DCF4, 0xC261E428;
- besides, 0xC261EB10 is touched by **0x100C7AEA** (also holding 0xC261DCC0 ×16 — a large AF configurator) and **0x100C9B88** (5 literals) [STATIC: atlas].
The field layout of structure `0xC261EB6C` (=0xC261EB10+0x5C), which 0x1011643A writes into registers:

| Structure field | Register | Appearance |
|---|---|---|
| +0x04 (16 bit) | 0x2006B34C | number |
| +0x0B/+0x0C | 0x2006B364 | byte + 16 bits in the upper half |
| +0x1A (16 bit) | 0x2006B370 | number |
| +0x2C (16 bit) | 0x2006B384 | number |
| +0x2E..+0x38 | B388/38C/390 | three 10-bit pairs |
| **+0x44/+0x46** | **0x2006B398 = lo \| hi<<11** | **two 11-bit values; in units of 2 rows up to 4094 — "start/size"?** |
| +0x40, +0x48 | B39C, B3BC | words |

The testable prediction H1 [CALC]: if B398 = {start, size} in row pairs, then in stock 4K (window 308..3482,
3174 rows) we expect start≈154, size≈1587; in OG — values matching the native-mode geometry.

### 3.2 The meaning of the registers by the Z6 analogy (sedirk) and Z7II (LORDHanashiro) [CALC/STATIC]

- **0x2006B3E0** = the address of the selected correction-list group (Z6: LV → `0x8d41e400`; the writer 0x100d85a0→0x1010b9d6) [STATIC: in sedirk];
- **0x2006B3E8/0x2006B3EC** = buffer+row stride (Z6: 0x8c8c3400 / **0x3000**); **0x2006B3F4/0x2006B3F8** = buffer+stride (0x8cec6400 / **0x2400**) — two pairs of "where to write the PDAF data"; the stride = the AF buffer row;
- **0x2006B3C4/0x2006B3C8** = the addresses of the AF banks (0x893bbc00/0x8965ee00/0x89902000);
- **0x2006B3C0** = the mode word (Z6: 1010b4d2 reads it before the command; Z7II: the node `readout_software_words` VERIFIED); **0x2006B3FC** = the format word (`readout_format_word`, Z7II VERIFIED);
- four signed 10-bit slots **B384/B388/B38C/B390** — from setup 0x29c (Z6: computation 0x10114136 → packing 0x100bed06→0x100d8582→0x1010b8aa);
- in z6-qemu the whole range 0x2006B310..B3FC is saved as `capture_filter2_config` (only B3C0 is read) — a live reference map for the emulator: `sources/z6-qemu-ref/nikon-z6.c` (lines ~1917–1923).

### 3.3 A ready lever for a live probe: the S144 hook at 0x1011643A [STATIC]

In the third-party build S144 at the entry of 0x1011643A there is `nop; ldr.w pc,[pc]` → 0x11E1594D: with PRM1 armed and
1 ≤ `P+0xA10` ≤ 8 it copies 0x80 bytes of the structure into `0xD038CB00` (P+0xB00), writes records `P+0xA14`
{u16 offset, u16 size 1/2/4, u32 value}, counts hits `P+0xA0C` and executes the original function.
In the project's live scripts (`apps/live/*.py`) this hook has NOT been used yet — implement it following the pattern
of `--start`/`--pyr` in `c2.py` (ops `('prm', 0xA10, …)`/`('prm', 0xA14, …)`). Any structure field can be changed
by a single record with a roll-back to stop.

## 4. Candidate 2: PixelMappingServ — the list generator/builder

### 4.1 The Z6 chain (sedirk; verified by us against the atlas — matches Z50) [STATIC]

```
data catalogue (Z6 0xc1880c78; ours: NVRAM descriptors 0xC1889338, 60×28 B; item read 0x101DB166(id,&slot))
  └ source: item 0x31 (Z6) / 0x32 (Z50) — THREE segments +0x80 / +0x13F80 / +0x4FC80
  └ parameters: item 0x26 (Z6) / 0x23 (Z50) +0x14, type 2
generator 0x10250e28 (Z6) / 0x1025BEC0 (Z50): y = p/6064 (Z6, full raster) / p/5600 (Z50);
  point pairs are encoded together; ENDM marker
builder 0x100bc118 (Z6): output 7 groups × 0x39000 (456×512 B); each group = 3 streams × 104 sublists;
  sublist terminator 0xFFFFFFFF; interleaving "every 8 rows"
group selection by the request-mode byte: LV (mode 3) → group 6; stills (0/1) → group 0
handover to hardware: the address of the selected group → register 0x2006B3E0 (see §3.2)
```
The Y boundaries of the groups (Z6, factory table, `verify_list_generator.py:59`): **104, 88, 88, 56, 88, 72, 104** sublists;
a point with y outside the group boundary is filtered out AT THE GENERATION STAGE. For Z50 the group table is `.data 0xC18E8898`
(image 0x11DF5EAC), 8 B per group: {0,0,5600,**88**} for groups 0,3,5,6,7 and {0,8,5600,**80**} for 1,2,4;
five generator passes (bytes +9/+0xA = 0/0, 3/1, 6/2, 0xC/4, 0x12/6) write five sections of the output
(+0, +0x1C560, +0x354C0, +0x5D540, +0x855C0). The units of y are UNKNOWN [HYP]: 264 phase rows = 3×88 suggests
"y = the index in the source/triple", but there is no direct proof — it is settled by parsing the data (§7-A).

### 4.2 The data is ALREADY on disk — parse offline, the camera is not needed [CAM: snapshot]

NVRAM snapshots from `evidence/camera/SAPP-RESUME-R13-2026-11-18/emu-inputs/nvram/`:

| Item | Buffer (RAM) | Size | Where in the captured files |
|---|---|---|---|
| 0x32 (source, 3 segments) | 0xC9975CFC | 0x57F00 (360 192 B) | `nvram-item-2a-c996effc.bin` + 0x6D00 (parent 0x2A: 0xC996EFFC, 0x9FFFC) |
| 0x23 (parameters, +0x14 type 2) | 0xC9960200 | 0x300 (768 B) | `nvram-item-11-c994f000.bin` + 0x11200 (parent 0x11: 0xC994F000, 0x1FFFC) |
| 0x0C (output list, 0xDFFF8 B) | **0x80660000** | 917 496 B | NOT captured; the probe will not read it (the 0xC18..0xD0 filter in `pdaf_range_probe.py:74`); a separate probe FEE2 read of 0x200 B is possible (careful, unknown region) |

For Z6 the side item 0xB "calibration" is 0x25FFF8 B @0x80400000 with an ENDM marker — for Z50 the analogue was not
looked for in the descriptors (check the whole 0xC1889338 list).

### 4.3 RESULTS of the offline parsing of 20.11 (script `tmp/parse_pdaf_032.py`, data of §4.2) [CAM: snapshot + CALC]

Item **0x32** (0x57F00 B) is almost empty — about 300 non-zero bytes:
- header: magic **`justAFad`** (0x41466164/…, LE), +0x10 = 3 (type?), +0x14 = 0x6C0 (1728), +0x18 = 0xC0 (192), +0x1C..0x24 = 35,35,35;
- six islands: `+0x80`(36 B), `+0x6AC4`(48), `+0xD508`(32), `+0x13F80`(52), `+0x21404`(76), `+0x2E888`(60); segment C (+0x4FC80) is empty;
- segment A: count=8, records (u16 pos, u16 val): (0x20CF,0)(0xDD2D,0)(0xEC5F,0)(0xBA16,1)(0xD788,1)(0xFE78,2)(0xCBC4,6)(0x71D41,0) → in the p=y·5600+x coordinates: **y = 1,10,10,8,9,11,9,83** — all in the 0..83 scale!;
- segment B: count=6, pairs (u32 p, u16 val): y = 28,32,40,59,59,60.
- CONCLUSION: about 20 per-unit corrections, and all of them live in a **coarse vertical 0..88 scale** (one unit ≈
  3780/88 ≈ **42.95 window rows**). The full map is NOT stored — it is SYNTHESIZED by the generator from
  the parameters (0x23 + the group table). So the coverage limit is a generator/engine parameter, not unit data.

Item **0x23** (0x300 B):
- five quadruples {**5600**, 4, **5592**, 0} (the generator passes; 5592=5600−8), the last pair {5592, **5**};
- **a ladder of 8 numbers** `+0xC4..+0xE0`: 0x80D,0x80D,0x83A,0x878,0x8EC,0x9CE,0xB8A,0xCF4 = **2061,2061,2106,2168,2284,2510,2954,3316** (ascending; purpose unknown — candidates: limits/boundaries per group, it does not match 88/80 in any simple scale: /24=85.9..138.2; ×1/42.95=48..77.2 units of y);
- the **ENDM** marker at +0x1FC.

THE MAIN ARITHMETIC [CALC]: the rectangle of the groups `{y0=8, y1=80}` (groups 1,2,4) in the 42.95-rows-per-unit scale gives
coverage of **≈ rows 344..3436 of the window** — right at the measured limit (3439.5 < L ≤ 3451.5; the discrepancy
of −3…−15 rows is within the uncertainty of the ±2-row filter edges and the phase-row fitting). If
the video mode gets a group with y1=80 — that is the limit. But for Z6 LV chose group 6 (y1=88, full coverage)
— so the decisive question is: **which group is written into 0x2006B3E0 for Z50 in OG video** (probe §7-B-3: value
b3e0 minus base = group number × 0x39000; plus comparing the contents of the RAM copy of the group table 0xC18E8898).
The model "group {8..80} → L≈3436" also explains start 14 (3439.5 of the window = 3453.5 of the sensor — beyond the edge of 3436+margin),
and start 26 (both rows below 3436). Against: at start 2 the third band (3439.5 of the window) should be visible —
perhaps masked by the ±2-row filter, or the bottom group is still 88. Both variants are closed by the §7 probes.

### 4.4 The "empty correction table" setup 0x29e=1 — a cross-model lead [STATIC/CALC]

For Z6 (C3.80): configuration byte 0x29e (RAM 0xc20aaa66), written by the pair 0x101cb734/0x101cb766; at 0x29e=1
the builder builds only group 0 as an EMPTY list. For Z30 (C1.20) in z30-qemu the liveview fixture calls
**0x101f5210(0x29e, 1)** — the same setup number. In Z50 C2.60 search for: the analogue of the setup-write function
(via the atlas from 0x101f5210-Z30/0x101cb734-Z6 of the "write setup byte" family) and a RAM word of the 0xc20aaa66 class.
This is potentially THE cheapest live experiment: "zero the correction" → if the band spreads over ALL
phase rows (not just the last two) — list correction really works in this pipeline; if nothing changes —
the video pipeline is corrected by another mechanism (→ H1/H4).

## 5. The vendor reference: Socionext IQ DPC (`sources/m10v_ca7_rtos/.../fj/iq/include/`) [STATIC]

- `iq_dpc_tbl.h`: the DEFECT_INFO_REL/ABS formats (address 12/16 bit), DEFECT_ROW_MOVE_REL/ABS, the types
  SINGLE/BEFORE/AFTER/CENTER/ROW_MOVE/END_OF_DATA; the record `T_BF_IQ_DPC_TBL_REL{addr:12,dtype:2,format:2}`;
  **`T_BF_IQ_DPC_TBL_INFO {top_addr,…,pixel_num,sta_x,sta_y,width,lines,field_num}` — the table is anchored
  to the START of the full raw (sta_x/sta_y), "not detection window"**;
- the detection window — separate parameters on top of the global geometry (`iq_calib.h:36-58`, `iq_dpc_detect_info.h`);
- `iq_dpc_custom.h`: a limit of 20000 pixels, 5 tables, odd/even fields; `iq_dpc_line_order.h`: the re-computation
  of the row order at interleaved sampling (an analogue of "row move"/"every 8 rows" of Nikon).
Conclusion [CALC]: at the vendor the defect addressing is ABSOLUTE over the raster, and the range of APPLICATION
is set by separate parameters on top. So at Nikon the limit sits either (a) in the range fields of the engine (H1), or
(b) in the contents/boundaries of the list (H2) — but not in a "re-anchoring to the window".

## 6. Hypotheses (in descending prior probability) and the decisive tests

| # | Hypothesis | Decisive test | Discriminating expectation |
|---|---|---|---|
| **H1** | The limit — the range fields of the PdAf engine (B398 start/size, B370, B39C/B3BC), programmed at mode entry from 0xC261EB6C (+possibly from flash 0x11368B68); OGT1 — our "substituted" mode, the fields remained from the native OG geometry (start 26) | §7-B: diff of the block 0x2006B300 stock-4K ↔ OG during recording; then §7-C a live edit of the field via P+0xA10/A14 on a recording with start 2 | In OG the fields must differ from stock-4K and match the geometry of "start 26/3780"; editing B398 (or the range field found) at start 2 removes/shifts the band 2364–2375 |
| **H2** | The limit — the Y boundaries of the groups in the generator (table 0xC18E8898: 88/80): the map is SYNTHESIZED (§4.3: ~20 unit-data points), and a group with the rectangle {y0=8, y1=80} covers only ≈ down to window row 3436 (42.95 rows/unit × 80) — right at the measured limit | §7-B-3: which VALUE is in 0x2006B3E0 in OG video (group number = (value−base)/0x39000; for Z6 LV took group 6 with y1=88); compare with the RAM copy of the group table 0xC18E8898. Then §7-C: 0x29e=1 "empty table" | If video takes group 1/2/4 ({8..80}) — the limit is explained (3436≈L); the edit — substitute the group with 0/3/5/6/7 ({0..88}) or extend y1 in the RAM copy of the table. The 0x29e discriminator: an empty list → a band over ALL 264 phase rows (an even zebra), not just two |
| **H3** | The limit — a desynchronization of the "row order" (row-move/line-order, an analogue of iq_dpc_line_order) at a non-standard window start | §7-B: reading the pairs B3E8/EC and B3F4/F8 (the strides 0x3000/0x2400 at Z6) in OG vs stock; cross-check with the actual start | The strides/start of the AF buffers are not recomputed at --start → visible in the registers |
| **H4** | The whole bank B300 — "capture filter 2" (z6-qemu), applying the list in a range gated by itself; the B3C0 mode word selects banks | §7-B: the B3C0/B3FC words in OG vs stock | Different mode words; after mapping — the same as H1 |
| H5 | The limit in the contents of the 0x0C output (the generated list already lacks the last rows) | Capture 0x200 B @0x80660000 (careful) or reproduce the generator offline from the 0x32 data and compare | The generated list has no records with y above the limit |

Remark: H1 and H2 do not exclude each other (the engine may have both a range and a truncated list); the goal
of §7 is to determine in 3–4 probes which level answers for the observed and edit it pointwise.

## 7. Point instructions (the order = the priority)

### A. Offline, without the camera (do first)
1. Parsing `nvram-item-2a-c996effc.bin` (+0x6D00, 0x57F00 B): split into 3 segments (+0x80/+0x13F80/+0x4FC80
   from the item start), interpret the words as p → y=p/5600, x=p%5600; print: count, min/max y,
   the y histogram (step 8), whether there are points with y near 3440..3465/units; compare with the "period 12" (the phase rows).
2. Parsing `nvram-item-11-c994f000.bin` +0x11200 (0x300 B, item 0x23): dump the words, search for geometry
   (the numbers 5568/5600/3712/3780/3465/88/80).
3. Atlas/image `z50-eg-stock.bin`: dump 0x200 B at **0x11368B68** (the flash table from 0x100C7408) —
   if this is the per-mode PdAf parameter table, the limit lives there; look for 88/80/104-class numbers and
   the geometry 3780/3465/1729(=3458/2)/154 in it.
4. Atlas: callers of 0x100C7408 and 0x100C9740 upwards (who calls and when — mode entry?); find the Z50 analogue
   of setup write 0x29e (for Z6 0x101cb734/0x101cb766, for Z30 0x101f5210): search by the constant 0x29e (movw
   #0x29E) and by the pair (id,1).
5. Disassemble the function **0x10070878** (the string 'A:\PdAf%03d.bin' 0x10070CE4 [atlas]): this is the file export
   of PDAF data to the card (Z6: length 0x22cc00, ring 0xc2152370, 8×0xc30). If the export is available — it is a way
   to OBTAIN a live list/data from Z50 without FEE2 reads of unknown blocks.

### B. Camera, read-only (the ready probe `apps/live/pdaf_range_probe.py`, never run yet)
1. `python -B apps/live/pdaf_range_probe.py list --last 15` — verify the clips.
2. `snap og --rec` and `snap stock4k --rec` (the default groups ram+sdc): we expect `after_stop_request_tg_lines`
   (question No. 2 of doc 25 §2.3 along the way) and the fields 0xC261EB10.
3. `snap og-pdaf --rec --groups ram pdaf`, then `snap stock4k-pdaf --rec --groups ram pdaf`, then `diff` —
   **the first in history read of 0x2006B300..B3FF on a Z50**; one new block per run (S21/S39!). Look for words
   equal to ~154/1587 (the H1 prediction), 88/80, 0x3000/0x2400 (the strides), the 4K↔OG differences.
4. `snap og-pdafa --groups ram pdafa` (block 0x2006A000, 0x240) — after No. 3, as a separate run.
5. `snap og-nvram --nvram` — the descriptors (remember: the 0x0C buffer will not be read, the filter).
6. Separately, deliberately: a FEE2 read of 0x100 B @0x80660000 (H5) — an unknown region; if the camera hangs —
   the battery (the recovery procedure, doc 02 §8).

### C. Camera, live probes (RAM, roll back to stop; only after B-3)
1. Implement in `c2.py` the ops for P+0xA10/A14 (the S144 hook, §3.3) following the pattern of `--start`.
2. The matrix (one record at a time, start 2, check the band 2364–2375 in `pdaf_rowfix.py --analyze`):
   a) B398 (+0x44/+0x46): size↑ (for example +64 pairs) and/or start; b) B370 (+0x1A); c) B39C/B3BC (+0x40/+0x48);
   d) B384..B390 (the 10-bit pairs). Before editing — write the original values into the journal (from B-3).
3. If the Z50 analogue of setup 0x29e is found — the "empty table" probe (§4.4): we expect an even zebra over all
   phase rows (the H2 discriminator) or no changes (→ H1/H4).
4. Synergy with question No. 7 of doc 28: arm the found field/list in the record-start hook
   (0x1026cf3e/0x1026cfc0, MOVS_RM) and capture at stop — the same pattern "table only during recording"
   already proven on S96 (`--start`), including the rule "do not touch D0A0/menus with PRM1 armed".

### D. What to do with a finding
- If the limit is in the engine fields (H1): in build S150 recompute the field at OG-mode entry (hooking 0x100C7408
  or editing the flash table 0x11368B68) — and Open Gate gets full correction coverage at any start.
- If in the list/groups (H2): edit the group table 0xC18E8898 (the RAM copy) or the generator parameters;
  the fallback — 0x29e=1 (disable the correction entirely) and clean all phase rows in software
  (`pdaf_rowfix.py` already handles the 2 known groups; extend it to 264 rows by the y map).

### E. Fuses
- Do not run `pdaf_start.py` at a high frame rate; do not switch D0A0/menus with PRM1 armed; do not try
  widths >3840; unknown blocks — one per run; on a hang — battery for 10 s, then 1080p (doc 02 §8);
  the camera for the probe must be "clean" (`live-state.json` applied=null, no `c2-hold.json`).

## 8. Side findings for the other questions of doc 28

- **No. 4 (power in the emulator)** — the full qemu-expeed (Z6II) recipe: power strictly on the FRONT of the
  OFF→ON switch (every status file = two blocks: OFF, then ON); the status frame cmd 2/8, class 2, subtype 1, plen 0x7C:
  **+0x04 the main switch, +0x0f the mode dial**; after power-on SIX statuses with the mode byte alternating 01/00/…
  in 12 s steps — "the GUI waits for a CHANGE of status"; power is supplied by a gdb call
  0x10204BDA(0xC1818BE0, 3, payload{1,1,2}); preceded by battery-report cmd 4 sub 3 plen 0x70
  (fields 0x12=68, 0x14=1e, 0x18=ad1b, 0x24=1e, 0x25=04). Source: `sources/abaeyens_qemu-expeed/scripts/emu/{drive_poweron.py,exmcu_replies.py}`, `qemu/z6ii_exmcu.c`.
- **No. 5 (the encoder)** — the full register table of expeed6_h264 (base 0x24070000, IRQ 110): CMD 0xc00 (0x2000 =
  end-of-stream), STATUS 0xc28, ACK 0xc30, IRQ_EN 0xc24, ENABLE 0x454, reset 0x440.0, the table of 64 input
  planes 0x438/0x43c (idx = ((frames/3)&1)*0x20+4*(frames%3)), the stream banks 0x470/0x474 (+0x490) and
  the sizes 0x494/0x49c, **the NAL ring 0x4b0/0x4b4**, the ring sizes 0x4c4/0xc8, the tail 0x4ac, GOP 0xe10,
  **the NAL counter 0xea4**; a ring record is 8 B: [0..3] the LE address, [4..6] the length, [7] type<<3|(len>>24)&7.
  Verify against Z50: whether the offsets/IRQ are the same. Source: `sources/abaeyens_qemu-expeed/qemu/expeed6_h264.c`.
- **No. 6 (live view)** — the z30 fixture `tools/liveview_session.py::start_capture_fixture` (the full list
  of calls up to StartLV 0x10593244 — §4 of the report; start matching Z50 C2.60 from the pair
  disable_standby/battery-report and **0x101f5210(0x29e,1)**); fresh z30-qemu: Z30_TG_VD_TEST,
  Z30_MVD_COMPLETE_TEST, Z30_ISP_SNAPSHOT_TEST, the LCD format 0x300104.
- **No. 1-adjacent**: for Z30 the CMOS readout modes live in the Cortex-M EX-module (STM32F412-like); in the EG there is only
  the mode table 30×0x1C @0x10713154 and the selector 0x1035566C — remember this when searching "who sets the window".
- **No. 2 (pool 34) and No. 3 (the twins)**: no new data; pool 34 — see doc 12; the top twins —
  candidates for reading B3E8/EC-class chroma strides (the same pairs, §3.2).

## 9. Sources

Local: docs 24/25/28; the atlas `emulator/reports/eg-atlas/57e834fac8f9.sqlite`; `apps/live/{pdaf_range_probe,pdaf_start,c2,livecore}.py`;
the snapshots `apps/live/reports/20261120-04*.json`; `tmp/pdaf-rowfix/*`; NVRAM `evidence/camera/SAPP-RESUME-R13-2026-11-18/emu-inputs/nvram/`;
`sources/sedirk_nikon-z-astro-firmware/docs/{LIST_PATH,LIST_GENERATOR,RAW_BUFFER_ROUTES,RAW_TARGET_MAP,01_ASTRO_RAW_AND_CONCENTRIC_RINGS,02_STAR_EATER_AND_DARK_CURRENT}_*.md` + `tools/fw/{verify_list_generator,probe_list_generator}.py`;
`sources/m10v_ca7_rtos/target/cpu_tkernel/basefw/fj/iq/include/iq_dpc_{tbl,custom,line_order}.h`; `sources/z6-qemu-ref/nikon-z6.c`;
`sources/abaeyens_qemu-expeed/{qemu/expeed6_h264.c,qemu/z6ii_exmcu.c,scripts/emu/drive_poweron.py}`;
`sources/WonderLantern_z30-qemu/tools/liveview_session.py`; `sources/LORDHanashiro_nikon-z7ii-research/indexes/nodes.csv`.
External: https://github.com/WonderLantern/z6-qemu ; https://github.com/sedirk/nikon-z-astro-firmware ;
the Nikon patents JP2013243439A/JP6051592B2 (the special-pixel map in NVRAM + per-row correction) and Sony US10009563B2
(the PD pixel addresses; a variant with markers in the stream) — https://patents.google.com/patent/JP2013243439A/en ,
https://patents.google.com/patent/US10009563B2/en ; the methodology of periodic maps: https://www.magiclantern.fm/forum/index.php?topic=16054.0 ,
https://www.fastcinemadng.com/info/mlv/mlv-focus-pixels.html ; RawTherapee PDAF striping (Sony): https://rawtherapee.com/downloads/5.5 .

## 10. The B-3 probe on the camera, 20.11.2026, 15:56–15:59 (S148-USBW, read-only) [CAM]

The camera is clean (applied=null, PRM1 off). Open Gate was selected over USB (OGT1 in REQ, D0A0 7 → 1; ACT = OGT1, TG 3780).
The probe was extended with the `grp` group (the RAM copy of the group table `0xC18E8898`, 0x40 B). The reports:
`apps/live/reports/pdaf-range-{stock4k-pdaf-155636,og-pdaf-155810,og-nvram-155906}.json`. Both recordings: start and stop
`0x2001`; the first read of the block `0x2006B300..B3FF` on the Z50 did not hang the camera.

Results:
- **The group table in RAM = the statics:** the words (x0|y0<<16, w|y1<<16): groups 0,3,5,6,7 = {0,0,5600,88}, groups 1,2,4 =
  {0,8,5600,80}. The helper `0x1025B6FC` takes the group rectangle by the byte `[desc+2]` (x0/y0 from `+0/+2`, y1 from `+6`);
  the generator `0x1025BEC0` calls it five times — it builds several groups at once, the group choice happens later, via B3E0.
- **`0x2006B3E0` = `0x8A88B800` in both stock 4K and Open Gate** (in playback and 1 s into the recording). Open Gate does not
  get its own group/list — the stock-4K list works. The group number is not yet computed: the base of the group buffer is unknown
  (NVRAM item 0x0C lies in `0x80660000`, 0xDFFF8 B — that is a different buffer).
- **No mode-dependent range fields in the B300 block (H1 weakened):** 4K ↔ OG differ only in
  B32C/B330 (`0x290010` → `0x290052`, the lower half 16 → 82, meaning unknown), B374..B37C (0x80 → 0x5B/0x6A — they drift
  in time, they look like gains) and the ping-pong pointers B3C4/B3C8. B398/B39C/B3BC are identical.
- The structure `0xC261EB10`: in the OG recording +0x44/+0x48 change (`0x13`/`0x90110` → `0x2000013`/`0x2090112`) and +0xE4.

The revision of §1 [CALC]: there is no contradiction. At start 14, DSC_0281 shows one group of rows (2363–2368) — that is window row
3451, and 3439.5 is corrected; at start 2, 3439.5 is corrected, 3451.5/3463 are not; at start 26 both (3427.5/3439)
are corrected; in 4K (window 3174) all phase rows are below window row ~3160. All five observations agree with **one limit
in window coordinates: 3439.5 < L < 3451**, common to 4K and OG (the same list, B3E0 identical). The boundary y1 = 80
(80 × 3780/88 ≈ 3436) — within ±1 unit of the scale; y0 = 8 (≈ 344 window rows) coincides with the zone of the upper coloured twins
(≈ window row 240). H2 remains the main one.

The next probe (a RAM write, a separate command from the camera owner is required): in the RAM copy `0xC18E8898` set groups 1, 2, 4
to {0,0,5600,88}, switch D0A0 (a restart of the mode setup; whether the generator `0x1025BEC0` restarts is not checked,
its callers are `0x101487D8`/`0x101488C8`), record OG with start 2 and check the band 2364–2375 and the top. Roll back — power off.

### 10.1 The live edit of the group table (16:04–16:08) [CAM + STATIC]: no effect, the reason is understood

- The control `DSC_0288` (OG, start 2, 4 s) → the RAM edit `0xC18E8898`: groups 1,2,4 = {0,0,5600,88}; D0A0 7 → 1; ACT = OGT1 →
  `DSC_0289`. Both recordings are 3216×2160, start/stop `0x2001`. `pdaf_rowfix.py --analyze`: the band 1984–1993 is **identical**
  (Y RMS max 15,48 / 15,39, U 1,49 / 1,50). `0x2006B3E0` did not change. The table was returned to the original, the camera is alive.
- Why [STATIC]: the list is built **once**. `0x101487D8` takes the NVRAM items 0x32/0x0C/0x23 (`0x101DB166`), allocates
  a buffer (`0x101276EA`), calls the generator `0x1025BEC0`, then `0x101469CA(0x0C, …)` (the destination is not verified — possibly
  a write of item 0x0C). The variant for 0x38/0x37/0x0B — `0x10148618`. A video-size change does not call them.
- Who calls it: `0x101F7AC8(flag)` → 0x101487D8 (flag ≠ 0) or 0x10148618; it is called by the PTP-operation handler
  **0xF038** (`0x10348F5C`, table 0x1138A410: {op, 0, 0, 0, pre 0x10348F27, main 0x10348F5D, post 0x10348F25},
  parameter 1 ∈ {0,1}, otherwise 0x201D). Another path: `0x1020474C` (under lock: 0x10148618, then 0x101487D8), called by
  `0x1015CA10` and `0x10410960`.
- The next step (requires a separate decision): first prove statically that `0x101469CA` does not write the NVRAM flash; then edit
  the table + PTP 0xF038(1) + an OG recording with start 2. An alternative without on-the-fly regeneration: edit the `.data` table in the image
  (0x11DF5EAC, 3 × 8 B) in a build, a boot check in QEMU, flashing only with consent.

### 10.2 Rebuilding the list writes to flash — do NOT call PTP 0xF038 [STATIC + CAM: RAM read]

- After the generator `0x101487D8` calls `0x101469CA(0x0C, ptr, size)` → `0x101DB1AE` → **`0x101DB4E4`**: it writes the new
  pointer/size into the item descriptor (`strd r7,r6,[desc+8]`), assembles the request and under lock (`0x101AAA28/0x101AAA4A`)
  hands it to `0x101DB4CA` → one of the media backends `0x1009AEA4` / `0x1009AF0A` / `0x1009B0A8`.
- The media table (RAM `0xC1888EE0+0xC`, 44 B per bank; read from the camera on 20.11): **bank 0x0C = {0x12CE0000, a copy
  of 0x130C0000, 0xE0000, data 0xDFFF8}** — a separate NOR partition (outside the EG image `0x10020000..`). The same structure
  holds banks 0x0B..0x10 (two copies); banks 0x11/0x12 (items 0x12–0x35, incl. 0x23 and 0x32) — their own partitions `0x132C0000`/`0x132E0000`.
- Conclusion: `0x101487D8` is the service of **recomputation and SAVING** of the pixel-mapping map (the result → the NOR item 0x0C),
  not a load step. My conclusion in §10.1 "the list is built once at load" was an assumption; more likely, at load
  item 0x0C is simply read from NOR. The very fact of a flash write by the backend is not proven by execution, but the risk is sufficient:
  **do NOT call PTP 0xF038 or `0x101487D8`/`0x1020474C` directly on the camera** (it would overwrite the saved unit map).
- What this means for the edit: editing the `.data` group table in the image (0x11DF5EAC) by itself also achieves nothing if
  the generator does not run at load. The next safe step — in QEMU/atlas establish whether `0x1025BEC0` runs at load and where at load
  the buffer `0x2006B3E0` (`0x8A88B800`) comes from: from item 0x0C or from its own builder.

### 10.3 Which group the video takes: group 1 = {y 8..80} — H2 confirmed [CAM: RAM read + STATIC]

- **The group builder = `0x100C6F20`** (the Z6 analogue 0x100BC118). It allocates 0x18F000 B (7 × 0x39000) from pool 0x29, the buffer
  descriptor — a pointer in `0xC261EBE0`; at setup 0x29E = 1 it fills the groups with 0xFFFFFFFF (an empty list, §4.4 — the same number
  at Z50); otherwise it lays the source list out over 7 groups by the table `0xC18DB608` (12 B: type, 0x0B, count, offset in words):
  g0 type0 0x25C8 @0 · g1 type0 0x2148 @0x7158 · g2 type1 0x2148 @0xD530 · g3 type1 0x1418 @0x13908 · g4 type1 0x2148 @0x17550 ·
  g5 type1 0x1418 @0x1D928 · g6 type1 0x25B8 @0x21570. The offsets ×4 = the generator output sections (+0x1C560, +0x354C0, +0x5D540,
  +0x855C0) — they match §4.1.
- **The camera (20.11, 16:3x, RAM only):** the descriptor `0xC2B82DC0` → the block `{0x8A852800, 0x39000}` = the start of the group buffer.
  `0x2006B3E0` = `0x8A88B800` = base + **1 × 0x39000 → group 1** — in both stock 4K and Open Gate.
- **The generator `0x1025BEC0`, the passes** (the descriptor on the stack, bytes +1/+2): (0,0) → 0x25C8, (3,1) → 0x2148, (6,2) → 0x2148,
  (0xC,4) → 0x2148, then (0x12,6). Byte +2 — the index into the boundary table `0xC18E8898` (`0x1025B6FC`: `ldrb r3,[desc,#2]`).
  Group 1 is built with index 1 = **{0, 8, 5600, 80}**. The point count 0x2148 for groups 1/2/4 versus 0x25C8/0x25B8 for the full 0/6.
- Summary: video (4K and OG) takes group 1, its y coverage is 8..80 units. This gives the bottom limit (≈ window row 3436–3450) and,
  by the same logic, the uncorrected band on top (y < 8 ≈ window rows 0–344, where the coloured twins live). H2 is confirmed
  by code and registers; the link "a unit of y ↔ window rows" remains a calculation.
- Where the limit sits physically: the boundaries are applied **at generation**, the result is stored in the NOR item 0x0C (bank 0x0C,
  0x12CE0000/0x130C0000). Editing the table without regeneration has no effect (§10.1), regeneration writes NOR (§10.2).

The correction paths (by ascending risk):
1. **RAM only:** generate the group-1 list offline (Unicorn: the code `0x1025BEC0` + `0x100C6F20` on the data of items
   0x32/0x23 of this camera, the table with index 1 = {0,0,5600,88}) and put 0x39000 B over group 1 in RAM
   (`0x8A88B800`). Roll back — power off. Before that, a check: offline generation with the stock table must produce byte-for-byte
   what lies in group 1 on the camera (one read of 0x39000 B from pool 0x8A8… is needed; the region has not been read yet).
2. A firmware build: edit the `.data` table (0x11DF5EAC, indices 1, 2, 4) + a one-time regeneration (PTP 0xF038 with
   parameter 1) — writes the NOR item 0x0C. Reversible only if item 0x0C is a deterministic generator output
   (then the stock table restores it). Not proven; do not do it without a backup copy of item 0x0C.

### 10.4 QEMU: the generator does not run at load [QEMU]

[`emulator/emulator/pdaf_gen_probe.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/pdaf_gen_probe.py) (new): Z1 with reset at 0x1025BEC0, 0x101487D8, 0x10148618, 0x1020474C, 0x101469CA,
0x101DB4E4, 0x10348F5C, 0x1025B6FC, 0x101DB166 + Z2 at 0x2006B3E0; stock EG, 900 s of host time (the report
[`emulator/reports/s166-pdaf-gen-probe.json`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s166-pdaf-gen-probe.json)). Only the reads of items `0x101DB166` fired (ids 2, 0x16, 0x19, 0x17, 0x14,
0x2E — not ours; the limit of 6 hits). **The generator, both inits, the rebuild, the item save — not once.** The item descriptor
0x0C in QEMU is already in place: {ptr 0x80660000, 0xDFFF8}, bank 0x0C {0x12CE0000, 0x130C0000} — the item is loaded from NOR by the common
NVRAM loader. Conclusion: at load the map is not generated but read ready-made; editing the `.data` table in a build without
regeneration has no effect. Not checked in QEMU: the builder `0x100C6F20` (it was not in the breakpoint list) and the write of B3E0
(the video PdAf pipeline is not set up in QEMU).

### 10.5 The contents of group 1 read: it is a list of ~40 defective pixels — H2 as the cause of the band REFUTED [CAM]

A read of 0x39000 B from `0x8A88B800` (FEE2, 116 s, the camera is alive; `emulator/reports/s166-group1-8a88b800.bin`):
456 sublists of 512 B, 216 terminators `0xFFFFFFFF`, **40 non-zero records in total** (1–2 each in 37 sublists numbered
2…207), of the form `0xA09B4000`, `0x034BD100`, … — single pixels. There are no phase rows in the list (264 rows × the whole width = hundreds of thousands of pixels).
So group 1 is the unit's hot/dead pixel map (~20 points of item 0x32 + derivatives), and **the PDAF band is corrected by another mechanism**. The boundaries {8..80} affect only which of these ~40 pixels are corrected. I withdraw the §10.3
conclusion "H2 confirmed": it is only confirmed that video takes group 1 with the 8..80 boundaries; the band is not related to it.

What remains (H1/H4 — the PdAf hardware or another ISP block), with the §10 correction: the limit is in window coordinates, 3439.5 < L < 3451,
the same for 4K and OG. The B300 registers of 4K and OG are identical (except the gains), B398 = 0. The candidate numbers in the block:
B3CC = B3D8 = 0xD00 (3328), B3D4 = 0x7D200 = 0xD00 × 154, B3D0 = 0xDD00 = 0xD00 × 17, B3A0 = 0x13C (316), B370 = 0x258 (600),
B384 = 0xAF0 (2800); B3A8..B3B8 — a ladder 0,3,6,…,0x1E,0x3F (a row pattern?). No simple match with 3440–3450.
The working workaround is unchanged — window start 26 (doc 25 §6).

## Provenance

Archival document: `workspace: Z:\proshivka\mv10\docs\29-PDAF-ROW-LIMIT-DOSSIER-RU.md`, 2026-11-20.
The "doc NN" numbering in the text is the numbering of the source document tree [`Z:\proshivka\mv10\docs\`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs);
they are not part of the collection:

| Number in the text | Source file |
|---|---|
| doc 02 | [`Z:\proshivka\mv10\docs\02-OPEN-GATE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/02-OPEN-GATE-RU.md) (§8 — recovery after a hang) |
| doc 12 | [`Z:\proshivka\mv10\docs\12-MEMORY-POOLS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/12-MEMORY-POOLS-RU.md) (pool 34; the stock-4K ↔ OG register diff) |
| doc 24 | [`Z:\proshivka\mv10\docs\24-GITHUB-EMULATOR-OPENGATE-S161-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/24-GITHUB-EMULATOR-OPENGATE-S161-RU.md) |
| doc 25 | [`Z:\proshivka\mv10\docs\25-OPEN-GATE-TALL-CLEAN-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/25-OPEN-GATE-TALL-CLEAN-RU.md) (§3 — coverage; §6 — the working workaround: window start 26) |
| doc 28 | [`Z:\proshivka\mv10\docs\28-ITOG-20-11-I-VOPROSY-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/28-ITOG-20-11-I-VOPROSY-RU.md) (questions No. 1 and No. 7) |
| doc 29 | this document ([`29-PDAF-ROW-LIMIT-DOSSIER-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/29-PDAF-ROW-LIMIT-DOSSIER-RU.md)) |
| doc 34 | [`Z:\proshivka\mv10\docs\34-OPEN-GATE-PDAF-AUDIT-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/34-OPEN-GATE-PDAF-AUDIT-RU.md) (the audit that withdrew part of the §1 hypotheses) |

Access to patents.google.com from the research machine — via SOCKS5; the recipe:
`workspace: Z:\proshivka\mv10\tmp\patents-access-RU.md` (not part of the repository).
