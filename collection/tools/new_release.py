"""Lay out a new release folder with checksums and a README from templates/.

  py tools/new_release.py firmware XN --bin out/EG1630XN.BIN --card XN-card.zip [--update XM-to-XN.zip]
                                      [--manifest out/EG1630XN.json] [--parent XM] [--title "..."] [--camera-verified]
  py tools/new_release.py linux-update RETRO4 --base 33B2 --zip Z50-RETRO4-from-33B2.zip [--sources RETRO4-sources.zip]
                                      [--log QEMU-*.log ...] [--tag "[QEMU]"]
  py tools/new_release.py addons LUT-PACK-2 --src <folder with card files> --builds "WP…XN" [--tag "[QEMU]"]
  py tools/new_release.py emulator --stages "S240–S245" [--qemu-version 10.2.4]   (after copying the new build into
                                      releases/emulator-windows: refreshes QEMU-SHA256.txt, adds a CHANGES-RU.md entry)

Every command refuses to overwrite an existing release folder and prints what to do next
(README/TIMELINE rows, tools/release_sha.py, gen_docs_index.py, check_links.py).
Never put stock Nikon firmware, ROMs or personal files into a release.
"""
import argparse
import binascii
import datetime
import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
G = Path(__file__).resolve().parents[1]
TPL = G / 'templates'
REL = G / 'releases'
TODAY = datetime.date.today()
FORBIDDEN = re.compile(r'(^|/)(Z_\d+_\d+\.bin|eg1630_\d+\.bi|key\.json|z50-eg-stock.*|wpa_supplicant.*|BTSTORE.*|'
                       r'.*\.(sfc|smc|gen|sms|smd|gba|iso)$)', re.I)       # our own .NES apps are allowed


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fsha(p):
    return sha(Path(p).read_bytes())


def fill(name, values):
    t = (TPL / name).read_text(encoding='utf-8')
    for k, v in values.items():
        t = t.replace('{{' + k + '}}', v)
    return t


def new_folder(path):
    if path.exists():
        sys.exit(f'{path} exists - choose another name (old releases are never overwritten)')
    path.mkdir(parents=True)
    return path


def check_names(names):
    bad = [n for n in names if FORBIDDEN.search(n)]
    if bad:
        sys.exit(f'refusing forbidden files (stock firmware / ROM / personal): {bad}')


def zip_rows(z):
    with zipfile.ZipFile(z) as f:
        names = [n for n in f.namelist() if not n.endswith('/')]
        return {n: sha(f.read(n)) for n in names}


def cmd_firmware(a):
    rev = a.rev.upper()
    b = Path(a.bin).read_bytes()
    if binascii.crc_hqx(b, 0) != 0:
        sys.exit(f'{a.bin}: CRC16 invalid')
    card = zip_rows(a.card)
    check_names(card)
    bins = [n for n in card if re.fullmatch(r'EG1630\w\w\.BIN', Path(n).name, re.I)]
    if len(bins) != 1 or card[bins[0]] != sha(b):
        sys.exit(f'{a.card} must hold exactly one EG1630*.BIN equal to {a.bin} (found {bins})')
    d = new_folder(REL / 'firmware' / f'EG1630{rev}')
    shutil.copy2(a.bin, d / f'EG1630{rev}.BIN')
    if a.manifest:
        shutil.copy2(a.manifest, d / f'EG1630{rev}.json')
    archives = {}
    for z in [a.card] + ([a.update] if a.update else []):
        shutil.copy2(z, d / Path(z).name)
        archives[Path(z).name] = dict(count=len(zip_rows(z)), sha256=fsha(z))
    rel = dict(revision=rev, camera_verified=bool(a.camera_verified), crc16=0, files=card, archives=archives)
    (d / 'release.json').write_text(json.dumps(rel, indent=2), encoding='utf-8')
    rows = '\n'.join(f'| `{k}` | `{v["sha256"]}` |' for k, v in archives.items())
    (d / 'README-RU.md').write_text(fill('FIRMWARE-RELEASE-RU.md', dict(
        REV=rev, TITLE=a.title or 'описание', DATE=TODAY.strftime('%d.%m.%Y'), PARENT=a.parent or '—',
        CAMERA='проверена' if a.camera_verified else 'не проверена', BIN_SHA=sha(b), ARCHIVE_ROWS=rows)), encoding='utf-8')
    print(f'{d.relative_to(G)}: BIN + {len(archives)} archives, release.json ({len(card)} card files), README-RU.md')
    print('next: z50fw.py add (if not yet), README "Builds" + releases/README rows, TIMELINE, '
          'py tools/release_sha.py, py tools/check_links.py')


