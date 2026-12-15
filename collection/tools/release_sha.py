"""Rewrite SHA256.txt of a release folder (default releases/firmware): "<sha256>  <relative/path>" for every file.

Usage:  py tools/release_sha.py [releases/firmware] [--check]
--check only compares with the existing SHA256.txt and lists differences (nothing is written).
"""
import hashlib
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
args = [x for x in sys.argv[1:] if not x.startswith('--')]
folder = (root / (args[0] if args else 'releases/firmware')).resolve()
out = folder / 'SHA256.txt'
files = sorted((p for p in folder.rglob('*') if p.is_file() and p.name != 'SHA256.txt'),
               key=lambda p: p.relative_to(folder).as_posix().lower())
lines = [f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(folder).as_posix()}' for p in files]
if '--check' in sys.argv:
    old = out.read_text(encoding='utf-8').splitlines() if out.exists() else []
    added, gone = sorted(set(lines) - set(old)), sorted(set(old) - set(lines))
    for x in added:
        print('+', x)
    for x in gone:
        print('-', x)
    print(f'{len(lines)} files; {len(added)} new/changed, {len(gone)} removed/changed')
else:
    out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'{out}: {len(lines)} files')
