# 11. LUT in video, Log, 10 bit / 4:2:2 and the module auto-loading architecture

[Русская версия](11-lut-log-plugins.ru.md)

> Archival document. Original: [`Z:\proshivka\mv10\docs\11-LUT-LOG-PLUGINS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/11-LUT-LOG-PLUGINS-RU.md), 2026-11-15.

Tags (the tags of the original are given in Latin form): Evidence classes — as in [../DEV-GUIDE-RU.md](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/DEV-GUIDE-RU.md) (the document itself carries no legend): [CAM] — verified on the camera; [STATIC] — static analysis of the stock image and the atlas; [CODE] — findings from the disassembled firmware code; [UNI] — executed in Unicorn on the stock image code; [HYP] — hypothesis; [EMU] — executed in an emulator (Unicorn with stubs); [CALC] — calculation; [CAM, per operator] — verified on the camera, as reported by the operator.
Date: 2026-11-15. Evidence classes — as in [`../DEV-GUIDE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/DEV-GUIDE-RU.md). Everything new here is a static analysis of the stock C2.60 image (`emulator/firmware/extracted/z50-eg-stock.bin`) and of the atlas; **nothing was executed on the camera or in the emulator**.

## 1. Short answers

| Wanted | Answer | Why |
|---|---|---|
| 10 bit into the file | no | the encoder frame is NV12 8 bit, `W×H×1,5` taken from a live camera (`09` §3); profile 100 (High); an H.264 block of the M-8M generation |
| 4:2:2 into the file | no | the same: a single UV plane of half height; there is no High 4:2:2 in the firmware |
| 10 bit over HDMI | not known, a separate large task | the same die in the Z6 outputs 10 bit N-Log over HDMI, so the silicon can; in the Z50 image the strings `N-Log`, `HLG`, `10bit` — 0 [STATIC]; the Z6 firmware and a comparison of the HDMI path are needed |
| "D-Log 2" | that is a DJI profile; Nikon's is N-Log, and the Z50 does not have it | a custom log curve is possible, but in 8 bit (§4) |
| Custom LUTs in video | a 1D curve — right now via NP3; per-channel + matrix — after one test on the camera (§3); a true 3D — no signs of the block | §2, §3 |
| Auto-loading of modules from the card, custom menu items | yes, feasible: one reflash for the resident, after that only files | §5 |

## 2. What was found in the image [STATIC]

### 2.1 The source tone tables lie in a writable RAM area

Next to the video mode table `0x106459CC` (which VTEST edits in RAM without flashing, `09` §5) lie:

| Address | What |
|---|---|
| `0x10643840`, `0x106439e0`, `0x10643b80` | three identical grids of 205 nodes each, 15-bit input (0…32767), the step denser in the shadows — curve nodes for the three channels |
| `0x10643d20` | 257 u16 values, 0…4095 in steps of 16 — the identity 12-bit curve (as many points as in NP3) |
| `0x10643f30`, `0x10644040`, `0x10644150`, … step `0x110` | gain tables of 129 values each, 1024 = 1.0 (the first decays 2662 → 1024) |
| `0x10644a00`, `0x10644ba0`, `0x10645560`, `0x106456e0` | other tables of the same module |

The part of the image `0x10000000–0x106FFFFF` executes from RAM and is writable — which means these tables are changed on the fly by an NKA application, by the same trick as VTEST.

### 2.2 A framework of 27 processing modules, the pointers are in RAM

- Registry: image `0x11d1ebd4` → RAM **`0xc18115c0`** (27 "getter" functions, each returns a module object). Recalculation of `.data` addresses: RAM = image + `0xAFAF29EC`.
- A module object is a table of 9 words: `+0x00…+0x10` service fields, **`+0x14` execute(ctx)**, `+0x18`, `+0x1c` a synchronous call, `+0x20` the identifier `0x431000NN`.
- Dispatcher: `0x100e5180` (worker task, queue `0xc1f527d8`), enqueue `0x100e52b2(номер, ctx)`, synchronous `0x100e5344(номер, arg)` and `0x100e5320`. It is called by the shooting-path functions `0x100abcd8`, `0x100b122a`, `0x100b18c8`, `0x100b5974`, `0x100b6982`, `0x100b78a8`, `0x100b8ae4`, `0x100f70d8`, `0x100f7b02`.
- **Module 0, id `0x43100002` — tone.** Object in RAM `0xc180f2a4`; execution `0x1022bd80` (stages `0x1022ba40` → `0x1022b984` → `0x1022b4b6` → `0x10229fae`), preparation `0x10229efc`. Working tables in RAM `0xc1f22d54…0xc1f239xx`. The last stage assembles the block of pointers to the §2.1 tables and starts the hardware job `0x100e2560` (3000 ms wait) via the driver `0x10110xxx` — register block `0x20202000`.
- Module 13 (`0x4310000f`) calls the tone inside itself (`0x1022bdaa`). The other 25 are not analyzed.
- In `.data` next to the tone object — RGB → YCbCr matrices with saturation steps: image `0x11d1c920…`, rows `77 150 29 / −43 −85 128 / 128 −107 −21` and variants with 131, 133, 136, 138. This is RAM, changed on the fly.

Consequence: **intercepting any module is a single word write in RAM** (`объект+0x14`), with no firmware edits and no trampolines. The wrapper calls the stock execution and then replaces the result — exactly what is needed for a custom LUT.

What I do not know: the size of the tone module working buffers is computed from the frame height, and the job runs with a wait for completion. This looks like frame-by-frame processing of a still (development, "Retouch"), not the streaming video path. **Whether module 0 works in video mode is the main open question**; the project's old binding "tone table `0x2006b100`" is a guess — other records show a DMA channel with a step of 3840 there.

### 2.3 The built-in debug frame dump

The strings `VrDbgMx`, `A:\EVR`, `MIPU.txt`, `IIP.txt`, `mip%05d.ycc`, `iip%05d.ycc`, the fields `YCbCrFormat`, `DataFormat`, `LineBytesY/C`, `AddressY/C` (`0x100d3198…0x100d3710`). The firmware contains code that writes to the card the frames after the MIPU and IIP blocks together with their format. If it can be invoked, it will directly show the format and bit depth of the frame inside the path. How it is enabled has not been analyzed.

### 2.4 Menu pages — also in RAM

The frame size page `0x11d8936c` lies inside `.data` (`0x11d0d614…0x11e0f014`); its RAM address is **`0xc187bd58`**. S136 edited it in the image; the same can be done on the fly from resident code. The limitation is the old one: the table can be extended only before the page has been opened.

### 2.5 The M10V SDK

`im_r2y.h`: gamma — a 256-point table (full + difference), 10- and 12-bit input modes, multi-axis colour correction, 4:2:2 or 4:2:0 output by choice. `im_iip.h`: LUT blocks, three CSCs, pixel depth 8/12/16 bit. There is no 3D LUT. That is, in this family 4:2:2 and more than 8 bits exist **inside** the ISP; the Z50's constraint is the encoder and the recording buffers.

## 3. Custom LUTs in video: the work plan

| Step | What | Firmware needed | Camera needed |
|---|---|---|---|
| 0 | a PC script `.cube` → NP3 (a 257-point luminance curve), loading via the stock Picture Control menu | no | yes, the stock way |
| 1 | **A test: does module 0 participate in video.** Over USB (`z50_console.py read`) capture `0xc1f22d54…0xc1f23c00` and `0xc180f2a4` in video mode, change Picture Control Standard → Flat → Monochrome, capture again. Read-only | no | yes |
| 2a | If the tables change: the LUTLAB application (NKA) places a wrapper on `0xc180f2a4+0x14` and, after the stock computation, replaces the curves; for the test — inversion | no | yes |
| 2b | If they do not change: look for the writer of the video path by tracing registers in QEMU while changing Picture Control (`03` §4) | no | no |
| 3 | a PC script: `.cube` → "R/G/B curves + 3×3 matrix + curves" with an estimate of the approximation error | no | no |
| 4 | the LUT menu (§5) | yes, once | yes |

