"""Select a fixed two-per-arm panel under uncertainty in the tracer profile."""
from functools import lru_cache
from itertools import combinations
from numbers import Real

import numpy as np

from . import panel, workflow
from .optics import InputError

__all__ = ["profiles", "select"]
_TIE = 1e-12


def profiles(lesions):
    """Return grade weights after each single-participant omission.

    Input records are the paired tracer measurements accepted by workflow.run.
    Subjects are omitted in ascending identifier order. Each omission gives
    two consecutive rows: probe and paired contrast. The grade range of each
    row is scaled to one. A constant row has no discriminatory power and
    contributes zero regret to every assignment.
    """
    if not isinstance(lesions, list):
        raise InputError("Supply a list of paired lesion measurements.")
    assay = workflow._profile(lesions)
    weights = np.stack([assay[k]["jack"] for k in ("probe", "contrast")], axis=1)
    weights = weights.reshape(-1, 4)
    weights -= weights.min(axis=1, keepdims=True)
    span = weights.max(axis=1, keepdims=True)
    # Midranks with equal grade means may differ by floating-point noise.
    return np.divide(weights, span, out=np.zeros_like(weights), where=span > _TIE)


@lru_cache(maxsize=9)
def _arms(n):
    """Index all disjoint arm pairs in (low1, low2, high1, high2) order."""
    pairs = np.asarray(list(combinations(range(n), 2)), dtype=np.intp)
    # Cache only public index patterns. Never cache specimen measurements.
    masks = (1 << pairs[:, 0]) | (1 << pairs[:, 1])
    lo, hi = np.nonzero((masks[:, None] & masks[None, :]) == 0)
    return pairs, lo, hi


def _matrix(values, label, minimum, maximum):
    try:
        if not isinstance(values, np.ndarray):
            # NumPy would otherwise coerce booleans in a mixed list to integers.
            if any(isinstance(x, (bool, np.bool_)) or not isinstance(x, Real)
                   for row in values for x in row):
                raise ValueError
        array = np.asarray(values)
        if (array.dtype.kind not in "iuf" or array.ndim != 2 or array.shape[1] != 4
                or not minimum <= len(array) <= maximum):
            raise ValueError
        array = array.astype(float, copy=False)
        if not np.isfinite(array).all() or array.min() < 0 or array.max() > 1:
            raise ValueError
        return array
    except (TypeError, ValueError, OverflowError):
        raise InputError(f"Supply {minimum} to {maximum} rows of four numbers "
                         f"in [0, 1] for {label}.") from None


def select(prob, profiles):
    """Minimise the worst loss of arm separation across the supplied profiles.

    Each of 4–12 rows of prob is one specimen's probability vector in grade
    order. For each profile, regret is the largest attainable upper-minus-
    lower arm mean difference minus the selected difference. Among panels
    within 1e-12 of the global minimum worst regret, choose the first
    zero-based index tuple in lexicographic order, lower arm first.
    """
    votes = _matrix(prob, "specimen probabilities", 4, 12)
    weights = _matrix(profiles, "grade profiles", 1, 2 * panel.LIMIT)
    totals = votes.sum(axis=1, keepdims=True)
    if np.any(np.abs(totals - 1.) > 1e-6):
        raise InputError("Each specimen's grade probabilities must sum to one.")
    scores = (votes / totals) @ weights.T
    pairs, lo, hi = _arms(len(scores))
    means = (scores[pairs[:, 0]] + scores[pairs[:, 1]]) * .5
    # Two lowest and two highest scores can always be chosen disjointly.
    optimum = means.max(axis=0) - means.min(axis=0)

    # A feasible first-profile optimum bounds the minimax solution from above.
    # First-profile loss alone bounds any candidate's worst loss from below.
    first_loss = optimum[0] - (means[hi, 0] - means[lo, 0])
    seed = int(first_loss.argmin())
    bound = np.max(optimum - (means[hi[seed]] - means[lo[seed]]))
    feasible = np.flatnonzero(first_loss <= bound + _TIE)
    loss = optimum - (means[hi[feasible]] - means[lo[feasible]])
    worst = loss.max(axis=1)
    chosen = int(np.argmax(worst <= worst.min() + _TIE))
    index = feasible[chosen]
    return dict(lower=pairs[lo[index]].tolist(), upper=pairs[hi[index]].tolist(),
                regret=float(worst[chosen]), regrets=loss[chosen].tolist())
