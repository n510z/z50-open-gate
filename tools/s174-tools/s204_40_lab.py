"""Isolated WI 40p recorder-row experiment. No USB, QEMU, or flash image."""

import binascii
import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from s190_uhd import WI, checked, replace
from s204_40 import OUT, ROOT, inventory


def candidate(image):
    inventory(image)
    result = bytearray(image)
    for addr in (0x106459D0, 0x106459EC):
        replace(result, addr, "<IIIHH", (30000, 1001, 0, 1, 15), (40000, 1000, 0, 1, 20))
    result[-2:] = binascii.crc_hqx(result[:-2], 0).to_bytes(2, "big")
    return result


def compare(stock, trial):
    records = []
    for a, b in zip(stock, trial, strict=True):
        if (a["mode"], a["requested_quality"]) != (b["mode"], b["requested_quality"]):
            raise ValueError("Different lab case")
        changed = [k for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k)]
        if b["mode"] != "4k30":
            if changed:
                raise ValueError(f"Unexpected changes in {b['mode']}: {changed}")
            continue
        rate = struct.unpack_from("<II", bytes.fromhex(b["mode_record_hex"]), 4)
        gop = struct.unpack_from("<H", bytes.fromhex(b["encoder_parameters_hex"]), 4)[0]
        if rate != (40000, 1000) or gop != 20:
            raise ValueError(f"Unexpected mode row {rate}, GOP {gop}")
        records.append(
            {
                "quality": b["requested_quality"],
                "rate": rate,
                "encoder_gop_n": gop,
                "changed": changed,
                "verdict": b["verdict"],
            }
        )
    if not records:
        raise ValueError("No 4K30 slot")
    return records


def run():
    source = ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
    trial = candidate(checked(source, WI))
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "row40.lab"
        path.write_bytes(trial)
        for name, file in [("baseline", source), ("row40", path)]:
            output = OUT / (name + ".json")
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "emulator/recording_lab.py",
                    "--firmware",
                    str(file),
                    "--output",
                    str(output),
                ],
                cwd=ROOT / "emulator",
                check=True,
            )
            results.append(json.loads(output.read_bytes())["images"][0]["cases"])
    summary = {
        "stock": WI,
        "candidate": hashlib.sha256(trial).hexdigest(),
        "scope": "Only UHD30 recorder rows and GOP changed. Timing list, sensor, ISP and MOV clocks unmodified. No REC.",
        "cases": compare(*results),
    }
    (OUT / "comparison.json").write_text(json.dumps(summary, indent=2))
    print(summary)


if __name__ == "__main__":
    run()
