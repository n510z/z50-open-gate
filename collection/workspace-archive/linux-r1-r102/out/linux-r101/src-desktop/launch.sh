#!/bin/sh
# Open one instance per shortcut. A second tap brings its window forward.
set -eu
cold=0
if [ "$1" = --cold ]; then
    cold=1
    shift
elif [ -f "$XDG_RUNTIME_DIR/input-ready" ]; then
    case "$1" in
        settings|web) printf 'open %s 0\n' "$1" > "$XDG_RUNTIME_DIR/pointer"; exit 0 ;;
    esac
fi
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
# A tap received while this shortcut is starting must never turn into a
# delayed activation after the user has moved on to another window.
flock -n 9 || exit 0
if [ "$cold" = 1 ]; then
    # The resident input reader tracks this process and locates its window.
    # Avoid starting xdotool, tail and sleep each second of a cold launch.
    exec "$@" 9>&-
fi
find_window() {
    if [ "$title" = Files ]; then
        xdotool search --name ' - Thunar$' | tail -n 1
    else
        xdotool search --name "^$title$" | tail -n 1
    fi
}
window=
if [ "$cold" = 0 ]; then window=$(find_window); fi
if [ -n "$window" ]; then
    xdotool windowactivate "$window"
    exit 0
fi
"$@" 9>&- &
pid=$!
# Wait for the first window, including a forwarded Thunar request. Children
# outlive the launcher and never inherit its cold-launch lock.
forwarded=0
while [ -z "$(find_window)" ]; do
    if ! kill -0 "$pid" 2>/dev/null; then
        [ "$title" = Files ] || break
        forwarded=$((forwarded+1))
        [ "$forwarded" -lt 5 ] || break
    fi
    sleep 1
done
