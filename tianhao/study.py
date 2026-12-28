"""Plan pair retention across independent tissue banks without using return values."""
from collections import defaultdict
from math import fsum, isfinite, log2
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


def _unit_values(rows, members):
    """Require both channels on every original field of a specimen."""
    values = {r["digest"]: log2(float(r["signal"]) / float(r["reference"]))
              for r in rows if r["signal"] is not None and r["reference"] is not None}
    return {key: fmean(values[d] for d in digests)
            for key, digests in members.items() if all(d in values for d in digests)}


def _readout(bank, original, chosen, before, after):
    # The updated tissue-sorted partners may differ from both sets of pairs.
    retained = set(map(tuple, original)).intersection(map(tuple, chosen))
    changes = []
    for lower, upper in sorted(retained):
        lo, hi = (bank, lower), (bank, upper)
        if lo in before and hi in before and lo in after and hi in after:
            changes.append((after[hi] - after[lo]) - (before[hi] - before[lo]))
    return dict(n=len(changes), delta=fmean(changes) if changes else None)


def compare(baseline, updated, allowances=(0.,)):
    """Run two complete designs and allocate a shared mean mismatch budget.

    Each allowance is an additional fraction (0..1) over the mean of the
    bank-specific optima. Banks carry equal weight. Counts follow sorted
    bank names. Each recommendation includes a bank-level readout of
    complete directed pairs retained from baseline. Observed pairings
    and the original bridge remain unchanged.
    """
    if not isinstance(allowances, (list, tuple)) or not 1 <= len(allowances) <= 64:
        raise InputError("Provide one to 64 allowances.")
    if any(type(v) not in (float, int) or not 0 <= v <= 1 or not isfinite(v)
           for v in allowances):
        raise InputError("Use additional mismatch fractions in [0, 1].")
    result = workflow.compare(baseline, updated)
    if len(result["updated"]) > 32:
        raise InputError("Use at most 32 banks for a joint design.")
    # workflow.compare has verified identical digest ownership in both states.
    tissue, members = defaultdict(list), defaultdict(list)
    for field in updated["fields"]:
        key = field["bank"], field["unit"]
        tissue[key].append(field["tissue"])
        members[key].append(field["digest"])
    plans = {}
    for bank, current in result["updated"].items():
        rows = [dict(lower=a, upper=b, lo=fmean(tissue[bank, a]), hi=fmean(tissue[bank, b]))
                for a, b in current["pairs"]]
        plans[bank] = continuity.solve(result["baseline"][bank]["pairs"], rows)
    result["plans"] = plans
    result["portfolio"] = [_allocate(plans, v) for v in allowances]
    # Finalise all assignments before using the channels for matched changes.
    before = _unit_values(baseline["returns"], members)
    after = _unit_values(updated["returns"], members)
    for choice in result["portfolio"]:
        choice["readout"] = {
            bank: _readout(bank, result["baseline"][bank]["pairs"], pairs, before, after)
            for bank, pairs in choice["pairs"].items()
        }
    return result


def analyse(baseline, updated, allowances):
    """Return only the per-bank frontiers and the choices in allowance order."""
    result = compare(baseline, updated, allowances)
    fronts = {bank: plan["frontier"] for bank, plan in result["plans"].items()}
    return dict(fronts=fronts, choices=result["portfolio"])
