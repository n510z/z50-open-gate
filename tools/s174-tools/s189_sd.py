# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare the WI IIP/encoder timeline with QEMU SD card block writes."""
import argparse
import json
from pathlib import Path
import re


def measure(lines):
    def phase():
        return dict(bytes=0, blocks=0, commands=0)

    parts = {name: phase() for name in ('before', 'stream', 'repeat', 'after')}
    current = 'before'
    first_repeat = busy = start = stop = last_frame = None
    frames = repeated = errors = 0
    last_command = None
    command_errors = []
    blocks_trace = False
    for line in lines:
        if line.startswith('Z50_SD_WRITE_BUSY '):
            busy = int(re.search(r'delay_ns=(\d+)', line)[1])
        elif line.startswith('Z50_CAPTURE_OBSERVE W 0x24070c00 '):
            if 'value=0x00008000 ' in line and start is None:
                current = 'stream'
                start = int(re.search(r'ns=(\d+)', line)[1])
        elif line.startswith('Z50_IIP_VIDEO_DMA '):
            frames += 1
            if re.search(r'\brepeat=[1-9]', line):
                repeated += 1
                if first_repeat is None:
                    first_repeat = frames
                    current = 'repeat'
        elif line.startswith('Z50_H264_STOP '):
            stop = int(re.search(r'frames=(\d+)', line)[1])
            current = 'after'
        elif (line.startswith('Z50_CAPTURE_OBSERVE W 0x24070c30 ') and
              'pc=0x102bed1a' in line and current in ('stream', 'repeat')):
            last_frame = int(re.search(r'ns=(\d+)', line)[1])
        elif line.startswith('sdhci_send_command CMD'):
            last_command = line.strip()
            if re.match(r'sdhci_send_command CMD2[45] ', line):
                parts[current]['commands'] += 1
        elif line.startswith('sdcard_write_block '):
            blocks_trace = True
            parts[current]['blocks'] += 1
            parts[current]['bytes'] += int(re.search(r' size (0x[\da-fA-F]+)', line)[1], 16)
        elif line.startswith('sdhci_error '):
            errors += 1
            command_errors.append([last_command, line.strip()])
    return dict(busy_ns=busy, phases=parts if blocks_trace else None,
                first_repeat=first_repeat, repeated=repeated, frames=frames, stop=stop,
                logged_sdhci_errors=errors, command_errors=command_errors, stream_guest_ms=(
                    round((last_frame-start)/1e6, 3) if last_frame and start is not None else None),
                scope='Card block writes including FAT metadata. Not a physical speed measurement.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    args = parser.parse_args()
    with args.log.open(encoding='utf8', errors='replace') as stream:
        print(json.dumps(measure(stream), indent=2))
