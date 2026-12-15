#!/bin/busybox sh
set -eu
[ "$interface" = wlan0 ] || exit 1
bb=/bin/busybox
case "$1" in
    deconfig)
        "$bb" ip address flush dev wlan0 scope global
        : > /etc/resolv.conf
        ;;
    renew|bound)
        "$bb" ifconfig wlan0 "$ip" netmask "${subnet:-255.255.255.255}" up
        set -- ${router:-}
        if [ "$#" -gt 0 ]; then
            "$bb" ip route replace default via "$1" dev wlan0
        else
            "$bb" ip route del default dev wlan0 2>/dev/null || true
        fi
        for server in ${dns:-}; do printf 'nameserver %s\n' "$server"; done > /etc/resolv.conf
        ;;
esac
