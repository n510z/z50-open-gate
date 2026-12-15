"""Check relative links and <img src> in the guides, galleries, catalogues and READMEs of the collection.
Usage: py tools/check_links.py [extra.md ...]   (paths relative to the collection root)"""
import re, sys, urllib.parse, os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
G = Path(__file__).resolve().parents[1]
names = ['DOCS-MAP.ru.md', 'DOCS-MAP.md', 'README.ru.md', 'README.md']
for repo in ['z50-sd-mods', 'z50-open-gate', 'z50-linux', 'z50-qemu-emulator', 'z50-firmware-re']:
    for n in ['GUIDE.ru.md', 'GUIDE.md', 'GALLERY.ru.md', 'GALLERY.md', 'DOCS-INDEX.ru.md', 'DOCS-INDEX.md', 'README.ru.md', 'README.md', 'FIRMWARE-BUILD.ru.md', 'FIRMWARE-BUILD.md']:
        if (G / repo / n).exists():
            names.append(f'{repo}/{n}')
names += ['z50-sd-mods/tools/z50fw/README.md', 'z50-sd-mods/tools/z50fw/REBUILD-REPORT.md', 'AGENT-HANDOFF.ru.md', 'AGENT-HANDOFF.md',
          'releases/README.ru.md', 'releases/README.md'] + sys.argv[1:]
names = [n for n in dict.fromkeys(names) if (G / n).exists()]
bad = 0
targets = {}
for n in names:
    f = G / n
    text = f.read_text(encoding='utf-8')
    code_free = re.sub(r'`[^`\n]*`', '', text)  # links inside inline code are examples
    for m in re.finditer(r'\]\(([^)\s]+)\)|<img [^>]*src="([^"]+)"', code_free):
        link = m.group(1) or m.group(2)
        if link.startswith(('http://', 'https://', 'mailto:')):
            continue
        target, _, anchor = link.partition('#')
        if not target:
            if anchor and f'id="{anchor}"' not in text and not re.search(r'^#+ ', text, re.M):
                print('ANCHOR?', n, link)
            continue
        p = Path(os.path.abspath(f.parent / urllib.parse.unquote(target)))
        targets.setdefault(p, []).append((n, link))
# Deduplicate repeated cross-links on network shares.
with ThreadPoolExecutor(max_workers=6) as pool:
    for path, found in zip(targets, pool.map(Path.exists, targets)):
        if not found:
            for n, link in targets[path]:
                bad += 1
                print(f'BROKEN {n} -> {link}')
print('files', len(names), 'targets', len(targets), 'broken', bad)
sys.exit(int(bool(bad)))
