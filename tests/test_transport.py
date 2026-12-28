"""Synthetic optical transfer and complete tracer-panel API regression checks."""
import http.client
import json
import threading
import unittest

import numpy as np

from tianhao import robust, server, transport
from tianhao.optics import InputError


def fixture(n=9):
    rng = np.random.default_rng(54)
    x = rng.normal(size=(32, 78))
    y = np.arange(len(x)) % 4
    groups = np.arange(len(x)) // 16
    x += (2 * y + 3 * groups)[:, None]
    target = rng.normal(size=(n, 78)) + (2 * (np.arange(n) % 4) + 1)[:, None]
    return x, y, target, groups


def payload():
    x, y, z, groups = fixture()
    return dict(X=x.tolist(), y=y.tolist(), Z=z.tolist(), domain=groups.tolist())


def lesions():
    return [dict(subject=f"S{i}", grade=i % 4, ratio=2 + i % 5, reference=1 + i % 7)
            for i in range(12)]


class TransferTests(unittest.TestCase):
    def check_simplex(self, p, n):
        self.assertEqual(p.shape, (n, 4))
        self.assertTrue(np.isfinite(p).all())
        self.assertGreaterEqual(p.min(), 0.)
        self.assertLessEqual(p.max(), 1. + 1e-12)
        np.testing.assert_allclose(p.sum(axis=1), 1., atol=1e-12, rtol=0.)

    def test_source_batch_and_combination(self):
        x, y, z, groups = fixture()
        saved = [a.copy() for a in (x, y, z, groups)]
        source, relative, native = transport.estimate(x, y, z, groups)
        for p in (source, relative, native):
            self.check_simplex(p, len(z))
        np.testing.assert_allclose(native, .4 * source + .6 * relative)
        self.assertGreater(float(np.max(abs(source - relative))), 1e-4)
        pooled = transport.estimate(x, y, z)
        np.testing.assert_allclose(pooled[0], source, atol=1e-12)
        self.assertGreater(float(np.max(abs(pooled[1] - relative))), 1e-4)
        base = np.eye(4)[np.arange(len(z)) % 4]
        combined = transport.analyse(x, y, z, base=base, domain=groups, kind="atlas")
        np.testing.assert_allclose(combined["prob"], (transport.generalize(x, y, z, groups) + base) / 2)
        self.assertEqual((combined["source"], combined["target"], combined["kind"]),
                         (len(x), len(z), "atlas"))
        for a, b in zip(saved, (x, y, z, groups)):
            np.testing.assert_array_equal(a, b)

    def test_training_grade_relabelling(self):
        x, y, z, groups = fixture()
        p = transport.estimate(x, y, z, groups)
        mapping = np.array([3, 0, 2, 1])
        q = transport.estimate(x, mapping[y], z, groups)
        for before, after in zip(p, q):
            np.testing.assert_allclose(after[:, mapping], before, atol=1e-12, rtol=0.)
            self.assertGreater(float(np.max(abs(after - before))), .1)

    def test_permutation_and_repeated_target_fields(self):
        x, y, z, groups = fixture()
        rng = np.random.default_rng(89)
        a, b = rng.permutation(len(x)), rng.permutation(len(z))
        ordinary = transport.estimate(x, y, z, groups)
        shuffled = transport.estimate(x[a], y[a], z[b], 13 + 5 * groups[a])
        # Repeating the entire batch preserves each empirical rank, including ties.
        repeated = transport.estimate(x, y, np.vstack([z, z]), groups)
        for p, q, r in zip(ordinary, shuffled, repeated):
            np.testing.assert_allclose(q, p[b], atol=1e-12, rtol=0.)
            np.testing.assert_allclose(r, np.vstack([p, p]), atol=1e-12, rtol=0.)

    def test_small_batch_and_constant_features(self):
        x, y, z, groups = fixture()
        source = transport.estimate(x, y, z, groups)[0]
        for n in (1, 2, 3):
            for p in transport.estimate(x, y, z[:n], groups):
                np.testing.assert_allclose(p, source[:n], atol=1e-12, rtol=0.)
        y = np.array([0] * 24 + [2] * 8)
        for p in transport.estimate(np.ones_like(x), y, np.ones_like(z), groups):
            self.check_simplex(p, len(z))
            np.testing.assert_allclose(p, np.tile([.75, 0, .25, 0], (len(z), 1)),
                                       atol=1e-12, rtol=0.)

    def test_chunk_boundaries_and_source_duplicates(self):
        x, y, z, groups = fixture(257)
        # Duplicate rows span the 256-target kernel block boundary.
        z[-1] = z[0]
        x[4] = x[0]
        p = transport.estimate(x, y, z, groups)
        q = transport.estimate(x[::-1], y[::-1], z[::-1], groups[::-1])
        for a, b in zip(p, q):
            self.check_simplex(a, 257)
            np.testing.assert_allclose(a[0], a[-1], atol=1e-12, rtol=0.)
            np.testing.assert_allclose(a, b[::-1], atol=1e-12, rtol=0.)

    def test_invalid_matrices(self):
        x, y, z, groups = fixture()
        for matrix in (x[:11], x[:, :-1], x.T, x.ravel(), np.zeros((2501, 78)),
                       x.astype(str), x.astype(complex), np.full_like(x, np.inf), x * 1e7,
                       [[0, 1], [1]], [[True, *x[0, 1:].tolist()], *x[1:].tolist()]):
            with self.assertRaises(InputError):
                transport.estimate(matrix, y, z)
        for bad in (z[:0], z[:, :-1], np.zeros((3001, 78)), np.full_like(z, np.nan)):
            with self.assertRaises(InputError):
                transport.estimate(x, y, bad)
        for bad in (y[:-1], y[:, None], y + 1, -y, y.astype(float), y * 0,
                    [False, *y[1:].tolist()], [[1], 2]):
            with self.assertRaises(InputError):
                transport.estimate(x, bad, z)
        for bad in (groups[:-1], groups - 1, np.full(len(groups), 2**32, dtype=np.int64),
                    [True, *groups[1:].tolist()], [[1], 2]):
            with self.assertRaises(InputError):
                transport.estimate(x, y, z, bad)
        with self.assertRaises(InputError):
            transport.analyse(x, y, z, kind="unknown")

    def test_combination_validation(self):
        a = [[.25] * 4]
        for p in (a + a, [[1, 0, 0]], [[-1, 1, 1, 0]], [[1, 1, 1, 1]],
                  [[0, 0, 0, 0]], [[True, 0, 0, 0]], [[0, np.nan, 0, 0]]):
            with self.assertRaises(InputError):
                transport.combine(a, p)
            with self.assertRaises(InputError):
                transport.combine(p, a)


