# SPDX-License-Identifier: GPL-3.0-or-later
import binascii
from hashlib import sha256
from pathlib import Path
import struct
import tempfile
import unittest

import s190_uhd as lab


class Ram:
    def __init__(self):
        self.ranges = {}
        self.write_order = []
        self.seed(lab.ISP, struct.pack('<8I', *lab.ROW5))

    def seed(self, addr, data):
        self.ranges.update(enumerate(data, addr))

    def memory(self, addr, n):
        return bytes(self.ranges.get(k, 0) for k in range(addr, addr+n))

    def command(self, text):
        location, raw = text[1:].split(':')
        addr, n = [int(v, 16) for v in location.split(',')]
        data = bytes.fromhex(raw)
        if len(data) != n or n > 128:
            raise ValueError(text)
        self.seed(addr, data)
        self.write_order.append((addr, data))
        return 'OK'


class TestUhd(unittest.TestCase):
    def test_offset_tall_crop_can_miss_bottom_of_photo(self):
        from s191_edges import axis_edges
        edge = axis_edges(dict(source_edges_px=[1.25, 929.5], edge_tolerance_px=.9),
                          932, 3728, 3712)
        self.assertEqual(edge['scene_missing'], [5, 10])
        self.assertEqual(edge['centred_photo_missing'], [0, 2])
        self.assertLess(edge['centred_photo_percent'], 100)
        self.assertEqual(edge['tolerance'], 3.6)

    def test_decoded_chart_requires_both_axes(self):
        from s185_record import chart_matches
        chart = {'y': {'visible_percent': 99.1463}}
        self.assertFalse(chart_matches(chart, 3696))
        for x in (100, float('nan'), None):
            chart['x'] = {'visible_percent': x}
            self.assertFalse(chart_matches(chart, 3696))
        chart['x'] = {'visible_percent': 99.4023}
        self.assertTrue(chart_matches(chart, 3696))
        self.assertFalse(chart_matches(chart, 3131))
        self.assertFalse(chart_matches(chart, 3696, 3980))
        chart['x']['visible_percent'] = 99.5
        self.assertTrue(chart_matches(chart, 3696, 3980))

    def test_equal_height_wrong_origin(self):
        from s185_record import chart_matches
        chart = dict(source_size=[1400, 932],
                     x=dict(visible_percent=99.40, source_edges_px=[4.2, 1395.8]),
                     y=dict(visible_percent=99.60, source_edges_px=[2, 930.25]))
        self.assertTrue(chart_matches(chart, 3713, top=8))
        self.assertFalse(chart_matches(chart, 3713, top=16))
        chart['x']['source_edges_px'] = [6, 1397.6]
        self.assertFalse(chart_matches(chart, 3713, top=8))
        del chart['x']['source_edges_px']
        self.assertFalse(chart_matches(chart, 3713, top=8))

    def test_noise_band_rejects_isolated_edges(self):
        import numpy as np
        from s190_noise import bright_edge
        rate = np.zeros(640)
        rate[215:257] = 1800
        self.assertIsNone(bright_edge(rate, 2560)['first_row'])
        rate[-12:] = 1500
        self.assertEqual(bright_edge(rate, 2560)['first_row'], 2548)

    def test_full_pyramid_slot(self):
        from s190_field import budget
        self.assertEqual(budget(2640)['free'], 5824)
        self.assertEqual(budget(2644)['free'], -192)
        self.assertEqual(budget(2652)['free'], -10720)
        self.assertEqual(budget(2664)['free'], -25760)

    def test_uhd_order_checks_both_planes(self):
        from s185_movie import input_path
        events = []
        log = ''
        for i in range(3):
            base = 0x8af00000 + i*0xeb4400
            uv = base + 0x9cd800
            desc = struct.pack('<14xH4xII', 128, base, uv)
            events.append(dict(mode=16, encoder_input=desc.hex()))
            log += (f'Z50_IIP_VIDEO_DMA n={i+1} seq={i} input=0 win=1 '
                    f'y={base+128:08x} uv={uv+128:08x} size=3840x2560 pitch=3984 '
                    f'top=16 rows=3696 sensor=3780 submitted=1 order={i+1} age=7 repeat=0 more=0\n')
        self.assertTrue(input_path(log, events)['wi_order'])
        noisy = log + ''.join(f'Z50_IIP_NOISE order={i} first=2188 rows=372 synthetic=1\n'
                              for i in (1, 2, 3))
        measured = input_path(noisy, events)
        self.assertEqual(measured['noise_bands'], [(2188, 372)])
        self.assertEqual(measured['synthetic_noise_frames'], 3)
        self.assertTrue(measured['noise_order'])
        self.assertFalse(input_path(noisy.replace('NOISE order=2', 'NOISE order=3'), events)['noise_order'])
        self.assertEqual(input_path(log + 'Z50_IIP_NOISE_ERROR unsupported\n', events)['errors'], 1)
        self.assertFalse(input_path(log.replace('order=2', 'order=4'), events)['wi_order'])
        self.assertFalse(input_path(log.replace('uv=8b8cd880', 'uv=8b8cd800'), events)['wi_order'])
        self.assertFalse(input_path(log, [])['wi_order'])
        self.assertFalse(input_path(log, events[::-1])['wi_order'])
        scan = 'Z50_IIP_VIDEO_ROW seq=0 ch=0 row=1 mask=11f slots=0/8af00000/0\n'
        loaded = log.replace('submitted=1', 'submitted=0', 1)
        self.assertTrue(input_path(scan + loaded, events)['wi_order'])
        self.assertFalse(input_path(loaded, events)['wi_order'])
        self.assertFalse(input_path(scan.replace('row=1', 'row=2') + loaded, events)['wi_order'])
        self.assertFalse(input_path(scan + loaded.replace('submitted=1 order=3',
                                                         'submitted=0 order=3'), events)['wi_order'])

    def test_disposable_profiles_and_request(self):
        root = Path(__file__).resolve().parents[2]
        wi = root/'mv10/apps/out/usbw/EG1630WI.BIN'
        if not wi.exists() or not (root/'emulator/firmware/extracted/z50-eg-stock.bin').exists():
            self.skipTest('Local firmware required')
        with tempfile.TemporaryDirectory() as work:
            for kind in ('control', 'c2', 'c2-y4', 'c2-i8', 'c2-stock-pyr', 'c2-wide'):
                ram = Ram()
                f = lab.Fixture(root, wi, Path(work), kind)
                blob = f.path.read_bytes()
                self.assertEqual(binascii.crc_hqx(blob[:-2], 0), int.from_bytes(blob[-2:], 'big'))
                self.assertEqual(struct.unpack_from('<4I', blob, 0x1304248), (2, 5, 0, 0))
                f.observe(ram, dict(mode=0, t=1))
                self.assertFalse(ram.write_order)
                f.observe(ram, dict(mode=2, t=2))
                if kind == 'control':
                    self.assertFalse(ram.write_order)
                    continue
                self.assertEqual(struct.unpack_from('<I', blob, 0x10127690-lab.BASE)[0], 0xeb4400)
                self.assertEqual(ram.write_order[-2:], [(lab.PRM, b'PRM1'), (lab.REQUEST, b'OGT1')])
                self.assertEqual(ram.memory(lab.REQUEST+4, 4), bytes(4))
                self.assertEqual(ram.memory(lab.PRM, 4096), f.page)
                row = {'c2-y4': lab.Y4, 'c2-i8': lab.I8, 'c2-wide': lab.WIDE}.get(kind, lab.TALL)
                if kind == 'c2-i8':
                    for addr in range(0x113694a8, 0x113694bc, 4):
                        self.assertEqual(struct.unpack_from('<2H', blob, addr-lab.BASE), (10, 8))
                    self.assertEqual(row[3], 8)
                if kind == 'c2-wide':
                    self.assertEqual(f.info['pyramid_shortfall_rows'], 12)
                    for address, expected in [(0x11369494, (3984, 2656)), (0x113694a8, (8, 8)),
                                              (0x113694bc, (3980, 2652)), (0x113694ec, (3984, 2576))]:
                        self.assertEqual(struct.unpack_from('<2H', blob, address-lab.BASE), expected)
                self.assertEqual(ram.memory(lab.ISP, 32), struct.pack('<8I', *row))
                self.assertEqual(struct.unpack_from('<2H', blob, 0x113690e8-lab.BASE),
                                 (1000, 660 if kind in ('c2', 'c2-wide') else 567))
                self.assertEqual(struct.unpack_from('<2I', f.page, 0xbe0), (3840, 2560))
                writes = len(ram.write_order)
                f.observe(ram, dict(mode=2, t=3))
                self.assertEqual(len(ram.write_order), writes)
        self.assertFalse(f.path.exists())
        self.assertEqual(sha256(wi.read_bytes()).hexdigest(), lab.WI)

    def test_bad_source(self):
        with tempfile.TemporaryDirectory() as work:
            src = Path(work)/'fake'
            src.write_bytes(bytes(16))
            with self.assertRaisesRegex(ValueError, 'Unexpected C2.60'):
                lab.Fixture(None, src, Path(work), 'control')
