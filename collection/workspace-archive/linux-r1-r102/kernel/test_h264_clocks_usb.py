"""Sample always-on clock controls during the verified eight-picture job."""
import argparse
import json
import re
import time
from pathlib import Path

from test_h264_power_usb import Console, ROOT, verify_sequence


def capture(output):
    device = "/sys/bus/platform/devices/24070000.video-codec"
    addresses = (0x04280024, 0x04280034, 0x04280074, 0x04281030)
    reference = json.loads((ROOT / "out/h264-stock-trace/stock-run07/HC06TEST.JSON").read_text())
    console = Console()

    def run(command):
        return console.run(command, 30).strip()

    def read_word(addr):
        match = re.fullmatch(rf"{addr:08x}:\s+([0-9a-fA-F]{{8}})", run(f"peek {addr:#x} 1"))
        if not match:
            raise RuntimeError(f"missing controller word at {addr:#x}")
        return int(match[1], 16)

    def read_words(base, count):
        words = []
        for line in run(f"peek {base:#x} {count}").splitlines():
            fields = re.fullmatch(r"([0-9a-fA-F]{8}):((?:\s+[0-9a-fA-F]{8})+)", line)
            if not fields or int(fields[1], 16) != base + 4 * len(words):
                raise RuntimeError(f"unexpected readback at {base:#x}")
            words.extend(int(v, 16) for v in fields[2].split())
        if len(words) != count:
            raise RuntimeError(f"incomplete readback at {base:#x}")
        return words

    def sample():
        before = read_word(0x04280080) & 0x1c0
        selectors = read_words(0x04280000, 30)
        window = selectors[9:]
        # Both ranges were also captured by USBCLK on the stock camera.
        # Collect the raw words without assuming a PLL layout or input rate.
        pll_controls = read_words(0x04264000, 16)
        values = [window[0], window[4], window[20], read_word(addresses[3])]
        group = read_words(0x04280078, 5)
        status = read_word(0x0426a000)
        # These status registers live in the always-on controller. Restrict
        # comparisons to the codec's three resource lines and PD1.
        resources = read_word(0x04281040) & 0xd0000000
        pd1 = read_word(0x0428700c) & 2
        after = read_word(0x04280080) & 0x1c0
        return dict(gates_before=before, words=values, resource_lines=resources,
                    pd1=pd1, gates_after=after, clock_78_to_88=group,
                    words_80000_to_80020=selectors[:9], words_80024_to_80074=window,
                    words_64000_to_6403c=pll_controls, status_426a000=status)

    try:
        boot_path = "cat /proc/sys/kernel/random/boot_id"
        boot = run(boot_path)
        if not re.fullmatch(r"[0-9a-f-]{36}", boot) or output.exists():
            raise RuntimeError("missing Linux boot ID or output already exists")
        if "lcd-init PASS:" not in run("cat /run/lcd.log") or run("cat /sys/module/z50_stages/parameters/ramfix") != "0":
            raise RuntimeError("camera is outside the verified LCD and power configuration")
        before = sample()
        if (before["gates_before"] != 0x1c0 or before["gates_after"] != 0x1c0
                or before["resource_lines"] != 0xd0000000 or before["pd1"]):
            raise RuntimeError("codec is busy")
        work = run("sh mktemp -d /run/h264clock.XXXXXX")
        if not re.fullmatch(r"/run/h264clock\.[a-zA-Z0-9]+", work):
            raise RuntimeError("could not create result directory")
        run(f"sh (echo sequence-after-lcd > {device}/test_core; echo $? > {work}/status) </dev/null >/dev/null 2>&1 &")
        rows = []
        start = time.monotonic()
        while time.monotonic() - start < 25:
            rows.append(sample())
            status = run(f"sh if test -s {work}/status; then cat {work}/status; fi")
            if status == "0":
                break
            if status:
                raise RuntimeError(f"decoder test returned {status}")
        else:
            raise RuntimeError("decoder test did not finish successfully")
        times = verify_sequence(run(f"cat {device}/sequence_samples"), reference)
        after = sample()
        active = [s for s in rows if s["gates_before"] == s["gates_after"] == 0
                  and not (s["clock_78_to_88"][2] & 0x1c0) and s["pd1"] == 2
                  and s["resource_lines"] == 0]
        # Other peripherals share these gate words and may change independently.
        if (not active or any(after[k] != before[k] for k in
                              ("words", "gates_before", "gates_after", "resource_lines", "pd1"))
                or boot != run(boot_path)):
            raise RuntimeError("no stable active sample or camera state changed")
        result = dict(boot=boot, addresses=[hex(a) for a in addresses], before=before, after=after,
                      samples=rows, active_count=len(active), frame_elapsed_us=times)
        with output.open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        print(f"{len(active)} active samples, 8 verified outputs; controls:",
              sorted({tuple(hex(v) for v in s["words"]) for s in active}))
    finally:
        console.port.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    capture(parser.parse_args().output)
