"""Build the C2.60 playback observer or summarize a completed camera report."""
import argparse
import binascii
import json
import hashlib
import re
from pathlib import Path
import struct
import sys
import time

HERE = Path(__file__).resolve().parent
HEADER = struct.Struct("<5I")
ROW = struct.Struct("<38I")
ROW_V2 = struct.Struct("<69I")
ROW_V3 = struct.Struct("<139I")
ROW_V4 = struct.Struct("<172I")
ROW_V5 = struct.Struct("<254I")
ROW_V6 = struct.Struct("<290I")
ROW_V7 = struct.Struct("<300I")
ROW_V8 = struct.Struct("<309I")
ROW_V10 = struct.Struct("<313I")
ROW_V12 = struct.Struct("<335I")


def build(path):
    sys.path.insert(0, str(HERE.parents[1] / "emulator/tools"))
    import build_nka
    build_nka.APPS["trace"] = ([HERE / "h264_trace.c"], "h264_trace_main", "H264TRACE")
    data, info = build_nka.build_app("trace")
    magic, offset, _, size, *rest = struct.unpack_from(build_nka.HEADER, data)
    if (magic != build_nka.MAGIC or size != len(data) - offset
            or binascii.crc_hqx(data[offset:], 0) != rest[-2]):
        raise ValueError("Invalid NKA image")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    print(info)


def unpack(data):
    if len(data) < HEADER.size:
        raise ValueError("Truncated trace header")
    magic, version, size, count, done = HEADER.unpack_from(data)
    row = {1: ROW, 2: ROW_V2, 3: ROW_V3, 4: ROW_V4, 5: ROW_V5, 6: ROW_V6, 7: ROW_V7,
           8: ROW_V8, 9: ROW_V8, 10: ROW_V10, 11: ROW_V10, 12: ROW_V12}.get(version)
    if (magic != 0x31444348 or row is None or size != row.size
            or count > (801 if version == 1 else 48 if version in (11, 12) else 10)):
        raise ValueError("Unrecognized HCD1 trace")
    if len(data) != HEADER.size + count * size or done not in (0, 1, 2):
        raise ValueError("Invalid trace length or completion marker")
    return version, done, list(row.iter_unpack(data[HEADER.size:]))


