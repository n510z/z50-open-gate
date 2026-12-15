# The ARM926 bench: executing the Bluetooth/REALOS block and the stack journal

[Русская версия](arm926-bt-lab.ru.md)

Date: 2026-11-13. Script: `evidence/scripts/arm926_bt_log_lab.py` (Unicorn 2.1.4, the ARM926 CPU model).
Image: `emulator/firmware/extracted/z50-eg-stock.bin` (C2.60). The ARM926 block — image `0x119ec030..0x11c32ef0`,
executed at `0xC1000000`. The main QEMU emulator (`emulator/qemu/*`) does **not** execute the ARM926 — the models
have neither an ARM926 nor an IPCU; this bench is the first to run the block's code.

## 1. What the bench can do

- Loads the block at `0xC1000000`, a DRAM window `0xC0000000..0xC2000000` (an assumption), a copy of the
  vectors at 0.
- **The stack journal**: intercepting `0xc11047ec(tag, format, …)` — in the release firmware this is `bx lr`,
  566 calls. The bench formats `%d %u %x %s %c %p` and prints `tag: message (lr …)`.
- MMU off: the MMU-enable instruction `0xc1000124` is replaced with a `nop` (an assumption: identity mapping;
  the ARM926 page table is not modeled).
- Exceptions manually (Unicorn does not enter the vector itself): SVC → SVC mode, `LR` = the address after
  `svc`, a jump to `0xC1000008`; this is how REALOS kernel calls (`svc #0..#6`) work.
- Any unmapped memory is auto-created as a zero page; all MMIO accesses are counted, ARM926 GIC writes are
  recorded with values.
- A `--call FUNCTION:r0,r1,r2,r3` + `--poke ADDRESS=WORD` mode — call a single stack function.

Run (paths as arguments, code from the scripts folder):
```
python -I evidence/scripts/arm926_bt_log_lab.py <z50-eg-stock.bin> --max 15000000 --out report.json
python -I evidence/scripts/arm926_bt_log_lab.py <z50-eg-stock.bin> --poke 0xC1F00000=0xC1F10001 0xC1F00004=0x02A00011 0xC1F00008=0x00000030 --call 0xc1076be3:0xC1F00000
```

## 2. Results

### 2.1 The journal works; `L2CAP_RegisterPsm` confirmed by execution
A call to `0xc1076be2` with the structure `{callback, psm, localMtu=672, minRemoteMtu=48}`:
```
L2CAP: PSM Registered 0011.   (lr 0xc1076c69)
L2CAP: PSM Registered 0013.
L2CAP: PSM Registered 0001.
```
68 instructions, a normal return. This is the first Z50 Bluetooth-stack message obtained by execution and a
direct confirmation that registering **PSM 0x11 and 0x13 (HID)** is accepted by the function.

### 2.2 Running from the reset vector
- Reset `0xC1000060`: mode stacks, caches off, `TTBR`/`DACR`, MMU and caches on, into init. Then the REALOS
  kernel.
- In 15–30M instructions the kernel finishes init, creates tasks and falls into the **idle task** `0xc10ce5b4`
  (a `svc #5` loop — waiting). All tasks, including Bluetooth, wait for events. No journal messages: the
  Bluetooth stack does not start by itself; its start awaits a tick, interrupts or a command from the main
  processor.
- Kernel calls (the `svc` numbers): `#0`, `#1`, `#4` (interrupt disable from user mode), `#5` (idle); the
  handler `0xc11035f0` takes the number from the instruction and walks a table.

