#!/usr/bin/env python3
"""Rewrite relative links BETWEEN repositories into absolute GitHub URLs.

While the repositories are sibling folders, a link such as `../../z50-linux/README.ru.md` works.
Once every folder is its own GitHub repository, such links break. Run this script on a COPY of the
collection right before publishing:

    python rewrite_cross_links.py <collection_root> <owner> [--apply] [--branch HEAD]

- <owner>            GitHub user or organization that will contain the repositories
- links that stay INSIDE a repository are never touched
- umbrella files at the collection root (README.md, TIMELINE.md ...) link into repositories, so
  every repository link there is rewritten as well
- already absolute URLs are left alone (the script is idempotent)
- line endings are preserved; without --apply it only prints what would change
"""
import os
import re
import sys

ROOT = os.path.normpath(os.path.abspath(sys.argv[1]))
OWNER = sys.argv[2]
APPLY = '--apply' in sys.argv
BRANCH = sys.argv[sys.argv.index('--branch') + 1] if '--branch' in sys.argv else 'HEAD'

LINK = re.compile(r'(\]\(\s*<?)([^)\s<>]+?)(#[^)\s<>]*)?(\s*(?:["\'][^"\']*["\'])?\s*\))')
REF = re.compile(r'(^\s{0,3}\[[^\]]+\]:\s*<?)(\S+?)(#[^\s)>]+)?(>?\s*$)', re.M)


def rel(p, root):
    return os.path.relpath(p, root).replace(os.sep, '/')


repos = {d for d in os.listdir(ROOT) if os.path.isdir(os.path.join(ROOT, d))}
files = []
for dp, dns, fns in os.walk(ROOT):
    dns[:] = [d for d in dns if d != '.git']
    files += [os.path.join(dp, f) for f in fns if f.lower().endswith('.md')]

stats = {'cross_rewritten': 0, 'inside': 0, 'external': 0, 'suspicious': 0}


def rewrite(target):
    """Return (new_target_or_None_if_unchanged, category)."""
    if re.match(r'^(?:[a-z][a-z0-9+.-]*:|[A-Za-z]:[\\/]|//|#)', target, re.I):
        return None, 'external'
    path, _, frag = target.partition('#')
    norm = os.path.normpath(path.replace('\\', '/'))
    if norm.startswith('..') or norm.startswith('/'):
        return None, 'suspicious'
    return norm, frag, None


changed_files = 0
for p in sorted(files):
    md_rel = rel(p, ROOT)
    md_repo = md_rel.split('/')[0] if '/' in md_rel else None
    with open(p, encoding='utf-8', newline='') as fh:
        text = fh.read()
    edits = []

    def sub(m):
        target = m.group(2)
        if re.match(r'^(?:[a-z][a-z0-9+.-]*:|[A-Za-z]:[\\/]|//|#)', target, re.I):
            stats['external'] += 1
            return m.group(0)
        path, sep, frag = target.partition('#')
        full = os.path.normpath(os.path.join(os.path.dirname(p), path.replace('\\', '/')))
        try:
            inside_collection = os.path.commonpath([full, ROOT]) == ROOT
        except ValueError:
            inside_collection = False
        if not inside_collection:
            stats['suspicious'] += 1
            return m.group(0)
        target_rel = rel(full, ROOT)
        parts = target_rel.split('/')
        target_repo = parts[0]
        if target_repo == md_repo or target_repo not in repos:
            stats['inside'] += 1
            return m.group(0)
        inner = '/'.join(parts[1:])
        if not inner:
            url = 'https://github.com/%s/%s' % (OWNER, target_repo)
        elif os.path.isdir(full):
            url = 'https://github.com/%s/%s/tree/%s/%s' % (OWNER, target_repo, BRANCH, inner)
        else:
            url = 'https://github.com/%s/%s/blob/%s/%s' % (OWNER, target_repo, BRANCH, inner)
        if frag:
            url += '#' + frag
        stats['cross_rewritten'] += 1
        if url != target:
            edits.append('%s: %s -> %s' % (md_rel, target, url))
        return m.group(1) + url + m.group(4)

    def sub_ref(m):
        target = m.group(2)
        if re.match(r'^(?:[a-z][a-z0-9+.-]*:|[A-Za-z]:[\\/]|//|#)', target, re.I):
            stats['external'] += 1
            return m.group(0)
        full = os.path.normpath(os.path.join(os.path.dirname(p), target.replace('\\', '/')))
        try:
            inside_collection = os.path.commonpath([full, ROOT]) == ROOT
        except ValueError:
            inside_collection = False
        if not inside_collection:
            stats['suspicious'] += 1
            return m.group(0)
        target_rel = rel(full, ROOT)
        parts = target_rel.split('/')
        target_repo = parts[0]
        if target_repo == md_repo or target_repo not in repos:
            stats['inside'] += 1
            return m.group(0)
        inner = '/'.join(parts[1:])
        url = ('https://github.com/%s/%s' % (OWNER, target_repo) if not inner else
               'https://github.com/%s/%s/blob/%s/%s' % (OWNER, target_repo, BRANCH, inner))
        stats['cross_rewritten'] += 1
        if url != target:
            edits.append('%s: %s -> %s' % (md_rel, target, url))
        return m.group(1) + url + (m.group(3) or '') + m.group(4)

    new = REF.sub(sub_ref, LINK.sub(sub, text))
    if new != text:
        changed_files += 1
        if APPLY:
            with open(p, 'w', encoding='utf-8', newline='') as fh:
                fh.write(new)
    for e in edits:
        print('  ' + e)
print('repos=%d md_files=%d changed_files=%d stats=%s applied=%s' % (
    len(repos), len(files), changed_files, stats, APPLY))
