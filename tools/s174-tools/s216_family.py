"""Cross-check public D6 and Z7 II artifacts with actual Z50 WI observations."""

import csv
import gzip
import hashlib
import json
import re
from pathlib import Path
from struct import unpack_from

from s216_analyze import OUT, require
from s216_jobs import IIP_DIAGNOSTIC

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "mv10/sources"


def matches():
    d6file = SOURCES / "iampaulc_nikon-d6-firmware-tools/decompiled/eg1340_017100.c.gz"
    gh = d6file.read_bytes()
    digest = hashlib.sha256(gh).hexdigest()
    require(
        digest == "c81b89527c20a66cdfd0ae27f99f5ddd4e4cea5ac1df61cc5c2346c000516af4",
        "changed D6 source",
    )
    c = gzip.decompress(gh).decode(errors="replace")
    dump = c.split("// === FUN_00249f76 @", 1)[1].split("// === ", 1)[0]
    require("IIP_txt" in dump and "iip_05d_ycc" in dump, "D6 IIP diagnostic")
    z7file = SOURCES / "LORDHanashiro_nikon-z7ii-research/indexes/nodes.csv"
    with z7file.open(encoding="utf8") as f:
        regs = {
            r["address"]: r["id"]
            for r in csv.DictReader(f)
            if r["component"] == "MAS"
            and r["address"].lower()
            in {
                f"0x24070{offset}"
                for offset in ("438", "440", "480", "c28", "c30", "e00", "e48")
            }
        }
    require(len(regs) == 7, "Z7 II MAS dataset")
    traces = {}
    for name in ("base", "fast", "grid20"):
        log = (OUT / name / "devices.log").read_text(errors="replace")
        traces[name] = {
            k: len(
                re.findall(
                    r"^Z50_CAPTURE_OBSERVE [RW] " + k + r" .*rejected=0",
                    log,
                    re.MULTILINE,
                )
            )
            for k in regs
        }
    images = {}
    for p in [
        ROOT / "mv10/apps/out/usbw/EG1630WI.BIN",
        ROOT / "emulator/firmware/extracted/z50-eg-stock.bin",
    ]:
        data = p.read_bytes()
        require(
            data[0xB33EC:0xB33F0] == bytes.fromhex("c34f683f"),
            "unexpected R7 literal load/sub",
        )
        addr = unpack_from("<I", data, 0xB36FC)[0] - 0x68
        require(
            addr == IIP_DIAGNOSTIC and data[0xB3710:0xB371B] == b"iip%05d.ycc",
            "changed IIP diagnostic",
        )
        images[p.name] = {
            "sha256": hashlib.sha256(data).hexdigest(),
            "diagnostic_address": hex(addr),
        }
    return {
        "d6": {
            "source_gzip_sha256": digest,
            "function_markers": len(re.findall("^// === ", c, re.MULTILINE)),
            "actlr_masks": c.count(
                "coproc_moveto_Auxiliary_Control(uVar1 & 0xffff9fff | 0x40)"
            ),
            "diagnostic_function": "FUN_00249f76",
        },
        "Z7II_MAS": regs,
        "Z50_observations": traces,
        "Z50_images": images,
    }


def probe(folder):
    from s215_trace import decoded
    from s216_analyze import analyze

    t = json.loads((folder / "trace.json").read_bytes())
    m = json.loads((folder / "movie.json").read_bytes())
    obs = [
        e
        for e in t["events"]
        if e.get("iip_diagnostic") is not None and e.get("recorder_irqs")
    ]
    require(
        obs and t["grid_jobs"] and t["uhd25"]["grid20"]["limit"] == 20, "no diagnostic"
    )
    require(t["provenance"]["device_options"]["Z50_IIP_REC_HOLD"] == "1", "not control")
    fields = [e["iip_diagnostic"] for e in obs]
    return {
        "samples": len(fields),
        "unique": len({tuple(f.values()) for f in fields}),
        "first": fields[0],
        "nonzero": sum(any(f.values()) for f in fields),
        "pitch_match": sum(
            f["LineBytesY"] == 4320 and f["LineBytesC"] == 4320 for f in fields
        ),
        "stop_irq": m.get("stop_irq"),
        "photo_exit": m.get("photo_exit", {}).get("confirmed"),
        "cycle": m.get("cycle"),
        "movie": decoded(folder / "fat-001.mov"),
        "fifo_counts": analyze(t["events"])["counts"],
    }


if __name__ == "__main__":
    data = matches()
    if (OUT / "diagnostic/trace.json").is_file():
        data["diagnostic"] = probe(OUT / "diagnostic")
    (OUT / "family.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
