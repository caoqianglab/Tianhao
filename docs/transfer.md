# Transferring stain measurements and reserving a tracer panel

**Transfer study** estimates four class probabilities for each specimen in a new image batch. A breast laboratory can use these probabilities to reserve four controls that maintain separation across several plausible tracer profiles. The two calculations can run independently. A laboratory with its own grade probabilities can start with the panel calculation.

## Use the desktop application

1. Open **Panel** and select **Transfer study**.
2. Download **Transfer schema** for optical measurements or **Panel schema** for a tracer panel. Each download describes the input fields. The transfer schema also lists the exact optical column names in `x-optical-columns`.
3. Choose a UTF-8 JSON file under **Study file**. Supply one input object conforming to the chosen schema. Select **Run study**.
4. Select **Result JSON** to save the full result before closing the dialog. **Predictions CSV** provides one row per target specimen. The preview shows at most eight specimens. The downloaded file preserves the order of all target rows.

The study runs locally and leaves the current panel and its blind key unchanged. Keep a separate row map linking de-identified specimens to their matrix positions. The row map is particularly useful when reserving a subset of a larger batch.

## Calibrate incoming images

Open **Panel → Transfer study → Device calibration**. This route starts with breast H–DAB images from a single acquisition setting. Choose the batch, mode and observation unit before examining any target grades. Keep files from different devices or channel conventions separate. When changing equipment, check the result against a control slide with known colour order.

1. Select one de-identified file per observation. A single PNG or JPEG supplies one field. For a matched stack, use one TIFF with up to 16 equal-sized RGB planes. Each plane must be at least 64 pixels on each side, at most 32 megapixels, with aspect ratio up to 10:1. Each stack can contain up to 64 megapixels altogether. The desktop accepts up to 3,000 files and 6,500 planes, with limits of 24 MiB per file and 256 MiB including framing per batch.
2. Choose a channel mode and select **Calibrate batch**. The application displays the applied order, strength of the colour evidence, optical density gain and number of retained files. Inspect flags and reconcile the displayed file order with the local study key. An image that fails to decode stops the import. A valid image without eligible tissue remains in the report with its reason for exclusion.
3. Save **Report JSON** for per-plane checks, pixel digests and both optical matrices. **Optical CSV** carries one row per original file with raw and corrected columns. File names stay in the browser. Keep the mapping separately. File and target indices start at zero. Plane numbers start at one.
4. For grade estimation download **Source schema** and then choose a **Source JSON** containing `X`, `y` and optional `domain`, using the definitions below. Omit `Z` because the retained corrected measurements supply it. The optional `kind` is `"breast"`. If you include `base`, supply one vector per original file in the displayed order. Tianhao selects the same retained indices from both matrices.
5. Select **Run transfer**. The JSON result contains the full calibration report alongside the grade probabilities. The last column of **Predictions CSV** gives the original file index for every estimate. Save these results before closing the dialog or changing the images or mode. The current panel and blind key remain unchanged.

| Mode | Channel handling | Optical density |
|---|---|---|
| Auto | Use the batch vote. Preserve stored order with ambiguous evidence. | Adjust when both channel evidence and stain variation support correction. |
| RGB | Keep the decoded channels in order. | Apply the density rule. |
| BGR | Exchange red and blue. | Apply the density rule. |
| Raw | Keep the decoded channels in order. | Use unit gain. |

**Reading the vote.** For each eligible tissue pixel, let r, g and b denote channel optical densities divided by their sum. The pixel vote is `((g−b)² − (g−r)²) / (0.02 + (g−b)² + (g−r)²)`. The score averages over tissue and then over eligible planes, giving each observation one vote. The sign of the batch median determines the proposed order. Auto requires at least four eligible files, absolute median score of at least 0.04 and agreement of at least 60%. The displayed strength combines sample count, score magnitude and agreement. It describes the optical evidence for the vote. It cannot quantify the chance of a correct HER2 grade.

