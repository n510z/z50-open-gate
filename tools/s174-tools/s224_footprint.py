"""Replay the WI plane-height constructor offline against the archived S214 edit footprint."""
import json
import struct

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_R4
from s190_uhd import BASE, WI, checked
from s201_capacity import ROOT, REPORTS
from s215_planes import geometry, require
from s224_guest import ROWS

START = 0x1012721C
DIR = REPORTS / "s214-evidence/take25"


def execute(fragment):
    require(len(fragment) == 12, "unexpected instruction span")
    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    u.mem_map(START & ~4095, 4096)
    u.mem_map(0x80000000, 4096)
    u.mem_write(START, bytes(fragment))
    u.reg_write(UC_ARM_REG_R4, 0x80000000)
    u.emu_start(START | 1, START+12, count=4)
    return struct.unpack("<HH", u.mem_read(0x8000001E, 4))


def footprint(stock, guest, height):
    # Restrict to the two aligned words used for pitch/height in the retired trial.
    partial = guest[:4] + stock[4:8] + guest[8:12]
    pitch, lines = execute(guest)
    alt_pitch, alt_lines = execute(partial)
    require(pitch == alt_pitch == 4320 and lines == height + 16, "incorrect descriptor")
    return {"height": height, "pitch": pitch, "guest_lines": lines,
            "old_footprint_lines": alt_lines, "old_footprint_matches": partial == guest}


def report():
    image = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
    stock = bytes(image[START-BASE:START-BASE+12])
    require(execute(stock) == (3984,2176), "stock descriptor")
    undo = {int(x["address"],16): bytes.fromhex(x["new"])
            for x in json.loads((DIR/"undo-ram.json").read_bytes())}
    require(START+4 not in undo, "unexpected intermediate edit")
    archived = undo[START] + stock[4:8] + undo[START+8]
    require(execute(archived) == (4320,2800), "S214 footprint")
    state = json.loads((DIR/"expanded.json").read_bytes())
    pools = state["pools"]
    cases = []
    for height in (2784,2176,1984):
        guest = (archived if height == 2784 else
                 archived[:6]+bytes.fromhex(ROWS[height])+archived[10:])
        case = footprint(stock,guest,height)
        g = geometry(4176,height)
        padded = 4320*(height+20)
        margins = {
            "ring": pools["45"][2] - 34*g["slot"],
            "secondary": pools["46"][3] - 2*padded,
            "ref_estimate": 0x17bb000 - 2*padded,
            "ref1_gap": 0xF4575C00 - 0xF236B000 - 2*padded,
            "luma": g["y_to_uv_margin"], "chroma": g["uv_tail_margin"],
            "imp": pools["27"][3] - 4192*2796*2,
            "raw": 0x11A8000 - 6304*2816,
        }
        require(min(margins.values()) >= 0, "negative estimated capacity")
        if height == 2784:
            prior = json.loads((DIR/"margins.json").read_bytes())
            require(all(prior[k] == v for k,v in margins.items()), "S214 mismatch")
        case["estimated_free_bytes"] = margins
        cases.append(case)
    return {"wi": WI, "cases": cases,
            "scope": "Archived allocation snapshot. Four Thumb instructions in Unicorn. "
            "No live device, no measurement of actual reference writes or frame completion."}


if __name__ == "__main__":
    result = report()
    (REPORTS/"s224-evidence/footprint.json").write_text(json.dumps(result,indent=2)+"\n","utf8")
    print(result["cases"])
