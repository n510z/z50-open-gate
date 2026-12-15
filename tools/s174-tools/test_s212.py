"""No camera access. Uses the archived sample MOVs and WI."""

import os
import unittest
from pathlib import Path

from s210_policy import probe
from s212_mov import CASES, REPORTS, dimensions
from s212_speed import durations, simulate


class TestReplay(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(simulate([25], 40, 1, 2400)["uncompleted"], 0)
        self.assertEqual(simulate([25.25], 40, 1, 100)["uncompleted"], 1)
        self.assertEqual(simulate([25.25], 40, 1.02, 100)["uncompleted"], 0)
        with self.assertRaises(ValueError):
            simulate([0], 40, 1, 1)

    def test_capture(self):
        samples = durations()
        self.assertEqual(simulate(samples, 40, 1, 2400)["uncompleted"], 23)
        self.assertEqual(simulate(samples, 40, 1.02, 2400)["uncompleted"], 0)

    def test_wi(self):
        path = Path(os.environ.get("TEMP", ".")) / "s174/WI-ref.bin"
        if not path.exists():
            path = REPORTS.parents[1] / "mv10/apps/out/usbw/EG1630WI.BIN"
        rows = probe(firmware=path, geometry=(4176, 2784))
        old, new = rows[4]["result"], rows[6]["result"]
        self.assertEqual(old[:2], (3216, 2160))
        self.assertEqual(new[:2], (4176, 2784))
        self.assertEqual(new[2:], old[2:])

    def test_corrected(self):
        result = dimensions(REPORTS / CASES["qemu_4176_corrected"])
        self.assertTrue(result["geometry_equal"])
        self.assertEqual(result["avc_decoded"], [4176, 2784])
        self.assertEqual(result["rate"], "25/1")
        self.assertEqual(result["previews"]["NCVW"], [3840, 2160])

    def test_archive(self):
        for name in ("camera_Guard", "camera_Guard_low", "qemu_4176", "qemu_40"):
            with self.subTest(name=name):
                res = dimensions(REPORTS / CASES[name])
                self.assertEqual(
                    res["geometry_equal"], name in ("camera_Guard_low", "qemu_40")
                )
                self.assertEqual(res["previews"]["NCVW"], [3840, 2160])
                self.assertEqual(res["avc1"], res["tkhd"])


if __name__ == "__main__":
    unittest.main()
