"""Controlled static patches. No camera, firmware or emulator required."""
import unittest

import numpy as np

from s193_band import compare, correlation, horizontal_detail, patches, phases, summarize, template


class TestBand(unittest.TestCase):
    @staticmethod
    def scene():
        y = np.full((20,96,48), 105.)
        y += (np.arange(20)%3)[:,None,None]*7
        y += np.arange(48)[None,None,:]
        return y

    def test_static_gradient_and_global_flicker(self):
        y = self.scene()
        y[:,-16:] -= np.arange(16)[None,:,None]
        result = summarize(y)
        self.assertIsNone(result['first_supported_row'])
        self.assertFalse(result['periodic'])
        self.assertEqual(result['peak_rms'], 0)
        self.assertEqual(result['phase_count'], [7,7,6])

    def test_period_and_transfer(self):
        y = self.scene()
        y[2::3,78:,::2] += 19
        y[2::3,78:,1::2] -= 19
        result = summarize(y)
        self.assertTrue(result['periodic'])
        self.assertEqual(result['first_supported_row'], 2542)
        self.assertEqual(result['lag1_to_9_mae'][2::3], [0,0,0])
        self.assertEqual(result['phase_repeat_correlation'], 1.)
        profile = template(y, 'fixture')
        self.assertEqual(np.shape(profile['delta_y']), (3,32,48))
        transfer = compare(profile, np.roll(y,-10,axis=1))
        self.assertEqual(transfer['best'], dict(up=10., mae=0., correlation=1.))
        self.assertGreater(transfer['unshifted']['mae'], 0)

    def test_isolated_and_unrelated_changes(self):
        y = self.scene()
        y[2::3,-1] = 255
        self.assertIsNone(summarize(y)['first_supported_row'])
        y = self.scene()
        y[-1,-20:] = 0
        self.assertFalse(summarize(y)['periodic'])

    def test_native_patches_and_limited_range(self):
        a = np.zeros((144,3840), np.uint8)
        a[:96] = 16
        a[:96,:80] = 235
        a[96:120] = 128
        a[120:] = 16
        y,u,v = patches([a]*18, limited=True)
        self.assertEqual(y.shape, (18,96,48))
        self.assertEqual(v.shape, (18,48,48))
        self.assertTrue(np.all(y[:,:,0] == 255))
        self.assertTrue(np.all(y[:,:,1:] == 0))
        self.assertTrue(np.all(u == 128))
        self.assertTrue(np.all(v == .5))
        with self.assertRaises(ValueError):
            patches([a[:80]]*18)
        with self.assertRaises(ValueError):
            phases(y[:17])

    def test_texture_ignores_smooth_brightness_and_gain(self):
        a = np.random.default_rng(193).normal(100, 15, (8,512))
        x = horizontal_detail(a)
        ramp = np.linspace(-15, 10, 512)
        self.assertEqual(correlation(x,horizontal_detail(a*.8+ramp)), 1.)
        self.assertIsNone(correlation(x,horizontal_detail(np.zeros_like(a))))
