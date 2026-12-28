"""Synthetic checks of leave-one-participant profiles and robust panel design."""
from copy import deepcopy
from itertools import combinations
import json
from statistics import fmean
import unittest

import numpy as np

from tianhao import robust
from tianhao.optics import InputError


def observations():
    rows = [dict(subject=f"Q{k}", grade=k % 4, ratio=1 + (k * 3) % 5,
                 reference=2 + (k * 2) % 7) for k in range(12)]
    rows.append(dict(rows[4], ratio=8, reference=3))
    return rows[::-1]


def independent_profiles(rows):
    """Compute relative ranks from explicit counts, with ties split evenly."""
    ids = sorted({r["subject"] for r in rows})
    grouped = {i: [r for r in rows if r["subject"] == i] for i in ids}
    out = []
    for omitted in ids:
        keep = [i for i in ids if i != omitted]
        channels = []
        for k in ("ratio", "reference"):
            values = {i: fmean(row[k] for row in grouped[i]) for i in keep}
            rank = {i: sum(1. if x < values[i] else .5 if x == values[i] else 0.
                           for x in values.values()) / len(keep) for i in keep}
            channels.append([fmean(rank[i] for i in keep if grouped[i][0]["grade"] == g)
                             for g in range(4)])
        a, b = channels
        for row in (a, [.5 + (p - r)/2 for p, r in zip(a, b)]):
            span = max(row) - min(row)
            out.append([(v - min(row))/span if span > 1e-12 else 0. for v in row])
    return out


def exhaustive(prob, profiles):
    means = {}
    for a, b in combinations(range(len(prob)), 2):
        votes = [(x + y) / 2 for x, y in zip(prob[a], prob[b])]
        means[a, b] = [sum(w*p for w, p in zip(row, votes)) for row in profiles]
    panels = {lo+hi: [x-y for x, y in zip(means[hi], means[lo])]
              for lo in means for hi in means if set(lo).isdisjoint(hi)}
    best = list(map(max, zip(*panels.values())))
    losses = {k: [b-x for b, x in zip(best, v)] for k, v in panels.items()}
    value = min(map(max, losses.values()))
    chosen = min(k for k, v in losses.items() if max(v) <= value + 1e-12)
    return chosen, losses[chosen]


class RobustTests(unittest.TestCase):
    def test_omissions(self):
        rows = observations()
        original = deepcopy(rows)
        weights = robust.profiles(rows)
        self.assertEqual(weights.shape, (24, 4))
        np.testing.assert_allclose(weights, independent_profiles(rows), atol=1e-13, rtol=0.)
        self.assertEqual(rows, original)
        np.testing.assert_array_equal(weights, robust.profiles(rows[::-1]))

    def test_flat_profiles(self):
        flat = robust.profiles([dict(r, ratio=2., reference=3.) for r in observations()])
        np.testing.assert_array_equal(flat, np.zeros((24, 4)))
        result = robust.select(np.eye(4), flat)
        self.assertEqual(result, dict(lower=[0, 1], upper=[2, 3], regret=0., regrets=[0.]*24))

    def test_invalid_measurements(self):
        rows = observations()
        for bad in (None, {}, [], rows[:3], rows + [dict(rows[0], grade=2)],
                    [dict(row, ratio=0) for row in rows]):
            with self.assertRaises(InputError):
                robust.profiles(bad)

    def test_minimax(self):
        rng = np.random.default_rng(174)
        for n in range(4, 13):
            for m in (1, 7, 15):
                prob = rng.dirichlet(np.ones(4), n)
                weights = rng.random((m, 4))
                if m == 7:
                    prob[1] = prob[0]
                    weights[0] = 0
                p0, w0 = prob.copy(), weights.copy()
                expected, losses = exhaustive(prob.tolist(), weights.tolist())
                answer = robust.select(prob, weights)
                self.assertEqual(tuple(answer["lower"] + answer["upper"]), expected)
                self.assertAlmostEqual(answer["regret"], max(losses), places=12)
                np.testing.assert_allclose(answer["regrets"], losses, atol=1e-13, rtol=0.)
                self.assertEqual(answer, json.loads(json.dumps(answer, allow_nan=False)))
                np.testing.assert_array_equal(prob, p0)
                np.testing.assert_array_equal(weights, w0)

    def test_tie_tolerance(self):
        for epsilon, expected in ((5e-13, [0, 1]), (5e-12, [1, 2])):
            answer = robust.select(np.eye(4).tolist(), [[epsilon, 0., 0., 1.]])
            self.assertEqual(answer["lower"], expected)

    def test_invalid_arrays(self):
        p = np.eye(4)
        ok = [[0, 1, 0, 1]]
        for invalid in (p[:3], p[:, :3], p * 2, p / 2, p.astype(bool), p.astype(str),
                        [ok[0]] * 13, np.full((4, 4), np.nan), [True], [None], [{}]):
            with self.assertRaises(InputError):
                robust.select(invalid, ok)
        for invalid in ([], None, [1, 2], p.astype(complex), [[1, True, 0, 0]],
                        [[0, .1, -1, .5]], [[np.inf]*4], [[1.01]*4], ok * 1201):
            with self.assertRaises(InputError):
                robust.select(p, invalid)