def summarize(version, done, rows):
    count = sum(r is not None for r in rows)
    irqs, banks, patches, inputs = set(), set(), set(), set()
    clients, client_tables, context_words = set(), set(), set()
    setups = set()
    pixels = set()
    prefixes, clocks = set(), set()
    transitions = 0
    prev = None
    for r in rows:
        if r is None:
            prev = None
            continue
        valid = r[6]
        if version >= 5:
            clocks.add((r[7:9],r[172]))
            if r[173] in (1,2):
                for bank in range(2):
                    start=174+40*bank
                    data=struct.pack("<40I",*r[start:start+40])
                    prefixes.add((bank,data[:128].hex(),data[128:].hex()))
        if version >= 4 and r[139] in (1,2):
            pixels.add(hashlib.sha256(struct.pack("<32I",*r[140:172])).hexdigest())
        if valid & 1:
            if prev is not None and prev != r[1]:
                transitions += 1
                if version == 1:
                    irqs.add(r[3])
                else:
                    for distance in range(1, ((r[1] - prev) % 32) + 1):
                        irqs.add(r[37 + (prev + distance) % 32])
            prev = r[1]
        else:
            prev = None
        if valid & 2:
            if version < 3:
                context_words.add(tuple(r[15:19]))
            for i in range(2):
                if version >= 3 and r[7+i] == 1:
                    start = 69 + 35*i
                    clients.add(r[start])
                    if valid & (32 << i):
                        inputs.add(tuple(r[start+1:start+5]))
                        client_tables.add(tuple(r[start+5:start+35]))
                        if version >= 6:
                            start = 254 + i * 18
                            setup = r[start:start+18]
                            if setup[3] & 1:
                                setups.add((i, r[69+35*i], *setup))
                if valid & (4 << i):
                    banks.add(tuple(r[9 + 3*i:12 + 3*i]))
        if valid & 16:
            patches.add(tuple(r[19:37]))
    stamps = [r[0] for r in rows if r is not None]
    snapshots = {}
    resources = {}
    clock_controls = {}
    clock_windows = {}
    if version >= 7:
        for r in rows:
            if r is None:
                continue
            phase = ("frame" if r[294] in (1,2) else
                     "client" if 1 in r[7:9] else "no_client" if r[6]&2 else "unknown")
            state = (phase, r[290:294]+(r[172],), r[295:300] if phase=="frame" else ())
            snapshots[state] = snapshots.get(state, 0) + 1
            if version >= 10:
                state = (phase, r[309:313])
                clock_controls[state] = clock_controls.get(state, 0) + 1
            if version >= 12:
                state = (phase, r[313:334], r[334])
                clock_windows[state] = clock_windows.get(state, 0) + 1
            if version >= 8:
                resource = (phase, r[300:302], r[302], r[303:309])
                resources[resource] = resources.get(resource, 0) + 1
    return dict(samples=count, completion={0:"partial",1:"finished",2:"stopped"}[done],
                **({"clock_windows":[dict(phase=p, words_80024_to_80074=w,
                                           status_426a000=status, samples=n)
                                     for (p,w,status),n in sorted(clock_windows.items())]}
                   if version>=12 else {}),
                **({"clock_controls":[dict(phase=p, words_80024_80034_80074_81030=w, samples=n)
                    for (p,w),n in sorted(clock_controls.items())]} if version>=10 else {}),
                **({"resource_states":[dict(phase=p, group2_aliases=a, domain_status=d,
                    status_1038_to_104c=s, samples=n)
                    for (p,a,d,s),n in sorted(resources.items())]} if version>=8 else {}),
                **({"clock_and_codec_states":[dict(phase=p, clock_78_to_88=c,
                    codec_4f0_c20_d08_4d4_f1c=s, samples=n)
                    for (p,c,s),n in sorted(snapshots.items())]} if version>=7 else {}),
                span_ms=(stamps[-1]-stamps[0]) & 0xffffffff if stamps else 0,
                observed_ring_advances=transitions, sampled_raw_irqs=sorted(irqs),
                stock_size_y_c=sorted(banks), stock_input_words=sorted(inputs),
                legacy_context_words=sorted(context_words), client_addresses=sorted(clients),
                client_bank_table_words=sorted(client_tables), stock_parameter_words=sorted(patches),
                pixel_signatures=sorted(pixels), stream_prefixes=sorted(prefixes),
                slot_state_and_clock88=sorted(clocks),
                decoder_setups=[dict(slot=v[0], client=v[1], param_ptr=v[2], work_ptr=v[3],
                                     bank_count=v[4], params=v[6:18] if v[5]&2 else None,
                                     work_words=v[18:20] if v[5]&4 else None) for v in sorted(setups)])


def report(data):
    return summarize(*unpack(data))


def table_snapshot(data):
    if len(data) != HEADER.size + 4096:
        raise ValueError("incomplete patch RAM capture")
    magic, address, ms, client, size = HEADER.unpack_from(data)
    if (magic, address, size) != (0x31425448, 0xc1806e60, 4096):
        raise ValueError("unexpected patch RAM capture header")
    block = data[HEADER.size:]
    return dict(address=address, ms=ms, client=client, bytes=size,
                sha256=hashlib.sha256(block).hexdigest(), nonzero_bytes=sum(b != 0 for b in block))


