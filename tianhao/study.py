"""Plan pair retention across independent tissue banks without using return values."""
from collections import defaultdict
from math import fsum, isfinite
from statistics import fmean

from . import continuity, workflow
from .optics import InputError


def _allocate(plans, allowance):
    # For each attainable total, only the cheapest prefix is needed.
    # Retain ordered counts as a deterministic secondary key.
    best = {0: (0., (), ())}
    for bank in sorted(plans):
        next_best = {}
        for n, (_, counts, costs) in best.items():
            for row in plans[bank]["frontier"]:
                k = row["intact"]
                seq = costs + (row["mismatch"],)
                cand = (fsum(seq), counts + (k,), seq)
                if n+k not in next_best or cand < next_best[n+k]:
                    next_best[n+k] = cand
        best = next_best
    minimum = fmean(p["minimum"] for p in plans.values())
    n = max(k for k, v in best.items() if v[0]/len(plans) <= minimum+allowance+1e-12)
    total, counts, _ = best[n]
    chosen = {}
    for bank, k in zip(sorted(plans), counts):
        row = next(r for r in plans[bank]["frontier"] if r["intact"] == k)
        chosen[bank] = [pair.copy() for pair in row["pairs"]]
    return dict(intact=n, mismatch=total/len(plans), counts=list(counts), pairs=chosen)


def compare(baseline, updated, allowances=(0.,)):
    """Run two complete designs and allocate a shared mean mismatch budget.

    Each allowance is an additional fraction (0..1) over the mean of the
    bank-specific optima. Banks carry equal weight. Counts follow sorted
    bank names. Recommendations do not change any observed pairing.
    """
    if not isinstance(allowances, (list, tuple)) or not 1 <= len(allowances) <= 64:
        raise InputError("Provide one to 64 allowances.")
    if any(type(v) not in (float, int) or not 0 <= v <= 1 or not isfinite(v)
           for v in allowances):
        raise InputError("Use additional mismatch fractions in [0, 1].")
    result = workflow.compare(baseline, updated)
    if len(result["updated"]) > 32:
        raise InputError("Use at most 32 banks for a joint design.")
    tissue = defaultdict(list)
    for field in updated["fields"]:
        tissue[field["bank"], field["unit"]].append(field["tissue"])
    plans = {}
    for bank, current in result["updated"].items():
        rows = [dict(lower=a, upper=b, lo=fmean(tissue[bank, a]), hi=fmean(tissue[bank, b]))
                for a, b in current["pairs"]]
        plans[bank] = continuity.solve(result["baseline"][bank]["pairs"], rows)
    result["plans"] = plans
    result["portfolio"] = [_allocate(plans, v) for v in allowances]
    return result
