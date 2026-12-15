"""Boot the release kernel and Wi-Fi userspace on a Cortex-A7 without VFP."""
import argparse
import gzip
from pathlib import Path
import shutil
import subprocess
import tempfile

from pack import entry


PROBE = b"""#!/bin/busybox sh
set -e
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox grep -m1 Features /proc/cpuinfo
/bin/busybox ip link set lo up
/bin/busybox ip link show dev lo
/usr/sbin/iw --version
/usr/sbin/iw dev
/sbin/wpa_supplicant -v
/sbin/wpa_cli -v
/bin/busybox mkdir -p /run/z50-wifi
/sbin/wpa_supplicant -g /run/z50-wifi/wlan0 &
pid=$!
for tick in 1 2 3 4 5; do
    [ -S /run/z50-wifi/wlan0 ] && break
    /bin/busybox sleep 1
done
/sbin/wpa_cli -p /run/z50-wifi -s /run/z50-wifi -i wlan0 ping | /bin/busybox grep -x PONG
kill "$pid"
/bin/busybox sh -n /etc/wifi-dhcp.sh
/bin/busybox --list | /bin/busybox grep -x udhcpc
/bin/busybox --list | /bin/busybox grep -x nslookup
/bin/busybox --list | /bin/busybox grep -x wget
echo Z50-WIFI-USERSPACE-PASS
/bin/busybox poweroff -f
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("qemu", type=Path)
    parser.add_argument("kit", type=Path)
    args = parser.parse_args()
    qemu = args.qemu.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copyfile(args.kit / "release/zImage", work / "zImage")
        shutil.copyfile(args.kit / "INITRD.GZ", work / "initrd.gz")
        # Linux accepts consecutive compressed newc archives. Keep the release
        # archive byte-for-byte intact and add only a temporary init for QEMU.
        probe = entry("wifi-probe", 0o100755, PROBE) + entry("TRAILER!!!", 0)
        with (work / "initrd.gz").open("ab") as initrd:
            initrd.write(gzip.compress(probe, mtime=0))
        cmd = [str(qemu), "-M", "virt,highmem=off",
               "-cpu", "cortex-a7,neon=off,vfp-d32=off,vfp=off",
               "-m", "512", "-smp", "1", "-nic", "none", "-display", "none",
               "-monitor", "none", "-serial", "stdio", "-no-reboot",
               "-kernel", "zImage", "-initrd", "initrd.gz",
               "-append", "console=ttyAMA0 rdinit=/wifi-probe panic=1"]
        result = subprocess.run(cmd, cwd=work, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=90)
        output = result.stdout.decode(errors="replace")
        print(output)
        if result.returncode or "Z50-WIFI-USERSPACE-PASS" not in output.splitlines():
            raise SystemExit("Wi-Fi userspace failed to run on the release kernel")


if __name__ == "__main__":
    main()
