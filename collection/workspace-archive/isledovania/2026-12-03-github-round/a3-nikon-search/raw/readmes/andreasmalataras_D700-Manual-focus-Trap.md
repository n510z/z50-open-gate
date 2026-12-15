# D700 Manual Focus Trap

Custom firmware patch for the **Nikon D700** (firmware A 1.04 / B 1.03), for shooting with manual focus.
It adds **trap focus**: hold the shutter release and the camera fires only once the viewfinder focus dot (●)
lights.

The idea comes from **[marcuslow/D3-Manual-focus-Epic](https://github.com/marcuslow/D3-Manual-focus-Epic)**
(Nikon D3) and its port **[D3S-Manual-focus-Trap](https://github.com/andreasmalataras/D3S-Manual-focus-Trap)**
(Nikon D3S). The D700 code could not be reused from either: the D700's sub-CPU is a **Renesas H8SX**, not the
Fujitsu FR used in the D3/D3S, so its release logic was reverse-engineered from scratch. The work was done mainly
by Claude, Anthropic's AI model (see [Authors](#authors)).

> [!WARNING]
> **Disclaimer: use at your own risk. This could brick your camera.**
>
> - This is unofficial, reverse-engineered firmware. It is not affiliated with, endorsed by or supported by Nikon.
>   Flashing modified firmware may void any remaining warranty or service support.
> - A bad flash, a power loss during an update, or a bug in the patch **can leave your camera unusable**. The
>   authors take no responsibility for any damage, data loss or bricked cameras.
> - Nikon's original firmware is provided in `stock/` (`stock/`) so you can go back to stock. **Reverting
>   only works while the camera can still start and run the firmware updater from the Setup menu.**
> - The software is provided "as is", with no warranty of any kind.
>
> Read the whole README before you flash.

## Downloads

**Latest release: [D700 trap focus A 1.14](https://github.com/andreasmalataras/D700-Manual-focus-Trap/releases/tag/A-1.14-trap-focus)**
(direct download:
[`D700_0104.bin`](https://github.com/andreasmalataras/D700-Manual-focus-Trap/releases/download/A-1.14-trap-focus/D700_0104.bin)).
It is the same file as `release/A-1.14-trap-focus/D700_0104.bin` below.

| File | Version shown on camera | Contents | Status |
|---|---|---|---|
| `release/A-1.14-trap-focus/D700_0104.bin` (`release/A-1.14-trap-focus/D700_0104.bin`) | **A 1.14** / B 1.03 | Trap focus for manual focus | ✅ Tested on a D700 |
| `stock/D700_0104.bin` (`stock/D700_0104.bin`) | A 1.04 / B 1.03 | Original Nikon firmware package | Stock, for reverting |

The D700 has two firmware chips. **A** is the sub-CPU, which handles the shutter release, AF, metering and the
top LCD. **B** is the main CPU, which handles menus, image processing and EXIF. Nikon ships both in one file,
`D700_0104.bin`. The patched package changes **only A**; the B firmware inside it is byte-identical to Nikon's 1.03.

### SHA-256

```
f0f4201c2275022af5811a5c60460ecc9107948a991dee459f25ca6877b905f1  release/A-1.14-trap-focus/D700_0104.bin
03fccd5a4d1e3e4c04803c3deca29af8f407944294544b3eca398b5bad95bdc6  stock/D700_0104.bin   (stock)
```

Check your download before you copy it to the card: `shasum -a 256 D700_0104.bin` on macOS/Linux, or
`Get-FileHash D700_0104.bin` in Windows PowerShell.

## Feature: trap focus (A 1.14)

When **both** of these are true, holding the shutter release does **not** fire until the focus dot (●) lights in
the viewfinder. Then it fires.

- The **focus-mode selector** on the front of the camera is on **M**.
- Custom setting **a2 (AF-S priority selection) = Focus**.

Set **a2 = Release** to turn it off and get normal behaviour.

To use it: put the selector on M, select single-point AF and put the focus point on the spot where the subject
will be, pre-focus there, hold the release fully down and wait. The camera fires the moment the electronic
rangefinder says it's in focus.

Everything else is stock: AF lenses with the selector on S or C behave exactly as with Nikon's firmware.

> [!NOTE]
> With the selector on M and a2 = Focus, the camera will not fire unless the dot lights. That includes dark or
> low-contrast scenes and lenses slower than f/5.6. Switch a2 to Release if you need to shoot anyway.

## How to flash

1. Fully charge an EN-EL3e battery. The updater refuses to run on a low battery.
2. Format a CF card in the camera.
3. Copy **one** `D700_0104.bin` into the **root** of the card. It must keep that exact name.
4. Go to **Setup menu → Firmware version → Update**. The screen must show **A 1.04 ▶ 1.14** (or your current
   A version ▶ 1.14) and **B 1.03 ▶ 1.03**. Confirm and follow the prompts. Don't turn the camera off or open the
   card door during the update.
5. When it finishes, switch off, switch on, and check **Firmware version**. For the trap-focus build it must say
   **A 1.14, B 1.03**.

## How to revert to stock

Flash Nikon's original `stock/D700_0104.bin` (`stock/D700_0104.bin`) the same way. It brings back
**A 1.04** (going back to a lower A version worked on the test camera). You can also download it from Nikon's
download centre ("D700 Firmware A 1.04 / B 1.03", `F-D700-V104W.exe` or the macOS `.dmg`).

## Testing done

The patch was brought up on a real D700, with a Nikkor 50mm f/1.8 AI-S and an AF-S Nikkor 50mm f/1.8, in the same
steps as the D3/D3S projects. All passed.

| Build | Purpose | Result |
|---|---|---|
| A 1.05, version only | Does the D700 accept a repacked, modified A firmware? | ✅ Shows A 1.05, camera normal |
| Stock A 1.04 | Can you go back? | ✅ Reverted to A 1.04 |
| A 1.13, probe | Does the hook see every release in M? | ✅ M + a2 = Focus never fires; a2 = Release fires; AF-S/AF-C unchanged |
| A 1.14, trap focus | The feature | ✅ Fires the moment the focus dot lights |

## Building from source

Requires Python 3 and no other packages. The only input is Nikon's `D700_0104.bin`: use
`stock/D700_0104.bin` (`stock/D700_0104.bin`), or extract it from Nikon's `F-D700-V104W.exe` (a
self-extracting archive, opens with 7-Zip) or the `.dmg`.

```sh
# trap focus, reported as A 1.14 (matches the release file)
python3 tools/patch_d700.py --stock stock/D700_0104.bin --out build --mode trap --version 1.14

# the test builds
python3 tools/patch_d700.py --stock stock/D700_0104.bin --out build-probe --mode probe --version 1.13
python3 tools/patch_d700.py --stock stock/D700_0104.bin --out build-ver --mode version --version 1.05
```

The builder refuses any input that isn't Nikon's exact stock file (SHA-256 checked). Builds are reproducible: the
trap build must match the SHA-256 above.

## How it works (short version)

`D700_0104.bin` is **not** encrypted (unlike the D3S package). It is simply the A image (0x80002 bytes) followed by
the B image (0x700000 bytes), each ending in a CRC16-XMODEM. A is Renesas H8SX code, loaded at address 0.

A's release-decision routine at `0x1D7C2` runs while the release is held. It checks the conditions one by one,
writes a reason code to `0xFFAA1D` and returns 0 (fire) or non-zero (hold). Its focus-priority block skips itself
when the focus selector is on M. The patch:

- **Hook:** replaces 4 bytes at `0x1DA68` (where the block reads the focus mode) with a jump to new code at
  `0x7F000`, an unused `0xFF` area.
- **Hold:** if the selector is on M, a2 = Focus and the AF sensor's in-focus flag (the one that lights the focus
  dot) is not set, the new code jumps to Nikon's own focus-priority hold at `0x1DC88` (reason `0x16`). The camera
  asks again on the next tick while the button is held.
- **Otherwise:** it runs the displaced instruction and continues in Nikon's code.
- **Version:** the A version is stored three times (`0x400`, `0x5000`, `0x7FFF8`); all three are changed.

## Repository layout

| Path | Contents |
|---|---|
| `release/` | Ready-to-flash patched firmware package |
| `stock/` | Nikon's original D700 firmware package (A 1.04 / B 1.03), for reverting |
| `tools/patch_d700.py` | One-step builder: stock package → patched package |

## Authors

- **Claude (Anthropic's AI model, Claude Opus 5.5), main contributor:** identified the D700 A firmware as H8SX,
  built the disassembler toolchain, found the release-decision logic and the patch point, wrote the patch and
  builder, and wrote the documentation.
- **Vasilis Lagios:** tester. Performed all the tests on his own Nikon D700.
- **The repository owner:** project lead. Coordinated the testing and published the work.

## Credits and legal

- **[marcuslow/D3-Manual-focus-Epic](https://github.com/marcuslow/D3-Manual-focus-Epic):** the original D3
  trap-focus patch and the idea of hooking the camera's own focus-priority logic.
- **[D3S-Manual-focus-Trap](https://github.com/andreasmalataras/D3S-Manual-focus-Trap):** the D3S port and the
  test method used here.
- **Simeon Pilgrim and the NikonHacker team
  ([nikon-firmware-tools](https://github.com/simeonpilgrim/nikon-firmware-tools)):** Nikon firmware formats.
- **GNU binutils:** the H8SX disassembler.
- The original firmware is © Nikon Corporation. It is included unmodified so people can revert, and it remains
  Nikon's property. The patched package contains Nikon's firmware with the changes described above.
- The scripts and documentation in this repository are released under the MIT License (`LICENSE`).