class TransferEndpoints(unittest.TestCase):
    def setUp(self):
        self.host = server.Host()
        self.addCleanup(self.host.server_close)
        thread = threading.Thread(target=self.host.serve_forever, kwargs={"poll_interval": .02},
                                  daemon=True)
        thread.start()
        self.addCleanup(thread.join, 2)
        self.addCleanup(self.host.shutdown)

    def post(self, action, data):
        c = http.client.HTTPConnection("127.0.0.1", self.host.server_port, timeout=5)
        try:
            body = json.dumps(data, allow_nan=False).encode()
            headers = {"X-Tianhao": self.host.secret, "Content-Type": "application/json"}
            c.request("POST", "/api/" + action, body, headers)
            response = c.getresponse()
            return response.status, json.loads(response.read())
        finally:
            c.close()

    def test_two_stage_endpoint_matches_python(self):
        batch = payload()
        batch["base"] = [[.25] * 4 for _ in batch["Z"]]
        status, prediction = self.post("transfer", batch)
        self.assertEqual(status, 200)
        self.assertEqual(prediction, transport.analyse(**batch))
        request = dict(prob=prediction["prob"], lesions=lesions())
        status, answer = self.post("robust", request)
        self.assertEqual(status, 200)
        expected = robust.select(prediction["prob"], robust.profiles(request["lesions"]))
        self.assertEqual(answer, expected)
        self.assertEqual(len(set(answer["lower"] + answer["upper"])), 4)

    def test_endpoint_rejects_labels_and_missing_inputs(self):
        batch = payload()
        for bad in (dict(batch, target_labels=[0] * 9), dict(batch, Z=[]),
                    dict(batch, y=[True, *batch["y"][1:]]),
                    {k: v for k, v in batch.items() if k != "y"}):
            status, data = self.post("transfer", bad)
            self.assertEqual(status, 422)
            self.assertIn("error", data)
        for bad in (dict(prob=[]), dict(prob=[[.25]*4]*4, lesions=lesions(), y=[1]*4)):
            status, data = self.post("robust", bad)
            self.assertEqual(status, 422)
            self.assertIn("error", data)
