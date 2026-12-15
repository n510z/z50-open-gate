"""USB console helper for the Z50 Linux debug shell (COM port, 115200).

Usage:
  python bt_console.py cmd "bt status" "ls /run" ...   run shell commands, print output
  python bt_console.py upload LOCAL REMOTE              replace a file on the camera (needs the R77 console)
  python bt_console.py install KIT_DIR                  upload changed boot files of a kit to the card and activate them
  python bt_console.py log NAME COMMAND...              like cmd, also saved to out/camera-runs/NAME.txt
The camera appears as a CDC ACM port with VID 0x0525, PID 0xa4a7.
"""
import base64
import hashlib
import sys
import time
import json
import re
from pathlib import Path

import serial
from serial.tools import list_ports

ROOT = Path(__file__).resolve().parent
PROMPT = b'z50> '
# 3072 base64 characters leave room for the command in a canonical tty line.
UPLOAD_CHUNK = 2304


def camera_port():
    for p in list_ports.comports():
        if (p.vid, p.pid) == (0x0525, 0xa4a7):
            return p.device
    raise SystemExit('camera USB console not found (VID 0525 PID a4a7)')


class Console:
    def __init__(self):
        self.port = serial.Serial(camera_port(), 115200, timeout=0.1, write_timeout=5)
        self.port.write(b'\n')
        time.sleep(0.3)
        self.port.read(65536)

    def read_until(self, markers, timeout):
        end = time.monotonic() + timeout
        data = b''
        while time.monotonic() < end:
            data += self.port.read(self.port.in_waiting or 1)
            text = data.replace(b'\r\r\n', b'\n').replace(b'\r', b'')
            for marker in markers:
                if marker in text:
                    return text.decode(errors='replace'), marker
        return data.replace(b'\r', b'').decode(errors='replace'), None

    def run(self, command, timeout=10):
        self.port.write((command + '\n').encode())
        text, marker = self.read_until([PROMPT], timeout)
        lines = text.split('\n')
        if lines and lines[0].strip() == command:
            lines = lines[1:]
        while lines and lines[-1].strip().endswith('z50>'):
            lines[-1] = lines[-1].strip()[:-4].strip()
            if not lines[-1]:
                lines.pop()
        return '\n'.join(lines)

    def upload(self, local, remote):
        self.upload_bytes(Path(local).read_bytes(), remote)

    def upload_bytes(self, data, remote):
        digest = hashlib.sha256(data).hexdigest()
        reply = self.run(f'upload begin {remote} {len(data)}', 30)
        if 'ready' not in reply:
            raise SystemExit(f'upload begin: {reply}')
        seq = 0
        for offset in range(0, len(data), UPLOAD_CHUNK):
            chunk = base64.b64encode(data[offset:offset + UPLOAD_CHUNK]).decode()
            for attempt in range(5):
                reply = self.run(f'upload data {seq} {chunk}', 30)
                if reply.strip() in (f'ok {seq + 1}', f'again {seq + 1}'):
                    break
                if reply.strip().startswith('again') or 'error' in reply:
                    raise SystemExit(f'upload data {seq}: {reply}')
            else:
                raise SystemExit(f'upload data {seq}: no acknowledgement ({reply!r})')
            seq += 1
            if seq % 200 == 0:
                print(f'  {min(offset + UPLOAD_CHUNK, len(data))}/{len(data)} bytes', flush=True)
        reply = self.run(f'upload end {digest}', 120)
        print(reply)
        if digest not in reply or not reply.startswith('saved'):
            raise SystemExit('upload end failed')


