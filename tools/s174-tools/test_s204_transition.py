"""S204 archived WI layout verification without a camera."""

import unittest

import s204_transition as tr


class Transition(unittest.TestCase):
    def test_join(self):
        r = tr.simulate()
        self.assertEqual(r["checked_inputs"], 171)
        self.assertEqual(r["ring_spare"], 7550976)
        self.assertEqual(r["ref1_in_old_imp"], 1024)
        self.assertEqual(r["reference_overlap_if_stock_pitch420"], 5598720)
        self.assertFalse(r["physical_rec_verified"])

    def test_restore_before_avc_drain(self):
        for name in ("before", "after"):
            snapshot = tr.load(tr.S203 / "capacity1", name)
            with self.assertRaisesRegex(ValueError, "live IMP"):
                tr.check_ownership(snapshot, [tr.REF0, tr.REF1], 18040320)

    def test_unmodified_step(self):
        live = tr.load(tr.S203 / "capacity1", "expanded")
        with self.assertRaisesRegex(ValueError, "references overlap"):
            tr.check_ownership(live, [tr.REF0, tr.REF0 + 0xBDD800], 18040320)
