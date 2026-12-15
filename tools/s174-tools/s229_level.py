# SPDX-License-Identifier: GPL-3.0-or-later
"""S229. Offline comparison of the WI AVC constructor and register writer.

No USB, camera, QEMU, generated firmware, or file writes. Only the registry
lookup and memory allocation are stubbed. Peripheral stores go to private
Unicorn RAM. The WI code configures the encoder, it does not emit an SPS.
"""

import hashlib
import json
import struct
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ
from unicorn.arm_const import (
    UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
    UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_CPU_ARM_CORTEX_A15,
)

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
WI = "11e4ec2479de6061ac94127063c8c6be94179c89a8d85e17549bec7c0fddd180"
BASE = 0x10020000
SITE = 0x102AA908
OLD, NEW = bytes.fromhex("330ce062"), bytes.fromhex("340ce062")
OBJ, OUT, SP, STOP = 0x50000000, 0x50001000, 0x50008000, 0x50009000
DEVICE = 0x24070000


def require(ok, label):
    if not ok:
        raise ValueError(label)


def variant(image):
    require(hashlib.sha256(image).hexdigest() == WI, "unexpected WI image")
    off = SITE - BASE
    require(image[off-2:off+4] == b"\x4f\xf0" + OLD, "unexpected MOV.W ip,#51")
    changed = image[:off] + NEW + image[off+4:]
    require(changed[:off] + OLD + changed[off+4:] == image, "reverse check")
    return changed


def probe(image, w, h, fps=25, rate=144000000, *, local=False):
    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A15)
    for a, n in [(0x10248000, 0x2000), (0x102AA000, 0x2000), (0x102BE000, 0x2000),
                 (0x1062B000, 0x1000), (OBJ, 0xA000), (DEVICE, 0x1000), (0xC1807000, 0x1000)]:
        u.mem_map(a, n)
        if BASE <= a < BASE + len(image):
            u.mem_write(a, image[a-BASE:a-BASE+n])
    writes, reads, params = [], [], []

    def stub(cpu, a, size, user):
        cpu.reg_write(UC_ARM_REG_R0, OBJ if a == 0x1036B60C else 0)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def store(cpu, access, a, size, value, user):
        if DEVICE <= a < DEVICE + 0x1000:
            require(size == 4, "non-word MMIO")
            writes.append((a - DEVICE, value))
        elif not OBJ <= a < OBJ + 0xA000:
            raise ValueError(f"unexpected write {a:#x}")

    def level(cpu, access, a, size, value, user):
        reads.append((cpu.reg_read(UC_ARM_REG_PC), a-OBJ, size))

    def record(cpu, a, size, user):
        params.append((a, cpu.reg_read(UC_ARM_REG_R0)))

    u.mem_map(0x1036B000, 0x1000)
    for a in (0x102BF608, 0x1036B60C):
        u.hook_add(UC_HOOK_CODE, stub, begin=a, end=a)
    for a in (0x102BF6D0, 0x102BF728):
        u.hook_add(UC_HOOK_CODE, record, begin=a, end=a)
    u.hook_add(UC_HOOK_MEM_WRITE, store)
    u.hook_add(UC_HOOK_MEM_READ, level, begin=OBJ + 0x61, end=OBJ + 0x61)

    def call(address, args):
        for reg, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), args):
            u.reg_write(reg, v)
        if len(args) > 4:
            u.mem_write(SP, struct.pack(f"<{len(args)-4}I", *args[4:]))
        u.reg_write(UC_ARM_REG_SP, SP)
        u.reg_write(UC_ARM_REG_LR, STOP | 1)
        u.emu_start(address | 1, STOP, count=12000)
        require(u.reg_read(UC_ARM_REG_PC) == STOP and u.reg_read(UC_ARM_REG_SP) == SP, "return")
        return u.reg_read(UC_ARM_REG_R0)

    args = (15, 1, w, h, rate >> 10, rate >> 10, fps, 1, 20, 1, 0, 0, 0, 5, 1, 1, 1, 1, OUT)
    require(call(0x102AA8B2, args) == 0 and u.mem_read(OUT, 4) == struct.pack("<I", OBJ), "constructor")
    if local:
        # Control confined to a single synthetic instance after construction.
        require(u.mem_read(OBJ + 0x61, 1) == b"\x33", "not a level 51 instance")
        u.mem_write(OBJ + 0x61, b"\x34")
    obj = bytes(u.mem_read(OBJ, 0x1000))
    require(not writes and struct.unpack_from("<3H", obj, 2) == (w, h, fps), "geometry")
    call(0x102AAC10, (OBJ,))
    require(obj == bytes(u.mem_read(OBJ, 0x1000)), "mutated params")
    return obj, writes, reads, params


