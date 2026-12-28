"""Retain directed specimen pairs subject to a tissue mismatch allowance."""
from numbers import Real

from .optics import InputError


_TOL = 1e-12


def _fraction(value, label):
    if isinstance(value, bool) or not isinstance(value, Real) or not 0 <= value <= 1:
        raise InputError(f"{label} must be a finite number between 0 and 1.")
    return float(value)


def _check_codes(pairs):
    seen = set()
    for pair in pairs:
        if not isinstance(pair, list) or len(pair) != 2:
            raise InputError("Each original pair needs a lower and an upper code.")
        for code in pair:
            if not isinstance(code, str) or not code.strip() or code in seen:
                raise InputError("Use distinct, nonempty specimen codes within each panel.")
            seen.add(code)


def solve(before, after, allowance=0.0):
    """Minimize mean absolute tissue mismatch for every attainable intact count.

    Keep the current lower order. Among assignments within 1e-12 of each
    minimum, prefer the lexicographically first sequence of current upper
    indices. The allowance is additive in units of tissue fraction.
    """
    if (not isinstance(before, list) or not isinstance(after, list)
            or len(before) != len(after) or not 1 <= len(before) <= 10):
        raise InputError("Provide two panels of equal size, with 1 to 10 pairs each.")
    allowance = _fraction(allowance, "Allowance")
    _check_codes(before)
    for row in after:
        if not isinstance(row, dict) or not {"lower", "upper", "lo", "hi"} <= row.keys():
            raise InputError("Each current pair needs lower, upper, lo and hi.")
    lower = [row["lower"] for row in after]
    upper = [row["upper"] for row in after]
    _check_codes([[a, b] for a, b in zip(lower, upper)])
    lo = [_fraction(row["lo"], "Lower tissue fraction") for row in after]
    hi = [_fraction(row["hi"], "Upper tissue fraction") for row in after]
    original = set(map(tuple, before))
    keep = [[(a, b) in original for b in upper] for a in lower]
    n = len(after)
    # Binary fractions share a power-of-two denominator. Integer sums
    # keep tie decisions independent of the order of addition.
    gaps = [[abs(x - y).as_integer_ratio() for y in hi] for x in lo]
    scale = max(d for row in gaps for _, d in row)
    cost = [[p * (scale // d) for p, d in row] for row in gaps]
    divisor = n * scale

    # best[mask][k] is the least total mismatch for the remaining lower
    # rows, using exactly the upper indices in mask and retaining k pairs.
    best = [{0: 0}]
    for mask in range(1, 1 << n):
        i = n - mask.bit_count()
        minima = {}
        for j in range(n):
            if mask & (1 << j):
                for k, tail in best[mask ^ (1 << j)].items():
                    count = k + keep[i][j]
                    total = cost[i][j] + tail
                    if count not in minima or total < minima[count]:
                        minima[count] = total
        best.append(minima)

    frontier = []
    for count, total in sorted(best[-1].items()):
        # Apply the tie tolerance once to the full mean. Rounding each
        # subproblem independently could accumulate several near ties.
        mask, remaining = (1 << n) - 1, count
        pairs, spent = [], 0
        limit = total / divisor + _TOL
        for i in range(n):
            for j in range(n):
                bit = 1 << j
                if not mask & bit:
                    continue
                k = remaining - keep[i][j]
                tail = best[mask ^ bit].get(k)
                if tail is not None and (spent + cost[i][j] + tail) / divisor <= limit:
                    pairs.append([lower[i], upper[j]])
                    spent += cost[i][j]
                    mask ^= bit
                    remaining = k
                    break
        frontier.append(dict(intact=count, mismatch=spent / divisor, pairs=pairs))

    minimum = min(best[-1].values()) / divisor
    chosen = max((r for r in frontier if r["mismatch"] <= minimum + allowance + _TOL),
                 key=lambda r: r["intact"])
    return dict(pairs=[pair.copy() for pair in chosen["pairs"]], intact=chosen["intact"],
                eligible=sum(a in lower and b in upper for a, b in original),
                baseline=sum(keep[i][i] for i in range(n)), mismatch=chosen["mismatch"],
                minimum=minimum, extra=max(0.0, chosen["mismatch"] - minimum), frontier=frontier)