def read_run(path):
    version, done, rows = unpack(path.read_bytes())
    if version in (1, 11, 12):
        return summarize(version, done, rows)
    name = path.stem.upper()
    if len(name) != 4 or not name.startswith("HC") or not name[2:].isdigit():
        raise ValueError("Provide the HCnn.BIN run header")
    parts = sorted(path.parent.glob(f"H{name[2:]}P[0-9][0-9][0-9][0-9].BIN"))
    warnings = []
    last_part = -1
    for p in parts:
        try:
            v, completion, block = unpack(p.read_bytes())
            if v != version or done:
                raise ValueError("unexpected version or data after final part")
        except ValueError as exc:
            warnings.append(f"{p.name}: {exc}")
            continue
        index = int(p.stem[-4:])
        if index != last_part + 1:
            warnings.append(f"missing part before {p.name}")
            # Invalidate continuity across missing samples in IRQ reconstruction.
            rows.append(None)
        done, last_part = completion, index
        rows.extend(block)
    result = dict(**summarize(version, done, rows), warnings=warnings)
    if version >= 9:
        table = path.with_name(f"H{name[2:]}TABLE.BIN")
        result["patch_ram"] = None
        if table.is_file():
            try:
                snapshot = table_snapshot(table.read_bytes())
            except ValueError as exc:
                warnings.append(f"{table.name}: {exc}")
            else:
                snapshot["matches_active_row"] = any(
                    r and r[294] in (1, 2) and r[6] & 16 and r[36] == snapshot["address"] and
                    r[0] == snapshot["ms"] and r[69 + 35 * (r[294]-1)] == snapshot["client"] for r in rows)
                result["patch_ram"] = snapshot
    return result


