"""Radio diagnostics for the Z50 Linux console (R77 and R78 kits).

Usage: python bt_probe.py NAME [rxd] [nouart]
  NAME    log name under out/camera-runs
  rxd     also release the UART pins as inputs and sample the module's TX line
  nouart  skip the tty test (R77 console: its "bt open" fails on an ioctl)

Stock C2.60 (BTUP03/04): P9.0 is a pulled-up module line that reads 1 while the
module is off and falls to 0 about 100 ms after the power request. P8.14/P8.15
carry the UART; as inputs without pulls they show whether the module drives TX.
"""
import sys
import time
from pathlib import Path

import bt_console

ROOT = Path(__file__).resolve().parent
PDR8, PDR9, PDR10, PDR11 = '0x04282020', '0x04282024', '0x04282028', '0x0428202c'
DDR8, EPCR8 = '0x04282120', '0x04282220'
PINS = [
    ('PDR  P8 P9 P10', PDR8, '3'), ('PDR  P11', PDR11, '1'),
    ('DDR  P8 P9 P10', DDR8, '3'), ('DDR  P11', '0x0428212c', '1'),
    ('EPCR P8 P9 P10', EPCR8, '3'), ('EPCR P11', '0x0428222c', '1'),
    ('PUDER P8 P9 P10', '0x04282320', '3'), ('PUDER P11', '0x0428232c', '1'),
    ('PUDCR P8 P9 P10', '0x04282420', '3'),
    ('MCU lines P5 P6', '0x04282014', '2'),
    ('CLKSTOP14', '0x04280088', '1'),
    ('UART_2', '0x2c090020', '8'),
]


class Probe:
    def __init__(self, console, lines):
        self.c, self.lines = console, lines

    def cmd(self, command, timeout=20):
        reply = self.c.run(command, timeout)
        self.lines.append(f'z50> {command}\n{reply}')
        return reply

    def read(self, addr):
        return int(self.cmd(f'peek {addr}').split()[-1], 16)

    def write(self, addr, value):
        """Plain write; a data register ignores it, so retry with the pin mask."""
        self.cmd(f'poke {addr} 0x{value:08x}')
        if self.read(addr) & 0xffff != value:
            self.cmd(f'poke {addr} 0x{0xffff0000 | value:08x}')

    def pins(self):
        for name, addr, words in PINS:
            self.lines.append(f'[{name}]')
            self.cmd(f'peek {addr} {words}')

    def lines_sample(self, label):
        p8, p9 = self.read(PDR8), self.read(PDR9)
        text = f'{label}: P9.0={p9 & 1} P8.13/14/15={p8 >> 13 & 7:03b} (PDR8={p8:04x} PDR9={p9:04x})'
        print(text)
        self.lines.append(text)
        return p9 & 1

    def power_on(self):
        # A failed request leaves the marker in place, so start from "off".
        # R77 cannot set P11.3 itself (write without the pin mask); R78 can.
        self.cmd('bt power off', 10)
        time.sleep(0.5)
        self.write(PDR10, self.read(PDR10) | 0x0008)
        self.write(PDR11, self.read(PDR11) | 0x0008)
        self.cmd('bt power on', 10)
        self.cmd('cat /run/bt-power.state')

    def rxd(self):
        ddr, epcr = self.read(DDR8), self.read(EPCR8)
        self.cmd(f'poke {EPCR8} 0x{epcr & ~0xc000:08x}')
        self.write(DDR8, ddr & ~0xc000)
        levels = []
        for _ in range(6):
            levels.append(self.read(PDR8) >> 14 & 3)
            time.sleep(0.1)
        self.write(DDR8, ddr)
        self.cmd(f'poke {EPCR8} 0x{epcr:08x}')
        text = f'UART pins as inputs, P8.15..14 levels: {levels}'
        print(text)
        self.lines.append(text)
        return levels


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    name, flags = sys.argv[1], set(sys.argv[2:])
    c = bt_console.Console()
    lines = [f'boot_id {c.run("cat /proc/sys/kernel/random/boot_id")}', f'uptime {c.run("cat /proc/uptime").split()[0]} s']
    p = Probe(c, lines)
    print('baseline')
    p.lines_sample('module off, before')
    if 'rxd' in flags:
        p.rxd()
    p.power_on()
    started = time.monotonic()
    for delay in (0.1, 0.3, 0.6, 1.0, 2.0):
        while time.monotonic() - started < delay:
            time.sleep(0.02)
        p.lines_sample(f'after power on +{delay:.1f} s')
    if 'rxd' in flags:
        p.rxd()
    p.pins()
    if 'nouart' not in flags:
        p.cmd('bt open 115200', 30)
        p.cmd('bt x 030c 1500', 30)  # HCI Reset
        p.cmd('bt drain 500', 30)
        p.cmd('bt status', 30)
    reply = p.cmd('mcu', 30)
    if 'bt ' in reply and 'power' in reply and len(reply) < 200:
        lines.pop()  # R77 has no mcu report
    text = '\n'.join(lines)
    target = ROOT / 'out/camera-runs' / f'{name}.txt'
    target.write_text(text, encoding='utf-8')
    print('saved', target)


if __name__ == '__main__':
    main()
