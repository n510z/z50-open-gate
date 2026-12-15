# SPDX-License-Identifier: GPL-2.0-or-later
"""Reproduce the WI LVIIP null read and replay the pre-REC backlog guard offline."""

import argparse
import json
import struct
from pathlib import Path

from s180_buffers import sequence
from s190_uhd import BASE, WI, checked
from s206_boot import undrained_start

ROOT = Path(__file__).resolve().parents[2]
S205 = ROOT / "emulator/reports/s205-evidence"
OUT = S205.parent / "s206-evidence/boot"


def audit(path):
    tr = json.loads(path.read_bytes())
    if not tr.get("record_seconds") or not tr.get("sd_copy") or tr.get("ready_keys") != ["rec", "rec"]:
        return None
    samples = []
    hit = None
    key = False
    for item in tr["events"]:
        if "key_request" in item or "armed_for_keys" in item:
            key = True
            break
        if item["name"] != "sample":
            continue
        samples.append(item)
        if hit is None and undrained_start(samples):
            hit = item["t"]
    if not samples:
        return None
    return {
        "tag": "/".join(path.parts[-3:-1]),
        "key": key,
        "return_s": tr.get("record_return_s"),
        "timeout": tr.get("ready_timed_out", False),
        "nor": bool(tr.get("nor_diagnostic")),
        "max_pending": max(
            (s.get("stop_count", 0) for s in samples if s.get("mode") == 25 and not sequence(s)),
            default=0,
        ),
        "hit": hit,
    }


def fault_probe():
    """Use real WI instructions and the saved R7/SP. Intermediate RAM values are test inputs."""
    from unicorn import UC_ARCH_ARM, UC_ERR_READ_UNMAPPED, UC_MODE_THUMB, Uc, UcError
    from unicorn.arm_const import (
        UC_ARM_REG_PC,
        UC_ARM_REG_R1,
        UC_ARM_REG_R7,
        UC_ARM_REG_SP,
    )

    tr = json.loads((S205 / "25-boot-fault/trace.json").read_bytes())
    row = tr["events"][-1]
    header = tr["nor_diagnostic"]
    if tr["uhd25"]["source_sha256"] != WI or not all(
        s in header
        for s in (
            "[LVIIP]",
            "R[15](PC)=1012F33C",
            "DFAR =00000000",
            "R[1] (A2)=00000000",
            "R[7] (V4)=C2334B54",
            "R[13](SP)=C51D0EF0",
        )
    ):
        raise ValueError("Unexpected fault")
    b = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
    context = 0xC2334B54
    if struct.unpack_from("<I", b, 0x100B1830 - BASE)[0] != context:
        raise ValueError("Different LVIIP context")
    snapshots = {}
    for case, pointers in {
        "missing_context_member": [0, 0, 0],
        "missing_first_link": [0xC0000000, 0, 0],
        "missing_second_link": [0xC0000000, 0xC0000200, 0],
        "valid_chain": [0xC0000000, 0xC0000200, 0xC0000300],
    }.items():
        u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        for addr in [0x1012F000, 0xC2335000, 0xC51D0000, 0xC0000000]:
            u.mem_map(addr, 4096)
        u.mem_write(0x1012F000, bytes(b[0x1012F000 - BASE : 0x10130000 - BASE]))
        for addr, value in zip([context + 0x924, 0xC0000000, 0xC0000204], pointers, strict=True):
            u.mem_write(addr, struct.pack("<I", value))
        u.reg_write(UC_ARM_REG_R7, context)
        u.reg_write(UC_ARM_REG_SP, 0xC51D0EF0)
        try:
            u.emu_start(0x1012F323, 0x1012F33E, count=20)
        except UcError as error:
            if error.errno != UC_ERR_READ_UNMAPPED:
                raise
        snapshots[case] = hex(u.reg_read(UC_ARM_REG_PC))
        if case == "missing_second_link" and u.reg_read(UC_ARM_REG_R1) != 0:
            raise ValueError("Expected NULL R1")
    return {
        "source": WI,
        "observed_pc": "0x1012f33c",
        "slot": hex(context + 0x924),
        "chain": "r7 + 0x924 -> object[0] -> link[1] -> read [r1]",
        "replay_pc": snapshots,
        "frame": sequence(row),
        "lock": row["lock"],
        "pre_rec": not any("key_request" in e for e in tr["events"]),
        "scope": "Only WI instructions and R7/SP are reproduced. Intermediate address contents are synthetic. The origin of the missing pointer remains unknown. No QEMU writes and no USB.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Optional local s174 runs directory")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    report = {
        "lviip": fault_probe(),
        "boot": {
            s: audit(S205 / s / "trace.json")
            for s in ("25-boot-timeout", "25-boot-fault", "25-native/qemu", "40-native")
        },
        "reference": "https://github.com/abaeyens/qemu-expeed/blob/663416a2eebf9ea67c6e4fd3bfe5e05606525975/qemu/expeed6_iip.c#L157-L185",
        "transfer": "IIP dispatch depends on active input and FE virtual timing. Different board. No register settings imported.",
    }
    if args.archive:
        corpus = [
            a for f in sorted(args.archive.glob("*/run-*/trace.json")) if (a := audit(f)) is not None
        ]
        (OUT / "archive.json").write_text(json.dumps(corpus, indent=2))
    (OUT / "probe.json").write_text(json.dumps(report, indent=2))
