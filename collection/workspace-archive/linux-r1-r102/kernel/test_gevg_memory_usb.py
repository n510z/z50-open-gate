"""Read the GEVG probe from the booted camera and verify RAM ownership."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bt_console import Console

PROBE = "/sys/bus/platform/devices/20180000.graphics/dma_probe"


def verify(probe, iomem):
    m = re.fullmatch(r"arena=(0x[\da-f]+) bytes=(\d+) target=(0x[\da-f]+) "
                     r"scratch=(0x[\da-f]+) cpu_readback=ok submitted=0", probe)
    if not m:
        raise ValueError(f"Missing or unexpected GEVG probe result: {probe}")
    arena, size, target, scratch = (int(v, 0) for v in m.groups())
    if (arena, size, target-arena, scratch-arena) != (0xcd000000, 0x800000, 0x10040, 0x400000):
        raise ValueError("GEVG allocation differs from the tested layout")
    ram = [(int(a, 16), int(b, 16)) for a, b in
           re.findall(r"^\s*([\da-f]+)-([\da-f]+) : System RAM$", iomem, re.M)]
    if not ram or any(lo < arena+size and hi >= arena for lo, hi in ram):
        raise ValueError("GEVG region missing from the map or overlapping System RAM")
    # The upper DDR bank should still extend on both sides of the hole.
    if not (any(end == arena-1 for _, end in ram)
            and any(start == arena+size for start, _ in ram)):
        raise ValueError("Missing adjacent RAM extents")


def main(output):
    c = Console()
    try:
        boot_command = "cat /proc/sys/kernel/random/boot_id"
        boot = c.run(boot_command).strip()
        probe = c.run("cat " + PROBE).strip()
        iomem = c.run("cat /proc/iomem").strip()
        if not re.fullmatch(r"[0-9a-f-]{36}", boot) or c.run(boot_command).strip() != boot:
            raise RuntimeError("Boot changed during the read")
        verify(probe, iomem)
        record = dict(boot=boot, probe=probe, iomem=iomem.splitlines())
        with (output / f"gevg-memory-{boot}.json").open("x", encoding="utf-8") as f:
            json.dump(record, f, indent=2)
        print(probe)
    finally:
        c.port.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    main(p.parse_args().output)
