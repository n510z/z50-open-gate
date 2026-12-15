# Pentax K-1 Mark II (v2.51) and Ricoh Theta S: what is visible in the repositories

[Русская версия](pentax-k1ii-and-theta.ru.md)

> Archival document. Original: Z:\proshivka\mv10\sources\Djoulzy_PentaxK1mark2, Z:\proshivka\mv10\sources\trolldbois_theta, 2026-11-13.

Note date: 2026-11-13. Mode: read-only (reading files, grep, ls). No script was run, nothing in the repositories was modified.

Legend:
- **[DOC]** — read in a file; the path and line number are given.
- **[DIR]** — the fact was established by listing a directory's contents.
- **[HYP]** — my inference; the files do not state it directly.
- **[NOTFOUND]** — the search returned 0 matches; this is a fact about the search, not proof of absence.

Paths:
- A = `<workspace>\mv10\sources\Djoulzy_PentaxK1mark2` (below, the `k1II_v251\` prefix is omitted where it is clear from context)
- B = `<workspace>\mv10\sources\trolldbois_theta`

---

## 0. The main points in two paragraphs

1. Both sources (Pentax and Theta) give the same OS string: **"SOFTUNE REALOS/ARM is REALtime OS for ARM. COPYRIGHT(C) FUJITSU SEMICONDUCTOR LIMITED 1999"**. On the Pentax side it is present in the unpacked `main` (lines `strings-main.tsv:1808` and `:13933`); on the Theta side — in the unpacked part `ap1_v130.frm.part2` (`ThetaS-contents.ipynb:24`, `ThetaS-firmware-interesting.ipynb:86`).
2. The premise of the task ("Milbeaut, T-Kernel / ITRON") is **not confirmed** in these files: `T-Kernel`, `ITRON` (as an OS name), `Milbeaut`, `Socionext`, `Ambarella`, `tk_`, `td_` were not found in either repository. The word `iTRON` occurs only in the name of the Marvell Wi-Fi driver (Pentax), see section 1.5. The processor is not named directly in either repository (apart from the general "ARM 32-bit LE/Thumb" for Pentax, `k1II_v251\README.md:55`).

---

## 1. Pentax K-1 Mark II, v2.51 (repository A)

### 1.1. Root README

- [DOC] `A\README.md:1` — `# PentaxK1mark2`; there is nothing else in the file. The meaningful text is in `k1II_v251\README.md`.

### 1.2. Format of `fwdc240b.bin`, compression, sections, addresses, processor and OS (`k1II_v251\README.md`)

The document is in French; the following is a retelling.

- **File**: `fwdc240b.bin`, 18,880,016 bytes (`README.md:33`). The SHA-256 is given in `README.md:34`.
- **Header and integrity check**: the signature `PENTAX XXXXX` (`README.md:39`; in code `analysis\tools\extract_firmware.py:81`, `assert data.startswith(b'PENTAX XXXXX')`). The sum of all little-endian u32 words modulo 2^32 equals 0 (`README.md:38`; code `extract_firmware.py:83-84`). This is an integrity check, not cryptographic authentication (`README.md:59`).
- **Encryption**: the author does not describe any separate encryption. No key was needed: "Aucune clé de déchiffrement n'a été nécessaire" (`README.md:51`).
- **Compression**: a block LZ-like algorithm, in the author's words "compatible avec LZ à blocs", from the public project `pentax-firmware-tool` (GPL-2.0) (`README.md:51`). In the code this is visible here: `extract_firmware.py:23-74`, the `decompress` function. The block size is 2 bytes big-endian; `0xe000` means an uncompressed block (`extract_firmware.py:33-35`). Inside a block there is a 16-bit mask and "length/distance" pairs (`extract_firmware.py:44-68`). The author compared the output against a JavaScript reference: the output matched byte for byte (`README.md:51`; `upstream-verification.json`: `"identical": true` for main and sub).
- **Sections** (`README.md:45-49`; header offsets `extract_firmware.py:86`):
  - main: a stream starting at `0x00000200`, ending at the marker `0x00685db2`, 33,554,432 bytes unpacked, 1365 blocks (`README.md:47`).
  - sub: a stream starting at `0x007e0200`, end `0x007e9209`, 131,072 bytes unpacked, 5 blocks (`README.md:48`).
  - resources (directory): `0x00800200`, 106 files, logical drives `A:`, `B:`, `E:` (`README.md:49`).
  - The last 10 MiB of the main image (from `0x01600000`) are filled with `0xff` (`README.md:53`).
- **Base address of main**: `0x40000000`. Formula: address = `0x40000000` + offset in `main.bin` (`README.md:27`). The author's confirmation: instruction addresses and the result of disassembly (`README.md:55`). The header of the decompile file states `ARM:LE:32:v7, base 0x40000000` (`analysis\decompiled\40906d8c_obs_DevelopmentMenu1.c`, lines 1-2).
- **Base address of sub and its architecture**: "L'architecture du bloc secondaire n'a pas été déterminée" (`README.md:55`). **Not determined.**
- **Processor and OS as stated by the author** (`README.md:55`):
  - main code: ARM 32-bit little-endian and Thumb (`README.md:55`);
  - "mentions SOFTUNE REALOS/ARM" at addresses `0x000f58f0` and `0x0067a560` (`README.md:55`) — confirmed in `strings-main.tsv:1808` and `:13933`;
  - driver paths `M7M` (`README.md:55`) — confirmed by the lines `strings-main.tsv:2541-2580`;
  - Wi-Fi driver "Marvell/iTRON" (`README.md:55`) — confirmed by the line `strings-main.tsv:9510` (see 1.5).
  - The specific core model (Cortex-A7 / ARM926 etc.) is not named in the README. **Not established.**
- **Version**: "Version 2.51" at offset `main:0x001fff41` (`README.md:35`; `strings-main.tsv:2590`). A second `Version 2.51` at `strings-main.tsv:65499` (`0x015fff41`). The author considers the header word `0x255` to be a model identifier, not a version (`README.md:43`; in `manifest.json`, `header_words`, `"0x18": "0x255"`).
- **Header words** (`analysis\reports\manifest.json`, lines 8-20): `0x30 = 0x200` (start of main), `0x3c = 0x7e0200` (start of sub), `0x44 = 0x191730a`, and so on. These are container words, not a vector table.

### 1.3. The `k1II_v251\analysis` directory (enumeration)

Top-level files:
- `analysis\decompiled\` — 466 `.c` files and 466 `.asm` files plus `index.tsv` (933 entries in the directory in total). Confirmed by `validation.json` (`c_files: 466`, `asm_files: 466`). The names `обс_*` are the analyst's labels; the prefix `cc_` comes from the `cmd_cc` table (`README.md:240`).
- `analysis\extracted\` — `main.bin` (33,554,432), `sub.bin` (131,072), `resources\A\` (`cmd_cc.txt`, `cmd_dc.txt`, `KB597s.bin`, `Icon`, `Jpeg`, `LE`, `RT`, `Sound`), plus `resources\B\` and `resources\E\`.
- `analysis\ghidra_project\` — `PentaxK1II.gpr` of **zero size** (0 bytes), `PentaxK1II.rep\` with `idata\`, `project.prp`, `user\`, `versioned\`. The project cannot be opened from a `.gpr` in this state. The fact was verified with `ls -la`.
- `analysis\reports\` — about 30 files: `manifest.json`, `strings-main.tsv`, `strings-original.tsv`, `strings-sub.tsv`, `commands.tsv`, `targets.tsv`, `premium-features.json`, `feature-defaults.json`, `evidence-*.tsv`, `ui-english.tsv`, `ghidra*.log`, `main-blocks.json`, `main-entropy.json`, `sub-blocks.json`, `target-callers.json`, `upstream-verification.json`, `validation.json`, `vendor-sha256.json`.
- `analysis\tools\` — `extract_firmware.py`, `build_reports.py`, `verify_upstream.js`, `run_ghidra.sh`, `PentaxDecompile.java`, and a `__pycache__` directory.
- `analysis\vendor\` — `LICENSE-pfwtool`, `ghidra-release.json`, `index.js`, `pfwtool.js`, and a `python\` directory (not opened).

### 1.4. Strings and offsets

#### 1.4.1. What is in `strings-original.tsv` (important for comparison with the Z50)

- [DOC] `analysis\reports\strings-original.tsv`, lines 440–560 (read). Line 486: `0x0008415f  SOFTUNE REAL`; 487: `0x0008416c  @OS/ARM is`; 488: `0x00084188  .COPYRIH`; 489: `0x00084193  T(C) FUJITSU SEM`; 490: `0x000841a5  ICONDUCTOR LIMIT`; 491: `0x000841b6  DED 1999`. The text is split into pieces — these are fragments, not a full string.
- Lines 440–485 and 492–560 are garbage from compressed data (for example, `0x00083e3f  |{zyxwvvutsrqqpo`; lines 480–485 are a byte sequence, not text).
- [DOC] `strings-original.tsv`, line 1: `0x00000000  PENTAX XXXXX`; the last line, 9032: `0x00d855de  com.ricohimaging.imagesync`. The offset range reaches `0x00d8…`, that is, the file covers the whole `fwdc240b.bin` (18.8 MB).
- [DOC] `analysis\tools\extract_firmware.py:98-100` writes strings only for `main` and `sub` (the loop `for name, start, limit in [('main',…),('sub',…)]`, line 91). The script does not create a file named `strings-original.tsv`. Moreover, the script writes an `offset\ttext` header (line 99), while in `strings-original.tsv` the first line is data, without a header.
- **Conclusion (assumption):** `strings-original.tsv` is a scan of the raw compressed `fwdc240b.bin` made by code that is not present in `tools\`. Therefore its fragments are random literals inside the compressed stream. For comparison with the Z50 it is more reliable to use `strings-main.tsv` and `strings-sub.tsv`, which are generated by `extract_firmware.py`.

#### 1.4.2. Results of the keyword search

Counts of matches across the three files (`original` / `main` / `sub`). The search used `grep -c` (case-sensitive unless stated otherwise).

| Term | original | main | sub | Lines and offsets |
|---|---|---|---|---|
| T-Kernel / eT-Kernel | 0 | 0 | 0 | [NOTFOUND] |
| TRON | 1 | 1 | 0 | only in `iTRON`: original `:2262` (`0x001bb3a4`); main `strings-main.tsv:9510` (`0x00420bee`) |
| ITRON (uppercase) | 0 | 0 | 0 | [NOTFOUND] |
| REALOS | 1 | 2 | 0 | original `:3688` (`0x002f9d0c`, fragment `NE REALOS/ARM`); main `:1808` (`0x000f58f0`) and `:13933` (`0x0067a560`) — the full phrase |
| SOFTUNE | 1 | 2 | 0 | original `:486` (`0x0008415f`, fragment); main `:1808`, `:13933` |
| Fujitsu | 1 | 1 | 0 | original `:6119` (`0x0059de79`, `Fujitsu v.2`); main `:23668` (`0x00d7ed05`, `Video Image Stabilisation Filtering Library M7-M for Fujitsu v.2.2.1.4 HJB- CONFIDENTIAL`) |
| FUJITSU (uppercase) | 2 | 2 | 0 | original `:489` (`0x00084193`) and `:3689` (`0x002f9d34`); main `:1808`, `:13933` |
| Socionext | 0 | 0 | 0 | [NOTFOUND] |
| Milbeaut | 0 | 0 | 0 | [NOTFOUND] |
| MB86 | 0 | 0 | 0 | [NOTFOUND] |
| PrFILE | 0 | 0 | 0 | [NOTFOUND] |
| eSOL | 0 | 0 | 0 | [NOTFOUND] |
| Copyright | 3 | 6 | 1 | original `:4110` (`0x003b0784`, `@CopyrightInf`), `:6121` (`0x0059dea1`, `Copyright (c)`), `:6951` (`0x007e026a`); sub `strings-sub.tsv:2` (`0x000000b0`, `Copyright (C) RICOH COMPANY, LTD`) |
| COPYRIGHT (uppercase) | 1 | 2 | 0 | the fragment `.COPYRIH`, original `:488`; main `:1808` and `:13933` |
| Version | 0 | 26 | 0 | main, examples: `:2590` (`0x001fff41`, `Version 2.51`), `:65499` (`0x015fff41`, `Version 2.51`), `:6188` (`0x002fc284`, `Lens FW Version : %01d.%02d.%02d.%02d`), `:29275` (`0x00df71bc`, `Firmware Version`) |
| tk_ | 0 | 0 | 0 | [NOTFOUND] |
| td_ | 0 | 0 | 0 | [NOTFOUND] |
| TSysPrNum | 0 | 0 | 0 | [NOTFOUND] |
| TMaxTskId | 0 | 0 | 0 | [NOTFOUND] |
| IPCU | 0 | 0 | 0 | [NOTFOUND] |
| XDMAC | 0 | 2 | 0 | main, see the lines in `strings-main.tsv` |
| HDMAC | 4 | 58 | 0 | original `:69` (`0x0000992e`, `XHDMACPeri`), `:436` (`0x0007aa9d`, `Dd_HDMAC1_Ctrl`), `:632`, `:654` (`0x000968bc`, `HDMAC1_Ctrl_Trns`) |
| EXIU | 0 | 0 | 0 | [NOTFOUND] |
| USIO | 0 | 1 | 0 | main `:12332` (`0x005540fc`, `USIO5CH`) |
| FotoNation | 0 | 0 | 0 | [NOTFOUND] |
| MODSET | 0 | 0 | 0 | [NOTFOUND] |
| DEBUG (case-insensitive) | many | many | 0 | see 1.6 |

For each term, `grep -c` on `strings-original.tsv` gave the number of lines; the table shows exactly those numbers.

#### 1.4.3. Task-model and driver signs in `strings-main.tsv`

- [DOC] `strings-main.tsv:177` (`0x00009468`): `Last Running Task: %s (ID: %d)`.
- `:1356` (`0x000dba98`) — `Task.cpp`; `:1357` (`0x000dbaa4`) — `m_iTaskId <= 0`; `:1359` — `@m_iTaskId > 0`.
- `:1362` (`0x000dc343`) — `@display task status`; `:1366` (`0x000dc3ac`) — `Task Name : %s`; `:1367` (`0x000dc3c4`) — `Task ID : %d`; `:1368` — `Task State : %s`; `:1369` (`0x000dc3f4`) — `Task Priority : %d`.
- `:1400` (`0x000dcd7c`) — `Wait Task Name`; `:1410` — `Lock Task Name`; `:1448` — `change task's priority`; `:1452` (`0x000de370`) — `suspend task`; `:1454` (`0x000de4e0`) — `resume task`.
- **What this means:** the strings show that there is a "task" object with an ID, priority, state, waiting, and suspend/resume operations. The name of the kernel does not appear in the strings. **[HYP]** this is RTOS task diagnostics, and it can be used to look for the table of task control blocks.
- The commands `cc_SYS_tskt` (`0x400dc0a4`, 1644 bytes) and `SYS_tskt` (`0x4068ae28`, 1692 bytes) are present in `analysis\decompiled\index.tsv`. The README says nothing directly about a task table.

- [DOC] `strings-main.tsv:2541-2580`: paths of the form `D:/dev/KR712/KB551DC/System/M7M/M7M_API/Project/DeviceDriver/…`, files `dd_gic.c` (`:2541`, `0x00117cb4`), `dd_uart.c` (`:2542`), `dd_csio.c` (`:2543`), `dd_hdmac1.c` (`:2544`), `dd_top.c` (`:2580`). **[HYP]** the name `dd_gic.c` usually refers to a GIC interrupt controller in ARM systems. There is no direct confirmation in the files.
- [DOC] `strings-main.tsv:23668`: `Video Image Stabilisation Filtering Library M7-M for Fujitsu v.2.2.1.4 HJB- CONFIDENTIAL`. The name `M7-M` is not explained in the files. **[HYP]** this is a Fujitsu ISP/video library, but it cannot be verified from the repository.

#### 1.4.4. The `sub` image (`strings-sub.tsv`)

- [DOC] `strings-sub.tsv:2` — `0x000000b0  Copyright (C) RICOH COMPANY, LTD`; `:3` — `0x000000e0  PENTAX`; `:4` — `0x00000100  FirmwareLoaderService_UpdateCpuDspFirmware`.
- List of command names: `c2dtest`, `reset`, `getport`, `setport`, `pdump`, `gpscom`, `siauto`, `powersel`, `ledtest`, `pacdmp`, `pacflt`, `gpstest`, `dcomdmy`, `g200p`, `memdump` (offsets `0x00000174`…`0x000002a4`).
- **What this means:** sub contains Ricoh code: a firmware loader for the CPU/DSP and a set of diagnostic commands. The architecture of sub cannot be determined from the strings; the README says the same (`README.md:55`).

### 1.5. Licenses and software composition (`k1II_v251\oss_license`)

- [DIR] `oss_license\openssl\3.0.1\LICENSE.txt` — the text of the Apache License 2.0 (the first lines of the file, `LICENSE.txt:1-5`). OpenSSL version 3.0.1 — from the directory name.
- [DIR] `oss_license\zxing\LICENSE.txt` and `oss_license\zxing\NOTICE.txt`. The NOTICE lists `NOTICES FOR BARCODE4J` (`NOTICE.txt:2`) and `NOTICES FOR JCOMMANDER` (`NOTICE.txt:14`). I did not open the full text of the ZXing LICENSE.txt.
- [DOC] `README.md:57`: "Le dossier livré mentionne OpenSSL 3.0.1 et ZXing. Des noms C++ ZXing figurent aussi dans le programme. Le nom du dossier de licence ne suffit pas à déterminer précisément la version…".
- The `pfwtool` decompressor (GPL-2.0): `extract_firmware.py:4-6` and `vendor\LICENSE-pfwtool`.
- The string `Wi-Fi Marvell/iTRON`: `strings-main.tsv:9510` — `*AMARVELL iTRON AP DRIVER VER.0101`. **This is a driver name, not a sign of an OS.** The use of "iTRON" here is a vendor SDK name.

### 1.6. Tools, what was done, mods, debugging

**Tools** (`README.md:231-238`, `README.md:244-268`):
- Python 3, no external dependencies: `extract_firmware.py`, `build_reports.py` (`README.md:248-249`).
- Node.js: `verify_upstream.js` — a comparison against the reference JavaScript decompressor (`README.md:251-252`, `:259`). The author writes that Node was run from the ChatGPT application (`README.md:260`).
- Ghidra 12.2 official, the script `run_ghidra.sh` and `PentaxDecompile.java` (`README.md:254-255`; `tools\PentaxDecompile.java:1-20`). Ghidra did not find a native decompiler for macOS ARM, so the author built `ghidra_opt` from sources (`README.md:260-268`).

**What was done**: unpacking of main, sub and the resources; checksum verification; verification against the reference decompressor; decompilation of 466 targets (425 from the command tables plus 41 extra; `README.md:240`).

**There are no rebuilds or patches.** `extract_firmware.py` contains only `decompress` (lines 23-74); there is no compression function. The author states directly: "Aucun déverrouillage, changement de mémoire du boîtier ni commande de maintenance n'a été exécuté" (`README.md:272`).

**Mods and "hidden features"** (what is described and what is not proven):
- Four functions from the menu with IDs 2, 11, 14, 17: `Grad ND Simulator`, `Star AF`, `Remote Ctrl. Focus Fine Adj.`, `Astrophoto Image Processing` (`README.md:88-93`). Their activation is described from the code (`README.md:103-117`), but actual activation on a production body is **not established** (`README.md:25`, `:146`).
- Four seasonal profiles with forced activation via `ForcedActivationSpring/Katen/Autumn/Winter` (`README.md:123-148`). Operation in the field was not tested.
- Extended video shooting, the 25 min / 4 GB limit, rafale (burst mode) — **not established** (`README.md:216-225`).

**Debug menus** (`README.md:156-166`): 9 menus. Name of menu 1: `0x009070ec`. In `strings-main.tsv:15911-15912` (`0x00907103` and `0x0090711c`) there are `DEBUG MODE <EN>` and `DEBUG MODE <DIS>`. In `:29022-29024` (`0x00df5438`…) there are `DEBUG MODE DISABLE`, `Release the Debug Mode`, `Disable Debug Mode`.
- **How it is enabled:** not described in the README. In the decompile file `40906d8c_obs_DevelopmentMenu1.c` a state machine is visible (`if (*(char *)(param_1 + 0x5c) == '\0')`, `switch(uVar1)` on `FUN_405d8d14()`), but the author did not analyze the entry condition. **Not established.**
- Command console: `A:\cmd_dc.txt` — 346 entries, `A:\cmd_cc.txt` — 79 entries; the line format is `name , 0xaddress` (CRLF). Example: `SYS_rtc , 0x40222bd0`, `cc_SYS_help 0x40007a70` (`extracted\resources\A\cmd_dc.txt:1`, `cmd_cc.txt:1`). Access via USB/Wi-Fi is not proven (`README.md:174`).
- The strings `Shell`, `serial debugging shell` (`ThetaS-firmware-interesting.ipynb` in repository B, see section 2) belong to another project — do not confuse them.

**The file `SYSPARAM.TXT`** (`README.md:188-206`): path `C:\SYSPARAM.TXT`, a read of up to 1024 bytes, parsing of the parameters (`STOREBAYER`, `DISABLE_ALL_NR`, `DISABLE_DARK_SUBTRACT`, `DISABLEDPC`, `ENABLE_ROLLING_STILL`, etc.). Configuration strings are present in `strings-main.tsv`, for example `[SysParam] DISABLE ATTITUDE CORRECT` (`evidence-debug.tsv`, offset `0x00336413`). The effect was not measured (`README.md:204`).

**Scripts and network** (`README.md:208-212`): the script engine `ScriptApplication`, `startup.ttl`/`shutdown.ttl`; HTTP routes `/v1/apis`, `/v1/camera/shoot`, `/v1/liveview`. The camera itself was not polled (`README.md:212`).

**The menu-text encoding table**: menu texts are encoded with a `+30` shift (`README.md:86`). A plain-ASCII search does not find them.

### 1.7. Limitations of the Pentax analysis
- The checks were done only on files; no scripts were run. Python does not run on this Windows setup (`python3` absent), and nothing besides reading was executed.
- The Ghidra project is damaged or incomplete (the `.gpr` is 0 bytes). The decompilation was verified only through the files `analysis\decompiled\*.c`.
- The README is in French; the retelling is mine, and I did not re-check the README numbers against the raw bytes, except for the places listed above.

---

## 2. Ricoh Theta S (repository B)

### 2.1. README

- [DOC] `B\README.md:1` — `# theta`. Nothing else.
- Notebooks: `ThetaS-contents.ipynb` (1375 lines of JSON), `ThetaS.ipynb` (975), `ThetaS-firmware-opening.ipynb` (784), `ThetaS-firmware-interesting.ipynb` (1265), `ThetaS-firmware-better-xor.ipynb` (3216), `Theta-kt-attack.ipynb` (655), `Theta-key-bit-pattern.ipynb` (2202).
- IMPORTANT: `B\firmwares\` contains only the directory `keys\` (`bitgen-attack.pkeys`, `bitgen-attack-corrected.pkeys`). There are **no** `.frm` files, `parts/` or `unxor/` in the repository. The notebooks cannot be reproduced; I cannot verify the numbers from the cell outputs.

### 2.2. ThetaS-contents.ipynb, the first cells (JSON lines 22–30)

Lines 22–30 are the author's comments in cell `cell-0`:

- `ThetaS-contents.ipynb:23`: `# ap1_v130.frm.part2.unxor.2`
- `:24`: `# 000eff30 SOFTUNE REALOS/ARM is REALtime OS for ARM.COPYRIGHT(C) FUJITSU SEMICONDUCTOR LIMITED 1999`
- `:25`: `# 000f80d0 Shell Execute and RICOH`
- `:26`: `# 000fada0 H:/z01firm and 192.168.1.1, 255.255.255.0`
- `:27`: `# 000fe270 wlan/_ptpip_operation.c`
- `:28`: `# 001071e0 IPL Mount`
- `:29`: `# 0010ae20 RICOH Theta`
- `:30`: `# 0x0010ae9c-> 0x0010c816 Certificate bundle + private key`

Above them (lines 17–18) there is `openssl` output: `Subject: DC=local, DC=wifilabs, CN=Users, CN=wifi-user`; fingerprint `0B:C1:85:…:58:23`. The `dd` command with `skip=1093276 bs=1 count=6522` — line 32. The `openssl x509` command — line 33.

**Read in the file:** the author noted addresses inside the unpacked `ap1_v130.frm.part2.unxor.2`. These are offsets in the file, not memory addresses of the camera.

The list continues in `ThetaS-firmware-interesting.ipynb:86-137` (the same addresses plus): `0x00114440 acsensor`, `0x00119b00 usb charging`, `0x0011a300 audio`, `0x0011ebb0 CtrlUpdater.c`, `0x00121270 JobSystem, NUMOF_SECTIONS`, `0x00123990 serviceSetID, passphrase, cameraSerialNumber`, `0x00127b00 DSCProperty.c`, `0x00128020 b:\P_MY00.bin b:\P_BOX00.bin`, `0x0014eac0 Thermo_f.bin`, `0x0015ceb0 Ricoh` (line 112), `0x0017ca00 RawCompress` (line 114). "bad decode" marks — lines 105, 113 and 115.

### 2.3. Firmware format (UNITY)

- [DOC] `ThetaS-firmware-opening.ipynb:61` — a header dump: `UNITY FILE V1.10 / RICOH COMPANY`; `:128-132` — a hex dump: `0000 55 4e 49 54 59 20 46 49 4c 45 20 56 31 2e 31 30 UNITY FILE V1.10`, `0040 00 00 00 04 00 2a 52 40 7a 30 31 66 69 72 6d 36 .....*R@z01firm6`.
- [DOC] `ThetaS-firmware-better-xor.ipynb:519-520` — the same.
- [DOC] `ThetaS-firmware-interesting.ipynb:66-67`: `0x0 UNITY file header at 0x0 - clear text`, `## 0x46 *R@z01firm6`. `:78-79`: `0x2a5c00 UNITY file header - clear text`, `## 0x48 z01firm8`. `:75`: `#x 0x2a3c00 filenames, archive-like`.
- [DOC] `ThetaS.ipynb:156-179` — the class `FirmwareHeader`:
  - `:157` — `SECTION_SIZE = 0x200`, `:158` — `HEADER_SIZE = 0x800`;
  - `:163` — the size (BE u32 at offset `0x20`), `:164` — the file count (`0x24`);
  - `:169-173` — records of `0x40` bytes each: `+0x04` size, `+0x08…0x14` name (for example `z01firm6`);
  - `:179` — `self.end = info_files[0][0] + 0x800`.
- [DOC] `ThetaS.ipynb:183-190` — the class `FirmwarePart`: sections of `0x200` starting at `HEADER_SIZE` (`:189`).
- [DOC] `Theta-kt-attack.ipynb:44-48`: "5 files, 3 for theta m15 and 2 for the theta S"; "In each file we can see a part delimitor 'UNITY FILE V1.10'"; "The part header seem to be 0x800 bytes long. Then XOR obfuscation starts."
- [DOC] `Theta-kt-attack.ipynb:121-144` — the part sizes (`<Part 'ap1_v130.frm.part2', size: 0x0024dc00>` at `:131`, `<Part 'ap1_v130.frm.part1', size: 0x004f3800>` at `:133`, `gy1_v130.frm.part1` — `0x00619e00` at `:123`, `gy1_v121.frm.part1` — `0x00619e00` at `:128`). Nested sub-files `z01firm8 size:0x24d254` and `z01firm6 size:0x2a5240` (`:132-144`).

### 2.4. XOR: how it was removed

- [DOC] `ThetaS.ipynb:98-106` — the function `xor(data, key)`; `:111-150` — the class `Section`, `:141-146` — `xor`.
- [DOC] `Theta-key-bit-pattern.ipynb:10-12`: "there is an data-independant algorithm to generated the 4 bytes XOR keys, no cycle or pattern was found while looking at the keys themselves".
- [DOC] `Theta-key-bit-pattern.ipynb:48-52`: "From the known text attack we known XOR keys for sections: 1562 keys updated from 0x9b0a0 (1236) to 0x15e2a0 (2797) in ap1_v130.frm.part1; 1551 keys … gy1_v121.frm.part1"; "we know XOR keys are 4 bytes, covering 0x200 bytes sections".
- [DOC] `Theta-key-bit-pattern.ipynb:1424-1482` — `change_key('corrected', N, '…')` with source marks: `# kt @0x00000830`, `# revcase @0x00002c00`, `# flipbits @0x00006600` and so on. Example: line 1460, `key_manager.change_key('corrected', 1021, 'a4ffcd59') # kt @0x00080220`.
- [DOC] `Theta-key-bit-pattern.ipynb:1533-1552` — the output: `ap1_v130.frm.part2 ... 4714/4714 sections Xor-ed` and similar lines for all five firmwares.
- [DOC] `Theta-key-bit-pattern.ipynb:282-700` — a set of classes `CyclicalTicker` / `BinaryCyclicalTicker` that model the key generator (the author fits the states from a bit pattern).
- [DOC] `Theta-kt-attack.ipynb:105`: "we verified that the same XOR keys generator is used for both version of product".
- [DOC] `Theta-kt-attack.ipynb:167`: "## XOR key heuristic based on NULL values"; `:183-202` — the outputs `N sections/keys and N distinct keys` for each part.

**What this means:** the key is 4 bytes per 0x200 section. The keys were obtained in three ways: known text (a KT attack), a heuristic based on zeros, and fitting the generator. **Read in the file.**

### 2.5. The known-text attack and low-entropy blocks

- [DOC] `Theta-kt-attack.ipynb:226` — "low entropy sections … alternating blocks of 0x380 bytes of 0xff or 0x00".
- `:267-277`: `known_good_start = 0xf98a0`, `supposed_start = 0x9ae00`, `start_blocks_addr` is stepped by `0x380`; `:270` — `# part2 confirms with clear text at 0x9b7e0`; `:277` — `# entropy.png was generated from binwalk`.
- `:316-328` (for gy1): `# 0x0017be00 starts a 0x380 section of 0x00.` (`:316`); `# good decryption in part2` (`:320`); `known_good_start = 0x00185ab0` (`:321`), `supposed_start = 0x0017c000` (`:323`).
- `:350`: "Except at 0x000d4600 +0x200*32 (0x000d8600)".
- `:383-384` (the output): `1562 keys updated from 0x9b0a0 (1236) to 0x15e2a0 (2797) in ap1_v130.frm.part1`, `1551 keys updated from 0x17c0b0 (3036) to 0x23ddb0 (4586) in gy1_v121.frm.part1`.
- `:502-506`: the KT attack from `m15` onto all files.
- `ThetaS-firmware-opening.ipynb:22` — `!binwalk ap1_v131.frm`; `:46-47`, `:646-647` — `entropy.png` "was generated from binwalk"; `:705` — `!binwalk firm.xor.1`.

### 2.6. The contents of part1 (a file system inside)

- [DOC] `ThetaS-contents.ipynb:719` — `# last file is 0x390c00-> 0x00391ab8 (0xeb8)`.
- `:726` and `:774` — `# start is offseted by 0xa00.`
- `:727` and `:775` — the output: `%s - %d files - total 0x%x bytes`.
- `:790` — `start = part.HEADER_SIZE + 0x200 + _start`. That is, the offset of a file inside a part = `0x800 + 0x200 + start`, which gives the offset `0xa00`.
- Examples of the records the author printed from part1 (`ThetaS-contents.ipynb:78-269`, a fragment):
  - `:78` — `A:/fix/Sys_F.bin  start:00000200 size:00000100`;
  - `:91` — `A:/rosetta/loader.bin  start:0011f200 size:00000204`;
  - `:92-100` — `A:/fix/Hack_F.bin`, `FECL_F.bin`, `AE_F.bin`, `AWB_F.bin` (`start:00120000`), `Sensor_F.bin`, `Proc_F.bin`;
  - `:121-134` — `PwrLi_F.bin`, `PwrAc_F.bin`, `PwrNo_F.bin`, `PwrAd_F.bin`, `PwrPrm_F.bin`, `Button_F.bin`, `Thermo_F.bin`, `USBC_F.bin`, `LEDC_F.bin`, `Accel_F.bin`, `Cmpss_F.bin`.
- **Read:** part1 contains a file directory (`A:/…`) with start/size/u2-u4 fields. The `A:` drive in Pentax section 1 (`A:\cmd_dc.txt`) is the same volume name. **[HYP]** this is a similar scheme of logical drives.

### 2.7. OS and processor (what is confirmed, what is not)

- **Confirmed by a string:** `SOFTUNE REALOS/ARM is REALtime OS for ARM … FUJITSU SEMICONDUCTOR LIMITED 1999` — `ThetaS-contents.ipynb:24`, `ThetaS-firmware-interesting.ipynb:86`. Offset `0x000eff30` inside `ap1_v130.frm.part2.unxor.2`. This is an unpacked file, not RAW.
- **Another context:** `ThetaS-firmware-interesting.ipynb:118-120`: `# Freescale embedded web server`, `#/mqx.html`, `#/mcf51cn128.html`. The author puts them in a `# strings` block without tying them to a firmware part. **[HYP]** MQX and MCF51CN128 are from the Freescale/NXP (ColdFire) world; this is external knowledge, not confirmed in the files. This means that the camera may contain several processors or components.
- **Serial shell:** `ThetaS-firmware-interesting.ipynb:133-137`: `# Starting basic xmodem transfer...`, `# there must be some sort of Serial debugging shell`, `# Shell>`, `# ../os/../firm/shell/shell.c`, `# serial_rea_dat(TASK_PORTID, &cPtr, 1)`. This is a useful marker for finding the console.
- **Matches that do not exist:** T-Kernel, ITRON, TRON, Milbeaut, Ambarella, Socionext, RTOS, Cortex, MIPS: 0 matches across all the notebooks (`grep -c`).
- **Uppercase Fujitsu:** 2 matches (`ThetaS-contents.ipynb:24`, `ThetaS-firmware-interesting.ipynb:86`). Lowercase `Fujitsu` was not found in the notebooks.
- **The load address in memory:** not determined. `0xa00` is an offset inside the file (see 2.6), not a load address.
- **The entry point:** not determined.
- **The `ap1`/`gy1` labels:**
  - `Theta-kt-attack.ipynb:44` and `:102`: "3 for theta m15 and 2 for the theta S";
  - `Theta-kt-attack.ipynb:156`: `firmwares_parts_m15 = … if "ap1" in fname`; `:157`: `firmwares_parts_s = … if "gy1" in fname`;
  - but `ThetaS-contents.ipynb:24` (ap1_v130) is named "RICOH Theta", while `ThetaS-firmware-opening.ipynb:68` parses `ap1_v131.frm` in a notebook named `ThetaS`.
  - **A conflict inside the repository itself:** according to some notebooks `ap1` is the m15, according to others the S. Which label is correct cannot be decided from the files.
  - The label `Ricoh M15` appears in `Theta-kt-attack.ipynb:240` and `:275`; the label `Ricoh Theta S` — in `:292` and `:331`.

### 2.8. The notebooks and the environment

- [DOC] `ThetaS-contents.ipynb:1356-1369` and `Theta-key-bit-pattern.ipynb:2182-2196`: the kernel is `Python 2` (`python2`). The code contains `print` without parentheses, for example `ThetaS-contents.ipynb:727`, `Theta-key-bit-pattern.ipynb:184`.
- `Theta-key-bit-pattern.ipynb:425` — the comment `#[4] is at 0x000b0000`.
- `Theta-key-bit-pattern.ipynb:91` — `s_valid_slice_1 = slice(1300, 1364) # from ap1/theta m15`.

---

## 3. Techniques worth borrowing (for the Z50 and both files)

All the items are a **[HYP]** about applicability to the Z50; the files only list what was done there.

1. **Recognizing a container by its signature and checksum.** Pentax: `PENTAX XXXXX`, the sum of LE u32 mod 2^32 = 0 (`extract_firmware.py:81-84`). Theta: `UNITY FILE V1.10` and a 0x800 header with 0x40-byte records (`ThetaS.ipynb:156-179`). For the Z50 it is worth checking whether there is a checksum or a record table.
2. **Unpacking by block structure.** Pentax: a 2-byte big-endian size, `0xe000` — a block without compression (`extract_firmware.py:33-35`). Such blocks are easy to search for by the "size + mask" pattern.
3. **Searching text by offsets and converting to a virtual address.** Pentax: address = `0x40000000` + offset (`README.md:27`), strings in `strings-main.tsv` (`extract_firmware.py:98-100`). Important: in the raw compressed file the strings are useless (see 1.4.1) — unpack first.
4. **A command or function table as a map.** Pentax: `cmd_dc.txt` (346) and `cmd_cc.txt` (79) contain `name , address` (`extracted\resources\A\`). The table defines the list of decompilation targets (`toolsPentaxDecompile.java:20` reads `targets.tsv`). For the Z50: if the firmware has a "name → pointer" table, it can be used to quickly recover function addresses.
5. **Determining the base address from tables.** Pentax: the base address is confirmed by the command addresses and successful disassembly (`README.md:55`). For the Z50 — check which pointers in the tables fall inside the image range.
6. **Looking for the task table.** Pentax: the strings `Task Name / Task ID / Task Priority` (`strings-main.tsv:1366-1369`) and the command `SYS_tskt` (`index.tsv`). For the Z50 — look for the same strings or an "ID + priority + state" structure.
7. **Looking for the entry point.** Not done in either repository. Suggestion: check the first words of the image (ARM vectors) and pointers to `main`/initialization. In Pentax the header words (`manifest.json:8-20`) are the container structure, not vectors.
8. **Known-plaintext XOR.** Theta: known text or the string "SOFTUNE REALOS" gives the key (`Theta-kt-attack.ipynb:270`, `:320-323`). For the Z50 — look for sections with a known header or OS strings.
9. **Entropy and the search for uniform blocks.** Theta: binwalk entropy and a search for alternating `0x00/0xff` blocks of size 0x380 (`Theta-kt-attack.ipynb:226`, `:277`). Pentax: `main-entropy.json` (present in `reports\`).
10. **Comparing versions.** Theta: a search for identical sections between v110/v130/v131 (`ThetaS-contents.ipynb:1344` — "find similar files at different offset"; `Theta-kt-attack.ipynb:105`). Pentax: `validation.json` and hashes per part.
11. **Finding a console by strings.** Theta: `Shell>`, `serial_rea_dat`, `xmodem` (`ThetaS-firmware-interesting.ipynb:133-137`). Pentax: `DEBUG MODE <EN>` (`strings-main.tsv:15911`) and menu 1 (`README.md:158`). For the Z50 — search for console strings and jumps to them at the same time.
12. **A file system inside the image.** Theta: part1 contains an `A:/…` directory with start/size fields (`ThetaS-contents.ipynb:78-134`). Pentax: the resources `A:`, `B:`, `E:` (`README.md:49`). For the Z50 — look for "path + offset + size" records.
13. **Verification against a reference.** Pentax: the unpacking was verified byte-for-byte against a JavaScript reference (`README.md:51`), the SHA-256 of the source file is kept (`README.md:34`). This technique is worth repeating.

---

## 4. What could not be read or verified

- The Theta firmwares (`.frm`, `parts/`, `unxor/`) are absent from the repository: `B\firmwares\` contains only `keys\`. The numbers from the cell outputs are not verified.
- `strings-original.tsv`: its generator was not found in `tools\` (see 1.4.1), so its contents cannot be treated as decoded strings.
- The Pentax Ghidra project: `PentaxK1II.gpr` is 0 bytes. The project was not opened.
- `analysis\vendor\python\` (Pentax) and `ghidra-release.json` were not opened.
- The `.pkeys` files (Theta) were not opened.
- The file `oss_license\zxing\LICENSE.txt` was read by name only.
- Nothing was compared with the Z50: the note is limited to describing what is visible in these two repositories.
- Neither of the two projects gives a direct processor name (apart from "ARM 32-bit" for Pentax). The claim about Milbeaut and T-Kernel is not confirmed in these files.

## Provenance

- `<workspace>` — the research workspace [`Z:\proshivka`](../../../../README.md) (not included in the repository); `<tmp>` — the temporary directory of the workstation `C:\tmp`.
