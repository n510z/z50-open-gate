"""QEMU test fixture. Send Bluetooth-bus HID descriptors to the real kernel."""
import os
from pathlib import Path
import struct
import time

def create(name, descriptor):
    rd = bytes.fromhex(descriptor)
    fd = os.open("/dev/uhid", os.O_RDWR | os.O_NONBLOCK)
    os.write(fd, struct.pack("<I128s64s64sHHIIII", 11, name.encode(), b"", b"", len(rd),
                             5, 0x1209, 1, 1, 0) + rd)
    return fd

def emit(fd, report):
    data = bytes.fromhex(report)
    os.write(fd, struct.pack("<IH", 12, len(data)) + data)
    time.sleep(.18)

keyboard = create("Fixture keyboard", "05 01 09 06 a1 01 05 07 19 e0 29 e7 15 00 25 01 75 01 95 08 81 02 19 00 29 65 15 00 25 65 75 08 95 06 81 00 c0")
mouse = create("Fixture mouse", "05 01 09 02 a1 01 09 01 a1 00 05 09 19 01 29 03 15 00 25 01 95 03 75 01 81 02 95 01 75 05 81 03 05 01 09 30 09 31 09 38 15 81 25 7f 75 08 95 03 81 06 c0 c0")
pad = create("Fixture gamepad", "05 01 09 05 a1 01 05 09 19 01 29 08 15 00 25 01 75 01 95 08 81 02 05 01 09 30 09 31 15 81 25 7f 75 08 95 02 81 02 c0")
time.sleep(5)
emit(keyboard, "02 04 00 00 00 00 00")  # Shift+A
emit(keyboard, "00 00 00 00 00 00 00")
emit(mouse, "02 10 04 00")  # relative motion, right button and release
emit(mouse, "00 00 00 00")
emit(mouse, "00 00 00 01")
emit(pad, "00 7f 00")
time.sleep(.4)
emit(pad, "00 00 00")
emit(pad, "01 00 00")
emit(pad, "00 00 00")
for fd in (keyboard, mouse, pad):
    os.close(fd)
