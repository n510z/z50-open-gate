"""Tiny controller for the Alpine x86_64 build VM (QEMU serial over TCP).

vm.py start [whpx|tcg]  - boot VM in background
vm.py run "cmd" [timeout] - run shell command as root, print output, exit with its status
vm.py serve             - host HTTP server on 127.0.0.1:8000 (GET from share/, PUT into share/up/)
"""
import io
import os, socket, subprocess, sys, time, uuid, http.server
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
S = Path(__file__).resolve().parents[1]
ALP = S / "alpine"
SHARE = S / "share"
QEMU = r"C:\Users\admin\AppData\Local\Temp\z50-go-sdk\qemu\qemu-system-x86_64.exe"
PORT = 4555


def start(accel):
    disk = S / "build.qcow2"
    if not disk.exists():
        subprocess.check_call([str(Path(QEMU).with_name("qemu-img.exe")), "create", "-f", "qcow2", str(disk), "40G"])
    repo = "https://dl-cdn.alpinelinux.org/alpine/v3.24"
    args = [QEMU, "-accel", accel, "-m", "8192", "-smp", "8" if accel == "whpx" else "6",
            "-kernel", str(ALP / "vmlinuz-virt"), "-initrd", str(ALP / "initramfs-virt"),
            "-append", f"console=ttyS0 ip=dhcp alpine_repo={repo}/main modloop={repo}/releases/x86_64/netboot/modloop-virt",
            "-drive", f"file={disk},if=virtio,format=qcow2", "-nic", "user,model=virtio-net-pci",
            "-display", "none", "-serial", f"tcp:127.0.0.1:{PORT},server=on,wait=off", "-monitor", "none"]
    if accel == "tcg":
        args[1:3] = ["-accel", "tcg,thread=multi"]
        args += ["-cpu", "max"]
    log = open(S / "qemu.log", "wb")
    subprocess.Popen(args, stdout=log, stderr=log, creationflags=0x00000008 | 0x00000200)
    print("started", accel)


def connect():
    for _ in range(50):
        try:
            return socket.create_connection(("127.0.0.1", PORT), timeout=5)
        except OSError:
            time.sleep(0.5)
    raise SystemExit("serial not reachable")


def read_until(s, marker, timeout):
    buf = b""
    end = time.time() + timeout
    s.settimeout(1)
    while time.time() < end:
        try:
            chunk = s.recv(65536)
        except socket.timeout:
            continue
        if not chunk:
            break
        buf += chunk
        if marker in buf:
            return buf, True
    return buf, False


def login(s):
    s.sendall(b"\n")
    buf, _ = read_until(s, b"login:", 3)
    if b"login:" in buf:
        s.sendall(b"root\n")
        read_until(s, b"#", 10)
    s.sendall(b"stty -echo; export PS1='# '\n")
    read_until(s, b"# ", 3)


def run(cmd, timeout):
    s = connect()
    login(s)
    tag = uuid.uuid4().hex[:8]
    s.sendall(f"( {cmd} ) 2>&1; echo __E{tag}_$?\n".encode())
    buf, ok = read_until(s, f"__E{tag}_".encode(), timeout)
    if ok:
        more, _ = read_until(s, b"\n", 2)
        buf += more
    text = buf.decode("utf-8", "replace")
    if not ok:
        print(text[-6000:])
        print("[timeout: command still running in VM]")
        s.close()
        sys.exit(124)
    out, status = text.rsplit(f"__E{tag}_", 1)
    print(out[-20000:])
    s.close()
    sys.exit(int(status.strip().split()[0] or 0))


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(SHARE), **k)

    def do_PUT(self):
        name = Path(self.path).name
        n = int(self.headers["Content-Length"])
        dest = SHARE / "up" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "wb") as f:
            while n:
                chunk = self.rfile.read(min(n, 1 << 20))
                f.write(chunk)
                n -= len(chunk)
        self.send_response(201)
        self.end_headers()


if __name__ == "__main__":
    if sys.argv[1] == "start":
        start(sys.argv[2] if len(sys.argv) > 2 else "whpx")
    elif sys.argv[1] == "run":
        run(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 600)
    elif sys.argv[1] == "serve":
        SHARE.mkdir(exist_ok=True)
        http.server.ThreadingHTTPServer(("127.0.0.1", 8000), H).serve_forever()
