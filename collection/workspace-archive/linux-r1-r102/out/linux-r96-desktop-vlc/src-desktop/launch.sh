#!/bin/sh
# Open one instance per shortcut. A second tap brings its window forward.
set -eu
case "$1" in
    web) title=Browser; set -- python3 /opt/z50/browser.py ;;
    wifi) title=Wi-Fi; set -- python3 /opt/z50/browser.py --wifi ;;
    bt) title='Bluetooth input'; set -- python3 /opt/z50/bluetooth.py ;;
    *) exit 2 ;;
esac
exec 9>"$XDG_RUNTIME_DIR/$title.lock"
if flock -n 9; then
    "$@" 9>&-
else
    window=$(xdotool search --name "^$title$" | head -n 1)
    [ -z "$window" ] || xdotool windowactivate "$window"
fi
