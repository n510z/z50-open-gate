"""Run inside the test desktop. Verify WebKit rendering, pointer input and HTTPS."""
import os
import subprocess
import sys

sys.path.insert(0, "/opt/z50")
from browser import Browser, GLib, Gtk

window = Browser(deferred=True)
window.show_all()
window.maximize()
view = None
stage = "home"
ticks = 0


def fail(reason):
    print("Z50-WEB-FAIL", reason, flush=True)
    Gtk.main_quit()
    return False


def evaluate(script, callback):
    def finish(view, result, *_):
        try:
            callback(view.evaluate_javascript_finish(result).to_string())
        except Exception as exc:
            fail(str(exc))
    view.evaluate_javascript(script, -1, None, None, None, finish, None)


def pressed(result):
    global stage
    if result != "JavaScript OK · 1":
        return
    print("Z50-WEB-DOM-CLICK-PASS", result, flush=True)
    stage = "network-script"
    view.load_uri("http://fixture.invalid/")


def fetched(text):
    global stage
    if stage == "network-script" and text == "Fetched from the network":
        print("Z50-WEB-NETWORK-JS-FETCH-PASS", flush=True)
        stage = "https"
        view.load_uri("https://example.org/")


def position(coords):
    global stage
    x, y = map(float, coords.split(","))
    widget_x, widget_y = view.translate_coordinates(window, 0, 0)[-2:]
    root_x, root_y = window.get_window().get_origin()[-2:]
    with open(os.environ["XDG_RUNTIME_DIR"] + "/pointer", "w") as fifo:
        fifo.write(f"click {round(x + root_x + widget_x)} {round(y + root_y + widget_y)}\n")
    stage = "clicked"


def poll():
    global ticks, stage, view
    ticks += 1
    if ticks > 240:
        return fail("timeout " + stage + " / " + window.status.get_text())
    view = window.view
    if view is None:
        return True
    if stage == "home" and not view.is_loading():
        stage = "position"
        evaluate("(()=>{let r=document.getElementById('test').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2].join(',')})()", position)
    elif stage == "clicked":
        evaluate("document.getElementById('result').textContent", pressed)
    elif stage == "network-script" and not view.is_loading():
        evaluate("document.getElementById('result')?.textContent || ''", fetched)
    elif stage == "https" and not view.is_loading():
        stage = "verify"
        def verify(text):
            response = view.get_main_resource().get_response()
            if (window.load_error or response is None or response.get_status_code() != 200
                    or view.get_uri() != "https://example.org/" or len(text.strip()) < 20):
                fail("external page: " + text[:120])
                return
            print("Z50-WEB-HTTPS-PASS", view.get_uri(), flush=True)
            print("Z50-WEB-SMOKE-PASS", flush=True)
            Gtk.main_quit()
        evaluate("document.body.innerText", verify)
    return True


GLib.timeout_add(1000, poll)
Gtk.main()
