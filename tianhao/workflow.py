"""Offline analysis of paired field returns from independent specimen banks.

The public functions accept in-memory data. Random blind keys remain local to
each analysis. Returned measurements are retrospective technical controls.
"""
from collections import defaultdict
import csv
import io
from numbers import Real
import re
from statistics import fmean, geometric_mean

import numpy as np

from . import optics, overlap, panel
from .optics import InputError

__all__ = ["measure", "run", "compare"]

_LESION = ("subject", "grade", "ratio", "reference")
_FIELD = ("bank", "unit", "digest", "grade", "prob", "tissue", "brown", "dab", "haem")
_RETURN = ("digest", "signal", "reference")


def measure(rgb, exclude, scale):
    """Return votes, tissue fraction and optical summaries for a masked RGB array.

    Use a uint8 RGB array from optics.rescale, zero-based excluded tiles in
    row-major order and scale 'field' or 'overview'. Keep the original digest.
    """
    if (not isinstance(rgb, np.ndarray) or rgb.dtype != np.uint8 or rgb.ndim != 3
            or rgb.shape[2] != 3 or any(n % optics.GRID or not 48 <= n <= optics.SIDE
                                        for n in rgb.shape[:2])):
        raise InputError("Use a rescaled RGB array with dimensions divisible by the tile grid.")
    if not isinstance(exclude, (list, tuple)):
        raise InputError("Supply a list of excluded tiles.")
    if not isinstance(scale, str) or scale not in ("field", "overview"):
        raise InputError("Expected field or overview scale.")
    features, info = optics.features(rgb, exclude)
    return dict(prob=optics.score(features, scale)["prob"], tissue=info["tissue"],
                brown=features["brown_area"], dab=features["dab_mean"],
                haem=features["haem_mean"])


