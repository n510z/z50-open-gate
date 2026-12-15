# zhaoo/m10v: an analysis of the repository for transferring techniques to a T-Kernel camera

[Русская версия](zhaoo-m10v.ru.md)

> Archival document. Original: Z:\proshivka\mv10\sources\zhaoo_m10v, 2026-11-13.

Analysis date: 2026-11-13. Source: `<workspace>\mv10\sources\zhaoo_m10v` (a clone of the GitHub zhaoo/m10v, the main branch per `.git`). The work was read-only (grep, ls). Nothing was written into the repository and nothing was run.

Legend:
- **[DOC]** the statement is taken from the given file and line.
- **[HYP]** my inference or hypothesis, not written directly in the repository text.
- **[NOTFOUND]** the search returned no result.

The limitations of the analysis are given at the end of the file (section 9).

---

## 1. What this project is

**[DOC]** `README.md:7` — "Ricoh GR 固件定制工作台" (a web tool for generating modified Ricoh GR firmware). `README.md:15` — supported are **GR III / IIIx** (a common workbench), **GR IV** and **GR II** (separate adapters).

**[DOC]** `README.md:17` — it is stated directly that this is an unofficial tool; flashing can lead to a failure to boot, data loss or breakage, and recovery is not guaranteed.

**[DOC]** `README.md:56-59` (the "Machines and status" table) — GR III: "Street Edition 2.10 / `fwdc239b.bin`"; GR IIIx: "1.60 / `fwdc243b.bin`"; GR IV: "1.11 / `fwdc248b.bin`"; GR II: "3.00 / `rg2_v003.frm`". The status of the GR IV and GR II is marked as "not yet checked on a real camera" (`README.md:58-59`).

**[DOC]** `README.md:105-113` — the official files are not part of the project; the user places them into `bin/` personally.

**[DOC]** `README.md:164-171` — the directory structure: `web/` (pages), `node/` (the HTTP service, verification, assembly), `native/` (native code per model: menus, effects, saving), `scripts/` (assembly, export, analysis), `tests/` (native and ARM tests), `docs/` (research, acceptance, releases).

**[DOC]** `README.md:90` — the requirements: Node.js 20+ (24 recommended), Python 3, **LLVM clang and LLD**. `README.md:96` — the Python packages: `pillow numpy capstone unicorn`. Hence the tooling: native code is built via clang, analysis and **ARM emulation via Unicorn**, disassembly via Capstone.

**[DOC]** `README.md:177` — the "Reference projects": gr-custom-tool, GRLife, gr3-film-mods, darkslide-gr. The project license is GPL-2.0 (`README.md:177`, `LICENSE`).

**[DOC]** `README.md:175` and `docs/research/m10v-name-origin.md:5-7` — the name "m10v" is taken from `/etc/hostname` inside the Linux root (INITFS, ROMFS → initramfs gzip/cpio) of the official GR III firmware: `m10v`. This is an important fact: **the Linux root in the INITFS exists** (see section 5; the GR III firmware — the container section).

**[DOC]** `THIRD_PARTY_NOTICES.md:3-5` — the code of `m10v_core/profile.py` and `m10v_core/codec/` for the GR III is derived from gr-custom-tool (DoYitNow), GPL-2.0-only. `THIRD_PARTY_NOTICES.md:26-31` — for the GR II, the UNITY decoding was made according to the public research gr2-boot (lc2425150); **the code was not copied**, the format was verified on our own firmware.

**[DOC]** `THIRD_PARTY_NOTICES.md:62-67` — `vendor/gr4/` contains a snapshot of gr-custom-tool (the GR IV core in Python and the native code).

**[DOC]** `THIRD_PARTY_NOTICES.md:83-89` — the digital soft focus (HDF) coefficients are taken from idontknownihil/Ricoh-GRMod (`core/src/fw/clarity.ts`); the addresses and the GR III integration were implemented independently.

**[DOC]** `SAFETY-TOOLS.md:3` — the verification tools only read data: they do not write to the SD and do not control the camera. `SAFETY-TOOLS.md:30-34` — the exit codes: 1 = refusal, 2 = an offline match, but not verified on the device; `installation_allowed` is always false.

**[DOC]** `SAFETY-TOOLS.md:58-60` — the web service puts the builds into a queue (by default one worker thread, up to 4 jobs in the queue); after a build, a full rebuild and a byte comparison are performed again.

**[DOC]** `docs/superpowers/specs/2026-10-11-m10v-multi-camera-firmware-platform-design.md:7-21` — the intended principles: isolation of the rules per model, model determination by content (hash, structure), immutable input data, independent build verification, atomic output; the statuses "offline_verified / reference_verified / hardware_verified" are distinguished.

**[HYP]** There is no direct mention of "Nikon" or "Z50" in the checked texts. One match of the word Nikon was found in `web/gr3/community-data.json` (the line was not shown by the tool, not analyzed). No connection to Nikon was found in the project.

---

## 2. Facts from docs/research/gr4-gr2-port-evidence.md (read in full)

File: `docs/research/gr4-gr2-port-evidence.md`, 97 lines. Date of the record: 2026-10-14. It is stated that these are only offline proofs on the input files, not a check of flashing 刷机 (line 3).

### GR IV (lines 16-51)
- **[DOC] line 18**: the input — SHA-256 `a2f664df…`, 38,648,776 bytes, internal version 1.11.10.7. The decoding produced 67,948,280 bytes, **2,765 frames, 13 sections**. Reassembling the container from the original compressed frames **matched the input byte for byte**.
- **[DOC] line 20**: RTOS = 20,785,856 bytes, the load address `0x53000000`. The copy at startup: ROM `0x5437b640` → RAM `0x55000000`, length `0x57480`. It is stated that for the GR III the copy source and length are different, so **the static RAM addresses do not carry over from the GR III to the GR IV**.
- **[DOC] line 22**: the GR IV menu addresses (`0x533cc78c/0x533cc794` via MOVW/MOVT, the counter `0x533cc7a4`), the name and icon functions `0x5337f824`, `0x53380fac`, the color profile request `0x53912cf4`.
- **[DOC] lines 27-39** — debugging of the capture buffer: the recipe virtual function table `0x53f85050`, the allocation function — the 43rd element of the table `0x5370e804`. A Unicorn emulation of the official constructor and allocation code. The working zone at allocation adds 905,536 or 451,648 bytes, that is **not a fixed 64 bytes** (line 35). The capture call point `0x537035c8`, the original BL address `0x538dd430` (line 37). Conclusion: from the GR III parameters one cannot guess the GR IV layout (line 35).
- **[DOC] line 43** — **function interception without a trampoline on every instruction**: for 27 getters/setters/defaults and 8 identification functions the official code has no branching wrappers, so in M10V **35 "continuing stubs"** were built: each original instruction executes once, then control returns to the original entry point +4. The "one instruction at a time" variant, so the original semantics are preserved.
- **[DOC] line 45** — the GR IV color tables: 4 pointer tables, `MOV R2,#34` = 34 columns. They are read from RAM after the copy at startup.
- **[DOC] line 49** — 5 "M10V SLOT 1..5" were built on the basis of the Positive Film template, build 1.11.10.10. It is noted that these are **not** real M10V effects (line 49).
- **[DOC] line 51** — the candidate SHA `6570b616…`.

