# Nikon Z50 documentation map (2026-12-16)

[Русская версия](DOCS-MAP.ru.md) · collection overview — [README.md](README.md) · what github2 added — [GAPS-AUDIT.md](GAPS-AUDIT.md)

**[YA firmware and complete SD kit](https://github.com/n510z/z50-sd-mods/blob/main/YA.md)** · [SHA-256](releases/firmware/EG1630YA-candidate/SHA256.txt) · [PC builder](https://github.com/n510z/z50-sd-mods/blob/main/YA.md)

YA · [Build from one repository](https://github.com/n510z/z50-sd-mods/blob/main/YA.md). Experimental build tested in Unicorn. `latest` produces XZ.

**[Linux with desktop, 11 files](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2)**

**XZ · 16 December 2026**. Two Open Gate recording modes and 17 shared LUTs. [CAM] Earlier XZ JPEG and MOV series. [UNI] Final ZC3 tables and CAL VIDEO V5.

[XZ download](releases/firmware/EG1630XZ/README.md) · [Recording and PLAY](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.md) · [JPEG and MOV measurements](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.md) · [Menu and CAL tests](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.md)

**Build guides**. [SAPP on a PC](https://github.com/n510z/z50-sapp/blob/main/README.md) · [Linux with NES, SNES and Sega](https://github.com/n510z/z50-linux/blob/main/README.md) · [XZ from C2.60](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.md) · [Evidence](EVIDENCE.md). Run [Verify all 11 files](https://github.com/n510z/z50-linux/blob/main/README.md) to include both Linux layers.

## I want to…

| Task | Guide | Ready files |
|---|---|---|
| **YA from one repository** | [Build and copy to SD](https://github.com/n510z/z50-sd-mods/blob/main/YA.md) | [Card kit](https://github.com/n510z/z50-sd-mods/blob/main/YA.md) · [Builder](https://github.com/n510z/z50-sd-mods/blob/main/YA.md) |
| install firmware with the SD menu, own LUTs, guides, apps | [z50-sd-mods/GUIDE.md](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.md) · [gallery](https://github.com/n510z/z50-sd-mods/blob/main/GALLERY.md) | [releases/firmware](releases/firmware), [releases/luts-and-sd-addons](releases/luts-and-sd-addons) |
| **build firmware myself**: any version WE…XZ or my own | [z50-sd-mods/FIRMWARE-BUILD.md](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.md) | the [z50fw.py](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/README.md) tool, patches and recipes next to it |
| **USB debugging** through our firmware: connecting, clients, adding your own command | [z50-sd-mods/USB-DEBUG.md](https://github.com/n510z/z50-sd-mods/blob/main/USB-DEBUG.md) | channel reference — [usb-debugging.md](https://github.com/n510z/z50-firmware-re/blob/main/docs/usb-debugging.md) |
| shoot Open Gate (3840×2560, 3216×2160) | [z50-open-gate/GUIDE.md](../GUIDE.md) · [gallery](../GALLERY.md) | [z50-open-gate/tools](../tools) |
| run Linux, NES/SNES/Sega games, the player | [z50-linux/GUIDE.md](https://github.com/n510z/z50-linux/blob/main/GUIDE.md) · [gallery](https://github.com/n510z/z50-linux/blob/main/GALLERY.md) | [releases/linux](releases/linux) |
| run the camera emulator on Windows | [z50-qemu-emulator/GUIDE.md](https://github.com/n510z/z50-qemu-emulator/blob/main/GUIDE.md) · [gallery](https://github.com/n510z/z50-qemu-emulator/blob/main/GALLERY.md) | [releases/emulator-windows](releases/emulator-windows/README.md) |
| rescue a camera that does not power on | [z50-sapp/docs/rescue-guide.md](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.md) | — |

## Document catalogues (classified by topic)

| Repository | Catalogue | Topics |
|---|---|---|
| z50-qemu-emulator | [DOCS-INDEX.md](https://github.com/n510z/z50-qemu-emulator/blob/main/DOCS-INDEX.md) | start here; stages S158–S170, S174–S191, S193–S213, S214–S230; specs; firmware internals; Open Gate S109–S143; USB/PTP; apps and audio; external sources |
| z50-open-gate | [DOCS-INDEX.md](../DOCS-INDEX.md) | state and handoffs; camera results S228–S238; 4176/40p; M10V width limits; OG30; other cameras; emulator and overclocking; tools |
| z50-linux | [DOCS-INDEX.md](https://github.com/n510z/z50-linux/blob/main/DOCS-INDEX.md) | builds and updates; sound; speed, 4K, hardware; experiment log; v3d/v4 line; retro and power |
| z50-sd-mods | [DOCS-INDEX.md](https://github.com/n510z/z50-sd-mods/blob/main/DOCS-INDEX.md) | LUT/LOG theory; handoffs and camera results; add-on format and API; prototypes; builds WO…WZ and XA…XZ |
| z50-firmware-re | [DOCS-INDEX.md](https://github.com/n510z/z50-firmware-re/blob/main/DOCS-INDEX.md) | development; EXPEED 6 hardware; Open Gate and PDAF; LUT; USB; Linux/SAPP/LCD; emulator; recovery |
| whole collection | [project-state-2026-12-16](project-state-2026-12-16/README.ru.md) | experiment memory, stages S1–S239, roadmap (Russian) |
| chronology | [TIMELINE.md](TIMELINE.md) | November — December 16, 2026 |

## Evidence tags

`[CAM]` — confirmed on the camera · `[QEMU]` — real firmware executed in the emulator · `[UNI]` — Unicorn bench ·
`[STATIC]` — from disassembly · `[HYP]` — hypothesis. An emulator result is not a camera result.

## For developers and agents

[AGENT-HANDOFF.md](AGENT-HANDOFF.md) — state summary, rules, where new builds and research go, how to register and verify
builds (`z50fw.py add` / `verify`), how to refresh catalogues and links.
