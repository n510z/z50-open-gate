"""Execute the WI bitrate, dimension and menu wrappers offline, with mocked RTOS and row selection."""

import json
import struct
import sys
from pathlib import Path

from s190_uhd import WI, checked
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "emulator/tools"), str(ROOT / "emulator/emulator")]
from z50_native import RAM, Context

P = 0xD038C000
TABLE = 0x106459CC
GATE = 0xD0395EC4


def probe(menu=0, row_offset=0, *, firmware=ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", geometry=(3840, 2560),
          wt=False, rates=(72000000,60000000)):
    if menu not in (0, 1, 2) or row_offset not in (0, 1):
        raise ValueError("Unexpected quality selector")
    if wt:
        from s230_record import wt_image
        image = wt_image()
    else:
        image = checked(firmware, WI)
    c = Context(bytes(image))
    c.map(P, 4096)
    c.map(GATE, 4)

    def service(u, a, n_, state):
        if a == 0x103542DC:
            c.write(u.reg_read(UC_ARM_REG_R1), bytes([state["row"]]))
        elif a == 0x100C487C:
            assert u.reg_read(UC_ARM_REG_R0) == 0xB04
            c.word(u.reg_read(UC_ARM_REG_R1), state["menu"])
            u.reg_write(UC_ARM_REG_R0, 1)
        elif a != 0x11E13178:
            return
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    scenario = {"menu": menu, "row": 0}
    c.u.hook_add(UC_HOOK_CODE, service, scenario)
    result = []
    for gate in (False, True):
        scenario["row"] = (2 if gate else 0) + row_offset
        a = TABLE + scenario["row"] * 28
        assert c.read_word(a) == 0x8700C90
        for width in (3216, 3840):
            for use_pair in (False, True):
                c.word(a, (2160 << 16) | width)
                c.write(P, bytes(4096))
                c.word(GATE, 0x3154474F if gate else 0)
                if use_pair or gate:
                    c.word(P, 0x314D5250)
                if gate:
                    c.word(P + 0xBE0, geometry[0])
                    c.word(P + 0xBE4, geometry[1])
                if use_pair:
                    c.word(P + 0xA00, rates[0])
                    c.word(P + 0xA04, rates[1])
                c.write(RAM, bytes([0, int(gate)]) + bytes(14))
                c.write(RAM + 64, bytes(28))
                c.call(0x103543C4, (RAM, RAM + 64), limit=2400)
                record = struct.unpack("<HHIIIHHII", c.u.mem_read(RAM + 64, 28))
                result.append(
                    {
                        "gate": gate,
                        "input_width": width,
                        "requested": use_pair,
                        "result": record,
                        "hits": c.read_word(P + 0xA08),
                    }
                )
    return result


if __name__ == "__main__":
    data = probe()
    for row in data:
        print(row)
    (ROOT / "emulator/reports/s210-evidence/policy.json").write_text(json.dumps(data, indent=2))
