# The 8BitDo Pro 2 gamepad for the NES emulator on the Z50: what exists and the plan

[Русская версия](gamepad-8bitdo-pro2.ru.md)

Date: 2026-11-13. Image: `emulator/firmware/extracted/z50-eg-stock.bin` (C2.60, loaded at `0x10020000`).
Markers: **[STATIC]** verified against the image bytes, **[DOC]** taken from an external source (named),
**[HYP]** from memory or an assumption, not verified. Scripts: `evidence/scripts/`.

The earlier conclusion ([`emulator/docs/research/AUDIO-STACK-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/research/AUDIO-STACK-RU.md) §8) was "no HID, hard to do".
The refinement below: the right stack and radio ARE in the camera; only the HID profile itself is missing.

## 1. What the camera has (new)

| What | Fact | Class |
|---|---|---|
| Radio | Broadcom/Cypress **BCM43455** (Wi-Fi + BT in one Murata 1MW module, BT 4.2). Strings `BCM43455-0`, `Broadcom`, the BT patch `BCM4345C0_003.001.025.0187.0364`, `DBCM4345C0 UART 37.4 MHz wlbga_ref_iLNA_iTR_eLG_bt42_Murata_1MW 0187` (image `0x11af8fc4`, `0x11af9046`) | [STATIC] |
| Host ↔ BT link | HCI over UART (`BTE_TYPE_BASE_HCITRANSPORT`, "UART 37.4 MHz" in the patch name). At start the chip loads a `.hcd` patch from the firmware itself (a reference to the patch name from ARM926 code: the literal `0xc10d8d1c`) | [STATIC] |
| Classic BT (BR/EDR) | present: `CAM_Inquiry(%d, %d)` — device search, `CAM_GetRemoteName`, the accessibility modes `BAM_GENERAL_ACCESSIBLE / CONNECTABLE_ONLY / DISCOVERABLE_ONLY`, `Invalid SSP Event` (Secure Simple Pairing), SPP over RFCOMM with test modes (`SPP test loopback mode`, a speed test `[SPP:%04X] %d MBytes…`) | [STATIC] |
| BLE | present: `CAM_LE_SCAN_REPORT`, `CAM_LE_ADVERT_*`, a GATT client and server (`CAM_GATTC_DISCOVER_SERVICE`, `CAM_GATTC_NOTIFY_UPDATE`…), SMP (`Indicating event to SMP pairing handler`), `MELE_StartEncryption` | [STATIC] |
| L2CAP | PSM channel registration exists (`PSM Registered %04x.`, `AllocChannel() localCid %04x, PSM %04x`, `L2Cap_FreeChannel`, `ODR_CONN_PSM_UNSUPP`) | [STATIC] |
| HID | **no HID profile** (no HIDP/HIDH strings, no PSM 0x11/0x13 as strings); the 30 "HID" hits in the image are `IDAT`/`HIDE` from PNG and the menus | [STATIC] |
| Where the stack runs | in the **ARM926** block (REALOS), the image block `0x119ec030..0x11c32ef0`, copied to `0xC1000000` at start. Verified: the literals `0xc1079508` → the string `AllocChannel()` and `0xc10d8d1c` → the patch name | [STATIC] |
| Link to the main processor | IPCU, the interrupt names `A926_COM_RX/TX` (`0x10552396`, `0x105523b6` — in the EG IRQ table); on the EG side: `LifeSharePairingManager.c`, the tasks/events `LSBLE*`, `WDCBLE`, `BLEInfo` (LifeShare is the internal name of SnapBridge) | [STATIC] |

### Which stack it is: the iAnywhere Blue SDK
The names `BAM_*`, `ME*`/`MELE_*`, `L2Cap_*`, `L2EVENT_*`, `ODR_CONN_PSM_UNSUPP` match the
**iAnywhere (Extended Systems) Blue SDK** **[DOC]**. Its 2.1.1 headers were found on GitHub (inside a
MediaTek watch firmware): the repo `adasngle/testmywatch`, folder `btstacka/inc`, clone
`sources/adasngle_testmywatch/`. In them:
- `me_adp.h`: `BtAccessibleMode`, `BAM_GENERAL_ACCESSIBLE = 0x03` and the rest of the modes;
- `l2cap_adp.h`: the event codes `L2EVENT_CONNECT_IND 1 … L2EVENT_CONFIG_CNF 12`, the failure reasons
  (`L2DISC_CONN_PSM_UNSUPP 0x0042` — the Z50 string is `ODR_CONN_PSM_UNSUPP`), the PSM-structure layout for
  `L2CAP_RegisterPsm`, **`BT_PSM_HID_CTRL 0x0011`, `BT_PSM_HID_INTR 0x0013`**;
- `sdp_adp.h`: the HID attribute identifiers.

The Z50 runs a newer version of the same SDK (it has LE: `MELE_*`, `LEL2Cap_FreeChannel`, GATT), so the
structure layouts may differ — verify against code. The headers are marked "Confidential, Do Not Disclose":
use them as a reference for constants and names; do not copy code from them into your files or distribute it.

A web search for the exact Z50 names (`MELE_UpdateLink`, `CMEVENTEX_LE_REPORT`, `BTE_TYPE_BASE_L2CAP`)
gave nothing — these are Nikon wrappers (`CAM_*`) and probably an adaptation (`BTE_*`).

## 2. The 8BitDo Pro 2: what it needs
From the 8BitDo site (`8bitdo.com/pro2`, 2026-11-13) **[DOC]**: Switch, X-input, D-input modes;
Bluetooth 4.0 and USB-C; Raspberry Pi is in the compatibility list. The
`support.8bitdo.com/ultimate/pro2.html` page — the Ultimate Software program (button/stick remap, macros,
profiles) for Windows/macOS/Android/iOS; no host drivers there and none needed: the gamepad is a standard
HID device. Useful: buttons can be remapped in the gamepad itself (a profile), which simplifies the on-camera
parsing. By memory **[HYP]**, to verify on the device: the Pro 2 mode switch S (Switch), D (Android/D-input),
X (X-input), A (Apple). In all modes it is **classic Bluetooth HID** (BR/EDR), not BLE. So the camera's
GATT client (BLE) does not fit; an HID host over L2CAP is needed.

The simplest mode is **D (Android)**: a plain HID gamepad without special handshakes. Mode S requires the
Pro Controller protocol (subcommands), mode X has Xbox quirks. Take D.

What an HID host does (the minimum, the Bluetooth HID specification **[DOC]**):
1. Pairing: the gamepad in pairing mode is visible in inquiry → the camera connects, SSP (Just Works) runs
   → the link key is stored.
2. Two L2CAP channels: control PSM `0x11`, interrupt PSM `0x13`. On the first connection the host opens
   them; on reboots the gamepad usually reconnects to the host itself — so both PSMs must be
   **registered as server-side** and the camera kept in `CONNECTABLE`.
3. Reports arrive on the interrupt channel: the first byte `0xA1` (DATA | Input), then the report number and
   data. The format is described by the HID descriptor (SDP attribute `0x0206`). For one gamepad the
   descriptor need not be parsed on camera — capture it once on a PC and hard-code the parsing of the needed
   bytes.

## 3. The work plan (step by step, from safe to risky)

### Step 0. Capture a gamepad "reference" without the camera
On Linux (a Raspberry Pi will do) or a PC with BlueZ: connect the Pro 2 in mode D, record `btmon` (the whole
HCI traffic: inquiry, SSP, opening PSM 0x11/0x13, SDP, all reports) and the `hidraw` descriptor. Put the
result into `mv10/evidence/8bitdo-pro2-d-mode/`. This gives: the exact report bytes (which bit is which
button), the report rate, the reconnect behavior. The same log later serves as the HCI-model scenario in the
emulator (step 2).

### Step 1. The stack map in the ARM926 (statics, no camera)
- Find `L2CAP_RegisterPsm`, `L2CAP_ConnectReq/Rsp`, the L2CAP event handler, `ME_SetAccessibleMode`,
  `SDP_Query`. Hints: the function with the string `AllocChannel() localCid` (literal `0xc1079508`);
  the other debug strings (`PSM Registered`, `SDP_Query() returned`) have no direct literals — their
  addresses are likely computed from the section base or via a trace table; search the calls of the print
  function and offsets from `0xC1000000`.
- Find how SPP registers its RFCOMM channel: a ready sample of "how Nikon calls
  `L2CAP_RegisterPsm`/`RF_*`" — repeat it for PSM 0x11/0x13.
- Find the `CAM_*` command table the EG sends to the ARM926 via IPCU (`Arm926IpcuService.c` on the EG side).
  If raw L2CAP commands are among them — the HID host can be written on the EG side (in our NKA), without
  ARM926 edits. If not — an ARM926 edit is needed.
- The ARM926 tool: Unicorn in ARMv5TE mode (like the project labs, `emulator/*_lab.py`), Ghidra with base
  `0xC1000000`, ARM926 little-endian.

### Step 2. The emulator: an HCI-UART model instead of the radio
To test without the camera, the ARM926 stack needs a "radio". Options, simple to complex:
1. **A scripted HCI model**: the UART answers commands per the step-0 log scenario (Reset, Read BD_ADDR,
   patch loading, Inquiry → Inquiry Result with the gamepad address, Create Connection, SSP, L2CAP packets
   over ACL, the report stream). The model must accept the Broadcom patch load: the vendor commands `0xFC2E`
   (Download Minidriver), `0xFC4C` (Write RAM), `0xFC4E` (Launch RAM) **[И: the Linux driver
   `drivers/bluetooth/btbcm.c`]** — just answer Command Complete with status 0.
2. **A bridge to a real PC adapter**: the emulator UART ↔ H4 ↔ a USB Bluetooth adapter on the PC
   (WinUSB/libusb). Then the camera stack in the emulator will find and connect a real Pro 2. Works only if
   the adapter survives the BCM4345 `.hcd` patch — the patch must be **filtered** (do not forward Broadcom
   vendor commands to a foreign adapter).
3. Where the UART is: the BT UART controller address in the ARM926 block is not found yet (there is a
   `UartDriver.c`). First — does the emulator execute the ARM926 at all; per [`TZ-EMULATOR-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/TZ-EMULATOR-RU.md) the A7
   cores are modeled (as A15) with the EG, ARM926 execution is not stated in the spec. If not — step 2
   starts with running the ARM926 block in a separate machine (QEMU `arm926` or Unicorn) with IPCU and
   HCI-UART models.

### Step 3. The "gamepad → NES" bridge
The simplest contract: the HID host (wherever it runs) writes the latest button state into one word of
shared DRAM, the NES app reads it the same way `z50_keys()` reads `0xc25565e8`.
- The ARM926 and A7 see the same DRAM (the ARM926 block lives at `0xC1000000`, EG data from `0xC1800000`),
  but an address is needed that is free and identically mapped for both (caches: the writer does clean, the
  reader invalidate — as in `cache_clean`/`cache_inval` from `app_api_t`).
- In `nes_main.c` add a "gamepad" input source next to the camera buttons (the layout in `NES.CFG`).
- Latency: HID reports usually come every few milliseconds, the NES polls once per frame (16.7 ms) — enough.

### Step 4. The camera
Only after pairing and the report stream pass in the emulator (step 2), and after
`photo_safety_probe.py`. The risk of editing the ARM926: Bluetooth/Wi-Fi (SnapBridge) and possibly the SD
driver (it is also in the ARM926) — a mistake can break boot. Do it as a separate build with a way back to
the stock firmware.

## 3a. The ARM926 dissection results (2026-11-13, statics) — [STATIC]
Scripts: `evidence/scripts/arm926_adr_xrefs.py`, `arm926_funcs.py`, `arm926_dis.py`; references —
[`evidence/z50-arm926-bt-adr-xrefs.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-arm926-bt-adr-xrefs.txt). Addresses are in ARM926 memory (block base `0xC1000000`), Thumb code.

**How to search.** The ARM926 code was built with armcc: strings sit right behind functions and are taken by
the Thumb `ADR` instruction (PC-relative), not via a literal pool. So searching "a word = a string address"
finds almost nothing, while searching `ADR` finds all the references (20 of 24 strings).

**The stack journal is stubbed off.** All stack messages go through `0xc11047ec(tag, format, …)`, e.g.
`log("L2CAP", "PSM Registered %04x.", psm)`. **566 calls**, and the function body is a single `bx lr`.
Consequences:
- in the emulator — intercept `0xc11047ec` and print `tag: format` with the r2, r3 and stack arguments:
  the full Bluetooth-stack journal (L2CAP, SDP, SMP, CAM_*) with zero edits;
- on camera — replace `bx lr` with a jump to our function writing into a RAM ring, read the ring over USB
  (S70R). That is a separate EG build (the ARM926 block is inside the EG).

**`L2CAP_RegisterPsm` = `0xc1076be2`** (the argument — a pointer to the PSM structure):

| Offset | Field (per the Z50 code and Blue SDK) |
|---|---|
| `+0` | the event handler `callback(cid, parms)` |
| `+4` | `psm` (u16) |
| `+6` | `localMtu` (u16) |
| `+8` | `minRemoteMtu` (u16) |
| `+0xa` | a flag (u16); if `psm == 0` — selects LE slots |
| `+0x10` | a pointer; if 0 — the default `0xc107f481` is set |

- the registered-PSM table — **`0xC13BB790`** (ARM926 BSS; base `0xc13b8bf0` + `0x2b80` + `0x10`),
  4-byte slots: **5 classic** (indices 0–4) and 2 for LE (5–6);
- on a full table it returns `0xC`, on success 0; it prints `PSM Registered %04x.`;
- `psm == 0x1101` (`BT_DYNAMIC_PSM`, exactly as in the Blue SDK header) — the number is issued dynamically.

Calls (6): `0xc106133a` and `0xc10613be` register **PSM 0x001F** (ATT over BR/EDR, MTU 672, min 48, handler
`0xc10610a3`); `0xc10753c8` and `0xc1077eb0` — LE channels; two more inside the stack. SDP and RFCOMM are
likely registered via pointers (no direct calls visible). **How many of the 5 classic slots are free is
unknown**: needs a read of `0xC13BB790..+0x1C` on the live camera (USB) or in an emulator executing the
ARM926. HID needs two slots (0x11 and 0x13).

**Incoming connections.** Dissecting the L2CAP signaling commands: `0xc1079c42` → odd codes ≤ 0x11 (answers)
into `0xc1076548`, otherwise (requests: Connection Request etc.) into `0xc10761a6`. The gamepad's reconnect
to the camera goes through this path; the "PSM not registered" rejection — the string `ODR_CONN_PSM_UNSUPP`
in function `0xc103f38a`.

Other functions found (by strings):

| Function | String | Callers |
|---|---|---|
| `0xc10787dc`, `0xc1078916` | `AllocChannel() localCid %04x, PSM %04x` | 1, 2 |
| `0xc107874e` | `L2Cap_FreeChannel(...)` | 11 |
| `0xc105785a` | `SDP_Query() returned %d` | (via a pointer) |
| `0xc1057e48` | `SPP_Open`, `service available on RFCOMM channel %d` | 1 |
| `0xc101bf58` | `CAM_Inquiry(%d, %d) return=%d(%s)` (a test menu, 6 calls with different parameters) | 6 |
| `0xc105b7e4` | `Pairing Request status: %d.` (SMP) | 4 |
| `0xc1024fec` | `CAM_SPPREAD_ACCEPT` | 1 |

**Next in the ARM926.** (1) Find `L2CAP_ConnectReq` (an outgoing connection — for the first pairing): the
SDP client calls it (`SDP_Query` connects to PSM 0x0001) — start from `0xc105785a`. (2) Find the `ME_*`
functions for search and SSP — from `0xc101bf58` (`CAM_Inquiry`). (3) Learn the `L2capCallbackParms` format
in this version: `event` (u8) as the first field, `L2EVENT_DATA_IND` (5) data — a pointer and length;
verify against the ATT handler `0xc10610a3`.

## 4. What is unknown (and how to close it)

| Question | How to close |
|---|---|
| The addresses of `L2CAP_RegisterPsm` and the event handler in the ARM926 | step 1, Ghidra/Unicorn |
| Does the EG have L2CAP access via `CAM_*` commands | the IPCU command table on the EG side |
| Does the emulator execute the ARM926 | `prepare_z50.py`, the `hardware-evidence/emulator` reports |
| The HCI UART address | the `UartDriver.c` driver in the ARM926 |
| Does the firmware forbid incoming connections on foreign PSMs | the behavior at `L2EVENT_CONNECT_IND` |
| The Pro 2 modes and report formats | step 0 on a PC |
| Is there enough ARM926 memory for one more profile | the REALOS heap size, free task slots |
