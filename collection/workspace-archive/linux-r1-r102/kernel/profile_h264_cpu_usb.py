"""Compare the same verified UHD fixture with and without bounded CPU contention."""
import argparse
import json
import re
from pathlib import Path

from test_h264_power_usb import Console, ROOT, verify_sequence


def profile(out):
    dev = "/sys/bus/platform/devices/24070000.video-codec"
    reference = json.loads((ROOT / "out/h264-stock-trace/stock-run07/HC06TEST.JSON").read_text())
    with out.open("x", encoding="utf-8") as log:
        cam = Console()
        def run(cmd):
            return cam.run(cmd, 60).strip()

        def record(**values):
            log.write(json.dumps(values) + "\n")
            log.flush()

        try:
            boot_cmd = "cat /proc/sys/kernel/random/boot_id"
            boot = run(boot_cmd)
            if not re.fullmatch(r"[0-9a-f-]{36}", boot) or "lcd-init PASS:" not in run("cat /run/lcd.log"):
                raise RuntimeError("camera or LCD handoff unavailable")
            if run("cat /sys/module/z50_stages/parameters/ramfix") != "0":
                raise RuntimeError("unexpected power configuration")
            hz = int(run("user getconf CLK_TCK"))
            record(boot=boot, clk_tck=hz)
            for mode in ("baseline", "two_workers", "baseline_repeat"):
                old_logs = set(run("dmesg 256").splitlines())
                pm = run("peek 0x04287000 7")
                if "00003110 00000000 00000001 0000003c" not in pm:
                    raise RuntimeError("decoder power state is not idle")
                # The same shell issues the sysfs write as a builtin. Read its own
                # task CPU ticks on either side, including staging and teardown.
                snapshot = 'read uptime rest < /proc/uptime; echo "$uptime"; head -1 /proc/stat; cat /proc/$$/stat'
                launch = ("timeout 12 yes >/dev/null & timeout 12 yes >/dev/null & sleep 1; "
                          if mode == "two_workers" else "")
                cmd = (f"sh {launch}{snapshot}; echo sequence-after-lcd > {dev}/test_core; "
                       f"rc=$?; {snapshot}; echo RESULT-$rc; wait")
                reply = run(cmd)
                messages = [v for v in run("dmesg 256").splitlines() if v not in old_logs and "z50-h264" in v]
                record(mode=mode, response=reply, messages=messages)
                if "RESULT-0" not in reply or run(boot_cmd) != boot or run("peek 0x04287000 7") != pm:
                    raise RuntimeError(f"{mode}: incomplete decoder job, see {out}")
                verify_sequence(run(f"cat {dev}/sequence_samples"), reference)
                task = re.findall(r"^\d+ \([^)]+\) (.+)$", reply, re.M)
                cpu = [list(map(int, s.split())) for s in re.findall(r"^cpu\s+([\d ]+)$", reply, re.M)]
                times = re.findall(r"^\d+\.\d+$", reply, re.M)
                waits = re.search(r"picture waits \(us\): ((?:\d+ ){7}\d+)", "\n".join(messages))
                if len(task) != 2 or len(cpu) != 2 or len(times) != 2 or not waits:
                    raise ValueError("incomplete CPU or decoder telemetry")
                ticks = [sum(map(int, s.split()[11:13])) for s in task]
                delta = [b-a for a,b in zip(cpu[0][:8],cpu[1][:8])]
                summary = dict(mode=mode, writer_cpu_ms=(ticks[1]-ticks[0])*1000/hz,
                               wall_s=round(float(times[1])-float(times[0]),2),
                               cpu_busy_percent=round(100*(1-(delta[3]+delta[4])/sum(delta)),1),
                               ready_us=list(map(int, waits[1].split())), verified_frames=8)
                record(**summary)
                print(summary, flush=True)
        finally:
            cam.port.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    profile(parser.parse_args().output)
