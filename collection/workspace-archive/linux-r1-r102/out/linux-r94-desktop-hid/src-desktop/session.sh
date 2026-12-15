#!/bin/sh
set -eu
export HOME=/home/desktop USER=desktop LOGNAME=desktop DISPLAY=:0 XDG_RUNTIME_DIR=/run/user/1000
export GDK_BACKEND=x11 NO_AT_BRIDGE=1 JSC_useJIT=false LIBGL_ALWAYS_SOFTWARE=1
cd "$HOME"
Xvfb :0 -screen 0 720x480x24 -fbdir "$XDG_RUNTIME_DIR" -nocursor -nolisten tcp -s 0 -noreset &
xpid=$!
trap 'kill "$xpid" 2>/dev/null || true' EXIT
i=0
until xdpyinfo >/dev/null 2>&1; do
    kill -0 "$xpid"
    i=$((i+1))
    [ "$i" -lt 160 ] || exit 1
    sleep .25
done
setxkbmap -rules evdev -model pc105 -layout us
python3 /opt/z50/input.py < "$XDG_RUNTIME_DIR/pointer" &
jwm &
wm=$!
# The desktop stays usable if the browser is closed or fails.
python3 /opt/z50/browser.py &
wait "$wm"