### GR II (lines 53-97)
- **[DOC] lines 55-61** — the input SHA `3643850f…`, 14,033,920 bytes. The UNITY container: the magic at zero, the total length and the record count — big-endian fields `0x20/0x24`. A header of 2048 bytes, records of 64 bytes with `0x40`. The records: `b01firm6` (0x800, 7,896,704 bytes, the "XOR breakdown"), `rg2_v001up` (a nested UNITY, 0x788800), `b01firm8` (nested, 0x789000).
- **[DOC] line 63** — **XOR encryption**: the key per payload starts at `0xf8e69612`; after every 512 bytes `0xbe39b193` is added (modulo 2^32), then an XOR over 32-bit big-endian words. Encryption and decryption are symmetric; headers and tails are preserved.
- **[DOC] line 65** — the resource catalog in the decoded file from `0x786000`, 121 records of 64 bytes. The offsets are **relative to the 512-byte volume header** (line 67, a +0x200 correction). Example: `A:/cpu1/cp1.bin` starts at `0xee110f10` in big-endian ARM (line 67).
- **[DOC] line 69 (the requested line)** — the resources include a CPU1 program. The main CPU update program contains ARM/Thumb big-endian instructions and **SOFTUNE REALOS/ARM markers**. The ARM little-endian environment of the GR III cannot be embedded directly. This is the only place in the project where REALOS is named. There is no mention of the GR II as T-Kernel in this file.
- **[DOC] lines 73-75** — the component header fields: the data length `0x164`, the file length `0x168`, the checksum field `0x16c`. CRC32, Adler32, the byte sum, the 16/32-bit sums and XOR **did not match** the field at the time of writing (line 75). Later (see section 3) the algorithm was found.
- **[DOC] lines 84-85** — the header-check function `0xa0057684` was analyzed in ARM/Thumb big-endian code. The low 7 bits of each byte are compared; the high bit is ignored.

---

## 3. The docs files read (other than research/gr4-gr2-port-evidence.md)

Below, the read files are listed with their key facts. They were read in full or in part (the line limit is given).

### 3.1 The GR II checksum and container (a full analysis)
File: `docs/research/gr2-checksum-loader-2026-10-20.md` (117 lines, read in full).
- **[DOC] lines 7-15** — the GR II update-verification algorithm was found: `checksum = sum(payload[i] * (2 + (uint32(initial_position + i) % 6))) mod 2^32`. This is **not CRC32 and not a simple sum**. The position of the weights is continuous across all the 128 KB read blocks. The remainder modulo 6 is computed via modular-inverse multiplication (line 15).
- **[DOC] lines 17-23** — the address table for the GR II and GR III: the entry into the weighted check, the comparison, the remainder function, the reference values (`b01firm6` GR II = `0xA3A80234`, `b01firm8` GR II = `0x826A5E33`; GR III: `0x7C565038` and `0x7B62E1A9`).
- **[DOC] lines 25-29** — verified on 4 full payloads of the official image; the boundary lengths (0, 1, 3, 511, 512, 513, 131073 bytes), a wrong expected value and a 32-bit overflow were checked.
- **[DOC] lines 41-45** — the record loader: 16 records of 5 large 32-bit fields; the first 15 copy the data to the destination address and zero the range (fields 4/5 are **not free memory**, line 43). Example: record 0 — the file offset 0x200, the destination `0xA0020400`, the length `0xA46C4`.
- **[DOC] lines 62-66** — the normal GR II boot path: `0xA0020944` → `0xA0022E28` → `0xA0056722` (the loader by the record index). Record 14 initially occupies 4 bytes; this is named as the point for one's own initialization (line 66).
- **[DOC] lines 70-79** — the capacity of the update area: 256 sectors per block × 512 bytes = 131,072 bytes per block. The payload limit for b01firm8 = `0x81FC00` bytes, for b01firm6 = `0x7FFC00` bytes. The `bCheckRomSize` check was not disabled (line 79).
- **[DOC] lines 83-85** — the ABI of the RTC_GetTime real-time clock: it returns 12 bytes, the year u16, the other fields u8, then big-endian u16; R0 = the second, not a success flag (line 83).
- **[DOC] lines 97-101** — the GR II file API: open `0xA002C70E`, read `0xA002CA98`, write `0xA002CC4A`.
- **[DOC] lines 112-117** — the exact indexed loader `0xA0056722`; for record 15 a copy of 0x3C54 bytes from `0x5D5600` to `0x400` was performed, with zeroing of `0x4054..0x785F`.

