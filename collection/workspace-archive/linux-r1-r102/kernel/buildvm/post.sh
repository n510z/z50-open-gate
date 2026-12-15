#!/bin/sh
set -eu
cd /w && rm -rf rel bundle && wget -q -O- http://10.0.2.2:8000/rel.tar | tar xf -
cp /w/z50-stage-led.patch /w/rel/
python3 /w/rel/release.py sapp1 /w/rel/sapp/sapp1-layout.json /w/bundle /w/linux-6.1.176/out "linux-6.1.176.tar.xz sha256 aa19772dba40e9737356c00d0671cdedbe26cc895eff062868f0a1f688ae44f6"
cp /w/z50-stage-led.patch /w/linux-6.1.176/out/System.map /w/bundle/
cat /w/bundle/manifest.json
tar cf /w/bundle.tar -C /w bundle
curl -s -T /w/bundle.tar http://10.0.2.2:8000/bundle.tar && echo UPLOADED
