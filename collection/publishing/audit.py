#!/usr/bin/env python3
"""Static QA audit of the GitHub repo drafts.

Usage: audit.py <root> <outdir>
Read-only on <root> (the git-ignore simulation uses a throwaway GIT_DIR outside it).
"""
import collections
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse

ROOT = os.path.abspath(sys.argv[1])
OUT = os.path.abspath(sys.argv[2])
os.makedirs(OUT, exist_ok=True)
FILTER = sys.argv[sys.argv.index('--repo') + 1] if '--repo' in sys.argv else None

IMG_EXT = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.svg'}
BIN_EXT = {'.exe', '.dll', '.so', '.o', '.a', '.bin', '.bi', '.img', '.hcd', '.dtb', '.zip', '.gz',
           '.7z', '.rar', '.pdf', '.mp4', '.mov', '.nka', '.pyc', '.class', '.jar', '.cpio'}
JUNK_NAMES = {'__pycache__', 'thumbs.db', '.ds_store'}
JUNK_EXT = {'.pyc', '.pyo', '.bak', '.tmp', '.orig', '.rej'}

# ---------------------------------------------------------------- inventory
files, empty_dirs = [], []
for dp, dns, fns in os.walk(ROOT):
    dns[:] = sorted(d for d in dns if d != '.git')
    if not dns and not fns:
        empty_dirs.append(os.path.relpath(dp, ROOT).replace('\\', '/'))
    for fn in sorted(fns):
        p = os.path.join(dp, fn)
        rel = os.path.relpath(p, ROOT).replace('\\', '/')
        parts = rel.split('/')
        h = hashlib.sha256()
        with open(p, 'rb') as fh:
            head = fh.read(8192)
            h.update(head)
            for chunk in iter(lambda: fh.read(1 << 20), b''):
                h.update(chunk)
        ext = os.path.splitext(fn)[1].lower()
        in_scope = FILTER is None or parts[0] == FILTER
        h = hashlib.sha256()
        with open(p, 'rb') as fh:
            head = fh.read(8192)
            if in_scope:
                h.update(head)
                for chunk in iter(lambda: fh.read(1 << 20), b''):
                    h.update(chunk)
        files.append(dict(path=p, rel=rel, repo=parts[0] if len(parts) > 1 else '(root)', name=fn,
                          size=os.path.getsize(p), sha=h.hexdigest() if in_scope else '',
                          binary=(b'\x00' in head) or ext in BIN_EXT, ext=ext))

by_rel = {f['rel']: f for f in files}
repos = collections.OrderedDict()
for f in files:
    if FILTER is None or f['repo'] == FILTER:
        repos.setdefault(f['repo'], []).append(f)

# ---------------------------------------------------------------- helpers
_text = {}


def load_text(f):
    if f['path'] not in _text:
        raw = open(f['path'], 'rb').read()
        try:
            t, ok = raw.decode('utf-8'), True
        except UnicodeDecodeError:
            t, ok = raw.decode('utf-8', errors='replace'), False
        _text[f['path']] = dict(text=t, utf8=ok, bom=raw.startswith(b'\xef\xbb\xbf'),
                                crlf=raw.count(b'\r\n'), lf=raw.count(b'\n'), fffd=t.count('\ufffd'))
    return _text[f['path']]


FENCE_RE = re.compile(r'^\s*(`{3,}|~{3,})(.*)$')


def prose_lines(text):
    """(lineno, line) for lines outside fenced code blocks."""
    out, fence = [], None
    for i, line in enumerate(text.split('\n'), 1):
        m = FENCE_RE.match(line)
        if fence is None:
            if m:
                fence = (m.group(1)[0], len(m.group(1)))
            else:
                out.append((i, line))
        elif m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and not m.group(2).strip():
            fence = None
    return out


def strip_code(line):
    return re.sub(r'`+[^`]*`+', '', line)


def slug(title):
    s = re.sub(r'[^\w\- ]', '', title.strip().lower(), flags=re.UNICODE)
    return s.replace(' ', '-')


_slugs = {}


def heading_slugs(path):
    if path in _slugs:
        return _slugs[path]
    pl = prose_lines(load_text(by_rel[os.path.relpath(path, ROOT).replace('\\', '/')])['text']) \
        if os.path.relpath(path, ROOT).replace('\\', '/') in by_rel else []
    hs, seen, prev_no, prev = [], {}, None, ''
    for no, line in pl:
        m = re.match(r'^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$', line)
        if m:
            hs.append(m.group(2))
        elif (re.match(r'^\s{0,3}(=+|-+)\s*$', line) and prev_no == no - 1 and prev.strip()
              and not prev.lstrip().startswith(('|', '-', '*', '+', '>', '#'))):
            hs.append(prev.strip())
        prev_no, prev = no, line
    res = set()
    for h in hs:
        s = slug(h)
        n = seen[s] = seen.get(s, 0) + 1
        res.add(s if n == 1 else '%s-%d' % (s, n - 1))
    _slugs[path] = res
    return res