def _csv(columns, rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def _record(row, columns, label):
    if not isinstance(row, dict) or set(row) != set(columns):
        raise InputError(f"Expected {label} with keys {', '.join(columns)}.")


def _code(value, label):
    if panel.text_id(value, label) != value:
        raise InputError(f"Remove leading or trailing spaces from {label}.")
    return value


def _digest(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
        raise InputError("Expected a lowercase original image fingerprint.")
    return value


def _number(x, lo=1e-12, hi=1e12):
    if not isinstance(x, Real) or isinstance(x, bool):
        raise InputError("Expected a numeric measurement.")
    return panel.number(x, lo, hi)


def _grade(value):
    if type(value) is not int or not 0 <= value <= 3:
        raise InputError("Expected an integer grade from 0 to 3.")


def _profile(rows):
    if not 1 <= len(rows) <= panel.LIMIT:
        raise InputError(f"Supply 1 to {panel.LIMIT} lesion measurements.")
    observations = []
    for row in rows:
        _record(row, _LESION, "a lesion")
        _grade(row["grade"])
        observations.append(dict(subject=_code(row["subject"], "Subject"), grade=row["grade"],
                                 ratio=_number(row["ratio"]), reference=_number(row["reference"])))
    return panel.assay(_csv(_LESION, observations))


def _fields(rows):
    banks = defaultdict(list)
    digests = set()
    for row in rows:
        _record(row, _FIELD, "a field")
        bank = _code(row["bank"], "Bank")
        unit = _code(row["unit"], "Specimen code")
        digest = _digest(row["digest"])
        if digest in digests:
            raise InputError("A field fingerprint appears more than once.")
        digests.add(digest)
        if len(banks[bank]) >= panel.LIMIT:
            raise InputError(f"Use at most {panel.LIMIT} fields per bank.")
        # Check annotations and summaries even for specimens subsequently excluded.
        _grade(row["grade"])
        _number(row["dab"], 0)
        _number(row["haem"], 0)
        votes = row["prob"]
        if not isinstance(votes, list) or len(votes) != 4:
            raise InputError("Expected four grade votes per field.")
        votes = [_number(p, 0, 1) for p in votes]
        panel.vector(votes)
        banks[bank].append(dict(unit=unit, digest=digest, prob=votes, alternative=votes,
                                tissue=_number(row["tissue"], 0, 1),
                                brown=_number(row["brown"], 0, 1)))
    if not banks:
        raise InputError("No fields supplied.")
    return banks, digests


def _returns(rows, digests):
    values = {}
    for row in rows:
        _record(row, _RETURN, "a return")
        digest = _digest(row["digest"])
        if digest not in digests or digest in values:
            raise InputError("Unknown or repeated return fingerprint.")
        a, b = row["signal"], row["reference"]
        if (a is None) != (b is None):
            raise InputError("Supply both channels or leave both blank.")
        values[digest] = None if a is None else (_number(a), _number(b))
    return values


def _sheet(key, members, values):
    for entry in key:
        readings = [values.get(d) for d in members[entry["unit"]]]
        if None in readings:
            signal = reference = None
        else:
            signal, reference = map(geometric_mean, zip(*readings))
        yield dict(token=entry["token"], position=entry["position"],
                   signal=signal, reference=reference)


def _bank(fields, prior_csv, profile, mode, values):
    if prior_csv:
        report = overlap.audit([r["digest"] for r in fields], prior_csv)
        hits = set(report["duplicates"])
        excluded = {r["unit"] for r in fields if r["digest"] in hits}
        fields = [r for r in fields if r["unit"] not in excluded]

    # Group original fields exactly once and reuse the design's member lists.
    plan = panel.design(fields, profile, 3, mode)
    selected = [c for c in plan["cases"] if c["arm"] != "reserve"]
    members = {c["unit"]: c["members"] for c in selected}
    stable = sorted(c["unit"] for c in selected if c["stability"] >= .9)
    key = panel.blind(plan)
    codes = {(c["pair"], c["arm"]): c["unit"] for c in key}
    sheet = _csv(("token", "position", "signal", "reference"), _sheet(key, members, values))
    decoded = panel.readback(key, sheet)
    pairs = [[codes[i, "lower"], codes[i, "upper"]] for i in range(1, 4)]
    effects = [r["difference"] for r in decoded["pairs"]]
    interaction = decoded["interaction"]
    return dict(pairs=pairs, stable=stable, effects=effects,
                complete=interaction["complete"], p=interaction["sign_p"])


def run(case):
    """Design three tissue-ordered pairs and decode technical returns per bank.

    A case contains mode ('probe' or 'contrast') and lists of fields, lesions,
    prior image digests and returns. Field grades are audit annotations only.
    A prior match excludes its whole specimen in its own bank. A missing record
    or two blank channels makes the corresponding specimen unavailable.
    """
    tables = ("fields", "prior", "lesions", "returns")
    _record(case, ("mode", *tables), "a case")
    if any(not isinstance(case[name], list) for name in tables):
        raise InputError("Fields, prior, lesions and returns must be lists.")
    mode = case["mode"]
    if not isinstance(mode, str) or mode not in ("probe", "contrast"):
        raise InputError("Expected a probe or contrast profile.")
    banks, digests = _fields(case["fields"])
    prior = [_digest(d) for d in case["prior"]]
    prior_csv = "sha256\n" + "\n".join(prior) if prior else None
    values = _returns(case["returns"], digests)
    profile = _profile(case["lesions"])
    return {bank: _bank(banks[bank], prior_csv, profile, mode, values) for bank in sorted(banks)}


def _roster(case):
    return {r["digest"]: (r["bank"], r["unit"]) for r in case["fields"]}


def _bridge(before, after):
    def effects(result):
        return {tuple(pair): value for pair, value in zip(result["pairs"], result["effects"])}

    a, b = effects(before), effects(after)
    lost = a.keys() - b.keys()
    lower, upper = map(set, zip(*b))
    swapped = sum(lo in lower and hi in upper for lo, hi in lost)
    changes = [b[pair] - value for pair, value in a.items()
               if value is not None and b.get(pair) is not None]
    return dict(lost=len(lost), swapped=swapped, delta=fmean(changes) if changes else None)


def compare(baseline_case, updated_case):
    """Compare the same bank roster and mode across two calls to run.

    Withhold specimens through prior. Count lost directed pairs and those
    whose members retained their original sides with new partners. Delta is
    the mean change over identical pairs complete in both states, or None.
    """
    baseline = run(baseline_case)
    updated = run(updated_case)
    if baseline_case["mode"] != updated_case["mode"]:
        raise InputError("Use the same profile mode in both states.")
    if _roster(baseline_case) != _roster(updated_case):
        raise InputError("Keep the original fields, banks and specimen codes in both states.")
    bridge = {bank: _bridge(result, updated[bank]) for bank, result in baseline.items()}
    return dict(baseline=baseline, updated=updated, bridge=bridge)
