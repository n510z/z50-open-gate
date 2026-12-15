"""Assemble a soft-float Wi-Fi userspace from Debian's signed armel repository.

Requires gpgv, the Debian archive keyring, and pyelftools on the build host.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import lzma
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tarfile
from urllib.request import urlopen

from elftools.elf.elffile import ELFFile


MIRROR = "https://deb.debian.org/debian/"
INDEX = "main/binary-armel/Packages.xz"
PACKAGES = """busybox-static iw wpasupplicant libc6 libdbus-1-3 libnl-3-200
libnl-genl-3-200 libnl-route-3-200 libpcsclite1 libreadline8 libssl3 libsystemd0
libcap2 libgcrypt20 liblz4-1 liblzma5 libzstd1 libgpg-error0 libtinfo6 libgcc-s1 libatomic1""".split()


def download(url):
    with urlopen(url, timeout=60) as r:
        return r.read()


def verified(data, digest):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA256 mismatch (expected {digest})")
    return data


def deb_payload(data):
    if data[:8] != b"!<arch>\n":
        raise ValueError("invalid Debian ar archive")
    pos = 8
    while pos + 60 <= len(data):
        name = data[pos:pos+16].strip().rstrip(b"/")
        size = int(data[pos+48:pos+58])
        pos += 60
        if name.startswith(b"data.tar."):
            return tarfile.open(fileobj=io.BytesIO(data[pos:pos+size]), mode="r:*")
        pos += size + size % 2
    raise ValueError("missing Debian package payload")


def build(cache, output, keyring, gpgv, regulatory):
    cache.mkdir(parents=True, exist_ok=True)
    release = download(MIRROR + "dists/bookworm/InRelease")
    (cache/"InRelease").write_bytes(release)
    shutil.copyfile(keyring, cache/"archive.gpg")
    subprocess.run([gpgv, "--keyring", "./archive.gpg", "./InRelease"], cwd=cache, check=True)
    match = re.search(rb"^ ([a-f0-9]{64}) +\d+ "+re.escape(INDEX.encode())+rb"$", release, re.M)
    if not match:
        raise ValueError("armel index checksum missing")
    index = verified(download(MIRROR + "dists/bookworm/" + INDEX), match[1].decode())
    packages = {}
    for block in lzma.decompress(index).decode().split("\n\n"):
        if block.partition("\n")[0].removeprefix("Package: ") in PACKAGES:
            fields = dict(line.split(": ", 1) for line in block.splitlines() if line and line[0] != " " and ": " in line)
            packages[fields["Package"]] = fields

    def get(name):
        info = packages[name]
        path = cache/Path(info["Filename"]).name
        if not path.exists():
            path.write_bytes(verified(download(MIRROR+info["Filename"]),info["SHA256"]))
        return verified(path.read_bytes(), info["SHA256"])

    elf_files = {}
    with ThreadPoolExecutor(6) as pool:
        for data in pool.map(get, PACKAGES):
            with deb_payload(data) as tar:
                for f in tar:
                    if not f.isfile():
                        continue
                    base = PurePosixPath(f.name).name
                    if base not in {"iw","wpa_supplicant","wpa_cli","busybox"} and ".so" not in base:
                        continue
                    blob = tar.extractfile(f).read()
                    if blob[:4] != b"\x7fELF":
                        continue
                    elf = ELFFile(io.BytesIO(blob))
                    if elf.header.e_machine != "EM_ARM" or elf.header.e_flags & 0x400:
                        raise ValueError(f"unexpected ARM ABI: {base}")
                    dynamic = elf.get_section_by_name(".dynamic")
                    sonames = [t.soname for t in dynamic.iter_tags("DT_SONAME")] if dynamic else []
                    needed = [t.needed for t in dynamic.iter_tags("DT_NEEDED")] if dynamic else []
                    for n in [base]+sonames:
                        elf_files[n] = (blob, needed)
    files = {}

    def collect(path):
        if path in files:
            return
        blob, needed = elf_files[PurePosixPath(path).name]
        files[path] = blob
        for name in needed:
            collect("lib/"+name)

    for path in ("bin/busybox","usr/sbin/iw","sbin/wpa_supplicant","sbin/wpa_cli","lib/ld-linux.so.3"):
        collect(path)
    with tarfile.open(regulatory) as tar:
        for f in tar:
            path = f.name.removeprefix("./")
            if path in ("lib/firmware/regulatory.db","lib/firmware/regulatory.db.p7s"):
                files[path] = tar.extractfile(f).read()
    if "lib/firmware/regulatory.db.p7s" not in files:
        raise ValueError("missing regulatory database signature")
    with tarfile.open(output,"w") as tar:
        for name,blob in sorted(files.items()):
            f=tarfile.TarInfo(name)
            f.mode=0o755
            f.size=len(blob)
            tar.addfile(f,io.BytesIO(blob))
    print(output, output.stat().st_size, hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("cache","output","keyring","regulatory"):
        parser.add_argument(arg,type=Path)
    parser.add_argument("--gpgv",default="gpgv")
    args=parser.parse_args()
    build(args.cache.resolve(),args.output,args.keyring,args.gpgv,args.regulatory)
