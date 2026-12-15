import unittest

import numpy as np

from s191_fov import compare, overlap_percent


class FramingTest(unittest.TestCase):
    def test_signed_edges_do_not_cancel(self):
        self.assertAlmostEqual(overlap_percent([.0585, .0171], [.4614, -.375]), 99.4633)
        self.assertEqual(overlap_percent([-1, -1], [-2, -2]), 100)
        self.assertEqual(overlap_percent([0, 0], [1, -1]), 99)

    def test_offset_and_scale(self):
        ref = np.random.default_rng(191).normal(128, 30, (1024, 1536))
        y, x = np.indices(ref.shape)
        video = ref[np.rint(y*.992+5).astype(int), np.rint(x*.994+3).astype(int)]
        result = compare(ref, video)
        self.assertAlmostEqual(result['x']['relative_span_percent'], 99.4, delta=.06)
        self.assertAlmostEqual(result['y']['relative_span_percent'], 99.2, delta=.06)
        self.assertLess(result['x']['edge_loss_percent'][0], result['x']['edge_loss_percent'][1])
        self.assertFalse(result['physical_sensor_verified'])

    def test_featureless_edge(self):
        a = np.random.default_rng(9).normal(128, 30, (1024, 1536))
        a[700:] = 0
        with self.assertRaisesRegex(ValueError, 'bottom'):
            compare(a, a)
        result = compare(a, a, allow_partial=True)
        self.assertEqual(result['extrapolated_edges'], ['bottom'])
        self.assertIsNone(result['rectangular_overlap_percent'])
        self.assertEqual(result['y']['relative_span_percent'], 100)

    def test_empty(self):
        a = np.zeros((768, 1024))
        with self.assertRaises(ValueError):
            compare(a, a, allow_partial=True)
