"""Compare public M10V profiles and archived WI data. No device access or register writes."""

import json
import re
import struct
import sys
from pathlib import Path

from s190_uhd import BASE, WI, checked

ROOT = Path(__file__).resolve().parents[2]
SDK = ROOT / "mv10/sources/m10v_ca7_rtos/target/cpu_tkernel"
OUT = ROOT / "emulator/reports/s211-evidence"


def main(path):
    img = checked(path, WI)
    profiles = (SDK / "hostfw/user/src/clk.c").read_bytes().decode("latin1")
    rib = re.findall(r"\.rib\s*=\s*FJ_TOP_RIB_CLKSEL_(\w+)", profiles)
    cores = re.findall(r"\.rib_core\s*=\s*FJ_TOP_RIB_CORE_(\d+)", profiles)
    if rib != ["466MHZ"] * 3 + ["OFF"] or cores != ["2"] * 4:
        raise ValueError("M10V clock profile changed")
    archive = (ROOT / "mv10/apps/live/reports/scout-clk.txt").read_text("utf8")
    page = dict(re.findall(r"^page\s+(\w+) = (\w+)", archive, re.MULTILINE))
    if page.get("0x2b20102c") != "0x00000000":
        raise ValueError("Unexpected November capture")
    # Literal pools are only one of many ways to form an address.
    # Hits may also point into data, or be instruction pairs by chance.
    words = (0x1D02102C, 0x2B20102C, 0x04280050, 0x0428102C, 0x04280088, 0x24070000)
    refs = {
        f"{addr:#010x}": [
            hex(BASE + m.start())
            for m in re.finditer(re.escape(struct.pack("<I", addr)), img)
            if m.start() % 4 == 0
        ]
        for addr in words
    }
    names = {
        s: [hex(BASE + m.start()) for m in re.finditer(s.encode(), img, re.IGNORECASE)]
        for s in ("ribery", "ribclk", "rb_bridge", "H264EV1", "H264EV2")
    }
    if "0x102bee28" not in refs["0x24070000"] or "0x102bee20" not in names["H264EV1"]:
        raise ValueError("AVC driver control missing")
    report = {
        "WI": WI,
        "M10V_only": list(zip(rib, cores, strict=True)),
        "archived_word_not_identified": page["0x2b20102c"],
        "aligned_literals_not_xrefs": refs,
        "ascii": names,
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "clock.json").write_text(json.dumps(report, indent=2), "utf8")
    print(report)


if __name__ == "__main__":
    main(
        Path(sys.argv[1])
        if len(sys.argv) == 2
        else ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
    )
