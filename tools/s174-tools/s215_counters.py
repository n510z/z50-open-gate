"""S215. Isolated replay of WI bank refill and notification accounting. No device I/O."""

import json
import struct
from collections import Counter

from s213_avc import ATTEMPTS, COUNT, INPUT, PARTIAL, READ, WRITE
from s213_queue import RAM, ROOT, WI, Context, checked, require
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (
    UC_ARM_REG_LR,
    UC_ARM_REG_PC,
    UC_ARM_REG_R0,
    UC_ARM_REG_R1,
    UC_ARM_REG_R2,
)

R = ROOT / "emulator/reports"
D = R / "s214-evidence"
OUT = R / "s215-evidence/counters.json"
STATE = 0xC180A7C4
NEXT = 0xC1D774C5
QUEUED = 0xC1D774D0
REFILL = 0xC1D77228
NOTIFY = 0x10293552
DISPATCH = 0x102937E6
GOP = 12
TRIPLE = 3


def load_wi():
    return bytes(checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI))


def samples():
    take = D / "take25"
    records = [
        json.loads(x)
        for name in ["record", "stop"]
        for x in (take / (name + ".jsonl")).read_text().splitlines()
    ]
    require(
        "error" in records[-1] and all(isinstance(r, list) for r in records[:-1]),
        "unexpected transport end",
    )
    return [row for _, row in records[:-1]]


def target(row):
    a, b = row["avc"]
    w, r, ow, orr = row["rings"]
    require(
        0 <= w < 30
        and 0 <= r < 30
        and (w == a % 30 or (a, b, w, r) == (83, 384, 24, 23))
        and ow == orr == b % 180,
        "counter/ring disagreement",
    )
    consumed = a + (w - a) % 30 - (w - r) % 30
    require(consumed >= 0, "negative consumption")
    return a, b, consumed


class Replay:
    """Execute the WI queue, bank and output handlers. Events and addresses are synthetic."""

    def __init__(self, image, allow=True, *, geometry=(4176, 2784, 4320), gop=GOP):
        self.geometry = geometry
        c = self.c = Context(image)
        c.map(0xC1D77000, 0xD000)
        c.map(0xC180A000, 0x1000)
        for a in [
            INPUT,
            INPUT + 4,
            ATTEMPTS,
            WRITE,
            READ,
            COUNT,
            PARTIAL,
            QUEUED,
            0xC1D774C4,
            0xC1D774C8,
            0xC1D774CC,
            0xC1D7725C,
        ]:
            c.word(a, 0)
        c.write(STATE, b"\x04")
        c.word(0xC180A7CC, 0x104ED59F)
        c.word(0xC1D7721C, gop)
        c.write(0xC1D7721A, bytes([3, 0]))
        c.write(REFILL, bytes([int(allow)]))
        self.alloc = RAM + 4096
        self.events = []
        self.signals = []
        self.submissions = []
        self.fresh = 0
        self.reused = 0
        self.bank = 1

        def intercept(u, pc, size, data):
            if pc == 0x1029317E:
                self.reused += 1
                return
            if pc == 0x102931CE:
                self.fresh += 1
                return
            value = 0
            if pc == 0x1036B60C:
                self.alloc += 128
                value = self.alloc
            elif pc == 0x104D5EEC:
                ptr = u.reg_read(UC_ARM_REG_R2)
                require(c.read_word(ptr) == 3, "expected three frames")
                self.submissions.append(
                    [
                        struct.unpack("<III", u.mem_read(ptr + 4 + 12 * i, 12))
                        for i in range(3)
                    ]
                )
            elif pc == 0x10172E60:
                self.signals.append(u.reg_read(UC_ARM_REG_R1))
            elif pc == 0x104ED59E:
                self.events.append(u.reg_read(UC_ARM_REG_R0))
            u.reg_write(UC_ARM_REG_R0, value)
            u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

        for pc in (
            0x1029317E,
            0x102931CE,
            0x10172DCE,
            0x10172DB0,
            0x102BF608,
            0x1036B60C,
            0x1036B638,
            0x104D5EEC,
            0x104D6152,
            0x10172E60,
            0x104ED59E,
            0x102AB5C4,
            0x10292F98,
            0x10292E8E,
        ):
            c.u.hook_add(UC_HOOK_CODE, intercept, begin=pc, end=pc)

    def push(self):
        c = self.c
        # Unique tags for Y and UV, not mapped video memory.
        tag = c.read_word(ATTEMPTS) + 1
        width, height, pitch = self.geometry
        c.write(RAM, struct.pack("<HHIIII", width, height, tag, pitch, tag + 10000, pitch))
        require(c.call(0x10292DFE, (RAM,)) == 1, "input full")

    def start(self, first=None):
        for _ in range(4):
            self.push()
        require(self.c.call(0x10293440) == 0 and self.fresh == 3, "first bank only")
        if first is not None:
            require(target(first) == (4, 0, 3), "pre-stop observation")
            require(
                [self.c.read_word(x) for x in (INPUT, INPUT + 4, WRITE, READ)]
                == first["rings"],
                "initial rings",
            )
        for _ in range(4):
            self.push()
        require(
            self.c.call(0x10293440) == 1 and self.c.read_word(QUEUED) == 6,
            "second bank",
        )
        require(self.fresh == 6 and self.reused == 0, "primed slots")

    def notify(self, kind):
        c = self.c
        c.word(RAM + 64, kind)
        c.word(RAM + 68, RAM + 128)
        c.word(RAM + 128, c.read_word(COUNT) + 1)
        n = len(self.signals)
        c.call(NOTIFY, (0, RAM + 64))
        require(self.signals[n:] == [0x40 if kind == 4 else 0x80], "unexpected event")
        c.call(DISPATCH, (self.signals[-1],))
        require(len(self.signals) == n + 1, "service signalled error")

    def refill(self):
        self.notify(1 + self.bank)
        self.bank = 3 - self.bank

    def checkpoint(self, row):
        a, b, used = target(row)
        c = self.c
        # Construct ONE possible arrival schedule, constrained by sampled indices.
        old = c.read_word(COUNT)
        slots = b // 3 - old // 3
        missing = used - self.fresh
        require(
            a >= c.read_word(ATTEMPTS) and b >= old and 0 <= missing <= 3 * slots,
            "impossible schedule",
        )
        for i in range(old + 1, b + 1):
            self.notify(4)
            if i % 3 == 0:
                n = (used - self.fresh + slots - 1) // slots
                for _ in range(self.fresh + n - c.read_word(ATTEMPTS)):
                    self.push()
                self.refill()
                slots -= 1
        for _ in range(a - c.read_word(ATTEMPTS)):
            self.push()
        require([c.read_word(x) for x in (ATTEMPTS, COUNT)] == row["avc"], "counts")
        # USB samples AVC before rings. Only row 83/384 has one intervening push.
        if row["rings"][0] != a % 30:
            self.push()
        require(self.fresh == used, "consumed")
        require(
            [c.read_word(x) for x in (INPUT, INPUT + 4, WRITE, READ)] == row["rings"],
            "rings",
        )
        require(
            c.read_word(QUEUED) == self.fresh + self.reused == b // 3 * 3 + 6,
            "bank lead",
        )
        return [a, b, self.fresh, self.reused, c.read_word(PARTIAL)]


