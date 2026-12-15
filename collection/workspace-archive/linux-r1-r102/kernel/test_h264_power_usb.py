"""Exercise one PD1 cycle on a booted Nikon Z50 after its LCD handoff."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bt_console import Console


def match_banks(reply, reference):
    rows = reply.splitlines()
    if not rows or not re.fullmatch(r"events=\w+ count=\d+ bank=\d+ size=\w+", rows[0]):
        raise ValueError("missing frame sample header")
    expected = {v["sample_sha256"]: v["output_ordinal"] for v in reference["output_frames"]}
    matches = {}
    if len(rows) != 14:
        raise ValueError("incomplete 13-bank sample")
    for index, row in enumerate(rows[1:]):
        match = re.fullmatch(r"(\d+) ([0-9a-f]{256})", row)
        if not match or int(match[1]) != index:
            raise ValueError("unexpected bank sample")
        digest = hashlib.sha256(bytes.fromhex(match[2])).hexdigest()
        if digest in expected:
            matches[index] = expected[digest]
    return matches


def verify_sequence(reply, reference):
    rows = reply.splitlines()
    expected = reference["output_frames"]
    if len(expected) != 8 or len(rows) != 9 or rows[0] != "completed=8":
        raise ValueError(f"incomplete 8-frame sequence: {rows[:1]}")
    times = []
    for ordinal, (row, frame) in enumerate(zip(rows[1:], expected), 1):
        m = re.fullmatch(r"(\d+) (\d+) (\d+) ([0-9a-f]{256})", row)
        if not m or int(m[1]) != ordinal or int(m[2]) >= 13:
            raise ValueError(f"invalid completion at picture {ordinal}")
        elapsed = int(m[3])
        if elapsed <= (times[-1] if times else 0):
            raise ValueError(f"non-increasing completion time at picture {ordinal}")
        digest = hashlib.sha256(bytes.fromhex(m[4])).hexdigest()
        if frame["output_ordinal"] != ordinal or digest != frame["sample_sha256"]:
            actual = next((v["output_ordinal"] for v in expected if v["sample_sha256"] == digest), None)
            raise ValueError(f"picture {ordinal} in bank {m[2]} matches reference {actual}")
        times.append(elapsed)
    return times


def test(log, core=False, frame=False, sequence=False, preview=False, clip=False, alternate=False):
    if alternate and clip:
        raise ValueError("The alternate placement test measures decoding alone")
    sequence = sequence or clip or alternate
    if preview and sequence:
        raise ValueError("The snapshot test uses the first presentation frame only")
    frame = frame or preview
    frame = frame or sequence
    core = core or frame
    log.parent.mkdir(parents=True, exist_ok=True)
    c = Console()
    dev = "/sys/bus/platform/devices/24070000.video-codec"
    try:
        with log.open("x", encoding="utf-8") as out:
            def run(command, timeout=20):
                reply = c.run(command, timeout).strip()
                print(f"z50> {command}\n{reply}", file=out, flush=True)
                return reply

            def clock_sample():
                start = time.monotonic()
                uptime = float(run("cat /proc/uptime").split()[0])
                end = time.monotonic()
                return uptime, (start + end) / 2, (end - start) / 2

            boot_path = "cat /proc/sys/kernel/random/boot_id"
            boot = run(boot_path)
            if not re.fullmatch(r"[0-9a-f-]{36}", boot):
                raise RuntimeError("no Linux boot ID")
            clock_before = clock_sample()
            attr = "test_core" if core else "test_pd1"
            attrs = run(f"ls {dev}").splitlines()
            if attr not in attrs or (frame and "frame_samples" not in attrs):
                raise RuntimeError(f"running kernel lacks {attr}")
            if sequence and "sequence_samples" not in attrs:
                raise RuntimeError("running kernel lacks the eight-picture test")
            if "lcd-init PASS:" not in run("cat /run/lcd.log"):
                raise RuntimeError("LCD initialization has not completed")
            if run("cat /sys/module/z50_stages/parameters/ramfix") != "0":
                raise RuntimeError("USB power-domain experiments enabled")
            if run(f"write {dev}/test_4k 1") != "ok" or (
                    "work_banks=2x12MiB layout_4k=verified" not in run(f"cat {dev}/dma_probe")):
                raise RuntimeError("4K DMA memory test failed")
            before = run("peek 0x04287000 7")
            if not re.search(r"^04287000:\s+00003110 00000000 00000001 0000003c\s*$", before, re.M):
                raise RuntimeError(f"unexpected initial PM controller state, see {log}")
            shared = ["peek 0x04281040 1", "peek 0x04280080 1"] if core else []
            shared_before = [run(cmd) for cmd in shared]
            for reply, address, mask in zip(shared_before, ("04281040", "04280080"),
                                             (0xd0000000, 0x1c0)):
                word = re.search(rf"^{address}:\s+([0-9a-fA-F]{{8}})\s*$", reply, re.M)
                if not word or int(word[1], 16) & mask != mask:
                    raise RuntimeError(f"codec resource is not idle, see {log}")
            if run(boot_path) != boot:
                raise RuntimeError("camera restarted before test")
            command = "reset-after-lcd" if core else "cycle-after-lcd"
            if frame:
                trace = ROOT / "out/h264-stock-trace"
                reference = json.loads((trace/"stock-run07/HC06TEST.JSON").read_text())
                fixtures = {"/run/z50-log/H09TABLE.BIN":
                            hashlib.sha256((trace/"stock-run10/H09TABLE.BIN").read_bytes()).hexdigest(),
                            "/run/z50-log/H264TEST/HC06TEST.264": reference["sha256"]}
                for path, digest in fixtures.items():
                    if run("sha256 " + path, 60).split() != [digest, path]:
                        raise RuntimeError(f"fixture differs: {path}")
                command = ("sequence-alt-after-lcd" if alternate else
                           "clip-after-lcd" if clip else "preview-after-lcd" if preview else
                           "sequence-after-lcd" if sequence else "first-frame-after-lcd")
            previous = set(c.run("dmesg 256", 20).splitlines())
            started = time.monotonic()
            result = run(f"write {dev}/{attr} {command}", 120 if frame else 20)
            command_seconds = time.monotonic() - started
            # The USB driver can log dozens of setup packets during a single
            # console request. Read the kernel log before the next MMIO dump.
            kernel_log = c.run("dmesg 256", 20)
            second = clock_sample()
            print(f"host command {command_seconds:.3f}s incl. staging and USB; "
                  f"clock comparison: camera {second[0]-clock_before[0]:.3f}s, "
                  f"host {second[1]-clock_before[1]:.3f}s "
                  f"(USB uncertainty ±{second[2]+clock_before[2]:.3f}s)",
                  file=out, flush=True)
            messages = [line for line in kernel_log.splitlines() if line not in previous
                        and ("PD1" in line or "codec" in line)]
            print("z50> dmesg 256 (decoder messages)", *messages, sep="\n", file=out, flush=True)
            if alternate and not any("codec layout: alternate=1 " in m for m in messages):
                raise RuntimeError("Alternate placement not confirmed by decoder")
            after = run("peek 0x04287000 7")
            shared_after = [run(cmd) for cmd in shared]
            if frame:
                sequence_rows = run(f"cat {dev}/sequence_samples") if sequence else None
                samples = run(f"cat {dev}/frame_samples")
                matches = match_banks(samples, reference)
                print("bank -> reference frame:", matches, file=out, flush=True)
                print(f"Bank to reference-frame matches: {matches}")
            verified = any(("codec core verified:" if core else
                            "PD1 cycle verified: 0x3c -> 0x3e -> 0x3c") in m for m in messages)
            if core:
                flags = re.findall(r"codec local flags: (\w+) -> (\w+) -> (\w+)$",
                                   "\n".join(messages), re.M)
                verified = verified and len(flags) == 1 and tuple(int(v, 0) for v in flags[0]) == (0, 15, 0)
            if (run(boot_path) != boot or result != "ok" or before != after
                    or shared_before != shared_after or not verified):
                raise RuntimeError(f"cycle not verified, see {log}")
            if frame:
                if not matches:
                    raise RuntimeError(f"no reference pixels found, see {log}")
                status = dict(field.split("=") for field in samples.splitlines()[0].split())
                last_bank = int(status["bank"])
                if sequence:
                    times = verify_sequence(sequence_rows, reference)
                if (matches.get(last_bank) != (8 if sequence else 1)
                        or int(status["size"], 0) != 0xef86):
                    raise RuntimeError(f"sampled pixels and hardware completion disagree, see {log}")
            if sequence:
                summary = (f"8 pictures verified in presentation order; first={times[0]} us, "
                           f"total={times[-1]} us, completion intervals (us)="
                           f"{[b-a for a, b in zip(times, times[1:])]}")
                print(summary, file=out)
                print(summary)
            if preview:
                ref = reference["output_frames"][0]
                for key, part in [("Y", "head -c 8294400"), ("CbCr", "tail -c 4147200")]:
                    digest = run(f"sh {part} {dev}/preview_nv12 | sha256sum", 120).split()
                    if not digest or digest[0] != ref[key]:
                        raise RuntimeError(f"Full {key} plane differs from frame 1")
                print("Full 4K NV12 snapshot matched the reference", file=out, flush=True)
            if clip:
                from h264_clip_reference import clip_digest
                ref = clip_digest(trace/"stock-run07/HC06TEST.264", reference)
                if run(f"sh sha256sum {dev}/clip_nv16", 60).split()[:1] != [ref]:
                    raise RuntimeError("LCD clip differs from the reference decode")
                work = run("user mktemp -d /tmp/z50-clip-XXXXXX")
                if not re.fullmatch(r"/tmp/z50-clip-[A-Za-z0-9]{6}", work):
                    raise RuntimeError("Cannot create viewer directory")
                c.upload_bytes(Path(__file__).with_name("play_h264_clip.py").read_bytes(),
                               "/run/z50-x/root"+work+"/play.py")
                if "LCD acknowledged all eight" not in run(f"user python3 {work}/play.py", 25):
                    raise RuntimeError("LCD did not confirm playback")
            print(f"Verified {attr} on boot {boot}; {log}")
    finally:
        c.port.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, help="new file for the USB transcript")
    parser.add_argument("--core", action="store_true", help="exercise the decoder clocks and local reset")
    parser.add_argument("--frame", action="store_true", help="submit the verified UHD fixture and compare pixels")
    parser.add_argument("--sequence", action="store_true", help="verify eight consecutive UHD completions and timings")
    parser.add_argument("--preview", action="store_true", help="publish one immutable full NV12 frame and verify both planes")
    parser.add_argument("--clip", action="store_true", help="verify all eight LCD frames and play them on the main layer")
    parser.add_argument("--alternate", action="store_true", help="verify the eight UHD pictures with alternate DMA placement")
    args = parser.parse_args()
    test(args.log, args.core, args.frame, args.sequence, args.preview, args.clip, args.alternate)