**Reading the gain.** Shallow stain density and sufficient between-file variation in chromaticity can raise the optical density gain up to threefold. The density level is the batch median of file-level means of the 95th percentile of total optical density. Chromatic variation is the interquartile range of file-level mean b−r. The adjustment operates on reduced analysis pixels. It leaves the original files untouched. Quality eligibility is established once on stored pixels. If an adjusted plane loses usable tissue, its original measurement is retained and flagged. The matrices `raw` and `corrected` therefore share the exact same row and plane selection.

For Python analyses, pass an ordered collection of encoded files, or arrays of unsigned 8-bit pixels with dimensions `height × width × 3` or `planes × height × width × 3`. The following function returns the complete calibration record and the corresponding transfer estimates. For calibration alone, call `device.prepare(images, mode="auto")`.

```python
from pathlib import Path
from tianhao import device

def calibrated_transfer(paths, X, y, domain=None, base=None):
    images = [Path(path).read_bytes() for path in paths]
    return device.analyse(X, y, images, base=base, domain=domain, mode="auto")
```

## Define the labelled source and the target batch

Choose the label scale before preparing the matrices.

| `kind` | Columns 0, 1, 2, 3 in each probability row | Intended use |
|---|---|---|
| `breast` | HER2 IHC grades 0, 1+, 2+, 3+ | Grade estimation and tracer panel design |
| `atlas` | Negative, weak, moderate, strong | Tumour staining intensity across batches or antibodies |

The two scales describe different observations. Keep their training sets and interpretations separate. Only breast grade probabilities have a corresponding grade position in the tracer calculation.

| Field | Required content |
|---|---|
| `X` | 12–2,500 labelled source specimens, 78 numeric measurements per row |
| `y` | One integer category from 0 to 3 per source row, with at least two represented categories |
| `Z` | 1–3,000 unlabelled target specimens with the same measurements in the same order |
| `kind` | `"breast"` or `"atlas"` |
| `domain` | Optional nonnegative integer group code per source row, for example a code for each contributing laboratory |
| `base` | Optional initial probabilities from a separate predictor, four numbers per target row in `Z` order |

Use finite measurements and omit additional columns, including identifiers. Each probability vector must be nonnegative and sum to one within 10⁻⁶. Aggregate fields belonging to the same specimen within the same stain and archive before constructing the matrices. Give every field equal weight in each of the 78 column means. For transfer evaluations, keep all records from a participant on the same side of the split, including records made with other antibodies.

### Optical column order

The following table uses zero-based indices. Each eight-column block uses the suffixes `mean`, `sd`, `p10`, `p50`, `p75`, `p90`, `p95`, `p99` in that order. Join a prefix and suffix with an underscore, as in `dab_p90`. The standard deviation uses the population denominator.

| Indices | Measurement or block prefix |
|---|---|
| 0 | `tissue` |
| 1–8 | `dab` |
| 9–16 | `haem` |
| 17–24 | `share` |
| 25–32 | `brown` |
| 33–40 | `density` |
| 41–45 | `above_0.05`, `above_0.1`, `above_0.2`, `above_0.4`, `above_0.65` |
| 46–47 | `brown_area`, `relative_dab` |
| 48–55 | `field_dab` |
| 56–63 | `field_share` |
| 64–71 | `field_brown` |
| 72–73 | `field_hot`, `field_spread` |
| 74–77 | `dab_edge`, `dab_edge90`, `haem_edge`, `haem_edge90` |

The first five blocks describe tissue pixels. The three field blocks describe local DAB means, local DAB shares and local brown area fractions in eligible tiles. The final four entries measure absolute differences between adjacent tissue pixels. See [Methods](methods.md) for stain processing.

### Construct a specimen row from images

With a source installation, pass the downloaded transfer schema and the paths to the specimen's H–DAB fields to this function. It uses the same image reduction and optical measurements as the desktop application. Each measurement is requested by name, so a change in dictionary order cannot shift the columns.

