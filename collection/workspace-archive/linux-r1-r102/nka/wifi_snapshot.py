"""Build the Nikon Wi-Fi snapshot application or compare its OFF and ON reports."""
import argparse
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent


def read_report(path):
    data = path.read_bytes()
    row = struct.Struct("<65I")
    if len(data) != 8 + 3*row.size or struct.unpack_from("<II", data) != (0x31465357, 1):
        raise ValueError(f"invalid Wi-Fi snapshot: {path}")
    return list(row.iter_unpack(data[8:]))


def compare(before, after):
    for name, rows in (("first", before), ("second", after)):
        print(name, "reset / SDIO driver byte / IRQ shadow / service byte:")
        for r in rows:
            print("   ", r[0], "ms", *(hex(v) for v in r[1:5]))
    print("Stable GPIO differences (changing bits within either snapshot excluded):")
    for i in range(60):
        a = [r[5+i] for r in before]
        b = [r[5+i] for r in after]
        unstable = (a[0]^a[1]) | (a[0]^a[2]) | (b[0]^b[1]) | (b[0]^b[2])
        changed = (a[0]^b[0]) & ~unstable
        if changed:
            print(f"bank +0x{i//12*256:03x}, port {i%12}, mask 0x{changed:04x}: "
                  f"0x{a[0]&changed:04x} -> 0x{b[0]&changed:04x}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build").add_argument("output", type=Path)
    sub.add_parser("build-trace").add_argument("output", type=Path)
    sub.add_parser("trace").add_argument("report", type=Path)
    diff = sub.add_parser("compare")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    args = parser.parse_args()
    if args.command in ("build", "build-trace"):
        sys.path.insert(0, str(HERE.parents[1] / "emulator/tools"))
        import build_nka
        build_nka.APPS["wifi"] = ([HERE/"wifi_snapshot.c"], "wifi_snapshot_main", "WIFISNAPSHOT")
        if args.command == "build-trace":
            build_nka.APPS["wifi"] = ([HERE/"wifi_trace.c"], "wifi_trace_main", "WIFITRACE")
        image, _ = build_nka.build_app("wifi")
        args.output.mkdir(parents=True, exist_ok=True)
        path = args.output/"SNAKE.NKA"
        path.write_bytes(image)
        print(path, len(image))
    elif args.command == "trace":
        data = args.report.read_bytes()
        if len(data) < 16:
            raise ValueError("short trace header")
        magic, ver, count, done = struct.unpack_from("<4I", data)
        sys_offsets = (0x1c, 0x20, 0x28, 0x2c, 0x3c, 0x58, 0x5c)
        setup = ("CLK select", "SYS 80", "SYS 84", "SYS 88", "SYS 8c",
                 "SDIO requested clock", "SDIO clock limit", "WDC state 0", "WDC state 1", "WDC state 2")
        host_offsets = (0x024, 0x028, 0x02c, 0x03c, 0x040, 0x044, 0x100, 0x108,
                        0x114, 0x124, 0x200, 0x210, 0x220, 0x230)
        if ver == 5:
            host_offsets += (0x00c,)
        if magic != 0x31544657 or ver not in (1, 2, 3, 4, 5):
            raise ValueError("unrecognized trace format")
        width = 65 + (len(sys_offsets) if ver >= 2 else 0) + (len(setup) if ver >= 3 else 0)
        if ver >= 4:
            width += 1 + len(host_offsets)
        row = struct.Struct(f"<{width}I")
        if count > 1201 or len(data) != 16 + count*row.size:
            raise ValueError("invalid trace")
        if done == 0:
            raise SystemExit("Capture started; final samples have not been saved")
        if done not in (1, 2) or not count:
            raise ValueError("invalid completion marker")
        rows = list(row.iter_unpack(data[16:]))
        start = rows[0][0]
        print("Samples:", count, "span (ms):", (rows[-1][0]-start) & 0xffffffff, "completion:", done)
        previous = None
        previous_sys = None
        previous_setup = None
        previous_host = None
        for r in rows:
            if ver >= 2:
                current_sys = r[65:65 + len(sys_offsets)]
                for i, value in enumerate(current_sys):
                    if previous_sys is None or previous_sys[i] != value:
                        print((r[0]-start) & 0xffffffff, "ms SYSCTL",
                              hex(0x04281000 + sys_offsets[i]), hex(value))
                previous_sys = current_sys
            if ver >= 3:
                current_setup = r[65 + len(sys_offsets):65 + len(sys_offsets) + len(setup)]
                for i, value in enumerate(current_setup):
                    if previous_setup is None or previous_setup[i] != value:
                        print((r[0]-start) & 0xffffffff, "ms", setup[i], hex(value))
                previous_setup = current_setup
            if ver >= 4 and r[-len(host_offsets)-1]:
                current_host = r[-len(host_offsets):]
                for i, (off, value) in enumerate(zip(host_offsets, current_host)):
                    if previous_host is None or previous_host[i] != value:
                        print((r[0]-start) & 0xffffffff, "ms SDIO1", hex(0x2a200000 + off), hex(value))
                previous_host = current_host
            state = (*r[1:5], r[5+8] & 0x2000, r[5+10] & 8, r[5+11] & 8, r[5+24+8] & 0xc000)
            if state != previous:
                print((r[0]-start) & 0xffffffff, "ms reset/driver/IRQ/service/P8/P10/P11/mux:", *(hex(v) for v in state))
                previous = state
    else:
        compare(read_report(args.before), read_report(args.after))
