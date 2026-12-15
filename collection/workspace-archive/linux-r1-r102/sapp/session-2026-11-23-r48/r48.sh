#!/bin/sh
set -eu
cd /w/linux-6.1.176
wget -q -O arch/arm/mach-milbeaut/z50-stages.c http://10.0.2.2:8000/z50-stages.c
wget -q -O /w/dwc3-z50-r43.py http://10.0.2.2:8000/dwc3-z50-r43.py
python3 /w/dwc3-z50-r43.py drivers/usb/dwc3/core.c
wget -q -O /w/dwc3-z50-r46.py http://10.0.2.2:8000/dwc3-z50-r46.py
python3 /w/dwc3-z50-r46.py drivers/usb/dwc3/gadget.c
wget -q -O /w/usb-z50-r47.py http://10.0.2.2:8000/usb-z50-r47.py
python3 /w/usb-z50-r47.py /w/linux-6.1.176
wget -q -O /w/dwc3-z50-r48.py http://10.0.2.2:8000/dwc3-z50-r48.py
python3 /w/dwc3-z50-r48.py drivers/usb/dwc3/gadget.c
export ARCH=arm CROSS_COMPILE=arm-none-eabi- KBUILD_BUILD_USER=z50 KBUILD_BUILD_HOST=builder KBUILD_BUILD_VERSION=1 KBUILD_BUILD_TIMESTAMP=2026-11-22T00:00:00Z
make -s O=out -j4 zImage
python3 /w/rel/release.py sapp2 /w/rel/sapp/sapp1-layout.json /w/bundle-r48 /w/linux-6.1.176/out "linux-6.1.176.tar.xz sha256 aa19772dba40e9737356c00d0671cdedbe26cc895eff062868f0a1f688ae44f6"
git diff fb0616a > /w/bundle-r48/z50-stage-led.patch
cp out/System.map /w/bundle-r48/
tar cf /w/bundle-r48.tar -C /w bundle-r48
curl --fail -s -T /w/bundle-r48.tar http://10.0.2.2:8000/bundle-r48.tar
echo r48_BUILD_COMPLETE
