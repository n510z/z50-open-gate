#!/bin/sh
set -eu
# Build on a native Linux filesystem. Argument: extracted Buildroot 2025.02.19.
src=$(CDPATH= cd -- "$1" && pwd)
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
work=${Z50_BUILD_DIR:-"$HOME/z50-buildroot"}
mkdir -p "$work/overlay/usr/bin" "$work/overlay/etc/init.d"
install -m755 "$here/out/z50-gui" "$work/overlay/usr/bin/z50-gui"
cat > "$work/overlay/etc/init.d/S95z50gui" <<'INIT'
#!/bin/sh
case "$1" in
    start) start-stop-daemon -S -b -m -p /var/run/z50-gui.pid -x /usr/bin/z50-gui ;;
    stop) start-stop-daemon -K -p /var/run/z50-gui.pid ;;
esac
INIT
chmod 755 "$work/overlay/etc/init.d/S95z50gui"
cp "$here/bluetooth_defconfig" "$work/z50_defconfig"
printf 'BR2_ROOTFS_OVERLAY="%s"\n' "$work/overlay" >> "$work/z50_defconfig"
make -C "$src" O="$work" BR2_DEFCONFIG="$work/z50_defconfig" defconfig
make -C "$src" O="$work"
