# Handoff to the next agent · github2 collection (2026-12-16)

[Русская версия](AGENT-HANDOFF.ru.md) · map for people — [DOCS-MAP.md](DOCS-MAP.md) · chronology — [TIMELINE.md](TIMELINE.md)

**YA · early Picture Control candidate**. [Build and reports](https://github.com/n510z/z50-sd-mods/blob/main/experiments/ya-isp/README.md) · [YA kit](releases/firmware/EG1630YA-candidate/README.md). Tested in Unicorn. The `latest` command still builds XZ.

**XZ · 16 December 2026**. Two Open Gate recording modes and 17 shared LUTs. [CAM] Earlier XZ JPEG and MOV series. [UNI] Final ZC3 tables and CAL VIDEO V5. 38 patch builds and 34 source builders matched their images byte for byte.

[Recording and PLAY](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.md) · [JPEG and MOV measurements](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.md) · [Menu and CAL tests](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.md)

Use 36 for the next report. The registration example below is historical. XN is already taken. Preserve the curated release and refresh kit.sha256.json only after a new independent verification.

For the agent who continues the work: what is here, what is proven, **where new builds and research go**, and which
commands check everything. Read it in full before your first change.

---

## 1. State summary as of 2026-12-16

**What this is.** [`Z:\proshivka\github2`](./) is a collection of Nikon Z50 research repositories (EXPEED 6 / Milbeaut M10V,
firmware C2.60). It was assembled from [`Z:\proshivka\github`](./) (state of Dec 7) and the workspace [`Z:\proshivka`](README.md) (results up to
Dec 16). Every `z50-*` folder is a future GitHub repository. `releases/` holds GitHub Release attachments, not git trees.

**Evidence tags** (required in every new document and table):
`[CAM]` on the camera · `[QEMU]` real firmware in the emulator · `[UNI]` Unicorn bench · `[STATIC]` disassembly ·
`[HYP]` hypothesis. An emulator result is not a camera result; never mix them.

| Area | State | Key facts |
|---|---|---|
| **XZ** | 38 patch builds and 34 source builders matched their images byte for byte. | **XZ · 16 December 2026**. Two Open Gate recording modes and 17 shared LUTs. [CAM] Earlier XZ JPEG and MOV series. [UNI] Final ZC3 tables and CAL VIDEO V5. |
| **Open Gate** | [CAM] XR · DSC_0078. XM · USB · DSC_0071 | [UNI] XZ · 3840×2560 / 3216×2160 |
| **Linux** | 33B.2 + RETRO3. The original ZIP has nine files. A clean card also needs DESK3D.SFS and MEDIA3D.SFS. [Verify all 11 files](https://github.com/n510z/z50-linux/blob/main/README.md). | `[CAM]` [SNES with sound](https://github.com/n510z/z50-linux/blob/main/research-2026-12/linux3/docs/31-HANDOFF-Z50-LINUX-AUDIO-CPU-RU.md) ran on v32 with the temporary pcm33 process in RAM. The first v32 audio run exited with `status=4`. The 33B.2 + RETRO3 card includes NES, SNES and Sega. The RETRO3 test in QEMU used a PCM sink and cannot verify the camera speaker. |
| **Emulator** | QEMU 10.2.4 + Z50 models, Windows build | boot, menus, MOV recording, LUTs; see [z50-qemu-emulator/GUIDE.md](https://github.com/n510z/z50-qemu-emulator/blob/main/GUIDE.md) |
| **z50fw build tool** | [`z50-sd-mods/tools/z50fw/z50fw.py`](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/z50fw.py) | recovers the key from `Z_50_0260.bin` itself; rebuilds every build from stock byte for byte; own version in one command |

**Proven about firmware building** (Dec 16, [REBUILD-REPORT](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/REBUILD-REPORT.md)):
- 27 builds made from stock by patches match the 37 `EG1630*.BIN` images on disk and the 49 images inside ZIPs;
- the 23 original builders WP…XM, run in a clean tree, match byte for byte;
- the key recovered from `Z_50_0260.bin` alone was confirmed with the independent nikon-fw-key-tool decryptor;
- the card packed from the `builds/` folders matches the published `XM-card.zip`: 47 of 47 files.

**Open questions** — [GAPS-AUDIT.md, §4](GAPS-AUDIT.md#4-open-as-of-dec-16); roadmap —
[project-state-2026-12-16/14-Z50-ROADMAP-RU.md](project-state-2026-12-16/14-Z50-ROADMAP-RU.md).

---

## 2. Hard rules

1. **Never put into git trees**:
   - Nikon stock firmware and its modules (`Z_50_*.bin`, `eg1630_*.bi`, `z50-eg-stock*`);
   - `z50-sd-mods/tools/z50fw/.cache/` and `key.json`;
   - flash dumps and Ghidra projects;
   - game ROMs;
   - `Z50LINUX\` (Wi-Fi, BT, personal data);
   - the owner's video and RAW files.

   Derived `EG1630*.BIN` images go **only** into `releases/` (Release attachments). Trees carry `*.z50p.json` patches (our bytes only) and recipes.
2. No `[CAM]` without a camera report (take number, log, screen photo). "Built and booted in QEMU" is `[QEMU]`.
3. Documents are written **in Russian** with names ending in `-RU.md` / `.ru.md`. User guides (`GUIDE`, `FIRMWARE-BUILD`,
   `README`, `DOCS-MAP`, this file) come in RU + EN pairs.
4. Do not rename or move existing files: READMEs, catalogues and TIMELINE link to them. If you must, run `tools/check_links.py`.
5. No personal data of the owner (e-mail, name, camera serial, SSID) in documents.
6. On `Z:` (VMware shared folder) the Edit tool fails with `ENOENT fchmod`: write files whole (Write) or edit with a Python
   script. Run long builds on a local disk (`C:`).

---

## 3. Collection map: what is where

| Folder | Contents | Where new material goes |
|---|---|---|
| [`z50-sd-mods/`](https://github.com/n510z/z50-sd-mods) | SD add-on and LUT line: build sources, z50fw tool, documents | see `4 and `5 |
| `z50-sd-mods/builds/sd-menu-<x>/` | sources of one build: `build*.py`, `*.c`, `*.inc`, tests, `README-RU.md`, `report/` | new build = new folder, **without** `*.BIN` / `*.zip` except inputs the builders read |
| [`z50-sd-mods/tools/z50fw/`](https://github.com/n510z/z50-sd-mods/tree/main/tools/z50fw) | `z50fw.py`, `patches/chain.json` + `*.z50p.json`, `recipes/` | a new chain node via `z50fw.py add` (`4) |
| [`z50-sd-mods/docs/`](https://github.com/n510z/z50-sd-mods/tree/main/docs) | SD/LUT handoffs and camera results (`NN-Z50-…-RU.md`) | new SD menu / LUT / colour handoffs |
| [`z50-open-gate/docs/dec2026/`](../docs/dec2026/) | Open Gate: camera, limits, OG30, handoffs | new Open Gate reports |
| `z50-open-gate/tools/s<NNN>-tools/` | scripts of series S172…S174 (`s228_wide.py` etc.) | new series = new `s<NNN>-tools` folder with [`README.ru.md`](README.ru.md) |
| [`z50-qemu-emulator/workspace-2026-12-16/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) | emulator workspace snapshot: `S###-*.md` reports, [`docs/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/docs), [`tools/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/tools), [`emulator/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/emulator) | new stages: `S<number>-<topic>-RU.md`; after a big update — a new `workspace-<date>` snapshot |
| [`z50-qemu-emulator/patches/`](https://github.com/n510z/z50-qemu-emulator/tree/main/patches) | QEMU overlays and device models | model changes: new `models-<date>` folder |
| [`z50-linux/`](https://github.com/n510z/z50-linux) | [`src-linux4-stageB2`](https://github.com/n510z/z50-linux/tree/main/src-linux4-stageB2) (current sources), [`src-linux4-v32`](https://github.com/n510z/z50-linux/tree/main/src-linux4-v32), [`docs/`](https://github.com/n510z/z50-linux/tree/main/docs) + [`docs/dec2026/`](https://github.com/n510z/z50-linux/tree/main/docs/dec2026), [`research-2026-12/`](https://github.com/n510z/z50-linux/tree/main/research-2026-12) | sources into the matching `src-*`; handoffs into [`docs/dec2026/`](https://github.com/n510z/z50-linux/tree/main/docs/dec2026); run logs into [`research-2026-12/`](https://github.com/n510z/z50-linux/tree/main/research-2026-12) |
| [`z50-firmware-re/mv10-workspace/`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace) | USB remote, live tools, fwpatch, mv10 documents ([`docs/`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs)) | hardware RE, USB/PTP, memory, encoder |
| [`z50-firmware-reconstruction/`](https://github.com/n510z/z50-firmware-reconstruction) | readable C reconstruction of EG, [`include/`](https://github.com/n510z/z50-firmware-reconstruction/tree/main/include), [`src/`](https://github.com/n510z/z50-firmware-reconstruction/tree/main/src) (used by `build_nka.py`) | new reconstructed functions and headers |
| [`z50-ghidra/`](https://github.com/n510z/z50-firmware-re/tree/main/z50-ghidra) | decompilation pipeline, function index | new symbol maps |
| [`z50-sapp/docs/`](https://github.com/n510z/z50-sapp/tree/main/docs) | SAPP, rescue, forbidden operations | anything about recovery and dangerous operations |
| [`z50-apps-menu/`](https://github.com/n510z/z50-apps-menu), [`z50-h264-codec/`](https://github.com/n510z/z50-h264-codec), [`z50-cpu-perf/`](https://github.com/n510z/z50-cpu-perf) | NKA apps, H.264 codec, CPU | by topic |
| [`nikon-research-landscape/`](nikon-research-landscape/) | overview of external projects | new external sources |
| `project-state-YYYY-MM-DD/` | whole-project snapshot (experiment memory, stages S1…, roadmap) | at a major milestone — a new dated snapshot; leave the old one |
| [`workspace-archive/`](workspace-archive/) | old workspace layers | unsorted old material; nothing new |
| `releases/firmware/EG1630<x>/` | image, manifest, `release.json`, `<x>-card.zip`, `<x>-update.zip`, `README-RU.md`, `report/` | every released build (`4.4) |
| `releases/linux/updates/NN-<name>-from-<base>/` | Linux update packs with README and rollback | new pack = next number `NN` |
| [`releases/luts-and-sd-addons/`](releases/luts-and-sd-addons/), [`releases/emulator-windows/`](releases/emulator-windows/) | card add-on sets and the emulator build | new sets in a dated folder |
| [`tools/`](tools/) | collection assembly and checks (`6) | — |

**Document numbering** `NN-Z50-<TOPIC>-RU.md` is shared by `z50-open-gate/docs/dec2026`, `z50-sd-mods/docs` and
`z50-linux/docs/dec2026` (source: [`Z:\proshivka\open+lut`](https://github.com/n510z/z50-sd-mods/tree/main/docs)). The last number on Dec 16 is **35**; the next is **36**.

---

## 4. A new firmware build (e.g. XN), step by step

Below `G = Z:\proshivka\github2`; the build author's workspace is [`Z:\proshivka\open+lut\sd-menu-xn\`](https://github.com/n510z/z50-sd-mods/tree/main/builds/sd-menu-xn).

### 4.1 Sources
Copy [`open+lut\sd-menu-xn\`](https://github.com/n510z/z50-sd-mods/tree/main/builds/sd-menu-xn) → `G\z50-sd-mods\builds\sd-menu-xn\` without `out\*.BIN`, `*.zip` and `card-backup\`.
Copy the reports (`report\*.json`) and the build's `README-RU.md`. Re-running `tools\assemble-github2.ps1` does this
(it walks every `open+lut\sd-menu*`).

### 4.2 Register it in the chain (one command, verification built in)
```powershell
cd G\z50-sd-mods\tools\z50fw
py z50fw.py add XN Z:\proshivka\open+lut\sd-menu-xn\out\EG1630XN.BIN --parent XM `
   --note "what changed; camera status" `
   --workspace open+lut/sd-menu-xn/out/EG1630XN.BIN --builder sd-menu-xn/build_xn.py `
   --package D:\nikon\Z_50_0260.bin
```
- `--parent auto` (default) picks the closest known build and prints the candidates. If the builder reads a specific
  parent, name it explicitly.
- The command writes `patches/XN.z50p.json` and a `chain.json` node. It then rebuilds XN from stock through the new node
  and saves only on a byte-identical match. The same image under another name is refused.
- If the name is taken (a second revision), use a suffix as with `XH-R2`: `add XN-R2 … --file EG1630XN.BIN`.

### 4.3 Verify the sources (the builder produces the same image)
```powershell
py z50fw.py workspace --package D:\nikon\Z_50_0260.bin --gcc-bin <xpack-gcc-15.2.1-1.1>\bin -o C:\z50ws
py z50fw.py verify --ws C:\z50ws                 # all builders; expect "N / N builders byte-identical"
py z50fw.py verify --ws C:\z50ws --only XN       # only the new one
```
If the new builder needs files outside `builds/` (as XF needs s174-tools and WP…WW need `Z50-MOD-card.zip`), add them to
the collection and to `cmd_workspace` in `z50fw.py`, then verify again. Add the result as a table in
[REBUILD-REPORT.md](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/REBUILD-REPORT.md).

### 4.4 Release
1. `G\releases\firmware\EG1630XN\` holds:
   - `EG1630XN.BIN`;
   - `EG1630XN.json` (the builder's manifest);
   - `release.json` (`revision`, `camera_verified`, `crc16`, `files` {name: sha256}, `archives`);
   - `XN-card.zip` (exactly one BIN + add-ons);
   - `XN-update.zip` (update from the previous build);
   - `README-RU.md` and `report\`.

   A card can be packed with:
   ```powershell
   py z50fw.py card <BIN> --addons ..\..\..\releases\firmware\EG1630XM-latest\XM-card.zip --file <new files> -o XN-card.zip
   ```
2. Do not rename old folders (`EG1630XM-latest` stays). Mark the "latest" build in the README tables.
3. `py tools\release_sha.py` rewrites `releases\firmware\SHA256.txt`.
4. Steps 1 and 3 in one command: `py tools\new_release.py firmware XN --bin … --card XN-card.zip --update … --manifest … --parent XM --title "…"`.

### 4.5 Documents (RU + EN pairs where they exist)
| File | What to add |
|---|---|
| [`z50-sd-mods/README.md`](https://github.com/n510z/z50-sd-mods/blob/main/README.md) · [RU](https://github.com/n510z/z50-sd-mods/blob/main/README.ru.md), section "Builds" | a row: build, date, change, status with tag |
| [`releases/README.md`](releases/README.md) · [RU](releases/README.ru.md), [`firmware/`](releases/firmware/) section | a row with the release folder and status |
| [`z50-sd-mods/GUIDE.md`](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.md) · [RU, §1](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.ru.md#1-какую-сборку-выбрать-на-16122026) "Which build" | only if the recommendation changes (camera-tested or a defect found) |
| [`z50-open-gate/GUIDE.md`](../GUIDE.md) · [RU](../GUIDE.ru.md) mode table | only for new, tagged Open Gate facts |
| [`TIMELINE.md`](TIMELINE.md) · [RU](TIMELINE.ru.md) | a row: date, event, result, area, tag, link |
| [`GAPS-AUDIT.md`](GAPS-AUDIT.md) · [RU, §4](GAPS-AUDIT.ru.md#4-что-остаётся-открытым-на-16122026) | closed and newly opened questions |
| handoff `NN-Z50-…-RU.md` | in [`z50-sd-mods/docs/`](https://github.com/n510z/z50-sd-mods/tree/main/docs) or [`z50-open-gate/docs/dec2026/`](../docs/dec2026/) (next number) |

### 4.6 When the owner has tested it on the camera
Update the status in:
- the README "Builds" table;
- `release.json` (`camera_verified: true`);
- the chain node `note` (`add XN … --force` with the same image, or edit the JSON);
- TIMELINE and GUIDE.

Record the take and the conditions: mode, duration, card, battery.

---

## 4a. Other areas: emulator, Linux, Open Gate, LUTs, apps

Groundwork: templates in [templates/](templates/README.md); `tools/new_doc.py` creates a document with the next number in
the right folder; `tools/new_release.py` lays out a release with checksums and a README. The catalogues already know future
numbers: stages S231+ and documents No. 33+ land in the "new" sections without rule changes.

### Emulator (QEMU)
| Step | How |
|---|---|
| model sources | [`Z:\proshivka\emulator\emulator\qemu`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/emulator/qemu) and `models` → `z50-qemu-emulator/patches/qemu-overlay-<date>` and `models-<date>` (new date, never touch old folders) |
| Python code, tools, logs | a new snapshot `z50-qemu-emulator/workspace-<date>` after a big update (change the date in `$em` of [`tools/assemble-github2.ps1`](tools/assemble-github2.ps1)); small updates go into the current snapshot |
| build | [`prepare_z50.py`](workspace-archive/from-c-desktop/emulator/emulator/prepare_z50.py) → `rebuild_fast.py` (MSYS2 in `C:\msys64`), details in [`z50-qemu-emulator/docs/build.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/build.md) |
| stage report | `py tools/new_doc.py stage "<topic>"` → `S240-…-RU.md`, `S241-…` |
| check | stock (`z50fw.py extract`), WO and the latest build: boot to the shooting screen, MENU, MOV recording |
| Windows release | copy the new build into [`releases/emulator-windows/`](releases/emulator-windows/) (`emulator\.build\build\qemu-system-arm.exe` + DLLs, `*.py`, `qemu\`, `models\`, `run-live-camera.ps1`) → `py tools/new_release.py emulator --stages "S240–S24x"` → fill the `CHANGES-RU.md` entry and the README date; new switches go into the `z50-qemu-emulator/GUIDE` table |
| rule | an emulator result is always `[QEMU]`; the "model limits" section of a report is mandatory |

### Linux
| Step | How |
|---|---|
| sources | [`Z:\proshivka\linux4-stageB2`](https://github.com/n510z/z50-linux/tree/main/src-linux4-stageB2) → [`z50-linux/src-linux4-stageB2`](https://github.com/n510z/z50-linux/tree/main/src-linux4-stageB2) (without `kit`, `py`, `runs`, `output`, `updates`); a new major line → `z50-linux/src-<name>` |
| build kit (`kit`, `py`) | `releases/linux/build-kit-<name>/` |
| update pack | `py tools/new_release.py linux-update <NAME> --base <BASE> --zip <pack.zip> --sources <sources.zip> --log QEMU-*.log` → `releases/linux/updates/07-<NAME>-from-<BASE>/` (`SHA256.txt`, `archives.sha256`, `Verify.ps1`, README); fill "what's new" |
| complete card | a new `releases/linux/Z50-Linux-<VERSION>-FULL/` like `Z50-Linux-33B2-RETRO3-FULL` (card ZIP, `SHA256.txt`, `ZIP-SHA256.txt`, README-RU, notes); update the file list and the check command in `z50-linux/GUIDE` `1–2 |
| camera test | `py tools/new_doc.py camera-test "<version>" --area linux`; then the statuses in `z50-linux/GUIDE` `4 |
| handoff | `py tools/new_doc.py handoff "<topic>" --area linux`; run logs → `z50-linux/research-2026-12/<topic>/` |

### Open Gate
- A new mode or result: `new_doc.py camera-test … --area open-gate` (camera) or `handoff` (analysis). The single mode
  status table is [`z50-open-gate/GUIDE.md`](../GUIDE.md) · [RU](../GUIDE.ru.md); update it and TIMELINE.
- A new script series → `z50-open-gate/tools/s<NNN>-tools/` with [`README.ru.md`](README.ru.md) (the catalogue picks up any `s<digit>…` folder).
- Mode profiles and bitrate in the menu are `mode|…` / `rate|…` lines in `MOD01.Z50`; release them as an add-on set.
- Never carry a USB-path result over to the menu without its own test (as happened with 3840×2560).

### LUTs and card add-ons
- Source `.cube` files → `releases/luts-and-sd-addons/cube-sources/`; pack with `pack_cube.py X.cube X.Z3D`.
- A set: `py tools/new_release.py addons <NAME> --src <folder> --builds "WP…XN"` (CFG and BIN files are dropped).
- A new file type or `MODxx.Z50` command — extend the table in `z50-sd-mods/GUIDE` and `builds/sd-menu-mod/API-RU`.

### NKA apps and games
- App sources → `z50-apps-menu/` or the folder of the build that ships them; built `.NKA` → an add-on set.
- Never commercial game ROMs; our own `.NES` programs (like `SCROLL.NES`) are fine.

### Reverse engineering and reconstruction
- Functions, addresses, structures → `z50-firmware-re/mv10-workspace/docs/`, `z50-ghidra/`; reconstructed C → `z50-firmware-reconstruction/`.
- `z50-firmware-reconstruction/include` and `src` are compiled by the firmware builders (`build_nka.py`): after changes there,
  always run `z50fw.py workspace` + `verify` (all builders must stay N / N).

### Groundwork: next steps (from [GAPS-AUDIT](GAPS-AUDIT.md) `4)
| Area | Next | How to record |
|---|---|---|
| firmware | XZ autonomous long takes, PLAY crop, CAL VIDEO V5 | `camera-test --area sd-mods`, a new build per `4 |
| Open Gate | IIP backlog in 4096×2560; 10-minute 4096×2304 takes; sensor coverage measurement; standalone Open Gate firmware | `camera-test --area open-gate`, series `s<NNN>-tools` |
| Linux | 33B.2 + RETRO3 on the camera; sound via HDMAC1-DMA; ALSA; full-speed SNES with sound | `camera-test --area linux`, `linux-update` |
| emulator | audio model (silence now); IIP timings from camera data | `new_doc.py stage`, `new_release.py emulator` |

---

## 5. Where research goes

| Material | Place | Name |
|---|---|---|
| emulator stage report | [`z50-qemu-emulator/workspace-2026-12-16/`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) | `S<NNN>-<TOPIC>-RU.md` |
| camera result, Open Gate | [`z50-open-gate/docs/dec2026/`](../docs/dec2026/) | `NN-Z50-<TOPIC>-RU.md` |
| SD menu, LUT, colour, add-ons | [`z50-sd-mods/docs/`](https://github.com/n510z/z50-sd-mods/tree/main/docs) (general) or `builds/sd-menu-<x>/README-RU.md` (one build) | `NN-Z50-…-RU.md` |
| add-on format and API | [`z50-sd-mods/builds/sd-menu-mod/`](https://github.com/n510z/z50-sd-mods/tree/main/builds/sd-menu-mod) (`API-RU`, `LIBRARY-RU`) | — |
| Linux handoff, audio, hardware | [`z50-linux/docs/dec2026/`](https://github.com/n510z/z50-linux/tree/main/docs/dec2026) | `NN-Z50-…-RU.md` |
| Linux run logs | `z50-linux/research-2026-12/<topic>/` | — |
| Linux update pack | `releases/linux/updates/NN-<NAME>-from-<BASE>/` + `README-RU.md`, `SHA256.txt`, rollback | — |
| hardware RE, memory, encoder, USB/PTP | [`z50-firmware-re/mv10-workspace/docs/`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs) | `NN-<TOPIC>.md` by mv10 numbering |
| reconstructed EG code | [`z50-firmware-reconstruction/`](https://github.com/n510z/z50-firmware-reconstruction) | — |
| camera rescue, dangerous operations | [`z50-sapp/docs/`](https://github.com/n510z/z50-sapp/tree/main/docs) | `.ru.md` + `.md` |
| external projects and cameras | [`nikon-research-landscape/`](nikon-research-landscape/) | — |
| whole-project snapshot | `project-state-<date>/` (new folder) | `00-INDEX…`, `10-…MEMORY`, `11-…STAGES`, `14-…ROADMAP` |
| scripts of an experiment series | `z50-open-gate/tools/s<NNN>-tools/` or `builds/sd-menu-<x>/` | with [`README.ru.md`](README.ru.md) |

After adding documents:
```powershell
cd Z:\proshivka\github2
py tools\gen_docs_index.py      # rebuild DOCS-INDEX of every repository
py tools\check_links.py         # 0 broken links
```
`gen_docs_index.py` sorts files into sections by the **first matching path regex**. The rules now cover emulator stages up
to S230 and builds up to XM. For S231+ or a new topic, add a rule to that repository's list; otherwise the file lands in the
last section. Add a new source folder to the first argument of `build(...)`.

**Pictures.** Put a frame or chart next to its report (the repository `images/` or an `*-evidence` folder), with no faces or personal data. Add the best ones to your repository's [`GALLERY.ru.md`](../GALLERY.ru.md) + [`GALLERY.md`](../GALLERY.md): an item with a tag (`[CAM]`/`[QEMU]`/`[STATIC]`), ``…` width="640">` and a caption — what is visible and what proves it. `py tools/check_links.py` also checks `<img src>`.

---

## 6. Collection tools

| Command | What it does |
|---|---|
| `z50-sd-mods/tools/z50fw/z50fw.py make RECIPE --package Z_50_0260.bin` | own version + card archive in one command (automatic key) |
| `… z50fw.py build NAME\|all` / `info` / `diff` / `apply` / `card` / `fixcrc` | released builds, checks, patches, card |
| `… z50fw.py add NAME IMAGE --parent --note --workspace --builder` | register a new build (`4.2) |
| `… z50fw.py workspace` + `verify --ws` | tree for the original builders and their check (`4.3) |
| `… z50fw.py new NAME --base XM` | recipe template |
| [`tools/gen_docs_index.py`](tools/gen_docs_index.py) | [`DOCS-INDEX.md`](../DOCS-INDEX.md) · [RU](../DOCS-INDEX.ru.md) catalogues |
| `tools/check_links.py [files]` | relative link check |
| `tools/release_sha.py [folder] [--check]` | `SHA256.txt` of a release folder |
| [`tools/assemble-github2.ps1`](tools/assemble-github2.ps1) | re-assemble the collection from [`Z:\proshivka`](README.md) (adds and updates only); its Open Gate document list (`$ogDocs`) is fixed — add new numbers there |
| [`tools/assemble-releases.ps1`](tools/assemble-releases.ps1) | release layout |

Environment: Windows, `py -3.12`.
- The builders need `keystone-engine`, `capstone`, `unicorn`, `pyelftools`, `numpy` and `pillow`.
- The C parts need xPack arm-none-eabi-gcc 15.2.1-1.1.
- `z50fw.py` alone runs on plain Python 3.10+, without the builders.

---

## 7. Key firmware facts

- Package `Z_50_0260.bin`: SHA-256 `69745c9e8f3156e936918e62a4a1fad18e7078e9ea3b95d8b8e08144b1542e49`.
- Stock EG `eg1630_026000.bi`: 31,404,090 bytes, SHA-256 `57e834fac8f921c18c99abe0b1469edbaca71cb1957794bb9f138bd223d30fc1`.
- Address = offset + `0x10020000`.
- The last 2 bytes are a big-endian CRC-16/XMODEM (`crc_hqx(whole image, 0) == 0`).
- New code is appended at the end of the image.
- Install: exactly one `EG1630*.BIN` in the card root → MENU → SETUP → Firmware version, battery ≥ 30 %.
- XM: SHA-256 `9da748669619739b16141a605440eafe347a97f2c7fe10807ffc58f145cb6373`, 31,457,010 bytes.
- Bitrate and Open Gate profiles change **without firmware**: `rate|…` and `mode|…` lines in `MOD01.Z50` (average
  60–150 Mbit/s, peak ≤ 180).
- Build tree and parents — `z50fw.py` / [FIRMWARE-BUILD.md, §3](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.md#3-step-1--stock-eg-and-any-published-build).
- USB debugging: what each build can do, how to add your own PTP sub-command — [USB-DEBUG.md](https://github.com/n510z/z50-sd-mods/blob/main/USB-DEBUG.md); slot addresses and room for code — `z50fw.py info <BIN>`.

---

## 8. Checklist before you finish

- [ ] new sources in `builds/sd-menu-<x>/`, no BIN/ZIP;
- [ ] `z50fw.py add` done, `verify --ws` shows N / N, REBUILD-REPORT extended;
- [ ] release in `releases/firmware/EG1630<x>/`, `release_sha.py` run;
- [ ] rows in README "Builds", `releases/README`, TIMELINE (RU + EN), GUIDE and GAPS-AUDIT where needed;
- [ ] research documents in their folders, with evidence tags;
- [ ] `gen_docs_index.py` and `check_links.py` (0 broken);
- [ ] no stock firmware, `.cache`, `key.json`, ROMs or personal data in the trees:
      `Get-ChildItem -Recurse -Include Z_50_*.bin,eg1630_*.bi,key.json,z50-eg-stock* -Force`.
