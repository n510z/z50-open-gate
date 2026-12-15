# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline, synthetic FAT fixtures. No QEMU boot or camera access."""
from pathlib import Path
import os
import shutil
import struct
import subprocess
import tempfile
import unittest

from s178_ui import chart_source, inspect_card, inspect_frame
import create_sd
import fat_list


def fixture(path, data):
    """One short-name MOV in a newly created disposable test volume."""
    layout = create_sd.create(path, 64)
    base = create_sd.START + create_sd.RESERVED
    fat = layout['fat_sectors']
    root = (base + 2*fat) * 512
    size = 512 * create_sd.CLUSTER
    count = (len(data)+size-1) // size
    with path.open('r+b') as f:
        for first in (base, base+fat):
            f.seek(first*512 + 3*4)
            for i in range(count):
                f.write(struct.pack('<I', 4+i if i+1 < count else 0x0fffffff))
        f.seek(root+32)
        f.write(struct.pack('<11sB14xHI', b'TEST    MOV', 0x20, 3, len(data)))
        f.seek(root+size)
        f.write(data)


class UiCoverageTests(unittest.TestCase):
    def test_card_status_measured_with_and_without_media(self):
        import json
        from s178_ui import card_available, ROOT
        evidence = ROOT / 'emulator/hardware-evidence/camera'
        for name, allowed in [('s180-output', False), ('s181-with-card', True)]:
            rows = json.loads((evidence / (name + '.json')).read_text(encoding='utf8'))['samples']
            self.assertTrue(rows)
            for row in rows:
                self.assertEqual(card_available(row), allowed)
        self.assertFalse(card_available({'card_allowed': 1, 'card_state': 2048}))
        self.assertFalse(card_available({'card_state': 0}))

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.src, self.dst = self.base/'src.img', self.base/'dst.img'

    def compare(self, ffmpeg=None):
        return inspect_card(self.src, fat_list.entries(self.src), self.dst,
                            self.base, og_chart=True, ffmpeg=ffmpeg)

    def test_preview_without_new_movie(self):
        folder, description = chart_source(self.base)
        preview = inspect_frame(folder/'OG1.png', 'Host preview only')
        self.assertEqual(description['chart'], 'OG1')
        self.assertFalse(preview['geometry']['recording_verified'])
        fixture(self.src, b'old')
        fixture(self.dst, b'old')
        report = self.compare()
        self.assertEqual(report['unchanged_movies'], ['/TEST.MOV'])
        self.assertEqual(report['changed'], [])
        self.assertEqual(report['movies'], [])

    def test_same_size_overwrite_without_decoder(self):
        fixture(self.src, b'old')
        fixture(self.dst, b'new')
        report = self.compare()
        self.assertEqual(report['changed'][0]['path'], '/TEST.MOV')
        movie = report['movies'][0]
        self.assertEqual(movie['fat_times'], dict(created=None, modified=None))
        self.assertNotEqual(movie['previous_sha256'], movie['sha256'])
        self.assertIn('decode_error', movie)
        self.assertNotIn('geometry', movie)
        self.assertEqual((self.base/movie['file']).read_bytes(), b'new')

    def test_wi_movie_directory_dates(self):
        entry = bytes.fromhex('4453435f303030314d4f5620005c73648c5d8c5d000073648c5dcf007a926300')
        for offset in (14, 22):
            self.assertEqual(fat_list.directory_time(entry, offset), '2026-12-12T12:35:38')

    def test_fat_creation_fraction_survives_extraction(self):
        fixture(self.src, b'old')
        fixture(self.dst, b'new')
        with self.dst.open('r+b') as card:
            card.seek(create_sd.START * 512 + 36)
            sectors, = struct.unpack('<I', card.read(4))
            root = (create_sd.START + create_sd.RESERVED + 2*sectors) * 512
            card.seek(root + 32 + 13)
            card.write(bytes.fromhex('c673648c5d'))
        times = self.compare()['movies'][0]['fat_times']
        self.assertEqual(times['created'], '2026-12-12T12:35:38')
        self.assertEqual(times['creation_10ms'], 198)

    def test_empty_entry(self):
        create_sd.create(self.src, 64)
        fixture(self.dst, b'')
        movie = self.compare()['movies'][0]
        self.assertIn('extraction_error', movie)
        self.assertNotIn('file', movie)

    def test_synthetic_fat_mov_roundtrip(self):
        tool = os.environ.get('TEST_FFMPEG') or shutil.which('ffmpeg')
        if not tool:
            self.skipTest('Set TEST_FFMPEG to test a real decoder')
        folder, _ = chart_source(self.base)
        clip = self.base/'fixture.mov'
        subprocess.run([tool, '-v', 'error', '-nostdin', '-i', str(folder/'OG1.png'),
                        '-vf', 'crop=1400:788:0:72,scale=720:480', '-frames:v', '1',
                        '-c:v', 'png', str(clip)], timeout=60, check=True)
        create_sd.create(self.src, 64)
        fixture(self.dst, clip.read_bytes())
        movie = self.compare(tool)['movies'][0]
        self.assertEqual((self.base/movie['file']).read_bytes(), clip.read_bytes())
        self.assertIn('geometry', movie, movie)
        self.assertAlmostEqual(movie['geometry']['visible_area_percent'], 100*788/932, delta=.16)
        self.assertFalse(movie['geometry']['uncropped_consistent'])
        self.assertFalse(movie['geometry']['recording_verified'])


if __name__ == '__main__':
    unittest.main()
