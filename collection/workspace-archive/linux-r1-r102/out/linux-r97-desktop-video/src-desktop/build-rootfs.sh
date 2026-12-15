#!/bin/sh
# Run in a disposable Debian bookworm armel root, with proc, sys and dev mounted.
set -eu
export DEBIAN_FRONTEND=noninteractive
printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d
chmod 755 /usr/sbin/policy-rc.d
apt-get -o Acquire::Retries=3 update
apt-get -y --no-install-recommends install xvfb jwm xterm matchbox-keyboard xdotool x11-utils xauth xfonts-base fonts-dejavu-core dbus-x11 libwebkit2gtk-4.1-0 glib-networking ca-certificates xkb-data x11-xkb-utils python3-minimal python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1 squashfs-tools curl
apt-get clean
test -x /usr/bin/Xvfb
test -x /usr/bin/matchbox-keyboard
id desktop >/dev/null 2>&1 || useradd -m -u 1000 -s /bin/sh desktop
dpkg-query -W > /usr/share/z50-packages.tsv