def frame_index(movie):
    """Hash the observer's 128 bytes of 8-bit NV12 samples per UHD frame."""
    import av
    entries = {}
    with av.open(str(movie)) as container:
        video = container.streams.video[0]
        if video.codec_context.name != "h264":
            raise ValueError("Expected an H.264 movie")
        for ordinal, frame in enumerate(container.decode(video), start=1):
            if (frame.width, frame.height) != (3840,2160) or frame.format.name not in ("yuv420p","yuvj420p"):
                raise ValueError("Expected native 3840x2160 planar 8-bit 4:2:0")
            luma, cb, cr = frame.planes
            y, u, v = map(memoryview, frame.planes)
            samples = bytearray(128)
            for i,(x,line) in enumerate(((256,256),(960,640),(1920,1080),(3072,1600))):
                at = line*luma.line_size+x
                samples[i*16:(i+1)*16] = y[at:at+16]
                ub = (line//2)*cb.line_size+x//2
                vb = (line//2)*cr.line_size+x//2
                dst = 64+i*16
                samples[dst:dst+16:2] = u[ub:ub+8]
                samples[dst+1:dst+16:2] = v[vb:vb+8]
            digest = hashlib.sha256(samples).hexdigest()
            entries.setdefault(digest, []).append(ordinal)
    if not entries:
        raise ValueError("Movie has no decoded frames")
    with movie.open("rb") as f:
        source_sha256 = hashlib.file_digest(f,"sha256").hexdigest()
    return dict(movie=movie.name, source_sha256=source_sha256, signatures=entries)


def packet_index(movie):
    """Index two windows at packet/NAL boundaries in both H.264 representations."""
    import av
    entries = {}
    def add(data, offsets, representation, packet):
        for offset in offsets:
            if len(data)-offset < 4128:
                continue
            windows=data[offset:offset+128]+data[offset+4096:offset+4128]
            digest=hashlib.sha256(windows).hexdigest()
            entries.setdefault(digest,[]).append([representation,packet,offset])

    with av.open(str(movie)) as container:
        stream=container.streams.video[0]
        extra=stream.codec_context.extradata
        if stream.codec_context.name!="h264" or len(extra)<5 or extra[0]!=1:
            raise ValueError("Expected an H.264 movie with AVC configuration")
        width=(extra[4]&3)+1
        convert=av.BitStreamFilterContext("h264_mp4toannexb",stream)
        count=0
        for packet in container.demux(stream):
            if not packet.size:
                continue
            count+=1
            data=bytes(packet)
            offsets=[]
            pos=0
            while pos<len(data):
                n=int.from_bytes(data[pos:pos+width],"big")
                if not n or pos+width+n>len(data):
                    raise ValueError(f"Invalid NAL length in packet {count}")
                offsets.append(pos)
                pos+=width+n
            add(data,offsets,"MOV",count)
            for filtered in convert.filter(packet):
                payload=bytes(filtered)
                starts=(m.start() for m in re.finditer(b"\x00\x00(?:\x00)?\x01",payload))
                add(payload,starts,"Annex B",count)
    if not entries:
        raise ValueError("No comparable packet windows")
    return dict(movie=movie.name, packets=count, signatures=entries)


def fetch_run(directory, header_name):
    """Copy one Nikon report through the Linux USB console, checking every byte."""
    if not re.fullmatch(r"HC[0-9]{2}\.BIN", header_name):
        raise ValueError("expected an HCnn.BIN filename")
    sys.path.insert(0, str(HERE.parent))
    from bt_console import Console, PROMPT

    console = Console()
    try:
        listing = set(console.run("ls /run/z50-log").splitlines())
        if header_name not in listing:
            raise FileNotFoundError(header_name)
        part_pattern = "H" + header_name[2:4] + r"P[0-9]{4}\.BIN"
        files = [header_name] + sorted(n for n in listing if re.fullmatch(part_pattern, n))
        table_name = "H" + header_name[2:4] + "TABLE.BIN"
        if table_name in listing:
            files.append(table_name)
        directory.mkdir(parents=True, exist_ok=True)
        for name in files:
            remote = "/run/z50-log/" + name
            digest = console.run("sha256 " + remote).split()[0]
            if not re.fullmatch(r"[a-f0-9]{64}", digest):
                raise IOError("camera did not return a digest for " + name)
            console.port.write(("cat " + remote + "\n").encode())
            wire = bytearray()
            deadline = time.monotonic() + 12
            verified = None
            while time.monotonic() < deadline:
                wire.extend(console.port.read(console.port.in_waiting or 1))
                if len(wire) > 192 * 1024:
                    break
                if not wire.endswith(PROMPT):
                    continue
                # Go inserts CR before LF. Some tty settings insert another.
                # A digest also distinguishes a literal prompt inside the payload.
                for newline in (b"\r\r\n", b"\r\n"):
                    trailer = newline + PROMPT
                    if wire.endswith(trailer):
                        payload = bytes(wire[:-len(trailer)]).replace(newline, b"\n")
                        if hashlib.sha256(payload).hexdigest() == digest:
                            verified = payload
                            break
                if verified is not None:
                    break
            if verified is None:
                raise IOError("could not verify binary data for " + name)
            if name == table_name:
                table_snapshot(verified)
            else:
                unpack(verified)
            dest = directory / name
            if dest.exists():
                if dest.read_bytes() != verified:
                    raise FileExistsError("different local capture: " + str(dest))
            else:
                with dest.open("xb") as out:
                    out.write(verified)
        return files
    finally:
        console.port.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["build", "report", "index","packet-index", "fetch"])
    p.add_argument("file", type=Path)
    p.add_argument("--reference",type=Path,help="compare a report with a saved movie index")
    p.add_argument("--packets",type=Path,help="compare input data with a packet index")
    p.add_argument("--run", help="camera report name for fetch, e.g. HC05.BIN")
    args = p.parse_args()
    if args.command == "build":
        build(args.file)
    elif args.command == "fetch":
        if not args.run:
            p.error("fetch needs --run HCnn.BIN")
        files = fetch_run(args.file, args.run)
        print(f"Verified {len(files)} files from the camera")
    elif args.command == "index":
        print(json.dumps(frame_index(args.file),indent=2))
    elif args.command == "packet-index":
        print(json.dumps(packet_index(args.file),indent=2))
    else:
        result = read_run(args.file)
        if args.reference:
            ref = json.loads(args.reference.read_text(encoding="utf-8-sig"))
            result["matching_frames"] = {v:ref["signatures"][v] for v in result["pixel_signatures"]
                                         if v in ref["signatures"]}
        if args.packets:
            packets=json.loads(args.packets.read_text(encoding="utf-8-sig"))
            result["input_matches"]=[]
            for bank,head,body in result["stream_prefixes"]:
                key=hashlib.sha256(bytes.fromhex(head+body)).hexdigest()
                result["input_matches"].append(dict(bank=bank,sha256=key,
                    candidates=packets["signatures"].get(key,[])))
        print(json.dumps(result, indent=2))
