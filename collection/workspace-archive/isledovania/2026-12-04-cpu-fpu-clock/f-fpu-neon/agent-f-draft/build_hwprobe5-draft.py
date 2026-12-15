"""Build HWPROBE 5 (FPU/NEON final probe, hwprobe5.c in this folder) with the project's NKA builder
(read-only use of Z:/proshivka/emulator/tools/build_nka.py, same as apps/build_hwprobe.py; the original
files are not modified). The NKA1 header is 52 bytes; the loader on the camera wants the file named
SNAKE.NKA.
Usage: python build_hwprobe5.py [output]   (default: ./out/SNAKE.NKA)"""
import hashlib, json, struct, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, 'Z:/proshivka/emulator/tools')
import build_nka
build_nka.APPS['hwprobe5'] = ([HERE / 'hwprobe5.c'], 'hwprobe_main', 'HWPROBE')
data, info = build_nka.build_app('hwprobe5')
magic, hdr, ver = struct.unpack_from('<IHH', data, 0)
assert magic == 0x31414B4E and hdr == 52 and ver == 1, (hex(magic), hdr, ver)   # NKA1, 52-byte header
out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'out/SNAKE.NKA'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(data)
print(json.dumps(dict(file=str(out), bytes=len(data), header=hdr, sha256=hashlib.sha256(data).hexdigest(), **info)))
