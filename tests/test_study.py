"""Independent enumeration of shared tissue budgets."""
from copy import deepcopy
from itertools import product
from math import fsum
import unittest

from tianhao import study
from tianhao.optics import InputError


class AllocationTests(unittest.TestCase):
    def test_mixed_frontiers(self):
        banks = {"B": [.03, .04, .13], "A": [.02, .04, .08], "C": [.01, .08, .11]}
        plans = {b: dict(minimum=min(rr), frontier=[
            dict(intact=i, mismatch=v, pairs=[[b, str(i)]]) for i, v in enumerate(rr)])
            for b, rr in banks.items()}
        for extra in [0, .003, .005, .01, .03, .045, .06, .1]:
            options = []
            for counts in product(range(3), repeat=3):
                total = fsum(banks[b][i] for b, i in zip(sorted(banks), counts))
                if total / 3 <= .02 + extra + 1e-12:
                    options.append((-sum(counts), total / 3, list(counts)))
            choice = study._allocate(plans, extra)
            self.assertEqual((-choice["intact"], choice["mismatch"], choice["counts"]), min(options))

    def test_one_pass(self):
        try:
            from tests.test_workflow import fixture
        except ImportError:
            from test_workflow import fixture
        first = fixture(("X", "Y", "Z"))
        second = deepcopy(first)
        for row in second["fields"]:
            if row["unit"] in ("U0", "U1"):
                row["tissue"] = .3 - row["tissue"]
        r = study.compare(first, second, [0., .01])
        self.assertEqual([p["intact"] for p in r["portfolio"]], [9, 9])
        self.assertEqual(r["plans"]["X"]["baseline"], 1)
        self.assertEqual(r["portfolio"][0]["pairs"]["X"][0], ["U1", "U6"])
        for row in second["returns"]:
            row.update(signal=None, reference=None)
        self.assertEqual(study.compare(first, second)["portfolio"][0], r["portfolio"][0])

    def test_input(self):
        for arg in ((), True, [-.1], [1.5], [True], [float('nan')], [0]*65):
            with self.assertRaises(InputError):
                study.compare({}, {}, arg)
