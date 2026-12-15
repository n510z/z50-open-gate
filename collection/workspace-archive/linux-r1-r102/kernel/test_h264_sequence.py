"""Check the USB sequence verifier against software-decoded Nikon pictures."""
import json
import unittest

import av

from test_h264_power_usb import ROOT, verify_sequence


def picture_sample(frame):
    y, u, v = frame.planes
    luma, chroma = bytearray(), bytearray()
    for x, row in ((256, 256), (960, 640), (1920, 1080), (3072, 1600)):
        offset = row * y.line_size + x
        luma.extend(memoryview(y)[offset:offset + 16])
        for col in range(x // 2, x // 2 + 8):
            chroma.append(memoryview(u)[row // 2 * u.line_size + col])
            chroma.append(memoryview(v)[row // 2 * v.line_size + col])
    return (luma + chroma).hex()


class SequenceVerifierTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = ROOT / "out/h264-stock-trace/stock-run07"
        cls.reference = json.loads((fixture / "HC06TEST.JSON").read_text())
        cls.rows = ["completed=8"]
        with av.open(str(fixture / "HC06TEST.264"), format="h264") as source:
            for i, frame in enumerate(source.decode(video=0), 1):
                # Synthetic bank reuse and timestamps isolate host validation.
                cls.rows.append(f"{i} {i % 3} {1000*i} {picture_sample(frame)}")

    def test_reused_banks_in_order(self):
        self.assertEqual(verify_sequence("\n".join(self.rows), self.reference),
                         list(range(1000, 9000, 1000)))

    def test_incomplete_or_repeated(self):
        with self.assertRaises(ValueError):
            verify_sequence("\n".join(self.rows[:-1]), self.reference)
        for field in (2, 3):  # Repeat the previous timestamp or pixel data.
            rows = self.rows.copy()
            items = rows[2].split()
            items[field] = rows[1].split()[field]
            rows[2] = " ".join(items)
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_sequence("\n".join(rows), self.reference)


if __name__ == "__main__":
    unittest.main()
