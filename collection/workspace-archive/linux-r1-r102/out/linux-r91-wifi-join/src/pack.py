"""Build the standalone Linux initramfs (newc, reproducible gzip)."""
import gzip
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def entry(name, mode, content=b"", ino=1, major=0, minor=0):
    name = name.encode() + b"\0"
    fields = (ino, mode, 0, 0, 1, 0, len(content), 0, 0, major, minor, len(name), 0)
    head = b"070701" + b"".join(f"{n:08x}".encode() for n in fields) + name
    return head + bytes(-len(head) % 4) + content + bytes(-len(content) % 4)

def main():
    app = (ROOT / "out/z50-gui").read_bytes()
    if app[:6] != b"\x7fELF\x01\x01" or struct.unpack_from("<H", app, 18)[0] != 40:
        raise ValueError("expected 32-bit little-endian ARM ELF")
    archive = b"".join(entry(d, 0o40755, ino=i) for i,d in enumerate(("dev","proc","sys"),1))
    archive += entry("dev/console", 0o20600, ino=4, major=5, minor=1)
    archive += entry("init", 0o100755, app, 5) + entry("TRAILER!!!", 0, ino=6)
    (ROOT / "out/initramfs.cpio.gz").write_bytes(gzip.compress(archive, mtime=0))

if __name__ == "__main__":
    main()
