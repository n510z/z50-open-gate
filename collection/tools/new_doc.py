"""Create a new research document from a template, in the right folder, with the next number.

  py tools/new_doc.py handoff     "XN OG30 fix"        --area open-gate   # -> z50-open-gate/docs/dec2026/33-Z50-XN-OG30-FIX-RU.md
  py tools/new_doc.py camera-test "XN 4096x2304 25p"   --area sd-mods     # -> z50-sd-mods/docs/34-Z50-CAM-XN-4096X2304-25P-RU.md
  py tools/new_doc.py stage       "IIP audio model"                       # -> z50-qemu-emulator/workspace-.../S240-IIP-AUDIO-MODEL-RU.md
  add --dry to only print the path; --build XN / --tag "[QEMU]" fill the header.

Numbering: NN-Z50-* documents share one counter across z50-open-gate/docs/dec2026, z50-sd-mods/docs and
z50-linux/docs/dec2026 (the next free number is taken); S-stages take max(S###) found anywhere in the collection + 1.
After creating documents run tools/gen_docs_index.py and tools/check_links.py.
"""
import argparse
import datetime
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
G = Path(__file__).resolve().parents[1]
TPL = G / 'templates'
AREAS = {
    'open-gate': G / 'z50-open-gate' / 'docs' / 'dec2026',
    'sd-mods': G / 'z50-sd-mods' / 'docs',
    'linux': G / 'z50-linux' / 'docs' / 'dec2026',
}
SKIP = {'.git', '.cache', 'node_modules', '__pycache__'}


def slug(title):
    s = re.sub(r'[^0-9A-Za-zА-Яа-яЁё]+', '-', title).strip('-').upper()
    return s or 'TOPIC'


def next_shared_number():
    nums = [int(m.group(1)) for d in AREAS.values() if d.exists() for p in d.iterdir()
            if (m := re.match(r'(\d\d)-', p.name))]
    return max(nums, default=0) + 1


def walk(root):
    for p in root.iterdir():
        if p.name in SKIP:
            continue
        if p.is_dir():
            yield from walk(p)
        else:
            yield p


def next_stage():
    """Next free S-number: max of S### in any file name and in TIMELINE / project-state texts (stages are also run
    on the camera without their own file, e.g. S238 lives in 30-Z50-S238-WV-4096-RU.md)."""
    rx = re.compile(r'(?<![A-Za-z0-9])S(\d{3})(?!\d)')
    nums = [int(x) for p in walk(G) for x in rx.findall(p.name)]
    for f in list(G.glob('TIMELINE*.md')) + list(G.glob('project-state-*/*.md')):
        nums += [int(x) for x in rx.findall(f.read_text(encoding='utf-8', errors='replace'))]
    return max(nums, default=0) + 1


def emulator_folder():
    ws = sorted((G / 'z50-qemu-emulator').glob('workspace-*'))
    return ws[-1] if ws else G / 'z50-qemu-emulator'


def fill(text, values):
    for k, v in values.items():
        text = text.replace('{{' + k + '}}', v)
    return text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('kind', choices=['handoff', 'camera-test', 'stage'])
    ap.add_argument('title')
    ap.add_argument('--area', choices=sorted(AREAS), help='for handoff / camera-test')
    ap.add_argument('--build', default='', help='build or version, e.g. XN, 33B.3, emulator 2026-12-20')
    ap.add_argument('--tag', default='', help='evidence tag, e.g. [CAM], [QEMU]')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    today = datetime.date.today().strftime('%d.%m.%Y')
    if a.kind == 'stage':
        sid = f'S{next_stage()}'
        path = emulator_folder() / f'{sid}-{slug(a.title)}-RU.md'
        text = fill((TPL / 'STAGE-RU.md').read_text(encoding='utf-8'),
                    dict(ID=sid, TITLE=a.title, DATE=today, EMU_BUILD=a.build or '—'))
    else:
        if not a.area:
            ap.error('--area is required for handoff / camera-test')
        nn = next_shared_number()
        mid = 'Z50-CAM-' if a.kind == 'camera-test' else 'Z50-'
        path = AREAS[a.area] / f'{nn:02d}-{mid}{slug(a.title)}-RU.md'
        tpl = 'CAMERA-TEST-RU.md' if a.kind == 'camera-test' else 'HANDOFF-RU.md'
        text = fill((TPL / tpl).read_text(encoding='utf-8'),
                    dict(TITLE=a.title, DATE=today, AREA=a.area, BUILD=a.build or '—', TAG=a.tag or '—'))
    if path.exists():
        sys.exit(f'{path} already exists')
    print(path.relative_to(G).as_posix())
    if not a.dry:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        print('created; fill it in, then: py tools/gen_docs_index.py ; py tools/check_links.py')


if __name__ == '__main__':
    main()