def resolve(target, mdpath):
    t = target.strip()
    if re.match(r'^[a-z]:[\\/]', t, re.I):
        return 'abs', t
    if re.match(r'^(?:[a-z][a-z0-9+.-]*:|//)', t, re.I):
        return 'external', None
    path, _, frag = t.partition('#')
    path = urllib.parse.unquote(path)
    if not path:
        return 'anchor', mdpath
    if path.startswith('/'):
        return 'abs', path
    full = os.path.normpath(os.path.join(os.path.dirname(mdpath), path.replace('\\', '/')))
    try:
        inside = os.path.commonpath([full, ROOT]) == ROOT
    except ValueError:
        inside = False
    if not inside:
        return 'outside', full
    return ('ok' if os.path.exists(full) else 'broken'), full


LINK_RE = re.compile(r'(!?)\[((?:[^\[\]]|\[[^\]]*\])*)\]\(\s*<?([^()\s<>]+)>?(?:\s+["\'][^"\']*["\'])?\s*\)')
REF_DEF_RE = re.compile(r'^\s{0,3}\[([^\]]+)\]:\s*<?(\S+?)>?(?:\s|$)')
REF_USE_RE = re.compile(r'(!?)\[([^\]\n]+)\]\[([^\]\n]*)\]')
HTML_RE = re.compile(r'<(?:img|a)\b[^>]*?(?:src|href)=["\']([^"\']+)["\']', re.I)
ENTITY_RE = re.compile(r'&(?:lt|gt|amp|quot|#39|nbsp|mdash|ndash|hellip|laquo|raquo|middot|times);')
PLACE_RE = re.compile(r'\b(?:TODO|TBD|FIXME|XXX|LOREM)\b|placeholder|заглушк|будет добавлено|will be added', re.I)
JARGON = [ ('ru:агент', re.compile(r'агент', re.I)), ('ru:раунд', re.compile(r'раунд', re.I)),
          ('ru:координатор', re.compile(r'координат', re.I)), ('ru:владел', re.compile(r'владел', re.I)),
          ('ru:по заданию', re.compile(r'по заданию', re.I)), ('ru:хозяин', re.compile(r'хозяин', re.I)),
          ('en:agent', re.compile(r'\bagents?\b', re.I)), ('en:coordinator', re.compile(r'\bcoordinator\b', re.I)),
          ('en:owner', re.compile(r'\bowner', re.I)), ('en:instructed', re.compile(r'as instructed|per the (?:task|brief)|per instruction', re.I)),
          ('en:round', re.compile(r'\brounds? \d', re.I)), ('ru:памят', re.compile(r'файл\w* памяти|из памяти|memory file', re.I)) ]
LOCAL_PATH_RE = re.compile(r'[A-Za-z]:[\\/]+(?:proshivka|tmp|Users)[^ \t\)\]\|"\',;<>]*', re.I)
CYR_RE = re.compile(r'[\u0400-\u04FF]')
LAT_RE = re.compile(r'[A-Za-z]')
H1_RE = re.compile(r'^#\s+(.*?)\s*$')

