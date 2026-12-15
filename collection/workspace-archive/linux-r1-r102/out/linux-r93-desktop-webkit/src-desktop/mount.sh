#!/bin/sh
# The kernel and initrd specify the digest. The SD supplies the read-only image.
set -eu
B=/bin/busybox
base=/run/z50-x
root=$base/root
$B mkdir -p "$base"
$B mount -t tmpfs -o size=192m,mode=0755 tmpfs "$base"
$B mkdir -p "$base/lower" "$base/upper" "$base/work" "$root"
if [ -b "$1" ]; then flags=ro; else flags=loop,ro; fi
$B mount -t squashfs -o "$flags" "$1" "$base/lower"
$B mount -t overlay overlay -o "lowerdir=$base/lower,upperdir=$base/upper,workdir=$base/work" "$root"
cd "$root"
$B mkdir -p dev/pts dev/shm proc sys tmp/.X11-unix run/user/1000 run/z50-control tmp home/desktop opt/z50
$B chmod 1777 tmp tmp/.X11-unix dev/shm
$B chmod 700 run/user/1000
$B chown 1000:1000 run/user/1000
$B mount -t proc -o nosuid,nodev,noexec proc proc
$B mount -t sysfs -o ro,nosuid,nodev,noexec sysfs sys
$B mount -t devpts -o newinstance,ptmxmode=0666,mode=0620,gid=5 devpts dev/pts
$B ln -sf pts/ptmx dev/ptmx
for node in null zero full random urandom tty; do
    $B touch "dev/$node"
    $B mount -o bind "/dev/$node" "dev/$node"
done
$B ln -sf /proc/self/fd dev/fd
$B cat /etc/z50-desktop/jwmrc > home/desktop/.jwmrc
$B cp /etc/z50-desktop/*.py /etc/z50-desktop/session.sh opt/z50/
$B mkfifo -m 600 run/user/1000/pointer
$B chown 1000:1000 run/user/1000/pointer
$B mkdir -p run/net
# DHCP replaces resolv.conf atomically. Expose just the periodically copied resolver file.
$B rm -f etc/resolv.conf
$B ln -s /run/net/resolv.conf etc/resolv.conf
$B chmod 755 run/net
$B chmod 1777 tmp
