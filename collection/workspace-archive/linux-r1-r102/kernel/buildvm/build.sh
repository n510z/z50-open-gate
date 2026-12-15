#!/bin/sh
set -eu
cd /w
rm -rf z50k && wget -q -O- http://10.0.2.2:8000/z50k.tar | tar xf -
cd /w/linux-6.1.176
git reset -q --hard $(git rev-list --max-parents=0 HEAD) && git clean -qfdx -e out
git apply /w/z50k/milbeaut-smp-bounds.patch
git apply /w/z50k/kernel-stages.patch
git add -A && git commit -qm "z50: smp bounds + stage notices"
python3 /w/z50k/kernel/apply_z50_stage_led.py .
git add -A && git diff --cached HEAD > /w/z50-stage-led.patch && git commit -qm "z50: LED stage marks"
export ARCH=arm CROSS_COMPILE=arm-none-eabi- KBUILD_BUILD_USER=z50 KBUILD_BUILD_HOST=builder KBUILD_BUILD_VERSION=1 KBUILD_BUILD_TIMESTAMP=2026-11-20T00:00:00Z
mkdir -p out
make -s O=out allnoconfig KCONFIG_ALLCONFIG=/w/z50k/kernel/z50-sapp.config
for f in $(grep -v '^#' /w/z50k/kernel/z50-sapp.config | grep =y | cut -d= -f1); do grep -q "^$f=y" out/.config || echo "MISSING $f"; done
time make -s O=out -j8 zImage
ls -la out/arch/arm/boot/
