import unittest

import numpy as np

from s193_band import WIDTH, HEIGHT, phase_bytes
from s193_correct import calibrate, compensate


class Correction(unittest.TestCase):
    def test_keeps_texture_and_unaffected_rows(self):
        maps = []
        for step in (1,2,2):
            samples = np.full((18,96//step,48),90.)
            samples[:,-8:] += 15
            samples[:,-4:] += np.tile([-9,0,9],6)[:,None,None]
            m = calibrate(samples, step)
            self.assertEqual(m.shape,(3,32//step,WIDTH//step))
            self.assertFalse(m[:,:-4].any())
            np.testing.assert_array_equal(m[:,-1,0],[-9,0,9])
            maps.append(m)
        data = bytearray([80,120])*(WIDTH*HEIGHT*3//4)
        original = data.copy()
        compensate(data,maps,2)
        for end,w in ((WIDTH*HEIGHT,WIDTH),(WIDTH*HEIGHT*5//4,WIDTH//2),(len(data),WIDTH//2)):
            self.assertEqual(data[end-4*w-2:end-4*w],bytes([80,120]))
            self.assertEqual(data[end-2:end],bytes([71,111]))
        compensate(data,maps,3)
        self.assertEqual(original,data)

    def test_phase_map(self):
        a = np.zeros((3,32,48),int)
        a[0,0,0],a[-1,-1,-1]=-128,127
        self.assertEqual(phase_bytes(dict(delta_y=a,full_range=True)),b'\x80'+bytes(4606)+b'\x7f')
        for bad in (a+1,a-1,a[:2],a*0.5):
            with self.assertRaises(ValueError):
                phase_bytes(dict(delta_y=bad,full_range=True))
