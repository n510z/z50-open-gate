# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline checks for the SPI3 wire observer."""
import unittest

from s175_summary import Spi3Probes


class ProbeTests(unittest.TestCase):
    def test_split_bursts(self):
        decoder = Spi3Probes()
        decoder.feed('Z50_SPI3_TX words=2 data=0055,1fff')
        self.assertEqual(decoder.report()['buffered_bytes'], 4)
        decoder.feed('Z50_SPI3_TX words=6 data=0100,8c00,0155,1fff,0100,8b00')
        self.assertEqual(decoder.report(), dict(bursts=2, valid_probe_headers=2,
                         first_seq=0, last_seq=1, sequence_gaps=0, stop=None, buffered_bytes=0))

    def test_wrap_and_missing_sequence(self):
        decoder = Spi3Probes()
        decoder.feed('Z50_SPI3_TX words=4 data=ff55,1fff,0100,8d00')
        decoder.feed('Z50_SPI3_TX words=4 data=0055,1fff,0100,8c00')
        decoder.feed('Z50_SPI3_TX words=4 data=0255,1fff,0100,8a00')
        self.assertEqual(decoder.report()['sequence_gaps'], 1)

    def test_stop_on_bad_data(self):
        for data, reason in [('4 data=0055,1fff,0100,8d00', 'checksum'),
                             ('4 data=0055,10ff,0100,9b00', 'other packet'),
                             ('4 data=0055,1fff', 'invalid burst'),
                             ('1 data=55', 'invalid word')]:
            decoder = Spi3Probes()
            decoder.feed('Z50_SPI3_TX words=' + data)
            decoder.feed('Z50_SPI3_TX words=4 data=0055,1fff,0100,8c00')
            self.assertEqual(decoder.report()['valid_probe_headers'], 0)
            self.assertEqual(decoder.report()['stop'], reason)


if __name__ == '__main__':
    unittest.main()
