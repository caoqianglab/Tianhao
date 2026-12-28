"""Independent enumeration of shared tissue budgets."""
from copy import deepcopy
from itertools import product
from math import fsum
import unittest
from unittest.mock import patch

from tianhao import study
from tianhao.optics import InputError

try:
    from tests.test_workflow import fixture
except ImportError:
    from test_workflow import fixture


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
        empty = study.compare(first, second, [0., .01])
        self.assertEqual(empty["plans"], r["plans"])
        for full, missing in zip(r["portfolio"], empty["portfolio"]):
            for key in ("intact", "counts", "mismatch", "pairs"):
                self.assertEqual(full[key], missing[key])
            for bank in ("X", "Y", "Z"):
                self.assertEqual(full["readout"][bank], dict(n=3, delta=0.))
                self.assertEqual(missing["readout"][bank], dict(n=0, delta=None))

    def test_readout_uses_original_pairs_and_all_fields(self):
        first = fixture(("X", "Y"))
        second = deepcopy(first)
        for row in second["fields"]:
            if row["bank"] == "X" and row["unit"] in ("U0", "U1"):
                row["tissue"] = .3 - row["tissue"]
        # U0 is incomplete after the update, U7 was incomplete at baseline.
        # The only usable original pair in X is now U1 -> U6. The sorted
        # update assigns U1 -> U5, so reading its stored effect would be wrong.
        first["returns"][15].update(signal=None, reference=None)
        second["returns"][12]["signal"] *= 16
        second["returns"][13]["reference"] *= 4
        second["returns"].pop(0)
        second["returns"].reverse()
        second["fields"].reverse()
        saved = deepcopy((first, second))
        result = study.compare(first, second)
        self.assertEqual((first, second), saved)
        self.assertEqual(result["updated"]["X"]["pairs"][0], ["U1", "U5"])
        self.assertIsNone(result["bridge"]["X"]["delta"])
        choice = result["portfolio"][0]
        self.assertEqual(choice["pairs"]["X"][0], ["U1", "U6"])
        self.assertEqual(choice["readout"]["X"]["n"], 1)
        self.assertAlmostEqual(choice["readout"]["X"]["delta"], 1.)
        self.assertEqual(choice["readout"]["Y"], dict(n=3, delta=0.))

    def test_new_controls_excluded_from_matched_change(self):
        first = fixture()
        second = deepcopy(first)
        second["prior"] = [first["fields"][0]["digest"]]
        # New control U3 has a large signal. Only U1->U6 and U2->U7 remain.
        for i in (6, 7):
            second["returns"][i]["signal"] *= 1024
        for i in (14, 15):
            second["returns"][i]["signal"] *= 8
        choice = study.analyse(first, second, [0.])["choices"][0]
        self.assertEqual(choice["pairs"]["A"], [["U1", "U6"], ["U2", "U7"], ["U3", "U5"]])
        self.assertEqual(choice["readout"]["A"]["n"], 2)
        self.assertAlmostEqual(choice["readout"]["A"]["delta"], 1.5)

    def test_analyse_schema_and_allowance_order(self):
        first = fixture(("B", "A"))
        second = deepcopy(first)
        for row in second["fields"]:
            if row["unit"] in ("U0", "U1"):
                row["tissue"] = {"U0": .65, "U1": .61}[row["unit"]]
        limits = [.5, 0., .5]
        with patch.object(study, "compare", wraps=study.compare) as compare:
            report = study.analyse(first, second, limits)
        compare.assert_called_once_with(first, second, limits)
        self.assertEqual(set(report), {"fronts", "choices"})
        self.assertEqual(set(report["fronts"]), {"A", "B"})
        self.assertEqual([row["intact"] for row in report["choices"]], [6, 2, 6])
        for front in report["fronts"].values():
            self.assertTrue(all(set(r) == {"intact", "mismatch", "pairs"} for r in front))
        for row in report["choices"]:
            self.assertEqual(set(row), {"intact", "mismatch", "counts", "pairs", "readout"})
            for bank, n in zip(("A", "B"), row["counts"]):
                self.assertEqual(row["readout"][bank], dict(n=n, delta=0.))

    def test_input(self):
        for arg in ((), True, [-.1], [1.5], [True], [float('nan')], [0]*65):
            with self.assertRaises(InputError):
                study.compare({}, {}, arg)