### 3.2 The GR III checksum and format (fragments)
- **[DOC] `m10v_core/codec/container.py:4`** — "Offline update-container fields and additive checksums". `container.py:11-13` — `sum32` (the addition of 32-bit words; the length is aligned to 4). `container.py:20` — `repair_last_word` (a recalculation of the last word). `container.py:27-49` — `inspect_container` (the container fields, `footer_checksum`, `additive_sum32`).
- **[DOC] `m10v_core/codec/frames.py:11-22, 75, 113, 173-176`** — the frame error, the decoding of the frame body, `decode_payload`, the check of the checksum of the decoded stream (`decoded stream checksum is invalid`, line 113), `framed_container` (lines 173-176).
- **[DOC] `skills/m10v-firmware-safety/references/firmware-safety.md:23`** — when reusing compressed frames it is **mandatory to take into account the back-reference window of up to 8191 bytes**.
- **[DOC] `docs/research/gr3-firmware-safety-audit-2026-11-03.md:18`** — the verification includes: the SHA of the whole file, the model project field, the external label, the encoding and decoding lengths, the termination of the compressed frames, the internal and external checksums, the order and lengths of the sections, the CPU check and the version copies. Recomputing some of the checksums alone does not prove the correctness of the content.
- **[DOC] `gr3-firmware-safety-audit-2026-11-03.md:41`** — the GR III 2.10 sections BOOTPARA, DRAMPARA, PARTPARA, M0, BOOT, LINUX, INITFS, ICONBIN, FDRVPARA — unchanged; **RTOS, SRIC, CPU, SHELLCMD, RES were changed**. In the CPU 28 bytes changed: `0x7c` (the checksum), `0x91..93` (the version), `0x12b..0x13e` (opaque 20 bytes), `0x5135` (1 byte).
- **[DOC] `gr3-firmware-safety-audit-2026-11-03.md:43`** — the addresses do not shift by a single offset between versions 2.10 and 2.20 (examples: `0x5313d850→0x5313d8e0`, `0x5351ea9c→0x5351eb8c`). Copying the addresses from an old version is impermissible.
- **[DOC] `firmware-safety.md:19-22`** — version 2.20 of the RTOS is 320 bytes larger; the initialization copy source shifted `0x5407b540 → 0x5407b640`; the copy size `0x3a080 → 0x3a0c0`. A limitation is mentioned: **a 128 MiB container does not mean that as much is available in the camera** (line 22).

### 3.3 The GR II boot, RAM and heaps (native-memory)
File: `docs/research/gr2-native-memory-capture-2026-10-20.md` (the first 80 lines read).
- **[DOC] line 7** — the C heap: `0xA0798000..0xA0900000`. The initializer `0xA00A07E2` builds the control header and the free-block list; **this area must not be taken as free**.
- **[DOC] line 9** — the technique: in the emulated RAM the initial literal is raised to `0xA0800000` and the initializer is run again, yielding 1 MiB of free heap. From this one can see how the heap is narrowed to free up space.
- **[DOC] line 11** — a separate RTOS pool: 2 MiB from `0xA0900000` (`0xA0024BCA` → `0xA0024B68`). This is a **different** allocator; the freeing must not be mixed.
- **[DOC] line 17** — `native/gr2/m10v_startup.S`: saving the context, calling the native initialization, restoring the registers, returning to `0xA0020ABC`. It is stated that this is a bridge for a specific 8 bytes, **not a general trampoline for the GR III** (an explicit statement).
- **[DOC] lines 23-33** — the GR II JPEG request layout: the fields `+0x00` (Y), `+0x04` (output), `+0x08` (width/height), `+0x0D` (format 2→4:2:2, 3→4:2:0, 4→4:4:4), `+0x18/+0x1C` (U/V), `+0x20/+0x24` (pitch). The chroma pitch defaults to `align16(width/2)`, the luma pitch is twice as large (line 33).
- **[DOC] lines 43-46** — the big-endian bridge: `armeb-none-eabi`, ARMv4T, soft-float, an ELF32 BE32 check (BE8 is rejected), `scripts/build_gr2_runtime.py`.
- **[DOC] line 75** — the GR II MPU/cache initialization code was analyzed against the TRM of the ARM946E-S (a reference to `documentation-service.arm.com`). Hence, for the GR II the project names the **ARM946E-S**, not the Cortex-A9.
- **[DOC] lines 78-80** — the private SD files: writing is allowed only into two logs; the package files are read-only.

### 3.4 The GR III firmware: calls via direct addresses, SVC, T-Kernel
Files: `docs/research/gr3-device-capture-bottleneck-2026-10-18.md` (read in full, 69+ lines), `docs/research/gr3-capture-profile-2026-10-18.md` (a fragment via Grep), `native/gr3/m10v_capture_profile.h` (in full).
- **[DOC] `gr3-device-capture-bottleneck-2026-10-18.md:13`** — **this is the only place where a system call was found**: the facade function `0x53050b7c` executes `svc #6` with the service number `0x80510100`. The exception vector `0x53000008 → 0x53071780`, the SVC6 branch `→ 0x5307119c`. The dispatch table pointer `0x530716d4` → the value `0x53090fa0`. The signed index `-32687`, the table element `0x530710e4 → 0x53067c24`.
- **[DOC] `gr3-device-capture-bottleneck-2026-10-18.md:15`** — the function `0x53067c24` is **identified as getting the T-Kernel operating time** (getter operating time; the unit is milliseconds, per the TRON specification). The support: reading the 64-bit global `0x557f25b8` and its increment by the `TTimPeriod` period (`0x53051a78..80`, `0x557f0c68`, the configuration line `0x5406c0f4="TTimPeriod"`, line 15). The "ms" unit is confirmed by a reference to the TRON specification. The author explicitly writes that he does not guess the units from the function name.
- **[DOC] `native/gr3/m10v_capture_profile.h:8-14`** — a comment: "the SVC table directs `0x80510100` to `0x53067c24`, the T-Kernel operating-time getter function (ms)". `m10v_capture_profile.h:19` — the call via a function pointer to `0x53050b7cu`, without additional VFP/NEON state.
- **[DOC] `gr3-capture-profile-2026-10-18.md:13`** — the function `0x536afc5c` calls `0x53050b7c` with an 8-byte buffer (high/low); a result of 0 = success.
- **[DOC] `border_recovery_wait_guard-20261027.md:26`** — a wait via `0x536a9e8c(client+4, mask 0x400, NULL, timeout=0xFFFFFFFF)`, the timeout "forever" (`-1`). **[HYP]** by its signature (an object, a mask, NULL, a timeout) this resembles a T-Kernel event-flag wait (tk_wai_flg), but the repository text has no such name.
- **[DOC] `gr3-file-trace-owner-2026-10-18.md:3,5`** — the firmware functions are called by **absolute addresses** (`WriteStillFile` `534eb8b4`, the BL call `534e8828`). The file system manager — `0x535847d8` (`gr3-sd-library-abi.md:14`). **[HYP]** from these texts, the authors work with addresses and not with the OS API; the tk_* names are not used in the project.
- **[DOC] `gr3-recipe-owner-trace-2026-10-18.md:5`** — the memory allocation goes through a virtual call of pool #7 (`vtable+8`); the freeing — `vtable+0xc`. The call addresses were taken from the machine code.
- **[NOTFOUND]** `tk_cre_tsk`, `tk_slp_tsk`, `tk_cre_sem`, `tk_wai_sem`, `tk_sig_sem` and other `tk_*` names do not occur in the texts and code (a search over the whole repository, section 8).

