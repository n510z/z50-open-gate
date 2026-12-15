# 30. Patent dossier: EXPEED/ISP/sensors/the Nikon Z50 system and the Milbeaut platforms

[Русская версия](patents-expeed-dossier.ru.md)

> Archival document. Original: [`Z:\proshivka\mv10\docs\30-PATENTS-EXPEED-DOSSIER-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/30-PATENTS-EXPEED-DOSSIER-RU.md), 2026-11-20.

Date: 2026-11-20. Two patent sweeps (ISP/video/codecs + system/boot/Socionext/Sony/AF), searched with
English and Japanese keys (applicants **株式会社ニコン**, ソニー(セミコンダクタ), ソシオネクスト, 富士通,
パーソナルメディア/トロン協会). **47 verified patents** (each opened on patents.google.com,
the text read; key JP ones have a machine EN translation), 12 false candidates discarded during
verification. The saved patent HTML files and search scripts: `%USERPROFILE%\gp_scratch\`. Access: patents.google.com —
via a SOCKS pool (`tmp/patents-access-RU.md`, document not included in this repository: rotation, a JP
mini-dictionary), JP originals — J-PlatPat, PCT — Patentscope (both direct), RU texts — findpatent.ru.

Format: **number** (year) — the essence → application to our work. "→ for us" ties the patent to our
tasks: docs 25/29 (PDAF, open gate), doc 09 (encoder), doc 12 (pyramids/pools), docs 17–20/32
(boot/SAPP/signing), doc 31 (AF), docs 15/21 (emulator).

## 1. PDAF pixels and defects (topic of doc 29)

- **JP2013243439A / JP6051592B2** (2012) — the classic: "special pixels" (PDAF+defects), a position map
  in non-volatile memory from the factory; correction = interpolation of the COLOR DIFFERENCE over 6
  neighbors with direction choice; a separate variant for whole rows. → for us: the "map from NVRAM +
  color-difference interpolation" scheme = PixelMappingServ; in the emulator — a specific-position
  correction block.
  https://patents.google.com/patent/JP2013243439A/en
- **JP6040594B2** (2011, family US20130002936A1) — a PDAF pixel with a different spectral characteristic:
  interpolation + "an estimate of what the neighbor would have been" → the difference is the
  high-frequency component, added to the interpolation; the imaging/PD pixel streams are separated BEFORE
  WB/demosaic. → for us: transferring the high frequencies from a PDAF site; stream separation before
  demosaic — important for the T1/T2 reverse engineering. https://patents.google.com/patent/JP6040594B2/en
- **JP2012065069A** (2010) — SEVERAL defect maps, selected by WB/ISO (after WB gain a "normal" pixel
  becomes defective). → for us: explains the multi-maps and the selection of the active one; watch for it
  during open gate.
  https://patents.google.com/patent/JP2012065069A/en
- **JP2011010113A** (2009) — arbitrary selection of readout rows (line designation) with a grid shift if a
  row falls on a known defect line. → for us: the defect map influences sensor-tuning frames (our serial
  messages); a model for the QEMU sensor. https://patents.google.com/patent/JP2011010113A/en
- **US8085322B2** (Fujitsu Semi, 2006) — a defect detector over DIRECTIONAL references (catches
  rows/columns, not only dots); the defect correction block is the first one in the ISP. → for us: why the
  defect tables are point+line.
  https://patents.google.com/patent/US8085322B2/en
- **JP6369233B2** (Sony, 2014) — a PD gain map ON THE SENSOR: a factory-uniform illumination → coefficients
  a..d=SigAve/Sig_i, a table stored (2D, by color/temperature) in the sensor/module memory, multiplied at
  the output. → for us: where to look for PD corrections in the sensor configuration and the AF bank;
  emulation of the corrections.
  https://patents.google.com/patent/JP6369233B2/en
- **JP5476716B2** (Sony, 2009) — PD pixel constructions (half-diodes under one microlens; masking metal
  with a small window), periodic line sensors made of PD pairs. → for us: primitives of the PDAF-row
  layout (our step 12) — "gold" for reverse engineering. https://patents.google.com/patent/JP5476716B2/en
- **JP6288075B2** (Sony, 2013) — masking half a pixel with a groove between pixels with embedded
  light shielding. → for us: the geometry of our sensor's "half-pixel", the PDAF baseline.
  https://patents.google.com/patent/JP6288075B2/en
- **US10178332B2** (Sony, 2014) — 2PD on a photoelectric film with a split electrode; modes of driving the
  PD signal. → for us: an alternative PD implementation; driving = what switches our serial config.
  https://patents.google.com/patent/US10178332B2/en

## 2. "Star eater" / the spatial filter

- **US8797428B2 / JP5120441B2** (2009) — the complete mathematics: max/min over 8 multi-color neighbors of
  a 3×3 (WB-aligned) block + 8 same-color 5×5 neighbors, adaptive Th=(max−min)·α, clamp; the filter is ON
  at shutter speeds ≥ a threshold, the threshold shortens at higher ISO. → for us: an object to switch off
  live (astro); reverse engineering of the NEF/RAW pipeline.
  https://patents.google.com/patent/US8797428B2/en
- **JP2014053783A** (2012) — clusters of 1–2 anomalies in a row, step-by-step comparison with the max/min
  of the surroundings; hot/cold pixels grow with shutter speed/ISO/temperature. → for us: pairs/rows at
  long exposures.
  https://patents.google.com/patent/JP2014053783A/en
- **JP2013070298A** (2011) — astro mode: monitoring the intensity in LV → the maximum allowed shutter
  speed. → for us: the astro-limit logic; astro modes on live edits.
  https://patents.google.com/patent/JP2013070298A/en

## 3. Tone curves / LUT / profiles

- **US9609235B2** (2012, family WO2014034945A1/JP6264288B2) — "film" profiles: RAW after demosaic →
  L*a*b* → a pre-built "reversal film" LUT → the output adjusted for the display profile. → for us: the
  architecture of Picture Control and the LUT's place in the pipeline.
  https://patents.google.com/patent/US9609235B2/en
- **JP2010104061A** (2010) — tone curve/saturation/NR change BY A SUBJECT MASK (a face has been detected).
  → for us: there are several curves, some are mask-driven; to be taken into account in LUT modes.
  https://patents.google.com/patent/JP2010104061A/en
- **JP5609425B2** (2010) — dynamic selection of the tone curve by scene region (motion/color/brightness) in
  photo+video. → for us: the index of the active curve in RAM — an object to read.
  https://patents.google.com/patent/JP5609425B2/en

## 4. Noise reduction

- **JP2012070337A** (2010) — pyramidal video NR: pairs of downscaled copies "frame/reference frame" per
  scale → the noise component of a band → subtraction; motion taken into account. → for us: exactly our
  3-level pyramid (doc 25 §7) — look for the firmware parameters using this model.
  https://patents.google.com/patent/JP2012070337A/en
- **US8194148B2** (2006) — multi-frame NR: coarse alignment over the sensor's low-res draft stream,
  refinement in a zone. → for us: how EXPEED uses the fast low-res stream for alignment.
  https://patents.google.com/patent/US8194148B2/en
- **US20130038754A1** (Fujitsu Semi, 2011) — frame-by-frame synthesis of areas between the sensor stream
  and the encoder. → for us: the organization of frame buffers (our DDR pools).
  https://patents.google.com/patent/US20130038754A1/en

## 5. The video pipeline: windows/crop/eVR/sensor

- **JP5915720B2** (2014) — window readout (arbitrary position/size) + thinning/addition drive modes, FPS
  by motion in the crops; rolling shutter addressed explicitly. → for us: the skeleton of open gate (the
  3780-row window) and the readout modes.
  https://patents.google.com/patent/JP5915720B2/en
- **JP5621485B2** (2010) — row-by-row rolling-shutter compensation + a gyro gate (forbidden at low
  shake). → for us: the row-wise mechanics of eVR — take into account in the 3780-row window.
  https://patents.google.com/patent/JP5621485B2/en
- **JP2010187111A** (2009) — several video crops with different magnifications in one file, the angle
  chosen after the fact. → for us: a precedent of multi-crop from one stream; the file structure "sets per
  interval".
  https://patents.google.com/patent/JP2010187111A/en
- **Sony JP2011259116A** (2010, family US9113087B2/US8780245B2) — a dictionary of IMX drive modes: free
  row addressing through a DECODER (not a shift register), simultaneous 加算/間引き/切り出し (addition/
  thinning/windowing), preview↔photo↔video transitions without wasted frames. → for us: what EXPEED wiggles
  in the sensor registers; a QEMU sensor model.
  https://patents.google.com/patent/JP2011259116A/en
- **Sony JP2014057367A** (2013) — dummy rows of "fictitious shutters" for a constant power load. → for
  us: take into account in the window geometry (rows do not have to be "useful").
  https://patents.google.com/patent/JP2014057367A/en
- **Sony US9843747B2** (2011) — a column-parallel pipeline: multi-channel readout, column ADCs. → for us:
  the IMX output-speed limits, an interface model.
  https://patents.google.com/patent/US9843747B2/en
- **US8797438B2** (2009) — binning without moiré: sum so that the centers of gravity of R/G/B stay
  uniform. → for us: the geometry of Nikon/Sony binning — what the Z50 does in FullHD/high ISO.
  https://patents.google.com/patent/US8797438B2/en

## 6. Codecs / RAW video / recording files

- **JP2013081101A** (2011) — bitrate by "rate of change" (panning/zoom → more compression on dynamics, the
  budget redistributed to statics). → for us: the panning-speed thresholds and the target code amount in
  the firmware.
  https://patents.google.com/patent/JP2013081101A/en
- **JP2013090078A** (2011) — ROI quality (high-frequency zones/faces → lower QP); the codec composition
  (intra/inter/quant/entropy/adaptive DCT). → for us: quantizer masks — an object of live edits.
  https://patents.google.com/patent/JP2013090078A/en
- **WO2014010224A1 / US9854247B2** (2012) — RAW video in the camera: Bayer → 4 components (G1,B,R,G2) →
  "4:4:4" frames → video compression without development; re-assembly at playback. → for us: the patent
  basis of a RAW/open-gate mode and the frame structure.
  https://patents.google.com/patent/WO2014010224A1/en
- **US10009573B2** (1998) — splitting a long recording by time/size/GOP + continuity marks of the chain.
  → for us: the origin of the 4 GB/30-minute mechanics; where the duration limit lives.
  https://patents.google.com/patent/US10009573B2/en
- **JP2003224868A** (2002) — compression of a RAW mosaic: "collective" vs "per color" modes, selection
  criteria, DPCM/wavelet. → for us: the ideology of compressed NEF.
  https://patents.google.com/patent/JP2003224868A/en

## 7. Live view / OSD

- **US8614752B2** (1999) — focus peaking: a Y differential + amplification; above the threshold the chroma
  is zeroed and the zone whitens; disabled in video to reduce the load; operates on a subsampled stream.
  → for us: the exact algorithm, the Vr threshold in RAM.
  https://patents.google.com/patent/US8614752B2/en

## 8. Multiprocessing / the Milbeaut architecture

- **US11563985B2** (Socionext, 2003 priority, the Milbeaut team) — the first processor controls the second,
  the second drives the HW blocks itself (deblocking, motion estimation — the video codec); two bus domains
  with a BRIDGE, shared memory on the first bus. → for us: the skeleton of 2×A7+ARM926+IPCU; the layout of
  memory ownership.
  https://patents.google.com/patent/US11563985B2/en
- **US9823946B2** (Socionext, 2002) — a hardware scheduler over a time-slot table (an RTOS without an OS):
  realtime tasks in guaranteed windows, non-realtime in the leftovers. → for us: the probable mechanism of
  the "bare" Milbeaut kernel; a determinism model for the Linux port/IPCU.
  https://patents.google.com/patent/US9823946B2/en
- **JP2008193464A** (2006) — parallel compression by two compressors of half-frames, with interleaved
  writing into the buffer. → for us: speed scaling; the behavior of the center vs the edges.
  https://patents.google.com/patent/JP2008193464A/en
- **US7808533B2** (1998) — two signal processors with dynamic switching of pipelines (including raw
  without irreversible processing). → for us: the pipeline branch switches — the points of live edits.
  https://patents.google.com/patent/US7808533B2/en

## 9. The order of ISP blocks (to cross-check with the M10V reverse engineering)

- **US8797427B2** (Fujitsu Semi, 2009) — color correction (RGB) → YC conversion → a second Y from the raw
  RGB → edge combining/adjustment → summation; dual-channel luminance against edge blow-out.
  → for us: the order after demosaic. https://patents.google.com/patent/US8797427B2/en
- **US9179113B2** (Sony, 2011; **the RU text of the family, RU2014106537A, is readable without a proxy on
  findpatent.ru**) — remosaic (quad-Bayer→Bayer) with gradients over 8 directions, then **WB → demosaic →
  a linear matrix (LMTX) → output**; inside: G interpolation, RB estimation via correlation,
  false-color correction. → for us: the reference sequence for the phase-by-phase cross-check of our ISP.
  https://patents.google.com/patent/US9179113B2/en

## 10. Boot / firmware update

- **US6311322B1** (1998) — fail-safe: a working program + a spare overwrite program; during an update the
  new program + new spare go first, then the spare is copied into the overwrite area. → for us: the
  ancestor of Nikon's A/B logic; look for the spare rewriter next to the updater (docs 19/32).
  https://patents.google.com/patent/US6311322B1/en
- **US9996337B2** (2011) — firmware of a peripheral (battery grip) updated AGAINST the canon over the power
  path from the camera. → for us: the update channel = the power channel; the EX MCU dialog as a potential
  transport for images.
  https://patents.google.com/patent/US9996337B2/en
- **US9049378B2** (2011) — the hot shoe: startup-state/data/reference, the camera re-flashes the accessory
  firmware over this bus. → for us: the "body updates nodes" pattern; pinout when reverse engineering the
  connectors.
  https://patents.google.com/patent/US9049378B2/en

## 11. Power / thermal / USB

- **US10128672B2** (2009, family US9030166B2/EP2275902A2) — the CPU talks to the power circuit as to a
  subordinate (charging/stop/reports/source switching); on USB — a 500 mA budget split between charging,
  the card and the flash ROM, **flash access through the host's PTP requests**. → for us: a ready protocol
  model of SoC↔EX MCU, and the indication that the firmware flash is visible as a PTP object (our bridge).
  https://patents.google.com/patent/US10128672B2/en
- **US11974030B2** (Sony Group, 2019) — multi-point thermal (sensor/buffer/ISP/media/body) →
  slowing down WRITING TO THE MEDIA as thermal regulation. → for us: the reference for recording
  thermal throttling.
  https://patents.google.com/patent/US11974030B2/en

## 12. Autofocus (a pair to [doc 31](af-neural-research.md))

- **US7767946B2** (2007) — ≥3 partial pupils, correlation over many shifts. → for us: the AF bank stores
  sets of rows/shifts. https://patents.google.com/patent/US7767946B2/en
- **JP5561246B2** (2011) — a PDAF/CDAF RACE: both detectors run simultaneously during a scan drive,
  whoever finds focus first leads the finish. → for us: the exact algorithm of the hybrid.
  https://patents.google.com/patent/JP5561246B2/en
- **JP5994904B2** (2010) — an "in focus / out of focus" map over several color components of edges + the
  defocus sign. → for us: the prototype of the AF-zone field.
  https://patents.google.com/patent/JP5994904B2/en
- **US8488052B2** (2008) — candidate recognition (face/eye) + candidate scale correction by the focus
  state + target selection. → for us: early eye-AF logic.
  https://patents.google.com/patent/US8488052B2/en

## 13. T-Kernel / T-Engine — A NEGATIVE RESULT

By the applicants パーソナルメディア (Personal Media) and トロン協会 (TRON Association) — only one patent each,
both about kanji conversion (JP2016218842A, JP2002342313A). **There are zero patents on the T-Kernel/T-Engine
microkernel or inter-task communication**: the specification is open (T-License), only applications were
patented. The closest meaningful RTOS document for a media processor is US9823946B2 (the Socionext
slot scheduler, §8).

## 14. Gaps (honestly: not found, EN+JP)

Nikon: an explicit A/B rollback on an update power failure (closest is US6311322B1); the service
mode/engineering menu/adjustment data in NVRAM (our elements 0x23/0x32) — not patented; watchdog; the
thermal recording limit; relay/backup of two cards; PTP vendor commands. Sony: the register interface of
windows/TG as such. Socionext: IPCU/HDMAC/XDMAC by name (the buses/bridge — US11563985B2). "Two EXPEEDs"
(Z6II/Z8/Z9) are not formally covered. Nikon zebras/LV histograms — absent (closest is JP2013070298A).

## 15. Top-10 of the whole dossier

1. US8797428B2 — star eater: the mathematics + the enable condition (shutter/ISO) — we switch it off in RAM.
2. JP5915720B2 — window+thinning/addition modes: the skeleton of open gate.
3. JP2013243439A+JP6040594B2+JP2012065069A — the complete mechanics of PDAF/defect correction (for doc 29).
4. Sony JP2011259116A+JP5476716B2 — the dictionary of IMX drive modes + the constructions of PD line sensors.
5. JP6369233B2 (Sony) — a PD gain map on the sensor: what lies in the sensor config.
6. JP201207037A — pyramidal video NR (our pyramid of doc 25 §7).
7. US11563985B2 (Socionext) — 2-CPU + HW codec + two bus domains: the skeleton of A7+ARM926/IPCU emulation.
8. US10128672B2 — the SoC↔power-controller protocol + flash-as-PTP: a reference for the EX MCU/bridge.
9. US9179113B2 (+RU2014106537A) — the reference order of ISP blocks with formulas.
10. JP5561246B2 — hybrid PDAF/CDAF (a race of detectors) — the AF logic for the port (doc 31).

## 16. How to work further

- The saved HTML files: `%USERPROFILE%\gp_scratch\*.html` (grep locally, do not re-read the network).
- New searches: following the recipes of `tmp/patents-access-RU.md` (document not included in this
  repository, the path is in "Provenance"; proxy pool + rotation + a JP mini-dictionary + RU family
  members via findpatent.ru; PDFs — patents.storage.googleapis.com directly).
- Proven directions for the future: Canon/Sharp/Toshiba patents on foreign clusters (the discarded
  candidates of the reports are sometimes useful as OTHER solutions to the same tasks).

## Provenance

- workspace: [`mv10/docs/30-PATENTS-EXPEED-DOSSIER-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/30-PATENTS-EXPEED-DOSSIER-RU.md) (this document), 2026-11-20.
- workspace: Z:\proshivka\mv10\tmp\patents-access-RU.md (local only) — the method of accessing patents.google.com
  (a SOCKS pool, rotation, a JP mini-dictionary; document not included in this repository).
