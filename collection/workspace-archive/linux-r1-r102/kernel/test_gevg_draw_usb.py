"""Run the fixed offscreen stock mask once after Linux has initialized the LCD."""
import argparse
import json
from pathlib import Path
import re

from test_gevg_memory_usb import Console, PROBE, verify

DRAW = PROBE.rsplit("/", 1)[0] + "/test_draw"
WORDS = (0x04280084, 0x04281038, 0x04301110, 0x04301210, 0x04301310)


def read_words(console):
    values = []
    for addr in WORDS:
        line = console.run(f"peek {addr:#x} 1").strip()
        m = re.fullmatch(rf"{addr:08x}: ([0-9a-f]{{8}})", line)
        if not m:
            raise RuntimeError(line)
        values.append(int(m[1], 16))
    return values


def draw(log, benchmark=False):
    c = Console()
    try:
        with log.open("x", encoding="utf-8") as out:
            def record(**fields):
                print(json.dumps(fields), file=out, flush=True)

            boot = c.run("cat /proc/sys/kernel/random/boot_id").strip()
            record(boot=boot)
            if not re.fullmatch(r"[0-9a-f-]{36}", boot):
                raise RuntimeError("USB console did not return the boot ID")
            arena = c.run("cat "+PROBE).strip()
            record(dma_probe=arena)
            verify(arena, c.run("cat /proc/iomem"))
            lcd_ready = "lcd-init PASS:" in c.run("cat /run/lcd.log")
            previous = c.run("cat "+DRAW).strip()
            record(lcd_ready=lcd_ready, draw_before=previous)
            if not lcd_ready or previous != "submitted=0 result=-61":
                raise RuntimeError("LCD or the one-shot draw interface is not ready")
            clk, lines, *gic = before = read_words(c)
            record(registers_before={hex(k):hex(v) for k, v in zip(WORDS, before)})
            if not clk & (1 << 28) or lines & 0xb00 != 0xb00 or any(w & 0xe for w in gic):
                raise RuntimeError(f"GEVG resources or interrupts are not idle. See {log}")
            command = "stock-mask-benchmark-after-lcd" if benchmark else "stock-mask-after-lcd"
            reply = c.run("write "+DRAW+" "+command, 30).strip()
            result = c.run("cat "+DRAW).strip()
            record(reply=reply, result=result)
            timing = None
            if benchmark:
                # The CDC console wraps even a long uninterrupted number.
                kernel_log = re.sub(r"\r?\n(?!<\d+>\[|\[)", "", c.run("dmesg 256"))
                timing = re.search(r"mask benchmark count=16 cpu_total_ns=([1-9]\d*) gevg_total_ns=([1-9]\d*)",
                                   kernel_log)
                if timing:
                    record(draws=16, cpu_total_ns=int(timing[1]), gevg_total_ns=int(timing[2]))
            after = read_words(c)
            end_boot = c.run("cat /proc/sys/kernel/random/boot_id").strip()
            record(registers_after={hex(k):hex(v) for k, v in zip(WORDS, after)}, boot=end_boot)
        expected = f"submitted={16 if benchmark else 1} result=0"
        if (reply != "ok" or result != expected or boot != end_boot or (benchmark and not timing)
                or (before[0]^after[0]) & (1<<28) or (before[1]^after[1]) & 0xb00):
            raise RuntimeError(f"GEVG hardware draw unverified. See {log}")
        print("GEVG hardware verified 2592 white pixels, background and both guards")
        if benchmark:
            print(f"Mean elapsed per mask including completion: CPU {int(timing[1])/16000:.1f} us, "
                  f"GEVG {int(timing[2])/16000:.1f} us")
    finally:
        c.port.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", type=Path)
    p.add_argument("--benchmark", action="store_true", help="compare sixteen hardware draws with CPU fills")
    args = p.parse_args()
    draw(args.log, args.benchmark)