### 3.5 Intercepting functions of the stock GR III firmware (the key techniques)
- **[DOC] `scripts/build_gr3_guides_hooks.py:6-12`** — ROM = `0x53000000`. The interception table: an address, the expected instruction (preimage), the name of the own function, the `link` flag.
- **[DOC] `build_gr3_guides_hooks.py:24-32`** — the rule: before a replacement it is checked that the **expected 32-bit word** stands at the address (otherwise an error); the target address must lie inside the own module and be aligned to 4. The replacement is either a direct address or `branch(address, target, link)` (BL/B).
- **[DOC] `build_gr3_guides_hooks.py:13-18`** — the menu table: the addresses of the **pointer-table entries** (`0x53b3dcc8…`) through which the menu calls the counting, drawing, applying, checking and summary functions. That is, the menu is changed by replacing pointers in the table, not instructions.
- **[DOC] `native/gr3/m10v_guides_hooks.S:5-27`** — the macros `save_args` (push r0-r3, ip, lr; saving the APSR) and `restore_args`. The `prologue_hook` template: save → `bl helper` → restore → `mov ip, sp` → `ldr pc, =continuation`. The continuation is the original address after the replaced instruction (for example, `0x53176820`).
- **[DOC] `m10v_guides_hooks.S:32-40`** — the "offset BL" (`BL 0x53393d28`): first the original instruction is restored and the native function is called, then control returns to the original dispatcher. The comment: "enter the original child dispatch once".
- **[DOC] `gr3-recipe-owner-trace-2026-10-18.md:9`** — **explicitly: a per-instruction arbitrary trampoline is not needed; only BL calls and virtual-table entries are patched; the body of the original function is not overwritten.** In total 13 patches (one BL in the factory, 6 BL to `535216d0`, 5 BL to `53521d14`, the vtable+70 entry at the address `53d0fd00`).
- **[DOC] `gr3-file-trace-owner-2026-10-18.md:5-9`** — the call of `WriteStillFile` (BL `534e8828`) is replaced by a wrapper that **checks the return address** (`534e882c`) in the outer frame before touching the external state; foreign callers go straight to the original function. The stack frame is extended by 16 bytes (`0x24 → 0x34`).
- **[DOC] `gr3-800t-hardware-trace-2026-10-13.md:29`** — the `BL` transition at `540bb008` is replaced by `eb0004fc`, that is, a jump to `0x540bc400`. The new code lies at `0x54000000` (an executable identical section); the page permissions were not changed.
- **[DOC] `gr3-menu-crash-2026-10-14.md:72`** — a diagnostic variant: a 16-byte ARM wrapper at the end of the module: when `tone<=22` — a tail call of the original icon handler (`tail trampoline`), otherwise — the own function.
- **[DOC] `gr3-800t-raw-bank-fix-2026-10-13.md:19`** — an adapter of 1672 bytes; the beginning was moved to `540BB020`, the call `540BB008` = `EB000004`.
- **[DOC] `border_recovery_wait_guard-20261027.md:38`** — **extending the object at allocation**: the worker-thread object is enlarged from the original size to 0x58 bytes **before its creation**; an extra tail with a tag, a client pointer and a flag. It is stated directly: **such an interception cannot be placed after an object of the original size has already been created**.

### 3.6 Laying out and linking the injected code
- **[DOC] `scripts/build_gr3_m10v_library.py:17-20`** — the GR III flags: `--target=armv7-none-eabi -mcpu=cortex-a9 -marm -mfloat-abi=soft -Os -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -fno-vectorize -fno-slp-vectorize -Wall -Wextra -Werror`.
- **[DOC] `build_gr3_m10v_library.py:23-26`** — when the image-saving code is built separately, `-O2` is used (`RENDER_FLAGS`), while the UI uses `-Os`; there are none for NEON and FPU (`soft-float`).
- **[DOC] `build_gr3_m10v_library.py:34-47`** — `capture_stock_rtos()`: the reference for the interceptions is taken **from the official firmware by SHA**; the RTOS SHA of the GR III 2.10 = `8a4eafcad…`, GR IIIx = `0f11b0d2…`.
- **[DOC] `build_gr3_m10v_library.py:50-51`** — `link_object`: an own **restricted ELF32 ARM relocater**: unknown sections, symbols, terms or relocation types — an error (fail-closed). The comment: "it does not use and does not imitate the mod templates of other cameras".
- **[DOC] `vendor/gr4/gr4_editor/toolchain.py:21, 162`** — GR IV: `armv7-none-eabi/cortex-a9/ARM/soft-float`.
- **[DOC] `vendor/gr4/gr4_editor/toolchain.py:148`** — the linker script for the checks: `SECTIONS { . = 0x10000; .text : { *(.text*) *(.rodata*) } /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment*) } }`.
- **[DOC] `toolchain.py:213-216`** — a **fixed address**: the script `. = <address>`, the symbols via `--defsym`, the entry point `--entry=firmware_asm_entry`, the assembler with `-mfpu=neon`.
- **[DOC] `vendor/gr4/gr4_editor/slots.py:160`** — the same, but `-nostdlib -Wl,-T,<ld> -Wl,--entry=registry_load`.
- **[DOC] `scripts/build_gr3_m10v_library.py:50-51`** — the comment states directly that the third-party linker templates of camera mods are not invoked and not imitated.
- **[DOC] `gr3-800t-hardware-trace-2026-10-13.md:28-29`** — **the placement site in the GR III**: the module is added to the **end of the RTOS** (`tail 24576 → 32768`), that is, into the extension (tail) of the original image. The addresses `540BC000..540BC340` (the logger), `540BC400..540BCD10` (the adapter). In another document (`gr3-800t-capture-contract.md:138`) it is said that the adapter is "inside the original extension page", and the core `0x540bb6b8` goes up to `0x540bc000`.
- **[DOC] `docs/research/gr3-menu-crash-2026-10-14.md:7`** — the M10V module in one of the builds is 475,744 bytes; the RTOS grew by 478,368 bytes, 27 interceptions.
- **[DOC] `gr3-sd-library-abi.md:37`** — the GR III resources in `RES` have the numbers 914 (with an SD) and 910 (without an SD); the limit is 512 KiB per allocation.
- **[DOC] GR II (`gr2-native-memory-capture-2026-10-20.md:43-46`)** — an own bridge `armeb-none-eabi`, ARMv4T, soft-float; an ELF32 BE32 check, one loadable segment with a limit, the export of addresses, a check for unresolved symbols.

