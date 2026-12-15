# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the ext-loader prototype and NKA1 applications with extended metadata (hdr_size 128).

Read-only use of Z:/proshivka/emulator/tools/build_nka.py (the build_btscan.py pattern): the
module is imported, its linker/link() are reused, APPS is extended, and build_app's two-pass
relocation logic is repeated here with a 128-byte header instead of the classic 52.

File layout written by build_app_ext:
    +0    nka_header_t (52 bytes, hdr_size = 128, crc16 over the image only)
    +52   ext block: 'EXT1', u16 size = 76, u16 version = 1,
          u32 flags, u32 app version, char[28] display name, char[32] default argument
    +128  image (code + .data + relocation table), then .bss size recorded in the header

Usage: python build_ext.py --out-dir out [--with-vdlab]
"""
import argparse
import binascii
import hashlib
import json
import struct
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = Path('Z:/proshivka/emulator/tools')
MV10 = Path('Z:/proshivka/mv10/apps')
sys.dont_write_bytecode = True
sys.path.insert(0, str(TOOLS))
import build_nka as nka  # noqa: E402  (read-only import; APPS/CFLAGS are extended below, the project files stay untouched)

# the stubs and the loader include ext_mail.h from this folder
nka.CFLAGS.append(f'-I{HERE}')

MAGIC = nka.MAGIC
HEADER_EXT = nka.HEADER + 'IHHII28s32s'      # 52 + 76 = 128 bytes
assert struct.calcsize(HEADER_EXT) == 128

EXT_MAGIC = 0x31545845
EXT_VERSION = 1
FLAG_RESIDENT, FLAG_BACKGROUND, FLAG_HIDDEN = 0x01, 0x02, 0x04
MODE_PHOTO, MODE_VIDEO, MODE_VIEW = 0x10, 0x20, 0x30

# single source of truth for the state word indices and flags: ext_mail.h
import re as _re  # noqa: E402
for _name, _value in _re.findall(r'#define\s+(EXT_W_\w+|EXT_FLAG_\w+|EXT_MODE_\w+)\s+(\d+)u?',
                                 (HERE/'ext_mail.h').read_text(encoding='ascii')):
    globals()[_name] = int(_value)

# name -> (sources, entry, task name, display name, flags, default argument, app version)
APPS_EXT = {
    'helloext': (nka.NKA/'hello.c', 'hello_main', 'HELLO', 'Hello demo', 0, 'WORLD', 1),
    'appa': (HERE/'app_a.c', 'app_a_main', 'EXTAPPA', 'A demo stub', 0, 'ONE', 1),
    'appb': (HERE/'app_b.c', 'app_b_main', 'EXTAPPB', 'B lut engine', FLAG_RESIDENT | MODE_VIDEO, 'TWO', 1),
}
VDLAB = (MV10/'vdlab/vdlab.c', 'vdlab_main', 'VDLAB', 'VDLAB video lab', FLAG_RESIDENT | MODE_VIDEO, '', 28)


def _ascii_field(value, cap, what):
    raw = value.encode('ascii')
    if len(raw) >= cap or not all(32 <= b <= 126 for b in raw):
        raise ValueError(f'{what} {value!r}: printable ASCII, at most {cap - 1} bytes')
    return raw


def build_app_ext(spec, out=None):
    """-> (file bytes with the 128-byte header, info dict). Optionally writes to `out`."""
    sources, entry, task, disp, flags, defarg, version = spec
    paths = [sources] if isinstance(sources, Path) else list(sources)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        count = len(nka.link(paths, nka.APP_LD, dict(RELOC_BYTES=0), entry, work, 'pass1').relocations())
        elf = nka.link(paths, nka.APP_LD, dict(RELOC_BYTES=4 * count), entry, work, 'pass2')
    sites = elf.relocations()
    text, data = elf.section('.text'), elf.section('.data')
    if len(sites) != count or text['addr'] != 0:
        raise ValueError('relocation count changed between passes')
    image = bytearray(elf.symbols['__image_end'])
    image[:text['size']] = elf.bytes('.text')
    if data is not None and data['size']:
        image[data['addr']:data['addr'] + data['size']] = elf.bytes('.data')
    if any(s & 3 or s > len(image) - 4 for s in sites):
        raise ValueError('relocation site outside the image or unaligned')
    reloc_off = len(image)
    image += struct.pack(f'<{count}I', *sites)
    bss = elf.symbols['__bss_end'] - len(image)
    if bss < 0 or len(image) & 3:
        raise ValueError('layout')
    header = struct.pack(HEADER_EXT, MAGIC, 128, 1, len(image), bss, elf.symbols[entry], reloc_off, count,
                         0x4000, 0x26, binascii.crc_hqx(bytes(image), 0), task.encode('ascii'),
                         EXT_MAGIC, 76, EXT_VERSION, flags, version,
                         _ascii_field(disp, 28, 'display name').ljust(28, b'\0'),
                         _ascii_field(defarg, 32, 'default argument').ljust(32, b'\0'))
    blob = header + bytes(image)
    info = dict(image=len(image), bss=bss, entry=hex(elf.symbols[entry]), relocations=count,
                disp=disp, flags=hex(flags), defarg=defarg)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(blob)                               # bench scratch dir, overwrite is fine
        info['file'] = str(out)
    return blob, info


LOADER_BASE = 0x00800000      # prototype link address of the loader blob (bench-only [Г])
EXT_STATE = 0xd0395ef0        # 16 state words, next to the S138 block 0xd0395ee0..eec [Г]
LOADER_SYMBOLS = ('ext_scan', 'ext_spawn', 'ext_send', 'ext_stop', 'ext_run', 'ext_count', 'ext_name', 'ext_flags')


def build_loader_ext(base=LOADER_BASE, state=EXT_STATE):
    """-> (code bytes linked at base, {symbol: address with the Thumb bit}); no .data/.bss allowed."""
    with tempfile.TemporaryDirectory() as folder:
        elf = nka.link([HERE/'ext_loader.c', HERE/'ext_manifest.c'], nka.LOADER_LD, dict(BASE=hex(base)), 'ext_menu',
                       Path(folder), 'extloader', defines=[f'EXT_STATE={state:#x}u'])
    for name in ('.data', '.bss'):
        s = elf.section(name)
        if s is not None and s['size']:
            raise ValueError(f'ext loader has {name}: the EG image is read-only')
    text = elf.section('.text')
    if text['addr'] != base:
        raise ValueError('loader base')
    return elf.bytes('.text'), {k: elf.symbols[k] for k in LOADER_SYMBOLS}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out-dir', type=Path, default=HERE/'out')
    p.add_argument('--with-vdlab', action='store_true', help='also build a metadata copy of vdlab.c')
    a = p.parse_args()
    apps = dict(APPS_EXT)
    if a.with_vdlab:
        apps['vdlabext'] = VDLAB
    report = {}
    for name, out_name in (('helloext', 'HELLO.NKA'), ('appa', 'AA.NKA'), ('appb', 'BB.NKA'), ('vdlabext', 'VDLAB.NKA')):
        if name not in apps:
            continue
        blob, info = build_app_ext(apps[name], a.out_dir/out_name)
        report[out_name] = dict(bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest(), **info)
    code, symbols = build_loader_ext()
    report['extloader'] = dict(bytes=len(code), base=hex(LOADER_BASE), state=hex(EXT_STATE),
                               **{k: hex(v) for k, v in symbols.items()})
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
