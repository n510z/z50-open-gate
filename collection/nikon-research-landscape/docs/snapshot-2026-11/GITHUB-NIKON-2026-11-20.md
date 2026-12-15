# GitHub scan "nikon" (search pages 1–13) — delta of 2026-11-20

[Русская версия](GITHUB-NIKON-2026-11-20.ru.md)

> Archival document. Original: Z:\proshivka\mv10\sources\GITHUB-NIKON-2026-11-20-RU.md, 2026-11-20.

Date: 2026-11-20. Source: `https://github.com/search?q=nikon&type=repositories&s=updated&o=desc&p=1 … p=13`
(top-130). Method: GitHub API `search/repositories?q=nikon&sort=updated&order=desc&per_page=50`, pages 1–3
(150 unique ≥ 130). The raw JSON and the **full inventory of all 150 entries with a verdict per entry**:
`gh-search-2026-11-20/page-{1,2,3.json}`, `INVENTORY-2026-11-20.md` (document not included in the repository).
Previous pass (top-100, 2026-11-15): [GITHUB-NIKON-2026-11-15.md](GITHUB-NIKON-2026-11-15.md).

Results: **1898** repos in total for the query; of the top-130 — **45 new** since 11-15 and 85 previous;
camera-relevant — 55. Newly cloned from the sample — **18** (all <25 MB), plus **6 off-search** follow-ups
(see §4). Previous clones with new commits were pulled with `git pull --ff-only`. `sources/` now holds **92 folders**.

---

## 1. New firmware-camera repos (the main ones)

| Repo (cloned) | What it is | What it gives us (Z50/EXPEED 6/M10V) |
|---|---|---|
| `sedirk_nikon-z-astro-firmware` (GPL-3.0) | **Z6 C3.80 "Modified23" astro firmware**: Star-Eater bypass (dark-frame clamping), suppression of concentric rings in RAW (reconstruction of the ISP-pipeline stage where the frontend writes the gain ladder), shutter speeds >30 s, interval timer; `patches/*.json` per the modified10–16 iterations, evidence in docs | Z6 = the closest "patchable" relative on the same EXPEED generation. A ready methodology: **where to look for ISP injections into RAW and how to lift the shutter limit**; the same class of work as our LUT/OGT tasks |
| `noahengelking_nikon-d7500-firmware-notes` | D7500 (EXPEED 5): container, **3 global XOR tables (the same ones across 15 bodies!)**, SHA1(body‖K8) digest, a repacked 1.13 passes all CRC+digest checks; `tools/m0_unicorn.py` — runs a module in Unicorn @0x10000000 | Cross-check of our EG layouts and keys; running modules in Unicorn is the same trick as our SAPP harnesses. Converges with LuoStickmin (K8 keys for 5 models) |
| `PIPA12344_NikonFirmwarePatch-04.18` | NikonFirmwarePatch fork up to 04.23: Log3G10/RWG, S-Log3/S-Gamut3 + **View Assist, hardware-confirmed 2026-11-04**, card-loaded WAV shutter sound | The freshest Nikon patching school: how Log profiles are added and files are "embedded" from the card. It exposed new upstreams: `s3lemming/z9-firmware-patch`, `South-Bridge/z8-custom-shutter-sound` (cloned, §4) |
| `PIPA12344_z8-card-wav`, `PIPA12344_z8-full-pool-shutter-sound` | Card-loaded WAV shutter sound for the Z8: the file is selected in the CUS menu, PCM pool 1360 ms | The "own sound/resource from SD into camera memory" trick — a direct analogue of our LUT loader, but via a firmware patch |
| `A2Sumie_NijiN.converters` | Clean-room C17 firmware for the Sony E→Nikon Z electronic adapter (HC32F460 Cortex-M4F), closed-loop protocol with the bayonet | A rare public dissection of the **Z bayonet bus protocol** — useful for "all hardware" under Linux (lens control) |
| `LuoStickmin_nikon-d200-to-e3-evidence` | Container history: D200 (2008, H8S+FR, CRC-16/CCITT, 8-byte build stamp) → EXPEED 4/5 | Completes the Nikon format map (our EG/NOR layouts) |
| `LuoStickmin_D850-QEMU` | D850 (EXPEED 5) in QEMU 11.1: reset word 0x1037CBA8, init 0x1035CE30, LPAE tables, 32 MiB flash @0x10000000 | The QEMU "assisted start" methodology — mirrors our plans for the M10V emulator |
| `tokim25_nikon-z30-research` | Z30: framing-guide panoramas + subject tracking (offline scaffold) | Z30 = the same EXPEED 6 as the Z50: addresses/tricks transfer almost directly |

