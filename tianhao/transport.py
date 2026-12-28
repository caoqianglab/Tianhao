"""Four-category prediction on a new batch of immunostains.

The fit reads only training grades. Batch ranks use the unlabelled target
as a set, so keep the batch definition fixed when comparing alternative models.
"""
import numpy as np
from .optics import InputError


def _asarray(value, name):
    if isinstance(value, (list, tuple)):
        for row in value:
            entries = row if isinstance(row, (list, tuple)) else (row,)
            if any(isinstance(i, (bool, np.bool_)) for i in entries):
                raise InputError("Boolean values are not valid in " + name)
    try:
        return np.asarray(value)
    except (TypeError, ValueError, OverflowError):
        raise InputError("Invalid numeric data for " + name) from None


def _matrix(value, rows, cols, name):
    raw = _asarray(value, name)
    if (raw.dtype.kind not in "iuf" or raw.ndim != 2 or raw.shape[1] != cols
            or not rows[0] <= len(raw) <= rows[1]):
        raise InputError(f"{name} needs {rows[0]} to {rows[1]} rows and {cols} numeric columns.")
    a = raw.astype(float)
    if not np.isfinite(a).all() or np.max(np.abs(a)) > 1e6:
        raise InputError("Check the scale and missing values in " + name)
    return a


def _integers(v, n, name):
    x = _asarray(v, name)
    if x.shape != (n,) or x.dtype.kind not in "iu" or x.max() > 2147483647 or x.min() < 0:
        raise InputError(f"Use one nonnegative integer {name} per source row.")
    return x.astype(int)


def _ranks(x, reference):
    out = np.empty_like(x, dtype=float)
    for j, ref in enumerate(np.sort(reference, axis=0).T):
        v = x[:, j]
        out[:, j] = (ref.searchsorted(v, 'left') + ref.searchsorted(v, 'right')) / (2 * len(ref))
    return out


def _distance(a, b):
    return np.maximum(0., (np.sum(a*a, axis=1)[:, None] +
                            np.sum(b*b, axis=1) - 2 * (a @ b.T)) / a.shape[1])


def _project(a):
    # Euclidean projection onto the four-category probability simplex.
    s = -np.sort(-a, axis=1)
    threshold = ((np.cumsum(s, axis=1) - 1.) / np.arange(1, 5)).max(axis=1)
    return np.maximum(0., a - threshold[:, None])


def _kernel(a, b, labels):
    # Equal weight to the whole optical vector and the chromogen view.
    pigment = [1, 4, 5, 6, 7, 8, 17, 20, 21, 22, 23, 24, 25, 28, 29, 30, 31,
               32, 41, 42, 43, 44, 45, 46, 47, 48, 52, 53, 54, 56, 60, 61, 62, 72]
    def gram(u, v):
        d = .5 * (_distance(u, v) + _distance(u[:, pigment], v[:, pigment]))
        return .5 * (np.exp(-2*d) + np.exp(-10*d))
    prior = labels.mean(axis=0)
    coef = np.linalg.solve(gram(a, a) + .15*np.eye(len(a)), labels-prior)
    return np.vstack([_project(gram(b[i:i+256], a) @ coef + prior)
                      for i in range(0, len(b), 256)])


def _stain(a, b, labels):
    # Compress correlated optical summaries into three equal-weight groups.
    groups = [[1, 5, 6, 7, 8, 48, 53, 54], [17, 21, 22, 23, 24, 47, 56, 61, 62],
              [25, 29, 30, 31, 32, 46, 64, 69, 70]]
    def summary(x):
        return np.mean([x[:, g].mean(axis=1) for g in groups], axis=0)
    diff = summary(b)[:, None] - summary(a)
    w = np.exp(-.5*(diff/.06)**2)
    return (w @ labels + labels.mean(axis=0)) / (w.sum(axis=1)[:, None] + 1.)


def estimate(X, y, Z, domain=None):
    """Return source-scale, within-batch and combined target probabilities."""
    x = _matrix(X, (12, 2500), 78, 'X')
    z = _matrix(Z, (1, 3000), 78, 'Z')
    grades = _integers(y, len(x), "category")
    if grades.max() > 3 or len(np.unique(grades)) < 2:
        raise InputError("Provide at least two categories between 0 and 3.")
    labels = np.eye(4)[grades]
    groups = np.zeros(len(x), int) if domain is None else _integers(domain, len(x), "domain")
    a, b = _ranks(x, x), _ranks(z, x)
    source = _kernel(a, b, labels)
    if len(z) < 4:
        return source, source.copy(), source.copy()
    for g in np.unique(groups):
        ix = groups == g
        if ix.sum() >= 4:
            a[ix] = _ranks(x[ix], x[ix])
    b = _ranks(z, z)
    relative = (.7 * _kernel(a, b, labels) + .3 * _stain(a, b, labels))
    return source, relative, .4*source + .6*relative


def combine(base, native):
    """Combine a frozen external prediction with a batch estimate."""
    q = _matrix(native, (1, 3000), 4, 'native')
    p = _matrix(base, (len(q), len(q)), 4, 'base')
    for a in (p, q):
        if a.min() < 0 or np.max(np.abs(a.sum(axis=1)-1)) > 1e-6:
            raise InputError("Supply four nonnegative probabilities summing to one.")
    return .5 * (p/p.sum(axis=1, keepdims=True) + q/q.sum(axis=1, keepdims=True))


def analyse(X, y, Z, base=None, domain=None, kind="breast"):
    """Fit a labelled source and return one vector per unlabelled target."""
    if kind not in ("breast", "atlas"):
        raise InputError("Choose breast grades or atlas intensity.")
    _, _, p = estimate(X, y, Z, domain)
    if base is not None:
        p = combine(base, p)
    return dict(prob=p.tolist(), source=len(X), target=len(Z), kind=kind)

