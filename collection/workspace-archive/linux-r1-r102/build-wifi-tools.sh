#!/bin/sh
# Run in the Alpine build VM. Produce the ARMv7 userspace for the camera.
set -eu
root=${1:?Alpine armv7 root}
tarfile=${2:?output tar file}
mkdir -p "$root/etc/apk/keys"
cp /etc/apk/repositories "$root/etc/apk/"
cp /usr/share/apk/keys/armv7/* "$root/etc/apk/keys/"
apk --root "$root" --arch armv7 --initdb --no-scripts --no-cache add busybox iw wpa_supplicant wireless-regdb
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
collect() {
    local name dep candidate
    name=$1
    [ ! -e "$stage/$name" ] || return 0
    mkdir -p "$stage/$(dirname "$name")"
    cp -L "$root/$name" "$stage/$name"
    for dep in $(arm-none-eabi-readelf -d "$root/$name" | sed -n 's/.*Shared library: \[\([^]]*\)\].*/\1/p'); do
        for candidate in "lib/$dep" "usr/lib/$dep"; do
            if [ -f "$root/$candidate" ]; then collect "$candidate"; break; fi
        done
        [ -e "$stage/$candidate" ] || exit 1
    done
}
for app in bin/busybox usr/sbin/iw sbin/wpa_cli sbin/wpa_supplicant lib/ld-musl-armhf.so.1; do collect "$app"; done
mkdir -p "$stage/lib/firmware"
cp "$root"/lib/firmware/regulatory.db* "$stage/lib/firmware/"
(cd "$stage" && find . -type f | sort | tar -cf "$tarfile" -T -)
