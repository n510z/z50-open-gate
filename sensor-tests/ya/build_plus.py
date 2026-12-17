# SPDX-License-Identifier: GPL-3.0-or-later
"""Two-pass builder for the Z50 YA SENSOR PLUS test, adapted from tools/build_nka.py."""
import binascii, hashlib, shutil, struct, subprocess, tempfile
from pathlib import Path
TOOLS = Path(__file__).resolve().parent
NKA = TOOLS
CFLAGS = ['-mcpu=cortex-a7', '-mthumb', '-mfloat-abi=soft', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib',
          '-fno-pic', '-fno-common', '-ffunction-sections', '-fdata-sections', '-Wall', '-Wextra', '-Werror',
          '-Wno-unused-function', f'-I{NKA}']
APPS = {"plus": ([TOOLS/"plus.c"], "sensor_main", "SNSPLUS", ["-mno-unaligned-access"])}
MAGIC, HEADER = 0x31414b4e, '<IHHIIIIIIHH16s'
ABSOLUTE = {2, 38}                                           # R_ARM_ABS32, R_ARM_TARGET1
RELATIVE = {0, 3, 10, 25, 28, 29, 30, 40, 42, 51, 102, 103}  # NONE, REL32, THM_CALL, BASE_PREL, CALL, JUMP24, THM_JUMP24, V4BX, PREL31, THM_JUMP19, THM_JUMP11, THM_JUMP8

APP_LD = '''SECTIONS {
  . = 0;
  .text : { *(.text*) *(.rodata*) }
  .data : { *(.data*) }
  . = ALIGN(4);
  __image_end = .;
  . = . + RELOC_BYTES;
  .bss (NOLOAD) : { *(.bss*) *(COMMON) }
  . = ALIGN(4);
  __bss_end = .;
  /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.ARM.attributes) *(.note*) }
}
'''

def tool(name):
    t = shutil.which("arm-none-eabi-" + name)
    if not t:
        raise SystemExit("Install Arm GNU Toolchain and add bin to PATH")
    return t

def run(command):
    r = subprocess.run(command, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{' '.join(map(str, command))}\n{r.stdout}{r.stderr}")


class Elf:
    def __init__(self, path):
        d = self.data = Path(path).read_bytes()
        if d[:6] != b'\x7fELF\x01\x01':
            raise ValueError('ELF32 little-endian expected')
        shoff, = struct.unpack_from('<I', d, 0x20)
        shentsize, shnum, shstrndx = struct.unpack_from('<3H', d, 0x2e)
        raw = [struct.unpack_from('<10I', d, shoff + i*shentsize) for i in range(shnum)]
        strings = raw[shstrndx]
        name = lambda at, table: d[table[4] + at:d.index(b'\0', table[4] + at)].decode()  # noqa: E731
        self.sections = [dict(name=name(s[0], strings), type=s[1], flags=s[2], addr=s[3], offset=s[4], size=s[5],
                              link=s[6], info=s[7]) for s in raw]
        self.symbols = {}
        for s in self.sections:
            if s['type'] == 2:                               # SHT_SYMTAB
                table = raw[s['link']]
                for at in range(s['offset'], s['offset'] + s['size'], 16):
                    n, value, _, _, _, _ = struct.unpack_from('<IIIBBH', d, at)
                    if n:
                        self.symbols[name(n, table)] = value

    def section(self, name):
        return next((s for s in self.sections if s['name'] == name), None)

    def bytes(self, name):
        s = self.section(name)
        return b'' if s is None or s['type'] == 8 else self.data[s['offset']:s['offset'] + s['size']]

    def relocations(self):
        """Addresses of absolute 32-bit relocation sites in allocated sections."""
        sites = []
        for s in self.sections:
            if s['type'] != 9 or not self.sections[s['info']]['flags'] & 2:   # SHT_REL of an SHF_ALLOC section
                continue
            for at in range(s['offset'], s['offset'] + s['size'], 8):
                offset, info = struct.unpack_from('<II', self.data, at)
                kind = info & 0xff
                if kind in ABSOLUTE:
                    sites.append(offset)
                elif kind not in RELATIVE:
                    raise ValueError(f"relocation type {kind} at {offset:#x} in {s['name']} is not supported")
        return sorted(sites)


def link(sources, script, symbols, entry, work, name, defines=(), flags=()):
    (work/f'{name}.ld').write_text(script, encoding='ascii')
    elf = work/f'{name}.elf'
    run([tool('gcc'), *CFLAGS, *flags, *[f'-D{d}' for d in defines], '-mword-relocations',
         '-T', str(work/f'{name}.ld'), '-Wl,-q', '-Wl,--gc-sections', f'-Wl,-e,{entry}',
         *[f'-Wl,--defsym={k}={v}' for k, v in symbols.items()], '-o', str(elf), *map(str, sources)])
    return Elf(elf)


def build_app(app):
    sources, entry, task, *flags = APPS[app]
    flags = flags[0] if flags else ()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        count = len(link(sources, APP_LD, dict(RELOC_BYTES=0), entry, work, 'pass1', flags=flags).relocations())
        elf = link(sources, APP_LD, dict(RELOC_BYTES=4*count), entry, work, 'pass2', flags=flags)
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
    header = struct.pack(HEADER, MAGIC, struct.calcsize(HEADER), 1, len(image), bss, elf.symbols[entry], reloc_off, count,
                         0x4000, 0x26, binascii.crc_hqx(bytes(image), 0), task.encode('ascii'))
    return header + bytes(image), dict(image=len(image), bss=bss, entry=hex(elf.symbols[entry]), relocations=count)



if __name__ == "__main__":
    blob, info = build_app("plus")
    digest = hashlib.sha256(blob).hexdigest()
    if digest != "e5ef54f37dc456c6fafef6d24c24cb44aa4e4f4a60cc6e94a9a224ace1b3e9bf":
        raise SystemExit("Compiler output differs from the tested app: " + digest)
    print("PASS SENSOR PLUS", digest, info)
