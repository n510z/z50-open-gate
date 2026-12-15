#!/bin/sh
set -eu
# build-kernel.sh REPOSITORY PROFILE MEASUREMENTS_JSON RELEASE_DIRECTORY
repo=$(cd "$1" && pwd)
profile=$2
measurements=$(realpath "$3")
release=$(realpath -m "$4")
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
revision=fdb6fcb41cc741ad5eaa7995f278dfcb94fdf795
export ARCH=arm CROSS_COMPILE=${CROSS_COMPILE:-arm-linux-gnueabihf-}
out=${Z50_KERNEL_DIR:-"$HOME/z50-kernel-6.1.176"}
mkdir -p "$out"
exec 9>"$out/.z50-build.lock"
flock 9
src=$(mktemp -d)
git -C "$repo" worktree add --detach "$src" "$revision"
trap 'git -C "$repo" worktree remove --force "$src"' EXIT
git -C "$src" apply "$here/milbeaut-smp-bounds.patch"
git -C "$src" apply "$here/kernel-stages.patch"
export KBUILD_BUILD_USER=z50 KBUILD_BUILD_HOST=builder KBUILD_BUILD_VERSION=1
KBUILD_BUILD_TIMESTAMP=$(git -C "$src" show -s --format=%cI HEAD)
export KBUILD_BUILD_TIMESTAMP
make -C "$src" O="$out" multi_v7_defconfig
"$src/scripts/config" --file "$out/.config" -e ARCH_MILBEAUT -e ARCH_MILBEAUT_M10V -e SMP -e HIGHMEM -d SUSPEND -d HIBERNATION -d HOTPLUG_CPU -e BLK_DEV_INITRD -e RD_GZIP -e FB -e FB_SIMPLE -e FAT_FS -e VFAT_FS -e EXFAT_FS -e NLS_ASCII -e NLS_CODEPAGE_437 -e NLS_ISO8859_1 -e NLS_UTF8 -e PROC_PAGE_MONITOR -e AUTO_ZRELADDR
(cd "$out" && "$src/scripts/kconfig/merge_config.sh" -m .config "$here/bluetooth.config")
make -C "$src" O="$out" olddefconfig
make -C "$src" O="$out" -j"$(getconf _NPROCESSORS_ONLN)" zImage
(cd "$here" && mkdir -p out && GOOS=linux GOARCH=arm GOARM=7,softfloat CGO_ENABLED=0 go build -trimpath -ldflags='-s -w' -o out/z50-gui . && python3 pack.py)
python3 "$here/release.py" "$profile" "$measurements" "$release" "$out" "$revision"