### 3.7 Resources, the boot screen (GR III)
- **[DOC] `docs/research/gr3-power-images.md:9-16`** — the resources: `B:\Resource\Jpeg\StartUp.jpg` (16,687 bytes) and `GB_Diary.jpg` (112,509 bytes). The descriptor `{u16 width=720, u16 height=480, u32 path}`. **A RES resource with the letter `B:` is skipped by a normal update, so both the record name and the RTOS string are changed to `A:`** (line 16).
- **[DOC] line 20** — the JPEG is padded with JPEG comments to the fixed slot size; the EOI is in the last two bytes; then a full decoding for verification.
- **[DOC] line 35** — **showing the boot screen is not proven**: no direct call was found; `startup.display_verified` is `false`.

### 3.8 Logs on the SD (debugging without a UART)
- **[DOC] `docs/research/gr3-debug-mode.md:5-10`** — in debug mode four files of 4096 bytes are written to the SD: `M10VMN0.BIN`, `M10VMN1.BIN` (the menus), `M10VCP0.BIN`, `M10VCP1.BIN` (capture). Two page buffers with switching, a CRC on each page, the 63 latest events per channel.
- **[DOC] line 15** — the decoder: `python3 scripts/read_gr3_debug_log.py …`.
- **[DOC] line 20** — the log does not write images; if the SD fails or memory runs out, the writing is skipped; the log does not protect against a hang of the file-system driver.
- **[DOC] `gr3-800t-hardware-trace-2026-10-13.md:23-27`** — diagnostics via `C:\M10V8.BIN` (256 bytes, overwritten on each shot); the FS calls: manager `535847d8` → impl `+14` → vtable `+1c` open, `+28` write, `+20` close.
- **[DOC] `gr3-sd-library-abi.md:10`** — **the read driver returns a boolean, not a byte count**: when 4096 bytes are requested, 0 bytes may also be a success. Therefore the position is checked before and after the read.
- **[DOC] `gr3-file-trace-owner-2026-10-18.md:13-15`** — the log is flushed synchronously after returning from `WriteStillFile`; nothing is written inside the file-record callback.

### 3.9 Brick protection and rollback
- **[DOC] `docs/research/gr3-firmware-safety-audit-2026-11-03.md:9-11`** — a case is described: after installing the 2.20 modification the camera did not boot (a black screen, the lens did not retract, MENU+power did not open the update, and a long press of "playback" did not either). **The project stopped supporting this scenario: there is no verified recovery via the SD.** It is not claimed that Ricoh deliberately blocks modifications.
- **[DOC] `firmware-safety.md:50-56`** — before flashing 刷入: verify the version on the camera; a backup copy of the original BIN (this is **not** a full Flash dump, line 56); the card is formatted in the camera before writing; if an update is incomplete, **do not** power off; if the camera is dead — do not rely on the project's recovery.
- **[DOC] `firmware-safety.md:40-45`** — the candidate check is performed in a clean directory of sources; the input is the 2.10/1.60 reference; the candidate is rebuilt and compared byte for byte.
- **[DOC] `docs/research/gr3-power-images.md:5`** — the rollback "restore the defaults" means a rebuild from the official package, **not a remote replacement** on an already-flashed camera.
- **[DOC] `docs/research/border_recovery_*` (the titles)** — judging by the names: contract checks; "recovery" here means eliminating a hang of the worker thread, not recovering the camera. This is important: the project has no hardware or software "bypass mode".
- **[NOTFOUND]** a UART, JTAG, SWD or a "bypass mode" in the `.md` files (a search over `docs/`). The code outside `docs/` was not checked for these words.

### 3.10 Color, LUT, RAW (GR III)
- **[DOC] `docs/research/gr3-isp-migration-2026-10-18.md:13-24`** — **intercepting the writing of the ISP parameters**: three call sites in the firmware: the matrix before processing `0x536deecc`; the YCbCr post-processing `0x536e4778`; the packing of the gamma table `0x536e8be0`. The output fields: `info+0x140..0x151` (CCA0), `+0x12a0..0x12b1` (the 9-bit CSP), `+0x2688..0x5087` (gamma, 768 entries of 14 bits).
- **[DOC] lines 33-37** — a pollution of the gamma cache between frames was detected: if the gamma object is changed and not restored, the next standard frame on the same object differs in ~1482 bytes. Fixed by restoring the state.
- **[DOC] line 43** — entries 34–65 use matrices/curves; **entries 66–68 are three-dimensional tables of 15³ × 8 bits**, which cannot be turned into one-dimensional ones without loss.
- **[DOC] lines 47-52** — the grain (Granulation) — `0x5367ad3c`: part in ARM/NEON, part via the IIP (LUT/Blend/Store). The working surface — `align16(width)*height` = 24,000,000 bytes for 6000×4000.
- **[DOC] `gr3-spatial-isp-feasibility-2026-10-18.md:7-11`** — the conclusion: one-dimensional LUTs and blending in the IIP are confirmed; **the three-dimensional LUT is not confirmed by the hardware, and its absence is not proven either**.
- **[DOC] `gr3-spatial-isp-feasibility-2026-10-18.md:91`** — the IIP register base: `0x28880000`, the data aperture `0x29820000`. **This is the only place where an address from the 0x28xxxxxx range was found** (see section 8).
- **[DOC] `border_recovery_contract-20261027.md:85`** — the same: `0x28880000` (the registers), `0x28880004` (state/control), `0x28880008` (interrupt/reset), the aperture `0x29820000`.
- **[DOC] `border_recovery_transfer-20261027.md:27`** — `0x288c000c` and `0x288c0050` (the channel XTRG), `0x288c0000` SR, `0x288c0004` XCHICE, `0x288c0008` XCHICF.
- **[DOC] `gr3-spatial-isp-feasibility-2026-10-18.md:91-92`** — the object `UnitInformationTableDriver` is allocated via the type `0xc4`, the call `0x5377c150` (not a per-frame LUT).
- **[DOC] `gr3-isp-migration-2026-10-18.md:84`** — "Socionext M10V/SC2000" is given as a reference product link. The text says that a public specification does **not** replace the register and driver data of the GR III (`gr3-isp-migration-2026-10-18.md:84`).
- **[DOC] `THIRD_PARTY_NOTICES.md:105-111`** — the film LUTs C200, Aerochrome, Aerocolor, Vision3 5203 from spectral_film_lut (MIT).
- **[DOC] `README.md:83-84`** — "RAW noise reduction" is a separate function; it changes the Bayer data before the DNG is written; do not confuse it with the JPEG noise reduction.