Format on the card: the camera only sees 8.3 names; `NAME.CUBE` will show up as `NAME~1.CUB`. Therefore the card receives the result of the PC script: `A:\LUT\NAME.L1D` (a header, three curves, the matrix, the original name). Parsing `.cube` text in the camera is possible (WonderLantern does that), but without libc and floating point it is not needed.

What will not happen: an exact 3D LUT in video. In software — five orders of magnitude are missing (`03` §1); no hardware block was found.

## 4. Log and the extended range

- The Z50 has no N-Log; the N-Log curve is published by Nikon, and it can be put into NP3 or (after step 2a) into the tone tables.
- Recording stays 8 bit 4:2:0. True log in 8 bit gives banding on skies and skin. The practical option is a moderate flat curve on top of FLAT and the maximum bitrate (`09` §5).
- A curve does not increase the sensor's range: it only decides how much of it gets into the 8 bits. There will be a gain over the stock FLAT, but a small one. How much light the ISP clips before the tonal curve has not been measured.

## 5. Architecture: the resident + modules from the card

Now: the loader is flashed (S138); it launches a single file `A:\SNAKE.NKA` from a menu line, in video mode only. VDLAB can already list `A:\*.NKA` and launch any of them (`10` §2.3). What is missing: autostart, background modules and custom menu items.

```
power-on → kernel → the NKHOST task (a resident in the firmware, priority 130)
   waits for the card → if the safety button is held or there is no A:\NKA\ — it exits, stock camera
   A:\NKA\AUTO\*.NKA  → loaded into the heap, init(api2) called — the module registers menu items, hooks, tasks
   A:\NKA\APPS\*.NKA  → only names into the "Programs" list (games, utilities), loaded on choice
   A:\LUT\*.L1D       → only names into the "LUT" list
camera menu → the "Extensions" line → a page assembled by the resident from the registered items
```

| Part | Solution | Based on |
|---|---|---|
| Autostart | the task is created from the tail of the applications initialization, not from the hook `0x11D0D600` (the kernel is not there yet) | S27/S138: task creation works [CAM] |
| Safety fuse | no card or no `A:\NKA` folder — the code does not execute; plus skipping via a button held at power-on | removing the card returns the stock camera without a reflash |
| API v2 | v1 + `menu_add(страница, текст, обработчик)`, `hook_module(номер, обёртка)`, `ram_patch(адрес, старое, новое)` with rollback, `task_spawn`, `key_inject`, `settings_load/save` (a file on the card) | the module registry and the menu pages are in RAM (§2.2, §2.4) |
| Menu items | a single "Extensions" line in the setup menu + custom pages; a separate tab of the main menu — no | the model is WonderLantern Z30 "Extensions → SD Modules"; the format of the tab icons has not been analyzed |
| LUT | a `LUT.NKA` module in AUTO: a page with the list of `A:\LUT`; the chosen file is remembered and applied by the wrapper of the tone module | §3, depends on step 1 |
| Games | a "Programs" page from `A:\NKA\APPS`; `ui_suspend` for the duration of the game | NES works on the camera [CAM] |
| Gamepad → camera | a `PAD.NKA` module: a task reads the gamepad state and calls `key_inject` (the bits `0xc25565e8`) or the internal recording start | gamepad pairing does not pass yet (S151 awaits verification); the internal recording-start call (PTP `920A`) was not found |

Whether it works in photo mode: the resident — yes, it is not tied to the video menu line. Hooks of the photo path — only after `photo_safety_probe.py`.

Remote recording start with no development at all: the stock Bluetooth remote ML-L7 and SnapBridge (from memory, the Z50 supports them — check the manual).

## 6. Risks

- Writing to the module object and to the tone tables changes stills too, if the module is shared. First experiments — in video mode only, with the original word restored on exit; powering the camera off resets everything.
- The wrapper executes in the dispatcher's worker task on either of the two cores: after writing the code — cache reset on both; inside the wrapper, no waits and no files.
- Autostart is the only place where a module error can interfere with power-on. The safety fuse is mandatory; the first version of the resident loads modules only after live view appears.

## 7. Not known

- Whether module 0 participates in video and in live view (step 1).
- What modules 1…26 do; where the colour matrix for video is computed.
- The format of the tone module output tables (bit depth, channel order).
- How to enable the `VrDbgMx` dump.
- Whether the Z50 HDMI path has 10 bit.

## 8. Camera test 2026-11-15 [CAM]

Script `../apps/usb/z50_toneprobe.py` (read-only, debugger S70R), snapshots in `../evidence/camera/toneprobe/` (`base1…base3` — the original Picture Control, `mono1` — "Monochrome"). Camera in video mode, live view, no recording.

| What | Result |
|---|---|
| Registry `0xc18115c0` and all 27 module objects | matched the image word for word — the `.data` address recalculation is correct |
| Working tables of the tone module `0xc1f22d50…0xc1f23c00` | zeros in all four snapshots: **module 0 does not run in the live view of video mode** |
| Matrices `0xc180f300…`, dispatcher queue `0xc1f527d0…` | did not change |
| Registers `0x20068000…0x2006bfff` when switching to "Monochrome" | beyond the noise, `0x20068270` changed (0 → `0x38000000`) and `0x2006933c` (0 → 1); the rest — DMA addresses, counters and gains that drift on their own. There are no curve tables in this block |

What this means: step 2a from §3 drops out for video (intercepting module 0 is only good for stills, if it works there — not verified). `0x2006933c` is a bank switch: `0x100e4224(банк, 16 байт)` then `0x100e4230(банк)`, called by `0x100caa76` and `0x100cafec`. The ISP control module — functions `0x100c7000…0x100cb400`, state in RAM `0xc261dcc0…0xc261e700`, about a hundred driver operations via the thunks `0x100e3e00…0x100e4440`.

Next snapshot (`snap --isp --wide`): RAM `0xc261d000…0xc261f000` and those registers of the `0x2006`, `0x2038`, `0x203c`, `0x2020`, `0x2402` blocks that the firmware itself writes at fixed addresses (163 groups of 16 bytes). Do not read the `0x2016`, `0x2017`, `0x202c` blocks: on 2026-11-04 reading them crashed USB on the camera.

## 9. Where the video curves really live: the IMP0 block and the LUTLAB hook (2026-11-15)

A second series of snapshots (`monoW1`, `monoW2`, `stdW1`, "Monochrome" ↔ "Standard") and code analysis.

**The `0x20068000…0x2006bfff` block contains no curves** [CAM]. The project's earlier record "tone table at `0x2006b100`" is wrong. When Picture Control changes, only `0x20068270`, `0x200682f0`, `0x2006933c` (bank), `0x2006b32c`, `0x20065420` (`0x00180018` ↔ `0x00300030`) change there.

**The colour and tone of live view are made by the IMP0 block, `0x20380000`** [CAM][STATIC]:

| Address | What |
|---|---|
| `0x20380018` (0 ↔ 7), `0x203800fc` (0 ↔ 1) | enabling of the stages; they change with "Standard" ↔ "Monochrome" |
| `0x20380b00…`, `0x20380b64…` | the colour matrix (in "Standard" `000000bd 01450ffd 0fd50dcc 026001f5 0dfd000e`) |
| `0x20383900, 3aa0, 3c40, 3de0, 3f80, 4120` | **six curve tables, step `0x1a0`, 103 words each (`0x19c` bytes)**: 3 channels × 2 sets |
| `0x20382400…`, `0x203842c0…`, `0x203844c8…`, `0x20384a74…` | other table memories (not analyzed) |

The table memories read as zeros over USB (write-only) — a ready-made curve cannot be pulled out of the camera from outside.

**The curve loader** [STATIC]:

