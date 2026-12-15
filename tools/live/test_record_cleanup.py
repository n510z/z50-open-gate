"""Fault injection: a failed read during recording must disarm before stop."""
import unittest
from unittest.mock import patch
import livecore as lc


class Camera:
    def __init__(self):
        self.cam = self
        self.events = []

    def identity(self): return {'version': 148}
    def prop(self, prop): return 2
    def set_prop(self, *args): pass
    def snap(self, groups): return {}
    def send(self, op):
        self.events.append(op)
        return (0x2001, [])


class CleanupTest(unittest.TestCase):
    def test_read_exception(self):
        camera = Camera()
        def revert(c):
            c.events.append('disarm')
            return 'reverted'
        def fail(c):
            raise IOError('injected snapshot failure')
        with patch.object(lc, 'apply', return_value={}), patch.object(lc, 'revert', side_effect=revert), \
             patch.object(lc, 'hits', return_value={}), patch.object(lc, 'load_state', return_value={}), \
             patch.object(lc.time, 'sleep'):
            with self.assertRaisesRegex(IOError, 'injected'):
                lc.record(camera, {'name': 'test', 'ops': []}, at=(), during=fail)
        self.assertEqual(camera.events, [0x920A, 'disarm', 0x920B])


if __name__ == '__main__':
    unittest.main()
