# Following specimen pairs across analyses

A specimen can stay on the same side of a panel and acquire a different partner. Use **Pair continuity** in the browser to explore other matches before locking. In Python, `workflow.compare` reports what changed between two analyses and `continuity.solve` recommends a matching for a given tissue allowance.

These tools work offline. The examples use synthetic codes and readings. Keep real specimen codes, assignment keys and exported recommendations private.

## Compare two panels in the browser

1. Open **Panel**, choose a profile and set **1 to 10 pairs**. Select **Build panel**.
2. Under **Pair continuity**, select **Save snapshot**. Expand **Snapshot pairs** to see each original lower and upper code.
3. Change the profile, mask or eligible specimens. Keep the specimen codes consistent and build a panel with the same number of pairs.
4. Enter **Extra mismatch (percentage points)** and select **Compare pairs**. Start at zero. Entering `2` allows the mean absolute difference in tissue coverage to rise by at most two percentage points above the best achievable mean.
5. Compare **Original pairs eligible**, **Kept in current plan** and **Kept in recommendation**. A pair is eligible when both members remain on their original sides. The table shows which upper partner would change for each current lower specimen.

**Recommendation CSV** exports the suggested pairs with their specimen codes. The recommendation leaves the current plan unchanged. **Lock & blind** uses the current plan. Complete the comparison before locking.

The snapshot exists only in the current tab. Saving a project does not save the snapshot. Use **Clear snapshot** before choosing another starting panel.

## Run a three-pair analysis in Python

