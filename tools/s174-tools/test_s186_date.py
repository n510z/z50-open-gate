# SPDX-License-Identifier: GPL-2.0-or-later
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest

import s186_date as dates


def box(name, payload):
    return struct.pack('>I4s', len(payload)+8, name) + payload


def movie(udta=b'', version=0):
    def header(tag, size):
        return box(tag, bytes([version]) + bytes(size - 1 + 12*version))

    def track(kind):
        hdlr = box(b'hdlr', bytes(8) + kind)
        return box(b'trak', header(b'tkhd', 84) + box(b'mdia', header(b'mdhd', 24) + hdlr))

    moov = header(b'mvhd', 100) + track(b'vide') + track(b'soun') + box(b'udta', udta)
    return box(b'moov', moov) + box(b'mdat', b'mvhd NCTG tmcd 2026')


class DateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run_dir = Path(tmp.name)
        self.source = self.run_dir / 'fat-001.mov'
        self.dest = self.run_dir / 'dated.mov'
        self.stamp = [2026, 12, 12, 0, 10, 11, 0, 282]
        self.events = [dict(name='0x10255c44', descriptor_timestamp=self.stamp),
                       dict(name='0x10368c36', fat_timestamp=self.stamp),
                       dict(name='0x10255c82', regs=dict(r0='0x00000001'))]
        self.times = dict(created='2026-12-12T00:10:10')
        self.fixture(movie())

    def fixture(self, data):
        self.source.write_bytes(data)
        item = dict(file=self.source.name, path='/DCIM/100NZ_50/DSC_0001.MOV', size=len(data),
                    sha256=hashlib.sha256(data).hexdigest(), fat_times=self.times)
        trace = dict(events=self.events, fat=dict(movies=[item]))
        (self.run_dir / 'trace.json').write_text(json.dumps(trace), encoding='utf8')

    def test_dates_roll_over_midnight_and_preserve_all_other_bytes(self):
        for version in (0, 1):
            with self.subTest(version=version):
                raw = movie(version=version)
                self.fixture(raw)
                dest = self.dest.with_name(f'v{version}.mov')
                src = dates.analyze(self.run_dir, dest, '+03:00')
                expected = '2026-12-11T21:10:11+00:00'
                self.assertEqual(src['export']['utc'], expected)
                self.assertIsNone(src['NCTG'])
                self.assertEqual(src['handlers'], ['vide', 'soun'])
                self.assertEqual(self.source.read_bytes(), raw)
                copy = bytearray(dest.read_bytes())
                for h in dates.analyze(dest)['headers']:
                    self.assertEqual(h['created_utc'], expected)
                    self.assertEqual(h['modified_utc'], expected)
                    pos, n = h['offset'], h['width']*2
                    copy[pos:pos+n] = bytes(n)
                self.assertEqual(copy, raw)

    def test_missing_offset_or_trace_and_existing_target(self):
        for path, offset in [(self.source, '-05:00'), (self.run_dir, None), (self.run_dir, '+15:00')]:
            with self.assertRaises(ValueError):
                dates.analyze(path, self.dest, offset)
        self.assertFalse(self.dest.exists())
        self.dest.write_bytes(b'existing')
        with self.assertRaises(FileExistsError):
            dates.analyze(self.run_dir, self.dest, '+00:00')
        self.assertEqual(self.dest.read_bytes(), b'existing')

    def test_mismatch_or_ambiguous_evidence(self):
        self.source.write_bytes(movie()[:-1] + b'X')
        with self.assertRaisesRegex(ValueError, 'does not match'):
            dates.analyze(self.run_dir, self.dest, '+01:00')
        for events in [self.events[:2], self.events + [self.events[0]],
                       self.events[:2] + [dict(name='0x10255c82', regs=dict(r0='0x0'))]]:
            original, self.events = self.events, events
            self.fixture(movie())
            with self.assertRaisesRegex(ValueError, 'no unique timestamp'):
                dates.analyze(self.run_dir, self.dest, '+00:00')
            self.events = original
        self.times['created'] = '2026-12-12T00:10:12'
        self.fixture(movie())
        self.assertIsNone(dates.analyze(self.run_dir)['verified_local'])
        self.assertFalse(self.dest.exists())

    def test_nikon_metadata_and_existing_dates_are_preserved(self):
        tag = struct.pack('>IHH', 0x19, 2, 7) + b'+03:00\0'
        data = movie(box(b'NCDT', box(b'NCTG', tag)))
        self.assertEqual(dates.inspect(data)['NCTG'], {'0x19': '+03:00'})
        dated = bytearray(movie())
        dated[dates.inspect(dated)['headers'][0]['offset']] = 1
        for src in (data, dated):
            self.fixture(src)
            with self.assertRaisesRegex(ValueError, 'all dates unset'):
                dates.analyze(self.run_dir, self.dest, '+03:00')
        self.assertFalse(self.dest.exists())

    def test_native_dates_must_agree_across_all_tracks_and_nikon_tags(self):
        tags = dict.fromkeys(('0x11', '0x12', '0x1002'), '2026:12:12 00:10:11')
        tags['0x19'] = '+03:00'
        utc = '2026-12-11T21:10:11+00:00'
        headers = [dict(atom=tag, created_utc=utc, modified_utc=utc)
                   for tag in ('mvhd', 'tkhd', 'mdhd', 'tkhd', 'mdhd')]
        out = dict(NCTG=tags, wi_stamps=[self.stamp], descriptors=[self.stamp],
                   dcf_results=[1], headers=headers)
        self.assertTrue(dates.native_dates_match(out))
        self.assertFalse(dates.native_dates_match(dict(out, headers=headers[:-1])))
        self.assertFalse(dates.native_dates_match(dict(out, NCTG={**tags, '0x19': '+00:00'})))
        headers[-1]['created_utc'] = None
        self.assertFalse(dates.native_dates_match(out))

    def test_invalid_boxes(self):
        for raw in (movie()[:-1], box(b'moov', box(b'mvhd', bytes(16))),
                    movie(box(b'NCDT', box(b'NCTG', bytes(8)))),
                    struct.pack('>I4s', 1, b'mdat')):
            with self.assertRaises(ValueError):
                dates.inspect(raw)


if __name__ == '__main__':
    unittest.main()
