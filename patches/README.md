# Patches: the K1/K1b EG modules, diffs and the builder

[Русская версия](README.ru.md)

Up: [README.md](../README.md)

**None of the modules was ever flashed to a camera.** Flashing is at your own risk,
following [docs/safety.md](../docs/safety.md) (SAPP: buttons BEFORE the battery).

**Where the module files are.** The two `.bi` modules are stock Nikon firmware modules (31 404 090 B
each), so they are **not kept in the git tree** — they are attached as assets of the GitHub Release:
names, sizes, SHA-256 and install steps are in [../release/README.md](../release/README.md). This
folder keeps what belongs in the tree: the `.diff.json` byte diffs, the builders and the checksums.

## 1. Module status

Every module is a copy of the stock `eg1630_026000.bi` (SHA-256 `57e834fa…d30fc1`, 31 404 090 B);
only stock bytes and the CRC change. An EG module executes from RAM and contains the video mode
table (`0x106459CC`) and the selector code (`0x103542DC`).

| Module (Release asset) | What it changes | QEMU boot | Verdict |
|---|---|---|---|
| `K1-hi-2997p-N15_lo-25p-N12.QEMU-BOOT-OK.bi` | rows 20/21 = 3840×2560 **29.97p (N=15)**, 22/23 = 25p (N=12); selector `0x103542EC` `02→03`; bitrates 180/150 | **boots**: power 4, screen like stock | candidate #1 for a camera |
| `K1b-hi-23976p-N15_lo-25p-N12.QEMU-BOOT-OK.bi` | rows 20/21 = 3840×2560 **23.976p (N=15)**, 22/23 = 25p (N=12) | **boots** | replacement for the hanging `og-rows-c` |
| *(not published)* `og-rows-c` (`eg1630_026000.og-rows.bi`, SHA-256 `36d903bc…`) | rows 20–23 = 3840×2560 23.976/25p, with **N=12** in rows 20/21 | **hang**: power 0, pending_mask 2 | **DO NOT FLASH**; the trigger is N=12 in the 20/21 pair |

SHA-256 of the Release assets:

```
e480cc2b30ea282320fe7dc35263deca335a88a657941ccd67bdf28b199d5c9f  K1-hi-2997p-N15_lo-25p-N12.QEMU-BOOT-OK.bi
78f48f4cdd797abaf8c045e71a90a88a66a31a6c6be518e1e7a90a570dfa4412  K1b-hi-23976p-N15_lo-25p-N12.QEMU-BOOT-OK.bi
```

The checksums match the `result_sha256` of the adjacent `.diff.json` files — the same bytes that
passed the QEMU boot. The `result` field inside `.diff.json` points to a scratch build folder of the
working environment and is kept as part of the build record.

## 2. What exactly changes (see `.diff.json`)

Six edits in K1: four table rows (image addresses `0x10645BFC`, `0x10645C18`, `0x10645C34`,
`0x10645C50`; old/new bytes in the json) and two selector code sites (`0x103542EC`: `cmp r4,#2 →
cmp r4,#3`; `0x103543A6`: the fps→rows pair decoding) + 2 CRC-16/X.25 bytes at the end of the
module. Independent cross-check: `og-rows-c` and K1b differ by **exactly four bytes** —
`0x625C0E` and `0x625C2A` (N: `0C → 0F`) and two CRC bytes. RAM row dumps from the live firmware and
run reports: the hanging `ogrows` shows power 0 and pending_mask 2; `k1/k1b/stock` show power 4,
pending 0.

## 3. Rules (full version — [docs/mode-table-patch.md](../docs/mode-table-patch.md))

1. Only **N=15 in the 20/21 pair**; N=12 is fine in the 22/23 pair.
2. Every module with code edits goes through a QEMU boot test with `--trust-patch` first.
3. Do not create size code 3 (3-minute record limit); expose the rows by renumbering in
   `mode_row_copy` under `OGT1`.
4. **K1/K1b are built on stock C2.60**: if the camera runs an S131…S144 build (4K width 3216 and
   180/150 inside), do not replace its module wholesale — port the edits into that build's module.
5. A live RAM write of the table rows is not the normal route (VTEST never ran on camera; such a
   write killed a Z5).

## 4. Building and verification

- [`tools/make_og_rows_b4q.py`](tools/make_og_rows_b4q.py) — the parameterized builder (built K1/K1b):
  ```
  python -I make_og_rows_b4q.py --source z50-eg-stock.bin --out-dir DIR --name K1.bi \
      --w 3840 --h 2560 --fps-hi 30000/1001 --gop-hi 15 --fps-lo 25000/1000 --gop-lo 12 --size-code 3
  ```
- [`tools/make_og_rows.py`](tools/make_og_rows.py) — the original builder: it **hardcodes N=12 in rows 20/21** — it built the
  hanging `og-rows-c`; kept as documentation of the mistake, do not use.
- Requires the stock EG module C2.60 (`z50-eg-stock.bin`, SHA-256 `57e834fa…`) — **not published**;
  extract it from your own firmware (see z50-firmware-re).
- Verification by execution: `test_selector_unicorn.py` (workspace-only script, not included) — the
  selector row map, 5632 inputs, 0 mismatches; the boot test — QEMU from the
  **z50-qemu-emulator** repository.

## 5. Rights

K1/K1b are the stock Nikon module with 28 changed bytes; © Nikon Corporation remains with Nikon. The
files are distributed as Release assets of this repository as the documented deliverable of the
research, not as a redistributable firmware.

## 6. Provenance

Workspace: the build and boot-test scratch folder `C:\tmp\z50-r2\fw\` of the research series of
2026-12-03/04 (the `result` path recorded in the `.diff.json` files) and the Unicorn selector
verification script (workspace, not included).