- `0x10112a10(handle, набор 0/1, канал 0..2, src)` — copies 103 words into the table (`0x1011385c`), table base + `[handle+4] << 18`.
- the wrapper **`0x100e271e(handle, S)`**: `S` — six pointers (ch0set0, ch0set1, ch1set0, ch1set1, ch2set0, ch2set1), zero = leave the table untouched. It is called from `0x100e19f2(handle, P)` at `0x100e1ca4` with `S = P[0x5c]` (`P[0x54]` → `0x100e279a`, gamma control).
- live path: `0x100bd9c8(индекс, src)` → `0x100e25ee/0x100e2602`; parameter slot `0xc2356b98 + индекс·0x8f0`, `P = слот + 0x34`. On the camera slot 0 is active; between switches `P[0x5c] = 0`, and the old pointers (`слот + 0x64c`, `0xc2b95674…`) lead into already reused memory [CAM]. The curves are loaded once — on entering the mode and on changing Picture Control — from temporary buffers.

Conclusion from this: a custom curve can be fed only at the moment `0x100e271e` is called. The function lies in the part of the image that executes from RAM (`0x10000000…0x106FFFFF`); its first 10 bytes on a live camera equal the stock ones (`70 b5 0c 00 05 46 38 d0 23 68`) [CAM].

### LUTLAB 1

`../apps/lutlab/lutlab.c`, build `../apps/build_lutlab.py` → `../apps/out/lutlab/SNAKE.NKA`, test `../apps/lutlab/test_lutlab.py`.

- INSTALL: a `0x1500`-byte block from the heap (never freed), the stub inside it; at `0x100e271e`, through a writable mapping, `ldr.w pc, [pc, #4]` + the stub address (10 bytes) is written; before the write the stock bytes are verified, after it — `cache_clean`, ICIALLUIS, BPIALLIS. The block address is kept in the free RAM words `0xd0395ef0` (`LUT1`) and `0xd0395ef4`.
- the stub: a call counter, a copy of every non-zero original table into the block, at `replace = 1` — replacement of the pointer in `S`, then the five displaced instructions and a jump to `0x100e2728`.
- SAVE: the whole block into `A:\LUTLAB.BIN` (`+0x10` pointers, `+0x140` six tables of `0x1a0` each), log `A:\LUTLAB.TXT`.
- TEST: REVERSE — replacing the table with itself in reverse word order (a check that "the replaced table reaches the picture"; the format is not known yet). REMOVE restores the 10 stock bytes. Nothing is written to flash; powering the camera off removes everything.

Test in Unicorn on the stock image code [UNI]: the stock function makes 618 writes (6 × 103 words) into `0x20383900…0x203842b8`; with the hook in capture mode the writes match the stock ones, six tables captured, `S` unmodified; the `S = 0` path and the path with two tables match the stock ones; in replacement mode the replacement tables go to the IMP while the capture holds the stock ones; registers r4–r8 and the stack preserved.

Not verified on the camera: writing to code from an application itself (VTEST wrote only data tables), the behaviour when the function is called by the other core at the moment of the write (the write runs with interrupts disabled, the literal comes before the jump, but the second core is not stopped).

### What is next

