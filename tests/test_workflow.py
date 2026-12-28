"""Regression fixtures for offline workflow calls, using only synthetic inputs."""
from copy import deepcopy
import csv
import io
import unittest
from unittest.mock import patch

import numpy as np

from tianhao import panel, workflow
from tianhao.optics import InputError


def fixture(banks=("A",)):
    lesions = [dict(subject=f"S{i}", grade=i // 2, ratio=1 + i, reference=8 - i)
               for i in range(8)]
    lesions.append(dict(lesions[0]))
    fields, returns = [], []
    for b, bank in enumerate(banks):
        for i in range(8):
            # U2 and U3 tie at the cutoff. The original two-field keys favour U2.
            share = (2 if i == 3 else i) / 8
            for j in range(2):
                digest = f"{100*b + 2*i + j + 1:064x}"
                fields.append(dict(bank=bank, unit=f"U{i}", digest=digest, grade=i % 4,
                                   prob=[1 - share, 0., 0., share], tissue=(i+1)/10,
                                   brown=.1, dab=.25, haem=.5))
                # The upper signal geometric mean is 2**(i+2), reference is 2.
                returns.append(dict(digest=digest, signal=2.**(i + 4*j) if i >= 5 else 1.,
                                    reference=4.**j if i >= 5 else 1.))
    return dict(mode="probe", fields=fields, lesions=lesions, prior=[], returns=returns)


class WorkflowTests(unittest.TestCase):
    def test_original_tie_key_and_complete_channels(self):
        case = fixture()
        original = deepcopy(case)
        with (patch.object(panel, "design", wraps=panel.design) as design,
              patch.object(panel, "readback", wraps=panel.readback) as readback):
            answer = workflow.run(case)["A"]
        self.assertEqual(case, original)
        self.assertEqual(design.call_count, 1)
        self.assertEqual([r["digest"] for r in design.call_args.args[0]],
                         [r["digest"] for r in case["fields"]])
        self.assertEqual(answer["pairs"], [["U0", "U5"], ["U1", "U6"], ["U2", "U7"]])
        self.assertEqual(answer["stable"], ["U0", "U1", "U2", "U5", "U6", "U7"])
        np.testing.assert_allclose(answer["effects"], [6., 7., 8.], atol=1e-12, rtol=0)
        self.assertEqual((answer["complete"], answer["p"]), (3, .25))
        key, sheet = readback.call_args.args
        token = next(row["token"] for row in key if row["unit"] == "U5")
        row = next(r for r in csv.DictReader(io.StringIO(sheet)) if r["token"] == token)
        self.assertAlmostEqual(float(row["signal"]), 128.)
        self.assertAlmostEqual(float(row["reference"]), 2.)

    def test_order_and_annotations(self):
        case = fixture(("A", "B"))
        case["mode"] = "contrast"
        expected = workflow.run(case)
        case["fields"].reverse()
        case["returns"] = case["returns"][3:] + case["returns"][:3]
        case["lesions"].reverse()
        for r in case["fields"]:
            r.update(grade=3-r["grade"], dab=0., haem=0., brown=1.)
        self.assertEqual(workflow.run(case), expected)

    def test_contrast_changes_direction(self):
        case = fixture()
        for row in case["lesions"]:
            g = row["grade"]
            row.update(ratio=[2., 1., 4., 3.][g], reference=1. + g)
        self.assertEqual(workflow.run(case)["A"]["pairs"][0], ["U0", "U5"])
        case["mode"] = "contrast"
        result = workflow.run(case)["A"]
        self.assertEqual(result["pairs"], [["U5", "U0"], ["U6", "U1"], ["U7", "U3"]])
        self.assertTrue(all(x < 0 for x in result["effects"]))

    def test_bank_local_whole_specimen_exclusion(self):
        case = fixture(("A", "B"))
        old = workflow.run(case)
        digest = case["fields"][0]["digest"]
        case["prior"] = [digest, digest, "f"*64]
        new = workflow.run(case)
        self.assertEqual(old["B"], new["B"])
        self.assertEqual(new["A"]["pairs"], [["U1", "U5"], ["U2", "U6"], ["U3", "U7"]])
        case["prior"] += [case["fields"][i]["digest"] for i in (2, 4)]
        with self.assertRaises(InputError):
            workflow.run(case)

    def test_missing_and_ties(self):
        case = fixture()
        case["returns"][0].update(signal=None, reference=None)
        case["returns"].pop(2)
        result = workflow.run(case)["A"]
        self.assertEqual(result["effects"][:2], [None, None])
        self.assertEqual((result["complete"], result["p"]), (1, 1.))
        case["returns"] = []
        result = workflow.run(case)["A"]
        self.assertEqual((result["complete"], result["p"]), (0, None))
        case = fixture()
        for r in case["returns"]:
            r["reference"] = r["signal"]
        result = workflow.run(case)["A"]
        self.assertEqual((result["effects"], result["complete"], result["p"]), ([0.]*3, 3, None))

    def test_compare_changed_partners_and_withheld_units(self):
        before = fixture(("A", "B"))
        after = deepcopy(before)
        for field, returned in zip(after["fields"], after["returns"]):
            if field["bank"] == "A" and field["unit"] == "U5":
                field["tissue"] = .75
            if field["bank"] == "A" and field["unit"] == "U7":
                returned["signal"] *= 4
        after["prior"] = [after["fields"][16]["digest"]]
        after["fields"].reverse()
        with patch.object(workflow, "run", wraps=workflow.run) as run:
            result = workflow.compare(before, after)
        self.assertEqual(run.call_count, 2)
        self.assertEqual(set(result), {"baseline", "updated", "bridge"})
        a = result["bridge"]["A"]
        self.assertEqual((a["lost"], a["swapped"]), (2, 2))
        self.assertAlmostEqual(a["delta"], 2.)
        self.assertEqual(result["bridge"]["B"], dict(lost=3, swapped=2, delta=None))

    def test_compare_matches_by_identity_and_both_complete(self):
        before = fixture()
        after = deepcopy(before)
        for r in after["fields"]:
            r["tissue"] = 1 - r["tissue"]
        before["returns"][0].update(signal=None, reference=None)
        after["returns"][2].update(signal=None, reference=None)
        for r in after["returns"][-2:]:
            r["signal"] *= 8
        bridge = workflow.compare(before, after)["bridge"]["A"]
        self.assertEqual((bridge["lost"], bridge["swapped"]), (0, 0))
        self.assertAlmostEqual(bridge["delta"], 3.)

    def test_conflicting_fingerprints_and_bad_returns(self):
        case = fixture()
        case["prior"] = [case["fields"][0]["digest"]]
        for bad in [dict(case, fields=case["fields"] + [dict(case["fields"][0], bank="B")]),
                    dict(case, returns=case["returns"] * 2),
                    dict(case, returns=[dict(case["returns"][0], digest="0"*64)])]:
            with self.assertRaises(InputError):
                workflow.run(bad)
        for k in ("signal", "reference"):
            for value in (None, True, 0, -1, float("nan"), float("inf"), "1"):
                row = dict(case["returns"][0], **{k: value})
                with self.subTest(k=k, value=value), self.assertRaises(InputError):
                    workflow.run(dict(case, returns=[row]))

    def test_malformed_cases(self):
        for bad in (None, {}, dict(fixture(), fields=[]), dict(fixture(), mode="ordinal"),
                    dict(fixture(), returns=None), dict(fixture(), prior=["unknown"])):
            with self.assertRaises(InputError):
                workflow.run(bad)
        for name, key, value in [("fields", "unit", "A "), ("fields", "bank", "=B"),
                                 ("fields", "grade", True), ("fields", "prob", [.1]*4),
                                 ("fields", "tissue", 2.), ("fields", "haem", float("nan")),
                                 ("lesions", "subject", ""), ("lesions", "ratio", False)]:
            case = fixture()
            case[name][0][key] = value
            with self.subTest(key=key), self.assertRaises(InputError):
                workflow.run(case)
        for bad in (dict(fixture(), mode="contrast"), fixture(("B",))):
            with self.assertRaises(InputError):
                workflow.compare(fixture(), bad)
        moved = fixture()
        moved["fields"][0]["unit"] = "U1"
        with self.assertRaises(InputError):
            workflow.compare(fixture(), moved)

    def test_measure(self):
        # Ensure even the brightest neutral pixel clears the tissue density cutoff.
        rgb = np.random.default_rng(43).integers(40, 180, (96, 96, 3), dtype=np.uint8)
        for scale in ("field", "overview"):
            result = workflow.measure(rgb, [0], scale)
            self.assertEqual(set(result), {"prob", "tissue", "brown", "dab", "haem"})
            self.assertAlmostEqual(sum(result["prob"]), 1.)
            self.assertAlmostEqual(result["tissue"], 143/144)
        with self.assertRaises(InputError):
            workflow.measure(rgb[:, :-1], [], "field")


if __name__ == "__main__":
    unittest.main()
