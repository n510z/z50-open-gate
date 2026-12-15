"""Replay WI communication boundaries from a read-only capture. No camera access."""

import json
import struct
import unittest
from unittest.mock import patch
import s201_capacity as p


class Replay:
    P, P_MAGIC = 0xD038C000, 0x314D5250

    def __init__(self, fail=0):
        folder = p.REPORTS / "s201-evidence/preflight"
        self.initial = json.loads((folder / "before.json").read_bytes())
        self.reg = {p.SIZE: 0, p.APP: 0, 0xD1A6: 1, 0xD1A2: 0, 0x5001: 100}
        self.fail = fail
        self.writes = 0
        self.mem = {}
        for a, data in json.loads((folder / "undo.json").read_bytes()).items():
            self.mem[int(a, 16)] = bytes.fromhex(data)
        self.original = self.mem.copy()
        self.fixed = {
            0x11387FF0: 0x11E18609,
            0xC18DB680: 0,
            self.P: self.initial["prm"],
            0x100AE42C: self.initial["ring"],
            0x2006123C: self.initial["tg"],
            0xD0395EC0: self.initial["gate"][0],
            0xD0395EC4: self.initial["gate"][1],
        }
        self.data = {int(k): row for k, row in self.initial["pools"].items()}
        self.child = self.initial["child"].copy()

    def alias(self, a):
        return a + 0xBC400000 if 0x10000000 <= a < 0x10700000 else a

    def read(self, a, n):
        a = self.alias(a)
        return self.mem[a][:n]

    def write(self, a, data):
        assert a in self.original and len(data) == len(self.original[a])
        self.mem[a] = data
        self.writes += 1
        if self.writes == self.fail:
            raise IOError("lost write reply")

    def words(self, a, n):
        # Replay the S206 read-only owner query with a synthetic descriptor
        # pointer and the active layout, never a pointer from a real session.
        child_ptr = 0xC3000100
        imp = p.RUNTIME + 104 * 27
        _, base, total, slot, _, blocks, *_ = self.data[27]
        if a == 0xC1F20934 + 56 * 27 and n == 14:
            return [imp, child_ptr, *([0] * 9), 1, base + total, 0]
        if a == child_ptr and n == 6:
            return [0x11B0000, base, total, slot, blocks, 0]
        if a == 0xC261EF4C:
            return [0x11B0000]
        if a == imp + 100:
            return [1]
        if a == p.BASES:
            return [
                ({22: 0x8708C000, 26: 0x88A14400, 34: p.OLD[4]}).get(i, self.prop(p.SIZE))
                for i in range(n)
            ]
        if a == 0xC18FA850:
            return self.initial["row"]
        if a == 0xD0395EC0 and n == 2:
            return self.initial["gate"]
        if a in self.fixed:
            return [self.fixed[a]]
        if a in [p.RUNTIME + 104 * k for k in p.RECS]:
            return self.data[(a - p.RUNTIME) // 104]
        if self.alias(a) in self.mem:
            return list(struct.unpack(f"<{n}I", self.read(a, 4 * n)))
        return list(p.stock(a, n))

    def word(self, a):
        return self.words(a, 1)[0]

    def prop(self, k):
        return self.reg[k]

    def set_prop(self, k, value):
        assert k in (p.APP, p.SIZE)
        self.reg[k] = value
        if k == p.SIZE:
            self.child = self.initial["child"].copy()
            self.child["layout"] = 2 if value == 7 else 3
            self.data = {int(pid): row.copy() for pid, row in self.initial["pools"].items()}
            if value == 1:
                assert all(self.word(a) == p.TABLE for a in p.SITES)
                blob = self.mem[p.TABLE]
                for pid, row in self.data.items():
                    offset = struct.unpack_from("<I", blob, 4 * pid)[0] - p.TABLE
                    _, total, slot, _, base, _ = struct.unpack_from("<6I", blob, offset)
                    row[1:4] = [base, total, slot]
                    row[5] = total // slot
                base = self.words(self.word(p.BASE_LITERAL), 35)[34]
                slot = self.word(p.LITERAL)
                self.child.update(slot=slot, region=[self.child["tag"], base, 4 * slot, slot, 4, 0])

    def preview_state(self, c):
        return self.initial["preview"][-1]

    def wait_preview(self, c):
        return self.initial["preview"]

    def identity(self):
        return dict(version=148, movie_gate=1)


class CapacityTest(unittest.TestCase):
    def exercise(self, fail=0, change=True, corrupt=False):
        c = Replay(fail)
        reports = {}

        def save(name, data):
            if corrupt and name == "expanded":
                data["pools"][27][3] -= 1
            reports[name] = data

        with patch.object(p, "snapshot", lambda words: c.child), patch.object(p.time, "sleep"):
            if fail or corrupt:
                with self.assertRaises(IOError if fail else ValueError):
                    p.run(c, c, save, change)
            else:
                p.run(c, c, save, change)
        self.assertEqual(c.mem, c.original)
        self.assertEqual((c.prop(p.SIZE), c.prop(p.APP)), (0, 0))
        self.assertEqual("recheck" in reports, change)
        if not change:
            self.assertEqual(c.writes, 0)
        return reports

    def test_read_only(self):
        self.exercise(change=False)

    def test_switch(self):
        report = self.exercise()
        self.assertEqual(report["expanded"]["child"]["slot"], 3892224)

    def test_bad_region(self):
        self.exercise(corrupt=True)

    def test_partial_staging(self):
        for i in range(1, 9):
            with self.subTest(i=i):
                self.exercise(fail=i)
