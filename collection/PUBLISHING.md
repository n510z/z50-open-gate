# Publishing the collection on GitHub

[Русская версия](PUBLISHING.ru.md)

Step-by-step guide: turning the folders under [`Z:\proshivka\github2\`](./) into separate GitHub repositories, what goes into a Release and in which order. Run every command on a local disk (not on the network drive `Z:`).

**[Current Linux 33B.2 + RETRO3 release](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2)**. The original publishing plan follows. r102 and r103 are historical. Keep dumps, Nikon images and private data out of Git.

## 1. What the collection consists of

Every folder is a self-contained repository with a Russian and an English README:

| Folder | Contents | Release |
|---|---|---|
| `z50-open-gate` | Open Gate 3840×2560, video LUT, LUTLAB, `.cube` converter | firmware modules K1 / K1b |
| `z50-linux` | Linux port: drivers, kernel build, SD-card kits | complete image kit r102; the r103-ui candidate — only after acceptance on the camera |
| `z50-qemu-emulator` | QEMU camera emulator, experiment history, safety rules | — |
| `z50-sapp` | brick rescue through SAPP, forbidden operations | — |
| `z50-firmware-re` | EXPEED 6 container format, XOR masks, module rebuild, USB debugging | — |
| `z50-firmware-reconstruction` | readable reconstruction of the EG module: curated C from verified contracts, code map, build from sources, self-tests | EG-RECON.BIN, EG-RECON-V2.BIN images and two `.elf` files |
| `z50-ghidra` | decompiling with Ghidra: setup, pipeline, function index, symbol maps | — |
| `z50-sd-mods` | SD menu, apps, LUTs and Open Gate | Local YA build from C2.60 |
| `z50-apps-menu` | menu engine, launching NKA apps from the card, screenshot gallery | WO-A1 image |
| `z50-h264-codec` | hardware H.264 codec protocol | — |
| `z50-cpu-perf` | CPU facts, absence of FPU/NEON, clocking, performance | — |
| `nikon-research-landscape` | survey of external projects and index of the sources mirror (247 entries, snapshot of 2026-12-03) | — |

The files in the root ([`README.md`](README.md), [`README.ru.md`](README.ru.md), [`TIMELINE.md`](TIMELINE.md), [`TIMELINE.ru.md`](TIMELINE.ru.md), this guide, the `publishing/` folder) are the overview of the whole collection. They need their own "overview" repository (for example `nikon-z50-research`) or an organisation profile page.

## 2. What is already absent from the trees (and must not appear)

- stock Nikon firmware in any form, whole modules, dumps, the decompile tree, Ghidra projects;
- firmware derivatives — the modules K1/K1b and the image WO-A1 (they are described in the `release/README.*` of their repositories and are published only as Release assets);
- large build products — the kernel, initramfs, and also the research images `EG-RECON.BIN` / `EG-RECON-V2.BIN` (our own builds, but 31,404,090 bytes each: the code occupies 3,440 and 85,104 bytes, the rest is `0xFF` padding up to the size of the EG flash partition; see step 4.5);
- third-party binaries (the Bluetooth patch `BCM4345C0.hcd`, vendor PDFs).
- blocks taken from the stock firmware image (for example the 4096-byte patch-RAM table of the H.264 decoder): the driver reads it from the firmware image, it is never copied into the trees;

Every repository has a `.gitignore` that hides these classes of files. Check the list again before committing anyway (step 4).

## 3. Decisions to make before publishing

1. **Owner name** — the GitHub user or organisation. It is substituted into the links between repositories.
  2. **License.** A free license is chosen (the decision of the project maintainers of 2026-12-06): every repository except `z50-qemu-emulator` is published under GNU GPL v3.0 or later (the text is the `LICENSE` file in the root of each repository); `z50-qemu-emulator` under GNU GPL v2.0 or later (`COPYING`; `NOTICE.md` names the origin: the port derives from WonderLantern/z30-qemu). Files under another license keep it and are listed in the "License and rights" section of every README: the third-party code of WonderLantern/nikon-fw-key-tool (GPL-3.0) and abaeyens/qemu-expeed (GPL-2.0-or-later), kernel fragments (GPL-2.0) in `z50-linux`, T-Kernel 2.0 derivatives in `z50-ghidra` (T-Kernel headers: T-License 2.x) and `z50-firmware-reconstruction` (T-License 2.0). Whoever reuses the materials must name this repository and the original projects of the Credits sections. Read the license sections once more before uploading.
3. **Firmware derivatives and research images in Releases.** K1/K1b were verified by booting in QEMU only and were never flashed; the same applies to WO-A1. The EG-RECON images are our own builds from sources (v2 with the official T-Kernel 2.0 kernel under the T-License), executed in QEMU and Unicorn only; **they must never be flashed onto a camera**: the file is padded to the size of the whole EG flash partition, and flashing it would overwrite the entire module. Publishing derivatives of Nikon code is your decision and your risk.
4. **Private data.** Before publishing, search the copy of the collection for `C:\Users`, [`Z:\proshivka`](README.md) outside the "Provenance" blocks, IP addresses, names and logins, memory-card listings inside camera run logs.

## 4. Procedure

**4.1. Make a working copy of the collection.** Do not touch the original on `Z:`: there the links between repositories are relative and open "with a click" as long as the folders lie side by side.

```
robocopy Z:\proshivka\github2 C:\tmp\z50-publish /E
```

**Optional sanity check.** The script `publishing\audit.py` checks the whole collection: links, translation pairs, workspace paths outside provenance blocks, junk and files hidden by `.gitignore`.

```
python C:\tmp\z50-publish\publishing\audit.py C:\tmp\z50-publish C:\tmp\z50-audit-out
```

In the summary table every repository must show 0 for `brkLn` (broken links), `missP` (missing translation), `noXL` (missing language switch line) and `enCY` (Cyrillic inside an English file).

**4.2. Rewrite the links between repositories.** In the copy run the script — it turns every relative link to a sibling repository into the absolute URL `https://github.com/<owner>/<repository>/...`:

```
python C:\tmp\z50-publish\publishing\rewrite_cross_links.py C:\tmp\z50-publish <owner> --branch main --apply
```

Without `--apply` the script only prints what it would change. Links inside one repository are never touched. A second run changes nothing.

**4.3. Publish the repositories.** For every folder (example for `z50-sapp`):

```
cd C:\tmp\z50-publish\z50-sapp
git init -b main
git add -A
git status            # make sure there are no *.bin, *.bi, *.BIN, *.hcd or large images
git commit -m "Nikon Z50: SAPP brick rescue — documentation and tools"
git remote add origin https://github.com/<owner>/z50-sapp.git
git push -u origin main
```

Verify your account before pushing with `gh api user --jq .login`.

**4.4. Overview repository.** After step 4.2 the root [`README.md`](README.md), [`README.ru.md`](README.ru.md), [`TIMELINE.md`](TIMELINE.md), [`TIMELINE.ru.md`](TIMELINE.ru.md) already contain absolute links. Put them (and, if you wish, this guide) into a separate repository.

**4.5. Releases.** Four repositories have a `release/` folder with a bilingual instruction; three of them also have a build script:

| Repository | What goes into the Release | Where the source files come from |
|---|---|---|
| `z50-linux` | archive of the SD-card kit (kernel, initramfs, desktop layers) + `SHA256SUMS.txt`; the r103-ui candidate (build kit-7 of 2026-12-07) — publish only after acceptance on the camera: its manifest says `hardware_validation: pending` and the stand has no runs on that build | the r102 kit folder in the workspace; r103-ui — the kit-7 kit folder |
| `z50-open-gate` | modules K1 / K1b + `SHA256SUMS.txt` + `INSTALL.txt` | the module build folder in the workspace |
| `z50-apps-menu` | WO-A1 image + checksums | built by `wo-a1/build_apps_early_label.py` |
| `z50-firmware-reconstruction` | `EG-RECON.BIN`, `EG-RECON-V2.BIN`, `EG-RECON.elf`, `EG-RECON-V2.elf` — our own build products | built from the sources of the repository itself (`make image`, GNU Arm Embedded 15.2.1); sizes and SHA-256 are in its [`release/README.md`](../release/README.md) |

The exact arguments, file names and SHA-256 values are in the [`release/README.md`](../release/README.md) of each repository. The script takes paths as arguments and refuses to run when a checksum does not match. **Neither K1/K1b, nor WO-A1, nor the EG-RECON images were ever flashed onto a camera — and they must not be flashed.** Attach the resulting files to the repository's release on GitHub (Releases → Draft a new release).

**4.6. Check after publishing.** Open the README of every repository in the browser in both languages, click 2–3 links to siblings, open the screenshot gallery in `z50-apps-menu` and the `TIMELINE`. A few links of the form `../../z50-xxx/...` may remain in files added after the script ran — find them by searching for `(../../z50-` in the published trees.

## 5. Legal and safety

- Everything here is the result of independent research. Nikon does not support or endorse these materials; trademarks belong to their owners.
- Flashing modified modules and writing to the memory of a running camera can render the camera inoperable. Every hardware-related repository starts with a warning; [`z50-qemu-emulator/SAFETY.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/SAFETY.md) and `z50-sapp` are mandatory reading.
- Do not publish camera serial numbers, memory-card contents or logs containing personal data.
- Card contents get into logs unintentionally: the camera log `z50-linux/out/camera-runs/h264-clock-baseline.txt` contained a listing of the card root — it was removed before publishing (noted in [`z50-linux/docs/artifacts.md`](https://github.com/n510z/z50-linux/blob/main/docs/artifacts.md)). Check every new camera run log for card listings.
- The frames that show a room interior (20) and the desktop wallpaper are published by the decision of the project maintainers (2026-12-06). Look through every new photograph before adding it: nothing personal belongs in the repository.
- Emulator screen frames (720×480 OSD) are published in the orientation of the camera screen. The raw frames of some runs (the QEMU frames of 2026-12-04 in `z50-apps-menu`, the `boot_health.py`-recipe runs of 2026-12-06 in `z50-qemu-emulator`) are mirrored left-to-right — such frames are mirrored back, and the captions say so. The frame with the error dialog and "Err" is kept once — in `z50-qemu-emulator/images/boot-error-dialog.png`; `z50-apps-menu` points to it with a text link.

## Provenance

workspace: [`github`](./) (repository collection, 2026-12-06 — 2026-12-07); auxiliary check scripts — `C:\tmp\z50-audit-tools\` (`audit.py`, `normalize_tags.py`, `normalize_pairs.py`, `rewrite_cross_links.py`).

## YA · publishing z50-sd-mods alone

Keep `.gitattributes`, `BUILD-YA.cmd`, `YA*.md`, `experiments/ya-isp`, `tools/z50fw` and `builds/sd-menu-xz` including kit. From z50-sd-mods run `py -3.12 -B tools/pack_ya.py Z50-YA-builder.zip`. This subset builds YA and excludes the finished BIN and Nikon package. Attach the builder as a release asset. [User guide](https://github.com/n510z/z50-sd-mods/blob/main/YA.md). Address distribution of `YA-card.zip` containing Nikon code separately.