### 2.3 The ARM926 interrupt controller — [STATIC]+[execution]
The ARM926 GIC: distributor `0x04301000` (`ctlr=1`), CPU interface `0x04300000` (`ctlr=1`, `pmr=0xF8`,
`bpr=2`). All lines get "CPU0" as the target (`0x04301820..`). The code enables (ISENABLER) lines whose
numbers match the SoC IRQ-name table ([`evidence/irq-name-table-z50-z6-z30.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/irq-name-table-z50-z6-z30.txt)) as **ID = SPI + 32**:

| ID | SPI | Block | Why the ARM926 |
|---|---|---|---|
| 42, 43 | 10, 11 | `A926_DUAL_INPUT_TIMER_0/1` | the REALOS kernel tick |
| 57–61 | 25–29 | `IPCU_8..IPCU_12` | exchanges with the main processor (A7) |
| 64 | 32 | `IPCU_15` | exchange with the A7 |
| **190, 191** | **158, 159** | **`UART_2_RX/TX`** | **HCI to the BCM43455 chip** (apparently) |
| 215 | 183 | `I2C_1` | |
| 237 | 205 | `CD` | the SD-card detector |

Other blocks touched by the start: `0x2002e108/0x2002e308`, `0x2004e108/0x2004e308` (3 writes each),
`0x04250100..0x0425015c` (eight registers `+0x140..+0x15c`, a read at `+0x900`), `0x04310000/8`. Purpose not
established; the UART_2 address is not yet visible (the UART is configured later, at BT start).

## 3. What is needed for the BT stack to start by itself (next steps)

1. **The tick**: find the `A926_DUAL_INPUT_TIMER` registers (likely `0x04250000` or nearby) and feed IRQ 42
   via the GIC model (IAR at `0x0430000C`, EOI at `0x04300010`) — then tasks with timeouts wake up.
2. **IPCU**: find which command the A7 sends to start Bluetooth (the EG side: `Arm926IpcuService.c`,
   `LifeSharePairingManager.c`, the `LSBLE*` tasks) and feed it into the IPCU mailbox with IRQ 57–64.
3. **UART_2 / HCI**: a UART model answering HCI (Reset, Read BD_ADDR, patch loading
   `0xFC2E/0xFC4C/0xFC4E` → Command Complete), then Inquiry → Inquiry Result with the gamepad address.
   After that the journal will show the search, pairing and L2CAP messages — the bridge and the on-camera
   app are built from them.

## 4. The goal: device search and gamepad selection on the camera screen

How it will look (an NKA app, like "Snake" and NES):
```
[Bluetooth: search...]
  8BitDo Pro 2        E4:17:D8:xx:xx:xx   ◀ OK — connect
  Phone …             …
MENU — exit
```
What is needed (in order):
1. **A7 → ARM926 commands**: "start search" (the ARM926 has `CAM_Inquiry(mode, duration)` —
   `0xc101bf58`, `CAM_CancelInquiry`, `CAM_GetRemoteName`), "search results" (address, name, device class),
   "pair", "connect". Find whether they are reachable via IPCU from the main processor or only in the ARM926
   test menu. If only in the test menu — the ARM926 block needs an edit (a custom IPCU command).
2. **Screen**: a list from `z50_text.h` (exists), arrow selection, OK.
3. **An HID host** on the ARM926 (PSM 0x11/0x13 — the registration is already bench-verified) + pushing
   buttons into shared memory → NES.
4. Verification: the ARM926 bench (journal) → QEMU with an IPCU model → the camera.

Item 1 is the next concrete step: dissect the EG side of how `A926_COM`/IPCU are called and which Bluetooth
command codes exist there.

## 5. Searching GitHub for "ARM926"
Searching repos for "ARM926" yields generic projects (Linux for old SoCs, QEMU `versatilepb` boards,
teaching OSes); no Milbeaut/Nikon code among them. A useful fact known anyway: QEMU can `-cpu arm926`
(the `versatilepb` machine) — if the Unicorn bench gets slow, the block can move to QEMU with the same
GIC/IPCU/UART models.

## 6. Bluetooth commands: the main processor (EG) → ARM926 — found

### 6.1 The command path
```
an EG app/service
  → API layer   0x102fa344..0x102fa7xx   (registers a callback by CAM code, calls a wrapper)
  → wrapper     0x1030bf3a..0x1030cc14   (115 of them, command number 0..0x72 in r0)
  → 0x1030cc1c (cmd, a0, a1, a2, a3)    → 0x1030b402(channel=2, cmd, args[4], wait=1)
  → IPCU → ARM926: the channel-2 receiver (registration 0xc1018dde → 0xc101886e(2, …))
  → dispatcher 0xc1018db8(cmd, args) → table 0xc123fdb4[115]
  → a stack API function → a message to the stack task: msg[0xC]=group, msg[0xD]=code, args from msg+0x14
```
Evidence: [`evidence/z50-eg-arm926-ch2-callers.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-eg-arm926-ch2-callers.txt) (115 calls with consecutive numbers),
[`evidence/arm926-ipcu-command-map.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/arm926-ipcu-command-map.txt) (each of the 115 handlers executed in Unicorn, the stack message
captured; the script `../external-notes/evidence-scripts/arm926_cmd_map.py`), [`evidence/z50-eg-bt-wrapper-callers.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-eg-bt-wrapper-callers.txt).

Number-to-name binding (group 1, classic Bluetooth): **CAM code = 0x1000 + message code − 2**.
Anchors: the ARM926 test function `CAM_Inquiry(%d, %d)` calls the API of handler #14 (message code 0x10);
the EG API layer registers a callback for code `0x100e` = `CAM_INQUIRY_ACCEPT` before command 14, `0x100f`
before 15, `0x1010` before 16.

### 6.2 The commands needed for "search → pick → pair"
| cmd | Name (CAM) | Command args | The EG API-layer function | Called by the firmware? |
|---|---|---|---|---|
| 0 | INIT | a string (name, ≤0xF8) | `0x102fa344` | yes (`0x102ec790`) |
| 6 | SETACCESSMODE | 1 word | near `0x102fa400` | not verified |
| 10 | SETPIN | 2 words (per the captured message) | near `0x102fa47c` | not verified |
| 11 | SSPCONFIRM | 2 words (address, yes/no — by meaning) | `0x102fa4a4` | yes (`0x102e5666`) |
| 12 | SSPPASSKEY | address, a 6-digit string | near `0x102fa4c0` | not verified |
| **14** | **INQUIRY** | **byte, byte** (in the ARM926 test: "mode, duration"; defaults 0x30 and 0xFF/1 — exact meaning unverified) | **`0x102fa50a(a, b, callback)`** | **no — no callers in the firmware** |
| 15 | CANCELINQUIRY | — | `0x102fa52c(callback)` | no |
| 16 | GETREMOTENAME | 1 word (a pointer to an address) | `0x102fa544(addr, callback)` | no |
| 17 | CANCELGETREMOTENAME | — | right after | no |
| 19 | QUERYSDP | 1 word | near `0x102fa59c` | not verified |

Conclusion: **device search from the main processor is possible with stock code** — the functions exist both
in the EG and in the ARM926; Nikon just does not use them (the camera only works as a BLE peripheral and
SPP). No ARM926 edit is needed for search: an NKA app can call `0x102fa50b` (Thumb) directly.

The other message groups (command numbers 33–114): groups 7, 10, 13, 15, 25, 28 — SPP/FTP/LE/GATT; which
group is which is unbound (no execution anchor). Commands 83–90 and 22 bypass the stack task (`0xc104…`),
97 is special (`0xc1018132`).

### 6.3 What is not yet established
- **The return path**: how the events `CAM_INQUIRY_DEVICE (0x4006)`, `INQUIRY_COMPLETE (0x4007)`,
  `GETNAME_COMPLETE (0x4008)` arrive and in what format (address, device class, name). Callback registration
  — `0x102fb05e(callback, code)`, removal — `0x102fb056`; the table and caller still need dissection.
  EG handler candidates with the constant 0x4006: `0x10132a9c, 0x10132cb8, 0x10136532, 0x1015ee08, 0x10349ea6`.
- The exact meaning of the two INQUIRY bytes (per Blue SDK probably the duration in 1.28 s units and the
  max responses — an assumption).
- The stack has no HID: after pairing, the gamepad's L2CAP 0x11/0x13 channels must be opened by our own code
  on the ARM926 (the PSM registration is bench-verified, §2.1). That is a separate, harder part.

### 6.4 What this means for the emulator
The QEMU emulator does not model the IPCU or the ARM926 yet, so Bluetooth is "dead" in it. Now the boundary
is known along which it can be modeled without executing the ARM926:
1. Intercept one EG function `0x1030b402(channel, cmd, args, wait)` (or model the IPCU registers under it).
2. For channel 2: the 115-command table (the map file) → answer "accepted" (in the ARM926 a successful API
   return = 2, "not initialized" = 1, "bad argument" = 0x12).
3. Virtual events back into the EG (after dissecting 6.3): on INQUIRY — one or two devices
   ("8BitDo Pro 2", an address), then INQUIRY_COMPLETE; on GETREMOTENAME — the name.
4. Virtual gamepad buttons — from the PC keyboard into the same shared memory the NES will read.
A more accurate but longer alternative: a second ARM926 processor in QEMU (`-cpu arm926`) with GIC `0x04300000`,
timer, IPCU and UART_2 (HCI) models — the Unicorn bench already shows which registers are needed (§2.3).

### 6.5 A camera probe over USB (safe, read-only + one call)
1. Read `0xC1241104` (the "stack initialized" flag — checked by every ARM926 API function) and
   `0xC13BB790..+0x1C` (the PSM table) with Bluetooth on and off in the menu.
2. From an NKA app: call `0x102fa50b(0x30, 1, callback)` with Bluetooth on, print the return code and
   everything arriving in the callback. A return of 2 = the command was accepted by the stack.
3. Put the 8BitDo Pro 2 into pairing mode (Start+B — the Android/D-input mode, classic Bluetooth) and watch
   for an event with an address.
Risk: calling a stock function with wrong arguments may hang the ARM926 exchange until a camera reboot;
nothing is written to memory.

## 7. The return path: ARM926 Bluetooth events → the main processor — dissected

### 7.1 The chain
```
the stack (ARM926) → the event stub 0xc10962dc.. (table 0xc124128c..) → 0xc1096c1e(code, p1, p2)
  → IPCU channel 2, type 0, body: u16 code @0, word p1 @4, word p2 @8
  → EG: the channel-2 receiver 0x1030bef4(type, body)   (type 1 = a command result, type 0 = an event)
  → the event dispatcher      0x102fa2dc(code, p1, p2)  (installed via 0x1030bf30 from 0x102fa33a)
       codes 0x1xxx/0x2xxx/0x7xxx/0x8xxx ("ACCEPT") → the one-shot callback given at command send
            (cell 0xc180e824: u16 code, +4 callback; mutex 0xc1d89264)
       the rest (0x4xxx, 0x5xxx, 0x6xxx, 0x9xxx, 0xAxxx) → table 0xc1d89270[number], number = 0x102fa24c(code)
  → handler(code, p1, p2)
```
Registering a persistent event handler: **`0x102fa2ca(code, handler)`** (Thumb: `0x102fa2cb`).
What the firmware already listens to — [`evidence/z50-eg-bt-event-handlers.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/z50-eg-bt-event-handlers.txt): 0x4000, 0x4002, 0x4005,
0x400a, 0x400b, 0x400c, SPP 0x4100–0x4104, LE/GATT 0x5001…0x510c. **The search events 0x4006, 0x4007, 0x4008
are not listened to by anyone — the cells are free**, our handler will not displace anything stock.

### 7.2 The event formats (per the ARM926 test handler `0xc101a5b6…`, the strings "Index=… COD=… RSSI=…")
| Code | Event | p1 | p2 |
|---|---|---|---|
| 0x4006 | INQUIRY_DEVICE | **a pointer to a device record, 0x110 bytes** | — |
| 0x4007 | INQUIRY_COMPLETE | status (0 = success) | — |
| 0x4008 | GETNAME_COMPLETE | status (low 16 bits) | on success — a pointer to the name string |
| 0x4002 | CONFIRM_REQ | device | the number to compare (Numeric) |
| 0x4005 | PAIRING_COMPLETE | device | low 16 bits — status (0 = "Pairing OK"), high — the error code |
| 0x4000 | ACCESS_COMPLETE | status | mode 0..3 (NOT_ACCESSIBLE / DISCOVERABLE / CONNECTABLE / GENERAL) |

The device record (0x110 bytes); the test copies it whole via `memcpy(table + index*0x110, p1, 0x110)`:
| Offset | Field |
|---|---|
| +0x00 | flags: bit 0 — a name is present, bit 1 — a Service field is present |
| +0x01…+0x06 | the device address, 6 bytes (printed as `[1]:[2]:[3]:[4]:[5]:[6]`) |
| +0x08 | COD — the device class (u32; 0x002508 expected for a gamepad) |
| +0x0C | RSSI (s32) |
| +0x10 | name, a NUL-terminated string (up to +0x100) |
| +0x10C | Service (u32) |

Unverified: whether p1 (ARM926 memory, `0xC1…`) is readable directly from the main processor. DRAM is
shared and the stock GATT handlers also receive pointers — likely yes; the record must be copied immediately
inside the handler.

### 7.3 A minimal NKA-app probe (pseudocode)
```c
typedef int  (*bt_inq_t)(int a, int b, void (*accept)(int code, int p1, int p2));
typedef void (*bt_reg_t)(int code, void (*h)(int code, int p1, int p2));
#define BT_REG      ((bt_reg_t)0x102fa2cb)
#define BT_INQUIRY  ((bt_inq_t)0x102fa50b)
static void on_dev (int c, int p1, int p2){ memcpy(&list[n++ % 8], (void*)p1, 0x110); }   // 0x4006
static void on_done(int c, int p1, int p2){ done = 1; status = p1; }                       // 0x4007
...
BT_REG(0x4006, on_dev); BT_REG(0x4007, on_done);
ret = BT_INQUIRY(8, 255, on_accept);   // pairs from Nikon's tests: (0,255), (8,0), (49,255), (8,256 — error)
// screen: ret, then the rows  list[i].name / address / COD / RSSI
```
Command return: 2 — accepted, 1 — the stack is not started, 0x12 — a bad argument. The handler runs in the
IPCU receive task: only copy data in it; draw in your own task. Bluetooth must be enabled in the camera menu
(otherwise INIT has not run).
Next by the same scheme: `GETREMOTENAME 0x102fa545(record/address, cb)` → 0x4008; pairing — the firmware
already listens to 0x4002/0x4005 (handler `0x102e6a8b`), confirmation — `SSPCONFIRM 0x102fa4a5`.

### 7.4 For the emulator (the substitution points)
Two EG interceptions suffice; the ARM926 need not execute:
1. `0x1030b402(channel=2, cmd, args, wait)` → return 2 and, for waiting commands, call
   `0x102fa2dc(0x1000+cmd', 0, 0)`.
2. On command 14 (INQUIRY) — place a 0x110-byte record into memory (flags=1, address, COD=0x002508,
   RSSI=-50, name "8BitDo Pro 2") and call `0x102fa2dc(0x4006, ptr, 0)`, then `0x102fa2dc(0x4007, 0, 0)`.
The cmd → ACCEPT-code mapping for the classic commands: [`evidence/arm926-ipcu-command-map.txt`](https://github.com/n510z/z50-firmware-re/blob/main/evidence/arm926-ipcu-command-map.txt).

## 8. Enabling Bluetooth programmatically (a service on the main processor)
No menu item needed: a Bluetooth service starts the stack on request.
```
0x102e77b0(req, callback)   a "start" request: sends operation 8 to the service task (queue 0xc2963eec), callback = 0 → wait for the result
      req: +0 classic (1/0), +4 LE (1/0), +8 byte, +0xC pointer (2 bytes), +0x10, +0x14
0x102e77f8(req{classic, LE}, callback)   a "stop" request (operation 10)
the operation-8 handler: 0x102e7ce0 → 0x102ec332(flags, …) → the low-level service task 0x102ec198 → 0x102ec522:
      chip power 0x102ec05c(1), a 50 ms pause, 0x102ec10c(1,1)
      bit 0: 0x102ec70a → CAM_Init(COD = 0x080620, name, callback 0x102ec089) → command 4 (name) → 0x102fa95e
      bit 1: 0x102ec6a0 (LE)
```
How the firmware itself does it: `0x102e9628` — `{0, 1}` (LE only: SnapBridge pairing), `0x102e97ea` —
`{1, 0}` (classic only, before SPP), stop `0x102e96d2` / `0x102e9872`. The BTSCAN v2 probe repeats the
`{1, 0}` variant. Not camera-verified; in the bench the start/stop request is replaced by a model.

## 9. Classic-stack readiness: why search answers 0x16 (2026-11-13)
The camera experiment (BTSCAN v3, `evidence/camera/btscan-v3-2026-11-13.txt`): twelve consecutive search
commands accepted, each answered `0x100e` with status `0x16`.

### 9.1 The ARM926
| Address | What |
|---|---|
| `0xc1240f18` | the classic-stack context (the literal `0xc104c598` and seven more) |
| `+0xc` | transport: the result of `0xc103c2c4` (>0 — open); zeroed on failure and deinit (`0xc104c080`) |
| `+0x10` | 1 — the stack is ready; written in `0xc104bd56` (CAM_Init success) and `0xc104c084` (reset) |
| `+0x14` | flags; bit 22 — "radio init in progress", bit 1 — "search in progress" |
| `0xc104bc62` | CAM_Init: argument checks → `0xc103c2c4` → module init `0xc104a2ba` → `0xc104a772` → bit 22 → transport start `0xc104060c` → wait up to 10,000 ms for bit 22 to clear → `+0x10 = 1` |
CAM_Init codes: 0 — success (or already ready), `0xc` — transport or module did not open, `0x10` — the radio
did not answer within 10 s, `0x12` — arguments. The check `+0xc > 0 && +0x10 == 1` is made by all stack
functions (`0xc104c48a` search, `0xc104c4e0` cancel and dozens more) and returns `0x16` otherwise.

### 9.2 The main processor
| Address | What |
|---|---|
| `0x102ec522` | the "start" handler of the Bluetooth task: request flags in `[msg+0xd]` (bit 0 classic, bit 1 LE) |
| `0x102ec70a` | classic start: outputs `[0xc18171ec+0x10]=1`; power `0x102ec05c(1)`; UART `0x102ec10c(1,1)`; `0x102ec786` |
| `0x102ec786` | CAM_Init `0x102fa344` → `0x102fa3c0` → `0x102fa95e`; after each it waits for an answer and checks `[0xc1f96b90]` |
| `0x102ec088` | the step callback: `0xc1f96b8c` = code (u16), `+4` = p1, `+8` = p2 |
| `0x102ec6a0` | LE start: outputs `0x102ec68e(1)` (0xa0), a 60 ms pause, `0x102fad78` (an answer `0x7000`), up to three tries |
| `0x102ec10c` → `0x102fa1dc` | channel 3, command 0: open the UART, speed `0x2dc6c0` = 3,000,000 |
| `0xc18171ec` | a state byte: bit 0 classic, bit 1 LE; `+0x24` (`0xc1817210`) — power |
| `0x102e7cc2` → `0x102e7d82` | the start result → the request callback `(0x040b0002, &ok)`; the callback cell `0xc2963f24` |
`0x102e77b0(req, 0)` returns 1 regardless of the result (the internal callback `0x102e76cf` checks the
pointer, not the value).

### 9.3 The v4 experiment and module preparation (2026-11-13)
The journal `evidence/camera/btscan-v4-2026-11-13.txt`: the classic start returns 0 within 808 ms, bit 0 in
`0xc18171ec` is not set, `0xc1f96b8c` is empty — three `0x102ec10c` failures (channel 3, command 0);
CAM_Init never ran. The LE start: an answer `0x7000`, p1 = 1.

| Address | What |
|---|---|
| `0x11e0803c` | the BluetoothService operation table: 0 → `0x102e7994`, 1 → `0x102e7a0c`, 8 → `0x102e7ce0` (start), 9 → `0x102e7d82`, 10 → `0x102e7de6` (stop) |
| `0x102e762c(&mode, cb)` | send operation 0; the callback in `0xc2963f18`, invoked as `(0x040b0001, &ok)` |
| `0x102e7994` | mode 0 → the op-0 task; mode 1 → flags `0x102ea3d2(1)`, `0x102e6e2e(1)`, `0x102e4b58(1)` and op. 1; mode 2 → the same flags in 0 and op. 4; mode 3 → nothing |
| `0x102e879e(&mode, cb)` | the top-level wrapper (mutex `0xc2963fa0`); 14 calls in the firmware, modes 0 and 1 |
| task `0x102ec198` | op. 0 `0x102ec5dc`, 1 `0x102ec58c` (stop everything), 2 `0x102ec522` (start), 3 `0x102ec098` (stop) |
| `0x102ec158` | to the listener: code 4, wait up to 1 s for bits 7/8 of the event `0xc1f96b74` |
| `0x102ec5dc` | if `0x102ec158` returned 0: to the listener code 1, wait for bit 3; then a timestamp into `0xc1817214` |
| `0x102ec460(fn, arg)` | listener registration (`0xc1817224`); the listener answer `0x102ec46a(code)` ← `0x102465c4` |
| `0x102ec54c` | the start waits 300 ms from the `0xc1817218` timestamp |

### 9.4 Not established
What the listener does with codes 4 and 1, and whether operation 0 alone suffices to open the UART. Probe
v5 runs operation 0 before the start; no camera result yet.

## 10. Connecting and pairing from the main processor (2026-11-13)
The v5 experiment on camera (`evidence/camera/btscan-v5-2026-11-13.txt`): after service operation 0
(preparation) the classic start succeeds (`0x1000` p1 = 0, the ARM926 context `+0xc = 0x4006`, `+0x10 = 1`),
the search found the 8BitDo Pro 2 `00:00:00:00:00:00` six times, class `0x002508`, RSSI −77.

Pairing in the firmware (the camera is a slave; a phone connects by itself): `SETCONNMASTERROLE(0)`
`0x102e645a`, `SETSECURITY(1,1)` `0x102e6466`, `SETACCESSMODE(0)` `0x102e6476` etc.; the event handler
`0x102e6a8b` (0x4000/0x4002/0x4005/0x400a/0x400b/0x400c), confirmation `SSPCONFIRM([+0x1a4], [+0xc8])`
`0x102e5666`, `EXTRACTADDR(device, buffer)` `0x102e5682`, `QUERYSDP(address)` `0x102e56aa` 1 s after pairing.

ARM926: `QUERYSDP` — the message-0x15 handler `0xc108e1c6` → `0xc104c5ba(pointer to address)`: the address
is unpacked, `0xc104905a` → an SDP request, bit 4 in `+0x14`. `SETSECURITY` — 0xa `0xc108df72` →
`0xc104c292(mode 0..3, flag)`. `SETACCESSMODE` — 0x8 → `0xc104c1dc(mode 0..3)`. `SSPCONFIRM` — 0xd →
`0xc104c3a0(device, yes/no)` → `0xc1049556`.

There is no "create bond/pair" command: pairing starts by itself when a connection needs authentication.
Probe v6 opens a connection with an SDP request and raises the security mode if needed. No camera result yet.
