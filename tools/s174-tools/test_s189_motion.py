# SPDX-License-Identifier: GPL-2.0-or-later
"""Use independent sample tables to catch stale or misordered pictures."""
import struct
import unittest

import numpy as np

from s189_motion import match, wi_order


def box(kind, payload):
    return struct.pack('>I4s', 8 + len(payload), kind) + payload


def movie(offset=3003, first=1, second=2):
    ctts = box(b'ctts', struct.pack('>6I', 0, 2, first, offset, second, 0))
    stts = box(b'stts', struct.pack('>4I', 0, 1, 3, 1001))
    mdhd = box(b'mdhd', struct.pack('>6I', 0, 0, 0, 60000, 3003, 0))
    hdlr = box(b'hdlr', bytes(8)+b'vide')
    edit = box(b'edts', box(b'elst', struct.pack('>5I', 0, 1, 3003, 1001, 65536)))
    media = box(b'mdia', mdhd+hdlr+box(b'minf', box(b'stbl', stts+ctts)))
    return box(b'moov', box(b'trak', edit+media))


class MotionTest(unittest.TestCase):
    def test_recovers_composition_times(self):
        order = wi_order(movie(), 3)
        self.assertEqual(order, [2, 0, 1])
        ref = np.eye(3)
        self.assertEqual(match(ref, ref[order], order)['matches'], 3)
        self.assertEqual(match(ref, ref[[2, 0, 0]], order)['mismatch_indices'], [2])

    def test_rejects_nonintegral_duplicate_and_missing_times(self):
        for data in (movie(3002), movie(2002), movie(second=1), movie(first=4)):
            with self.assertRaises(ValueError):
                wi_order(data, 3)
