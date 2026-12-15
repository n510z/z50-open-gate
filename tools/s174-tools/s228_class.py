# SPDX-License-Identifier: GPL-3.0-or-later
"""S228. Native replay of the STOP source-class switch 0x100B2F40 (Unicorn, no camera).

The function reads the source width at [r0+0xA] and stores a class byte
(0 = 1280, 1 = default/1920, 2 = 4K buffers) before it calls into the pool
code. Execution is stopped right after the store at 0x100B2F6E. Stock bytes
and the two S228 patches (3984 by a modified immediate, 4176 lab template)
are compared for several widths.
"""

import json
import sys
from pathlib import Path

from unicorn import UC_HOOK_CODE

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "emulator" / "tools"))
from z50_native import RAM, Context  # noqa: E402
from s190_uhd import BASE, WI, checked  # noqa: E402
import s228_wide as wide  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ENTRY, AFTER = 0x100B2F40, 0x100B2F6E


def classify(image, width):
    c = Context(bytes(image))
    lit = int.from_bytes(image[0x100B2FBC - BASE:0x100B2FC0 - BASE], "little")
    c.map(lit & ~0xFFF, 0x2000)
    c.word(lit, 0xEE)
    src = RAM + 0x100
    c.write(src, bytes(0x40))
    c.write(src + 0xA, width.to_bytes(2, "little"))
    u = c.u
    regs = {}

    def hook(u, a, size, _):
        if a == AFTER:
            from unicorn.arm_const import UC_ARM_REG_R6
            regs["r6"] = u.reg_read(UC_ARM_REG_R6)
            u.emu_stop()

    h = u.hook_add(UC_HOOK_CODE, hook, begin=ENTRY, end=AFTER + 2)
    try:
        c.call(ENTRY, (src, 0), limit=200)
    except AssertionError:
        pass  # stopped mid-function on purpose: the stack is not unwound
    u.hook_del(h)
    return dict(cls=u.mem_read(lit, 1)[0], r6=regs.get("r6"), literal=hex(lit))


def run():
    image = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
    widths = (1280, 1920, 3840, 3984, 4176, 4000)
    out = {}
    for name, patch in [("stock", None), ("3984", wide.src_bytes(3984)), ("4176", wide.src_bytes(4176))]:
        img = bytearray(image)
        if patch:
            img[wide.SRC - BASE:wide.SRC - BASE + 16] = patch
        out[name] = {w: classify(img, w) for w in widths}
    print(json.dumps(out, indent=1))
    stock, p3984, p4176 = out["stock"], out["3984"], out["4176"]
    assert [stock[w]["cls"] for w in widths] == [0, 1, 2, 1, 1, 1], "stock classes"
    assert [p3984[w]["cls"] for w in widths] == [0, 1, 2, 2, 1, 1], "3984 patch keeps 3840"
    assert p3984[3984]["r6"] == stock[3840]["r6"], "r6 unchanged"
    assert [p4176[w]["cls"] for w in widths] == [0, 1, 1, 1, 2, 1], "lab 4176 drops 3840"
    return out


if __name__ == "__main__":
    out = run()
    dest = ROOT / "emulator/reports/s228-evidence/stop-class.json"
    dest.write_text(json.dumps(out, indent=1))
    print("ok", dest)