def simulate(image, data):
    r = Replay(image)
    r.start(data[0])
    checks = [[4, 0, 3, 0, 0]] + [r.checkpoint(x) for x in data[1:]]
    frames = [
        y
        for group in r.submissions
        for size, y, uv in group
        if size == 4320 * 2784 * 3 // 2 and y + 10000 == uv
    ]
    require(
        len(frames) == r.fresh + r.reused and set(frames) == set(range(1, r.fresh + 1)),
        "paired addresses",
    )
    b = r.c.read_word(COUNT)
    require(
        r.events.count(0x420C0002) == b and r.events.count(0x420C0003) == b // GOP,
        "GOP events",
    )
    return {
        "columns": [
            "attempts",
            "output_notifications",
            "fresh_submitted",
            "cached_submitted",
            "partial_gop",
        ],
        "checkpoints": checks,
        "partial_matching_samples": sum(
            v[-1] == e["partial"] for e, v in zip(data, checks, strict=True)
        ),
        "input_pairs": r.fresh,
        "cached_pairs": r.reused,
        "submitted": len(frames),
        "output_notifications": b,
        "queued_ahead": len(frames) - b,
        "gops": r.events.count(0x420C0003),
        "first_banks": r.submissions[:6],
    }


def contrast(image, allow):
    r = Replay(image, allow)
    r.start()
    r.refill()
    return {
        "submitted": r.c.read_word(QUEUED),
        "fresh": r.fresh,
        "cached": r.reused,
        "input_depth": (r.c.read_word(INPUT) - r.c.read_word(INPUT + 4)) % 30,
        "last_triplet": r.submissions[-1],
    }


def qemu(p):
    events = json.loads((p / "trace.json").read_bytes())["events"]
    states = Counter(e["encoder_ready"] for e in events if "encoder_ready" in e)
    lead = Counter(
        e["wi_banks"][5] - e["wi_attempt_done"][1] for e in events if "wi_banks" in e
    )
    require(states[4] > 0 and set(lead) == {4, 5, 6}, "unknown QEMU schedule")
    return {"states": states, "queued_minus_processed": lead}


def main():
    data = samples()
    image = load_wi()
    result = {
        "wi": WI,
        "scope": "Offline WI replay. Synthetic tag addresses, arrival schedule, state 4, C1D77228=1, two primed banks. IRQ types 2/3/4 injected. Locking, allocation, hardware submission, descriptor release, GOP formatting and external notifications intercepted. No sensor, real DMA, throughput, bitstream or filesystem.",
        "qemu": {k: qemu(D / k) for k in ["og25", "og30"]},
        "physical": {
            "minimum_outputs_without_distinct_attempt": max(
                row["avc"][1] - row["avc"][0] for row in data
            ),
            "condition": "Assumes zero initial counters, no reset or loss of counter semantics. Does not prove saved frames.",
        },
        "allow": contrast(image, True),
        "strict": contrast(image, False),
        "replay": simulate(image, data),
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(OUT)


if __name__ == "__main__":
    main()