```python
from pathlib import Path
import numpy as np
from tianhao import optics

def specimen_row(paths, schema):
    keys = schema["x-optical-columns"]
    if len(keys) != 78 or len(set(keys)) != 78:
        raise ValueError("Check the optical schema.")
    fields = []
    for path in paths:
        image = optics.load_image(Path(path).read_bytes())
        measurements, info = optics.features(optics.rescale(image))
        values = dict(measurements, tissue=info["tissue"])
        fields.append([values[key] for key in keys])
    if not fields:
        raise ValueError("Supply at least one field.")
    return np.mean(fields, axis=0).tolist()
```

## Run both calculations in Python

Run the following examples in sequence from the source directory. The generated numbers are synthetic and illustrate data shapes. The JSON strings can be saved as UTF-8 files for the desktop application.

### Estimate target probabilities

```python
import json
import numpy as np
from tianhao import transport

rng = np.random.default_rng(123)
study = {
    "X": rng.uniform(size=(24, 78)).tolist(),
    "y": [0, 1, 2, 3] * 6,
    "Z": rng.uniform(size=(8, 78)).tolist(),
    "domain": [0] * 12 + [1] * 12,
    "kind": "breast",
}
transfer_json = json.dumps(study, allow_nan=False)
native = transport.analyse(**study)
assert native["source"] == 24 and native["target"] == 8

base = rng.dirichlet(np.ones(4), size=8).tolist()
with_base = dict(study, base=base)
blend_json = json.dumps(with_base, allow_nan=False)
blended = transport.analyse(**with_base)
np.testing.assert_allclose(
    blended["prob"], (np.asarray(base) + np.asarray(native["prob"])) / 2
)
```

The result contains `source` and `target` row counts, the chosen `kind` and a `prob` matrix. Preserve the original predictor's output when comparing the native estimate and the 50:50 blend. An external predictor must use the same row order and class conventions.

### Read the grade margin

The preview uses the largest unrounded probability and resolves exact ties in column order. **Predictions CSV** gives the zero-based target index, label scale, four probabilities as fractions and the leading class. For breast grades the final column, `margin_2plus_pp`, is

`100 × (p[2] − max(p[0], p[1], p[3]))`.

For example, probabilities of 0.04, 0.37, 0.40 and 0.19 put 2+ ahead of 1+ by 3 percentage points. A negative margin means another grade has greater support. A zero margin means that 2+ ties for the lead. Use the unrounded CSV values to examine close decisions. The margin describes the supplied evidence and carries no clinical threshold. Atlas exports retain the four intensity labels and omit the breast-specific margin.

### Reserve two specimens per arm

Supply 4–12 breast probability rows and 8–600 lesion records. Each record has a de-identified subject code, an integer grade, a positive probe ratio and a positive reference ratio from the same lesion. Each grade needs at least two distinct participants so that all four grades remain represented after an omission. Every lesion from a participant must carry the same subject code and grade.

```python
from tianhao import robust

lesions = [
    {"subject": f"S{i:02d}", "grade": i // 2,
     "ratio": 1.1 + 0.2 * i, "reference": 1.4 + 0.1 * (i % 3)}
    for i in range(8)
]
request = {"prob": blended["prob"], "lesions": lesions}
panel_json = json.dumps(request, allow_nan=False)
weights = robust.profiles(lesions)
panel = robust.select(request["prob"], weights)
assert len(panel["regrets"]) == 16
assert len(set(panel["lower"] + panel["upper"])) == 4
print(json.dumps(panel, indent=2, allow_nan=False))
```

The arrays `lower` and `upper` each contain two **zero-based indices into the submitted probability rows**. If the panel input is a subset of the original target batch, map those indices through the subset first. The output reserves arms. Pairing individual controls and issuing blind codes are separate steps.

## How the estimates are obtained

