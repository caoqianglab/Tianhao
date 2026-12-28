"""Check exact pair retention against independent exhaustive assignments."""
from collections import defaultdict
from copy import deepcopy
from itertools import permutations
from math import fsum
from random import Random
import unittest

from tianhao.continuity import solve
from tianhao.optics import InputError


def panel(n):
    return [dict(lower=f"L{i}", upper=f"U{i}", lo=i / n, hi=i / n) for i in range(n)]


def exhaustive(before, after):
    n = len(after)
    groups = defaultdict(list)
    for order in permutations(range(n)):
        pairs = [[r["lower"], after[j]["upper"]] for r, j in zip(after, order)]
        cost = fsum(abs(r["lo"] - after[j]["hi"]) for r, j in zip(after, order)) / n
        groups[sum(pair in before for pair in pairs)].append((cost, pairs))
    result = []
    for count, choices in sorted(groups.items()):
        minimum = min(x for x, _ in choices)
        cost, pairs = next(c for c in choices if c[0] <= minimum + 1e-12)
        result.append(dict(intact=count, pairs=pairs, mismatch=cost))
    return result


class ContinuityTests(unittest.TestCase):
    def test_random_exhaustive(self):
        rng = Random(31501)
        for n in range(1, 8):
            for trial in range(8):
                after = panel(n)
                for row in after:
                    for key in ("lo", "hi"):
                        row[key] = rng.random() if trial % 2 else rng.randrange(5) / 4
                lower = [row["lower"] for row in after]
                upper = [row["upper"] for row in after]
                rng.shuffle(upper)
                before = [[a, b] for a, b in zip(lower, upper)]
                if trial % 3 == 0:
                    before[0].reverse()
                if trial % 4 == 0:
                    before[-1][1] = "absent"
                untouched = deepcopy((before, after))
                allowance = rng.choice([0, .025, .2, 1])
                got = solve(before, after, allowance)
                self.assertEqual((before, after), untouched)
                expected = exhaustive(before, after)
                self.assertEqual(len(got["frontier"]), len(expected))
                for row, ref in zip(got["frontier"], expected):
                    self.assertEqual(row["intact"], ref["intact"])
                    self.assertEqual(row["pairs"], ref["pairs"])
                    self.assertAlmostEqual(row["mismatch"], ref["mismatch"], places=14)
                minimum = min(r["mismatch"] for r in expected)
                chosen = max((r for r in expected if r["mismatch"] <= minimum + allowance + 1e-12),
                             key=lambda r: r["intact"])
                self.assertEqual(got["pairs"], chosen["pairs"])
                self.assertEqual(got["intact"], chosen["intact"])
                self.assertEqual(got["eligible"], expected[-1]["intact"])
                current = [[r["lower"], r["upper"]] for r in after]
                self.assertEqual(got["baseline"], sum(pair in current for pair in before))
                self.assertAlmostEqual(got["minimum"], minimum, places=14)
                self.assertAlmostEqual(got["mismatch"], chosen["mismatch"], places=14)
                self.assertAlmostEqual(got["extra"], chosen["mismatch"] - minimum, places=14)

    def test_allowance_boundary(self):
        before = [["L0", "U1"], ["L1", "U0"]]
        after = panel(2)
        self.assertEqual(solve(before, after)["intact"], 0)
        self.assertEqual(solve(before, after, .5 - 2e-12)["intact"], 0)
        self.assertEqual(solve(before, after, .5 - 5e-13)["intact"], 2)
        self.assertEqual(solve(before, after, .5)["extra"], .5)

    def test_near_tie_uses_current_upper_indices(self):
        before = [["L0", "X"], ["L1", "Y"]]
        after = panel(2)
        after[0].update(upper="Z", hi=9e-13)
        after[1].update(upper="A", lo=9e-13, hi=0)
        actual = solve(before, after)
        self.assertEqual(actual["pairs"], [["L0", "Z"], ["L1", "A"]])
        self.assertEqual(actual["minimum"], 0)
        self.assertEqual(actual["extra"], 9e-13)
        after[0]["hi"] = after[1]["lo"] = 1.1e-12
        self.assertEqual(solve(before, after)["pairs"], [["L0", "A"], ["L1", "Z"]])

    def test_ten_pairs_including_dominated_counts(self):
        before = [[f"L{i}", f"U{i}"] for i in range(10)]
        actual = solve(before, panel(10))
        self.assertEqual([r["intact"] for r in actual["frontier"]], [*range(9), 10])
        self.assertEqual(actual["intact"], 10)
        self.assertEqual(actual["pairs"], before)

    def test_invalid_panels(self):
        before, after = [["L0", "U0"]], panel(1)
        for bad in (None, [], ["ab"], [["a"]], [["a", "a"]], [["a", " "]],
                    [["a", None]], [[[], "a"]], [["a", "b", "c"]]):
            with self.assertRaises(InputError):
                solve(bad, after)
        for bad in (None, [], panel(2), [[]], [{}], [dict(after[0], upper="L0")],
                    [dict(after[0], lower=1)], [dict(after[0], upper="")]):
            with self.assertRaises(InputError):
                solve(before, bad)
        with self.assertRaises(InputError):
            solve([["a", "b"], ["b", "c"]], panel(2))
        with self.assertRaises(InputError):
            solve([["a", "b"], ["c", "d"]], [*after, dict(after[0], lower="L1")])
        with self.assertRaises(InputError):
            solve([[f"L{i}", f"U{i}"] for i in range(11)], panel(11))

    def test_invalid_fractions(self):
        before, after = [["L0", "U0"]], panel(1)
        for value in (None, "0.1", True, False, -1e-6, 1.01, float("nan"), float("inf"), []):
            with self.assertRaises(InputError):
                solve(before, after, value)
            for key in ("lo", "hi"):
                with self.assertRaises(InputError):
                    solve(before, [dict(after[0], **{key: value})])
