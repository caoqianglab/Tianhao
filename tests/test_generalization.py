"""Cross-domain checks using synthetic 78-column optical measurements."""
import unittest
import warnings

import numpy as np

from tianhao import transport
from tianhao.optics import InputError


def material():
    """Unequal technical batches, quantisation ties and 52 unavailable columns."""
    rng = np.random.default_rng(610)
    domain = np.repeat([0, 1, 2, 3, 4], [1, 2, 3, 16, 40])
    active = [1, 4, 5, 6, 7, 8, 17, 20, 21, 22, 23, 24, 25, 29,
              30, 31, 32, 41, 42, 43, 46, 48, 53, 56, 64, 72]

    def stain(grades, shift):
        table = np.full((len(grades), 78), .35)
        signal = .08 + .22 * grades[:, None] + shift
        noise = rng.uniform(-.018, .018, (len(grades), len(active)))
        table[:, active] = np.round(signal + noise, 2)
        return table

    y = np.arange(len(domain)) % 4
    x = stain(y, .03 * domain[:, None])
    target = stain(rng.permutation(np.tile(np.arange(4), 13)), .05)
    return x, y, target, domain


class GeneralizationTests(unittest.TestCase):
    def probabilities(self, p, n):
        self.assertEqual(p.shape, (n, 4))
        self.assertTrue(np.isfinite(p).all())
        self.assertGreaterEqual(p.min(), 0.)
        np.testing.assert_allclose(p.sum(axis=1), 1., rtol=0., atol=1e-12)

    def test_common_nonlinear_scale_preserves_ranks_and_decisions(self):
        x, y, z, d = material()
        # A different strictly increasing calibration curve for each channel.
        power = np.linspace(.65, 2.4, x.shape[1])
        mapped_x, mapped_z = np.expm1(x ** power), np.expm1(z ** power)
        self.assertFalse(np.allclose(z, mapped_z))
        p = transport.generalize(x, y, z, d)
        q = transport.generalize(mapped_x, y, mapped_z, d)
        self.probabilities(p, len(z))
        np.testing.assert_allclose(q, p, atol=1e-10, rtol=0.)

    def test_domain_size_imbalance_under_independent_optical_shifts(self):
        x, y, z, d = material()
        x = x ** np.array([.8, 2.1, .75, 1.3, .9])[d, None]
        z = np.log1p(8. * z)
        # Domain codes are arbitrary even when one archive has a single row.
        codes = np.array([91, 17, 304, 0, 3])
        rng = np.random.default_rng(231)
        s, t = rng.permutation(len(y)), rng.permutation(len(z))
        p = transport.generalize(x, y, z, d)
        q = transport.generalize(x[s], y[s], z[t], codes[d[s]])
        self.probabilities(p, len(z))
        np.testing.assert_allclose(q, p[t], atol=1e-10, rtol=0.)
        # Target intensities lie beyond the original source range.
        score = p @ np.arange(4)
        order = np.argsort(z[:, 1], kind="stable")
        self.assertGreater(score[order[-13:]].mean(), score[order[:13]].mean())

    def test_external_predictions_do_not_train_the_native_estimator(self):
        x, y, z, d = material()
        # Two deliberately contradictory predictions on the same target batch.
        base = np.eye(4)[np.arange(len(z)) % 4]
        arrays = (x, y, z, d, base)
        saved = tuple(v.copy() for v in arrays)
        for v in arrays:
            v.setflags(write=False)
        native = transport.generalize(x, y, z, d)
        for b in (base, base[:, ::-1]):
            mixed = transport.analyse(x, y, z, domain=d, base=b)
            np.testing.assert_allclose(2. * np.asarray(mixed["prob"]) - b, native,
                                       atol=1e-12, rtol=0.)
        raw = transport.analyse(x, y, z, domain=d)
        np.testing.assert_allclose(raw["prob"], native, atol=1e-12, rtol=0.)
        for a, old in zip(arrays, saved):
            np.testing.assert_array_equal(a, old)

    def test_repeated_fit_respects_the_supplied_training_labels(self):
        x, y, z, d = material()
        a = transport.generalize(x, y, z, d)
        reversed_fit = transport.generalize(x, 3 - y, z, d)
        b = transport.generalize(x, y, z, d)
        self.assertGreater(np.mean(abs(a - reversed_fit)), .05)
        np.testing.assert_allclose(a, b, atol=1e-12, rtol=0.)
        # The opposing training labels should invert the predicted endpoints.
        low = np.argmin(z[:, 1])
        high = np.argmax(z[:, 1])
        for p, first, last in ((a, low, high), (reversed_fit, high, low)):
            self.assertGreater(p[first, 0], p[last, 0])
            self.assertGreater(p[last, 3], p[first, 3])

    def test_grade_positions_survive_noncontiguous_categories(self):
        x, y, z, d = material()
        keep = (y == 1) | (y == 3)
        p = transport.generalize(x[keep], y[keep], z, d[keep])
        self.probabilities(p, len(z))
        np.testing.assert_allclose(p[:, [0, 2]], 0., rtol=0., atol=1e-12)
        self.assertGreater(p[np.argmax(z[:, 1]), 3], p[np.argmin(z[:, 1]), 3])

    def test_batch_threshold_and_uninformative_channels(self):
        x, y, z, d = material()
        source, _, previous = transport.estimate(x, y, z, d)
        upgraded = transport.generalize(x, y, z, d)
        self.assertGreater(np.max(abs(upgraded - previous)), 1e-4)
        for n in (1, 2, 3):
            small = transport.generalize(x, y, z[:n], d)
            np.testing.assert_allclose(small, source[:n], atol=1e-12, rtol=0.)
        # All technical variation here is constant within each source.
        flat = np.repeat(d[:, None], x.shape[1], axis=1)
        fallback = transport.estimate(flat, y, z, d)[2]
        np.testing.assert_allclose(transport.generalize(flat, y, z, d),
                                   fallback, atol=1e-12, rtol=0.)

    def test_sparse_classes_flat_data_and_small_batches(self):
        x = np.zeros((12, 78), dtype=np.float32)
        y = np.array([1] * 11 + [3])
        groups = np.arange(len(x))
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            for n in (1, 2, 3, 4, 13):
                with self.subTest(n=n):
                    z = np.zeros((n, 78), dtype=x.dtype)
                    p = transport.generalize(x, y, z, groups)
                    self.probabilities(p, n)
                    self.assertTrue(np.all(p.argmax(axis=1) == 1))
                    np.testing.assert_allclose(p, np.tile(p[0], (n, 1)),
                                               atol=1e-12, rtol=0.)

    def test_no_extra_identifier_or_grade_column(self):
        x, y, z, d = material()
        extra = np.column_stack((z, np.arange(len(z)) % 4))
        with self.assertRaises(InputError):
            transport.generalize(x, y, extra, d)
        with self.assertRaises(InputError):
            transport.analyse(x, y, extra, domain=d)


