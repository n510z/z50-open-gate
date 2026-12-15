#!/bin/sh
# BlueZ names its directories after MAC addresses. FAT/exFAT cannot store
# their colons. Only format a newly created regular file in the RAM overlay.
set -eu
B=/bin/busybox
root=/run/z50-x/root
dest=$root/var/lib/z50-private/bluetooth
card=/run/z50-log/Z50LINUX
image=$card/BTSTORE.IMG
size=8
if [ "${1:-}" = home ]; then
    dest=$root/home/desktop
    image=$card/HOME95.IMG
    size=32
fi
$B grep -Fq " $dest " /proc/self/mounts && exit 0
$B mkdir -p "$card"
if [ ! -e "$image" ]; then
    tmp=$($B mktemp "$root/run/btstore.XXXXXX")
    staged=$($B mktemp "$card/BTS.XXXXXX")
    trap '$B rm -f "$tmp" "$staged"' EXIT
    $B dd if=/dev/zero of="$tmp" bs=1M count="$size" 2>/dev/null
    $B chroot "$root" /usr/sbin/mke2fs -q -F -t ext2 -m 0 "/run/${tmp##*/}"
    $B cp "$tmp" "$staged"
    $B sync
    $B mv "$staged" "$image"
fi
$B mount -t ext4 -o loop,rw,sync,nodev,nosuid,noexec "$image" "$dest"
$B chmod 700 "$dest"
if [ "${1:-}" = home ]; then $B chown 1000:1000 "$dest"; fi
