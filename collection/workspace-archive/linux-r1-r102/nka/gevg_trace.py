"""Build the Nikon C2.60 GEVG observer and inspect SD captures."""
import argparse
import binascii
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
HEADER = struct.Struct("<9I")
ROW = struct.Struct("<49I")


def build(output):
    sys.path.insert(0, str(HERE.parents[1] / "emulator/tools"))
    import build_nka
    build_nka.APPS["gevg"] = ([HERE / "gevg_trace.c"], "gevg_trace_main", "GEVGTRACE")
    data, info = build_nka.build_app("gevg")
    magic, offset, _, size, *rest = struct.unpack_from(build_nka.HEADER, data)
    if (magic != build_nka.MAGIC or size != len(data) - offset
            or binascii.crc_hqx(data[offset:], 0) != rest[-2]):
        raise ValueError("Invalid NKA image")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    print(info)


def decode(data):
    if len(data) < HEADER.size:
        raise ValueError("Incomplete GEVG header")
    magic, version, size, count, status, clear, set_, h_e8, h_152 = HEADER.unpack_from(data)
    if (magic != 0x31545647 or version not in (1, 2, 3) or size != ROW.size or count > 3001
            or status > 3 or bool(count) != bool(status)
            or len(data) != HEADER.size + size*count):
        raise ValueError("Invalid GEVG capture length, version or status")
    rows = list(ROW.iter_unpack(data[HEADER.size:]))
    if any(a[0] > b[0] for a, b in zip(rows, rows[1:])):
        raise ValueError("GEVG timestamps out of order")
    if status == 1 and rows[-1][0] < 30000:
        raise ValueError("Completed capture shorter than 30 seconds")
    result = dict(version=version, status=["started", "complete", "stopped", "sample_limit"][status],
                  samples=count, group0_clear_set=[hex(clear), hex(set_)],
                  resource_handles=[hex(h_e8), hex(h_152)])
    # A stable descriptor can remain in a freed slot. Count changes only
    # between consecutive qualified samples. Pending/active IRQs are separate
    # evidence; sampling can miss short pulses and cannot count completions.
    groups = {}
    for phase, select in [("first_5_seconds", lambda ms: ms < 5000),
                          ("remaining_time", lambda ms: ms >= 5000)]:
        section = [r for r in rows if select(r[0])]
        irq_hits = [0, 0, 0]
        jobs, transitions, prev = set(), 0, None
        prefixes = [set(), set()]
        for r in section:
            for bit in range(3):
                irq_hits[bit] += bool((r[4] | r[5]) & (2 << bit))
            kind = (r[10] >> 8) & 255
            eligible = (r[9] == 1 and not (r[10] & 2) and kind in (1, 8, 10)
                        and (r[12] or r[14]))
            job = (r[6], r[7], kind, *r[11:15]) if eligible else None
            if job is not None:
                jobs.add(job)
                transitions += int(prev is not None and job != prev)
                for ch in range(2):
                    n = r[15+ch]
                    if n > 16 or n > r[12+2*ch]:
                        raise ValueError("Invalid GEVG prefix length")
                    if n:
                        at = 17 + ch*16
                        prefixes[ch].add(r[at:at+n])
            prev = job
        groups[phase] = dict(samples=len(section), stable_slot_samples=sum(r[9]==1 for r in section),
                             distinct_list_descriptors=len(jobs),
                             consecutive_descriptor_changes=transitions,
                             distinct_command_prefixes=[len(p) for p in prefixes],
                             example_command_words=[[hex(w) for w in min(p)] if p else []
                                                    for p in prefixes],
                             irq_sample_hits_129_130_131=irq_hits,
                             clock_on_samples=sum(not (r[2] & (1 << 28)) for r in section),
                             raw_line_status_values=sorted({hex(r[3]) for r in section}))
    result.update(duration_ms=rows[-1][0] if rows else 0, phases=groups)
    return result


def decode_pairs(data):
    head = struct.Struct("<4I")
    record = struct.Struct("<3206I")
    if len(data) < head.size:
        raise ValueError("Incomplete GEVG command header")
    magic, version, size, count = head.unpack_from(data)
    if ((magic, version, size) != (0x31505647, 1, record.size) or count > 8 or
            len(data) != head.size + size*count):
        raise ValueError("Invalid GEVG command capture")
    result = []
    for r in record.iter_unpack(data[head.size:]):
        channels = []
        for ch in range(2):
            address, n = r[2+2*ch:4+2*ch]
            if address & 7 or not 2 <= n <= 1600 or n % 2:
                raise ValueError("Invalid GEVG list descriptor")
            start = 6+1600*ch
            words = r[start:start+n]
            regs, at = set(), 0
            while at < n:
                hdr = words[at]
                at += 1
                if hdr == 0:
                    continue
                op, length = hdr & 7, ((hdr >> 3) & 255)+1
                if op not in (2,4,6) or at+length > n:
                    break
                if op in (4,6):
                    first = hdr >> 16
                    regs.update(range(first, first+(length if op==6 else 1)))
                at += length
            else:
                channels.append(dict(address=hex(address), words=n, parsed=True,
                                     registers=[hex(v) for v in sorted(regs)]))
                continue
            channels.append(dict(address=hex(address), words=n, parsed=False,
                                 unrecognized_header_index=at-1, header=hex(hdr)))
        result.append(dict(ms=r[0], job=hex(r[1]), channels=channels))
    return dict(pairs=count, records=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="cmd", required=True)
    cmd.add_parser("build").add_argument("output", type=Path)
    cmd.add_parser("read").add_argument("capture", type=Path)
    args = parser.parse_args()
    if args.cmd == "build":
        build(args.output)
    else:
        data = args.capture.read_bytes()
        print(json.dumps(decode_pairs(data) if data.startswith(b"GVP1") else decode(data), indent=2))
