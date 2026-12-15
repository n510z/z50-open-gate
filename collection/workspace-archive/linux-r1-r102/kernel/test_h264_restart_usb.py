"""Verify that the Nikon hardware decoder can reopen on the same Linux boot."""
import argparse
import json
from pathlib import Path
import re

from profile_h264_layout_usb import measurement
from test_h264_power_usb import test


def verify_restart(directory):
    directory.mkdir(parents=True, exist_ok=False)
    runs = []
    for name in ("lcd", "reopen", "reopen-again"):
        log = directory / f"{name}.txt"
        test(log, sequence=True, clip=name == "lcd")
        run = measurement(log, alternate=False)
        matches = re.findall(r"codec close: raw=(0x[0-9a-f]+) elapsed_us=(\d+) result=0\b",
                             log.read_text(encoding="utf-8"))
        if len(matches) != 1:
            raise RuntimeError(f"Missing confirmed slot close in {log}")
        raw, delay = matches[0]
        irq = int(raw, 16)
        if not irq & (1 << 7) or irq & ((1 << 13) | (1 << 14)):
            raise RuntimeError(f"Unexpected close interrupt in {log}: {raw}")
        if runs and any(run[k] != runs[0][k] for k in ("boot", "input", "pictures", "tail")):
            raise RuntimeError(f"Boot or physical DMA placement changed in {log}")
        runs.append(dict(run, name=name, close_irq=raw, close_us=int(delay)))
    (directory / "restart.json").write_text(json.dumps(runs, indent=2), encoding="utf-8")
    print("Three consecutive eight-picture runs completed on the same boot and DMA layout.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory for the three USB traces")
    verify_restart(parser.parse_args().directory)
