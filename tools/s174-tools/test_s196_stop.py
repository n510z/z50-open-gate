"""Verify the disposable QEMU split-STOP handoff independent of the recorder."""
import struct
import unittest

from s190_uhd import Fixture, ISP, PRM, I8, ROW5


class Remote:
    def __init__(self):
        self.mem = {0x101247ac: struct.pack('<I', 6000*2688)}
        self.writes = []

    def memory(self, addr, size):
        return self.mem[addr][:size]

    def command(self, command):
        left, payload = command[1:].split(':')
        addr, size = (int(n, 16) for n in left.split(','))
        self.writes.append(addr)
        self.mem[addr] = bytes.fromhex(payload)
        return 'OK' if size == len(self.mem[addr]) else 'E02'


class StopTest(unittest.TestCase):
    def setUp(self):
        self.remote = Remote()
        self.fixture = Fixture.__new__(Fixture)
        self.fixture.info = dict(profile='c2-live-p666', split_stop=True)
        self.event = dict(mode=16, prep=3, row5=I8, prm_magic=0x314d5250, t=4, prm_hits=[48,1,40,29])

    def test_only_preview_inputs(self):
        self.fixture.disarm(self.remote, self.event)
        self.assertEqual(self.remote.writes, [ISP, 0x101247ac, PRM])
        self.assertEqual(self.remote.mem[PRM], bytes(4))
        self.assertEqual(self.remote.mem[ISP], struct.pack('<8I', *ROW5))
        self.assertEqual(self.remote.mem[0x101247ac], struct.pack('<I', 6000*2268))
        with self.assertRaises(ValueError):
            self.fixture.disarm(self.remote, self.event)
        self.assertEqual(len(self.remote.writes), 3)

    def test_reject_partial_or_wrong_state(self):
        for change in [dict(mode=25),dict(prep=6),dict(prm_magic=0),dict(row5=ROW5)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.fixture.disarm(self.remote, self.event | change)
        self.remote.mem[0x101247ac] = bytes(4)
        with self.assertRaises(ValueError):
            self.fixture.disarm(self.remote, self.event)
        self.assertFalse(self.remote.writes)
