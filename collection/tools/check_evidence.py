"""Offline regression checks for selected December 2026 claims. No camera or SD access."""
from pathlib import Path
import csv
import hashlib
import json
import re
import zipfile

root = Path(__file__).resolve().parents[1]
runs = root / 'z50-linux/research-2026-12/linux3/runs'


def read(p):
    return p.read_text(encoding='utf-8-sig', errors='replace')


def require(ok, message):
    if not ok:
        raise SystemExit('FAIL ' + str(message))


def check():
    for path, outputs, shown, rate in (
        ('v4w/mov0.txt', 120, 117, 21.3),
        ('live25/movie2.txt', 501, 404, 17.7),
        ('v4w/hd.txt', 100, 56, 25.1),
    ):
        text = read(runs / path)
        times = set(re.findall(fr'outputs={outputs}\b[^\n]*shown={shown}\s+playing=([\d.]+)s', text))
        require(len(times) == 1, path)
        seconds = float(times.pop())
        require(round(shown / seconds, 1) == rate, path)
        print(path, shown, '/', seconds, '=', rate, 'fps, dropped', outputs - shown)
        for lang in ('.md', '.ru.md'):
            doc = root / ('z50-linux/docs/dec2026/4K-PLAYBACK' + lang)
            row = next((s for s in read(doc).splitlines() if path in s), '')
            expected = f'| {outputs} | {shown} | {seconds:.3f} | {rate:.1f} |'
            require(expected in row.replace(',', '.'), doc)
    for name, delays in [('08-clksel-4k', [193657]), ('12-irq-4k-and-z50play4k', [190172, 189944])]:
        text = read(runs / ('diag-' + name + '.txt'))
        for delay in delays:
            require(f'submit_to_frame={delay}' in text, name)
            print(name, delay, 'us per 8 frames, equivalent', round(8e6/delay, 1), 'fps (wait only)')
    p = root / 'z50-qemu-emulator/workspace-2026-12-16/reports/s239-evidence/wv-og30-long/verified.json'
    q = json.loads(read(p))
    require([q[k] for k in ('codec', 'rate', 'frames', 'size', 'decoded')] ==
            ['h264', '30000/1001', 372, [3216, 2160], True], p)
    with (root / 'z50-ghidra/index/INDEX.csv').open('r', encoding='utf-8-sig', newline='') as f:
        addresses = {int(row['addr'], 16) for row in csv.DictReader(f)}
    require(len(addresses) == 51615, len(addresses))
    print('S239 QEMU and EG index verified')
    card = root / 'releases/linux/Z50-Linux-33B2-RETRO3-FULL'
    expected = {name: sha for sha, name in (s.split() for s in read(card/'SHA256.txt').splitlines())}
    require(len(expected) == 9, card)
    with zipfile.ZipFile(card/'Z50-Linux-33B2-RETRO3-FULL-card.zip') as z:
        names = [n for n in z.namelist() if not n.endswith('/')]
        require(sorted(names) == sorted(expected), card)
        for name in names:
            require(hashlib.sha256(z.read(name)).hexdigest() == expected[name], name)
    print('Original Linux ZIP verified, 9 entries. Desktop layers required separately.')
    retro = root/'z50-linux/research-2026-12/sega-builds-logs/20261216-005907'
    for test, tag, totals in [('AUDIO', 'SNES', (15039, 753, 90)),
                                ('NTSC', 'SNES', (15030, 904, 564)),
                                ('SEGA', 'MD', (35066, 2085, 1350))]:
        log = read(retro/f'QEMU-{test}.log')
        if tag == 'MD':
            require('MEASURED' in log, test)
            log = log.split('MEASURED', 1)[1]
        stats = re.findall(tag + r' ms=(\d+) frames=(\d+) displayed=(\d+)', log)
        times, ticks, sends = (sum(map(int, column)) for column in zip(*stats))
        require((times, ticks, sends) == totals, test)
        drops = re.findall(tag + r' PCM queued=\d+ dropped=(\d+)', log)
        require(drops == ['0'] * len(stats), test)
        print('RETRO3 original QEMU', test, round(1000*ticks/times, 2), 'ticks/s',
              round(1000*sends/times, 2), 'display sends/s, dropped=0')
    desktop = card.parent / 'Z50-Linux-33B2-RETRO3-desktop'
    archive = desktop/'Z50-Linux-33B2-RETRO3-desktop.zip'
    layers = {'DESK3D.SFS', 'MEDIA3D.SFS'}
    checks = {n: h for h,n in (s.split() for s in read(desktop/'SHA256.txt').splitlines())}
    require(set(checks) == set(expected) | layers, desktop)
    for name in expected:
        require(checks[name] == expected[name], name)
    sdk = json.loads(read(card.parent/'build-kit-stageB2/kit/sha256.json'))
    for name in layers:
        require(checks[name] == sdk['runs/v3d/release/' + name], name)
    with zipfile.ZipFile(archive) as z:
        require(sorted(z.namelist()) == sorted(checks), archive)
        for name in checks:
            with z.open(name) as entry:
                require(hashlib.file_digest(entry, 'sha256').hexdigest() == checks[name], name)
    print('PASS Linux desktop 11 files')
    ya = root/'z50-sd-mods/experiments/ya-isp'
    kit = root/'releases/firmware/EG1630YA-candidate'
    patch = json.loads(read(ya/'YA.json'))
    for mode in (0, 1):
        reports = [json.loads(read(ya/f'report/early-ab-{tag}-{mode}.json')) for tag in ('xz', 'ya')]
        old, new = reports
        require(old['fw'] == patch['base']['sha256'] and new['fw'] == patch['target']['sha256'], ya)
        require(old['restore'] == new['restore'] == 350 and old['cancel'] == new['cancel'] == 380, mode)
        require('WAIT ISP4' in old['labels'][-1][1] and 'YA ISP READY' in new['labels'][-1][1], mode)
        require(new['labels'][-1][0] == 354, mode)
    files = json.loads(read(root/'z50-sd-mods/builds/sd-menu-xz/kit.sha256.json'))
    files['EG1630YA.BIN'] = patch['target']['sha256']
    with zipfile.ZipFile(kit/'YA-card.zip') as z:
        require(sorted(z.namelist()) == sorted([*files, 'MODS/LOGS/']), kit)
        for name in files:
            require(hashlib.sha256(z.read(name)).hexdigest() == files[name], name)
    print('PASS YA kit and early-entry comparisons (Unicorn)')
    for line in read(kit/'SHA256.txt').splitlines():
        checksum, name = line.split()
        require(hashlib.sha256((kit/name).read_bytes()).hexdigest() == checksum, name)
    with zipfile.ZipFile(kit/'Z50-YA-builder.zip') as z:
        names = set(z.namelist())
        require('z50-sd-mods/BUILD-YA.cmd' in names, 'missing launcher')
        require(not any(n.lower().endswith('.bin') for n in names), 'firmware in builder')
        for name in names:
            src = root / name
            if src.parent == root/'z50-sd-mods' and src.name.startswith('README'):
                src = src.with_name(src.name.replace('README', 'YA'))
            require(z.read(name) == src.read_bytes(), 'Outdated builder file ' + name)
    print('PASS standalone builder and release hashes')
    for lang in ('.md', '.ru.md'):
        doc = root / ('README' + lang)
        text = read(doc).replace(',', '.')
        for marker in ('YA-card.zip', 'BUILD-YA.cmd', 'Z50-YA-builder.zip', '21.3', '17.7', '42.1', 'pcm33', 'S239', 'C2.60', 'z50-sapp/', 'build_retro3.py'):
            require(marker in text, str(doc) + ' missing ' + marker)
        for stale in ('2.1 fps so far', 'пока ≈2.1', '9 card files +', 'recording, menus and live picture do not work',
                      'запись, меню и живая картинка не работают', 'полностью (47 052', 'fully decompiled (47.052'):
            require(stale not in text, str(doc) + ' stale ' + stale)
    print('PASS selected claims. Camera testing and archive-wide verification are outside this check.')


if __name__ == '__main__':
    check()
