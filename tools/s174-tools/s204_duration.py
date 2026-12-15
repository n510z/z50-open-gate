"""Run WI's duration arithmetic on a controlled frame-count input. No USB."""

import json
import struct

from unicorn import UC_ARCH_ARM, UC_MODE_THUMB, Uc
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R4, UC_ARM_REG_SP

from s190_uhd import BASE, WI, checked
from s204_40 import OUT, ROOT
from s204_40_lab import candidate

START, END = 0x102559D2, 0x102559EE
INDEX, RATES = 0xC288FE68, 0x11382F54


def duration(image, frames, slot, *, local_override=False):
    """Leave the firmware's global rate table intact outside this Unicorn instance."""
    if not 0 <= slot < 7 or not 0 <= frames <= 0xFFFFFFFF // 1001:
        raise ValueError("Unsupported clock index or product overflow")
    if (
        struct.unpack_from("<I", image, 0x10255BE8 - BASE)[0] != INDEX
        or struct.unpack_from("<I", image, 0x10255BFC - BASE)[0] != RATES
    ):
        raise ValueError("Unexpected WI literal")
    emu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    for addr in [START, RATES]:
        page = addr & ~4095
        emu.mem_map(page, 4096)
        emu.mem_write(page, bytes(image[page - BASE : page - BASE + 4096]))
    emu.mem_map(INDEX & ~4095, 4096)
    emu.mem_write(INDEX + 5, bytes([slot]))
    emu.mem_map(0x30000000, 4096)
    emu.reg_write(UC_ARM_REG_R0, 0x30000000)
    emu.reg_write(UC_ARM_REG_SP, 0x30000800)
    emu.mem_write(0x30000028, struct.pack("<I", frames))
    if local_override:
        emu.mem_write(RATES + 8 * slot, struct.pack("<2I", 40000, 1000))
    emu.emu_start(START | 1, END, count=16)
    return emu.reg_read(UC_ARM_REG_R4)


def run():
    data = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
    rows = candidate(data)
    results = []
    for count in (39, 40, 1200, 2400, 72000):
        # The recorder config in the native 4k30 start lab uses slot 2.
        a = duration(data, count, 2)
        b = duration(rows, count, 2)
        c = duration(rows, count, 2, local_override=True)
        if (a, b, c) != (count * 1001 // 30000, count * 1001 // 30000, count // 40):
            raise ValueError("WI clock mismatch")
        results.append({"input": count, "stock": a, "recorder_rows_only": b, "isolated_40Hz": c})
    report = {
        "wi": WI,
        "start": hex(START),
        "end_exclusive": hex(END),
        "index_address": hex(INDEX + 5),
        "rate_table": hex(RATES),
        "slot": 2,
        "scope": "R0+0x28 supplied as a frame count. No proof of runtime call or MOV timestamp source. Global rate-table edit would affect other modes.",
        "results": results,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "duration.json").write_text(json.dumps(report, indent=2))
    print(results)


if __name__ == "__main__":
    run()
