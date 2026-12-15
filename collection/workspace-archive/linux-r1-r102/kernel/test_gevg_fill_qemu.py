"""Submit the Linux fill fixture to the Z50 QEMU device and verify its DMA output."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
STOCK_CAPTURE_SHA256 = "fb325d5319b02f690634dbdf9ea4b43c6af35a13ac93bd6a9a71a49219f06a55"
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "emulator/emulator"))
from run_evidence import qemu_binary, qemu_path


def lists(cc, work):
    source = work / "emit.c"
    source.write_text('''#include "z50_gevg_fill.h"
#include <stdio.h>
int main(int argc, char **argv) {
    struct z50_gevg_fill f;
    struct z50_gevg_stock stock;
    z50_gevg_stock_job(&stock, 0xcd400000, 0xcd200000, 0xcd010040);
    if (argc != 2 || !z50_gevg_build_fill(&f, 3, Z50_GEVG_FILL_BYTES) ||
        !z50_gevg_build_fill(&f, 0xc0004000, Z50_GEVG_FILL_BYTES - 1) ||
        z50_gevg_build_fill(&f, 0xc0004000, Z50_GEVG_FILL_BYTES)) return 1;
    FILE *fp = fopen(argv[1], "wb");
    if (!fp || fwrite(&f, sizeof(f), 1, fp) != 1 ||
        fwrite(&stock, sizeof(stock), 1, fp) != 1) return 2;
    return fclose(fp) != 0;
}
''')
    exe, data = work / "emit.exe", work / "lists.bin"
    env = os.environ.copy()
    if Path(cc).is_absolute():
        env["PATH"] = str(Path(cc).parent) + os.pathsep + env.get("PATH", "")
    subprocess.run([cc, "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", HERE,
                    source, HERE / "z50_gevg_fill.c", "-o", exe], check=True, env=env)
    subprocess.run([exe, data], check=True, env=env)
    raw = data.read_bytes()
    assert len(raw) == (72+44+90)*4
    return raw[:48*4], raw[48*4:72*4], (raw[72*4:116*4], raw[116*4:])


def check(channel, path, draw, driver_job, stock_capture=None):
    def command(line):
        channel.write(line.encode("ascii")+b"\n")
        channel.flush()
        answer = channel.readline().decode("ascii").strip()
        if answer != "OK" and not answer.startswith("OK "):
            raise RuntimeError(f"{line[:60]}: {answer}")
        return answer[2:].strip()
    def write(addr, data):
        command(f"write {addr:#x} {len(data)} 0x{data.hex()}")
    def read(addr, size):
        return bytes.fromhex(command(f"read {addr:#x} {size}")[2:])
    base, target = 0x20180000, 0xc0004000
    span, guard = 64*48*4, 32
    command(f"memset {target-guard:#x} {span+2*guard} 0x56")
    command(f"writel {base+0x1214:#x} 0x100ffff")
    command(f"writel {base+0x1298:#x} 0")
    def submit(queues):
        for port, addr, data in queues:
            write(addr,data)
            command(f"writel {base+port+4:#x} {addr:#x}")
            command(f"writel {base+port+12:#x} {len(data)//8}")
            command(f"writel {base+port:#x} 1")
        assert int(command(f"readl {base+0x58:#x}"),16) & (1<<26)
        command("clock_step 200000")
        assert int(command(f"readl {base+0x58:#x}"),16) & (1<<26) == 0
    submit([(0x10d0,0xc0001000,path),(0x10e0,0xc0002000,draw)])
    expected = b"".join(bytes.fromhex("215ac3ff") if 8<=x<40 and 10<=y<30 else b"\x56"*4
                        for y in range(48) for x in range(64))
    actual = read(target-guard,span+2*guard)
    assert actual == b"\x56"*guard + expected + b"\x56"*guard, "DMA pixels/guards differ"
    print("PASS: both queues completed; 640 fill pixels, 2432 background pixels, 64 guard bytes")
    if stock_capture:
        check_stock_pair(stock_capture,command,read,submit,driver_job)


def relocate_gv02_list(data, bindings):
    """Rebase only the verified address registers in the 5066 ms fixture."""
    words = list(struct.unpack(f"<{len(data)//4}I", data))
    found = set()
    pos = 0
    while pos < len(words):
        header = words[pos]
        pos += 1
        if not header:
            continue
        opcode = header & 7
        length = ((header >> 3) & 255) + 1
        if opcode not in (2, 4, 6) or pos + length > len(words):
            raise ValueError("Invalid GV02 packet")
        for i in range(length):
            register = (header >> 16) + (i if opcode == 6 else 0)
            if opcode != 2 and register in bindings:
                old, new = bindings[register]
                if register in found or words[pos+i] != old or (header >> 12) & 15 != 15:
                    raise ValueError(f"Unexpected GV02 write to register {register:#x}")
                words[pos+i] = new
                found.add(register)
        pos += length
    if found != bindings.keys():
        raise ValueError("Incomplete GV02 address map")
    return struct.pack(f"<{len(words)}I", *words)


def check_stock_pair(capture,command,read,submit,driver_job):
    """GV02 at 5066 ms has inline path data and one external A8 texture."""
    data=capture.read_bytes()
    if hashlib.sha256(data).hexdigest() != STOCK_CAPTURE_SHA256:
        raise ValueError("Expected the GV02 capture used for this pixel reference")
    records=list(struct.iter_unpack("<3206I",data[16:]))
    record=next(r for r in records if r[0]==5066)
    queues=[]
    for ch in range(2):
        addr,n=record[2+2*ch:4+2*ch]
        start=6+1600*ch
        queues.append((0x10d0+16*ch,addr,struct.pack(f"<{n}I",*record[start:start+n])))
    # This job inherits target geometry and clip, explicitly programmed in
    # GV02 at 1117 ms. Its A8 source pixels were not part of the SD capture.
    setup=struct.pack("<6I",0x01a3f004,(480<<16)|720,0x00c0f00e,719<<16,479<<16,0)
    submit([(0x10e0,0xc0002000,setup)])
    dest,src=0xd045f200,0xcc0de980
    size=720*480*4
    original_dest, original_src, original_work = dest, src, 0xce6c3f70
    for alpha, relocated in [(255, False), (0, False), (255, True)]:
        if relocated:
            # Keep both queues, target, texture and workspace inside the
            # 8 MiB region selected for the Linux device-tree probe.
            arena = 0xcd000000
            dest, src, scratch = arena+0x10040, arena+0x200000, arena+0x400000
            buffers = [{0x80: (original_work, scratch)},
                       {0xa0: (original_work, scratch), 0x155: (original_src, src),
                        0x1a4: (original_dest, dest)}]
            queues = [(port, arena + i*0x1000, relocate_gv02_list(raw, buffers[i]))
                      for i, (port, _, raw) in enumerate(queues)]
            assert driver_job == (queues[0][2], setup[:20] + queues[1][2] + bytes(4))
            queues = [(0x10d0, arena, driver_job[0]),
                      (0x10e0, arena + len(driver_job[0]), driver_job[1])]
            # The old source stays transparent and the old destination still
            # has its background from the preceding transparent-mask pass.
        command(f"memset {dest-32:#x} {size+64} 0x56")
        command(f"memset {src:#x} {80*40} {alpha}")
        submit(queues)
        expected=bytearray([0x56])*(size+64)
        if alpha:
            for y in range(272,308):
                pos=32+4*(720*y+626)
                expected[pos:pos+72*4]=bytes([255])*(72*4)
        for offset in range(0,len(expected),4096):
            part=expected[offset:offset+4096]
            if read(dest-32+offset,len(part))!=part:
                raise AssertionError(f"GV02 alpha={alpha} differs at block {offset:#x}")
        if relocated:
            for offset in range(0, size+64, 4096):
                length = min(4096, size+64-offset)
                assert read(original_dest-32+offset,length) == b"\x56"*length
        variant = "relocated" if relocated else "unmodified"
        print(f"PASS: GV02 {variant} command pair, A8={alpha}, full 720x480 surface and guards")

    # Four paths and draws in one submission to each FIFO. Each draw
    # targets a different row range in the same tightly packed backing store.
    # Keep all logical 720x480 views and their guards below the mask buffer.
    rows = (0, 40, 80, 120)
    stride = 720 * 4
    extent = size + rows[-1] * stride
    assert dest + extent + 32 <= src
    command(f"memset {dest-32:#x} {extent+64} 0x56")
    paths, draws = [], []
    for i, dy in enumerate(rows):
        key = 0x10085 + i
        workspace = (scratch, scratch + i*0x10000)
        paths.append(relocate_gv02_list(driver_job[0], {0x80: workspace, 0x85: (0x10085, key)}))
        draws.append(relocate_gv02_list(driver_job[1], {0xa0: workspace, 0xa6: (0x10085, key),
                                                      0x1a4: (dest, dest + dy*stride)}))
    submit([(0x10d0, arena, b"".join(paths)), (0x10e0, arena+0x1000, b"".join(draws))])
    expected = bytearray(b"\x56") * (extent + 64)
    for dy in rows:
        for y in range(272 + dy, 308 + dy):
            pos = 32 + stride*y + 4*626
            expected[pos:pos+72*4] = b"\xff" * (72*4)
    for offset in range(0, len(expected), 4096):
        part = expected[offset:offset+4096]
        if read(dest-32+offset, len(part)) != part:
            raise AssertionError(f"GEVG four-draw batch differs at byte block {offset:#x}")
    print("PASS: four paths and four mask draws in one batch, 10368 white pixels; background and guards verified")


def run(cc,stock_capture=None):
    with tempfile.TemporaryDirectory() as directory, socket.socket() as server:
        work = Path(directory)
        path, draw, driver_job = lists(cc, work)
        server.bind(("127.0.0.1",0))
        server.listen(1)
        server.settimeout(15)
        env = {k:v for k,v in os.environ.items() if not k.startswith("Z50_")}
        env["PATH"] = qemu_path(env)
        with (work/"qemu.log").open("wb") as log:
            proc = subprocess.Popen([qemu_binary(), "-M", "nikon-z50-display", "-smp", "2",
                "-accel", "qtest", "-bios", ROOT/"emulator/firmware/extracted/z50-eg-stock.bin",
                "-display","none","-monitor","none","-serial","none","-qtest-log",os.devnull,
                "-qtest",f"tcp:127.0.0.1:{server.getsockname()[1]}"], env=env,
                stdout=log, stderr=log)
            try:
                sock,_ = server.accept()
                with sock:
                    sock.settimeout(45)
                    with sock.makefile("rwb") as channel:
                        check(channel,path,draw,driver_job,stock_capture)
            except Exception:
                print((work/"qemu.log").read_bytes()[-1700:].decode(errors="replace"),file=sys.stderr)
                raise
            finally:
                proc.terminate()
                proc.wait(timeout=10)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc",default=shutil.which("gcc") or "C:/msys64/mingw64/bin/gcc.exe")
    parser.add_argument("--stock-capture",type=Path,help="GV02CMD.BIN from stock-run02")
    args=parser.parse_args()
    run(args.cc,args.stock_capture)