Since version 1.4.0, `transport.analyse` runs `transport.generalize(X, y, Z, domain)` before the optional equal-weight blend. The estimator uses the arrays supplied at run time. Preserve the target batch and its ordering when comparing versions.

```python
inputs = [study[key] for key in ("X", "y", "Z", "domain")]
current = transport.generalize(*inputs)
previous = transport.generalize_13(*inputs)
np.testing.assert_allclose(current, native["prob"])
previous_blend = transport.combine(base, previous)
current_blend = transport.combine(base, current)
```

### Adjacent grade boundaries in version 1.4.0

Each boundary compares one pair of neighbouring categories. The two boundaries around 2+ carry separate weights. A feature can distinguish 1+ from 2+ even if it contributes little to distinguishing 2+ from 3+.

1. Start with the six optical feature families described below. Within each source with at least two observations per grade, compute adjacent mean differences in feature ranks. Divide each difference by the square root of the sum of the two within-grade variances plus 0.02.
2. Orient each feature by the sign of its summed mean differences. For each boundary, subtract half the between-source standard deviation from the oriented mean effect and truncate at zero. Multiply by the optical consensus weights. Normalise separately for each boundary, restoring the sign when projecting ranks.
3. Use the midpoint of adjacent grade means as the boundary on each scale. An adjustment of half the difference between equally spaced cumulative fractions and observed source fractions, limited to ±0.05, tempers uneven training counts on the within-source scale.
4. Compute the ratio of target to source interquartile range on the pooled stain index. Squaring the positive part of one minus this ratio increases the weight of pooled reference ranks for a narrow target range. The correction recedes when many target rows reach the extreme 2% of the pooled scale. Individual extremes retain local support from the pooled reference.
5. Convert each signed distance from its boundary into a cumulative probability with a logistic scale of 0.035. Sort the three cumulative probabilities within each row before taking successive differences from 0 to 1. The ordinal estimate supplies a fraction `0.8 × min(1, 8f)` of the native prediction, where `f` is the least frequent grade’s share of the labelled rows. The optical consensus supplies the remainder. Thus a rare grade reduces the influence of the ordinal component below its 80% ceiling. Any external blend follows this step.

The ordinal calculation requires 24 distinct target profiles on the weighted features, a contributing source with at least two examples of each grade, and a total feature strength of at least 0.05 at every boundary. Other inputs retain the version 1.3.0 prediction. This includes binary reference studies and the eight-row schema example above.

The following synthetic example supplies a full range of ranks on 32 distinct target rows. It exercises all three boundaries and calculates the signed margin directly.

```python
x = np.repeat(((np.arange(64) + 0.5) / 64)[:, None], 78, axis=1)
y = np.repeat(np.arange(4), 16)
z = x[::2]
probs = transport.generalize(x, y, z)
margin_pp = 100 * (probs[:, 2] - probs[:, [0, 1, 3]].max(axis=1))
assert probs.shape == (32, 4)
assert np.any(margin_pp > 0) and np.any(margin_pp < 0)
```

### Multi-domain optical consensus in version 1.3.0

The estimator ranks each measurement inside its own source and the incoming batch. Within each source with at least eight observations it computes the fraction of variability explained by category, with 0.25 added to the variance denominator. It subtracts half the between-source standard deviation from the mean association, truncates at zero and reduces the weight when category effects disagree in direction. Six groups describe optical density, extent, regional burden, boundaries, colour contrast and stain share. Within each group, squared associations distribute the weight of its strongest measure. The weights are normalised across groups.

A Gaussian smoother (bandwidth 0.055) predicts grades along this stain index. Each training observation receives weight inversely proportional to the size of its source, with a lower size bound of 12. A second kernel models the spatial and stain features jointly after weighting their ranks. Both predictors receive 35% weight. The source-scale and batch estimates described below each receive 15%.

