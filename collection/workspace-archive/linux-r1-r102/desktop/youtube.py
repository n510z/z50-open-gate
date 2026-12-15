"""Play one public YouTube video through the native desktop player."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import parse_qs, urlsplit

SAMPLE = Path("/media/Card/Z50TEST/Me-at-the-zoo.mp4")
LIMIT = 32 << 20


def video_id(text):
    text = text.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", text):
        return text
    parts = urlsplit(text if "://" in text else "https://" + text)
    if parts.scheme not in ("http", "https"):
        return None
    if parts.hostname == "youtu.be":
        value = parts.path.removeprefix("/")
    elif parts.hostname in ("youtube.com", "www.youtube.com", "m.youtube.com"):
        if parts.path == "/watch":
            value = parse_qs(parts.query).get("v", [""])[0]
        elif parts.path.startswith("/shorts/"):
            value = parts.path[len("/shorts/"):]
        else:
            return None
    else:
        return None
    return value if re.fullmatch(r"[A-Za-z0-9_-]{11}", value) else None


def fetch(key, cache):
    import resource
    resource.setrlimit(resource.RLIMIT_FSIZE, (LIMIT, LIMIT))
    source = Path("/opt/z50/yt-source.zip")
    expected = Path("/opt/z50/yt.sha256").read_text().strip()
    library = cache / "library.zip"
    # Import only bytes authenticated against the digest in the boot image.
    data = (library if library.is_file() else source).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("YouTube library checksum failed")
    if not library.exists():
        library.write_bytes(data)
    del data
    sys.path.insert(0, str(library))
    import yt_dlp
    from yt_dlp.extractor.youtube import YoutubeIE
    movie = cache / "download.mp4"
    for path in (movie, cache / "download.mp4.part"):
        path.unlink(missing_ok=True)
    options = dict(format="bv[height<=144][vcodec^=avc1]/b[height<=144][vcodec^=avc1]",
                   outtmpl=str(movie), noplaylist=True, socket_timeout=18, retries=0,
                   extractor_retries=0, source_address="0.0.0.0", cachedir=False,
                   max_filesize=LIMIT, quiet=True, no_warnings=True)
    with yt_dlp.YoutubeDL(options, auto_init=False) as ydl:
        ydl.add_info_extractor(YoutubeIE())
        print("Contacting YouTube…", flush=True)
        ydl.download(["https://www.youtube.com/watch?v=" + key])
    if not movie.is_file() or not movie.stat().st_size:
        raise ValueError("No complete 144p file within the 32 MiB limit")
    movie.replace(cache / (key + ".mp4"))


def main():
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gio, GLib, Gtk
    app = Gtk.Application(application_id="org.z50.YouTube", flags=Gio.ApplicationFlags.FLAGS_NONE)
    cache = Path(os.environ["XDG_RUNTIME_DIR"]) / "youtube"
    cache.mkdir(mode=0o700, exist_ok=True)
    proc = None
    started = 0

    def activate(app):
        nonlocal proc, started
        if app.get_active_window():
            app.get_active_window().present()
            return
        window = Gtk.ApplicationWindow(application=app, title="YouTube")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=14)
        window.add(box)
        entry = Gtk.Entry(placeholder_text="YouTube link, video ID or MP4 URL")
        entry.set_size_request(-1, 52)
        box.pack_start(entry, False, False, 0)
        row = Gtk.Box(spacing=8)
        box.pack_start(row, False, False, 0)
        status = Gtk.Label(label="Connect to Wi-Fi. YouTube links use 144p. Direct H.264 MP4 links can stream to the LCD.", xalign=0, wrap=True)
        lcd = Gtk.CheckButton(label="Use LCD video layer")
        lcd.set_sensitive(Path("/run/z50-control/video").is_socket())
        box.pack_start(lcd, False, False, 0)
        def play(path):
            if lcd.get_active():
                subprocess.Popen([sys.executable, "/opt/z50/lcd_video.py", str(path)])
                status.set_text("Opening LCD video…")
                return
            subprocess.Popen(["vlc", "--no-qt-privacy-ask", "--no-audio", "--vout=xcb_x11", str(path)])
            status.set_text("Opening VLC…")
        def button(label, action):
            b = Gtk.Button(label=label)
            b.set_size_request(-1, 54)
            b.connect("clicked", lambda *_: action())
            row.pack_start(b, True, True, 0)
            return b
        def open_link():
            nonlocal proc, started
            if proc is not None:
                return
            try:
                text = entry.get_text().strip()
                parts = urlsplit(text)
                if (parts.scheme in ("http", "https") and parts.hostname
                        and parts.path.lower().endswith((".mp4", ".mov"))):
                    play(text)
                    return
                key = video_id(text)
            except ValueError:
                key = None
            if not key:
                status.set_text("Enter a YouTube link, an 11-character video ID or an H.264 MP4 URL.")
                return
            target = cache / (key + ".mp4")
            if target.is_file():
                play(target)
                return
            # Keep only the most recent video in the RAM cache.
            for old in cache.glob("*.mp4"):
                old.unlink()
            started = time.monotonic()
            with (cache / "fetch.log").open("w") as log:
                proc = subprocess.Popen([sys.executable, __file__, "--fetch", key], stdout=log, stderr=log)
            submit.set_sensitive(False)
            def poll():
                nonlocal proc
                if proc is None:
                    return False
                code = proc.poll()
                if code is None:
                    stage = "Contacting YouTube" if (cache / "fetch.log").stat().st_size else "Starting video reader"
                    status.set_text(f"{stage}… {int(time.monotonic() - started)} s")
                    return True
                proc = None
                submit.set_sensitive(True)
                if code == 0 and target.is_file():
                    play(target)
                else:
                    lines = (cache / "fetch.log").read_text(errors="replace").splitlines()
                    status.set_text((lines[-1][:220] if lines else "Download interrupted") + " · Check Wi-Fi or try another video.")
                return False
            poll()
            GLib.timeout_add_seconds(1, poll)
        submit = button("Play link", open_link)
        button("Keyboard", lambda: subprocess.Popen(["matchbox-keyboard"]))
        if SAMPLE.is_file():
            button("Play sample", lambda: play(SAMPLE))
        entry.connect("activate", lambda *_: open_link())
        box.pack_start(status, False, False, 0)
        window.maximize()
        window.show_all()
    app.connect("activate", activate)
    try:
        return app.run([])
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
            proc.wait()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--fetch"]:
        key = video_id(sys.argv[2])
        if not key:
            sys.exit("Invalid YouTube video ID")
        try:
            fetch(key, Path(os.environ["XDG_RUNTIME_DIR"]) / "youtube")
        except Exception as exc:
            sys.exit(str(exc))
    else:
        sys.exit(main())
