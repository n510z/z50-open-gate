"""Package the GEVG DMA allocation probe on top of the camera-tested desktop."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sapp"))
from build_sapp_linux import build_bootstrap, build_stage2


def build(base, kernel, out):
    names = {"zImage": "ZIMAGE", "dtb": "Z50.DTB", "initramfs": "INITRD.GZ"}
    specs = json.loads((base / "manifest.json").read_text())["card_root"]
    addresses = {"zImage": 0x80008000, "dtb": 0xa8000000, "initramfs": 0xa8100000}
    files = {n: (base/n).read_bytes() for n in (*names.values(), "LNXSTG.BIN", "SAPP.BIN")}

    def digest(data):
        return hashlib.sha256(data).hexdigest()

    def stage():
        images = {k: (addresses[k], files[name]) for k, name in names.items()}
        return build_stage2(images, powerup="stocknopd", full_ddr=True, direct_image=True,
                            raw_digest=digest(files["ZIMAGE"]))

    for name, data in files.items():
        if specs[name] != {"bytes": len(data), "sha256": digest(data)}:
            raise ValueError(f"Base manifest mismatch: {name}")
    original = stage()
    if original != files["LNXSTG.BIN"] or build_bootstrap(original) != files["SAPP.BIN"]:
        raise ValueError("Cannot reproduce the running loader")
    raw = kernel.read_bytes()
    if not all(s in raw for s in (b"nikon,z50-gevg\0", b"output drain", b"cpu_readback=ok submitted=")):
        raise ValueError("Unexpected kernel configuration")
    src = (base / "board.dts").read_text()
    dtc = ROOT / "buildenv/temp-tools/z50-dtc-181/mingw64/bin/dtc.exe"

    def compile_tree(source):
        # MinGW dtc's stdout translates LF bytes in a binary DTB on Windows.
        with tempfile.TemporaryDirectory() as directory:
            dtb = Path(directory) / "board.dtb"
            subprocess.run([dtc, "-q", "-I", "dts", "-O", "dtb", "-o", dtb, "-"],
                           input=source.encode("ascii"), check=True)
            return dtb.read_bytes()

    if compile_tree(src) != files["Z50.DTB"]:
        raise ValueError("Source differs from the camera device tree")
    if 'compatible = "nikon,z50-gevg"' not in src:
        src += """
&{/reserved-memory} {
    gevg_pool: gevg-dma-pool {
        compatible = "shared-dma-pool";
        no-map;
        size = <0x800000>;
        alignment = <0x800000>;
        alloc-ranges = <0xcd000000 0x800000>;
    };
};
&{/} {
    graphics@20180000 {
        compatible = "nikon,z50-gevg";
        reg = <0x20180000 0x1600>;
        memory-region = <&gevg_pool>;
    };
};
"""
    if b"stock-mask-after-lcd\0" in raw:
        old = 'reg = <0x20180000 0x1600>;'
        new = ('reg = <0x20180000 0x1600>, <0x04281000 0x244>, <0x04280084 4>;\n'
               '        reg-names = "engine", "resources", "clock-stop";')
        if src.count(old) != 1:
            raise ValueError("Unexpected GEVG register map in base")
        src = src.replace(old, new)
    files["ZIMAGE"] = raw
    files["Z50.DTB"] = compile_tree(src)
    files["LNXSTG.BIN"] = stage()
    files["SAPP.BIN"] = build_bootstrap(files["LNXSTG.BIN"])
    out.mkdir(parents=True, exist_ok=True)
    (out / "board.dts").write_text(src, encoding="ascii")
    for name, data in files.items():
        (out/name).write_bytes(data)
    result = {n: {"bytes": len(data), "sha256": digest(data)} for n, data in files.items()}
    (out/"manifest.json").write_text(json.dumps({"card_root": result}, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("base", "kernel", "out"):
        p.add_argument(key, type=Path)
    args = p.parse_args()
    build(args.base, args.kernel, args.out)