Follow [Run from source](../README.md#run-from-source) to set up Python. Run the examples from the source directory in the configured environment. No browser session is required.

This example creates seven specimens in one bank. One remains in reserve. A bank is an independent collection of specimens, so the same code may occur in several banks.

```python
from copy import deepcopy
from tianhao import workflow

lesions = [
    dict(subject=f"P{i}", grade=i // 2, ratio=i + 1, reference=8 - i)
    for i in range(8)
]
fields, returns = [], []
for i in range(1, 8):
    digest = f"{i:064x}"  # Synthetic identifier for this example only
    q = i / 8
    fields.append(dict(
        bank="A", unit=f"S{i}", digest=digest, grade=i // 2,
        prob=[1 - q, 0, 0, q], tissue=q, brown=0.2, dab=0.3, haem=0.1
    ))
    returns.append(dict(digest=digest, signal=2**i, reference=1))

case = dict(mode="probe", lesions=lesions, fields=fields,
            prior=[], returns=returns[::-1])
result = workflow.run(case)
print(result["A"]["pairs"])
print(result["A"]["effects"])
```

The pairs are `S1 → S5`, `S2 → S6` and `S3 → S7`. Each effect is 4 within floating-point precision. Reading order is immaterial because each return carries its original field fingerprint.

### Prepare the inputs

Use exactly the five case keys shown above. Each table is a Python list. The records in each table use the keys shown in the example.

| Case key | Contents |
| --- | --- |
| `mode` | `"probe"` uses the mean probe rank in each grade. `"contrast"` uses half the difference between probe and reference mean ranks plus 0.5. |
| `lesions` | One row per lesion with `subject`, integer `grade` from 0 to 3, `ratio` and `reference`. Repeated lesions of a subject must share one grade. The workflow averages each channel within subject before ranking. Include at least two subjects per grade and at most 600 rows. |
| `fields` | One row per original image. Use a unique lowercase 64-digit hexadecimal `digest` across all banks. Reuse the same `unit` within a bank for every field of a specimen. Each bank can contain up to 600 fields and must retain at least six specimens with measurable contrast. |
| `prior` | Up to 30,000 previously used digests. A match removes the entire specimen in its own bank. Repeated entries and unmatched digests are allowed. |
| `returns` | One row per measured field with `digest`, `signal` and `reference`. Omit a missed row or set both channels to `None`. Duplicate digests, unknown digests and half-filled rows raise an error. |

Use short, de-identified bank, specimen and subject codes of up to 48 characters. Ratios and measured channels must be numbers from `1e-12` to `1e12`. The workflow raises `tianhao.optics.InputError` for invalid records.

### Measure an original image

Use `optics.pixel_id` on the original rescaled RGB array. Keep that identifier when changing the mask. This example uses an image bundled with the software.

```python
from tianhao import optics, panel, workflow

path = panel.ASSETS / "examples" / "field-01.png"
rgb = optics.rescale(optics.load_image(path.read_bytes()))
digest = optics.pixel_id(rgb)
summary = workflow.measure(rgb, exclude=[0, 1], scale="field")
field = dict(bank="A", unit="S1", digest=digest, grade=1, **summary)
```

Choose `"field"` or `"overview"` for the acquisition scale. The excluded tiles are numbered 0 through 143 in row order on a 12 × 12 grid. Use `[]` to analyse the whole image.

The summary supplies `prob` (four votes in grade order 0 to 3), `tissue` (retained tissue divided by all pixels), `brown` (brown fraction within tissue), `dab` and `haem` (mean optical densities). Field grades are audit annotations. Selection uses the votes and the independent lesion profile. Pass the original rows so each specimen is grouped once and tied scores retain the original fingerprint ordering.

### Read the results

For each bank, `pairs` lists three directed lower and upper pairs in tissue order. `stable` lists selected codes that stayed on their original side in at least 90% of single-subject omissions. Their partner may have changed.

For each selected specimen, Tianhao takes separate geometric means of signal and reference over all member fields. One missed field makes the specimen unavailable. The workflow generates a temporary blinded key and decodes the paired readings locally. The browser's locked return sheet uses tokens, while this Python input uses field digests.

Each entry in `effects` corresponds to the pair at the same position. It equals `log2(upper signal / lower signal) − log2(upper reference / lower reference)`, or `None` for an incomplete pair. The `complete` count includes zeros. The two-sided exact sign probability `p` skips effects with absolute value at most `1e-12` and is `None` when no nonzero signs remain.

## Compare the same roster twice

Keep the mode and every original digest, bank and unit assignment unchanged. Update the optical measurements after a mask change, supply the relevant returns and use `prior` to withhold specimens. Continuing the first example, withhold S1.

```python
updated = deepcopy(case)
updated["prior"] = [case["fields"][0]["digest"]]
report = workflow.compare(case, updated)
print(report["bridge"]["A"])
# {'lost': 3, 'swapped': 2, 'delta': None}
```

The report includes both complete results under `baseline` and `updated`. The `bridge` compares directed pairs within each bank, even if their positions change.

- `lost` counts original pairs absent from the updated panel.
- `swapped` counts lost pairs whose two members still occupy their original sides.
- `delta` averages the updated effect minus the baseline effect over identical directed pairs with both readings complete. It is `None` if no pair qualifies.

Here all three original partnerships disappear. S2 and S3 stay on the lower side, each with a different upper partner. No original pair remains for estimating a change.

## Recommend partners in Python

`continuity.solve` works on one bank at a time. Supply equally sized panels of 1 to 10 pairs. Each specimen code may appear once per panel. The current rows give the codes and their mean tissue fractions, `lo` and `hi`. **Python uses fractions** for the allowance, so `0.02` corresponds to `2` in the browser.

```python
from tianhao import continuity

before = [["A", "C"], ["B", "D"]]
after = [
    dict(lower="A", upper="D", lo=0.30, hi=0.30),
    dict(lower="B", upper="C", lo=0.32, hi=0.32),
]
choice = continuity.solve(before, after, allowance=0.02)
print(choice["pairs"])   # [['A', 'C'], ['B', 'D']]
print(choice["intact"])  # 2
```

The current plan matches tissue exactly but keeps neither original pair. Restoring both costs two percentage points of mean mismatch. An allowance of zero would keep the current partners in this example.

The solver holds the lower order and both selected arms fixed. It finds the smallest mean absolute tissue difference for every attainable number of original pairs retained. Among options within the allowance above the overall minimum, it chooses the one retaining the most pairs. Ties within `1e-12` favour the earliest sequence of upper positions in the current input.

The result gives the recommended `pairs`, the number of original pairs still `eligible`, the count retained in the current plan (`baseline`) and the recommended count (`intact`). Compare `mismatch` with `minimum` and `extra` to see the cost. The `frontier` lists the best matching for each attainable count.

## Sharing a tissue budget across banks

Keep the original bank labels throughout. To consider several allowances at once, run

```python
from tianhao import study

result = study.compare(baseline, updated, [0.0, 0.005, 0.02])
for design in result["portfolio"]:
    print(design["counts"], design["mismatch"], design["pairs"])
```

This call runs the complete workflow for both states, then builds every bank's retention frontier in `plans`. For each additional allowance, in input order, `portfolio` maximises the total number of intact directed pairs across all banks. Mean mismatch is the equally weighted mean of the bank means. The cap is the mean of the bank minima plus the allowance, with a tolerance of 1e-12. An allowance of 0.005 adds half a percentage point across banks. Check the local costs too, since a shared allowance can concentrate changes within one bank.

For each total count the allocation step prefers the lowest summed cost and then the lexicographically first vector of counts in sorted bank order. The same specimen code can appear in different banks. Return values and missing channels have no influence on the recommendation. The observed designs, keys and readouts are unchanged. Use this option before locking a new design, and keep the original blind keys with their respective runs.

The joint interface accepts at most 32 banks and 64 allowances per call. Each bank in this workflow supplies three pairs. For two bespoke panels of one to ten pairs each, use `continuity.solve` directly.

### Reading retained comparisons

Each recommendation in `portfolio` now carries a `readout` entry for every bank. The selection step finishes before readout. A directed pair is eligible for change estimation if it matches a pair from the **original baseline**, even when its position in the panel has changed. The sorted update is a separate design and cannot serve as the historical reference.

For each specimen, use every field in its own bank. A missing channel record makes the specimen unavailable. The change for a complete pair is the updated upper-minus-lower contrast minus its baseline counterpart on the log2 signal-to-reference scale. Each bank reports the count `n` and the mean change `delta`. A bank without a complete shared pair reports zero and `None`. The calculation assumes comparable individual channel measurements across states.

Call `study.analyse(baseline, updated, allowances)` to obtain just the bank-specific alternatives (`fronts`) and the selected designs with their paired readouts (`choices`). Use `study.compare` when you also want both original designs and the record of lost partners.
