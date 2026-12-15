"""Preserve the camera-proven r48b replay + island3 + TG order (logs 91-94)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUN = ROOT / 'usbtrace/runs/lcd-probe-20261123'

def generate():
    result = ['# r49: camera-proven r48b sequence, reserved framebuffer addresses.']
    # Use the opaque OSD setup verified on the running bank1 camera.
    replacements = {0x20146200: 0x30001, 0x20146880: 255, 0x20146440: 0xdfc00000, 0x20144210: 0xdfe00000,
                    0x20144220: 0xdfe80000, 0x201464c0: 0xdfd80000}
    for filename in ('replay-10-noise-start.txt', 'tg-a-island3.txt', 'tg-b-write.txt'):
        result.append('# ' + filename)
        for line in (RUN / filename).read_text().splitlines():
            f = line.split()
            if not f or f[0] != 'poke':
                continue
            a, v = (int(s, 0) for s in f[1:])
            v = replacements.get(a, v)
            # Linux does not load the stock output gamma and YSAT tables.
            # Bypass both corrections until calibrated tables are available.
            if a == 0x20145510:
                v = 0
            result.append(f'poke 0x{a:08x} 0x{v:08x}')
            # Explicit panel reset/settling delays, no USB latency dependency.
            if a == 0x04282004 and v in (0x00400000, 0x00400040):
                result.append('delay 20')
        result.append('delay 100')
    # Every SPI word is held until completion in lcd_linux.go; give the
    # initial sleep-out and display-on words their specified settling time.
    expanded = []
    pending = None
    for line in result:
        expanded.append(line)
        if line in ('poke 0x2c0a0900 0x00000200', 'poke 0x2c0a0900 0x00000101'):
            pending = 100
        if pending and line == 'poke 0x04282010 0x01000100':
            expanded.append(f'delay {pending}')
            pending = None
    return '\n'.join(expanded) + '\n'

if __name__ == '__main__':
    output = ROOT / 'lcd_sequence.txt'
    output.write_text(generate(), encoding='ascii')
    print(output)
