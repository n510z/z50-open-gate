# z50-open-gate · guide: shooting Open Gate on a Nikon Z50 (as of 2026-12-16)

[Русская версия](GUIDE.ru.md) · all documents — [DOCS-INDEX.md](DOCS-INDEX.md) · early documents — [docs/](docs) · safety — [docs/safety.md](docs/safety.md)

> ⚠️ The modes below are not stock. Live RAM edits and modified firmware can hang the camera and spoil a take; someone's
> write to the video-mode table once killed a Z5. Battery at least 40 % (the scripts refuse below 30 %), UHS-I card, card copy on the PC.

<!-- gallery-block -->
## At a glance

<img src="https://raw.githubusercontent.com/n510z/z50-qemu-emulator/main/workspace-2026-12-16/reports/s210-evidence/rate.png" width="380" alt="rate.png"> <img src="collection/figures/images/open-gate-compare/s98-camera-compare-s97-s98-1080p-wall.png" width="380" alt="s98-camera-compare-s97-s98-1080p-wall.png">

`[CAM]` Bitrate of 3840×2160 and 3840×2560 · `[CAM]` S97, S98 and 1080p close up.

All pictures with captions — [GALLERY.md](GALLERY.md).

## 1. What works

| Mode | Where | Result | Status |
|---|---|---|---|
| 3840×2560 25p (3:2) | USB path (Guard, S193–S229) | repeatable recordings | `[CAM]` |
| 3840×2560 and 3216×2160 | XZ | 16 bench scenarios, sensor events simulated | [UNI] |
| 3840×2560 23.976p | USB path (live edits) | recordings without the PDAF band | `[CAM]` |
| **4096×2304 25p** | [WV via USB](docs/dec2026/30-Z50-S238-WV-4096-RU.md) | 249 frames in 9.96 s and 663 in 26.52 s, decoded. Queue guard stopped the second take. | [CAM] |
| 4096×2304 25p | [DSC_0059](docs/dec2026/32-Z50-OG30-HISTORY-RU.md) | 948 frames in 37.92 s by MOV index. Trigger path and complete decode unverified. | [CAM] |
| 4096×2560 25p | USB path `4096t` | 111–198 frames, then STOP: the IIP queue grows from ~4 s | `[CAM]`, limited |
| 4224×2816 | USB path | corrupt stream (256-macroblock boundary) | ❌ |
| 4176×2784 25p, UHD 40p | emulator (UHD 40p — Live View at 39.96 Hz on the camera) | MOV only in QEMU | `[QEMU]` |
| OG30 3216×2160 30p from the menu | MOD01 "OG 3216x2160 30p" | "Recording cancelled" (WW…XF); 1080p instead of OG (XQ) | ❌ defect |
| OG30 3216×2160 | XR | DSC_0078 recorded 171 frames from the menu. Firmware version uncertain for later short clips. | [CAM] |
| OG 3840×2560 and WIDE 4096×2304 from the menu | DSC | DSC_0088/0089/0094/0096 — 3–6 s, geometry — section 5 | `[CAM]`, short |

The IIP queue grew during longer takes. Its precise bottleneck remains open.

[docs/dec2026/30-Z50-S238-WV-4096-RU.md](docs/dec2026/30-Z50-S238-WV-4096-RU.md), [23-…BACKLOG](docs/dec2026/23-Z50-S231-OPEN-GATE-BACKLOG-RU.md).

## 2. Path 1 — the card menu (no computer)

Set the dial to movie. In VIDEO PROFILES or frame size, select OG 3840×2560 25p or OG 3216×2160 30p. Check the badge before REC. XZ ships without either enlarged 4096 row. A rejected early REC is not queued. XM’s 65-second result used USB.

[Recording and PLAY](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.md) · [JPEG and MOV measurements](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.md) · [Menu and CAL tests](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.md)

<img src="https://raw.githubusercontent.com/n510z/z50-sd-mods/main/images/XZ/og.png" width="510" alt="XZ VIDEO PROFILES [UNI]">

## 3. Path 2 — USB scripts (research)

Needs: a camera running the **WV** or **WT** debug build (S70R debugger, identity 148), normal 4K 25p, Windows, Python 3.12,
WPD (MTP/PTP) access. Scripts — [tools/s174-tools](tools/s174-tools), USB helpers — [tools/z50_usb](tools/z50_usb/README.md).

```powershell
cd z50-open-gate\tools\s174-tools
py -3.12 -B s228_wide.py 4096s --dry                                                      # plan only, camera untouched
py -3.12 -B s228_wide.py 4096s --lean --wt25 --gap 2 --hold 10 --camera D:\og\e3-4096s    # 10 s 4096×2304 25p
py -3.12 -B s228_wide.py 4096s --lean --wt25 --gap 1.9 --long --hold 30 --camera D:\og\e4 # up to 30 s, guarded
py -3.12 -B s228_wide.py 4096t --lean --wt25 --gap 2 --hold 10 --camera D:\og\e5-4096t    # 4096×2560: short take
```

| Step | Frame |
|---|---|
| `guard` | 3840×2560 (the verified "Guard") |
| `4096s` / `4096t` / `4096m` | 4096×2304 / 4096×2560 / 4096×2688 |
| `3984p`, `3968p`, `4096p` | 3984×2656, 3968×2640, 4096×2736 |
| `4224m`, `4224g`, `4176`, `3984`, `s4320`, `3968c` | research; some are offline replay only |

