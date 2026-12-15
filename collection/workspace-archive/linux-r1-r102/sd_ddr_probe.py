"""Generate a one-sector SD fixture and a relocatable, read-only ARMv7 checker.

AAPCS ARM entry: r0 = accessible mapped buffer, r1 = bytes actually available.
Returns 512 on exact match, first mismatching byte offset otherwise, or
0xffffffff for a length other than 512. Does not dereference a bad length.
The caller selects the address separately in each DDR configuration.
"""
import argparse
import hashlib
from pathlib import Path

from keystone import Ks, KS_ARCH_ARM, KS_MODE_ARM


def fixture():
    return b"".join(hashlib.sha256(b"Z50 SD-DDR probe v1" + bytes([i])).digest()
                    for i in range(16))


def checker():
    data = fixture()
    source = """
        cmp r1,#512
        mvnne r0,#0
        bxne lr
        mov r1,r0
        mov r0,#0
        adr r2,reference
    compare:
        ldrb r3,[r1,r0]
        ldrb ip,[r2,r0]
        cmp r3,ip
        bxne lr
        add r0,r0,#1
        cmp r0,#512
        bne compare
        bx lr
    reference:
        .byte """ + ",".join(map(str,data))
    return bytes(Ks(KS_ARCH_ARM, KS_MODE_ARM).asm(source)[0])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    code = checker()
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "DDRTEST.BIN").write_bytes(fixture())
    (args.output / "ddr-check.arm").write_bytes(code)
