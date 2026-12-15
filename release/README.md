# Release assets: the K1/K1b EG modules

[Русская версия](README.ru.md)

Up: [README.md](../README.md)

The two boot-tested Open Gate EG modules are **stock Nikon firmware modules** (a copy of
`eg1630_026000.bi`, C2.60, 31 404 090 B, with 28 changed bytes and a recomputed CRC). Per the tree
policy they are not committed to the repository — they are attached to the GitHub Release as assets.
This folder documents them and provides the script that assembles the assets from locally provided
files.

> ⚠️ **QEMU-boot-tested only.** Both modules pass the QEMU boot test (power state 4, the standard
> video-mode screen, pixel-identical to stock). **Neither was ever flashed to a camera, and neither
> ever ran on one.** Flashing is at your own risk — read [docs/safety.md](../docs/safety.md)
> (SAPP: hold the buttons BEFORE the battery) and [docs/mode-table-patch.md](../docs/mode-table-patch.md)
> first.

## Assets

| Asset | Size, B | SHA-256 | QEMU boot | Contents |
|---|---|---|---|---|
| `K1-hi-2997p-N15_lo-25p-N12.QEMU-BOOT-OK.bi` | 31 404 090 | `e480cc2b30ea282320fe7dc35263deca335a88a657941ccd67bdf28b199d5c9f` | **boots** | rows 20/21 = 3840×2560 29.97p (N=15), rows 22/23 = 25p (N=12); selector `0x103542EC` `02→03`; bitrates 180/150 |
| `K1b-hi-23976p-N15_lo-25p-N12.QEMU-BOOT-OK.bi` | 31 404 090 | `78f48f4cdd797abaf8c045e71a90a88a66a31a6c6be518e1e7a90a570dfa4412` | **boots** | rows 20/21 = 3840×2560 23.976p (N=15), rows 22/23 = 25p (N=12) |

Both are built from the same stock module (`source_sha256`
`57e834fac8f921c18c99abe0b1469edbaca71cb1957794bb9f138bd223d30fc1` in the `.diff.json`); the exact
byte diffs are in [patches/](../patches/README.md). The never-published `og-rows-c` module (N=12 in
rows 20/21) hangs the boot and must not be flashed.

What is proven and what is not:

- **Proven (QEMU)**: the module boots; the video-mode screen is identical to stock; the selector
  accepts size code 3 into the rows-20–23 handler; the hanging `og-rows-c` differs from K1b by
  exactly four bytes (the N field `0C→0F` and CRC).
- **Not proven**: anything on a physical camera — record start, image quality, encoder behaviour,
  thermals, battery. The live-edit evidence (rows 20–23 reachable, encoder accepts ≥2688 rows) was
  obtained with RAM edits and never by flashing these modules.

## Install (short version)

1. Read [docs/safety.md](../docs/safety.md) and [docs/mode-table-patch.md](../docs/mode-table-patch.md).
2. Check which EG module the camera carries: K1/K1b are built on stock C2.60. On an S131…S144 build
   do **not** replace its module wholesale — port the same edits into that build's module.
3. Flash the module by the SAPP rules (buttons BEFORE the battery).
4. First-boot expectation: the standard video-mode screen, as stock. Post-install checklist:
   [docs/mode-table-patch.md](../docs/mode-table-patch.md), §6.

## Building the asset set

[`release/make_release.py`](make_release.py) (standard library only) copies the module files **from the paths you give
it** into an output folder and writes `SHA256SUMS.txt` and `INSTALL.txt`; it refuses a file whose
SHA-256 does not match the documented asset:

```
python -B release/make_release.py --out release/out <path-to-K1.bi> <path-to-K1b.bi>
```

The module files themselves never enter the git tree (see `.gitignore`).

## Rights

The modules are the stock Nikon firmware module with 28 changed bytes; © Nikon Corporation remains
with Nikon. They are distributed as Release assets of this research, not as a redistributable
firmware.
