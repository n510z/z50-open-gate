"""Package the QEMU kernel and its matching display/input modules from Debian data.tar."""
import gzip
import re
import sys
import tarfile
from pathlib import Path
from pack import ROOT, entry, main

def key(name):
    return Path(name).stem.replace("-", "_")

def build(data):
    main()
    with tarfile.open(data) as tar:
        files = tar.getmembers()
        kernel, = [m for m in files if "/boot/vmlinuz-" in m.name]
        mods = {key(m.name): m for m in files if m.name.endswith(".ko")}
        builtin, = [m for m in files if m.name.endswith("/modules.builtin")]
        builtins = {key(p) for p in tar.extractfile(builtin).read().decode().splitlines()}
        ordered = {}
        def include(name):
            if name in ordered or name in builtins:
                return
            blob = tar.extractfile(mods[name]).read()
            deps = re.search(rb"(?:^|\0)depends=([^\0]*)\0", blob)[1].decode()
            for dep in filter(None, deps.split(",")):
                include(dep.replace("-", "_"))
            ordered[name] = blob
        for name in ("pci_host_generic", "virtio_pci", "virtio_gpu", "virtio_input", "evdev", "virtio_blk", "vfat", "nls_cp437", "exfat", "nls_utf8", "nls_ascii", "nls_iso8859_1"):
            include(name)
        out = ROOT / "out"
        (out / "zImage").write_bytes(tar.extractfile(kernel).read())
        archive = entry("modules", 0o40755, ino=10)
        for i, (name, blob) in enumerate(ordered.items(), 11):
            archive += entry("modules/"+name, 0o100444, blob, i)
        archive += entry("modules/order", 0o100444, "\n".join(ordered).encode(), 11+len(ordered))
        archive += entry("TRAILER!!!", 0)
        base = gzip.decompress((out/"initramfs.cpio.gz").read_bytes())
        (out/"qemu.cpio.gz").write_bytes(gzip.compress(base+archive,mtime=0))
        print("QEMU modules:", ", ".join(ordered))
if __name__ == "__main__":
    build(sys.argv[1])