A batch covering a narrow interval of the original stain range may lack entire grades. Let c equal one minus the ratio of incoming to training standard deviations on the pooled stain scale, clipped to [0, 0.7] and multiplied by one minus twice the absolute mean difference, clipped to [0, 1]. On this scale a second smoother (bandwidth 0.05) estimates the mean support for each category. Probabilities are multiplied by the support-to-training-frequency ratio raised to 2c, with 0.01 added to numerator and denominator. After normalisation the estimator gives the original source-scale estimate weight c. Categories absent from training receive zero mass. Batches with fewer than four rows use the source scale. When there is no informative channel the previous estimator supplies the prediction.

The input unit should match the reference grade. If several fields share one slide label, aggregate measurements using the slide index before transfer. Keep fields separate for local references. Choose the batch before analysis. Population enrichment can alter empirical ranks.

### Reference estimators retained from version 1.2.0

The source calculation expresses each column as a relative midrank against the labelled source. The second calculation ranks the target within its own batch and the source within each supplied domain containing at least four rows. Smaller source domains keep the pooled source ranks. Without domain codes, all source rows form one group.

Both calculations fit regularised kernel regression to centred category indicators. The distance averages two mean squared distances, one over all 78 columns and one over a chromogen-sensitive subset. The kernel averages `exp(−2d)` and `exp(−10d)` for distance `d`, with 0.15 added to the training diagonal. The fitted values are projected onto the probability simplex.

The within-batch estimate combines the kernel probabilities (70%) with a smoothed estimate based on stain ordering (30%). The native probabilities combine the source calculation (40%) and the within-batch estimate (60%). With fewer than four target specimens, the source calculation alone supplies the native estimate. In Python, `transport.estimate(X, y, Z, domain)` returns the source, within-batch and native matrices in this order.

Target ranks depend on the other specimens in the batch. Fix the batch before comparing analyses, and record any change in membership. To evaluate predictions, keep target labels aside until both sets of probabilities have been saved. Compare the same labelled target rows under each method.

## How the tracer panel is chosen

The calculation first averages lesion ratios within each participant for each channel. It then omits one participant at a time, recomputes relative midranks in each channel and averages those ranks by grade. Each omission supplies a probe profile and a paired contrast profile. If the two grade means are `p` and `r`, the corresponding contrast weight is `0.5 + (p − r) / 2`. Each four-grade profile is separately scaled to span zero to one. An effectively constant profile contributes zero regret.

For each profile, a specimen's score is the probability-weighted mean of the four grade weights. Panel separation is the upper arm mean score minus the lower arm mean score. Regret is the difference between the largest attainable separation for that profile and the separation of the proposed panel. Tianhao chooses the disjoint two-per-arm assignment with the smallest worst regret. Among assignments within 10⁻¹² of the minimum it takes the lexicographically first index tuple, lower arm first.

The scalar `regret` is the largest predicted loss. The vector `regrets` lists losses in ascending omitted subject code order, each probe result followed by the paired contrast. These quantities describe the stability of a design under alternative grade weights. Measuring peptide uptake in the selected specimens requires separate observations.

## Local endpoints

The image batch travels to `POST /api/device?mode=auto` as a binary stream. A four-byte unsigned big-endian integer gives the file count. Each file begins with a four-byte length in the same encoding, followed by the encoded image. The other channel modes use `rgb`, `bgr` and `raw`. The route requires the same local session header as the JSON endpoints.

The desktop dialog sends the study object to `POST /api/transfer` and the panel object to `POST /api/robust` on the running local service. Both accept `application/json` and return the same result objects shown above. The request limits are 24 MiB and 4 MiB, respectively. The desktop client supplies the active session header. Use the Python functions for offline scripts.

To check the local dispatch logic in Python without opening a network connection, run these assertions after the examples above.

```python
from tianhao.server import action

assert action("transfer", json.loads(transfer_json)) == native
assert action("transfer", json.loads(blend_json)) == blended
assert action("robust", json.loads(panel_json)) == panel
```
