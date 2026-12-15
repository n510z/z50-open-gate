"""Run part of the WI return handler on private Unicorn memory, with synthetic records."""

import json
from itertools import product

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R7, UC_ARM_REG_SP
from z50_native import STACK

from s198_refs import RAM, REPORTS, ROOT, WI, Context, checked
from s213_queue import PENDING, require

OTHER = 0xC18C06B8
ENTRY, END = 0x10142BA4, 0x10142BFE
REC, SOURCE, SP = RAM, RAM + 0x1000, STACK + 0x8000


def run(image):
    c = Context(image)
    c.map(PENDING, 4096)
    c.map(0xD038C000, 4096)
    writes, calls = [], []

    def record(u, access, addr, size, value, unused):
        if addr in (PENDING, OTHER):
            require(size == 4, "non-word counter")
            writes.append([hex(u.reg_read(UC_ARM_REG_PC)), hex(addr), value])

    def service(u, pc, size, unused):
        calls.append(hex(pc))
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    for pc in (0x10172F5A, 0x10172F3E, 0x10172DEE, 0x10172DB0, 0x1012449A, 0x10149028):
        c.u.hook_add(UC_HOOK_CODE, service, begin=pc, end=pc)
    c.u.hook_add(UC_HOOK_MEM_WRITE, record, begin=PENDING, end=OTHER + 3)
    results = []
    for mask, refs, flag, previous in product(
        (2, 3, 6, 10), (1, 2), (0, 16, 20), (0, 1)
    ):
        c.word(REC + 12, mask)
        c.word(REC + 0x138, SOURCE)
        c.word(SOURCE + 0x2C88, refs)
        c.word(SOURCE + 16, int(flag == 16))
        c.word(SOURCE + 20, int(flag == 20))
        c.word(SP + 0x38, previous)
        c.word(PENDING, 28)
        c.word(OTHER, 11)
        c.u.reg_write(UC_ARM_REG_R7, REC)
        c.u.reg_write(UC_ARM_REG_SP, SP)
        writes.clear()
        calls.clear()
        c.u.emu_start(ENTRY | 1, END, timeout=1000000, count=500)
        require(
            c.u.reg_read(UC_ARM_REG_PC) == END and c.u.reg_read(UC_ARM_REG_SP) == SP,
            "partial execution",
        )
        left = c.read_word(REC + 12)
        final = mask == 2
        require(
            left == mask & ~2 and c.read_word(SOURCE + 0x2C88) == refs - int(final),
            "record mismatch",
        )
        require(
            ("0x10149028" in calls) == final
            and ("0x1012449a" in calls) == (final and refs == 1),
            "release",
        )
        expected = []
        if final:
            expected = (
                [["0x1014956a", hex(OTHER), 10]]
                if flag or previous
                else [["0x1014901c", hex(PENDING), 27]]
            )
        require(writes == expected, "unexpected counter")
        results.append(
            {
                "mask": mask,
                "remaining": left,
                "initial_refs": refs,
                "source_offset_nonzero": flag,
                "stack_38": previous,
                "descriptor_release": final,
                "source_release": final and refs == 1,
                "writes": writes.copy(),
            }
        )
    return {
        "wi_sha256": WI,
        "begin": hex(ENTRY),
        "end_exclusive": hex(END),
        "scope": "Isolated branch, synthetic mask, pointers, stack and counters. Locks and resource destructors intercepted. No USB or accelerator timing.",
        "cases": results,
    }


if __name__ == "__main__":
    result = run(bytes(checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)))
    (REPORTS / "s222-evidence/return.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
    print(len(result["cases"]), "native branch checks")
