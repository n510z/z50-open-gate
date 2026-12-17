# Gaps audit: github (2026-12-07) → github2 (2026-12-16)

[Русская версия](GAPS-AUDIT.ru.md)

## XZ · field notes and build

38 patch builds and 34 source builders matched their images byte for byte. **XZ · 16 December 2026**. Two Open Gate recording modes and 17 shared LUTs. [CAM] Earlier XZ JPEG and MOV series. [UNI] Final ZC3 tables and CAL VIDEO V5.

[Recording and PLAY](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.md) · [JPEG and MOV measurements](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.md) · [Menu and CAL tests](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.md)

Also recovered the [NKA1 loader notes](https://github.com/n510z/z50-apps-menu/blob/main/docs/01-nka-format-and-loader.md) and [early Linux tests](https://github.com/n510z/z50-linux/blob/main/EARLY.md). Historical counts below refer to the original XM snapshot.

`github` was assembled on Dec 05–07. In the nine days after that the workspace grew by tens of gigabytes
(emulator S168–S239, Open Gate up to 4096×2560, the SD add-on/LUT firmware line WO…XM, Linux v3d → v4 → v32
→ 33A/33B/33B.2 → SEGA/SEGA2/RETRO3 with sound and console emulators). The comparison also showed that part
of the **older** material never reached `github`. These scripts cover the initial XM snapshot. Later XZ additions require separate steps. [tools/assemble-github2.ps1](tools/assemble-github2.ps1), [tools/assemble-releases.ps1](tools/assemble-releases.ps1).

## 1. New after Dec 07

| Topic | New results (status) | Where |
|---|---|---|
| Emulator | S168–S239: interactive MENU, valid MOV recording by the real firmware (`[QEMU]`), MIPU LUT model, virtual lens/FTZ, Live View, virtual SD, 4K25/OG 3840×2560, 4176×2784 25p and UHD 40p in QEMU, 4096 IIP backlog | [`z50-qemu-emulator/workspace-2026-12-16/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16), `patches/qemu-overlay-2026-12-15/`, `patches/models-2026-12-15/` |
| Windows emulator | ready `qemu-system-arm.exe` of Dec 15 + DLLs + `run-live-camera.ps1` | [`releases/emulator-windows/`](releases/emulator-windows/) |
| Open Gate | `[CAM]` The WV USB test [decoded 663 frames](../docs/dec2026/30-Z50-S238-WV-4096-RU.md) at 4096×2304 25p before the guard stopped recording at 26.52 s. The [948 frames in 37.92 s](../docs/dec2026/32-Z50-OG30-HISTORY-RU.md) for DSC_0059 come from the MOV index without a full decode. XZ omits the 4096 options. | [XZ](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.md) |
| SD add-ons and LUTs | new platform; **LUT colour inside the recorded MOV** (WS `[CAM]`); WY/OG30/Play defects | new repo [`z50-sd-mods/`](https://github.com/n510z/z50-sd-mods), [`releases/firmware/`](releases/firmware/), [`releases/luts-and-sd-addons/`](releases/luts-and-sd-addons/) |
| Linux | v3d/v4 C UIs, z50play4k, IIP playback, ~1 min boot; **sound** (WM8962 via SIO6, PLL3, HDMAC1 researched); EX-MCU power-off; 33A/33B/33B.2; SEGA/SEGA2/RETRO3 | `z50-linux/src-linux4-*`, `research-2026-12/`, [`docs/dec2026/`](../docs/dec2026/) |
| Linux | 33B.2 + RETRO3. The original ZIP has nine files. A clean card also needs DESK3D.SFS and MEDIA3D.SFS. [Verify all 11 files](https://github.com/n510z/z50-linux/blob/main/README.md). | [SFS](releases/linux/desktop-layers-33B2) |
| USB camera control | `z50_remote.py`, `livecore.py`, fwpatch, XL PTP monitor | [`z50-firmware-re/mv10-workspace/`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace) |
| Project state | experiment memory, stages S1–S239, roadmap, owner summaries | [`project-state-2026-12-16/`](project-state-2026-12-16/) |

## 2. Old gaps (already present before Dec 07)

- Series S113–S125 and S132–S153 "absent from logs": the stage index now gives rows for 35 of them with primary sources → [`project-state-2026-12-16/11-Z50-STAGES-RU.md`](project-state-2026-12-16/11-Z50-STAGES-RU.md).
- S157/S162/S164–S166 "raw logs only": analysed in [`mv10/docs`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs) and [`emulator/reports`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/reports) → `z50-firmware-re/mv10-workspace/docs/`, `z50-qemu-emulator/workspace-2026-12-16/reports/`.
- Emulator chronicle stopped at S167; `S158…S230-STATUS-RU.md` → `z50-qemu-emulator/workspace-2026-12-16/`.
- QEMU overlay in `patches/` was the November version (9 files) → Dec 15 overlay and 14 model headers.
- [`emulator/docs`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/docs) (106), [`mv10/docs`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs) (50), `mv10/*.md`, raw research rounds `isledovania` (793), Linux r1–r102 history (483), `linux2` (31), [`firewere/docs`](workspace-archive/firewere-docs/), `zf-research` → `workspace-archive/` and the repo folders above.
- Releases: `github` had only `make_release.py` scripts and descriptions → `releases/`.

## 3. Deliberately NOT included

Stock Nikon firmware and extracted stock EG; commercial game ROMs (only our own `SCROLL.NES`); personal card
data (`Z50LINUX/` Wi-Fi passwords, Bluetooth pairings, home image; `card-backup`; `DCIM`); third-party mirrors
([`mv10/sources`](nikon-research-landscape/docs/sources-mirror-index.md), `mv10/external`, Socionext PDFs, TRON forum dumps); build caches; camera videos (except two
short owner clips); files > 5 MB in source trees (> 2 MB in research folders).

## 4. Open as of Dec 16

- [YA](https://github.com/n510z/z50-sd-mods/blob/main/experiments/ya-isp/README.md). XZ wait reproduced and late ISP recovery tested in Unicorn. The author confirmed testing YA on a Nikon Z50. This test did not measure physical cold-start timing.

XZ still needs physical V5 and ZC3 tests, LCD badge checks and an OG30 row retest. Open Gate: early STOP at 4096×2560, 4176×2784
and UHD 40p QEMU/LV only, no 10-minute takes, XZ has [two menu modes](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.md) below 4096. Linux: RETRO3 and 33B.2 not
installed on a camera; full SNES speed with sound not reached; HDMAC1 audio DMA, ALSA, BT audio, HDMI and sensor capture remain unverified in this kit. Emulator: audio is silence; IIP timing is a model.

## 5. Build history through XM

See the [38 patch and 34 source builds](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/REBUILD-REPORT.md) for the subsequent XZ audit.

- Documentation map — [DOCS-MAP.md](DOCS-MAP.md); every updated repository has a `GUIDE` and a `DOCS-INDEX` (all documents by
  topic) in Russian and English: z50-sd-mods, z50-open-gate, z50-linux, z50-qemu-emulator, z50-firmware-re (catalogue only).
- Firmware building — [z50-sd-mods/FIRMWARE-BUILD.md](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.md) and `z50-sd-mods/tools/z50fw/z50fw.py`: the 27
  builds WE…XM are rebuilt from stock firmware byte-for-byte by patches (our bytes only, ~700 KB); own builds from recipes; all 23
  original builders WP…XM were rerun from github2 with matching SHA-256 ([REBUILD-REPORT](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/REBUILD-REPORT.md)).
- Added the missing builder input for WP…WW: `z50-sd-mods/builds/sd-menu-mod/out/Z50-MOD-card.zip` (card files only).