### 3.11 Capture, the RAW buffer lifetime, waits
- **[DOC] `gr3-capture-lifetime-isp-2026-10-18.md:5`** — the JPEG wait and saving use an **infinite wait of `-1`**; a timeout of 20–40 s is not proven; a RAW with a zero address does not mean an "allocation error" (there is a stock zeroing at handover).
- **[DOC] `gr3-capture-lifetime-isp-2026-10-18.md:33-37`** — the RAW buffer handover path: `0x53518238` → `0x535182c8`, then the setter `(id1,backing)` to the target recipe; `gr3-isp-migration-2026-10-18.md:55` — the same place states that RAW=0 can be both a stock handover and an error.
- **[DOC] `gr3-capture-lifetime-isp-2026-10-18.md:108`** — the addresses found at this stage are **offline candidates**; each of them needs the original registers, the CPSR, the stack, the overlapped instructions and a trampoline.
- **[DOC] `gr3-recipe-owner-trace-2026-10-18.md:13`** — a ring buffer of 32 events; 199 — a service record with the loss count.
- **[DOC] `gr3-isp-migration-2026-10-18.md:55-57`** — the "40-second adapter" cannot be tied to a specific timeout.
- **[DOC] `gr3-menu-crash-2026-10-14.md:5-17`** — an example of analyzing a real user's binary: comparing the rebuild with the original BIN byte for byte (`64-byte configuration`, `27 interceptions`).

### 3.12 The GR III menu and table loading
- **[DOC] `gr3-menu-crash-2026-10-14.md:23`** — in the "Image Control" list there are 12 original items; the new item `M10V Library` is inserted under index 12. Slot 5 — index 11.
- **[DOC] `gr3-menu-crash-2026-10-14.md:37`** — the slot names are read via the "name" function, not by constants.
- **[DOC] `gr3-sd-library-abi.md:35`** — the private menu IDs are **never passed into the stock tone setters**; the frame selection is re-checked before writing; the slot log is updated only after a successful read-back.
- **[DOC] `gr3-sd-library-abi.md:25-31`** — the format of the set file `FILMS.M10`: a header of 4096 bytes, 12,288 bytes per frame record; the model 239, the exact file size, the ID list (no more than 256). The record contains the hash of the renderer source (32 bytes at offset 8448). The renderer is **closed**: new algorithms from the SD are not interpreted.
- **[DOC] `docs/design/m10v-gr3-native-film-library.md:7-19`** — 33 "color recipe" entries in the RTOS, five active slots and the "entry value / default value" pairs in the log; an entry is verified and only then does it change the slots.

### 3.13 Miscellaneous (files read partially or by their titles)
- `docs/research/gr3-anniversary-bridge-investigation-2026-10-18.md:9-29` — an example of an offline investigation of "version 2.10.22.27"; the published update was recognized as erroneous; the firmware version is checked not by a string but by the DSP and CPU separately (lines 17-20). No direct reference to T-Kernel.
- `docs/research/gr3-local-film-bay-2026-10-13.md:5-11` — a description of GRLife: a 32-byte public verification key at offset `27300` is substituted in the module; an Ed25519 signature (verified against the ARM check function `0x540bd768`). Here there is the `GRLFILM2` format (a 1-page header, `GRF2` records of 8192 bytes, `GRB1` icons).
- `docs/superpowers/plans/2026-10-18-gr3-native-capture-implementation.md:2-10` — the implementation plan: a restricted ISP recording module, saving the input data, a ban on changing the stock caches, a check after the build.
- `docs/research/gr2-github-reference-triage-2026-10-23.md:6-30` — a list of external projects: FRAME-GR2 (documentation without sources, no license), ricoh-gr2-boot-screen-mod (MIT, for a web tool) — for the GR II; no source was transferred.
- `docs/research/gr3-800t-capture-contract.md:130-138` — moving the adapter to `0x540bb6b8`, a core of 2376 bytes.

---

## 4. Answers to the key questions (brief)

**4.1 How the Ricoh firmware file is structured and how the checksum is computed**
- GR III: a container with sections (see 3.2, `gr3-firmware-safety-audit-2026-11-03.md:41`), compressed frames with an 8191-byte back-reference window (`firmware-safety.md:23`), the internal `sum32` checksums (`container.py:11-13`), a checksum of the decoded stream (`frames.py:113`), the CPU field `0x7c` (`gr3-firmware-safety-audit…:41`). **The algorithm of "0x7c" specifically is not described.**
- GR II: a UNITY container (`gr4-gr2-port-evidence.md:55-61`), an XOR encryption per 512 bytes with the key `0xf8e69612` and the increment `0xbe39b193` (line 63), a weighted sum by the formula from `gr2-checksum-loader…:12`, the header fields `0x164/0x168/0x16c` (`gr4-gr2-port-evidence.md:73`).
- GR IV: 2,765 frames, 13 sections, a byte-for-byte reassembly (`gr4-gr2-port-evidence.md:18`).

**4.2 How their code gets into the camera and where it is placed**
- GR III: at the end of the RTOS (a tail extension), the range `0x540bb6b8…0x540bc000` and further; the code at `0x54000000` (`gr3-800t-hardware-trace-2026-10-13.md:28-29`, `gr3-800t-capture-contract.md:138`). The placement is into the **extension page of the original image**, not into "free space" (`gr3-800t-capture-contract.md:138`). For the placement one needs to know the tail size: 24,576 → 32,768 (`gr3-800t-hardware-trace…:28`).
- GR III resources: RES entries and the path change `B:` → `A:` (`gr3-power-images.md:16`).
- GR II: there is no space of its own; only the reduced heap is recognized as free (`gr2-native-memory-capture…:9`); the code is inserted through the existing loader record 14 (`gr2-checksum-loader…:66`) — **but this is a preliminary direction, not a ready solution**.
- GR IV: the reference variant — the same base `0x55000000` for RAM; the module is placed at build time (`toolchain.py:213`).
- **The choice of an address**: the project has no free-space search algorithm. The address is set manually (`toolchain.py:213`) and verified by a rebuild and an independent decoding. **[HYP]** in practice the addresses are taken from the free tail or an extension found in the decoded RTOS.

