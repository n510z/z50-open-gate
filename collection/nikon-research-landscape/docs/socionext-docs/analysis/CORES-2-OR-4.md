# How many cores does the EXPEED 6 (Nikon Z50) have: 2 or 4? Can some be "turned off"?

[Русская версия](CORES-2-OR-4.ru.md)

> Archival document. Original: Z:\proshivka\mv10\socionext-docs\analysis\CORES-2-OR-4-RU.md, 2026-11-13.

Date: 2026-11-13. It complements [`mv10/REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) (sections 1–3).
Method: static analysis of the decrypted Z50 image only
(`emulator/firmware/extracted/z50-eg-stock.bin`, base 0x10020000) plus official Socionext documentation
from [`mv10/socionext-docs/`](../). The camera was not touched.
Scripts: [`mv10/tools/find_secondary_core_start.py`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/tools/find_secondary_core_start.py), [`mv10/tools/find_bl_xrefs.py`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/tools/find_bl_xrefs.py), [`mv10/tools/dump_ranges.py`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/tools/dump_ranges.py).

Markers: **[STATIC]** — proven by image bytes (reproducible with a script), **[CALC]** — a conclusion, **[HYP]** — a hypothesis.

## 1. The short answer

**The firmware sees and uses exactly 2 Cortex-A7 cores — proven by the bytes of the image.**
"The same chip, but 4 cores" is a different chip: SC2000/M10V. According to the new Socionext documentation
found in a fresh batch of Socionext documents, SC2000 is **4× Cortex-A7 @ 650–660 MHz** with H.265 4Kp60 —
different addresses, different IRQ numbers and a different codec. The Z50 is a separate custom die for which
2×A7 is a normal configuration per Socionext's custom-SoC catalogue, not a "gutted SC2000".

Can 4 cores physically sit under the hood with two "turned off"? Silicon cannot be proven from firmware —
but there is **not a single piece of evidence in favour of it**, and the indirect evidence is all against it
(section 5).

## 2. How the firmware starts the secondary cores [STATIC]

The boot part of the EG:

| Address | What it does |
|---|---|
| `0x10020000` | reset vector: `b 0x1002bc88` (common to all cores) |
| `0x1002bd2c` | `mrc p15,0,r0,c0,c0,5` (MPIDR), `and r0,#0xf` — core identification; stack layout, 0x4000 per mode and core |
| `0x1002bd94` | `cmp r0,#0; bne 0x1002bf90` — all cores with id≠0 go into waiting |
| `0x1002bf90` | **waiting loop:** `wfe`; while `[0x04008FFC] != 0xBABEBABE` — spin; afterwards — zero the word, `dmb`, `b 0x100200ac` |
| `0x100200ac` | common core entry: MPIDR again, `and #0xf`, `cmp #0`; core 0 takes its own path, the rest — `0x100200c8` |
| `0x100200c0` | core 0: `bl 0x1002c0c0` — reset/clean of the whole data cache by CLIDR (the disassembly confirms: iterating CLIDR levels, `dccisw`) |
| `0x100200c4` | core 0: `bl 0x1002d840` — **release the other cores** |
| `0x1002d840` | the only writer of the mailbox: `str 0xBABEBABE → [0x04008FFC]`, `dsb`, **`sev`**, `bx lr` |
| `0x100200c8` | every core (secondary ones included): `bl 0x10020270` |
| `0x10020270` | secondary-core preparation: memcpy of per-CPU data (`0x10172fb4` — a plain memcpy), another cache reset `0x1002c0c0`, TTBR0 switch `0x1002d6c0`, then into the OS kernel |

Key facts:

1. **The mechanism is single and universal.** The literal mailbox address `0x04008FFC` occurs in the image exactly
   2 times (the waiting loop itself and the writer), and the magic `0xBABEBABE` — also 2 times, in the same pair.
   There is no second "mailbox" for cores 2/3 in the image — script `find_secondary_core_start.py`.
2. **`SEV` wakes all cores at once.** The writer does not address a specific core — everyone waiting wakes up.
   The logic does not limit the core count: the loop in `0x100200ac` handles any id.
3. **The writer is called once and only from the core-0 path** (`bl` from `0x100200c4`) — script `find_bl_xrefs.py`.
   There is no "for CPU1..CPU3" iteration because it is not needed: however many cores entered the WFE loop
   after reset — that is how many wake up. The core count is decided **not by the firmware but by the reset/ROM
   stage**, which is not part of the firmware file.
4. There is no "id ≥ 2 → stop" check on the secondary-core path: `0x10020270` → memcpy/cache/TTBR0 → into the OS kernel.
   The limiter lives in the OS configuration itself (item 3 of section 3).

## 3. What actually fixes the number "2" [STATIC]

| Limiter | Value | Source |
|---|---|---|
| T-Kernel SYSCONF | `TSysPrNum = 2`, `TKerPrNum = 2` | the SYSCONF table at `0x10552080`, see [`REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) §10.1; for comparison: the SC2000 SDK (`sources/m10v_ca7_rtos/config/kernel_cfg.cfg`) — `TSysPrNum 4` |
| IRQ name table | only `CA7_CPU0_*`, `CA7_CPU1_*` — no `CA7_CPU2/3` | [`evidence/irq-name-table-z50-z6-z30.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/irq-name-table-z50-z6-z30.txt) |
| Core composition | `2× Cortex-A7 + ARM926EJ-S` | [`evidence/z50-cp15-boot-disasm.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-cp15-boot-disasm.txt) (the A7/A15 GIC layout, Generic Timer), [`firewere/docs/ARM926-RU.md`](../../../../workspace-archive/firewere-docs/ARM926-RU.md) |
| The project emulator | models 2 cores (SMP T-Kernel, shared state on 2 CPUs) | [`emulator/AGENTS.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/AGENTS.md) |

A T-Kernel with TSysPrNum=2 creates per-CPU structures for 2 cores only. If 3–4 cores came out of reset,
cores 2/3 would pass `0x100200ac` and land in per-CPU data that does not exist — the stock firmware cannot run
on such a configuration. In other words, **from the point of view of the whole software stack the chip is dual-core**.

## 4. Why "4 cores is about SC2000, not about us" [STATIC/CALC]

The new Socionext documentation (copies in `mv10/socionext-docs/pdf/`) and the web research
(details and links: `WEB-RESEARCH-RU.md`):

| Document | Fact |
|---|---|
| `SC2000-press-release-2017-01-05-jp-A7-quad-660MHz.pdf` (socionext.com; SHA-256 `d31894b0ada9ea221a0036d90c434e72811f5b15243e854d0459cbe68ff92ccf`) | the official Socionext press release: SC2000 = **ARM Cortex-A7 Quad, 660 MHz** |
| `SC2000-M10V-SNA-Info-spec-table-2018.pdf`, `downloads/AD04-00113-3E_Milbeaut_SC2000.pdf` | the full table: CPU CortexA7-Quad **650 MHz**, 28 nm, LPDDR3, 1.2 Gpix/s, H.264 4Kp30 / HEVC 4Kp60 |
| `downloads/AD04-00104-1E_Milbeaut_MB86S27.pdf` | M-8M: 2× Cortex-A5 @ 400 MHz, H.264 **FHD120/4K30** — the codec 1:1 as the Z50's |
| `Camera-Solution-Catalogue-AD04-00101-1E-2016-Milbeaut-lineup.pdf` | the Milbeaut camera lineup: MB86S27 = 4K/30p H.264, MB91696B, MB86S22, MN2WS03101 = 4K/60p H.265 etc. |
| `PG06-00119-1E-Custom-SoC-ASIC-catalog-Socionext.pdf` | how Socionext builds custom SoCs: the number and type of cores are the **customer's choice** (a catalogue example: 2×A15 + 2×A7); the ARM9 core (our ARM926EJ-S) is in their IP line too |
| LKML 2014, DTS of the **MB86S7X** platform (`downloads/mb86s70-dts-lkml-2014.html`) | a production Socionext platform on **2× Cortex-A7** (MB86S73; MB86S70 — big.LITTLE 2×A15+2×A7) with **GIC CBAR 0x2C000000 — the same address as the Z50's** |

Bottom line: Socionext has both a 4-core camera chip (SC2000) and a **production 2-core platform
(MB86S7x) with the same GIC base as the Z50**. The dual-core EXPEED 6 is a normal platform configuration,
not a "lobotomised SC2000". By addresses/IRQs/codec EXPEED 6 matches no public chip
(proven in [`REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) §2) — a custom variant: the MB86S7x platform + a camera
ISP/codec of the M-8M generation + an ARM926 for connectivity.

## 5. Assessing the hypothesis "4 cores, 2 switched off" [CALC/HYP]

What can be claimed:

- **Impossibility is not proven from firmware** — the core count is done by the stage before the EG
  (ROM/boot), which is not in the file.
- BUT: the hypothesis has no supporting evidence, and four arguments against it:
  1. **Nikon scales by chips, not cores**: the Z6 II / Z7 II carry **two** EXPEED 6 chips. If the silicon
     allowed a cheap "enable 2 more cores", the second chip would be unnecessary.
  2. **The codec is narrower than SC2000's**: the HEVC block, Image DSP, GPU and 3 of 4 sensor inputs are gone.
     These are not "fuses" but a different IP composition — that is how a separate die is made, not an existing one cut down.
  3. **The address map and GIC are not SC2000's** (the Z50 GIC is at `0x2C000000`, M10V's at `0x1D001000`):
     even if this were "the same die with fuses", the IRQ/address table would have to match — it does not.
  4. Neither the T-Kernel config nor the per-core IRQ routing table contains a "4" anywhere.
- Even in the fantastic scenario of "enabling the hidden cores" one would have to: change TSysPrNum,
  rebuild the kernel's per-CPU data, the stacks, the IRQ routing table and guess whether the ROM releases
  cores 2/3. That is an OS-kernel rebuild, not a patch — and the gain is limited: the codec/ISP are
  hardware blocks independent of the CPU anyway.

## 6. What this gives the emulator [STATIC]

- The 2-core model is correct; no need to change it to 4.
- The boot order in the model should follow the hardware: core 0 → cache flush (`0x1002c0c0`) →
  write `0xBABEBABE` to `0x04008FFC` + `SEV` (`0x1002d840`) → the secondary core exits WFE, reads MPIDR again,
  memcpy of per-CPU data (`0x10172fb4`), cache flush, TTBR0 switch (`0x1002d6c0`), enters the OS kernel.
- `SEV` is global: if a 3rd/4th core ever appears in the model (for experiments), it will wake up too —
  there is no limiter in the code; the limiter is in SYSCONF.

## 7. What remains unknown

- Silicon: whether a 3rd/4th Cortex-A7 physically exists on the die. The only answer is a teardown/die shot —
  no open-source die identification for the EXPEED 6 exists (checked by web research on 2026-11-13).
- Core clock: in SC2000 — 650–660 MHz; the A7 clock of EXPEED 6 cannot be derived statically; it needs a
  measurement on the camera (for example, via the Generic Timer — against a cycle counter in the emulator
  it will not work — only on hardware).