**Emulation/relatives:** `YCX81_lut-to-np3` — offline .cube→NP3 (Flexible Color) — closes the LUT chain with our
1dlut-z30. **RAW codecs:** `lukaj99_ticoraw` (Rust, bit-exact TicoRAW/JPEG XS NEF HE→DNG, CI-conformance) and
`A2Sumie_NijiN.WaveletRawDec` (C++20 wavelet, NEV/N-RAW + ARW6, NEON/AVX2) — reference clean-room decoders,
if we ever get to HE-RAW/N-RAW video. **Tethering/adjacent (cloned "generously"):** `Thresher1861_NikonAIControl`
(an Android-OTG remote + monitor), `iant4093_TruongStream` (universal webcam), `Maiengelei_Nikon_USB_Export`,
`Maiengelei_Nikon_Pixel_Merge`, `sputier_raw-net` (a .NET NEF reader), `gerard662_nikon-picture-control-matcher`
(a Claude skill that builds NP3 via NX Studio rendering).

The full list of new non-camera repos (23 entries: price trackers, microscopy, JS junk, riflescope apps) — with
the reasons in `INVENTORY-2026-11-20.md` (document not included in the repository). Empty but promising:
`missingno7/nevtoraw` (a NEV frame extractor, 0 KB — a "raw" seed, watch it).

## 2. Updates of previously cloned repos (commits 11-15…11-20)

| Repo | What is new | Value |
|---|---|---|
| `JKWTCN_z7ii-extensions` (11-19, 5 releases) | **subject tracking**, custom wide-AF presets, filtered playback, **native JPEG pre-capture** (the buffer BEFORE the release!), custom silent shutter sound | the main SD-plugin reference — growing fast; compare their SDK with our NKA API |
| `YCX81_fenestra-z8` (11-19) | archive v38–v62: **native in-camera MOV playback**, Log menu, Live shutter fixes, RAW peer playback | "Magic Lantern for Nikon" is maturing; their menus/modules are a model for VDLAB |
| `WonderLantern_wonder-lantern-z30` (11-18, PR36) | **gyro e-VR, 3D-tracking AF**, AF-frame colors, portrait UI (i-menu, vertical histogram, sliders) | Z30 = our EXPEED 6: patch addresses are almost directly portable to the Z50 |
| `WonderLantern_wonder-lantern-z5` (11-18) | release A39: timed Bulb + custom DISP; burst-freeze fix | the same "menu/timer extension" class |
| `LuoStickmin_Nikon-Expeed-4-and-5-firmware-tool` (11-16) | **K8 keys for D5600 C1.20** (5 models), `keys/d850_0131_k8.json`, automatic K8 selection on repack | EXPEED container cryptography is shared |
| `LuoStickmin_E4_HQ_VID` (11-17) | profiles for D4S/D5500/D5600/D810A; **D750 1.15 — camera-tested** | bit-video patches verified on hardware |
| `Pinksert_D300-emulator-analysis` (11-16) | traces of frbox svc89–91 (uITRON services) | uITRON relatives of our T-Kernel |
| `AleLosco_OpenEXPEED…D90` (11-18) | Ghidra scripts D90Record8Wait* (~55% done) | the Ghidra methodology for EXPEED |
| `Findefor_Z6ModKit` (11-15 16:34, after our clone) | trace of AVC configuration and special-mode SPS, `analyze_video_path.py` | the Z6II video pipeline — compare with our SPS templates |
| minor ones | `AchooLuv_NikonLink`, `MJ-best_np3-lab`, `PIPA12344_Fenestra-Z8-C311-source`, `WonderLantern_Fenestra` (README) | CI/docs |

Unchanged: `RdWing_z63patch`, `xtd1145_z6ii-fw-lab`, `terraseraph`, `xiaoqingfeng0526`, `LORDHanashiro`,
`n3therlands`, `new-Beginner`, `waiw18`, `abaeyens_qemu-expeed` and others. `XinmiaoZhao/NikonFirmwarePatch`
changed no code, but ★432→489. `haotiandi1011-lgtm/1dlut-z30-filters`: fresh pushed_at, HEAD unchanged
(a push into another branch).

## 3. A local gem surfaced by this pass: wonder-lantern-z50-firmware (ha1vk)

