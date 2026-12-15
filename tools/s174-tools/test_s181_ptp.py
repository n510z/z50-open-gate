# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline checks only. No WPD, network or QEMU startup."""
import json
import unittest

from s181_ptp import BLOCKS, FIELDS, ROOT, RspWords, sample, verify


class PtpTests(unittest.TestCase):
    def test_replay_camera_layout(self):
        ref = json.loads((ROOT/'emulator/hardware-evidence/camera/s180-output.json').read_text())
        memory = {}
        expected = ref['samples'][0]
        for name, (addr, size) in FIELDS.items():
            self.assertEqual(int(ref['addresses'][name], 16), addr)
            self.assertLessEqual(addr % 16 + size, 16)
            raw = memory.setdefault(addr & ~15, bytearray(16))
            raw[addr % 16:addr % 16 + size] = expected[name].to_bytes(size, 'little')
        reads = []

        class Replay:
            def memory(self, addr, count):
                reads.append(addr)
                return bytes(memory[addr][:count])

        values = sample(RspWords(Replay()))
        self.assertEqual(values, {n: expected[n] for n in FIELDS})
        self.assertCountEqual(reads, BLOCKS)
        self.assertEqual(len(BLOCKS), len(set(BLOCKS)))

    def test_wi_guest_dispatch_replay(self):
        import struct
        from s181_compare import compare
        path = ROOT / 'emulator/reports/s181-evidence'
        read = lambda filename: json.loads((path / filename).read_text(encoding='utf8'))
        data = read('ptp.json')
        ref = json.loads((ROOT/'emulator/hardware-evidence/camera/s180-output.json').read_text())
        comparison = compare(data, ref)
        self.assertEqual(comparison, read('comparison.json'))
        self.assertTrue(comparison['verified'])
        self.assertEqual(data['last_queues'], [0, 0, 0])
        calls = [x for x in read('session.json')['audit'] if 'function' in x]
        self.assertEqual(len(calls), len(BLOCKS))
        for call, request in zip(calls, data['requests'], strict=True):
            self.assertTrue(call['completed'] and call['context_restored'] and call['scratch']['restored'])
            self.assertEqual(int(call['function'], 16) | 1, int(data['entry'], 16))
            payload = bytes.fromhex(call['scratch']['payload'])
            self.assertEqual(struct.unpack('<IHH6I', payload),
                             (32, 1, 0x94fd, 0x51, 0xfee2, int(request['address'], 16), 0, 0, 0))
            hit, = call['observations']
            self.assertEqual(hit['pc'], '0x1041998a')
            self.assertEqual(int(hit['registers']['r0'], 16), int(call['arguments'][1], 16))
            self.assertEqual(hit['params'], request['responses'][0]['params'])
            self.assertEqual(hit['rsp'], request['responses'][0]['rsp'])
        data['requests'][0]['responses'][0]['params'][1] = '0xffffffff'
        self.assertFalse(compare(data, ref)['verified'])

    def test_requires_complete_matching_payload(self):
        raw = bytes(range(16))
        data = ['0x2001', '0x03020100', '0x07060504', '0x0b0a0908', '0x0f0e0d0c']
        self.assertTrue(verify(data, raw))
        self.assertFalse(verify(['0x2019'] + data[1:], raw))
        self.assertFalse(verify(data, raw[::-1]))
        self.assertFalse(verify(data[:-1], raw))
        self.assertFalse(verify(None, raw))


if __name__ == '__main__':
    unittest.main()
