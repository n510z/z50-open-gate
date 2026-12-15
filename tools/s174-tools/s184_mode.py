# SPDX-License-Identifier: GPL-2.0-or-later
"""Execute the WI capture selector offline with hypothetical movie descriptors.

No firmware changes or camera access. The inputs are property values, not pixels.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import (
    UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
    UC_ARM_REG_R8, UC_ARM_REG_SP,
)

ROOT = Path(__file__).resolve().parents[2]
WI = ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
if not WI.is_file():
    WI = Path(os.getenv("TEMP", ".")) / "s174/WI-ref.bin"
S177 = ROOT / "emulator/hardware-evidence/camera/s177-usb/rec-061525"
DIGEST = "11e4ec2479de6061ac94127063c8c6be94179c89a8d85e17549bec7c0fddd180"
BASE = 0x10020000
CACHE, SERVICE = 0xc2376f04, 0xc18c05f8
DESC, STACK, STOP = 0x30000000, 0x30004000, 0x1013f600
KEYS = (0x151f, 0x1521, 0x1573, 0x151c, 0x158e, 0x1525)


class ModeLab:
    def __init__(self, binary=WI):
        data = Path(binary).read_bytes()
        if hashlib.sha256(data).hexdigest() != DIGEST:
            raise ValueError("Expected Z 50 C2.60 WI firmware with the reference SHA-256")
        source, ram, length = struct.unpack_from("<III", data, 0x10034000 - BASE)
        table = 0xc18bec40 + 0x120
        if not (ram <= table <= ram + length - 24):
            raise ValueError("Capture property table outside initialized RAM")
        self.table = source + table - ram
        if struct.unpack_from("<6I", data, self.table - BASE) != KEYS:
            raise ValueError("Unexpected capture property mapping")

        self.cpu = cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        for addr in (0x1013f000, 0x10171000, 0x10368000):
            cpu.mem_map(addr, 4096)
            cpu.mem_write(addr, data[addr - BASE:addr - BASE + 4096])
        cpu.mem_map(DESC, 0x4000)
        cpu.mem_map(CACHE & ~4095, 8192)
        cpu.mem_map(SERVICE & ~4095, 4096)
        self.path = []
        cpu.hook_add(UC_HOOK_CODE, self._trace)

    def _trace(self, cpu, pc, size, user):
        self.path.append(pc)

    def _run(self, start, end):
        self.cpu.emu_start(start | 1, end, count=200)
        if self.cpu.reg_read(UC_ARM_REG_PC) != end:
            raise RuntimeError(f"Unexpected exit at {start:#x}")

    def fat_timestamp(self, fields):
        """Run only WI's date packer in Unicorn, independent of QEMU and the camera."""
        source, dest = DESC + 0x3000, DESC + 0x3020
        cpu = self.cpu
        cpu.mem_write(source, struct.pack('<H6BH', *fields))
        cpu.mem_write(dest, bytes(5))
        for reg, value in ((UC_ARM_REG_SP, STACK), (UC_ARM_REG_LR, STOP | 1),
                           (UC_ARM_REG_R0, dest), (UC_ARM_REG_R1, source)):
            cpu.reg_write(reg, value)
        self.path.clear()
        self._run(0x10368c36, STOP)
        return cpu.reg_read(UC_ARM_REG_R0), struct.unpack('<HHB', cpu.mem_read(dest, 5))

    def run(self, size, rate=2, prep=0, profile=0, *, flags=0, op=0, aux=0,
            crop=0, alt=0, subtype=0, extra=0, pending=0, setting_1525=2, busy=0):
        """size/rate name the candidate property selectors 151f/1521.

        The cache is seeded manually. WI copies the six descriptor bytes,
        selects a mode, then stores it to service+3. Other descriptor fields
        default to zero. 0x158e=1 and descriptor[0]=1 model movie Live View.
        """
        cpu = self.cpu
        self.path.clear()
        cpu.mem_write(DESC, bytes(0x2c90))
        cpu.mem_write(SERVICE, bytes(0x108))
        cpu.mem_write(CACHE + 0x120, struct.pack("<6I", size, rate, aux, profile, 1, setting_1525))
        for offset, value in ((0, 1), (0x7c, flags), (0x430, crop), (0x432, alt),
                              (0x2a16, subtype)):
            cpu.mem_write(DESC + offset, bytes([value]))
        cpu.mem_write(DESC + 0x434, struct.pack("<I", extra))
        cpu.mem_write(DESC + 0x141c, struct.pack("<I", pending))
        cpu.mem_write(SERVICE + 0x11, bytes([prep]))
        cpu.mem_write(SERVICE + 0x13, bytes([op]))
        cpu.mem_write(SERVICE + 0x104, struct.pack("<I", busy))
        # Prefix of 10171996, ending after the six stores and before any BL.
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(UC_ARM_REG_R0, CACHE)
        cpu.reg_write(UC_ARM_REG_R1, DESC + 0x490)
        self._run(0x10171996, 0x101719c2)
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.reg_write(UC_ARM_REG_R0, DESC)
        self._run(0x1013f160, STOP)
        cpu.reg_write(UC_ARM_REG_R8, SERVICE)
        self._run(0x1013f3b0, 0x1013f3b4)
        return cpu.mem_read(SERVICE + 3, 1)[0]


