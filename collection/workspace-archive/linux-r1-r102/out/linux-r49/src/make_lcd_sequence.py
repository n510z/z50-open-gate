"""Preserve the camera-proven r48b replay + island3 + TG order (logs 91-94)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUN = ROOT / 'usbtrace/runs/lcd-probe-20261123'

def generate():
    result = ['# r49: camera-proven r48b sequence, reserved framebuffer addresses.']
    replacements = {0x20146440: 0xdfc00000, 0x20144210: 0xdfe00000,
                    0x20144220: 0xdfe80000}
    for filename in ('replay-10-noise-start.txt', 'tg-a-island3.txt', 'tg-b-write.txt'):
        result.append('# ' + filename)
        for line in (RUN / filename).read_text().splitlines():
            f = line.split()
            if not f or f[0] != 'poke':
                continue
            a, v = (int(s, 0) for s in f[1:])
            v = replacements.get(a, v)
            result.append(f'poke 0x{a:08x} 0x{v:08x}')
            # Explicit panel reset/settling delays, no USB latency dependency.
            if a == 0x04282004 and v in (0x00400000, 0x00400040):
                result.append('delay 20')
            if a == 0x2c0a0900 and v in (0x0200, 0x0101):
                # Wait after CS has been released (5-write SPI transaction).
                pass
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
