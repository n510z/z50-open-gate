# Sony ZV-E10 USB repos

[Русская версия](sony-zve10-usb-repos.ru.md)

> Archival document. Original: [`Z:\proshivka\mv10\docs\40-SONY-ZVE10-USB-REPOS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/40-SONY-ZVE10-USB-REPOS-RU.md), 2026-11-22.

> Update 2026-11-22: r39 booted; USB still does not work. The results, the corrections of earlier
> conclusions and r40 are in document 42 of the source tree (document not included in this repository;
> the path and the explanation are in "Provenance").

## 40. The Sony ZV-E10 as the key to the Z50 USB, a survey of the ZV-E10 repositories and what to take from them

Date: 2026-11-22. After the failures of r29c, r30, r31 (code 43). The sources were downloaded into the
local sources mirror (12 repositories, zips of the default branches) and the GPL kernel of the Sony
ZV-E10 2.02 (3.0.27, from the Sony server
`prodgpl.blob.core.windows.net/download/DI/ZV-E10_Ver.2.02/linux-kernel.tar.gz`; only the USB parts were
unpacked) — the workspace paths are in "Provenance".

## 1. The main point: the Sony CXD90045 has the same USB block as the Z50

| What | Sony ZV-E10 / A6400 (CXD90045) | Z50 (EXPEED 6) |
|---|---|---|
| DWC3 | 0xF0200000, GSNPSID 0x5533290A | 0x2AA00000, 0x5533290A |
| GHWPARAMS1 | 0x0160C93B | 0x0160C93B (bit for bit) |
| ADDITIONAL PCNTL1 (base+0x20000) | TXVREFTUNE=3 → 0x403 | 0x2AA20000 = 0x403 |
| ADPADDR/ADPDATA (base+0x31080) | 0x1026 / 1 | 0x2AA31080 = 0x1026 / 1 |
| GUSB3PIPECTL | 0x11080002 | 0x11080002 |
| Link/PHY resets | CLKRST_3 IPRESET2_SET bit 9 (ARESETN), bit 10 (PHY) | 0x2B100000 = 0x100 → 1 ms → 0x101 (EG FUN_103697CA) |
| **The AXI-master clock of DWC3** | **CLKRST_3 IPCLKEN1_SET bit 14 (USB30DRD_ACLK)** | **absent in the EG USB code** → only during boot |

The Sony driver: `sony-zve10-gpl-2.02/src/linux-kernel/drivers/usb/f_usb/usb_otg.c:304-327` (the
Socionext/Fujitsu FUSB, the same IP as the Z50's f_usb30dr). Order: REFCLK (OTG+0x100 bit 16, SS only) →
IPRESET2 bit 9 → IPCLKEN1 bit 14 → PCNTL1 → IPRESET2 bit 10 → 20 ms → GUSB3PIPECTL → ADPADDR/ADPDATA.
A working bare-metal analogue (brings USB up from the post-boot-ROM state and enumerates on a PC):
`cokeenet_zve10-qemu/.../fastboot/stage1/src/{usb_phy.c,dwc3.c}`.

Conclusion: exactly the part of DWC3 that runs on ACLK is dead in our case (BMU: GEVNTADR, DEPCMDPAR,
GTXTHRCFG, GDBGBMU), while the link on the PHY clock is alive. The AXI clock/reset is not enabled under
SAPP.

## 2. Where this clock is in the Z50: 0x04281038–4C

These are the "clock enable / release from reset" words of the IP blocks with SET (+0x100) and CLR (+0x200)
aliases, like Sony's CLKRST (not GPIO pins, as believed earlier). The EG drivers toggle their bits via
`gpio_power_bits` 0x101D9250 (CLR) / 0x101D9288 (SET), desc = (word index << 16) | bit; the alias table
in RAM at 0xC1806D14, loaded from 0x11D14328. Call map: the `scan_clkrst.py` scratchpad (a list of ~200
sites: display, TG, app-a/b/c, kernel-a/b, svc-b). **None of the EG USB modules (0x10336000–0x10378000)
call it.**

Stock / SAPP: 0x38 0x00860B00/0, 0x3C 0x0F070052/0, 0x40 0xDD900900/0x800, 0x44 0xB03DB08A/0x00200000,
0x48 0x80/0, 0x4C 0x300BBBBB/0. The bits that exist in stock and are never toggled by any driver (they are
set once by 0x10053884 during boot): 0x3C 0x0F070000, 0x40 0xCC900100, 0x44 0xA019A000,
0x4C 0x20080A0B. r27 crashed when it set all the boot bits at once (including the TG/display bits).

## 3. The r32 probe (on the E: card)

`out/linux-r32`: the kernel/DTB of r29c (rampd=0, pgdump=1); the loader `--eg-clkrst`: PLL, domain 2/3
(like r28/r29c, when the link saw SOF), then through the SET aliases only the four masks above, one word
per mark (0xB6, 0xC1–0xC4), 20 ms, 0xA7. Domain 6/7 (r30) and CLKSTOP (r31) removed: in r30/r31 DSTS never
saw a SOF (0x920001, the link "disconnected"), in r29c it did. Test `sapp/test_r32_clkrst.py`.

Reading: it stalled at 0xC1..0xC4 → that word brings the card down, next split it by bits; if `RAM ALIVE` /
GEVNTADR holds → the cause is found, next g_serial; otherwise compare GDBGBMU and 0x04281038–4C with stock.

## 4. The repository survey (GitHub, "Sony ZV-E10" search, pages 1–3, 28 hits)

Downloaded (technically useful):

| Repository | What | Usefulness to us |
|---|---|---|
| cokeenet/zve10-qemu | ZV-E10 QEMU, BootROM-serial → bare-metal fastboot (DWC3 from scratch), a menu port | **The USB bring-up (above)**; QEMU techniques: fake-gles (`display/fake-gles`, a software framebuffer via the GPE ioctl), a boot card, eMMC rescue |
| dino2048/zv-e10-toolkit | the same fastboot stage1/stage2 + a Linux service, a BootROM dump | a duplicate of the USB code; backup/verification discipline |
| ivica00/bionz-x-research | a BIONZ X emulator (QEMU+Unicorn), a DWC3 model `qemu-a6400/qemu-overlay/hw/usb/cxd90045_dwc3.c`, UVC/PTP | a DWC3 2.90a model for the QEMU Z50 (a virtual host via a socket), `reports/a6400_hw_dump.txt` |
| chocotan/zve10-qemu, Markus-web/zve10-qemu-emulator | running the native AP, rendering the native 640×480 menu with software drawing | a technique for our emulator: intercepting `notifyDraw/drawFramebuffer` instead of modeling the display |
| nolan2628/ZVE10-Astra-Public | a UI port of the new generation, QEMU, AI-skills | the methodology of porting symbols/relocations between generations |
| qn06142/zv-e10-re | UVC/RAW over USB, open gate (unconfirmed on hardware), OSAL/UIPC | open gate: theory only (the tests were stopped, only color bars were confirmed); adds nothing to our S131 |
| nolan2628/Sony-ZVE-10-Camtool, XiaoQAQ10086, jaluma, dino2048/5GHz, ye-rm (an index) | service mode, backup properties, 5 GHz, languages | "gate"/backup patterns for an installer; not directly related to USB/emulation |

Not downloaded (off-topic): Android remotes, photo booths, websites, OBS/Slack utilities, xrecord, vibegrade,
creators-app-patcher, tether-studio.

## 5. What is next

1. The r32 result. If USB comes alive — leave only the necessary bits in the loader (bisection over the
   4 words).
2. For the emulator: take the `cxd90045_dwc3.c` model as the basis of DWC3 in the QEMU tree of the
   [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator/blob/main/README.md) repository.

## Provenance

- workspace: [`mv10/docs/40-SONY-ZVE10-USB-REPOS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/40-SONY-ZVE10-USB-REPOS-RU.md) (this document), 2026-11-22.
- workspace: [Source index (`zve10-2026-11-22`)](../sources-mirror-index.md) — the 12 downloaded ZV-E10 repositories.
- workspace: [Source index (`sony-zve10-gpl-2.02`)](../sources-mirror-index.md) — the GPL kernel of the Sony ZV-E10 2.02
  (linux-kernel.tar.gz from the Sony server; only the USB parts were unpacked).
- Document numbers of the source tree in the text: "document 42" —
  [`Z:\proshivka\mv10\docs\42-USB-R39-RESULT-R40-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/42-USB-R39-RESULT-R40-RU.md) (the r39/r40 results; document not included in
  this repository). The artifacts named in the text — the loader `out/linux-r32`, the test
  `sapp/test_r32_clkrst.py`, the call map `scratchpad scan_clkrst.py` — are files of the source working
  tree and are not part of the collection.