def hardware():
    rows = []
    for stage in ("before", "remote", "starting", "record", "running", "last", "stopped", "final"):
        report = json.loads((S177 / f"{stage}.json").read_text())
        ram = bytes.fromhex(report["ram"]["0xc18c05f8"])
        rows.append(dict(stage=stage, time=report["time"], mode=ram[3], prep=ram[17], op=ram[19]))
    movie = json.loads((S177 / "object.json").read_text())
    return dict(source=str(S177.relative_to(ROOT).as_posix()), samples=rows,
                video=next(t for t in movie["tracks"] if t["type"] == "vide"))


def replay(lab, path):
    """Replay only the six property words and prep, compare every USB sample."""
    capture = json.loads(path.read_text())
    if (capture["model"], capture["version"]) != ("Z 50", "V2.60") or not capture["samples"]:
        raise ValueError("Expected Z 50 C2.60 samples")
    names = [f"property_{key:x}" for key in KEYS]
    for index, name in enumerate(names):
        if int(capture["addresses"][name], 0) != CACHE + 0x120 + 4 * index:
            raise ValueError(f"Unexpected address for {name}")
    rows = []
    for row in capture["samples"]:
        size, rate, aux, profile, movie, setting_1525 = [row[key] for key in names]
        if movie != 1:
            raise ValueError("Movie input required")
        params = dict(size=size, rate=rate, aux=aux, profile=profile,
                      setting_1525=setting_1525, prep=row["prep"])
        mode = lab.run(**params)
        desc = lab.cpu.mem_read(DESC + 0x490, 6).hex()
        rows.append(dict(sequence=row["frame_sequence"], observed=row["mode"],
                         output_live=row["output_live"], selected=mode,
                         match=mode == row["mode"] == row["output_live"],
                         descriptor_490=desc, params=params))
    # Hold all other fields fixed while changing either size or prep.
    controls = []
    for size in (1, 2):
        for prep in (0, 3):
            params = dict(rows[0]["params"], size=size, prep=prep)
            controls.append(dict(size=size, prep=prep, selected=lab.run(**params)))
    return dict(source=path.name, rows=rows, controls_from_first_sample=controls)


def report(lab, **options):
    result = dict(sha256=DIGEST, property_table=hex(lab.table),
                  cache_start=hex(CACHE + 0x120), properties=list(map(hex, KEYS)),
                  limits=["Synthetic descriptor. No execution of property backend or recording pipeline.",
                          "Size and rate are tentative labels. No mapping from numeric codes to pixels or fps assumed.",
                          "S177 measured service state, not the descriptor or cache.",
                          "USB replay uses the six measured property words and prep. Other inputs assumed zero except movie=1.",
                          "Controls change size or prep offline. No REC or transitions executed."],
                  usb=[replay(lab, S177.parents[1] / f"s184-{name}.json") for name in ("fhd", "movie")],
                  hardware=hardware(), cases=[])
    for size in options.pop("sizes"):
        for prep in options["preps"]:
            params = {k: v for k, v in options.items() if k != "preps"}
            mode = lab.run(size, prep=prep, **params)
            result["cases"].append(dict(size=size, prep=prep, **params, mode=mode,
                                        descriptor_490=lab.cpu.mem_read(DESC + 0x490, 6).hex(),
                                        return_path=[hex(x) for x in lab.path[-4:-1]]))
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("wi", type=Path, nargs="?", default=WI)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--size", dest="sizes", type=int, action="append", help="0x151f, repeatable")
    cli.add_argument("--prep", dest="preps", type=int, action="append", help="service +0x11, repeatable")
    for key in ("rate", "profile", "flags", "op", "aux", "crop", "alt", "subtype", "extra", "pending", "busy"):
        cli.add_argument("--" + key, type=lambda v: int(v, 0), default=2 if key == "rate" else 0)
    args = vars(cli.parse_args())
    out = args.pop("output")
    args["sizes"] = args["sizes"] or [0, 1, 2]
    args["preps"] = args["preps"] or [0, 3]
    data = report(ModeLab(args.pop("wi")), **args)
    text = json.dumps(data, indent=2)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
