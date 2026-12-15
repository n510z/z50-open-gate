"""Z50 Linux USB console client (g_serial CDC ACM, /dev/ttyGS0 on the camera).
  python z50_console.py                 list serial ports, show which one is the camera
  python z50_console.py "cmd" ["cmd"..]  run console commands, print the answers
  python z50_console.py -i              interactive"""
import sys, time
import serial
from serial.tools import list_ports


def find():
    ports = list(list_ports.comports())
    for p in ports:
        if (p.vid, p.pid) == (0x0525, 0xa4a7):
            return p.device, ports
    return None, ports


def talk(s, cmd, wait=2.0):
    s.reset_input_buffer()
    s.write((cmd + '\n').encode())
    out, end = b'', time.time() + wait
    while time.time() < end:
        b = s.read(4096)
        if b:
            out += b
            end = time.time() + 0.6
            if out.rstrip().endswith(b'z50>'):
                break
    return out.decode(errors='replace')


def main():
    dev, ports = find()
    if not dev:
        for p in ports:
            print(p.device, hex(p.vid or 0), hex(p.pid or 0), p.description)
        print('camera console not found')
        return 1
    s = serial.Serial(dev, 115200, timeout=0.2)
    s.write(b'\n')
    time.sleep(0.5)
    print(s.read(4096).decode(errors='replace'))
    if sys.argv[1:] == ['-i']:
        while True:
            try:
                line = input()
            except EOFError:
                return 0
            print(talk(s, line, 5), end='')
    for c in sys.argv[1:]:
        print(talk(s, c, 8 if c.startswith(('dmesg', 'peek')) else 3))
    return 0


if __name__ == '__main__':
    sys.exit(main())
