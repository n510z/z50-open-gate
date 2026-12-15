#!/bin/sh
# Open one instance per shortcut. A second tap brings its window forward.
set -eu
case "$1" in
    web) title=Browser
         # HTTP cache churn on the synchronous SD home stalls the UI. Keep
         # credentials and the expensive GStreamer registry in the user home.
         export XDG_CACHE_HOME="$XDG_RUNTIME_DIR/web-cache"
         export GST_REGISTRY="$HOME/.cache/gstreamer-1.0/registry.arm.bin"
         mkdir -p "$XDG_CACHE_HOME" "$HOME/.cache/gstreamer-1.0"
         set -- python3 /opt/z50/browser.py ;;
    wifi) title=Wi-Fi; set -- python3 /opt/z50/browser.py --wifi ;;
    bt) title='Bluetooth input'; set -- python3 /opt/z50/bluetooth.py ;;
    settings) title=Settings; set -- xfce4-settings-manager ;;
    files) title=Files
           dir="$HOME"
           [ ! -d /media/Card ] || dir=/media/Card
           set -- thunar "$dir" ;;
    *) exit 2 ;;
esac
exec 9>"$XDG_RUNTIME_DIR/$title.lock"
# Thunar can forward to a running daemon and exit before its window maps.
# Check for a desktop window even when the launching process has exited.
find_window() {
    if [ "$title" = Files ]; then
        xdotool search --class '^Thunar$' | tail -n 1
    else
        xdotool search --name "^$title$" | tail -n 1
    fi
}
if ! flock -n 9; then
    window=$(find_window)
    [ -z "$window" ] || xdotool windowactivate "$window"
    exit 0
fi
window=$(find_window)
if [ -n "$window" ]; then
    xdotool windowactivate "$window"
else
    "$@" 9>&-
    if [ "$title" = Files ]; then
        i=0
        while [ "$i" -lt 20 ] && [ -z "$(find_window)" ]; do
            i=$((i+1))
            sleep .1
        done
    fi
fi
