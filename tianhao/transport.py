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


# A feature group has one vote, even when it contains several correlated tails.
_VIEWS = (
    (1, 2, 5, 6, 7, 8),               # DAB optical density
    (41, 42, 43, 44, 45, 46, 72),     # extent and hot fraction
    (48, 49, 52, 53, 54, 55),        # regional burden
    (74, 75, 73),                     # boundary and spatial variation
    (25, 29, 30, 31, 32, 64, 69, 70), # colour contrast
    (17, 21, 22, 23, 47, 56, 60, 61) # DAB share
)


def _channels(a, b, labels, groups):
    """Select measures separating categories consistently across sources."""
    strength, effects = [], []
    for g in np.unique(groups):
        ix = groups == g
        if ix.sum() < 8:
            continue
        v, h = a[ix], labels[ix]
        counts = h.sum(0)
        local = (h.T @ v) / np.maximum(counts[:, None], 1.)
        effect = (local - v.mean(0)) * np.sqrt(counts[:, None])
        effects.append(effect / np.maximum(np.linalg.norm(effect, axis=0), 1e-12))
        between = np.sum(effect**2, axis=0)
        total = np.sum((v - v.mean(0))**2, axis=0)
        strength.append(between / (total + .25))
    if not strength:
        return None
    # Shrink a strong source-specific association towards the weaker domains.
    stable = np.maximum(0., np.mean(strength, axis=0) - .5*np.std(strength, axis=0))
    agreement = np.linalg.norm(np.mean(effects, axis=0), axis=0)
    stable *= agreement
    weights = np.zeros(78)
    for view in _VIEWS:
        j = list(view)
        w = stable[j]**2
        weights[j] = w * stable[j].max() / max(w.sum(), 1e-12)
    if weights.sum() < 1e-8:
        return None
    weights /= weights.sum()
    return a @ weights, b @ weights, weights


def _smooth(u, v, labels, groups, bandwidth):
    """Equalise the total mass of well represented sources."""
    _, code, size = np.unique(groups, return_inverse=True, return_counts=True)
    mass = 1. / np.maximum(12., size[code])
    mass /= mass.mean()
    prior = (mass @ labels) / mass.sum()
    out = []
    for i in range(0, len(v), 256):
        weights = np.exp(-.5*((v[i:i+256, None] - u) / bandwidth)**2) * mass
        out.append((weights @ labels + prior) / (weights.sum(axis=1, keepdims=True) + 1.))
    return np.vstack(out)


def _ordinal(a, b, ax, az, labels, groups, w, previous):
    """Estimate three local grade boundaries on two reference scales.

    a and b are within-source and within-batch midranks. ax and az use
    the pooled training reference. No target outcomes enter either scale.
    """
    # Small or repeated batches cannot establish reliable quartiles.
    if (len(b) < 24 or labels.sum(axis=0).min() < 2
            or len(np.unique(b[:, w > 0], axis=0)) < 24):
        return previous

    effects, centres, anchors, priors = [], [], [], []
    for g in np.unique(groups):
        ix = groups == g
        if ix.sum() < 8:
            continue
        h = labels[ix]
        count = h.sum(0)
        if count.min() < 2:
            continue
        local = a[ix]
        mu = (h.T @ local) / count[:, None]
        ref = (h.T @ ax[ix]) / count[:, None]
        var = np.maximum(0., (h.T @ (local**2)) / count[:, None] - mu**2)
        effects.append(np.diff(mu, axis=0) / np.sqrt(var[1:] + var[:-1] + .02))
        centres.append((mu[1:] + mu[:-1]) * .5)
        anchors.append((ref[1:] + ref[:-1]) * .5)
        priors.append(count / len(h))
    if not effects:
        return previous

    # Prefer channels with ordered, reproducible changes at each boundary.
    effect = np.mean(effects, axis=0)
    direction = np.sign(effect.sum(axis=0))
    strength = w * np.maximum(0., direction * effect - .5*np.std(effects, axis=0))
    total = strength.sum(axis=1, keepdims=True)
    if total.min() < .05:
        return previous
    axis = (strength / total) * direction

    # A contracted target range can inflate weak changes into whole grades.
    # Anchor those batches on the pooled scale, except where that scale clips.
    def iqr(v):
        lo, hi = np.quantile(v, [.25, .75], method="averaged_inverted_cdf")
        return hi - lo

    train = ax @ w
    incoming = az @ w
    contraction = np.clip(1. - iqr(incoming) / max(iqr(train), 1.e-8), 0., 1.)
    edge = np.clip(1. - np.minimum(incoming, 1. - incoming) / .02, 0., 1.)
    guard = np.clip(1. - 4.*edge.mean(), 0., 1.)
    anchor = contraction**2 * guard
    # Use endpoint evidence locally, but never pin an entire shifted batch.
    local = anchor + (1. - anchor) * edge * min(1., 2.*(1. - edge.mean()))
    observed = ((1. - local[:, None])*b + local[:, None]*az) @ axis.T
    # Damp the displacement of rank cutoffs due to unequal training counts.
    prior = np.cumsum(np.mean(priors, axis=0))[:3]
    offset = np.clip(.5*(np.arange(1, 4)/4. - prior), -.05, .05)
    centre = np.sum(axis * np.mean(centres, axis=0), axis=1) + guard*offset
    pooled = np.sum(axis * np.mean(anchors, axis=0), axis=1)
    cuts = (1. - anchor)*centre + anchor*pooled
    # Monotone rearrangement prevents crossing cumulative probabilities.
    cdf = 1. / (1. + np.exp(np.clip((observed - cuts) / .035, -40., 40.)))
    ordinal = np.diff(np.sort(cdf, axis=1), axis=1, prepend=0., append=1.)
    # Limit the influence of the boundaries when any grade accounts for
    # less than half of its equal-share frequency in the source labels.
    mix = .8 * min(1., 8.*labels.mean(axis=0).min())
    return mix*ordinal + (1. - mix)*previous