SECRET_RES = [
    ('cred', re.compile(r'(?i)\b(?:password|passwd|passphrase|psk|wpa_passphrase|secret|api[_-]?key|apikey|access[_-]?token|auth[_-]?token|private[_-]?key)\b\s*[:=]\s*["\']?([^\s"\',;)]{3,})')),
    ('ssid', re.compile(r'(?i)\bssid\b\s*[:=]')),
    ('privkey', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----')),
    ('token', re.compile(r'\b(?:ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9]{20,})')),
    ('email', re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')),
    ('winuser', re.compile(r'[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s:]+')),
    ('ipv4', re.compile(r'(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])')),
]
PRIVATE_PREFIX = ('127.', '10.', '192.168.', '0.0.0.0', '255.', '169.254.', '224.', '239.', '240.')
EXAMPLE_MAIL = ('example.com', 'example.org', 'noreply', '@nikon', 'users.noreply', 'sentry')

# ---------------------------------------------------------------- markdown
md_files = [f for f in files if f['ext'] == '.md' and not f['binary'] and (FILTER is None or f['repo'] == FILTER)]
md = {}
img_refs = collections.Counter()
for f in md_files:
    info = load_text(f)
    pl = prose_lines(info['text'])
    prose = '\n'.join(strip_code(ln) for _, ln in pl)
    rec = dict(rel=f['rel'], repo=f['repo'], chars=len(info['text']), prose_chars=len(prose),
               utf8=info['utf8'], fffd=info['fffd'], bom=info['bom'], mixed_eol=(info['crlf'] > 0 and info['crlf'] != info['lf']),
               links=[], entities=PLACE_RE.findall(prose), placeholders=[], jargon=collections.Counter(), local_paths=[],
               title=None, headings=0)
    cyr = len(CYR_RE.findall(prose))
    lat = len(LAT_RE.findall(prose))
    rec['cyr_ratio'] = round(cyr / (cyr + lat), 3) if (cyr + lat) else 0.0
    rec['entities'] = ENTITY_RE.findall(prose)
    for tag, rx in JARGON:
        n = len(rx.findall(prose))
        if n:
            rec['jargon'][tag] = n
    defs = {}
    prov = None
    for no, line in pl:
        ln = strip_code(line)
        if prov is None and re.match(r'\s{0,3}#{1,6}\s*(?:\d+(?:\.\d+)*\.?)?\s*(Первоисточники|Provenance|Исходные\s+данные|First\s+sources)\b', ln, re.I):
            prov = no
        if rec['title'] is None:
            m = H1_RE.match(ln)
            if m:
                rec['title'] = m.group(1)
        if re.match(r'^\s{0,3}#{1,6}\s', ln):
            rec['headings'] += 1
        for m in LOCAL_PATH_RE.finditer(line):     # raw line: backticked paths count too
            rec['local_paths'].append((no, m.group(0)))
            if (prov is None or no < prov) and not re.match(r'\s*>\s*(Архивный\s+документ|Archival\s+document)', line):
                rec['lp_outside'] = rec.get('lp_outside', 0) + 1
        for m in PLACE_RE.finditer(ln):
            rec['placeholders'].append((no, m.group(0)))
        for m in REF_DEF_RE.finditer(ln):
            defs[m.group(1).lower()] = m.group(2)
    targets = []
    for no, line in pl:
        ln = strip_code(line)
        if ln.lstrip().startswith('<!--'):
            continue
        for m in LINK_RE.finditer(ln):
            targets.append((no, m.group(1) == '!', m.group(3)))
        for m in HTML_RE.finditer(ln):
            targets.append((no, 'img' in m.group(0).lower(), m.group(1)))
    for no, line in pl:
        ln = strip_code(line)
        for m in REF_DEF_RE.finditer(ln):
            targets.append((no, False, m.group(2)))
        for m in REF_USE_RE.finditer(ln):
            key = (m.group(3) or m.group(2)).lower()
            if key in defs:
                targets.append((no, m.group(1) == '!', defs[key]))
    for no, is_img, tgt in targets:
        st, full = resolve(tgt, f['path'])
        ent = dict(line=no, img=is_img, target=tgt, status=st)
        if st in ('ok', 'outside', 'broken') and full:
            rel = os.path.relpath(full, ROOT).replace('\\', '/')
            ent['rel'] = rel
            ent['cross'] = rel.split('/')[0] != f['repo'] and len(rel.split('/')) > 1
        frag = tgt.partition('#')[2]
        if st == 'anchor' or (frag and st == 'ok' and full.lower().endswith('.md')):
            want = urllib.parse.unquote(frag).lower()
            if want and want not in heading_slugs(f['path'] if st == 'anchor' else full):
                ent['bad_anchor'] = frag
                st = st if st == 'outside' else 'anchor'
                ent['status'] = 'suspect-anchor'
        rec['links'].append(ent)
        if is_img and st == 'ok':
            img_refs[ent['rel']] += 1
        elif ent.get('rel') and os.path.splitext(ent['rel'])[1].lower() in IMG_EXT:
            img_refs[ent['rel']] += 1
    md[f['rel']] = rec

# ---------------------------------------------------------------- pairs
def counterpart(rel):
    """(ru_path, en_path) for either member of a pair; naming styles: X.ru.md / X.md and X-RU.md / X.md."""
    d, n = os.path.split(rel)
    ru_style = None
    if n.endswith('.ru.md'):
        ru, en, ru_style = rel, d + '/' + n[:-6] + '.md', 'dot'
    elif n.endswith('-RU.md'):
        ru, en, ru_style = rel, d + '/' + n[:-6] + '.md', 'dash'
    elif n.endswith('.md'):
        for cand in (n[:-3] + '.ru.md', n[:-3] + '-RU.md'):
            if ((d + '/' + cand) if d else cand) in names:
                ru, en, ru_style = ((d + '/' + cand) if d else cand), rel, 'dot' if '.ru.' in cand else 'dash'
                break
        else:
            ru, en, ru_style = None, rel, None
    else:
        return None
    return (ru, en, ru_style, ru in names, en in names)


names = set(md)
pairs = []
for rel in names:
    c = counterpart(rel)
    if c and not any(p['ru'] == c[0] and p['en'] == c[1] for p in pairs):
        pairs.append(dict(ru=c[0], en=c[1], style=c[2], ru_exists=c[3], en_exists=c[4]))
for p in pairs:
    r, e = md.get(p['ru']), md.get(p['en'])
    p['ru_chars'], p['en_chars'] = (r or {}).get('prose_chars', 0), (e or {}).get('prose_chars', 0)
    p['ratio'] = round(p['en_chars'] / p['ru_chars'], 2) if r and e and p['ru_chars'] else None
    p['ru_cyr'] = (r or {}).get('cyr_ratio')
    p['en_cyr'] = (e or {}).get('cyr_ratio')
    oname, rname = os.path.basename(p['en']), os.path.basename(p['ru'] or '')
    p['ru_links_en'] = bool(r and oname in '\n'.join(ln for _, ln in prose_lines(load_text(by_rel[p['ru']])['text'])[:6]))
    p['en_links_ru'] = bool(e and rname in '\n'.join(ln for _, ln in prose_lines(load_text(by_rel[p['en']])['text'])[:6]))

# ---------------------------------------------------------------- duplicates / secrets / junk
sha_groups = collections.defaultdict(list)
for f in files:
    if f['sha']:
        sha_groups[f['sha']].append(f)
dup_groups = [g for g in sha_groups.values() if len(g) > 1]

secrets, non_utf8, junk, big, bin_list, nonascii = [], [], [], [], [], []
for f in files:
    if FILTER and f['repo'] != FILTER:
        continue
    rel = f['rel']
    if f['name'].lower() in JUNK_NAMES or f['name'].lower() in JUNK_NAMES or f['ext'] in JUNK_EXT or f['name'].endswith('~'):
        junk.append(rel)
    if any(ord(c) > 127 for c in rel) or ' ' in rel:
        nonascii.append(rel)
    if f['size'] > 1 << 20:
        big.append((rel, f['size']))
    if f['binary']:
        bin_list.append((rel, f['size']))
        continue
    info = load_text(f)
    if not info['utf8'] or info['fffd']:
        non_utf8.append((rel, info['fffd']))
    lines = info['text'].split('\n')
    for i, line in enumerate(lines, 1):
        for kind, rx in SECRET_RES:
            m = rx.search(line)
            if not m:
                continue
            if kind == 'ipv4':
                ip = m.group(1)
                if ip.startswith(PRIVATE_PREFIX) or any(int(x) > 255 for x in ip.split('.')):
                    continue
            if kind == 'email' and any(s in m.group(0).lower() for s in EXAMPLE_MAIL):
                continue
            if kind == 'winuser':
                pass
            col = max(0, m.start() - 30)
            secrets.append((f['repo'], kind, rel, i, line[col:m.end() + 40].strip()))
            break

# ---------------------------------------------------------------- git-ignore simulation
gitsim = os.path.join(OUT, 'gitsim')
GITERR = []
shutil.rmtree(gitsim, ignore_errors=True)
os.makedirs(gitsim, exist_ok=True)
empty = os.path.join(OUT, 'empty-gitignore').replace('\\', '/')
open(empty, 'w').close()
ignored = collections.defaultdict(list)
env = dict(os.environ, GIT_CONFIG_GLOBAL=empty, GIT_CONFIG_NOSYSTEM='1')
for repo in repos:
    rd = os.path.join(ROOT, repo)
    if not os.path.exists(os.path.join(rd, '.gitignore')):
        continue
    gd = os.path.join(gitsim, repo + '.git').replace('\\', '/')
    common = ['git', '-c', 'core.excludesFile=' + empty, '-c', 'safe.directory=*',
              '--git-dir=' + gd, '--work-tree=' + rd.replace('\\', '/'), '-c', 'core.quotepath=false']
    subprocess.run(common + ['init', '-q'], capture_output=True, env=env)
    r = subprocess.run(common + ['status', '--porcelain=v1', '--ignored=matching', '-uall'],
                       capture_output=True, text=True, env=env, encoding='utf-8', errors='replace')
    if r.stderr.strip():
        GITERR.append('GIT-SIM STDERR %s: %s' % (repo, r.stderr.strip()[:300]))
    for line in r.stdout.splitlines():
        if line.startswith('!!'):
            ignored[repo].append(line[3:].strip().strip('"').replace('\\', '/'))
shutil.rmtree(gitsim, ignore_errors=True)

# ---------------------------------------------------------------- reports
HIDE_DELIV = ('docs/', 'images/', 'tools/', 'apps/', 'patches/', 'lut/', 'data/', 'model/', 'ext-loader/')
summary = collections.OrderedDict()
for repo, fl in repos.items():
    L = []
    mdr = {k: v for k, v in md.items() if v['repo'] == repo}
    pr = [p for p in pairs if (p['ru'] or p['en']).split('/')[0] == repo]
    broken = [(k, l) for k, v in mdr.items() for l in v['links'] if l['status'] == 'broken']
    outside = [(k, l) for k, v in mdr.items() for l in v['links'] if l['status'] == 'outside']
    absL = [(k, l) for k, v in mdr.items() for l in v['links'] if l['status'] == 'abs']
    anch = [(k, l) for k, v in mdr.items() for l in v['links'] if l['status'] == 'suspect-anchor']
    cross = sorted({l['rel'] for k, v in mdr.items() for l in v['links'] if l.get('cross') and l['status'] == 'ok'})
    ext = sum(1 for v in mdr.values() for l in v['links'] if l['status'] == 'external')
    miss = [p for p in pr if not (p['ru_exists'] and p['en_exists'])]
    ratio = [p for p in pr if p['ratio'] is not None and not (0.6 <= p['ratio'] <= 1.6)]
    nocross = [p for p in pr if p['ru_exists'] and p['en_exists'] and not (p['ru_links_en'] and p['en_links_ru'])]
    encyr = [p['en'] for p in pr if p['en_exists'] and (md[p['en']]['cyr_ratio'] or 0) > 0.08]
    rucyr = [p['ru'] for p in pr if p['ru_exists'] and (md[p['ru']]['cyr_ratio'] or 1) < 0.25]
    ent = [(k, collections.Counter(v['entities'])) for k, v in mdr.items() if v['entities']]
    ent_n = sum(sum(c.values()) for _, c in ent)
    ph = [(k, v['placeholders']) for k, v in mdr.items() if v['placeholders']]
    jar = {k: dict(v['jargon']) for k, v in mdr.items() if v['jargon']}
    lp_files = {k: len(v['local_paths']) for k, v in mdr.items() if v['local_paths']}
    lp_all = collections.Counter()
    for f in fl:
        if not f['binary']:
            n = len(LOCAL_PATH_RE.findall(load_text(f)['text']))
            if n:
                lp_all[f['rel']] = n
    dup = [g for g in dup_groups if any(x['repo'] == repo for x in g)]
    xdup = [g for g in dup if len({x['repo'] for x in g}) > 1]
    imgs = [f for f in fl if f['ext'] in IMG_EXT]
    orphans = [f['rel'] for f in imgs if img_refs[f['rel']] == 0]
    ign = ignored.get(repo, [])
    ign_deliv = [p for p in ign if any(p.startswith(pre) for pre in HIDE_DELIV)]
    untracked_junk = [j for j in junk if j.split('/')[0] == repo and j not in ign]
    untracked_big_bin = [(r, s) for r, s in bin_list if r.split('/')[0] == repo and s > (1 << 20) and r not in ign]
    sec = [s for s in secrets if s[0] == repo]
    mixed = [k for k, v in mdr.items() if v['mixed_eol']]

    S = dict(files=len(fl), mb=round(sum(f['size'] for f in fl) / 1048576, 1), md=len(mdr), pairs=len(pr),
             images=len(imgs), orphans=len(orphans), links=sum(len(v['links']) for v in mdr.values()),
             external_links=ext, broken=len(broken), outside=len(outside), abs=len(absL), suspect_anchor=len(anch),
             cross_repo=len(cross), missing_pair=len(miss), ratio_flag=len(ratio), no_top_crosslink=len(nocross),
             en_with_cyr=len(encyr), ru_without_cyr=len(rucyr), entities=ent_n, placeholders=sum(len(x) for _, x in ph),
             jargon_files=len(jar), local_path_files=len(lp_all), local_path_hits=sum(lp_all.values()),
             secrets=len(sec), dup_groups=len(dup), cross_dup_groups=len(xdup), junk=len(untracked_junk),
             ignored=len(ign), ignored_deliverables=len(ign_deliv), big_unignored_bins=len(untracked_big_bin),
             mixed_eol=len(mixed))
    summary[repo] = S

    L.append('# Audit: %s\n' % repo)
    L.append('```json\n%s\n```\n' % json.dumps(S, ensure_ascii=False, indent=1))
    L.append('## Docs (pairs: ru chars / en chars / ratio / crosslinks)\n')
    for p in sorted(pr, key=lambda x: x['en']):
        flag = ''
        if not p['ru_exists']:
            flag += ' MISSING-RU'
        if not p['en_exists']:
            flag += ' MISSING-EN'
        if p in ratio:
            flag += ' RATIO'
        if p in nocross:
            flag += ' NO-TOP-XLINK'
        if p['en'] in encyr:
            flag += ' EN-HAS-CYRILLIC(%s)' % md[p['en']]['cyr_ratio']
        if p['ru'] in rucyr:
            flag += ' RU-NO-CYRILLIC'
        L.append('- `%s` | `%s` | ru=%s en=%s x=%s | h=%s/%s%s' % (
            os.path.basename(p['en']), os.path.basename(p['ru'] or '-'), p['ru_chars'], p['en_chars'], p['ratio'],
            (md.get(p['ru']) or {}).get('headings', '-'), (md.get(p['en']) or {}).get('headings', '-'), flag))
    L.append('\n## Non-paired md / other text docs\n')
    paired = {p['ru'] for p in pr} | {p['en'] for p in pr}
    for k in sorted(mdr):
        if k not in paired:
            L.append('- `%s` cyr=%s chars=%s' % (k, mdr[k]['cyr_ratio'], mdr[k]['prose_chars']))
    L.append('\n## Broken relative links (file:line -> target)\n')
    for k, l in broken[:150]:
        L.append('- `%s:%d` -> `%s`' % (k, l['line'], l['target']))
    L.append('\n## Links pointing outside the repo collection (into the workspace)\n')
    for k, l in outside[:100]:
        L.append('- `%s:%d` -> `%s`' % (k, l['line'], l['target']))
    L.append('\n## Absolute local paths used as links\n')
    for k, l in absL[:100]:
        L.append('- `%s:%d` -> `%s`' % (k, l['line'], l['target']))
    L.append('\n## Suspect anchors (verify by GitHub slug rules)\n')
    for k, l in anch[:100]:
        L.append('- `%s:%d` -> `%s#%s`' % (k, l['line'], l.get('rel'), l['bad_anchor']))
    L.append('\n## Cross-repo link targets (break when repos are published separately)\n')
    for c in cross[:80]:
        L.append('- `%s`' % c)
    L.append('\n## HTML entities left in prose (file: counter)\n')
    for k, c in ent[:60]:
        L.append('- `%s`: %s' % (k, dict(c)))
    L.append('\n## Placeholders (file: [(line, text)])\n')
    for k, v in ph[:60]:
        L.append('- `%s`: %s' % (k, v[:12]))
    L.append('\n## Internal-process jargon in prose (file: counter) - review, do not blind-replace\n')
    for k, v in sorted(jar.items(), key=lambda kv: -sum(kv[1].values()))[:60]:
        L.append('- `%s`: %s' % (k, v))
    L.append('\n## Workspace/local absolute paths per file (all text files): count\n')
    for k, n in sorted(lp_all.items(), key=lambda kv: -kv[1])[:80]:
        L.append('- `%s`: %d' % (k, n))
    L.append('\n## Secrets / privacy candidates (kind, file:line, context)\n')
    seen = set()
    for s in sec[:200]:
        keyv = (s[1], s[2], re.sub(r'\d+', '#', s[4])[:50])
        if keyv in seen:
            continue
        seen.add(keyv)
        L.append('- %s `%s:%d`: `%s`' % (s[1], s[2], s[3], s[4].replace('|', '\\|')))
    L.append('\n## Duplicate files (same sha256)\n')
    for g in dup:
        L.append('- %d B x%d%s: %s' % (g[0]['size'], len(g), ' CROSS-REPO' if len({x['repo'] for x in g}) > 1 else '',
                                        ', '.join(('%s' if x['repo'] == repo else '(other repo) %s') % x['rel'] for x in g)))
    L.append('\n## Images not referenced from any md (orphans)\n')
    for o in orphans[:80]:
        L.append('- `%s` (%d B)' % (o, by_rel[o]['size']))
    L.append('\n## Junk (pycache/bak/tmp/empty)\n')
    for j in [x for x in junk if x.split('/')[0] == repo][:60]:
        L.append('- `%s`%s' % (j, '' if j in ign else '  <-- NOT IGNORED'))
    for e in empty_dirs:
        if e.split('/')[0] == repo:
            L.append('- EMPTY DIR `%s`' % e)
    for f in fl:
        if f['size'] == 0:
            L.append('- EMPTY FILE `%s`' % f['rel'])
    L.append('\n## Binary / large files (rel, bytes) and ignore status\n')
    for r, s in sorted([b for b in bin_list if b[0].split('/')[0] == repo], key=lambda x: -x[1])[:120]:
        L.append('- `%s` %d B%s%s' % (r, s, '  [IGNORED]' if r in ign else '  [will be committed]',
                                      '  <-- HIDDEN DELIVERABLE?' if r in ign and any(r.startswith(p) for p in HIDE_DELIV) else ''))
    L.append('\n## Files hidden by .gitignore (all)\n')
    for p in ign[:200]:
        L.append('- `%s`' % p)
    L.append('\n## Encoding notes: non-UTF8 / mixed EOL\n')
    for r, n in non_utf8:
        if r.split('/')[0] == repo:
            L.append('- NON-UTF8 `%s` (U+FFFD=%d)' % (r, n))
    for k in mixed:
        L.append('- MIXED-EOL `%s`' % k)
    L.append('\n## Tree (dirs, depth<=2, file counts)\n')
    cnt = collections.Counter()
    for f in fl:
        parts = f['rel'].split('/')
        for d in range(1, min(len(parts), 3)):
            cnt['/'.join(parts[:d]) + '/'] += 1
    for k, n in sorted(cnt.items()):
        L.append('- `%s` %d' % (k, n))
    open(os.path.join(OUT, repo + '.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

# ---------------------------------------------------------------- stdout
P = []
P.append('TOTAL files=%d repos=%d md=%d pairs=%d' % (len(files), len(repos) - ('(root)' in repos), len(md), len(pairs)))
P.append('%-28s %5s %6s %4s %5s %4s | %5s %5s %4s %4s %4s | %5s %5s %5s %4s | %5s %5s %4s | %5s %4s %5s %4s %4s' % (
    'repo', 'files', 'MB', 'md', 'pairs', 'img', 'brkLn', 'outsd', 'abs', 'anch', 'xRepo', 'missP', 'ratio', 'noXL', 'enCY',
    'entit', 'placeh', 'jargF', 'lpHit', 'secr', 'dupG', 'orph', 'junk'))
for repo, S in summary.items():
    if repo == '(root)':
        continue
    P.append('%-28s %5d %6.1f %4d %5d %4d | %5d %5d %4d %4d %4d | %5d %5d %5d %4d | %5d %5d %4d | %5d %4d %5d %4d %4d' % (
        repo, S['files'], S['mb'], S['md'], S['pairs'], S['images'], S['broken'], S['outside'], S['abs'],
        S['suspect_anchor'], S['cross_repo'], S['missing_pair'], S['ratio_flag'], S['no_top_crosslink'], S['en_with_cyr'],
        S['entities'], S['placeholders'], S['jargon_files'], S['local_path_hits'], S['secrets'], S['dup_groups'],
        S['orphans'], S['junk']))
P.append('\n== .gitignore: ignored / hidden-deliverables / big unignored bins')
for repo, S in summary.items():
    if repo != '(root)':
        P.append('%-28s ignored=%d hidden_deliv=%d big_unignored=%d' % (repo, S['ignored'], S['ignored_deliverables'], S['big_unignored_bins']))
P.append('\n== CROSS-REPO duplicate groups')
for g in dup_groups:
    if len({x['repo'] for x in g}) > 1:
        P.append('- %d B x%d: %s' % (g[0]['size'], len(g), ' | '.join(x['rel'] for x in g)))
P.append('\n== SAME-REPO duplicate groups')
for g in dup_groups:
    if len({x['repo'] for x in g}) == 1:
        P.append('- %d B x%d: %s' % (g[0]['size'], len(g), ' | '.join(x['rel'] for x in g)))
P.append('\n== Files > 1 MB')
for r, s in sorted(big, key=lambda x: -x[1]):
    P.append('- %9d B  %s%s' % (s, r, '  [IGNORED]' if r in ignored.get(r.split('/')[0], []) else ''))
P.append('\n== Missing pairs / non-ascii paths / non-utf8 / empty')
for p in pairs:
    if not (p['ru_exists'] and p['en_exists']):
        P.append('- MISSING %s: ru=%s en=%s' % (os.path.basename(p['en']), p['ru_exists'], p['en_exists']))
P += ['- NONASCII/SPACE PATH `%s`' % x for x in nonascii]
P += ['- NON-UTF8 `%s` fffd=%d' % x for x in non_utf8]
P += ['- EMPTY DIR `%s`' % e for e in empty_dirs]
P.append('\n== Secrets by repo/kind (unique)')
c = collections.Counter((s[0], s[1]) for s in secrets)
for k, n in sorted(c.items()):
    P.append('- %s %s: %d' % (k[0], k[1], n))
P.append('\n== Non-ignored junk')
P += ['- JUNK `%s`' % j for j in junk if j.split('/')[0] not in ignored or j not in ignored[j.split('/')[0]]]
P.append('\n== Umbrella')
for k, v in md.items():
    if v['repo'] == '(root)':
        P.append('- %s: links=%d broken=%d' % (k, len(v['links']), sum(1 for l in v['links'] if l['status'] == 'broken')))
sys.stdout.reconfigure(encoding='utf-8')
P.append('\n== Missing translations and naming style (RU-only = no English version; EN-only = no Russian version)')
P += GITERR
for repo in summary:
    if repo == '(root)':
        continue
    pr = [p for p in pairs if p['ru'] and p['ru'].split('/')[0] == repo or p['en'].split('/')[0] == repo]
    ru_only = [p['ru'] for p in pr if p['ru'] and not p['en_exists']]
    en_only = [p['en'] for p in pr if not p['ru_exists']]
    dash = [p for p in pr if p['style'] == 'dash']
    P.append('- %s: pairs=%d dash-style=%d RU-only=%d EN-only=%d' % (repo, len(pr), len(dash), len(ru_only), len(en_only)))
    P += ['    RU-ONLY `%s`' % x for x in ru_only[:60]]
    P += ['    EN-ONLY `%s`' % x for x in en_only[:30]]
    P += ['    DASH-STYLE `%s`' % p['ru'] for p in dash[:45]]
for repo in summary:
    if repo == '(root)':
        continue
    mdr = {k: v for k, v in md.items() if v['repo'] == repo}
    bl = [(k, l) for k, v in mdr.items() for l in v['links'] if l['status'] == 'broken']
    if bl:
        P.append('\n== Broken links: %s (%d)' % (repo, len(bl)))
        P += ['- `%s:%d` -> `%s`' % (k, l['line'], l['target']) for k, l in bl[:45]]
    nx = []
    pr = [p for p in pairs if p['en'].split('/')[0] == repo]
    for p in pr:
        if p['ru_exists'] and p['en_exists'] and not (p['ru_links_en'] and p['en_links_ru']):
            nx.append('%s (ru->en:%s en->ru:%s)' % (p['en'], p['ru_links_en'], p['en_links_ru']))
    if nx:
        P.append('\n== Pairs without top cross-link: %s (%d)' % (repo, len(nx)))
        P += ['- ' + x for x in nx[:25]]
    ec = ['%s (%s)' % (p['en'], md[p['en']]['cyr_ratio']) for p in pr if p['en_exists'] and (md[p['en']]['cyr_ratio'] or 0) > 0.08]
    if ec:
        P.append('\n== English files with Cyrillic > 8%%: %s (%d)' % (repo, len(ec)))
        P += ['- ' + x for x in ec[:40]]
    rt = ['%s ru=%d en=%d x=%s' % (p['en'], p['ru_chars'], p['en_chars'], p['ratio']) for p in pr
          if p['ratio'] is not None and not (0.6 <= p['ratio'] <= 1.6)]
    if rt:
        P.append('\n== RU/EN size ratio outliers: %s (%d)' % (repo, len(rt)))
        P += ['- ' + x for x in rt[:30]]
    ph = collections.Counter()
    for v in mdr.values():
        for _, t in v['placeholders']:
            ph[t.lower()] += 1
    if ph:
        P.append('- PLACEHOLDERS %s: %s' % (repo, dict(ph)))
    jt = collections.Counter()
    for v in mdr.values():
        jt.update(v['jargon'])
    if jt:
        P.append('- JARGON %s: %s' % (repo, dict(jt)))
    lproot = collections.Counter()
    for f in repos[repo]:
        if not f['binary']:
            for m in LOCAL_PATH_RE.finditer(load_text(f)['text']):
                lproot['/'.join(re.split(r'[\\/]+', m.group(0))[:3])] += 1
    P.append('- LOCAL-PATH-ROOTS %s: %s' % (repo, dict(lproot.most_common(8))))
    out_md = {k: v['lp_outside'] for k, v in mdr.items() if v.get('lp_outside')
              and not any(w in k for w in ('tools-and-artifacts', 'provenance', 'workspace-map', 'sources-mirror',
                                            'local-mirror', '/index/', 'mirror-index', 'credits-and-history'))}
    out_code = {k: v for k, v in lp_all.items() if not k.endswith('.md')}
    P.append('- LOCAL-PATHS-OUTSIDE-PROVENANCE %s: md_files=%d hits=%d code_files=%d code_hits=%d' % (
        repo, len(out_md), sum(out_md.values()), len(out_code), sum(out_code.values())))
    P += ['    MD `%s`: %d' % (k, v) for k, v in sorted(out_md.items(), key=lambda kv: -kv[1])[:25]]
    P += ['    CODE `%s`: %d' % (k, v) for k, v in sorted(out_code.items(), key=lambda kv: -kv[1])[:25]]
    ig = ignored.get(repo, [])
    if ig:
        P.append('- IGNORED %s: %s' % (repo, ig[:30]))
    orph = [f['rel'] for f in repos[repo] if f['ext'] in IMG_EXT and img_refs[f['rel']] == 0]
    if orph:
        P.append('- ORPHAN IMAGES %s (%d): %s' % (repo, len(orph), orph[:30]))
P.append('\n== Secrets / privacy candidates (unique contexts)')
seen = set()
for s in secrets:
    keyv = (s[1], re.sub(r'\d+', '#', s[4])[:60])
    if keyv in seen:
        continue
    seen.add(keyv)
    P.append('- %s/%s `%s:%d`: %s' % (s[0], s[1], s[2], s[3], s[4].replace('|', '\\|')))
json.dump(dict(summary=summary, pairs=pairs,
               md={k: dict(v, jargon=dict(v['jargon']), local_paths=v['local_paths'][:50]) for k, v in md.items()},
               dup_groups=[[x['rel'] for x in g] for g in dup_groups], secrets=secrets, big=big, junk=junk),
          open(os.path.join(OUT, 'audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n'.join(P))