# Frame-rate codes observed in the WI mapper at 0x102AB51C. 15 is a
# synthetic integer control to exercise a carry out of 0xC84 into 0xC88.
FPS = {25: (25, 1), 23: (24000, 1001), 29: (30000, 1001),
       50: (50, 1), 59: (60000, 1001), 15: (15, 1)}
LEVEL = {51: 983040, 52: 2073600}


def compare(stock, changed, w, h, fps=25):
    original = probe(stock, w, h, fps)
    updated = probe(changed, w, h, fps)
    a, b = original[0], updated[0]
    differences = [i for i, (x, y) in enumerate(zip(a, b, strict=True)) if x != y]
    require(differences == ([0x61] if h >= 2160 else []), "other object changes")
    require(len(original[1]) == len(updated[1]) == 89, "MMIO count")
    changed_registers = {}
    for (addr, old), (other, new) in zip(original[1], updated[1], strict=True):
        require(addr == other, "changed MMIO sequence")
        if old != new:
            changed_registers[hex(addr)] = [old, new]
    num, den = FPS[fps]
    out = dict(w=w, h=h, fps_code=fps, fps=[num, den], changed=changed_registers)
    if h < 2160:
        require(original == updated and a[0x61] == 41, "1080p regression")
        return out
    require(updated == probe(stock, w, h, fps, local=True), "instance control mismatch")
    require(set(changed_registers) == ({"0xc84", "0xe34", "0xc88"} if fps == 15
                                      else {"0xc84", "0xe34"}), "side effects")
    for group, level in [(original, 51), (updated, 52)]:
        obj, seq, reads, lookups = group
        regs = dict(seq)
        require(reads == [(pc, 0x61, 1) for pc in (0x102AAD0C, 0x102AB28C, 0x102AB296)], "reads")
        require(lookups == [(0x102BF6D0, level), (0x102BF728, level)], "rate lookup")
        require(obj[0x61] == regs[0xE34] == level and regs[0xE30] == 100, "SPS setup")
        require((regs[0xE00], regs[0xE04], regs[0xE0C]) == (w | 0x8000, h, fps), "size or rate")
        count = (w // 16) * (h // 16)
        limit = LEVEL[level]
        derived = (limit * den) // (2 * num)
        require(regs[0xC80] == (max(count, limit // 172) // 2) * 2, "C80")
        require((regs[0xC84], regs[0xC88]) == (derived & 65535, derived >> 16), "C84/C88")
        out[str(level)] = dict(C80=regs[0xC80], C84=regs[0xC84], C88=regs[0xC88],
                               E34=regs[0xE34], E0C=regs[0xE0C], mb_per_frame=count,
                               exceeds_max_fs=count > 36864,
                               exceeds_max_mbps=count * num > limit * den)
    return out


def stored_sps(name):
    # Only Nikon MOV fixtures with avcC at the start of the file.
    path = ROOT / "emulator/reports/s229-evidence" / name / "camera.mov"
    if not path.exists():
        return None
    with path.open("rb") as src:
        header = src.read(4096)
    off = header.index(b"avcC") + 4
    require(header[off] == 1 and header[off+5] & 31 == 1, "avcC configuration")
    size = int.from_bytes(header[off+6:off+8], "big")
    nal = header[off+8:off+8+size]
    require(len(nal) == size and nal[0] & 31 == 7 and nal[1:4] == header[off+1:off+4], "SPS")
    return dict(profile=nal[1], level=nal[3], source=name)


def run():
    stock = IMAGE.read_bytes()
    changed = variant(stock)
    rows = [compare(stock, changed, w, h) for w, h in (
        (1920, 1080), (3840, 2160), (3840, 2560), (4096, 2304),
        (4096, 2432), (4096, 2560), (4096, 2688), (4224, 2816))]
    rows.extend(compare(stock, changed, 4096, 2688, code) for code in FPS if code != 25)
    originals = [stored_sps(name) for name in ("guard72", "4224m")]
    require(all(x is None or (x["profile"], x["level"]) == (100, 51) for x in originals),
            "original SPS mismatch")
    return dict(wi=WI, site=hex(SITE), old=OLD.hex(), new=NEW.hex(), reverse_checked=True,
                constructor="0x102aa8b2", writer="0x102aac10", timing="0x102ab27e",
                changed_object_byte="0x61", mmio_writes=89, same_as_instance_change=True,
                stored_sps=originals, physical_level52_sps_verified=False,
                hardware_timing_verified=False, rows=rows)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
