# The video mode table and the K1/K1b modules: baking Open Gate into firmware

[Русская версия](mode-table-patch.ru.md)

Up: [README.md](../README.md)

Statuses: table/selector analysis — **[STATIC]+[UNI]**; module boots in QEMU — **[QEMU]**;
**none of the modules was ever flashed to a camera**.

## 1. The video mode table

| Item | Address |
|---|---|
| Table: 30 records × `0x1C` bytes | `0x106459CC` |
| Record format | `{H<<16\|W, fps code, frame duration, 0, GOP N<<16\|M, max bitrate, avg bitrate}` |
| Row selector (`mode_row_index`) | `0x103542DC` (table literal `0x10354408`) |
| Record copy (`mode_row_copy`) | `0x103543C4` |
| GOP getter | `0x103543E6` |
| Copy readers | `0x10275B0C` (×2), `0x10275CB4`, `0x10276B42`, `0x10277C98`, `0x104D8418` |
| FPS codes | 0=59.94, 1=50, 2=29.97, 3=25, 4=23.976, 5=119.88, 6=100, 7–9=slow-mo; unmapped → row 6 |

Selector row map (verified by executing the stock code on Unicorn: 176 inputs and an exhaustive
5632-input sweep, 0 mismatches):

| Size code | FPS codes | High/Normal rows |
|---|---|---|
| 0 (4K) | 2, 3, 4 | 0/1, 2/3, 4/5 |
| 1 (1080) | 0, 1, 2, 3, 4 | 6/7, 8/9, 10/11, 12/13, 14/15 |
| 1 (1080) | 5, 6 | 16/17, 18/19 |
| 1 (1080) | 7, 8, 9 | 24/25, 26/27, 28/29 |
| 2 (720) | 0, 1 | **20/21, 22/23** |

**Rows 20–23 are free**: they hold 1280×720 59.94p/50p; there is no 720p mode in the Z50 menu and
size code 2 never occurs in stock. Stock values: 4K High 144/120, Normal 72/60 (Normal and Low share
one row). The table executes from RAM (`0x10000000–0x106FFFFF` → physical alias `0xCC400000`), so it
can be patched by a module or live.

## 2. The K1 and K1b modules (boot-tested in QEMU)

The modules are the **stock EG module C2.60** (`eg1630_026000.bi`, SHA-256 `57e834fa…`) with changed
bytes and a recomputed CRC. The two module files are attached as assets of the GitHub Release —
names, sizes and SHA-256 are in [../release/README.md](../release/README.md); the repository tree
keeps the `.diff.json` byte diffs and the builders
([patches/](../patches/README.md)):

| Module | Contents | SHA-256 | QEMU |
|---|---|---|---|
| `K1-hi-2997p-N15_lo-25p-N12` | rows 20/21 = 3840×2560 **29.97p N=15**, rows 22/23 = 25p N=12; selector `0x103542EC` `02→03`; bitrates 180/150 | `e480cc2b30ea282320fe7dc35263deca335a88a657941ccd67bdf28b199d5c9f` | **boots** (power 4, screen identical to stock) |
| `K1b-hi-23976p-N15_lo-25p-N12` | same, but 20/21 = **23.976p N=15** | `78f48f4cdd797abaf8c045e71a90a88a66a31a6c6be518e1e7a90a570dfa4412` | **boots** |

Six edits per module (full old/new bytes in the adjacent `.diff.json`): four table rows (image
addresses `0x10645BFC`, `0x10645C18`, `0x10645C34`, `0x10645C50`) and two selector code sites
(`0x103542EC`, `0x103543A6`) + 2 CRC bytes at the end.

![QEMU screen after booting K1b](../images/qemu-boot-k1b.png)
*K1b booted in QEMU: the stock video-mode screen, pixel-identical to stock.*
![Stock screen in QEMU for comparison](../images/qemu-boot-stock.png)
*Control: the stock module in the same QEMU.*

## 3. The key finding: N=12 in rows 20/21 hangs the boot

