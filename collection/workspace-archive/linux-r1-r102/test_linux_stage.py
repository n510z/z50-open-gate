"""Exercise the freestanding stage with emulated board I/O and synthetic files."""
import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
from linux_stage import build


class StageTest(unittest.TestCase):
    def run_stage(self, scenario):
        code, reader, finish, returned = 0x10000, 0x11000, 0x11004, 0x11008
        base, kernel, dtb, initrd = 0xe0000000, 0xe0100000, 0xe0200000, 0xe0300000
        files = {"zImage": bytes(36) + bytes.fromhex("18286f01") + bytes(8),
                 "board.dtb": struct.pack(">II", 0xd00dfeed, 40) + bytes(32),
                 "initramfs.cpio.gz": b"test initramfs"}
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp)
            manifest = dict(target="nikon-z50", profile="single", files={},
                            regions_end_exclusive=[["kernel",base+0x8000,base+0x18000]])
            for (name,data), addr, region in zip(files.items(), (kernel,dtb,initrd),
                                                   ("zImage","dtb","initramfs")):
                (bundle/name).write_bytes(data)
                manifest["files"][name] = dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
                manifest["regions_end_exclusive"].append([region,addr,addr+len(data)])
            (bundle/"manifest.json").write_text(json.dumps(manifest))
            stage = build(bundle)
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.mem_map(code, 0x4000)
        for addr in (kernel, dtb, initrd):
            cpu.mem_map(addr, 4096)
        cpu.mem_write(code, stage)
        for reg, val in ((UC_ARM_REG_R0,base),(UC_ARM_REG_R1,base+0x17000000),
                         (UC_ARM_REG_R2,reader),(UC_ARM_REG_R3,finish),
                         (UC_ARM_REG_SP,code+0x4000),(UC_ARM_REG_LR,returned)):
            cpu.reg_write(reg,val)
        if scenario == "window":
            cpu.reg_write(UC_ARM_REG_R1,0xe0000000)
        calls = []
        def hook(u, pc, size, ctx):
            if pc in (kernel, returned):
                calls.append(pc)
                u.emu_stop()
                return
            if pc == reader:
                raw = bytes(u.mem_read(u.reg_read(UC_ARM_REG_R0),40)).split(b"\0")[0]
                name = raw.decode().removeprefix("Z50LINUX/")
                data = files[name]
                calls.append(name)
                self.assertEqual(len(data),u.reg_read(UC_ARM_REG_R2))
                u.mem_write(u.reg_read(UC_ARM_REG_R1),data if scenario != "corrupt" else bytes(len(data)))
                result = len(data) - (scenario == "short")
            elif pc == finish:
                calls.append("finish")
                result = int(scenario == "busy")
            else:
                return
            u.reg_write(UC_ARM_REG_R0,result)
            u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
        cpu.hook_add(UC_HOOK_CODE,hook)
        cpu.emu_start(code,0,count=20000)
        if scenario == "success":
            self.assertEqual(calls,[*files,"finish",kernel])
            self.assertEqual([cpu.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2)],
                             [0,0xffffffff,dtb])
        else:
            expected = {"window":[], "short":["zImage"], "corrupt":["zImage"], "busy":[*files,"finish"]}
            self.assertEqual(calls,[*expected[scenario],returned])
            self.assertEqual(cpu.reg_read(UC_ARM_REG_R0),0xffffffff)

    def test_stage(self):
        for scenario in ("window","short","corrupt","busy","success"):
            with self.subTest(scenario=scenario):
                self.run_stage(scenario)
