"""Verify a card kit without hardware: file hashes, then a QEMU boot of its kernel and initramfs.

Usage: python verify_kit.py KIT_DIRECTORY
The serial log lands in out/camera-runs/<kit name>-qemu.log.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(os.path.dirname(os.path.abspath(__file__)))  # keep the drive letter: QEMU cannot open UNC paths


def main():
    kit = Path(os.path.abspath(sys.argv[1]))
    manifest = json.loads((kit / 'manifest.json').read_text(encoding='utf-8'))
    for name, spec in manifest['card_root'].items():
        data = (kit / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != spec['sha256'] or len(data) != spec['bytes']:
            raise SystemExit(f'hash mismatch: {name}')
    if (kit / 'INITRD.GZ').read_bytes() != (kit / 'release/initramfs.cpio.gz').read_bytes():
        raise SystemExit('INITRD.GZ differs from release/initramfs.cpio.gz')
    print('kit hashes verified:', kit.name)
    candidates = [os.environ.get('Z50_QEMU', ''), str(ROOT / 'buildenv/z50-go-sdk/qemu/qemu-system-arm.exe'),
                  str(Path.home() / 'AppData/Local/Temp/z50-go-sdk/qemu/qemu-system-arm.exe')]
    qemu = next((Path(c) for c in candidates if c and Path(c).is_file()), None)
    if qemu is None:
        raise SystemExit('QEMU not found; set Z50_QEMU to qemu-system-arm.exe')
    work = kit / 'qemu'
    work.mkdir(exist_ok=True)
    # Short relative names: QEMU on Windows fails on the long UNC form of the share.
    shutil.copyfile(kit / 'release/zImage', work / 'zImage')
    shutil.copyfile(kit / 'INITRD.GZ', work / 'initrd.gz')
    log = work / 'serial.log'
    if log.exists():
        log.unlink()
    cmd = [str(qemu), '-M', 'virt,highmem=off', '-cpu', 'cortex-a7', '-smp', '2', '-m', '2048',
           '-kernel', 'zImage', '-initrd', 'initrd.gz', '-append',
           'console=ttyAMA0 rdinit=/init z50.testcpus=2', '-display', 'none', '-monitor', 'none',
           '-serial', 'file:serial.log']
    proc = subprocess.Popen(cmd, cwd=work)
    needed = [b'stage=selftest.pass cpus=2', b'stage=bluetooth.core socket=ready']
    try:
        for _ in range(150):
            time.sleep(1)
            output = log.read_bytes() if log.exists() else b''
            if all(mark in output for mark in needed):
                break
            if b'Kernel panic' in output or proc.poll() is not None:
                raise SystemExit(output[-3000:].decode(errors='replace'))
        else:
            raise SystemExit('QEMU boot verification timed out; log: ' + str(log))
    finally:
        proc.terminate()
        proc.wait()
    target = ROOT / 'out/camera-runs' / (kit.name + '-qemu.log')
    shutil.copyfile(log, target)
    shutil.rmtree(work)
    print('QEMU: SMP self-test and Bluetooth core passed; log:', target)


if __name__ == '__main__':
    main()