class OrdinalTests(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(108)
        self.y = np.tile(np.repeat(np.arange(4), [30, 20, 16, 26]), 2)
        self.d = np.repeat([0, 1], 92)
        self.x = self.sample(self.y + .5*self.d)
        self.truth = np.repeat(np.arange(4), [35, 30, 28, 31])
        self.z = self.sample(self.truth)

    def sample(self, location):
        return location[:, None] + self.rng.normal(0., .08, (len(location), 78))

    def test_ordering_when_the_pooled_reference_saturates(self):
        for shift in (-20., 0., 20.):
            with self.subTest(shift=shift):
                z = self.z + shift
                p = transport.generalize(self.x, self.y, z, self.d)
                self.assertGreaterEqual(p.min(), 0.)
                np.testing.assert_allclose(p.sum(1), 1., rtol=0., atol=1e-12)
                np.testing.assert_array_equal(p.argmax(1), self.truth)
                reversed_fit = transport.generalize(self.x, 3 - self.y, z, self.d)
                np.testing.assert_allclose(reversed_fit, p[:, ::-1], atol=1e-12)

    def test_contracted_intermediate_batch(self):
        z = self.sample(np.full(99, 2.))
        p = transport.generalize(self.x, self.y, z, self.d)
        # A narrow batch inside the source range need not span four grades.
        np.testing.assert_array_equal(p.argmax(1), np.full(99, 2))
        repeated = transport.generalize(self.x, self.y, np.tile(z, (2, 1)), self.d)
        np.testing.assert_allclose(repeated, np.tile(p, (2, 1)), atol=1e-12)

    def test_small_or_incomplete_support_keeps_the_consensus(self):
        for x, y, z, d in (
            (self.x, self.y, self.z[:23], self.d),
            (self.x, self.y, np.tile(self.z[:12], (4, 1)), self.d),
            (self.x, np.minimum(self.y, 2), self.z, self.d),
            (self.x, self.y, self.z, np.arange(len(self.y))),
            (self.x, self.y, self.z, self.y // 2),
        ):
            old = transport.generalize_13(x, y, z, d)
            np.testing.assert_array_equal(transport.generalize(x, y, z, d), old)

    def test_blend_uses_new_ordinal_probabilities_once(self):
        x, y, z, d = self.x, self.y, self.z, self.d
        base = self.rng.dirichlet(np.ones(4), len(z))
        previous = transport.generalize_13(x, y, z, d)
        native = transport.generalize(x, y, z, d)
        self.assertGreater(abs(previous - native).max(), .01)
        out = transport.analyse(x, y, z, domain=d, base=base)
        np.testing.assert_allclose(out['prob'], (native + base) / 2., atol=1e-12)
        # Retain the earlier fit as a read-only baseline across calls.
        np.testing.assert_array_equal(transport.generalize_13(x, y, z, d), previous)


if __name__ == "__main__":
    unittest.main()