def next_update_number():
    nums = [int(m.group(1)) for p in (REL / 'linux' / 'updates').iterdir() if (m := re.match(r'(\d\d)-', p.name))]
    return max(nums, default=0) + 1


VERIFY = r'''param([Parameter(Mandatory=$true)][string]$CardRoot)
$ErrorActionPreference = 'Stop'
$rows = @(Get-Content -LiteralPath (Join-Path $PSScriptRoot 'SHA256.txt') | Where-Object { $_ -match '^[a-f0-9]{64}  ' })
if ($rows.Count -eq 0) { throw 'Empty manifest' }
foreach ($row in $rows) {
    $hash = $row.Substring(0, 64); $name = $row.Substring(66)
    $path = Join-Path $CardRoot $name
    if (-not (Test-Path -LiteralPath $path)) { throw "Missing $name" }
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $hash) { throw "Hash mismatch for $name" }
    Write-Output "OK $name"
}
Write-Output '{{NAME}} verified'
'''


def cmd_linux_update(a):
    files = zip_rows(a.zip)
    check_names(files)
    nn = next_update_number()
    d = new_folder(REL / 'linux' / 'updates' / f'{nn:02d}-{a.name}-from-{a.base}')
    shutil.copy2(a.zip, d / Path(a.zip).name)
    arch = [Path(a.zip)] + ([Path(a.sources)] if a.sources else [])
    if a.sources:
        shutil.copy2(a.sources, d / Path(a.sources).name)
    for log in a.log or []:
        shutil.copy2(log, d / Path(log).name)
    (d / 'SHA256.txt').write_text(''.join(f'{v}  {k}\n' for k, v in files.items()), encoding='utf-8')
    (d / 'archives.sha256').write_text(''.join(f'{fsha(p)}  {p.name}\n' for p in arch), encoding='utf-8')
    (d / 'Verify.ps1').write_text(VERIFY.replace('{{NAME}}', a.name), encoding='utf-8')
    rows = '\n'.join(f'| `{k}` | `{v[:16]}…` |' for k, v in files.items())
    src = (f'Исходники: `{Path(a.sources).name}` поверх дерева `z50-linux/src-linux4-stageB2`; сборка — '
           f'[z50-linux/GUIDE.ru.md](../../../../z50-linux/GUIDE.ru.md) §6.') if a.sources else 'Исходники: —'
    (d / 'README-RU.md').write_text(fill('LINUX-UPDATE-RU.md', dict(
        NAME=a.name, BASE=a.base, DATE=TODAY.strftime('%d.%m.%Y'), TAG=a.tag, ZIP=Path(a.zip).name,
        FILE_ROWS=rows, SOURCES=src)), encoding='utf-8')
    print(f'{d.relative_to(G)}: {len(files)} card files, SHA256.txt, archives.sha256, Verify.ps1, README-RU.md')
    print('next: fill README "Что нового"; rows in releases/README, z50-linux/GUIDE §1 (if it becomes the recommended '
          'kit), TIMELINE; for a complete card make a new Z50-Linux-<VER>-FULL folder; py tools/check_links.py')


