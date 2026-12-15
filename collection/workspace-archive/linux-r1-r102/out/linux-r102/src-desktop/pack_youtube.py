"""Build the camera's Python 3.11 zip from the verified yt-dlp wheel."""
import hashlib
import importlib.util
import marshal
from pathlib import Path
import sys
import zipfile


def pack(wheel, target):
    if sys.version_info[:2] != (3, 11):
        raise ValueError("the desktop runs CPython 3.11")
    if hashlib.sha256(wheel.read_bytes()).hexdigest() != "e9188e0c559905f7ee05acc1ba0b6fb3f310e7565bf6dea5f62b5300e0775e35":
        raise ValueError("unexpected yt-dlp wheel")
    with zipfile.ZipFile(wheel) as source, zipfile.ZipFile(target, "w") as bundle:
        for name in source.namelist():
            data = source.read(name)
            bundle.writestr(source.getinfo(name), data)
            if name.endswith(".py") and name.startswith("yt_dlp/"):
                code = compile(data, name, "exec", dont_inherit=True, optimize=0)
                # PEP 552 unchecked-hash bytecode. The camera verifies the whole zip.
                pyc = importlib.util.MAGIC_NUMBER + (1).to_bytes(4, "little") + importlib.util.source_hash(data) + marshal.dumps(code)
                info = zipfile.ZipInfo(name + "c", source.getinfo(name).date_time)
                bundle.writestr(info, pyc, compress_type=zipfile.ZIP_DEFLATED, compresslevel=1)


if __name__ == "__main__":
    pack(Path(sys.argv[1]), Path(sys.argv[2]))
