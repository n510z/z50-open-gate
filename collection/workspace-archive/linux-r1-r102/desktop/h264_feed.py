"""Prepare a single-track AVC video stream from a Nikon MOV for the Z50 decoder."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import time

BANK = 64 << 20
START = bytes.fromhex("00000001")
U32 = struct.Struct(">I")


def boxes(file, start, end):
    while start < end:
        file.seek(start)
        header = file.read(8)
        if len(header) != 8:
            raise ValueError("truncated MOV box")
        length, name = struct.unpack(">I4s", header)
        if length == 1:
            length, = struct.unpack(">Q", file.read(8))
        elif length == 0:
            length = end - start
        payload = file.tell()
        stop = start + length
        if not payload <= stop <= end:
            raise ValueError(f"invalid {name!r} box size")
        yield name, payload, stop
        start = stop


def child(file, span, key):
    for name, start, end in boxes(file, *span):
        if name == key:
            return start, end
    raise ValueError(f"missing {key!r} box")


def table(file, span, fmt):
    start, end = span
    file.seek(start+4)
    count, = U32.unpack(file.read(4))
    row = struct.Struct(fmt)
    if end-start != 8+row.size*count:
        raise ValueError("invalid MOV table length")
    return list(row.iter_unpack(file.read(end-file.tell())))


def config(data):
    if len(data) < 7 or data[0] != 1:
        raise ValueError("missing AVC configuration")
    width = 1+(data[4]&3)
    pos = 5
    sets = []
    for mask in (31,255):
        if pos >= len(data):
            raise ValueError("truncated AVC configuration")
        count = data[pos]&mask
        pos += 1
        for _ in range(count):
            size, = struct.unpack_from(">H",data,pos)
            pos += 2
            if not size or pos+size > len(data):
                raise ValueError("truncated AVC parameter set")
            sets.append(data[pos:pos+size])
            pos += size
    return width, sets


def movie_samples(file):
    length = file.seek(0,2)
    moov = child(file,(0,length),b"moov")
    for kind, a, b in boxes(file,*moov):
        if kind != b"trak":
            continue
        media = child(file,(a,b),b"mdia")
        handler,_ = child(file,media,b"hdlr")
        file.seek(handler+8)
        if file.read(4) != b"vide":
            continue
        stbl = child(file,child(file,media,b"minf"),b"stbl")
        break
    else:
        raise ValueError("no video track")
    atoms = {name:(start,end) for name,start,end in boxes(file,*stbl)}
    start,end = atoms[b"stsd"]
    descriptions = list(boxes(file,start+8,end))
    if len(descriptions)!=1 or descriptions[0][0]!=b"avc1":
        raise ValueError("expected one avc1 sample description")
    _, start,end = descriptions[0]
    a,b = child(file,(start+78,end),b"avcC")
    file.seek(a)
    width, sets = config(file.read(b-a))
    mapping = table(file,atoms[b"stsc"],">III")
    chunks = table(file,atoms[b"co64"],">Q") if b"co64" in atoms else table(file,atoms[b"stco"],">I")
    a,b = atoms[b"stsz"]
    file.seek(a+4)
    fixed,count = struct.unpack(">II",file.read(8))
    if b-a != 12+(0 if fixed else 4*count):
        raise ValueError("invalid sample sizes")
    sizes = file.read(b-file.tell())
    first_chunks=[row[0] for row in mapping]
    if (not chunks or not mapping or first_chunks[0]!=1 or first_chunks[-1]>len(chunks)
            or first_chunks!=sorted(set(first_chunks))):
        raise ValueError("invalid chunk mapping")
    def packets():
        index = run = 0
        for chunk,(pos,) in enumerate(chunks,1):
            if run+1<len(mapping) and chunk==mapping[run+1][0]:
                run+=1
            _,n,desc = mapping[run]
            if not n or desc!=1 or index+n>count:
                raise ValueError("invalid samples per chunk")
            file.seek(pos)
            for _ in range(n):
                size = fixed or U32.unpack_from(sizes,index*4)[0]
                if not 0<size<=BANK or pos+size>length:
                    raise ValueError("invalid video packet range")
                payload=file.read(size)
                if len(payload)!=size:
                    raise ValueError("truncated video packet")
                yield payload
                pos+=size
                index+=1
        if index!=count:
            raise ValueError("missing video samples")
    return width,sets,packets()


def access_units(file):
    width,sets,packets = movie_samples(file)
    configured = False
    for packet in packets:
        pos=0
        output=bytearray()
        present=set()
        while pos<len(packet):
            if len(packet) - pos < width:
                raise ValueError("truncated NAL length")
            size=int.from_bytes(packet[pos:pos+width],"big")
            pos+=width
            if not size or pos+size>len(packet):
                raise ValueError("invalid AVC NAL unit size")
            nal=memoryview(packet)[pos:pos+size]
            kind=nal[0]&31
            if kind in (7,8):
                present.add(bytes(nal))
            if kind in (1,5) and not configured:
                for parameter in sets:
                    if parameter not in present:
                        output.extend(START)
                        output.extend(parameter)
                configured=True
            output.extend(START)
            output.extend(nal)
            pos+=size
        yield output


def feed(movie, output=None):
    offset = frames = 0
    boundary=0
    window=bytearray()
    signatures=[]
    with movie.open("rb") as src:
        for unit in access_units(src):
            frames+=1
            end=offset+len(unit)
            while boundary<end:
                lo=max(offset,boundary)
                hi=min(end,boundary+4128)
                if hi>lo:
                    window.extend(memoryview(unit)[lo-offset:hi-offset])
                if end<boundary+4128:
                    break
                signatures.append(hashlib.sha256(window[:128]+window[4096:4128]).hexdigest())
                window.clear()
                boundary+=BANK
            if output is not None:
                output.write(unit)
            offset=end
    return dict(frames=frames,bytes=offset,bank_signatures=signatures)



def camera_test():
    test_dir = Path(__file__).resolve().parent
    movie = test_dir.parent / "DCIM" / "100NZ_50" / "DSC_0002.MOV"
    status = Path("/tmp/z50-h264-feed.json")
    started = time.monotonic()
    report = {"movie": movie.name, "operation": "pack-and-compare"}
    try:
        reference = json.loads((test_dir / "input-reference.json").read_text())
        result = feed(movie)
        report.update(result)
        report["passed"] = result == reference
    except (OSError, ValueError, struct.error, KeyError) as exc:
        report.update(passed=False, error=str(exc))
    report["seconds"] = round(time.monotonic() - started, 3)
    message = json.dumps(report)
    temporary = status.with_suffix(".tmp")
    temporary.write_text(message + "\n")
    temporary.replace(status)
    print(message)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path, nargs="?")
    parser.add_argument("--output", type=Path, help="write elementary stream to a new file")
    parser.add_argument("--check", type=Path, help="compare with a stock-camera reference")
    parser.add_argument("--camera-test", action="store_true", help="test the reference movie and save the result in /tmp")
    args = parser.parse_args()
    if args.camera_test:
        if args.movie or args.output or args.check:
            parser.error("--camera-test must be used on its own")
        sys.exit(camera_test())
    if args.movie is None:
        parser.error("provide a movie or use --camera-test")
    if args.output:
        with args.output.open("xb") as dest:
            result = feed(args.movie, dest)
    else:
        result = feed(args.movie)
    if args.check and result != json.loads(args.check.read_text(encoding="utf-8")):
        sys.exit("Input stream differs from the reference")
    print(json.dumps(result))