def cmd_addons(a):
    src = Path(a.src)
    files = [p for p in sorted(src.iterdir()) if p.is_file()]
    skip = [p.name for p in files if p.suffix.upper() == '.CFG' or re.fullmatch(r'EG1630\w\w\.BIN', p.name, re.I)]
    files = [p for p in files if p.name not in skip]
    check_names([p.name for p in files])
    d = new_folder(REL / 'luts-and-sd-addons' / a.name)
    for p in files:
        shutil.copy2(p, d / p.name)
    (d / 'SHA256.txt').write_text(''.join(f'{fsha(p)}  {p.name}\n' for p in files), encoding='utf-8')
    rows = '\n'.join(f'| `{p.name}` | {p.suffix.upper().lstrip(".")} | `{fsha(p)[:16]}…` |' for p in files)
    (d / 'README-RU.md').write_text(fill('ADDON-SET-RU.md', dict(
        NAME=a.name, DATE=TODAY.strftime('%d.%m.%Y'), BUILDS=a.builds, TAG=a.tag, FILE_ROWS=rows,
        SOURCES='`releases/luts-and-sd-addons/cube-sources`')), encoding='utf-8')
    print(f'{d.relative_to(G)}: {len(files)} files' + (f' (skipped {skip})' if skip else ''))
    print('next: row in releases/README, z50-sd-mods/GUIDE add-ons table if new types; py tools/release_sha.py releases/luts-and-sd-addons')


def cmd_emulator(a):
    d = REL / 'emulator-windows'
    exe = d / 'emulator' / '.build' / 'build' / 'qemu-system-arm.exe'
    if not exe.exists():
        sys.exit(f'{exe} not found: copy the new build into releases/emulator-windows first')
    h = fsha(exe)
    (d / 'QEMU-SHA256.txt').write_text(f'{h}  qemu-system-arm.exe\n', encoding='utf-8')
    entry = fill('EMULATOR-RELEASE-RU.md', dict(DATE=TODAY.strftime('%d.%m.%Y'), QEMU_VERSION=a.qemu_version,
                                                QEMU_SHA=h, STAGES=a.stages))
    ch = d / 'CHANGES-RU.md'
    old = ch.read_text(encoding='utf-8') if ch.exists() else '# Изменения сборок эмулятора\n'
    head, _, rest = old.partition('\n')
    ch.write_text(head + '\n\n' + entry.strip() + '\n' + rest, encoding='utf-8')
    print(f'QEMU-SHA256.txt -> {h[:16]}…; new entry on top of {ch.relative_to(G)}')
    print('next: fill the entry; update the build date in releases/emulator-windows/README-RU.md and README.md; '
          'stage reports via tools/new_doc.py stage; TIMELINE row')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('firmware')
    p.add_argument('rev')
    p.add_argument('--bin', required=True)
    p.add_argument('--card', required=True)
    p.add_argument('--update')
    p.add_argument('--manifest')
    p.add_argument('--parent')
    p.add_argument('--title')
    p.add_argument('--camera-verified', action='store_true')
    p.set_defaults(f=cmd_firmware)
    p = sp.add_parser('linux-update')
    p.add_argument('name')
    p.add_argument('--base', required=True)
    p.add_argument('--zip', required=True)
    p.add_argument('--sources')
    p.add_argument('--log', action='append')
    p.add_argument('--tag', default='[QEMU]')
    p.set_defaults(f=cmd_linux_update)
    p = sp.add_parser('addons')
    p.add_argument('name')
    p.add_argument('--src', required=True)
    p.add_argument('--builds', required=True)
    p.add_argument('--tag', default='[QEMU]')
    p.set_defaults(f=cmd_addons)
    p = sp.add_parser('emulator')
    p.add_argument('--stages', required=True)
    p.add_argument('--qemu-version', default='10.2.4')
    p.set_defaults(f=cmd_emulator)
    a = ap.parse_args()
    a.f(a)


if __name__ == '__main__':
    main()
