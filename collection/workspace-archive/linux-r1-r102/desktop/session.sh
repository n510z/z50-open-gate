#!/bin/sh
set -eu
export HOME=/home/desktop USER=desktop LOGNAME=desktop DISPLAY=:0 XDG_RUNTIME_DIR=/run/user/1000
export GDK_BACKEND=x11 NO_AT_BRIDGE=1 JSC_useJIT=false LIBGL_ALWAYS_SOFTWARE=1
cd "$HOME"
ready="$XDG_RUNTIME_DIR/x-display"
Xvfb :0 -displayfd 3 -screen 0 720x480x24 -fbdir "$XDG_RUNTIME_DIR" -nocursor -nolisten tcp -s 0 -noreset 3>"$ready" &
xpid=$!
trap 'kill "$xpid" 2>/dev/null || true' EXIT
i=0
until [ -s "$ready" ]; do
    kill -0 "$xpid"
    i=$((i+1))
    [ "$i" -lt 160 ] || exit 1
    sleep .25
done
if [ -x /usr/bin/xfsettingsd ]; then export XDG_CURRENT_DESKTOP=XFCE; fi
jwm -f /opt/z50/jwmrc &
wm=$!
python3 /opt/z50/input.py --damage &
python3 /opt/z50/input.py < "$XDG_RUNTIME_DIR/pointer" &
if [ -x /usr/bin/xfsettingsd ]; then
    xfsettingsd --disable-wm-check &
fi
setxkbmap -rules evdev -model pc105 -layout us
# Complete keyboard setup and one round trip through the actual input reader.
printf 'ready 0 0\n' > "$XDG_RUNTIME_DIR/pointer"
if [ -x /usr/bin/xfsettingsd ]; then
    # Keep a saved user preference. Set a lightweight default on first boot.
    (xfconf-query -c xsettings -p /Gtk/EnableAnimations >/dev/null 2>&1 ||
        xfconf-query -c xsettings -p /Gtk/EnableAnimations --create -t bool -s false) &
fi
wait "$wm"
