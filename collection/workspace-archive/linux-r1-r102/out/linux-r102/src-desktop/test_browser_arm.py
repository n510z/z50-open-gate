"""Boot the camera desktop on a Cortex-A7 lacking VFP and verify an actual DOM click."""
import argparse
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import hashlib
import re
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pack import entry


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        source = self.server.card_fixtures.get(self.path)
        if source:
            self.send_response(200)
            if self.path.endswith(".mp4"):
                self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(source.stat().st_size))
            self.end_headers()
            with source.open("rb") as stream:
                shutil.copyfileobj(stream, self.wfile)
            return
        pages = {
            "/video": ("text/html", b'<video id="clip" width="320" height="180" muted autoplay playsinline src="/sample.mp4"></video>'),
            "/mse": ("text/html", b"""<!doctype html><video id="clip" muted autoplay playsinline></video><script>
              (async()=>{window.mseStage='source created';const source=new MediaSource(); clip.src=URL.createObjectURL(source);
              await new Promise(resolve=>source.addEventListener('sourceopen',resolve,{once:true}));
              window.mseStage='source open';
              const buffer=source.addSourceBuffer('video/mp4; codecs="avc1.42E01E"');
              buffer.addEventListener('error',()=>window.mseError='SourceBuffer error');
              buffer.addEventListener('updateend',()=>{window.mseStage='buffered '+buffer.buffered.length;source.endOfStream();clip.play().catch(e=>window.mseError=String(e))},{once:true});
              const data=await (await fetch('/sample.mp4')).arrayBuffer();window.mseStage='append '+data.byteLength;buffer.appendBuffer(data);
              })().catch(e=>window.mseError=String(e))</script>"""),
            "/embed": ("text/html", b"""<!doctype html><meta name="referrer" content="strict-origin-when-cross-origin">
              <div id="player"></div><script src="https://www.youtube.com/iframe_api"></script><script>
              let player; window.playerError = ''; function onYouTubeIframeAPIReady(){
                player = new YT.Player('player',{width:480,height:270,videoId:'jNQXAC9IVRw',
                  playerVars:{playsinline:1,origin:location.origin},
                  events:{onReady:e=>{e.target.mute();e.target.playVideo()},
                  onError:e=>{window.playerError=String(e.data)}}});}
              </script>"""),
            "/": ("text/html", b'<title>Network JavaScript</title><output id="result">Loading</output><script src="/app.js" defer></script>'),
            "/app.js": ("text/javascript", b'fetch("/data.json").then(r => r.json()).then(data => document.getElementById("result").textContent = data.message)'),
            "/data.json": ("application/json", b'{"message":"Fetched from the network"}'),
        }
        if self.path not in pages:
            self.send_error(404)
            return
        mime, body = pages[self.path]
        if self.path == "/mse":
            clip = self.server.card_fixtures["/sample.mp4"].read_bytes()
            avcc = clip.index(b"avcC") + 4
            body = body.replace(b"42E01E", clip[avcc+1:avcc+4].hex().encode("ascii"))
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def main():
    args = argparse.ArgumentParser(description=__doc__)
    for name in ("qemu", "kernel", "initrd", "init", "squashfs"):
        args.add_argument(name, type=Path)
    args.add_argument("--modules", type=Path, help="Matching modules when testing a generic Debian kernel")
    args.add_argument("--card", type=Path, help="Boot from an exFAT disk image containing DESK93.SFS and use the packaged /init")
    args.add_argument("--log", type=Path, required=True)
    args.add_argument("--hid", action="store_true", help="Test the Bluetooth dialog, daemon and kernel HID-to-X input on the packaged desktop")
    args.add_argument("--home", action="store_true", help="Check the wallpaper and open desktop applications through the touch targets")
    args.add_argument("--video", type=Path, help="H.264 MP4 with alternating red and blue scenes for VLC")
    args.add_argument("--video-timing", action="store_true", help="Collect VLC software decode and X11 output counts for --video")
    args.add_argument("--web-video", type=Path, help="Verify decoded red and blue H.264 frames in WebKit over HTTP")
    args.add_argument("--mse", action="store_true", help="Use MediaSource with a fragmented MP4 supplied via --web-video")
    args.add_argument("--youtube", action="store_true", help="Try a public YouTube watch page and report actual playback progress")
    args.add_argument("--embed", action="store_true", help="Try the official standalone YouTube iframe player on the fixture server")
    opt = args.parse_args()
    if opt.mse and not opt.web_video:
        args.error("--mse requires a fragmented --web-video")
    if opt.video_timing and not opt.video:
        args.error("--video-timing requires --video")
    if (opt.hid or opt.home or opt.video) and not opt.card:
        args.error("desktop interaction checks require --card")
    if sum(bool(v) for v in (opt.home, opt.hid, opt.video, opt.web_video, opt.youtube, opt.embed)) > 1:
        args.error("choose one desktop interaction check per boot")
    server = ThreadingHTTPServer(("127.0.0.1", 0), Fixture)
    server.card_fixtures = {"/"+p.name:p for p in opt.initrd.parent.glob("M*.???")
                            if re.fullmatch(r'M[0-9A-F]{7}\.[0-9]{3}', p.name)}
    if opt.video:
        server.card_fixtures["/DCIM/TEST.MP4"] = opt.video
    if opt.web_video:
        server.card_fixtures["/sample.mp4"] = opt.web_video
    Thread(target=server.serve_forever, daemon=True).start()
    files = []
    def add(name, data=b"", mode=0o100644):
        files.append(entry(name, mode, data, len(files)+120))
    add("etc/z50-desktop", mode=0o40755)
    for name in ["browser.py","focus.py","input.py","smoke.py","mount.sh","jwmrc","launch.sh","session.sh"]:
        if opt.card and name not in ("session.sh", "smoke.py"):
            continue
        data = (ROOT/"desktop"/name).read_text(encoding="utf-8")
        if name == "smoke.py" and opt.hid:
            data = (ROOT/"desktop"/"hid_smoke.py").read_text(encoding="utf-8")
        if name == "smoke.py" and opt.home:
            data = (ROOT/"desktop"/"home_smoke.py").read_text(encoding="utf-8")
        if name == "smoke.py" and opt.video:
            data = (ROOT/"desktop"/("video_timing.py" if opt.video_timing else "vlc_smoke.py")).read_text(encoding="utf-8")
        if name == "smoke.py" and (opt.web_video or opt.youtube or opt.embed):
            data = (ROOT/"desktop"/"web_video_smoke.py").read_text(encoding="utf-8")
            if opt.youtube or opt.embed:
                data = data.replace('youtube = False', 'youtube = True')
            if opt.embed:
                data = data.replace('https://www.youtube.com/watch?v=jNQXAC9IVRw', 'http://fixture.invalid/embed')
            if opt.mse:
                data = data.replace('http://fixture.invalid/video', 'http://fixture.invalid/mse')
        if name == "smoke.py":
            data = data.replace("http://fixture.invalid/", f"http://10.0.2.2:{server.server_port}/")
        if name == "session.sh":
            data = data.replace('wait "$wm"', 'python3 /opt/z50/smoke.py &\nwait "$wm"')
        add("etc/z50-desktop/"+name, data.encode())
    if not opt.card:
        add("etc/z50-desktop/wallpaper.jpg", (ROOT/"desktop"/"wallpaper.jpg").read_bytes())
        with opt.squashfs.open("rb") as f:
            add("etc/z50-desktop/image.sha256", hashlib.file_digest(f,"sha256").hexdigest().encode())
        add("desktop-init", opt.init.read_bytes(), 0o100755)
    modules = []
    if opt.modules:
        add("mods", mode=0o40755)
        for name in ("crc32c_generic","failover","net_failover","virtio_mmio","virtio_blk","virtio_net","squashfs","overlay","loop"):
            path=opt.modules/(name+".ko")
            if path.exists():
                add("mods/"+path.name,path.read_bytes())
                modules.append("/bin/busybox insmod /mods/"+path.name+" || true")
    script="""#!/bin/busybox sh
set -eu
B=/bin/busybox
$B mount -t devtmpfs devtmpfs /dev
$B mount -t proc proc /proc
$B mount -t sysfs sysfs /sys
""" + "\n".join(modules) + f"""
$B date -s @{int(time.time())}
$B ip link set lo up
$B ip link set eth0 up
$B ip addr add 10.0.2.15/24 dev eth0
$B ip route add default via 10.0.2.2
echo nameserver 10.0.2.3 >/etc/resolv.conf
$B grep -m1 Features /proc/cpuinfo
exec {"/init" if opt.card else "/desktop-init"}
"""
    if opt.card and server.card_fixtures:
        setup = ['$B mkdir -p /testcard', '$B mount -t exfat /dev/vda1 /testcard', '$B mkdir -p /testcard/DCIM']
        for i, (name, src) in enumerate(server.card_fixtures.items()):
            if name == "/sample.mp4":
                continue
            # Fixture provisioning must not depend on the guest's TCP stack.
            # Actual WebKit playback still fetches /sample.mp4 over HTTP.
            add(f"test-asset-{i}", src.read_bytes())
            setup.extend([f'$B cp /test-asset-{i} /testcard{name}', f'$B rm /test-asset-{i}'])
        setup.append('$B umount /testcard')
        script = script.replace('exec /init', '\n'.join(setup)+'\nexec /init')
    if opt.hid:
        add("hid-reports.py",(ROOT/"desktop"/"hid_reports.py").read_bytes())
        script = script.replace("exec /init", """
(
    root=/run/z50-x/root
    until [ -f "$root/run/user/1000/test-window" ]; do $B sleep 1; done
    $B cp /hid-reports.py "$root/run/hid-reports.py"
    $B chroot "$root" /usr/bin/python3 /run/hid-reports.py
) &
exec /init""")
    add("web-probe",script.encode(),0o100755)
    with tempfile.TemporaryDirectory(prefix="z50-web-test-") as work:
        rd=Path(work)/"initrd.gz"
        rd.write_bytes(opt.initrd.read_bytes()+gzip.compress(b"".join(files)+entry("TRAILER!!!",0),compresslevel=1,mtime=0))
        args=[str(opt.qemu.resolve()),"-M","virt,highmem=off","-cpu","cortex-a7,neon=off,vfp-d32=off,vfp=off",
              "-m","1450","-smp","2","-kernel",str(opt.kernel.resolve()),"-initrd",str(rd),
              "-append","console=ttyAMA0 rdinit=/web-probe panic=3 "+("z50.logdev=/dev/vda1" if opt.card else "z50.desktop_test=1"),
              "-netdev","user,id=net","-device","virtio-net-device,netdev=net",
              "-drive","if=none,id=disk,format=raw,"+("snapshot=on,file="+str(opt.card.resolve()) if opt.card else "readonly=on,file="+str(opt.squashfs.resolve())),
              "-device","virtio-blk-device,drive=disk","-display","none","-serial","stdio","-monitor","none","-no-reboot"]
        with opt.log.open("wb") as log, subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT) as vm:
            try:
                until=time.monotonic()+900
                while time.monotonic()<until:
                    log.flush()
                    output=opt.log.read_bytes()
                    marker = b"Z50-VIDEO-WEB-PASS" if opt.web_video or opt.youtube or opt.embed else b"Z50-VLC-PASS" if opt.video else b"Z50-HOME-SMOKE-PASS" if opt.home else b"Z50-HID-SMOKE-PASS" if opt.hid else b"Z50-WEB-SMOKE-PASS"
                    if opt.video_timing:
                        marker = b"Z50-DECODE-TIMING {"
                    if marker in output:
                        print("Verified desktop input on ARM without VFP")
                        return
                    if vm.poll() is not None or any(s in output for s in (b"Z50-WEB-FAIL",b"stage=desktop.failed",b"Kernel panic",b"Traceback (most recent call last)")):
                        break
                    time.sleep(2)
                raise SystemExit(output[-3500:].decode(errors="replace"))
            finally:
                server.shutdown()
                server.server_close()
                if vm.poll() is None:
                    vm.terminate()
                    vm.wait()

if __name__ == "__main__":
    main()
