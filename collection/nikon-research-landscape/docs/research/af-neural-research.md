# 31. Nikon Z30/Z50/Z6 autofocus: how it works, where the neural network is, carrying Z30→Z50

[Русская версия](af-neural-research.ru.md)

> Archival document. Original: [`Z:\proshivka\mv10\docs\31-AF-NEURAL-RESEARCH-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/31-AF-NEURAL-RESEARCH-RU.md), 2026-11-20.

Date: 2026-11-20. A study prompted by a user's question: "how does the autofocus neural network of the
Z30/Z50/Z6 work, who on GitHub has extracted the NN, and can the Z30 neural network be carried over to the
Z50". Sources: the Ghidra atlas of the Z50 C2.60, the Z30 C1.20/Z50 C2.60 images (a byte-by-byte
comparison), the findings of the external projects xtd1145_z6ii-fw-lab, WonderLantern_wonder-lantern-z30,
cqkking_ricoh-gr4-ai-af-mod + the web (workspace paths in "Provenance"). Tags: **[STATIC]** — derived from
image statics/disassembly (**[STATIC: …]** — the same with the source named, e.g. the findings of the
z6ii-fw-lab project), **[CALC]** — a calculation or a conclusion (here: a conclusion from external
projects' materials), **[HYP]** — a hypothesis, unverified (**[HYP: крупно]** — a large unverified
project).

## 0. Summary (5 points)

1. **There is NO neural network in the Z30/Z50/Z6/Z6II (EXPEED 6) firmwares** — three independent proofs
   (§3). Subject detection = the classic CV stack **FotoNation LibESB** (faces/eyes, "Pet Ver6.00" —
   dogs/cats) + the tracker **NikonMotionDetector Ver6.0 2013**. Nobody has publicly extracted an NN from
   a Nikon.
2. "Someone extracted an NN" — these are two real cases: (a) **z6ii-fw-lab stitched THEIR OWN** NN into the
   Z6II (detection on the host, the boxes are injected into the camera's RAM); (b) **cqkking extracted the
   CNN of the Pentax K-3 III** — a camera on the **same Socionext M10V as our Z50!** — and loaded it into
   the Ricoh GR IV (also an M10V): the silicon contains a **dormant vector DSP CEVA-CV @ 0x41000000 (an
   8 MB window)**, which Nikon does not use.
3. Z30 vs Z50: the detection library is **byte-for-byte the same** (the FotoNation banner, the build of
   Dec 7 2018, matches); the tracker matches 78 % byte-for-byte. The difference is the addresses (each
   block is shifted by its own amount) and small services (the Z50 has
   `TemplateMatching`, `AdjustmentServic`).
4. **What can be carried from the Z30 to the Z50 is not a "neural network" but the wonder-lantern-z30
   mods** (track upgrade to subject AF, box colors, gray boxes for all subjects) — by rebinding addresses
   along the anchors of §4.
5. Promising routes to "better AF" on the Z50: box injection from the host (the z6ii-fw-lab pattern),
   waking the CEVA-CV DSP (the cqkking pattern, the same silicon — [HYP], a separate project), an int8
   kernel on the CA7 (a budget of ~25 MMAC/frame).

## 1. The AF pipeline of the Nikon Z on EXPEED 6 (bottom up) [STATIC]

1. **Hardware PDAF**: the sensor's phase rows (Z50: NEF 285..3441, step 12, 264 = 3×88; row correction is
   done by PixelMappingServ — doc 29); 209 zones (Z50/Z30) / 273 (Z6/Z7); defocus is the correlation of
   the phase signals; the AF data go into the bank 0x2006B3C0..B3FC (doc 29 §3.2: B3C4/C8 are the AF
   buffer addresses, B3E8/EC the buffer + step 0x3000).
2. **CDAF**: the `CONTAF` tasks (task table, Z6II AF_FINDINGS §19.1).
3. **Lens drive**: the `AFLENS/LENSSVC/LENSPRTS/LENPOSI` tasks; without a lens the subject chain does not
   start (§18.4, QEMU Z6II).
4. **Tracking**: `NikonMotionDetector Ver6.0 2013.09.19` — NOT a neural network. Z30 `0x1058D0C8` ↔ Z50
   `0x10530190`.
5. **Subject detection**: the FotoNation stack (§3). Output — up to 5 subjects, boxes in RAM.
6. Mode selection per frame + boxes in the UI. **Z30/Z50 have no 3D-tracking** (no such strings in the
   firmwares); on the Z6II — only a name without code; the real thing (KLT/Csk) appeared on EXPEED 7.

### 1.1 The Z30 C1.20 map (EG209020; from wonder-lantern-z30 docs) [STATIC]

| Block | Address |
|---|---|
| FaceDetectServic (id 0x0425), Ver.3.02 eye1.2.4.7,N, Pet Ver6.00 | 0x1019E528 |
| Detection result record (0xF0 B) → 0xC237E2E8; face X/Y/W/H +0xAC..B8 | 0x101944B0 |
| Subject counter 0..5 | 0xC237E3E4 |
| Face status (1/2 found, 4 none, 0x101/0x102 "taken by AF") | 0xC237E2C0 |
| AF subject list: +0x38 counter, records of 0x40 B (+0x40 type, +0x42 x/y, +0x46 w/h, eyes +0x36/38) | 0xC259EF18 |
| Tracker: a 0x2A8 B structure + a 4 MB buffer (+0x2A4) | 0xC23A9FE8 |
| Tracker init / per-frame / reset; frame modes 0x200..0x206 (0x202 tracking, 0x203 subject) | 0x100AC584 / 0x100AC8E2 / 0x100ADE54 |
| Ring of tracker results 9×0x630 | 0xC237F944 |
| Tracker box (left/right X, top Y) | 0xC237D59C/D5A0 |
| UI flags: AF-active/box/tracking | 0xC237F680/F684/F688 |
| AF-mode selector → 0xC25A1E90(+0xF84) | 0x10073ED2 |
| "Touch point found no subject" → the touch-started flag | 0xC18C7240 (written from 0x10073C76) |
| Focus result 0/1/2 | 0xC25A1E70 |
| AF display-data block 0x468 B (+0x50 result, +0xC0 box coordinates, +0x348 counter) | 0xC237C7B4 |
| Box color table 29×11 u16 | 0x107277B0 |
| Enter/start/exit of the tracking mode | 0x100774F4 / 0x1007756E / 0x100775C6 |

The mechanics of the wonder-lantern "3D-tracking" mod (PR36): at point 0x101944B0 the flag
0xC237F680=1 is set on "tracking + subject found" → the STOCK touch-tracking logic itself switches the
track into subject AF (mode 0x203); method B — return to tracking via 0x1045A1AE(&0) after a half-press.

### 1.2 The Z50 C2.60 map (EG1630; atlas 57e834fac8f9.sqlite) [STATIC]

| Block | Z50 | Z30 equivalent |
|---|---|---|
| Service table 0x11DEAA00+: CvAlgorithmService 0x11DEAAA8, FaceDetectServic 0x11DEAB68, AfService 0x11DEAB98, **TemplateMatching 0x11DEAC40 (Z50 only)**, PixelMappingServ 0x11DEACA0 | | 0x12049F00+ (no TemplateMatching) |
| Detection library version `Ver.3.02_EYE_Animal` | 0x1018C420 | 0x1019E528 |
| **FotoNation LibESB-BA2x-1-2-3-7** (`FEATURES: HEAP EYE`, GRAY/YUV420 input, build Dec 7 2018 15:45:09) | 0x10622A4E | 0x106832CE (the banner is byte-for-byte identical) |
| Tracker NikonMotionDetector Ver6.0 | 0x10530190 | 0x1058D0C8 |
| Export `A:\PdAf%03d.bin` / `A:\Af%03d.bin` — function | **0x10070878** (strings 0x10070CE4/0x10070CD0) | 0x10094FD4/FF8 |
| AFPX/AFHI dumps | 0x100CAD7C/0x100CAD8C (functions 0x100CAC3A, 0x100CB3B6) | 0x100B427B/8B |
| AF debug page | 0x1016F93C/0x1016F95C (function 0x1016F504) | analog 0xC237F578 |
| CV threads | CVPFDM/CVPFDS/CVPHBD/CVPED/CVPLD (file 0x1DEBCA4+) | 0x204B430+ |
| CV input `IN_M.raw` (w×h×2) | 0x100B707B | 0x100A3B93 |
| DSP tails: `M3DSPEV1` 0x100DE648, capability `CapIsDsp`/`CapIsTrk`… 0x10170B10 | | the same; **DspService/CEVA/CDNN — 0 findings** |
| UI classes: "Face and eye detection on", "Animal detection on … dogs and cats" | UTF-16 file 0xCCF000+ | 0xE65C5E+ |

### 1.3 Z6II (EG1850) — objects for injection [STATIC: AF_FINDINGS]

The AF subject object 0xC2967B5C (mode selector +0x26D: 6=human, 7=animal, 10=init); the detection box
array **0xC2967DF4 = CvAlgorithmService+0x44, 4 records × 24 B** {u32 status, u16 w/h, u16 x0/y0/x1/y1,
+0x10..13 unreadable (a class candidate), +0x14 status}; getter 0x1059F942 (11 callers); a box lives one
FD cycle, 16.7–33.3 ms. Debug dumps `A:\Af/AFM/PdAf/AFPX/AFHI`. 34 stub islands 0x1073A450+ (idx15/16
= set_mode) — the callers are outside the mas module. There are NO "Airplanes/Birds/Trains" categories on
E6 (that is EXPEED 7: the Z8 — 7 classes, the Z9 — 9; also CDNN symbols, 194 of them, in eg2070_0311b0 and
KLT/Csk tracking).

## 2. The AF manager/lens (the Z8 as a reference for understanding the laws) [CALC]

An A2Sumie teardown of the Z8 (E7, ARM64): the main loop 0x40DC28C0..0x40DC3710 (af_ctx: an 89-zone
correlator, lens_af, the state machine 0x00/01→0x02..04→0x10 lock / 0x11 scan); the lens SPI commands
CMD 0xC0 (scan), 0xE0/0xE2 (redirect), 0xE4 (servo), 0xE6 (jump); the speed laws versus F#; the defocus
solver K_Z 0x40DB76B0. On E6 the analogues live in the AFLENS/LENSSVC tasks (no address-level teardown of
the Z50 yet).

## 3. "Neural network": where it exists, where it does not

**Not on EXPEED 6** [STATIC]: (1) a grep for CDNN/neural/infer/tensor/tflite/onnx over Z6II/Z7II/Z6/Z50/Z30 —
0; (2) detection = the FotoNation stack (faces/eyes/pets, the 2013 tracker); (3) an entropy scan of
Z30/Z50 — there is no separate megabyte-scale blob of weights (high entropy only in PNG/JPEG assets and
the table blocks in front of them; possible small tables inside the FaceDetect library are unproven
[HYP]).

**Where an NN really exists** [CALC]:
- **The Pentax K-3 III = the same M10V!** The `06_DSP.bin` section: a CEVA-CV core of 4,112,384 B
  (0x52100000) + **CNN weights of 1,139,232 B** (a 677,824 B backbone @0x52960000 + a 461,408 B head
  @0x52A057C0) + DF_ID_S (a weight table) + DF_IP (reset vectors). Pipeline: DeepLearningService → resize
  LiveView into 56×56×24-bit RGB tensors → inference on the DSP → a 64×64 humanDetectionMap. Source:
  `FEAT_K3_AF_PORT.md` of the cqkking_ricoh-gr4-ai-af-mod repository (see "Provenance").
- **The Ricoh GR4 (also an M10V)**: the DSP is in the silicon (an MMIO window at 0x41000000, 8 MB; a
  DspService loader in the firmware), but the factory image lacks the 06_DSP section — cqkking "revived"
  it with the K-3 III weights, making a hybrid: level 1 FotoNation LibAHFD (60 fps on hardware) → level 2
  a CNN fallback (profiles/distant/birds), loaded from the SD card via a DspService::LoadDsp('C') patch
  from a LiveView hook.
- **EXPEED 7 (Z8/Z9)**: CDNN symbols in the image (a fact), the weight format has not been publicly
  dissected [HYP].
- **z6ii-fw-lab (Z6II)**: their own NN (v28: int8, 59 MMAC/frame, 259K parameters, 85 tensors) in a
  `Z6AFPAY1` container (a 32-B header + a JSON manifest with SHA-256 of the tensors + the data) stitched
  into the zero tail of the mas module; **the camera does not execute it** — detection runs on the host,
  the boxes are injected into the 4×24 B array.

## 4. Z30→Z50 transfer: what was checked and the verdict

Comparison facts (Z30 EG209020 `8a99ced2…` 33,939,514 B ↔ Z50 EG1630 `57e834fa…` 31,404,090 B) [STATIC]:
the service table is identical in composition (the Z50 adds TemplateMatching/AdjustmentServic); the
FotoNation banner is byte-for-byte; the FaceDetect code matches in chunks (Z30 file 0x1744E8 ↔ Z50
0x14EAD6); the tracker 78 % byte-for-byte; both have the dump/exports; no NN in either; the Z50 container
is flashed with a mod through the stock menu (ha1vk).

**Verdict**:
- "Carry over the Z30 neural network" — there is nothing to carry: it is the same classic there as in the
  Z50 (people/dogs/cats already exist).
- **The Z30 mods (of the wonder-lantern class) are transferable** by rebinding addresses: track→subject
  upgrade, box colors, gray boxes, return to tracking. Anchors: the Z50 analogue of the detection record —
  look near 0x1016EAD6 (the analogue of Z30 0x101944B0); the mode selector — from the Z50 equivalent of
  0x10073ED2; the touch-started flag — from the same place; the boxes — the getter at CvAlgorithmService
  (the Z6II pattern ctl+0x44, 4×24 B). There is NO single address delta (each block is shifted by its own
  amount).
- Direct byte-copying of the Z30 patches — forbidden.

**The transfer verification plan** (in order):
1. Disassemble Z50 0x1016EA00–0x1016F000: find the record of 0xF0-B results + the counter + the face
   status → take the RAM addresses live (a log module modeled after the wonder-lantern af_log).
2. From the AFPX area (the 0x100B4xxx class), trace the AF-mode selector → the 0x200..0x206 field and the
   touch flag.
3. Find the CvAlgorithmService box getter (ctl+0x44) and its callers.
4. Implement the flag mod of the Z30 sample on Z50 addresses; verification — a live camera (RAM edits,
   rollback).

## 5. Routes to "better AF" on the Z50

1. **Box injection from the host** (the z6ii-fw-lab pattern): a detector on a PC/phone (we already have
   the USB/PTP bridge), boxes → the Z50 4×24 B array; the problem — boxes live 16–33 ms, a continuous
   channel is needed.
2. **Waking the CEVA-CV DSP** (the cqkking pattern; the same M10V) [HYP: large]: search for
   signs of the 0x41000000 window on the Z50 (an MMIO probe/FEE2), our own mini-loader (no DspService in
   the EG), the K-3 III weights are public in the cqkking repo as an extraction procedure. Risks: Nikon
   may not have connected the DSP to the bus/clocks; this is a separate project.
3. **An int8 detector on the CA7** (the z6ii-fw-lab budget for E6): ~25 MMAC/frame, ≤128 KiB of weights,
   tier-2 — implanting our own task into T-Kernel (our NKA path) with reading of an IN_M.raw-class input.

## 6. Provenance

- `<workspace>` — the research workspace [`Z:\proshivka`](../../../README.md) (not included in the repository).
- workspace: [`<workspace>\mv10\docs\31-AF-NEURAL-RESEARCH-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/31-AF-NEURAL-RESEARCH-RU.md) (this document), 2026-11-20.
- workspace: <workspace>\mv10\sources\WonderLantern_wonder-lantern-z30\docs\af-tracking-research.md (local only) and `3d-tracking.md`.
- workspace: <workspace>\mv10\sources\xtd1145_z6ii-fw-lab\AF_FINDINGS.md.
- workspace: [Source index (`cqkking_ricoh-gr4-ai-af-mod`)](../sources-mirror-index.md){[README.md](README.md),docs/FEAT_K3_AF_PORT.md}.
- workspace: <workspace>\mv10\sources\A2Sumie_NijiN.converters\docs\ez-reference\Z8_SONY_AF_ARCHITECTURE_STUDY.md.
- workspace: <workspace>\mv10\sources\JKWTCN_z7ii-extensions.
- workspace: <workspace>\emulator\reports\eg-atlas\57e834fac8f9.sqlite (local only) (the Z50 C2.60 atlas).
- workspace: <workspace>\emulator\firmware\extracted\ (local only){z30,z50}-eg-stock.bin (the Z30/Z50 images).

Document numbers of the source tree in the text: "doc 29" — <workspace>\mv10\docs\29-PDAF-ROW-LIMIT-DOSSIER-RU.md
(PDAF; document not included in this repository).

Web: https://nikonrumors.com/2026/11/14/nikon-cameras-are-being-hacked-with-ai-custom-firmware-adds-new-features-and-community-mods.aspx ;
https://arnebaeyens.com/blog/2026/doom-on-nikon-z6ii ; Nikon changelogs: Z50 555 (C2.00: eye-AF in video),
Z30 556 (C1.10/1.20: improved face/eye detection), Z6 557 + photographylife.com (Z6/Z7 3.00 animal eye-AF).