def install_desktop(console, kit, directory, existing):
    manifest = json.loads((kit/'manifest.json').read_text())['card_root']
    for name, spec in manifest.items():
        if name != 'YT101.ZIP' and not re.fullmatch(r'M[0-9A-F]{7}\.[0-9]{3}', name):
            continue
        data = (kit/name).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != spec['sha256'] or len(data) != spec['bytes']:
            raise SystemExit('media part differs from manifest: ' + name)
        remote = directory + '/' + name
        if name in existing and digest in console.run('sha256 ' + remote, 120).split():
            continue
        console.upload_bytes(data, remote)
        if digest not in console.run('sha256 ' + remote, 120).split():
            raise SystemExit('media layer read-back failed: ' + name)
    image = kit / 'DESK93.SFS'
    spec = manifest.get(image.name)
    if not spec:
        return
    with image.open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
        if digest != spec['sha256'] or image.stat().st_size != spec['bytes']:
            raise SystemExit('desktop image does not match the release manifest')
        if image.name in existing:
            result = console.run(f'sha256 {directory}/{image.name}', 180)
            if digest in result.split():
                return
        source.seek(0)
        number = 0
        while part := source.read(16 << 20):
            name = f'X{digest[:7].upper()}.{number:03d}'
            remote = f'{directory}/{name}'
            want = hashlib.sha256(part).hexdigest()
            if name not in existing or want not in console.run('sha256 ' + remote, 90).split():
                console.upload_bytes(part, remote)
                if want not in console.run('sha256 ' + remote, 90).split():
                    raise SystemExit('desktop part read-back failed: ' + name)
            number += 1
    print('Verified desktop image parts on the card')


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    console = Console()
    mode = sys.argv[1]
    if mode == 'cmd':
        for command in sys.argv[2:]:
            print(f'z50> {command}')
            print(console.run(command, 120 if command.startswith('bt ') else 15))
    elif mode == 'log':
        name, commands = sys.argv[2], sys.argv[3:]
        out = [f'boot_id {console.run("cat /proc/sys/kernel/random/boot_id")}']
        for command in commands:
            out.append(f'z50> {command}\n{console.run(command, 120 if command.startswith("bt ") else 20)}')
        text = '\n'.join(out)
        target = ROOT / 'out/camera-runs' / f'{name}.txt'
        target.write_text(text, encoding='utf-8')
        print(text)
        print('saved', target)
    elif mode == 'upload':
        console.upload(sys.argv[2], sys.argv[3])
    elif mode == 'install':
        kit = Path(sys.argv[2])
        names = ['SAPP.BIN', 'INITRD.GZ', 'ZIMAGE', 'Z50.DTB', 'LNXSTG.BIN']
        selected = set(sys.argv[3:] or names)
        if selected.difference(names):
            raise SystemExit('unknown boot file selected')
        directory = '/run/z50-log'
        existing = set(console.run(f'ls {directory}', 30).splitlines())
        if not set(names).issubset(existing) or any(n + '.new' in existing for n in names):
            raise SystemExit('card boot set is missing or another upload is staged')
        manifest = json.loads((kit / 'manifest.json').read_text())['card_root']
        hashes = {}
        boot_data = {}
        for name in names:
            data = (kit / name).read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            spec = manifest.get(name, {})
            if spec.get('bytes') != len(data) or spec.get('sha256') != digest:
                raise SystemExit('boot file differs from the release manifest: ' + name)
            hashes[name] = digest
            boot_data[name] = data

        def mismatched():
            reply = console.run('sha256 ' + ' '.join(f'{directory}/{n}' for n in names), 45)
            seen = {v[1]: v[0] for line in reply.splitlines() if len(v := line.split()) == 2}
            if any(f'{directory}/{n}' not in seen for n in names):
                raise SystemExit('could not verify camera card hashes: ' + reply)
            return [n for n in names if seen[f'{directory}/{n}'] != hashes[n]]

        changed = mismatched()
        if set(changed).difference(selected):
            raise SystemExit('also required for this boot set: ' + ', '.join(n for n in changed if n not in selected))
        install_desktop(console, kit, directory, existing)
        for n in changed:
            staged = f'{directory}/{n}.new'
            console.upload_bytes(boot_data[n], staged)
            if hashes[n] not in console.run('sha256 ' + staged, 120).split():
                raise SystemExit('staged boot file failed read-back: ' + n)
        if changed:
            reply = console.run('activate', 120)
            if not reply.startswith('activated '):
                raise SystemExit('activation failed: ' + reply)
            print(reply)
        if remaining := mismatched():
            raise SystemExit('card verification failed: ' + ', '.join(remaining))
        print('Verified all five boot files on the camera card')

if __name__ == '__main__':
    main()