The old `og-rows-c` patch (rows 20–23 = 3840×2560 23.976/25p, **N=12** in the 20/21 pair) **hangs at
boot**: power 0, pending_mask 2, no screen. A byte-level cross-check showed `og-rows-c`
(SHA-256 `36d903bc…`) and K1b (`78f48f4c…`) differ by **exactly four bytes** — `0x625C0E` and
`0x625C2A` (the N field: `0C → 0F`, 12 → 15) and two CRC bytes. The selector code is identical.

Rules derived from the B4q runs:

1. **Use only N=15 in rows 20/21** (in stock N scales with fps: 59.94→30, 50→24, 25→12; 15 is the
   stock value for 29.97). N=12 in the 22/23 pair is fine (25p with N=12 boots).
2. The mechanism ("who reads rows 20/21 during early boot") is unknown [HYP] — the rule is empirical;
   the emulator caught it before any camera.
3. **Every module with code edits goes through a QEMU boot test** with `--trust-patch`: the emulator's
   stock loader rejects modules with code edits inside `0x103542DC..+0xE8`; Unicorn benches do not
   catch the `og-rows-c` hang.

## 4. How to expose rows 20–23 to the user

By itself the K1 module **does not add a menu row**: nothing issues size code 3 in stock, and
creating one is forbidden — the native `recordable_time_ms` (`0x1026EE8E`) returns **180 000 ms
(3 minutes)** for code 3 instead of 29:59 [UNI]. So rows 20–23 are reached by **renumbering rows in
`mode_row_copy` while `OGT1` is armed**: the standard menu item (size code 0) takes the OG row
instead of its own. For the plan layout (20/21 = 23.976p, 22/23 = 25p) the renumbering is
"2/3 → 22/23, 4/5 → 20/21"; K1 distributes the pairs differently (20/21 = 29.97p, 22/23 = 25p), so
its renumbering differs (size 0, fps 2/3/4 → rows 20/21). This is reasoning from the table only —
**never executed on camera** [HYP]. The size code stays 0, the 29:59 limit is preserved.

Builders: [patches/tools/make_og_rows_b4q.py](../patches/tools/make_og_rows_b4q.py) (the
parameterized version that built K1/K1b) and
[patches/tools/make_og_rows.py](../patches/tools/make_og_rows.py) (the original — it built the
boot-hanging `og-rows-c` with N=12, kept as documentation of the mistake).

## 5. Delivery: a flashed EG module is the standard route

- **The project's standard delivery mechanism is a flashed EG module**: that is how our S131…S144
  builds shipped (their table has 4K width 3216 and 180/150 bitrates), and a third-party bitrate
  patch.
- **K1/K1b are built on stock C2.60.** If the camera runs an S131…S144 build — **do not replace its
  module with a stock-based one**: the same edits (rows + selector) must be ported into that build's
  module. Before any flash, read which EG module the camera actually has.
- **Alternative — a live RAM edit over USB** (same bytes: rows at image `0x10645BFC…0x10645C6C`,
  in RAM — the physical address via the page tables with PA base `0xCC400000`, plus the two selector
  code sites). **Caution:** VTEST never ran on camera, such a write killed a Z5, and nobody ever
  edited selector code in RAM. A readback against the `old` field of `.diff.json` and a page write
  permission check are the prerequisites; the decision to perform such a write has not been made yet.
- Flashing a module follows the SAPP rules: **hold the buttons BEFORE inserting the battery** (see
  [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.md) and [safety.md](safety.md)).

## 6. Post-install verification checklist (both routes)

1. For 29.97p: 30p mode, `c2.py b --ref1 0xF236B000 --start 26 --ch 2640 --pyr 660 --seconds 10`;
2. start/stop `0x2001`, live preview survives the stop;
3. ffprobe: 3840×2560, 29.97 fps, 0 errors, frame count = stsz;
4. watch the encoder load of 1.151 M MB/s separately [HYP until camera];
5. photo and 1080p behave like stock (differential check).
