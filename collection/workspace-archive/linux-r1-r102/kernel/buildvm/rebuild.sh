#!/bin/sh
set -eu
cd /w/linux-6.1.176
wget -q -O /w/z50k/kernel/z50-sapp.config http://10.0.2.2:8000/z50-sapp.config
export ARCH=arm CROSS_COMPILE=arm-none-eabi- KBUILD_BUILD_USER=z50 KBUILD_BUILD_HOST=builder KBUILD_BUILD_VERSION=1 KBUILD_BUILD_TIMESTAMP=2026-11-20T00:00:00Z
make -s O=out allnoconfig KCONFIG_ALLCONFIG=/w/z50k/kernel/z50-sapp.config
for f in $(grep -v '^#' /w/z50k/kernel/z50-sapp.config | grep =y | cut -d= -f1); do grep -q "^$f=y" out/.config || echo "MISSING $f"; done
time make -s O=out -j8 zImage
ls -la out/arch/arm/boot/
echo BUILD_OK
