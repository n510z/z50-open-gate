#!/bin/sh
# Run in a writable ARM Debian overlay over DESK93.SFS with proc, sys and
# dev mounted. Bind its upper directory at /package-upper and place output
# in /artifact. The release builder splits the resulting image for the SD.
set -eu
export DEBIAN_FRONTEND=noninteractive
apt-get -o Acquire::Retries=2 update
apt-get -y --no-install-recommends install xfce4-settings thunar vlc-bin \
    vlc-plugin-base vlc-plugin-qt vlc-plugin-video-output gstreamer1.0-libav gstreamer1.0-plugins-bad
apt-get clean
test -x /usr/bin/xfce4-settings-manager
test -x /usr/bin/thunar
test -x /usr/bin/vlc
dpkg-query -W > /usr/share/z50-packages.tsv
mksquashfs /package-upper /artifact/MEDIA97.SFS -noappend -comp gzip \
    -processors 2 -mem 48M -no-progress -e artifact package-upper sys proc \
    dev tmp run etc/resolv.conf var/lib/apt var/cache/apt var/log