- The saved patent HTML files and search scripts — in the author's home directory (`%USERPROFILE%\gp_scratch\`).

Document numbers of the source tree used in the text (the numbering of [`Z:\proshivka\mv10\docs`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs); the files
themselves are not part of this collection):

| Number in the text | Source file |
|---|---|
| doc 09 | [09-ENCODER-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/09-ENCODER-RU.md) (the encoder) |
| doc 12 | [12-MEMORY-POOLS-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/12-MEMORY-POOLS-RU.md) (memory/pools) |
| doc 15 / 21 | [15-EMULATOR-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/15-EMULATOR-RU.md) / [21-EMULATOR-BOOT-CHAIN-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/21-EMULATOR-BOOT-CHAIN-RU.md) (the emulator) |
| docs 17–20 | [17-SAPP-BOOTLOADER-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/17-SAPP-BOOTLOADER-RU.md), [18-EXMCU-POWER-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/18-EXMCU-POWER-RU.md), [19-BRICK-RECOVERY-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/19-BRICK-RECOVERY-RU.md), [20-SAPP-AUDIT-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/20-SAPP-AUDIT-RU.md) (boot/SAPP) |
| doc 25 | [25-OPEN-GATE-TALL-CLEAN-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/25-OPEN-GATE-TALL-CLEAN-RU.md) (open gate) |
| doc 29 | [29-PDAF-ROW-LIMIT-DOSSIER-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/29-PDAF-ROW-LIMIT-DOSSIER-RU.md) (PDAF) |
| doc 31 | [31-AF-NEURAL-RESEARCH-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/31-AF-NEURAL-RESEARCH-RU.md) (AF) — [present in this repository](af-neural-research.md) |
| doc 32 | [32-SAPP-FW-SIGNING-SERVICE-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/32-SAPP-FW-SIGNING-SERVICE-RU.md) (SAPP/fw signing) |