In `sources/wonder-lantern-z50-firmware` (cloned 10-31, absent from the 11-15 report) — **a finished custom
firmware for exactly our camera**: Z50 (I) + C 2.60, module `eg1630_026000.bi` (SHA-256 `57e834fa…30fc1`,
31 404 090 B). The patch (31 426 722 B, +22.6 KB): a "快门声音/Shutter sound" item in the SETUP menu (WAV from
the card, PCM 8 kHz/16-bit/mono ≤1.08 s, config `WL-SOUND.CFG` on SD), a shutter-counter viewer,
localization. **It flashes via the stock SETUP → Firmware version menu** — i.e. the Z50 C2.60 container
is rebuilt and accepted by the camera without any signature (checksums only). For us this is: (1) confirmation
of the delivery channel for persistent mods on our version; (2) a sample of embedding a menu item + card reading
into EG1630; (3) a fallback path to bring the camera back to life on top of a SAPP rescue (flash the stock C2.60
the same way).
Source: https://github.com/ha1vk/wonder-lantern-z50-firmware

## 4. Off-search additions of 11-20 (leads from web reconnaissance / the inventory)

| New directory | Repo | Why |
|---|---|---|
| `WonderLantern_z30-qemu` | WonderLantern/z30-qemu | **A Z30 QEMU machine = the same EXPEED 6 as the Z50** (dual-core, MAIN @0x10020000, assisted emulation, ISP→LCD) — a ready base for our M10V emulator |
| `WonderLantern_nikon-fw-key-tool` | WonderLantern/nikon-fw-key-tool | XOR-table recovery / image repacking for Z8/Z9 — the Nikon container-cryptography school |
| `WonderLantern_wonder-lantern-z30` | already present, updated | see §2 |
| `hypoxic_GP2-linux-4.19.124` | hypoxic/GP2-linux-4.19.124 | **The GPL Linux 4.19 kernel for Milbeaut SC2000 (GoPro GP2)**: `mach-milbeaut` (platsmp + `milb_cpu_hotplug.c`), M10V DTS/defconfig, drivers missing from mainline: sdhci-milbeaut (m10v-sdhci-3.0/4.0), USB3 gadget `f_usb30dr_fp_m10v` (dwc3), i2c-milbeaut, pinctrl, clk-milbeaut (a real CCU/PLL!), reset/exsint/misctop, **IPCU** (`drivers/block/ipcu.c` + `drivers/snidsp/sni_dsp_ipcu_comm.c` — a block device for RTOS↔Linux communication), timer64. The main thing for docs 22/23 |
| `s3lemming_z9-firmware-patch` | s3lemming/z9-firmware-patch | the Z9 patch upstream (found via PIPA12344) |
| `South-Bridge_z8-custom-shutter-sound` | South-Bridge/z8-custom-shutter-sound | the upstream of the card-loaded Z8 shutter sound |

Note: the repo `WonderLantern/wonder-lantern-z50` does not exist (404) — WonderLantern has no Z50-specific
tools; the closest is z30 (our chip).

## 5. What to take into the work plan (intersection with the Z50 tasks)

1. **sedirk/nikon-z-astro-firmware** — overlay the Z6 ISP-injection map onto our EG1630 addresses (docs 09/11):
   where the RAW gain ladder is read, where the 30 s limit lives — candidates for the same mods on the Z50.
2. **noahengelking + LuoStickmin K8** — cross-check the "shared XOR tables across 15 bodies" against our Z50
   container (use it at the next EG/NOR rebuild).
3. **wonder-lantern-z50-firmware** — disassemble their +22 KB (where the menu hook is, where the WAV player):
   a ready template "own menu item + file from card" for our persistent mods.
4. **z30-qemu + qemu-expeed (DOOM on the Z6II!)** — compare with our QEMU bench (doc 21); their way of running
   foreign code as a T-Kernel task on the camera is a direct competitor/ally of our NKA path.
5. **The GP2 kernel** — a driver donor for the Linux port (details: doc 22 §5 and doc 23).

## 6. Counters and artifacts

- Cloned from the sample: 18; off-search: +6; updated by pull: ~12. Total folders in `sources/`: 92.
- Not cloned: 2 repos >300 MB (`1162107757/nikon-camera` — 389 MB of junk; `symeng4442/SZCrack` — a 507 MB
  dataset); other skips are listed line by line in the INVENTORY with reasons.
- 1 repo dropped out of the old top-100 (A2Sumie/NijiN.LiteBurstSuite — off-target then too).
- `linux-mainline-milbeaut`, `m10v_ca7_rtos`, `tkernel` — unpacked sources (not git), matched by dates.
