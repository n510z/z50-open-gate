"""Boot QEMU and verify the real framebuffer before and after a keyboard event."""
import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent
profiles = {"single": (1, 368), "smp": (2, 368), "full": (2, 2048)}
parser = argparse.ArgumentParser()
parser.add_argument("qemu")
parser.add_argument("--card", action="store_true", help="verify SHA-256 and journal persistence on a virtual FAT card")
parser.add_argument("--exfat", choices=("normal","full","absent"), help="exercise SD logging including unavailable media")
parser.add_argument("--profile", choices=profiles, default="smp")
args = parser.parse_args()
cpus, memory = profiles[args.profile]
bootargs = f"console=ttyAMA0 rdinit=/init z50.testcpus={cpus}"
if args.exfat=="normal": bootargs += " z50.soakseconds=5"
if args.profile == "full":
    # On QEMU virt DDR starts at 1 GiB. The second GiB starts at 2 GiB.
    bootargs += " z50.highbase=0x80000000"
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    for name in ("zImage","qemu.cpio.gz"):
        shutil.copyfile(root/"out"/name,work/name)
    drive_args = []
    if args.card or args.exfat in ("normal","full"):
        card = work/"card"/"Z50LINUX"
        card.mkdir(parents=True)
        (card/"LOG.ENABLE").touch()
        image = root/"out/initramfs.cpio.gz"
        shutil.copyfile(image,card/image.name)
        bootargs += " z50.logdev=/dev/vda1 z50.logsha256="+hashlib.sha256(image.read_bytes()).hexdigest()
        if args.exfat:
            subprocess.run([sys.executable,str(root/"make_test_card.py"),args.exfat],cwd=work,check=True)
        else:
            qemu_img = Path(args.qemu).with_name("qemu-img"+Path(args.qemu).suffix)
            subprocess.run([str(qemu_img),"convert","-O","raw","fat:card","card.raw"],cwd=work,check=True)
        drive_args = ["-drive","if=none,id=sd,file=card.raw,format=raw","-device","virtio-blk-pci,drive=sd"]
    if args.exfat=="absent": bootargs+=" z50.logdev=/dev/vda1"
    cmd = [args.qemu, "-M", "virt,highmem=off", "-cpu", "cortex-a7", "-smp", str(cpus), "-m", str(memory),
           "-kernel", "zImage", "-initrd", "qemu.cpio.gz",
           "-append", bootargs, "-device", "virtio-gpu-pci,xres=800,yres=480",
           "-device", "virtio-keyboard-pci", "-device", "virtio-mouse-pci",
           "-display","none","-monitor","stdio","-serial","file:serial.txt"] + drive_args
    proc = subprocess.Popen(cmd, cwd=work, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)
    def send(command):
        proc.stdin.write((command+"\n").encode())
        proc.stdin.flush()
    passed=False
    try:
        for page in (0,1):
            until = time.monotonic()+180
            while time.monotonic()<until:
                if proc.poll() is not None:
                    raise RuntimeError("QEMU exited")
                shot = work / f"page{page}.ppm"
                send("screendump "+shot.name)
                time.sleep(1)
                if not shot.is_file():
                    continue
                with Image.open(shot) as frame:
                    if frame.size==(800,480) and frame.getpixel((22+260*page,170))==(105,218,178):
                        if page==0: frame.save(root/"out/desktop.png")
                        break
            else:
                raise RuntimeError("expected framebuffer tab was not drawn")
            if page==0:
                time.sleep(2)
                send("sendkey tab")
        until = time.monotonic()+120
        marker = f"stage=selftest.pass cpus={cpus} "
        while time.monotonic()<until:
            serial = (work/"serial.txt").read_text(errors="replace")
            if "stage=selftest.fail" in serial:
                raise RuntimeError(serial.split("stage=selftest.fail",1)[1].splitlines()[0])
            card_marker = {"normal":"stage=sd.kernel-log-synced","full":"no space left on device","absent":"waiting for /dev/vda1"}.get(args.exfat, "stage=sd.kernel-log-synced" if args.card else "")
            if marker in serial and card_marker in serial and (args.exfat!="normal" or "stage=soak.pass" in serial):
                break
            time.sleep(1)
        else:
            raise RuntimeError("CPU/memory test did not finish")
        if args.card or args.exfat=="normal":
            proc.kill()
            proc.wait()
            # Look for the guest-written records on the block image after abrupt stop.
            # Read in chunks: vvfat can expose a large sparse disk.
            needles={b"stage=sd.read-verified", b"stage=display.first-frame", marker.encode(), b"Linux version "}
            with (work/"card.raw").open("rb") as raw:
                tail=b""
                while needles:
                    chunk=raw.read(1<<20)
                    if not chunk:break
                    block=tail+chunk
                    needles={n for n in needles if n not in block}
                    tail=block[-128:]
            if needles:raise RuntimeError(f"missing persisted records: {needles}")
        passed=True
        print(f"Verified {args.profile}: CPU affinity, memory patterns, framebuffer and input.")
    finally:
        if proc.poll() is None:
            send("quit")
            try: proc.wait(8)
            except subprocess.TimeoutExpired: proc.kill();proc.wait()
        if (work/"serial.txt").exists():
            tag = ("-exfat-"+args.exfat if args.exfat else "-card" if args.card else "") + ("" if passed else "-failed")
            shutil.copyfile(work/"serial.txt",root/"out"/f"qemu-{args.profile}{tag}.log")
            print((work/"serial.txt").read_text(errors="replace")[-1800:])

