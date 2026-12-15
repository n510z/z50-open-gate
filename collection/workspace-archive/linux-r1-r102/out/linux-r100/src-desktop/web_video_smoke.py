"""Read actual decoded frames from the production soft-float WebKit process."""
import json
import os
import time

from browser import Browser, Gtk, GLib

youtube = False
window = Browser()
window.show_all()
view = window.view
view.get_settings().set_media_playback_requires_user_gesture(False)
uri = "https://www.youtube.com/watch?v=jNQXAC9IVRw" if youtube else "http://fixture.invalid/video"
view.load_uri(uri)
seen = set()
pending = False
start = time.monotonic()
last = ""
tapped = False
probe = """(() => {
 if (location.pathname === '/embed') {
   const r = document.querySelector('iframe')?.getBoundingClientRect();
   return JSON.stringify(['embed', typeof player === 'undefined' ? 'loading' : player?.getPlayerState?.(),
                          typeof player === 'undefined' ? 0 : player?.getCurrentTime?.(), window.playerError,
                          r ? [r.x+r.width/2,r.y+r.height/2] : []]);
 }
 const v = document.querySelector('video');
 if (!v) return JSON.stringify([document.title, document.readyState, document.body?.innerText.slice(0,120)]);
 v.muted = true;
 if (v.paused && !v.ended) v.play().catch(()=>{});
 const nativePlayer = document.querySelector('#movie_player');
 const status = nativePlayer?.getPlayerResponse?.()?.playabilityStatus;
 const error = v.error?.message || window.mseError || status?.reason || document.querySelector('.ytp-error-content')?.innerText || window.mseStage || '';
 const t = v.currentTime;
 let rgb = [];
 if (['/video','/mse'].includes(location.pathname) && v.readyState >= 2) {
   const c=document.createElement('canvas'); c.width=c.height=1;
   const ctx=c.getContext('2d'); ctx.drawImage(v,0,0,1,1);
   rgb=Array.from(ctx.getImageData(0,0,1,1).data).slice(0,3);
   if (v.ended) v.currentTime=0;
 }
 return JSON.stringify([t,v.videoWidth,v.videoHeight,rgb,error,v.getVideoPlaybackQuality?.().totalVideoFrames || 0]);
})()"""

def poll():
    global pending
    if time.monotonic() - start > (240 if youtube else 130):
        print("Z50-WEB-FAIL playback timeout", last, flush=True)
        Gtk.main_quit()
        return False
    if pending:
        return True
    pending = True
    def sampled(widget, result):
        global pending, last, tapped
        pending = False
        try:
            state = json.loads(widget.evaluate_javascript_finish(result).to_string())
        except Exception as exc:
            last = str(exc)
            return
        if str(state) != last:
            last = str(state)
            print("WebKit video", last, flush=True)
        if len(state) == 5 and state[0] == "embed":
            if state[1] == 1 and (state[2] or 0) > 2:
                print("Z50-VIDEO-WEB-PASS official iframe", flush=True)
                Gtk.main_quit()
            elif state[3]:
                print("Z50-WEB-FAIL YouTube player error", state[3], flush=True)
                Gtk.main_quit()
            elif state[1] in (-1,2,5) and state[4] and not tapped:
                x,y = state[4]
                wx,wy = view.translate_coordinates(window,0,0)[-2:]
                ox,oy = window.get_window().get_origin()[-2:]
                with open(os.path.join(os.environ["XDG_RUNTIME_DIR"],"pointer"),"w") as f:
                    f.write(f"click {round(ox+wx+x)} {round(oy+wy+y)}\n")
                tapped = True
                print("Tapped the YouTube player through X input",flush=True)
            return
        if len(state) != 6:
            return
        t, w, h, rgb, error, frames = state
        if rgb and rgb[0] > 200 and rgb[2] < 50:
            seen.add("red")
        if rgb and rgb[2] > 200 and rgb[0] < 50:
            seen.add("blue")
        if (youtube and t > 2 and w and h and frames > 1) or (not youtube and seen == {"red","blue"}):
            print("Z50-VIDEO-WEB-PASS", uri, flush=True)
            Gtk.main_quit()
    view.evaluate_javascript(probe, -1, None, None, None, sampled)
    return True

GLib.timeout_add(400, poll)
Gtk.main()