Edits are **RAM only** and are undone after STOP; flash is not changed. The script checks the mode and battery
(`--min-battery`, default 40), logs IIP queue telemetry and stops recording itself when the queue grows.
[S239 argument checks](tools/s174-tools/s228_wide.py) allow camera tests only for `guard`, `4096s` and `4096t`. Other listed profiles are offline only. S239 permits `--nr-off` with `--long` for `4096s` with `--wt25 --lean` and a gap of 1.9–2 s. [DSC_0053](https://github.com/n510z/z50-sd-mods/blob/main/docs/31-Z50-XF-WV-RU.md) stopped at 26.40 s with NR disabled. No duration gain was observed.

## 4. Try it in the emulator first

New sizes are checked in QEMU first — [../z50-qemu-emulator/GUIDE.md](https://github.com/n510z/z50-qemu-emulator/blob/main/GUIDE.md)
(`record_mov_demo.py --preset opengate-s144`, stages S190–S225). The emulator does not model IIP timing exactly: recording in
QEMU while the camera's queue grows is expected.

## 5. Sensor coverage and frame geometry (measured 2026-12-16)

`[CAM]` The camera stood still on a table, 18 mm lens. From one position it took a photo and a clip in each mode:

| File | What it is |
|---|---|
| DSC_0097.JPG | photo 5568×3712 — 3:2 reference |
| DSC_0098 | stock UHD 3840×2160 25p |
| DSC_0094 | OG 3840×2560 25p |
| DSC_0095 | OG 3216×2160 30p |
| DSC_0096 | WIDE 4096×2304 25p |

The clips were recorded from the profile menu after XS was put on the card. The files do not confirm that the camera was running XS.

How it was measured:
- a frame at 1 s was taken from each clip;
- the frame was aligned to the photo by its edges (model: separate X and Y scale plus offset);
- frame-to-photo match 0.93–0.96 (1 = perfect).

Scripts and raw numbers — [tools/og-coverage](tools/og-coverage/README.md).

<img src="images/og-coverage-20261216/coverage-overlay.jpg" width="760" alt="Coverage frames of all modes on the photo">

| Mode | File | Seen of the photo (width × height) | Pixel (PAR) | Centre vs photo | Verdict |
|---|---|---|---|---|---|
| UHD 3840×2160 25p (stock) | DSC_0098 | 100 % × 84.3 % | 1.000 | +2 / +2 px | crops 7.9 % top and bottom — ordinary 16:9 |
| **OG 3840×2560 25p** | DSC_0094 | 100.4 % × 100.2 % | 1.002 | +77 / +3 px | near-full JPEG field, near-square pixels |
| **OG 3216×2160 30p** | DSC_0095 | 99.8 % × 100.4 % | 1.001 | +37 / +2 px | near-full JPEG field, near-square pixels |
| **WIDE 4096×2304 25p** | DSC_0096 | 100.2 % × 100.1 % | **0.844** | +10 / +2 px | near-full JPEG field, **squeezed into a 16:9 frame** |

The [alignment](tools/og-coverage/register.json) measures the size of the field relative to the JPEG. A value above 100% can result from the fit. It does not prove coverage of every sensor pixel. The fitted left edges of OG25 and OG30 are 65.5 and 43.6 JPEG pixels from the left edge. The model omits lens distortion. The horizontal scale is 1.456 and 1.727 JPEG pixels per output pixel, respectively. Resolving power was not tested.

DSC_0096 has no `pasp` marker. Set PAR 27/32 or resize to 3456×2304 to restore proportions for this sample. Later 4096 experiments used different display metadata.

<img src="images/og-coverage-20261216/DSC_0096.jpg" width="375" alt="WIDE as recorded"> <img src="images/og-coverage-20261216/DSC_0096-par-corrected.jpg" width="375" alt="WIDE with PAR 27/32">

`[CAM]` WIDE as recorded (stretched) · the same frame with pixel aspect 27/32 matches the photo.

All frames side by side — [contact-sheet.jpg](images/og-coverage-20261216/contact-sheet.jpg).

**Bottom rows.** [extract.py](tools/og-coverage/extract.py) saves one frame per clip around 1 s. [bottom.py](tools/og-coverage/bottom.py) measures each saved PNG. [Results](tools/og-coverage/bottom.json) show jumps at both edges of row 1992 in DSC_0095 at 8.02× and 7.99× the reference row difference. Mean luma rises from 181.6 to 205.1 at row 2159. The [clip](tools/og-coverage/extract.json) has 126 frames. Persistence across all 126 is unverified. This sample concerns recorded pixels. The [PLAY band](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.md) was observed separately in DSC_0068 playback.

<img src="images/og-coverage-20261216/DSC_0095-seam-zoom.png" width="600" alt="Rows 1992 and 2159 in OG30, enlarged 3×">

## 6. When something goes wrong

| Symptom | Meaning | Action |
|---|---|---|
| recording stops after 4–5 s (4096×2560) | the IIP queue cannot keep up | use the tested 4096s profile for this USB path; see 23-BACKLOG |
| "Recording cancelled" or 1080p in OG30 | menu defect up to and including XQ | XR/XS; REC only after the `2160 30P` badge; history — [32](docs/dec2026/32-Z50-OG30-HISTORY-RU.md) |
| WIDE looks stretched horizontally | the whole 3:2 sensor squeezed into 16:9, no `pasp` in the file | PAR 27/32 (0.844) in the editor, section 5 |
| band at the bottom when playing 3840×2560 on the LCD | camera player defect, the file is clean on a PC | view on a PC |
| camera hangs | — | remove the battery; if it repeats — roll back the firmware ([../z50-sd-mods/FIRMWARE-BUILD.md, §7](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.md#7-installation-and-rollback)) |

## 7. Documents

All Open Gate documents classified — [DOCS-INDEX.md](DOCS-INDEX.md): state and handoffs, camera results S228–S238, 4176/40p,
M10V width limits, OG30, other cameras, tools. Bitrate and profiles via the SD menu — [../z50-sd-mods/GUIDE.md](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.md).
