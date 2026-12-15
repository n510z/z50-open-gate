"""Build the R102 SD boot files for a decoder DMA reservation test."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sapp"))
from build_sapp_linux import build_bootstrap, build_stage2, load_bundle


def build(base, output, linux_image=None):
    images, metadata = load_bundle(base / "release")
    raw = (base / "ZIMAGE").read_bytes()
    digest = metadata["direct_kernel"]["Image_sha256"]
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Unexpected kernel")
    kernel_address = next(low for name, low, _ in metadata["regions_end_exclusive"] if name == "kernel")
    images["zImage"] = kernel_address, raw

    def stage():
        return build_stage2(images, powerup="stocknopd", full_ddr=True, direct_image=True, raw_digest=digest)

    original = stage()
    if original != (base / "LNXSTG.BIN").read_bytes() or build_bootstrap(original) != (base / "SAPP.BIN").read_bytes():
        raise ValueError("Could not reproduce the original boot chain")
    if linux_image:
        raw = linux_image.read_bytes()
        end = next(high for name, _, high in metadata["regions_end_exclusive"] if name == "kernel")
        if len(raw) > end - kernel_address or b"nikon,z50-h264\0" not in raw:
            raise ValueError("The decoder kernel is too large or lacks the board driver")
        images["zImage"] = kernel_address, raw
        digest = hashlib.sha256(raw).hexdigest()

    # On the 0xc0000000 upper-only fallback this window does not exist. Let
    # memblock reject the allocation there instead of claiming absent RAM.
    pool_base, pool_size = 0xa9000000, 0x14000000
    for name, low, high in metadata["regions_end_exclusive"]:
        if low < pool_base + pool_size and pool_base < high:
            raise ValueError(f"DMA pool overlaps {name}")
    src = (base / "release/board.dts").read_text()
    anchor = "reserved-memory { #address-cells=<1>; #size-cells=<1>; ranges;"
    if src.count(anchor) != 1:
        raise ValueError("Missing reserved-memory parent")
    src = src.replace(anchor, anchor + f"""
        h264_pool: h264-dma-pool {{
            compatible = "shared-dma-pool";
            no-map;
            size = <{pool_size:#x}>;
            alignment = <0x100000>;
            alloc-ranges = <{pool_base:#x} {pool_size:#x}>;
        }};
    """)
    end = src.rindex("};")
    src = src[:end] + """    video-codec@24070000 {
        compatible = "nikon,z50-h264";
        reg = <0x24070000 0x1000>, <0x04287000 0x1c>,
              <0x04281000 0x244>, <0x04280080 4>;
        reg-names = "codec", "pmu", "resources", "clock-stop";
        interrupts = <0 78 4>;
        memory-region = <&h264_pool>;
    };
""" + src[end:]
    output.mkdir(parents=True, exist_ok=True)
    dts, dtb = output / "board.dts", output / "Z50.DTB"
    dts.write_text(src, encoding="ascii")
    dtc = ROOT / "buildenv/temp-tools/z50-dtc-181/mingw64/bin/dtc.exe"
    subprocess.run([dtc, "-I", "dts", "-O", "dtb", "-o", dtb, dts], check=True)
    images["dtb"] = images["dtb"][0], dtb.read_bytes()
    updated = stage()
    files = {"LNXSTG.BIN": updated, "SAPP.BIN": build_bootstrap(updated), "Z50.DTB": images["dtb"][1]}
    if linux_image:
        files.update({"ZIMAGE": raw, "INITRD.GZ": images["initramfs"][1]})
    for name, data in files.items():
        (output / name).write_bytes(data)
    if linux_image:
        manifest = {name: {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
                    for name, data in files.items()}
        (output / "manifest.json").write_text(json.dumps({"card_root": manifest}, indent=2))
    print(json.dumps({name: hashlib.sha256(data).hexdigest() for name, data in files.items()}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--linux-image", type=Path)
    args = parser.parse_args()
    build(args.base, args.output, args.linux_image)