**4.3 Function interception**
- BL patches with a check of the expected word (`build_gr3_guides_hooks.py:24-32`).
- A prologue trampoline "save the registers → helper → restore → jump to the continuation" (`m10v_guides_hooks.S:5-27`).
- The offset BL: first the original instruction, then the native function (`S:32-40`).
- Replacing pointer-table entries (`build_gr3_guides_hooks.py:13-18`, GR III; `gr4-gr2…:22` — the addresses for the GR IV).
- For the GR IV — 35 "continuing stubs" of one instruction each (`gr4-gr2…:43`).
- For the GR II — a stub on 8 bytes (`gr2-native-memory-capture…:17`).

**4.4 T-Kernel calls**
- One system call was found: `svc #6` with the number `0x80510100` in the facade `0x53050b7c`, the table `0x530716d4` (`gr3-device-capture-bottleneck…:13`), the time function `0x53067c24` (`:15`).
- **[NOTFOUND]** task creation, semaphores, `tk_slp_tsk`, `tk_cre_tsk`, the complete SVC number table.
- An event wait via `0x536a9e8c` (see 3.4).
- The addresses were found statically from the disassembly and the images (Capstone, `README.md:96`) and cross-checked with Unicorn emulation.

**4.5 Menu, LUT, RAW**
- Menu: see 3.5 (the pointer table) and 3.12.
- LUT / profiles: see 3.10 (the writing of the ISP parameters, 768 gamma entries, 33 film entries, a 3D LUT of 15³/8 bits).
- RAW: see 3.11 (the RAW buffer lifetime), `README.md:83-84` (RAW noise reduction).

**4.6 Debugging, safety**
- Logs on the SD (3.8), a memory dump via the file `C:\M10V8.BIN` (`gr3-800t-hardware-trace:27`); a UART was **not found**.
- Safety: an offline verification with a reference SHA (`SAFETY-TOOLS.md:3-34`); reversibility only via a rebuild (`gr3-power-images.md:5`); a refusal of versions above the reference (`SAFETY-TOOLS.md:13`); **there is no SD recovery** (`gr3-firmware-safety-audit…:9`).

**4.7 Tools**
- clang/LLD (cortex-a9, armv7-none-eabi), Python (Capstone, Unicorn, numpy, pillow), Node.js (`README.md:90-96`).
- The emulator: **Unicorn** (an ARM Cortex-A9 in the model, `tests/test_gr3_halation_neon.py:46`, `tests/test_gr3_texture_accel.py:34`); for the GR II — the ARM946E-S (`gr2-native-memory-capture…:75`).
- Ghidra: **[NOTFOUND]** in `docs/` (a search over Ghidra/IDA/radare/objdump: no matches).

**4.8 Language, compiler, flags, linking**
- The language: C (`-std=c11` in part of the builds, `tests/test_companion_linux_target.py:120`) and assembler (`.S`). The compiler is clang, see 3.6.
- Fixed addresses: a linker script with `. = address` (`toolchain.py:213`), `--defsym`, `--entry`.
- An own ELF32 relocater (`build_gr3_m10v_library.py:50-51`).

---

## 5. Direct mentions (a search over the whole repository)

Verified by Grep over the repository. Attention: the searches with wide patterns did not finish in time (the tool reported a timeout), so the lists may be incomplete.

| Term | Result |
|---|---|
| `Milbeaut` | not found |
| `SC2000` | `docs/research/gr3-isp-migration-2026-10-18.md:84` |
| `Socionext` | `docs/research/gr3-isp-migration-2026-10-18.md:84` (a PDF link) |
| `T-Kernel` | `native/gr3/m10v_capture_profile.h:12`, `docs/research/gr3-device-capture-bottleneck-2026-10-18.md:15` |
| `eT-Kernel` | not found |
| `PrFILE` | `docs/research/gr2-native-memory-capture-2026-10-20.md:282`, `:372`; `scripts/analyze_gr2_native_contract.py:226, 241, 253, 291` |
| `REALOS` | `docs/research/gr4-gr2-port-evidence.md:69` |
| `EXPEED`, `Fujitsu`, `Cortex` (except the Cortex-A9/A15 in the tests) | not found, except `Cortex-A9/A15` in the tests and builds (`tests/test_gr3_*.py`, `scripts/build_gr3_*.py`) |
| `tk_*` (tk_cre_tsk, tk_slp_tsk etc.) | not found |
| `Im_*`, `Dd_*`, `FJ_*` (name prefixes) | not found |
| `0x1Cxxxxxx`, `0x1Dxxxxxx`, `0x1Exxxxxx` | not found (in the checked part of the results) |
| `0x28xxxxxx` | `0x28880000`, `0x28880004`, `0x28880008`, `0x288c0000..0x288c0050`, `0x29820000` in `docs/research/border_recovery_contract-20261027.md:85`, `border_recovery_transfer-20261027.md:27`, `gr3-spatial-isp-feasibility-2026-10-18.md:91`, `border-copy-contract-20261027.md:68-71` (the IIP/DMA registers) |
| `Nikon`, `Z50` | not found explicitly (one match in `web/gr3/community-data.json`, not analyzed) |

Conclusion: **there are no direct mentions of the names Im_/Dd_/FJ_ and tk_*.** The T-Kernel matches are found only for the GR III.

---

## 6. What in the project does **not** relate to Milbeaut / SC2000 (or is not confirmed)

- **[HYP]** The project does not know the SoC architecture by name; the author relies on the analysis of the code (SVC, TTimPeriod) and a reference link to Socionext.
- For the GR III the tests use the Cortex-A9 model (`tests/test_gr3_halation_neon.py:46`, `tests/test_gr3_native_detail_down.py:36` — Cortex-A15, apparently an experiment). For the GR II — the ARM946E-S (`gr2-native-memory-capture…:75`), big-endian (`:43`).
- Thus, in the project the **ARM cores differ between the models**. For the Nikon Z50 (2 Cortex-A7 SMP cores) nothing from this base is transferable except the methodology.

---

## 7. Techniques that can be borrowed (10-15 items with references)

