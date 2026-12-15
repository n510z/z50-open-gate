# evidence — pointer to the evidence tables

[Русская версия](README.ru.md)

The seventeen text evidence tables for the stock Z50 firmware (and sibling cameras for
comparison) live in the sibling repository
[z50-firmware-re, folder `evidence/`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/README.md);
a former copy here was removed as a duplicate. The scripts that produced the tables are
there too: [`tools/evidence-tools/`](https://github.com/n510z/z50-firmware-re/blob/main/tools/evidence-tools/README.md).
Contents:

| Table | What it contains | Tag |
|---|---|---|
| [arm926-ipcu-command-map.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/arm926-ipcu-command-map.txt) | the 115 commands of the ARM926 IPCU dispatcher: group/code, message and reply words; executed in Unicorn | [UNI] |
| [arm926-ipcu-handlers.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/arm926-ipcu-handlers.txt) | disassembly of all 115 IPCU handlers | [STATIC] |
| [cp15-register-reads.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/cp15-register-reads.txt) | counts of `MRC p15` instructions by register (MPIDR, SCTLR, ACTLR, CNTFRQ…) | [STATIC] |
| [irq-name-table-z50-z6-z30.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/irq-name-table-z50-z6-z30.txt) | GIC interrupt name tables of three cameras: Z50, Z6, Z30 | [STATIC] |
| [irq-name-table-z8-expeed7.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/irq-name-table-z8-expeed7.txt) | the interrupt name table of the Z8 (EXPEED 7), for comparing SoC generations | [STATIC] |
| [m10v-sdk-vs-z50-common-identifiers.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/m10v-sdk-vs-z50-common-identifiers.txt) | identifiers shared by the Z50 image and the public Socionext m10v SDK | [STATIC] + [SDK] |
| [z50-arm926-bt-adr-xrefs.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-arm926-bt-adr-xrefs.txt) | PC-relative references to the ARM926 BT-stack strings | [STATIC] |
| [z50-arm926-bt-string-xrefs.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-arm926-bt-string-xrefs.txt) | the same strings with their literal pools; the BCM4345C0 chip string | [STATIC] |
| [z50-arm926-cam-codes.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-arm926-cam-codes.txt) | decoding of the `CAM_*` codes (BT management, SPP, FTP, BLE/GATT, events) | [UNI] |
| [z50-boot-sequence.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-boot-sequence.txt) | the EG startup walkthrough: entry 0x10020000, SCTLR/ACTLR/VBAR setup, per-core stacks from MPIDR | [STATIC] |
| [z50-cp15-boot-disasm.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-cp15-boot-disasm.txt) | disassembly around the CBAR, CNTFRQ and ACTLR reads | [STATIC] |
| [z50-eg-arm926-ch2-callers.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-eg-arm926-ch2-callers.txt) | the IPCU channel-2 wrapper (0x1030cc1c) and all its call sites in EG code | [STATIC] |
| [z50-eg-bt-event-handlers.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-eg-bt-event-handlers.txt) | registrations of the BT event handlers in EG (codes 0x4000–0x510c) | [STATIC] |
| [z50-eg-bt-wrapper-callers.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-eg-bt-wrapper-callers.txt) | for each channel-2 command — the EG wrapper and its caller address | [STATIC] |
| [z50-eg-bt-wrappers-ch6.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-eg-bt-wrappers-ch6.txt) | the EG wrappers sending IPCU on channel 6 (the Bluetooth CAM API) | [STATIC] |
| [z50-egl-entry-table.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-egl-entry-table.txt) | the EGL name→function table (41 entries) | [STATIC] |
| [z50-openvg-egl-entry-table.txt](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-openvg-egl-entry-table.txt) | the OpenVG/VGU name→function table (111 entries) | [STATIC] |

The scripts of this repository that were previously used to produce the tables here are in
the [`evidence-scripts/`](../evidence-scripts/) folder; the discussion of "what follows from them" is in
[z50-firmware-re/docs/evidence-tables](https://github.com/n510z/z50-firmware-re/blob/main/docs/evidence-tables.md).

## Provenance

- workspace: [`mv10/evidence`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/evidence) — the originals of the tables (November 2026);
  the canonical copies live in the z50-firmware-re repository.
