#!/bin/sh
# Build on a scratch overlay of the VM that produced the R99/R102 kernel.
set -eu
mount --make-rprivate /
mkdir -p /w
modprobe ext4
mountpoint -q /w || mount -t ext4 /dev/vda /w
src=/w/r76-src
out=/w/r85-wifi-out
cd "$src"
grep -q /community /etc/apk/repositories || sed 's@/main@/community@' /etc/apk/repositories | head -1 >> /etc/apk/repositories
apk add --no-progress build-base gcc-arm-none-eabi binutils-arm-none-eabi bc bison flex perl openssl-dev elfutils-dev patch
mount --bind /w/r87-sdhci-milbeaut.c "$src/drivers/mmc/host/sdhci-milbeaut.c"
export ARCH=arm CROSS_COMPILE=arm-none-eabi- KBUILD_BUILD_USER=z50 KBUILD_BUILD_HOST=builder KBUILD_BUILD_VERSION=1 KBUILD_BUILD_TIMESTAMP=2026-11-22T00:00:00Z
if echo '30534efe756ee9b3d0c83e56f5241e059da27312116bd80e9c519218c0c8326a  /w/r85-wifi-out/arch/arm/boot/Image' | sha256sum -c -; then
	patch -p1 < /tmp/z50-sd-handover-time.patch
	make O="$out" -j4 Image
fi
echo '3a66bcbb72b408c61150dd9f1f840ed26bbb6faa3fed0fad0013b86171237fd4  /w/r85-wifi-out/arch/arm/boot/Image' | sha256sum -c -
cp /tmp/z50_h264_platform.c drivers/soc/z50_h264_platform.c
cp /tmp/z50_h264_regs.c /tmp/z50_h264_regs.h drivers/soc/
grep -qF 'obj-y += z50_h264_regs.o' drivers/soc/Makefile || echo 'obj-y += z50_h264_regs.o' >> drivers/soc/Makefile
grep -qF 'obj-y += z50_h264_platform.o' drivers/soc/Makefile || echo 'obj-y += z50_h264_platform.o' >> drivers/soc/Makefile
if [ "${GEVG_MEMORY_PROBE:-0}" = 1 ]; then
	cp /tmp/z50_gevg_platform.c /tmp/z50_gevg_fill.c /tmp/z50_gevg_fill.h /tmp/z50_gevg_submit.c /tmp/z50_gevg_submit.h drivers/soc/
	grep -qF 'obj-y += z50_gevg_platform.o z50_gevg_fill.o' drivers/soc/Makefile ||
		echo 'obj-y += z50_gevg_platform.o z50_gevg_fill.o' >> drivers/soc/Makefile
	grep -qF 'z50_gevg_submit.o' drivers/soc/Makefile ||
		echo 'obj-y += z50_gevg_submit.o' >> drivers/soc/Makefile
fi
make O="$out" -j4 zImage
grep -w z50_h264_probe "$out/System.map"
sha256sum "$out/arch/arm/boot/Image"
