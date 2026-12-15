"""S200 lab-only output sizes. Prepare, audit WI bytecode and verify real QEMU files."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from capstone import CS_ARCH_ARM, CS_MODE_THUMB, Cs

from s190_uhd import BASE, FULL_MODES, GUARD_30
from s198_check import verify
from s198_ring import REPORTS, ROOT, run

OUT = Path(os.environ.get("Z50_S200_OUT", REPORTS / "s200-evidence")).resolve()


def load(folder, name):
    return json.loads((folder / (name + ".json")).read_bytes())


def plan(name):
    profile = "lab-" + name
    if profile not in FULL_MODES and profile != GUARD_30:
        raise ValueError(profile)
    folder = OUT / name
    p = run(profile, folder)
    width, height = p["output"]
    if width > 3840:
        data = (folder / "uhd25.lab").read_bytes()
        decoder = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
        edits = {}
        for addr, op, register, value in (
            (0x1012721C, "movw", "r0", width + 144),
            (0x10127222, "movw", "r2", height + 16),
            (0x100B2E42, "movw", "r4", width) if width == 4176 else (0x100B2E42, "cmp.w", "r0", width),
            (0x100B2E5C, "cmp.w", "r0", height),
            (0x100B2F56, "movw", "r6", width) if width == 4176 else (0x100B2F5C, "cmp.w", "r1", width),
        ):
            (ins,) = decoder.disasm(data[addr - BASE : addr - BASE + 4], addr)
            reg, immediate = ins.op_str.split(", #")
            if reg != register or ins.mnemonic != op or int(immediate, 0) != value:
                raise ValueError(f"WI operand mismatch at {addr:#x}")
            edits[hex(addr)] = ins.mnemonic + " " + ins.op_str
        p["instructions"] = edits
    (folder / "plan.json").write_text(json.dumps(p, indent=2))
    subprocess.run(
        [
            sys.executable,
            "-B",
            "emulator/recording_lab.py",
            "--firmware",
            str(folder / "uhd25.lab"),
            "--output",
            str(folder / "recording.json"),
        ],
        cwd=ROOT / "emulator",
        check=True,
    )
    print(name, p["lab_sha256"], p["slots_checked"], flush=True)


def audit(name):
    folder = OUT / name
    p = load(folder, "plan")
    q = folder / "qemu"
    trace = load(q, "trace")
    if trace["uhd25"]["prm_sha256"] != p["prm_sha256"]:
        raise ValueError("Unexpected PRM")
    result = verify(q, p)
    log = (q / "devices.log").read_text(errors="replace")
    crop = [l for l in log.splitlines() if l.startswith("Z50_IIP_CROP ") and "valid=1" in l]
    expected = {
        "T2=4/3",
        "T1=5600/4200",
        f"width={p['isp_row'][4]}",
        f"offX={p['isp_row'][2]}",
        "cycle=16",
    }
    if not crop or any(not expected.issubset(line.split()) for line in crop):
        raise ValueError("Unexpected ISP")
    stream = load(q, "movie")
    mov = q / "fat-001.mov"
    result.update(
        crop=crop[0],
        output=p["output"],
        D08_reads=log.count("Z50_H264_RESTART_READ"),
        input_path=stream["input_path"],
        audio=stream["movies"][0]["audio"],
        preview=stream["previews"],
        sha256=hashlib.sha256(mov.read_bytes()).hexdigest(),
        warnings=list(dict.fromkeys(l for l in log.splitlines() if "width_gt_3840" in l))[:2],
    )
    (folder / "audit.json").write_text(json.dumps(result, indent=2))
    print(
        name, result["decoded"], result["distinct"], result["min_slack"], result["D08_reads"], flush=True
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["plan", "audit"])
    ap.add_argument("names", nargs="+")
    args = ap.parse_args()
    for name in args.names:
        if "lab-" + name not in FULL_MODES and not (args.action == "plan" and "lab-" + name == GUARD_30):
            raise ValueError(name)
        (plan if args.action == "plan" else audit)(name)
