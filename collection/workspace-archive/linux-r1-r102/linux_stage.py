"""Build the ARM Linux loading stage for a verified single-CPU release.

ARM AAPCS entry, CPU0 only, MMU and D-cache off, with a valid aligned stack.
r0/r1 delimit one initialized DDR interval exclusively available to Linux
(end exclusive). Loader, stacks, DMA buffers and firmware must be outside it.
r2 = read_exact(path, dst, bytes): check file length, return bytes or -1.
r3 = finish_io(): stop DMA, park other CPUs, return zero when ready.
Returns -1 on error, otherwise enters Linux with the release DTB.
Paths are relative to the card root. The caller owns card initialization.
"""
import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path

import keystone
from release import PROFILES


def build(bundle):
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    if (manifest["target"], manifest["profile"]) != ("nikon-z50", "single"):
        raise ValueError("expected a single-CPU Nikon Z50 release")
    regions = {}
    low, size = PROFILES["single"][1:]
    for name, start, end in manifest["regions_end_exclusive"]:
        if name in regions or not low <= start < end <= low + size:
            raise ValueError(f"invalid region {name}")
        if any(start < b and a < end for a, b in regions.values()):
            raise ValueError(f"overlapping region {name}")
        regions[name] = start, end

    code = ["""
        push {r4-r10,lr}
        mov r8,r2
        mov r9,r3
    """]
    # The DTB gives Linux this whole window once control is transferred.
    # The supplied interval must cover it, including the decompression area.
    code.extend([f"ldr r4,={low}", "cmp r0,r4", "bhi fail",
                 f"ldr r4,={low+size}", "cmp r1,r4", "blo fail"])
    # This release uses ARM AUTO_ZRELADDR and the multi_v7 32 KiB text offset.
    if regions["kernel"][0] != (regions["zImage"][0] & 0xf8000000) + 0x8000:
        raise ValueError("placement disagrees with the decompressor load address")
    labels = []
    for idx, (region, filename) in enumerate((("zImage", "zImage"), ("dtb", "board.dtb"),
                                               ("initramfs", "initramfs.cpio.gz"))):
        path = bundle / filename
        data = path.read_bytes()
        start, end = regions[region]
        if start % 8 or end-start != len(data) or manifest["files"][filename] != {
                "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}:
            raise ValueError(f"release mismatch for {filename}")
        if region == "dtb" and (data[:4] != bytes.fromhex("d00dfeed") or
                                 len(data) < 40 or struct.unpack_from(">I", data, 4)[0] != len(data)):
            raise ValueError("invalid DTB")
        if region == "zImage" and data[36:40] != bytes.fromhex("18286f01"):
            raise ValueError("invalid ARM zImage")
        code.extend([f"adr r0,path{idx}", f"ldr r4,={start}", f"ldr r5,={len(data)}",
                     "mov r1,r4", "mov r2,r5", "blx r8", "cmp r0,r5", "bne fail",
                     "bl crc32", f"ldr r1,={zlib.crc32(data)}", "cmp r0,r1", "bne fail"])
        labels.append(f'path{idx}: .asciz "Z50LINUX/{filename}"\n.align 2')
    code.extend(["blx r9", "cmp r0,#0", "bne fail", "cpsid if", "mov r0,#0",
                 "mvn r1,#0", f"ldr r2,={regions['dtb'][0]}", f"ldr r3,={regions['zImage'][0]}",
                 "dsb sy", "mov r4,#0", "mcr p15,0,r4,c7,c5,0", "isb sy", "bx r3",
                 """
        fail: mvn r0,#0
        pop {r4-r10,pc}
        crc32:
            mvn r0,#0
            ldr r7,=0xedb88320
        next_byte:
            ldrb r1,[r4],#1
            eor r0,r0,r1
            mov r6,#8
        next_bit:
            lsrs r0,r0,#1
            eorcs r0,r0,r7
            subs r6,r6,#1
            bne next_bit
            subs r5,r5,#1
            bne next_byte
            mvn r0,r0
            bx lr
        .ltorg
    """, *labels])
    assembler = keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM)
    return bytes(assembler.asm("\n".join(code))[0])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    stage = build(args.bundle)
    with args.output.open("xb") as output:
        output.write(stage)

