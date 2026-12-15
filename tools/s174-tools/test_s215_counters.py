"""Tests for isolated WI descriptor starvation. No camera or card access."""

import unittest

from s215_counters import D, contrast, load_wi, qemu, samples, simulate, target


class CountersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = load_wi()

    def test_one_missing(self):
        y = contrast(self.image, True)
        n = contrast(self.image, False)
        self.assertEqual(
            (y["submitted"], y["fresh"], y["cached"], y["input_depth"]), (9, 8, 1, 0)
        )
        self.assertEqual(
            (n["submitted"], n["fresh"], n["cached"], n["input_depth"]), (6, 6, 0, 2)
        )
        self.assertEqual(sorted(x[1] for x in y["last_triplet"]), [7, 8, 8])

    def test_physical_replay(self):
        data = samples()
        self.assertEqual(len(data), 26)
        self.assertEqual(sum(e["rings"][0] != e["avc"][0] % 30 for e in data), 1)
        state = simulate(self.image, data)
        self.assertEqual(state["checkpoints"][-1], [100, 477, 100, 383, 9])
        self.assertEqual(state["partial_matching_samples"], 25)

    def test_bad_sample(self):
        sample = samples()[-1]
        sample["rings"][2] += 1
        with self.assertRaises(ValueError):
            target(sample)

    def test_emulated_bank_lead(self):
        for folder, count in [("og25", 55), ("og30", 58)]:
            x = qemu(D / folder)
            self.assertEqual(sum(x["queued_minus_processed"].values()), count)