1. **Verification of the reference by SHA and a byte-for-byte rebuild** — `SAFETY-TOOLS.md:30-34`; `scripts/build_gr3_m10v_library.py:34-47`.
2. **Patching a BL/vector only after verifying the expected word, the target inside the own module** — `scripts/build_gr3_guides_hooks.py:24-32`.
3. **A prologue interception with saving the registers and the APSR** — `native/gr3/m10v_guides_hooks.S:5-27`.
4. **The offset BL: repeat the original instruction, then call the native function** — `m10v_guides_hooks.S:32-40`.
5. **Do not touch the function body: patch only BL calls and table entries** — `docs/research/gr3-recipe-owner-trace-2026-10-18.md:9`.
6. **Checking the return address in the outer frame before touching the state** — `docs/research/gr3-file-trace-owner-2026-10-18.md:5`.
7. **Extending an object before its creation (not after)** — `docs/research/border_recovery_wait_guard-20261027.md:38`.
8. **One instruction at a time via stubs when a trampoline does not fit (GR IV)** — `docs/research/gr4-gr2-port-evidence.md:43`.
9. **Identifying the T-Kernel time function by the SVC table and `TTimPeriod`** — `docs/research/gr3-device-capture-bottleneck-2026-10-18.md:13-15`. The method: find the SVC facade with the constant, follow the vector and the table to the function, check the configuration line and the unit against the TRON specification.
10. **Foreign code is restricted: an own ELF relocater that fails on any unknown relocation** — `scripts/build_gr3_m10v_library.py:50-51`.
11. **A fixed address via the linker script `. = addr` and `--defsym`** — `vendor/gr4/gr4_editor/toolchain.py:213-216`.
12. **A log on the SD: two page buffers, a CRC, a ring of 63 events, no images written** — `docs/research/gr3-debug-mode.md:5-10`.
13. **A synchronous flush of the log after returning from a file write, not inside the callback** — `gr3-file-trace-owner-2026-10-18.md:13-15`.
14. **The SD driver returns a boolean, hence a check of the position before and after the read** — `docs/research/gr3-sd-library-abi.md:10`.
15. **The library format: a header with a CRC and the renderer hash; new algorithms are not interpreted, only the fixed renderer** — `gr3-sd-library-abi.md:25-31`.
16. **A restricted IIP path and an understanding of the RAW buffer lifetime** — `gr3-isp-migration-2026-10-18.md:55-57`.

---

## 8. The addresses found in the project (a summary)

- GR III RTOS base `0x53000000`, SHA `8a4eafcad…` (GR III 2.10) — `gr3-capture-profile-2026-10-18.md:3`, `build_gr3_m10v_library.py:40`.
- GR III: the SVC facade `0x53050b7c` with the number `0x80510100`; the time function `0x53067c24`; the SVC table `0x530716d4`, the value `0x53090fa0` — `gr3-device-capture-bottleneck…:13`.
- GR III: the IIP registers `0x28880000`, the aperture `0x29820000`, DMA `0x288c0000` — see section 5.
- GR III: RAM `0x55000000`, BSS `0x5503a100..0x55804374` — `firmware-safety-audit…:36-39`.
- GR III: the extension module `0x540bb6b8` — `gr3-800t-capture-contract.md:138`.
- GR IV: RTOS `0x53000000`, the copy `0x5437b640 → 0x55000000` — `gr4-gr2-port-evidence.md:20`.
- GR II: the heap `0xA0798000..0xA0900000` — `gr2-native-memory-capture…:7`; the RTOS pool `0xA0900000`.

---

## 9. What was not read or could not be verified

- **The glob `docs/**/*.md` did not work** (it returned empty), so the full list of docs was not obtained. The list was obtained via `Glob` over `docs/research`, `docs/design`, `docs/plans`, `docs/previews` and over `docs/*`. In total in `docs/research`: 406 files (per the tool output), of which about 25 were read fully or partially.
- **The texts read partially**: `gr2-native-memory-capture-2026-10-20.md` (the first 80 lines of ~300), `gr3-capture-lifetime-isp…` (the first 40 lines), `gr3-spatial-isp-feasibility…` (the first 40 lines), `gr3-firmware-safety-audit…` (the first 60 lines), `gr3-sd-library-abi.md` (the first 45 lines), `2026-10-11-m10v-multi-camera-firmware-platform-design.md` (the first 45 lines), `gr3-menu-crash…` (the first 40 lines), `gr3-anniversary-bridge…` (the first 30 lines), `gr3-local-film-bay…` (the first 35 lines).
- **Not opened**: `contracts/*.json`, `deploy/*`, `.github/workflows/deploy-baota.yml`, `skills/m10v-baota-publish/*`, `.superpowers/*`, `compat/gr2-v1/*` (other than the file list; there is its own copy of `native/gr3` there), `web/*` (other than the search output), `vendor/*` (other than toolchain/slots), `third_party/*` (other than the LICENSE in the notices), `tests/*` (only lines from the searches), `node/*` and `m10v_core/*` (only `codec/`).
- **Not searched and not verified**: the code outside `docs/` was not searched for `UART`, `JTAG`, `SWD`, `Ghidra` or a "bypass mode".
- **The wide-pattern search broke off by timeout**: `Milbeaut|M10V|SC2000|…` (it worked for `M10V`, not for Milbeaut, so the result is noisy), `tk_*` and the addresses `0x1C..`. The results for `0x1C..`, `0x1D..`, `0x1E..` — "not found" only in the checked part.
- **Not performed**: running the tests, the builds, any `git` commands. The text fragments from the `.mjs` files were not read.
- The directories `docs/design`, `docs/plans`, `docs/testing` exist in the project, but the main technical material lies in `docs/research` and `docs/superpowers/`.

---

## 10. Conclusion for our project

1. The authors work with the **GR III on a Cortex-A9** (emulation and building); the GR II — on an **ARM946E-S (big-endian)**; the GR IV — on a Cortex-A9. **The project has no direct experience with T-Kernel on an SMP Cortex-A7.**
2. The only **system call found** is the SVC facade with the number `0x80510100` and the time function found via the SVC table (`gr3-device-capture-bottleneck…:13-15`). This is the most transferable part of the methodology.
3. The methodology worth borrowing: checking the expected word before a patch, patching only BL calls and tables, checking the outer frame's return address, extending an object before its creation, an own restricted ELF relocater, a log on the SD instead of a UART.
4. The GR II checksum (weighted) and the GR II XOR encryption are concrete formulas, not a reference to "a checksum". For Nikon they are **not applicable**; only the verification methodology is applicable.
5. The project has **no** protection against a "brick" (see 3.9). The variant "keep the reference and change nothing" is the only verified one.
6. There is no Ghidra disassembler in the project; the emulator is Unicorn (with Capstone).

The file is composed only of what was read and marked above. Everything that is an assumption is marked explicitly.

## Provenance

- `<workspace>` — the research workspace [`Z:\proshivka`](../../../../README.md) (not included in the repository); `<tmp>` — the temporary directory of the workstation `C:\tmp`.