1. Capture on the camera → the format of the 103 words (input grid, bit depth, meaning of the two sets).
2. A PC tool: `.cube` / a Log formula → six tables (+ matrix `0x20380b00`), files into `A:\LUT\`.
3. LUTLAB 2: a file list from `A:\LUT\`, selection with arrows and instant display on live view (a way is needed to trigger a table reload without changing Picture Control — a direct call of `0x10112a10` with the handle of the active slot).
4. The resident and an item in the main menu — per §5.

Limitation of the method: six one-dimensional curves and a 3×3 matrix are not a full-fledged 3D LUT. A Log curve, contrast, monochrome, split toning and per-channel shifts map exactly; a `.cube` with cross-colour shifts — only approximately. Recording stays 8 bit 4:2:0 (§2), so Log will give a gain in highlights/shadows, but with a risk of banding under strong colour grading.
## 10. Capture on the camera 2026-11-15: the curve format and a working replacement [CAM]

Files: `../evidence/camera/lutlab/LUTLAB.BIN`, `LUTLAB.TXT`.

- Writing to code from an application works: the hook installed, the camera did not hang. Over the session, 1053 calls of `0x100e271e`, 20 of them with tables (the rest with `S = 0`).
- **The replacement reaches the picture**: after TEST: REVERSE and a Picture Control change the live view became a negative — as it should be with a curve written backwards.
- **Table format**: 205 `u16` values + 2 zero bytes (= 103 words). Value `i` is the curve output at node `i` of the input grid `0x10643840` (the same one, 205 nodes: 0, 1, 2 … 8, 10 … 16, 20 … the step grows to 256 … 32512, 32767). The input is a **linear** 15-bit signal, the output 15 bit.
- The stock curve of the captured mode: 0, 312, 427, 514 … 29271. This is a power curve with an exponent of ≈ 0.44–0.45 (1/2.24) in the shadows and midtones, with a shoulder in the highlights; maximum 29271 of 32767 (0.893).
- All six tables in the capture are identical: R, G, B and both sets get the same curve. What sets 0 and 1 differ in cannot be seen from this capture.

Consequence: the table sits on the linear signal and is itself the "light → code" transfer function. A Log curve (or any other OETF) is set directly in it, 205 numbers; recalculation through the stock gamma is not needed. Per-channel curves (split toning, balance) — three different tables.

Not verified: what happens at an output above 29271 (headroom or clipping); which Picture Control was active at the moment of the saved capture (the file holds the state at `LOADS = 8`); whether the replacement affects the recorded file the same way as the live view.

## 11. Recording, two IMP processors, the set of curves (2026-11-15)

- The replacement lands in the recorded file: `DSC_0242.MOV`, shot with TEST: REVERSE, was recorded as a negative [CAM, per operator].
- For the curve loader the `handle` is a permanent object; one byte is taken from it, `[handle+4]` = the processor number: 0 → tables `0x20383900…`, 1 → `0x203c3900…` (shift `<< 18`). The two objects are held in `[G+4]` and `[G+8]` (`0x100e25ee`, `0x100e2602`) [STATIC]. The order of tables in `0x10112a10`: channel 0 — `0x20383900` / `0x20383aa0`, channel 1 — `0x20383c40` / `0x20383de0`, channel 2 — `0x20383f80` / `0x20384120` (set 0 / set 1).
- [HYP] If one processor feeds the screen and the other the encoder, then "a normal picture on the screen, Log in the file" is done by replacing the curves of only one of them. Not verified: which processor feeds what and whether both work in video. The check — a replacement with a condition on `[handle+4]`.
- Applications have file reading and folder listing available (`z50_open_read`, `z50_read`, `z50_list` in [`emulator/tools/nka/z50.h`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/tools/nka/z50.h); the NES emulator uses them) — listing `A:\LUT\` and parsing `.cube` in the camera are possible.

### Curve files

`../apps/lutlab/make_luts.py` → `../apps/lutlab/LUT/` (a copy on the card: `A:\LUT\`).

The `NAME.NKC` format, 1252 bytes: `'NKC1'`, a 12-byte name, then the R, G, B tables of 206 `u16` each (205 values on the `0x10643840` grid + a zero) — exactly what the loader accepts. The output maximum is left stock, 29271.

| File | What |
|---|---|
| `STOCK` | the stock curve from the capture |
| `LOG8`, `LOG10`, `LOG12` | a pure logarithm: 8 / 10 / 12 stops below clipping, uniform over the codes; each with `PC/LOGn-TO-STD.cube` (33³) — return to the stock look in the editor |
| `FLAT`, `PUNCH`, `FADE` | the stock one with lowered / raised contrast, with lifted black |
| `GAMMA22`, `LINEAR`, `NEGATIVE` | utility ones |
| `WARM`, `COOL`, `TEALORNG`, `MATRIX` | per-channel curves (split toning) |

About Log: the table input is the linear signal clipped at 32767; middle grey (input ≈ 6144) sits 2.4 stops below the clip. The curve does not return the highlights clipped before it; it redistributes the codes in favour of the shadows. With 8-bit recording `LOG12` gives noticeable banding after the contrast is restored; the practical options are `LOG8` or `LOG10`.

LUTLAB 2 (curve selection in a menu, `.cube` recalculation in the camera, separate replacement per processor) — §12; the set of files and the scaling of `PC/*.cube` are updated there.

## 12. LUTLAB 2 (2026-11-15)

Sources `../apps/lutlab/lutlab2.c`, `lut_core.h` (parsing of `.cube` and of `.NKC` files), `lut_builtin.h` (generated by `make_luts.py`); build `../apps/build_lutlab2.py` → `../apps/out/lutlab2/SNAKE.NKA`; test stand `../apps/lutlab/test_lutlab2.py`. LUTLAB 1 is left as it was (`../apps/out/lutlab/SNAKE.NKA`).

### What is new in the analysis

- `0x100e271e` is exactly six calls of `0x10112a10(handle, набор, канал, src)`, and that one is a copy of 103 words into the table memory (`0x1011385c`), no locks and no waits [STATIC]. Therefore (1) the function can be replaced by a stub entirely, (2) the tables can be written at any moment by the same loader — without changing Picture Control.
- The objects of the two processors: `G = 0xc180afc4` (the literal at `0x100e2760`), `[G+4]` and `[G+8]` [STATIC].
- `DSC_0242.MOV` was analyzed on a PC: H.264 3840×2160, full range (`yuvj420p`), 64 % of the pixels at code 255 — the recording is indeed a negative [CAM]. From this: **the maximum of the stock curve, 29271, = code 255 of the file**. The v1 generator assumed 255 = 32767; the v1 `PC/*.cube` were wrong by 11 %, the new ones were recalculated.

### The hook

The same 10 bytes at `0x100e271e` as in LUTLAB 1 (verified on the camera), but the stub replaces the function entirely: it remembers the `handle` and counts the loads per processor, copies the stock tables into the block (the curve of the current Picture Control), and hands the loader a replacement table wherever `mask` has the bit `процессор·6 + таблица` set (table = channel·2 + set). Nothing is written into the firmware structures. Cell `0xd0395ef0` = `LUT2`; the block is `0x1500` bytes: `+4` mask, `+8` calls, `+0xc` loads[2], `+0x14` handle[2], `+0x1c` source[6], `+0x34` have, `+0x140` six stock tables, `+0xb00` six replacement tables, `+0x14c0` the curve name. The LUTLAB 1 hook is recognized ("OLD HOOK") and removed by the REMOVE HOOK item.

### Menu

| Item | What it does |
|---|---|
| `TARGET` (OK or ←/→ from anywhere) | where the curve goes: `ALL`, `IMP0`, `IMP1` (one processor only), `SET0`, `SET1` (one table set only) |
| `LIVE APPLY` | ON — after a table is chosen it is written immediately by the firmware loader; OFF — the curve will take effect at the next load (a Picture Control change) |
| `OFF: STOCK CURVE` | the stock curve (the captured one is restored) |
| `LOG10`, `LOG8`, `LOG12`, `NLOG` | built-in Log curves |
| `FLAT` … `NEGATIVE` | built-in looks (12 of them) |
| `NAME.NKC`, `NAME~1.CUB` | files from `A:\LUT\` |
| `CONVERT ALL .CUBE` | recalculate all the `.cube` files of the folder into `.NKC` anew |
| `SAVE CAPTURE` | the block into `A:\LUTLAB.BIN`; the curve of the current Picture Control into `A:\LUT\CAPTURE.NKC` |
| `REMOVE HOOK` | restore the stock tables and the 10 stock bytes |

Line 2 of the screen: the hook and the load counters `IMP0:n IMP1:n`; line 3: the active curve and the target. To the right of the list a transparent window onto the live view is left. The hook and the chosen curve remain after exiting the program until the camera is powered off; the last curve and target are written to `A:\LUT\LUTLAB.CFG`, and at the next launch the cursor stands on it.

Instant apply writes only into the processor that the firmware itself loaded after the hook was installed (`loads > 0`): its block is certainly enabled. Therefore, the first time after the camera is powered on, Picture Control must be changed once (or video mode exited and re-entered) — status `CHANGE PIC.CTRL`; after that the curves change instantly.

### "A normal picture on the screen, Log in the file"

The means is `TARGET`. If the screen and the encoder are fed by different processors (or different table sets), one of the options `IMP0` / `IMP1` / `SET0` / `SET1` will give Log in the file only. The check on the camera: choose `NEGATIVE` (it is visible at once), cycle through the four targets, and for each look at the screen and record 2 seconds. A counter of `IMP1:0` after a Picture Control change means the second processor does not work in this video mode — then `SET0` / `SET1` remain to be checked. **This is a hypothesis, not verified on the camera**; if both the screen and the file go through one processor and one set, they cannot be separated this way.

### Custom `.cube` without a computer

Any `.cube` (1D up to 65536 points, 3D up to 256 set aside, `DOMAIN_MIN/MAX`, `LUT_xD_INPUT_RANGE`, numbers with an exponent) is put into `A:\LUT\`. The camera shows the short name (`SUNSET~1.CUB`). On selection the file is read in chunks of 16 KB and parsed without floating point; the result is saved next to it as `SUNSET~1.NKC` and is taken ready-made the next time.

What exactly is done: a `.cube` is a LUT over the codes of a finished picture, while the camera table sits on the linear signal. Therefore the LUT is applied **on top of the stock curve**: `новая(x) = cube(штатная(x))`; from the 3D LUT the grey axis is taken (r = g = b), three values per point — a separate curve for each channel. The stock one is the captured curve of the current Picture Control, and before the first capture — the built-in one from §10. Tone and the tinting of shadows/highlights are conveyed. Saturation and hue rotations are not conveyed (for example, `NOIR.cube` in the camera will give only contrast, not black and white) — that is the limit of three one-dimensional curves.

### Curves

Built into the program (no card files needed; same-named `.NKC` files are hidden from the menu): `LOG10`, `LOG8`, `LOG12`, `NLOG`, `FLAT`, `PUNCH`, `FADE`, `CINE`, `WARM`, `COOL`, `TEALORNG`, `MATRIX`, `GOLDEN`, `GAMMA22`, `LINEAR`, `NEGATIVE`.

| Curve | Middle grey, code out of 255 | Note |
|---|---|---|
| `LOG8` | 179 | the least banding |
| `LOG10` | 194 | the main option |
| `LOG12` | 204 | the fullest range, 12 stops below clipping; in 8 bit, banding after grading |
| `NLOG` | 93 | the Nikon N-Log formula (`650·(x+0,0075)^(1/3)` below 0.328, above that `150·ln x + 619`, code/1023), grey = 18 %; ready-made LUTs for N-Log fit; it occupies only codes 32…153, because above grey we have 2.4 stops, not 6 |

The N-Log formula was written from memory, not checked against the Nikon document; the junction point matches (451.8 on both sides).

`LUT/PC/`: `NAME-TO-STD.cube` (3D 33) and `NAME-TO-STD-1D.cube` (1D 4096, more accurate in the shadows) — return to the stock look. `LUT/*.cube` — our samples, true 3D LUTs of 33³: `SUNSET`, `ARCTIC`, `VINTAGE`, `BLEACH`, `CROSS`, `NOIR`, and the one-dimensional `CONTR1D`; they are good both for the editor and for checking the recalculation in the camera.

### Test stand [UNI]

`test_lutlab2.py`: the built application on the firmware image with its page table (MMU enabled), the real `0x100e271e` and loader, a card model with short names. 22 checks out of 22: the stock function; hook installation; loading by the firmware at `ALL` (both processors get LOG10, the stock tables captured, `S` unmodified, r4–r8 and the stack intact); partial load; `IMP0` / `IMP1` / `SET0` / `SET1` with instant writing; `.cube` selection with recalculation; `CONVERT ALL` (7 of 7, deviation from the Python reference ≤ 3 of 29271); `SAVE CAPTURE`; `OFF`; a `.NKC` file; `NLOG`; `REMOVE HOOK`; settings.

### Not verified on the camera

- All of LUTLAB 2 on hardware (on the camera only the 10 hook bytes and the fact that the replacement reaches the screen and the file have been verified).
- Writing the tables by the loader from an application task during live view (the firmware does the same write on a Picture Control change, but from its own task).
- Which processor and which set feed what; whether the second processor works in video.
- Opening a file by the short name `NAME~1.CUB` (in QEMU the listing returns such names; the NES emulator uses them for `.NES`).
- Whether the live view is visible in the transparent window while the UI tasks are stopped.
- Channel 0 = red (`WARM` / `COOL` will show it immediately).

## 13. The first run of LUTLAB 2 on the camera, and version 2.1 (2026-11-15)

Data: `../evidence/camera/lutlab2/` (`LUTLAB.TXT`, `LUTLAB.CFG` from the card), clips `DSC_0243…0245.MOV` on the card.

### What the camera showed [CAM]

- LUTLAB 2 launches, the hook installs, the curves reach the file: `DSC_0243` shot with `MATRIX` (green shadows), `DSC_0244`, `DSC_0245` — with a Log curve.
- The live view window in the program menu is black. The reason: the program is launched from the camera menu, and under an open menu there is no live view. From inside the program the picture cannot be shown.
- `CARD FILES 0x11` = 17: the camera saw only `.NKC` files. The `NAME.cube` files on this card are returned with long names, while 2.0 accepted only 8.3 (`NAME~1.CUB`). The `.cube` recalculation in the camera therefore never ran.
- In `LUTLAB.CFG` `live = 0`: instant apply was off in the menu; the curves took effect via a Picture Control change. Whether instant writing works on hardware is not visible from this data.
- The 2.0 log was overwritten at every launch, so it is unknown with which curve and with which target (`TARGET`) `DSC_0244/0245` were shot and what the `IMP0/IMP1` counters showed.

### Is the Log recorded correctly — no, not clean

Comparison of `DSC_0244/0245` with `DSC_0243` (the same frame; for `0243` the per-channel `MATRIX` was shot, giving the linear input of the table; green channel, medians over 18 brightness intervals):

| File model | Mean error, fraction of a code |
|---|---|
| a single curve `LOG8` / `LOG10` / `LOG12`, exposure fitted within ±3 stops | not among the best; the slope is twice as steep as observed |
| `LOGn` on top of the stock curve (`LOG10`, +0.5 stop) | 0.009–0.011 |
| `LOG8` twice, the same exposure | 0.009 (`0244`), 0.021 (`0245`) |

That is, in these files the signal passed **two tonal stages in a row**: the slope in the shadows is 0.04–0.07 of a code per stop instead of 0.10 for `LOG10`. The picture is overexposed: median 222 of 255, a quarter of the pixels in codes 249–255. As Log material these two files are bad: the highlights are squeezed into the six top codes.

Possible causes, indistinguishable from this data:
1. Picture Control was changed between clips (that is how the curve was applied at `live = 0`), and it also changes other stages of the path (contrast, brightness, possibly the tables `0x20382400…`) that LUTLAB does not touch;
2. the two table sets (0 and 1) are not duplicates but successive stages, or stages of different parts of the frame, and with a partial target (`SET0`/`SET1`/`IMP0`/`IMP1`) one of them remained stock;
3. the autoexposure meters the signal after the table and, on a Log curve, drives the exposure away.

To answer this, a control series is needed: mode M, fixed ISO and shutter, one Picture Control for all clips, `LIVE APPLY: ON`, target `ALL`; 2 seconds each of `OFF`, `LINEAR`, `GAMMA22`, `LOG8`, `LOG10`, `LOG12`, `NLOG`. `LINEAR` and `GAMMA22` will show what stands after the table; the 2.1 log will tie the clips to the curves.

### LUTLAB 2.1

- **HOTKEYS: BACKGROUND** — the program returns the screen and the buttons to the camera and keeps running. On live view, `DELETE` (trash) or `OK` held for 0.7 s cycles `OFF` → `LOG10` → `LOG8` → `LOG12` → `NLOG` → the curve chosen in the menu; the name is shown in the top line for 2 seconds. To end — select the Apps line in the menu again (the loader sets `stop_request`). The `DELETE` binding is from static analysis of the key codec; it was not verified on the camera. `OK` is verified.
- Long names: `NAME.cube` and `NAME~1.CUB`, up to 27 ASCII characters; longer ones are counted in the log.
- The log `A:\LUTLAB.TXT` keeps the last 8 KB of the previous runs; after each switch — a status line: the mask, calls, loads `IMP0/IMP1`, captured tables, the `handle` of both processors and the values of `[G+4]`, `[G+8]`.
- The live view window was removed from the menu.

Test stand: 28 checks out of 28 (a session with background mode added: `DELETE`, long and short `OK`, termination via `stop_request`, restoration of the camera screen, log preservation between runs).

### "Screen without Log, file with Log" — status

Unsolved. From the first launch it is only known that at target `ALL` Log is visible both on the screen and in the file. The check of the targets `IMP0` / `IMP1` / `SET0` / `SET1` is now done in background mode within a minute (see above), and the log will show the counters. If no target separates the screen and the file, the second path remains — an inverse curve in the screen path (the LCD controller `0x20144000`); it has not been analyzed.

## 14. The second run (2.1) and LUTLAB 2.2: curves per Picture Control (2026-11-15)

Data: `../evidence/camera/lutlab2/LUTLAB-2.1.TXT` (the 2.1 log from the card), clips `DSC_0246…0257.MOV` on the card.

### What the camera showed [CAM]

- In video mode only processor 0 loads the tables: `LOADS n/0`. Processor 1 never loaded.
- Only set 0 goes into the picture. A clip with target `SET1` is indistinguishable from the stock one; with target `SET0` — like `ALL`.
- The screen and the file receive the same table. The targets `IMP0/IMP1/SET0/SET1` do not separate the screen and the file; the user confirms: what is on the screen is in the file too. Therefore `TARGET` was removed in 2.2.
- `LIVE APPLY` works on hardware: `WRITTEN 1`, the curve takes effect immediately.
- The firmware reloads the tables 3–4 times per session (including at recording start); the hook survives this.
- Background mode: `SWITCHES 0` in both sessions. Whether the `DELETE` / long `OK` presses reached the program is unknown; 2.2 writes to the log which key bits it saw in the background (`KEYS SEEN IN BACKGROUND`).
- The processor object addresses on the camera: `[G+4] = C1801CEC`, `[G+8] = C1801CF4`.

### Log in the file — still not a clean curve

The control clips `0250` (`GAMMA22`), `0251` (`NLOG`), `0253` (`LOG8`) are not described by any simple model: a single curve; a curve + gamma/gain after it; an exposure shift — the error is above 0.02 of a code. The shadows in the file are noticeably higher than computed. The cause was not found. Candidates: Active D-Lighting and other adaptive stages; the autoexposure metering the signal after the table; stages of the path that LUTLAB does not touch. For the next check: mode M, fixed ISO and shutter, Active D-Lighting off.

### LUTLAB 2.2

- **`MODE: BY PICTURE CONTROL`.** The curve is bound to the Picture Control that is set in the camera at the moment of selection. The Picture Control is recognized by its own firmware tonal table (4 nodes: 40, 90, 132, 190; tolerance 64 of 29271). Up to 8 bindings. After that, the curves are switched by the camera's stock Picture Control menu, on live view; an unbound Picture Control stays stock. The hook picks the curve itself at every table load.
- **`MODE: ALL PICTURE CONTROLS`** — the previous behaviour, one curve for everything.
- **Auto-restore.** The mode, the curve and the bindings live in `A:\LUT\LUTLAB.CFG` (`LCF4`, 360 bytes). The first launch after the camera is powered on installs the hook and reloads everything by itself; a binding whose file is no longer on the card is dropped (`DROPPED, NOT ON THE CARD`), the rest are kept. The program still needs to be launched after power-on: nothing is written to flash.
- In the menu: `*` — the curve of the current Picture Control, `+` — bound to another one; the second line shows `THIS PC` and the number of bindings; `PC#xxx` — a short number of the current Picture Control based on its table.
- `OFF` in binding mode removes the binding of the current Picture Control; `CLEAR ALL BINDINGS` — all of them.
- `SAVE CAPTURE` additionally saves the curve memory of the LCD controller (`A:\LUTLAB.LCD`, 0x400 bytes from `0x2014a000`) and the video layer registers.
- `TEST: LIVE VIEW WINDOW` — a probe: it enables the LCD video layer (`DISP_SRC_ENABLE |= 1`) and makes the right part of the menu transparent. The register state before and after is written to the log; on exit it is restored.

Not verified on the camera: whether the tables of different Picture Controls at the input of `0x100e271e` differ enough to tell them apart (Standard / Neutral / Flat — they should; Standard / Vivid — a question), and whether Active D-Lighting changes the table. The log will show this: `SIG a b c d CHANGES n` in every status line.

### "Screen normal, file Log" — status

Not possible through the tonal tables: the screen and the file take the same table (see above). What remains is an inverse curve in the screen path — the curve memory of the LCD controller `0x2014a000` (`DISP_LUT`, 33 points). Its format and the way the firmware writes it have not been analyzed; there are no direct references to the address in the image. 2.2 dumps this memory into a file; from the dump it will become clear whether it is used, and in what form.

### Picture Control in the camera menu

Adding new items to the stock Picture Control menu (custom names) is not done in this version: the style records and the names lie in the firmware image (`0x11384c1c…`), and the format of a user `NP3` is not confirmed without a sample from the camera. Instead, the LUTLAB curves are bound to the existing menu items. To make custom items too, a sample is needed: "Picture Control management → Load/save → Copy to card" (this will produce `NIKON\CUSTOMPC\*.NP3`).

Test stand: 37 checks out of 37 (binding, tolerance, three Picture Controls, restart after "power-off" with the file deleted, binding reset, background mode, hook removal).

## 15. The third run (2.2) and LUTLAB 2.3: curves as Picture Control files (2026-11-15)

Data: `../evidence/camera/lutlab2/LUTLAB-2.2.TXT`, `LUTLAB-2.2.LCD`, `LUTLAB-2.2.BIN`.

### What the camera showed [CAM]

- **The live view window.** The LCD video layer is enabled even without us: `SRC EN 1`, format `00300000`, 720×480, buffer `ED733000` / `ED8B3000`. The window is nevertheless black: under its own menu the camera does not output the live view; the buffer is empty. There is nothing to enable; the probe was removed. From inside a program launched from the menu there will be no picture until the program itself starts the live view path (this is Nikon code; the chip SDK does not have it).
- **The LCD curve memory** `0x2014a000…0x2014a400` reads as zeros (`LUTLAB.LCD`). Either it is not used, or it is write-only. The "inverse curve on the screen" path is closed based on this data.
- **Binding by Picture Control does not work.** Over 49 loads the table signature never changed (`SIG 4660 13272 23569 28548 CHANGES 1`): at the input of `0x100e271e` the table is one and the same for all Picture Controls. The distinction of the styles is made elsewhere in the path. The `BY PICTURE CONTROL` mode is useless (kept in 2.3, off by default).
- The Monochrome Picture Control stays black and white under any LUTLAB curve: the curve is tonal; the colour is removed by another stage.

### The NP3 format — from the firmware code [CODE]

Analyzed: writing `0x101e97ea` and reading `0x101e85a2` (a list item), `0x101e9664` (the curve block), the check `0x101e7f5c`, file enumeration `0x101e90aa` (`B:\NIKON\CUSTOMPC\PICCONnn.{NP3,NP2,NCP}`, up to 30 of each type) and `0x101e8f40` (the same extensions in the card root, any name).

```
00  "NCP\0"
04  records: label (4 bytes, high byte first), length (4), data
    0x100  4   "0300"
    0x200  20  name, printable ASCII, zero-terminated
    0x300  2   base style (0x00C3, 0x028E, 0x02CF, 0x064D = monochrome, 0x0801…, 0x0807…0x0814)
    0x400  2   0..2, 0
    0x500…0x1600  2 each: value, kind. The kinds are fixed: 1 4 4 4 4 4 4 0 0 4 1 1 1 1 1 1 10 4
                  value 0xFF = not set, otherwise clamped into its own range around 0x80
    2      0x242  curve block: 0x40 bytes of header, 257 values of 16 bits, high byte first
    … 4 zero bytes at the end
```

Without a curve the file is 0xF8 bytes; with a curve, 0x342. Label 2 must have the length 0x242. Unknown labels are skipped.

Not established from the code: the scale of the 257 values and the meaning of the 0x40 header bytes of the block (the reading code does not check them). Adopted: 0…32767; the header as in the Nikon Capture curves (`49 30`, frame 0/255, gamma 1.00, two points). To verify the scale, `PICCON98.NP3` (`TEST LOG10 X2`, 0…65535) and `PICCON99.NP3` (`TEST LOG10 12BIT`, 0…4095) were written.

The curve of the file = the LUTLAB table recalculated onto the output of the stock curve: `c(STOCK(L)) = LUT(L)`, 257 points. For a `.cube` this is the grey axis of the LUT. The green channel is taken: in NP3 there is one curve, and the file does not convey separate R/G/B (split toning `WARM`, `COOL`, `MATRIX`…).

### LUTLAB 2.3

- `apps/lutlab/make_np3.py` — a PC generator; `apps/lutlab/LUT/NP3/` and `NIKON\CUSTOMPC\` on the card: `PICCON01…23.NP3` (16 built-in curves and 7 `.cube` samples), the names being the curve names.
- The program writes the same files itself: at first launch (if there is no `PICCON01.NP3`) and via the `WRITE PIC.CONTROL FILES` item (it also recalculates new `.cube` files from the card). The `NIKON\CUSTOMPC` folder must exist.
- In the camera: "Picture Control management → Load/save → Copy to camera", choose the file and the cell C-1…C-9. After that the curve is an item of the stock Picture Control menu with a caption, with live view on selection; the program and the hook are not needed for it, and it survives powering the camera off.

Verification: all 23 files were accepted by the firmware's own parsers `0x101e85a2` and `0x101e9664` in Unicorn (the name, the base style and the 257 values were read back exactly as written; a corrupted file was rejected) — `check_np3.py`. LUTLAB test stand: 39 of 39; the program's files match the `make_np3.py` files (the built-in ones — byte for byte).

Not verified on the camera: whether the "Copy to camera" menu shows these files, and how the camera interprets the scale of the curve.
## 16. LUTLAB 2.4: loading into the cells C-1…C-9 without the camera menu (2026-11-15)

Data: `../evidence/camera/lutlab2/LUTLAB-2.3.TXT`.

### What the camera showed (2.3) [CAM]

- 2.3 launches; the hook and the restore after power-on work (`RESTORE FROM LUTLAB.CFG`, `RESTORED LOG12`).
- Background mode: `SWITCHES 0`, `KEYS SEEN IN BACKGROUND 00002039`. The bits of `DELETE` (0x1000) and `OK` are not among those seen: with the camera UI running, these buttons do not reach the program. Hot buttons do not work in this form.
- The user did not load the `.NP3` files through the camera menu; loading without manual steps is needed.

### How the camera menu copies a Picture Control from the card [CODE]

The handler of the "Copy to camera" item is `0x1047da62` (state `[0xc1836e68+2] == 8`):

| Call | What it does |
|---|---|
| `0x101e956a ()` | enumerates `NIKON\CUSTOMPC` and the card root; a file `PICCONnn.NP3` gets the number `0xC7 + nn` |
| `0x1041e796 (файл, запись[0x60])` | the list record for the file; 1 = the file was accepted by the parser |
| `0x101ae248 (файл)` | reads the 0x242 curve block into `0xc28b10d2`, sets `[0xc18e86ec+0x10] = 1`, returns the address or 0 |
| `0x101ed302 (ячейка, блок)` | the cell's curve: setting `0x900 + k`, 0x242 bytes (`0x101ae044`) |
| `0x1041e66e (ячейка, запись)` | the cell's name and parameters (`0x101ed2e2`); before that, the menu copies `запись+0x1a → запись+0x2c`, 0x12 bytes |

Cell numbers: `0x1C…0x24` = C-1…C-9 (`0x101e9f28` translates them into the settings `0x900…0x908`; `0x4E…0x56` — the second set, `0x909…0x911`).

### LUTLAB 2.4

The `LOAD 9 INTO PIC.CONTROL` item: the program writes the nine files anew, returns the screen and the tasks to the camera (the calls take firmware locks; they cannot be made from our own menu) and performs the same sequence for C-1…C-9: `LOG10`, `LOG8`, `LOG12`, `NLOG`, `FLAT`, `PUNCH`, `FADE`, `CINE`, and as the ninth — the curve last chosen in the menu (including a `.cube` from the card), otherwise `GAMMA22`. Before each step, a line in the log; the result for 2.5 s in the top line of the screen. The program resets the `[0xc18e86ec+0x10]` flag itself, before and after reading the block.

This is a write into the camera settings (the nine user Picture Controls); the previous content of C-1…C-9 is replaced. It is preserved after power-off, as with copying through the menu.

Test stand: 42 of 42. The firmware calls in the test stand are a model (the order, the file and cell numbers, the curve block, the copy of the parameters, the flag reset); the settings functions themselves are not executed in the emulator. Not verified on the camera.

## 17. The 2.4 hang on the camera and LUTLAB 2.5 (2026-11-15)

Data: `../evidence/camera/lutlab2/LUTLAB-2.4-hang.TXT`.

### What the camera showed (2.4) [CAM]

The `LOAD 9 INTO PIC.CONTROL` item, twice: the camera hung and rebooted. In the log, both times the last lines are `PICTURE CONTROL: LISTING THE CARD` and `  C-1 <- PICCON1 LOG10`. The card enumeration (`0x101e956a`) completed; the failure is in one of the four calls for the first cell. 2.4 did not save the log between them, so which one exactly is unknown.

### What is visible from the code [CODE]

- `0x101e958e` (the list record): file number `0xC8 + i`, `i` ≤ 0x80; for `PICCONnn.NP3` `i = nn − 1`. Lock `0xc28a3180`, a copy of 0x60 bytes from `0xc28a5ddc + i·100`. There is nowhere to hang.
- `0x101e973e` (the curve block): at `[0xc18e86ec+0x10] ≠ 0`, 0 immediately; otherwise the path, reading the file, `0x101e9664`.
- `0x101ae044`: writing the setting `0x900 + k` goes through `0x10172792` → `0x10172724`: a change list from the pool (`0x10077612`), the value (`0x100c4bde`), then `0x101f8730` — the list into the queue and the event flag `0xc238c588`. There is no waiting for a reply. The change is then parsed by a camera task.
- `0x101adab4` (name and parameters): the cell table `0xc292e418`, an element of 0x58 bytes per cell number: byte 0 = 1 — the cell is occupied, from +4 the record (name first). Empty cell: the record is copied into the table and into the setting.
- The program task stack 0x4000, priority 0x26.

The cause of the failure is not established from the code. Not ruled out: the camera task's reaction to the new curve (the scale and the block header are not verified on the camera), stack shortage, the task context.

Curve scale: in the open NCP parser (`mini-film`, Rust) the values of the 257-point table are limited to `0x7FFF` — matching the adopted 0…32767. A third-party source; not verified on the camera.

### LUTLAB 2.5

- The item is named `ADD LUTS TO PIC.CONTROL`.
- First the `.cube` files from the card under their own names, then the built-in ones: `LOG10`, `MATRIX`, `NLOG`, `LOG12`, `LOG8`, `FLAT`, `CINE`, `FADE`, `PUNCH` — no more than nine in total.
- Occupied cells are not touched. The curve is written into a free cell; if a cell already carries the name of this curve — into that very one. For those that did not get a cell — the line `NO FREE CELL FOR …`.
- The log is saved after each call: `1 ENTRY READ`, `2 CURVE READ`, `3 CURVE STORED`, `4 CELL STORED`; before the start — the state of the cells (`C-n USED имя` / `FREE`) and the stack address.

There are nine cells: settings `0x900…0x908`; the table and the camera menu are designed for C-1…C-9. The camera's built-in styles have other numbers; this code does not touch them. More than nine curves at once do not fit into the camera menu.

Test stand: 43 of 43 (an occupied cell of someone else's not written; a curve with the name of an occupied cell written into that very cell; the log step by step). The firmware calls in the test stand are a model. 2.5 was not verified on the camera; the cause of the 2.4 failure is not fixed, the build is a diagnostic one.

## 18. The 2.5 failure on the camera and LUTLAB 2.6 (2026-11-16)

Data: `../evidence/camera/lutlab2/LUTLAB-2.5-hang.TXT`.

### What the camera showed (2.5) [CAM]

- All nine cells are free (`C-1 FREE` … `C-9 FREE`). The program task stack at entry `C5203E78`.
- For `C-1 <- PICCON17 ARCTIC` the lines `1 ENTRY READ`, `2 CURVE READ`, `3 CURVE STORED` were written; the line `4 CELL STORED` is absent. Writing the curve (setting `0x900`, 0x242 bytes, with a notification) goes through. The failure is after entering `0x1041e66e` → `0x101adab4` (the name and parameters of the cell).

### Emulation [EMU]

`0x1041e66e (0x1c, запись)` was executed in Unicorn on the firmware image with zeroed memory and stubs for the locks and the change queue (`emu_set.py` in a temporary folder of the session). The function returns 1. The order for an empty cell:

| Step | Call |
|---|---|
| numbers | `0x101e642c (ячейка, &id, &x, &тип)` → id `0x708` for C-1, type 0; `0x101ad958 (id)` → `0x1246` |
| check | `0x101e69c6 (запись)` → 1 |
| tables | a record of 0x54 written at `0xc292e418 + ячейка·0x58 + 4` and `0xc292fd88 + …`, byte 0 of both = 1 |
| setting | `0x101727e4 (id, запись, 0x54, 1)`; `0x1017294a (1, id, запись, 0x54)`; `0x101727e4 (id2, запись, 0x54, 1)` |
| lists | `0x101ad7f0 ()` → `0x101ea344` → `0x10207c54`: the list of occupied cells, the event flag `0xc238c588` |

The deepest stack point is about 0x600 bytes below the entry; stack shortage (0x4000) is ruled out. There is no failure inside the function itself in emulation; on the camera the cause is in the camera state or in the task that parses one of the notifications.

The list record for our file: `+0x14` = 1, `+0x1a` = `80 80 80 80 ff ff 80 80 80 80 ff 80 ff ff ff ff ff ff`. The labels `0xC00` and `0xD00` (kind 0) are not read by the parser.

### LUTLAB 2.6

The fourth step is broken down into the same calls, one by one, with a saved log line before each: `4 IDS …` (the numbers, the type, the record in hexadecimal), `4A TABLES`, `4B SETTING`, `4C SETTING, STORE 1`, `4D SECOND SETTING`, `4E LISTS`, `4 CELL STORED`. The last log line after a failure names the call. For occupied cells, their content (0x58 bytes) is written to the log. A cell that already carries the name of the curve receives only the curve.

Test stand: 43 of 43; the firmware calls are a model. Not verified on the camera.

## 19. The 2.6 failure on the camera and LUTLAB 2.7 (2026-11-16)

Data: `../evidence/camera/lutlab2/LUTLAB-2.6-hang.TXT`.

### What the camera showed (2.6) [CAM]

The last saved line is again `3 CURVE STORED`; the line `4A TABLES` is absent. Between them, 2.6 calls only functions without side effects (`0x101e642c`, `0x101ad958`, `0x101e69c6`) and saves the log. So the failure of 2.5 and 2.6 is not tied to writing the cell: the camera crashes a short time after the curve write (`0x101ed302`, setting `0x900`). Assumption: the failure is deferred, in the camera task that parses the change. It is not established what exactly triggers it — the content of our block or the write itself from the program task.

### LUTLAB 2.7

For the first cell the order is changed and pauses with log marks are added (`+500 MS, ALIVE`):

1. `OWN` — the curve block of this cell as the camera holds it (`0xc28a31ec + k*0x248`), and `OUR` — the block from the file.
2. `T1` — the cell's own block is written back into the cell (the same data, the same call), a 2 s pause.
3. Writing the cell step by step `4A`…`4E`, a 1 s pause after each.
4. `3 THE CURVE OF THE FILE` — our curve, a 2 s pause.

A failure at `T1` — the cause is in the call from the program task; a failure only after item 4 — in the content of the block.

Test stand: 43 of 43; the firmware calls are a model. Not verified on the camera.

## 20. Colour beyond the curves: the IMP matrix and its loader (research, 2026-11-16)

Goal: to convey from a `.cube` not only the grey axis (three curves) but also the cross-colour shifts — saturation, hue rotation, channel mixing.

### What was found in the code [CODE]

The set of colour parameters is loaded by **`0x100e279a (handle, G)`**. There is a single call — `0x100e1c9c`, `G = P[0x54]`, right before the curve load (`0x100e1ca4`: `0x100e271e (handle, P[0x5c])`, already hooked by LUTLAB). With `G = 0`, nothing is loaded.

| Offset in `G` | Loader | IMP registers (`+ [handle+4] << 18`) | What |
|---|---|---|---|
| `+0x00`, 10 × u16 | `0x10112960` | `0x20380b00…b10` | matrix A: 9 coefficients in 13-bit fields; `m[9]` — 15 bits in the high half of `b00` |
| `+0x14`, 9 × u16 | `0x10112c92` | `0x20380b64…b74` | block B: the first word signed 16 bit, then 8 values of 12 bits each |
| `+0x26` | `0x101129e6` | `0x20380b14`, `b18` | 2 words |
| `+0x2e`, `+0x36`, `+0x3c`, `+0x54`, `+0x78`, `+0x88`, `+0x9a`, `+0x9e`, the byte `+0xae` | `0x10112dbe`, `0x10112bd4`, `0x10112a42`, `0x10112ac6`, `0x10112cf8`, `0x10112e14`, `0x10112ea8`, `0x10112f12`, `0x10112e7c` | next to `0xb64` and on | not analyzed |

The layout of matrix A: `b00 = m9<<16 | m0`, `b04 = m1<<16 | m2`, `b08 = m3<<16 | m4`, `b0c = m5<<16 | m6`, `b10 = m7<<16 | m8`.

### Cross-check against the register snapshot [CAM]

The "Standard" snapshot from §9: `000000bd 01450ffd 0fd50dcc 026001f5 0dfd000e`. If the fields are read as signed 12 bit:

```
m0..m2 =  189  325   -3     sum 511
m3..m5 =  -43 -564  608     sum   1
m6..m8 =  501 -515   14     sum   0
```

Conclusion [CALC]: one unit = 512; the first row gives the brightness, the other two — the colour-difference signals. This is a matrix from the camera RGB → Y/C, into which the saturation and the hue of the Picture Control are already baked (in "Monochrome" the block changes). Which column corresponds to which channel, and whether the matrix stands after the per-channel curves, is not established from the code.

### What this gives

Hooking `0x100e279a` by the same trick as `0x100e271e` (the first 10 bytes `70 b5 0c 00 05 46 3a d0 30 f0 dd f8` contain relative jumps — the stub must reproduce them itself: `beq` to `0x100e2818`, the call of `0x10112960`, the return to `0x100e27a6`). In the stub: a copy of `G` into its own block (capture); on replacement — its own `G` with a modified matrix A.

With the matrix, these become available: saturation (scaling the two bottom rows), true monochrome (zeros in them), hue rotation (rotating the pair of rows), channel mixing (multiplying by a 3×3 matrix on the right). Together with the three curves this is the model "per-channel curves + linear mixing". It is not equal to a 3D LUT: saturation depending on brightness, or a separate correction of a single hue, cannot be conveyed this way. No hardware 3D LUT was found in this path.

### Not established

- Whether the matrix changes only on a Picture Control change (like the curves) or more often (white balance).
- The order of the stages: curves → matrix, or the other way round.
- The meaning of block B and of the other fields of `G`.
- Nothing from this section has been verified on the camera.

### Next step

A LUTLAB build with `G` capture (0xb0 bytes into the log for "Standard", "Monochrome", "Vivid") and a trial of `SATURATION 0` / `SATURATION x2` on live view. Based on the result — a PC tool: `.cube` → three curves + matrix with an estimate of the approximation error.

## 21. LUTLAB 2.8: the colour of a 3D LUT via the matrix, preview (2026-11-16)

### What was added

1. **The second hook — `0x100e279a (handle, G)`.** The function is replaced entirely by a stub in the resident block (like `0x100e271e`): the stub saves a copy of `G` (0xb0 bytes, per processor) and calls the same 12 loaders. It changes nothing itself.
2. **The matrix after the curves.** The curve stub, after loading the tables, calls `colour_apply` (also in the block): `C × (матрица прошивки из G)` is written into the registers `0x20380b00…b10` by the stock loader `0x10112960`. `C` is the LUT colour change in the Y, Cb, Cr coordinates: `Y' = Y + c01·Cb + c02·Cr`, `Cb' = c11·Cb + c12·Cr`, `Cr' = c21·Cb + c22·Cr`. The values are signed 12 bit, clamped to ±2047.
3. **The matrix from a `.cube`.** When the file is read, a 9×9×9 lattice is stored. Least-squares fitting: `LUT(r,g,b) ≈ M · (f_r(r), f_g(g), f_b(b))`, where `f` is the grey axis (it also goes into the three curves), the row sums of `M` = 1. `C = K · M · K⁻¹` (BT.709). The curve file with a matrix is `NKC2` (1272 bytes: `NKC1` + 9×int16 + a flag). Old `.NKC` files from `.cube` are recalculated at first selection.
4. The built-in `MATRIX` got a saturation matrix of 0.8.
5. Menu items (at the end of the list): `COLOR FROM LUT: ON/OFF`, `COLOR TEST: OFF/MONO/X2`, `PREVIEW ON LIVE VIEW`.
6. **Preview on live view** (`PREVIEW ON LIVE VIEW`): the screen and the buttons go to the camera. `DELETE` — the next LUT (all the curves of the menu); `DELETE` held — the previous one; `OK` held for 0.7 s — the picture without the LUT and back.
7. **A sample in the menu.** Under the list, two rows of 24 swatches each (12 grey, 12 colour): `ORG` — as is, `LUT` — through the curve under the cursor and its matrix. It is drawn when the cursor stands still for 0.25 s. For a `.cube` without an `.NKC` — the hint `OK = READ THIS .CUBE`.

### What is conveyed and what is not

Conveyed: tone, the tint of the shadows and highlights (three curves), saturation, hue rotation, channel mixing (the matrix). Not conveyed: changing one hue without the others, saturation depending on brightness — the processor has no 3D table for that; the block `G+0x14` (`0x20380b64…`) and the other fields of `G` are not analyzed.

### What has not been verified on the camera

- The meaning of the matrix (`Y, Cb, Cr`, 512 = 1) is derived from a single register snapshot and the loader code. Verification: `COLOR TEST: MONO` must give a black-and-white picture, `X2` — a doubled saturation. If that is not so, the colour is switched off by the `COLOR FROM LUT: OFF` item; the curves do not depend on it.
- The second hook itself was not run on the camera. `SAVE CAPTURE` and `COLOR TEST` write `G` to the log (the lines `G0 +00…`).
- Cells C-1…C-9: the 2.7 code unchanged, the cause of the failure not established (there is no 2.7 log).

### Dynamic range

The tone table receives the linear signal up to the sensor saturation; the `LOG10`/`LOG12`/`NLOG` curves already use its entire input. More range cannot be gotten from the curve: an exposure shift is needed (underexposing for the highlights), which is outside LUTLAB.

### Test stand

55 of 55 (`apps/lutlab/test_lutlab2.py`); the firmware calls for Picture Control are a model, the colour function and its loaders are real code of the image.