def generalize_13(X, y, Z, domain=None):
    """Return the version 1.3 optical consensus for paired comparisons."""
    return _fit(X, y, Z, domain, ordinal=False)


def generalize(X, y, Z, domain=None):
    """Optical consensus with ordinal refinement for four-grade inputs."""
    return _fit(X, y, Z, domain, ordinal=True)


def _fit(X, y, Z, domain, ordinal):
    """Source and batch ranks, source-stable stain channels and local voting.

    Domain codes refer to labelled sources. Incoming specimens form a single
    unlabelled batch. No source data or fitted weights persist between calls.
    """
    source, relative, previous = estimate(X, y, Z, domain)
    if len(Z) < 4:
        return source
    x = np.asarray(X, float)
    z = np.asarray(Z, float)
    labels = np.eye(4)[np.asarray(y, dtype=int)]
    groups = np.zeros(len(x), int) if domain is None else np.asarray(domain, int)
    a = _ranks(x, x)
    b = _ranks(z, z)
    for g in np.unique(groups):
        ix = groups == g
        if ix.sum() >= 4:
            a[ix] = _ranks(x[ix], x[ix])
    channels = _channels(a, b, labels, groups)
    if channels is None:
        return previous
    u, v, w = channels
    curve = _smooth(u, v, labels, groups, .055)
    # Neighbours must agree on stain extent and local structure.
    weighted = np.sqrt(w * x.shape[1])
    morphology = _kernel(a * weighted, b * weighted, labels)
    p = .15 * source + .15 * relative + .35 * curve + .35 * morphology
    # A narrow absolute range should not be stretched into all four grades.
    ax, az = _ranks(x, x), _ranks(z, x)
    raw = ax @ w
    incoming = az @ w
    span = np.std(incoming) / max(np.std(raw), 1.e-8)
    overlap = np.clip(1. - 2. * abs(incoming.mean() - raw.mean()), 0., 1.)
    compression = float(np.clip(1. - span, 0., .7) * overlap)
    if compression > 0.:
        anchor = _smooth(raw, incoming, labels, groups, .05)
        # Temper category support by overlap with the training distribution.
        support = (anchor.mean(0) + .01) / (labels.mean(0) + .01)
        p *= support ** (2. * compression)
        p /= p.sum(axis=1, keepdims=True)
        p = (1. - compression) * p + compression * source
    p[:, labels.sum(axis=0) == 0] = 0.
    p = p / p.sum(axis=1, keepdims=True)
    return _ordinal(a, b, ax, az, labels, groups, w, p) if ordinal else p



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
    p = generalize(X, y, Z, domain)
    if base is not None:
        p = combine(base, p)
    return dict(prob=p.tolist(), source=len(X), target=len(Z), kind=kind)

