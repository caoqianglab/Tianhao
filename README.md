# Tianhao

**Digital pathology for HER2 peptide imaging**

[Download Windows x64](https://github.com/caoqianglab/Tianhao/releases/download/v1.5.0/Tianhao-1.5.0-Windows-x64.zip) · [Source archive](https://github.com/caoqianglab/Tianhao/releases/download/v1.5.0/Tianhao-1.5.0-Source.zip) · [Checksums](https://github.com/caoqianglab/Tianhao/releases/download/v1.5.0/SHA256SUMS.txt) · [Methods](docs/methods.md) · [Data credits](DATA_NOTICE.md)

A peptide imaging study with room for twenty tissue controls must decide which twenty to reserve. Apparent staining intensity offers a starting point. The decision also depends on how the probe behaves across expression levels, whether several fields represent the same specimen and how much the selection changes when a small reference series loses one observation.

Tianhao brings these decisions into one local workspace. It reads HER2 immunostains at two image scales, connects the four staining categories to a measured probe profile and creates matched control pairs for blinded assessment. Investigators can inspect the tissue that drives an index, challenge the allocation and return new signals by token.

![Tianhao workflow from tissue review to blinded measurement](docs/workflow.svg)

## Transfer a study to another archive

Open **Panel → Transfer study** to estimate four-category probabilities for an unlabelled batch. Supply a reference table of optical measurements and its source labels. When available, a second set of probabilities can be combined with the optical estimate. The [transfer guide](docs/transfer.md) gives both input schemas and a Python example.

**Starting with images from a different scanner?** Choose **Device calibration** inside Transfer study. Read single images or multi-plane RGB TIFFs as a batch, inspect the evidence for the red and blue channel order and review any density adjustment. The export places the original and corrected measurements side by side. Supply a labelled source to estimate grades and trace each prediction to its original file index. See [Calibrate incoming images](docs/transfer.md#calibrate-incoming-images).

The ordinal model estimates each boundary between adjacent grades separately when the source covers all four grades and the target has at least 24 distinct optical profiles. The [transfer guide](docs/transfer.md) describes the evidence required at each boundary. **Predictions CSV** gives the probability of each grade, the leading grade and the difference between the probability of 2+ and that of its strongest competitor. A margin close to zero identifies specimens whose ordering may change with a small shift in the evidence. See the [release notes](CHANGELOG.md) for the version history.

For breast HER2 grades, the same dialogue also evaluates a fixed panel of two lower and two upper controls. It compares the selection with the best available separation over participant omissions in both the probe and paired tracer profiles. The output identifies the four specimens and the largest loss of separation. Other staining scales remain separate.

## Start on Windows

1. Download the [Windows ZIP](https://github.com/caoqianglab/Tianhao/releases/download/v1.5.0/Tianhao-1.5.0-Windows-x64.zip). Extract the entire folder.
2. Double-click **Tianhao.exe**. Keep the launcher open while working in the browser. No Python installation or account is required.
3. Choose **Open reference set** to explore twelve development images. Choose **Project → New project** to begin a separate study.
4. Save the private project before closing. Use **End session** to stop the local service.

The browser communicates with a private loopback address. Tissue analysis, assay calculations, pairing, exports and readout work offline. Model review is optional.

## Follow a specimen through the workspace

### 1 · Review the stain

Select **Slide overview** for an image comparable to the ADEL archive or **40× field** for a high-magnification patch comparable to HER2-IHC-40x. Add de-identified images from one acquisition workflow. Review the tissue image and the DAB map together. Choose **Omit peak** to examine dependence on the strongest tile or **Mask** to exclude specific regions. Restore them at any time before locking.

Use **Batch specimen codes** to assign a common code to repeated images of one unit. Their class votes will be averaged before selection. **Project → Check for reused images** compares fingerprints with another project and with the model development sets. Exact matches can be held out together with every field sharing their unit code.

![Tianhao DAB map and optical profile for an ADEL development image](docs/studio.png)

### 2 · Read the probe evidence

The **Assays** view opens with reported tumour-to-breast ratios for HP-Ark2 and a paired FDG comparator. The 36 lesion rows represent 34 people. Two people contributed two lesions each. Tianhao averages repeat measurements within people and displays the subject counts for the four IHC categories, together with the effect of omitting each participant.

Use **Import ratios** to replace this profile with a compatible study. The separate **Ligand rank audit** compares computational energy estimates with measured dissociation constants. This gives a drug discovery team a direct check on the correspondence between a calculated ordering and an experimental assay. In the published four-peptide example, all six pairs have the same ordering. These are selected compounds from a single series.

| Input | Required CSV header | Optional columns |
|---|---|---|
| Probe study | `subject,grade,ratio` | `reference` |
| Ligand series | `candidate,energy,kd_nm` | — |
| Signal return | `token,signal` | `position` and `reference` |
| Pixel fingerprint list | `sha256` | — |

[View the assay workspace](docs/assays.png). Use UTF-8, commas and a decimal point. Imaging ratios and signals must be positive. Grade values are 0, 1+, 2+ or 3+. Each grade needs at least two subjects. Use one energy convention and affinity assay per ligand file.

### 3 · Reserve controls

Set the number of pairs in **Panel**. Choose the probe, comparator, paired rank difference or ordinal IHC profile. **Build panel** ranks distinct specimen codes. The two extremes define disjoint arms. Matching by tissue fraction minimises total absolute mismatch across those arms.

Inspect the gap at each selection boundary. A control with 31/34 stability, for example, remains in its initial arm after 31 of the 34 possible single-subject omissions. Check retention after switching to brown area or the other image model. The underlying images and the individual sensitivity calculations address different sources of variation.

### Keep a comparison across panels

In **Panel**, use **Pair continuity** to remember the current matching, then change the profile or the eligible specimens and rebuild with the same number of pairs. A specimen can stay in the panel while its comparison partner changes. The continuity calculation searches all assignments of the selected upper arm to the selected lower arm, for up to ten pairs. At zero allowance it keeps the greatest number of original comparisons compatible with minimum mean tissue mismatch. A positive allowance is expressed in percentage points of tissue coverage. Export the recommendation separately. The blinded assignment stays unchanged.

For a multi-archive analysis, the [Python workflow](docs/workflow.md) keeps specimen names local to each archive. It performs one grouping of the original fields, treats a matched field as prior use of the whole specimen, and combines all required field readings before decoding a pair. The paired report follows the identities on both sides of each comparison.

### 4 · Return measured signals

Choose **Lock & blind**. Download the blank signal sheet and retain the assignment key separately. A two-channel sheet accepts a comparator measured for the same token. Save the locked project privately.

Upload the completed sheet to **Readout**. The resulting table retains incomplete pairs and computes log₂(upper / lower) on complete pairs. With a comparator, a third column of inference concerns the within-pair difference between the two log ratios. Export the pairs, ranking and measurement table. **Project → Create a report** opens a printable summary.

## Optional model review

Open **Model & API**, choose a provider and confirm its model ID. Paste a key for that request. A local Ollama endpoint and a custom OpenAI-compatible base URL are also available. Inspect the prompt and choose **Send for review**. Tianhao sends aggregate counts and a list of predefined checks. It displays three selected checks from that list. The model has no ability to edit optical results or allocations.

Keys, provider responses and source filenames are excluded from saved projects. Private project files include the analysis images, specimen codes and any locked key. Keep them in approved storage. A new browser tab starts a fresh workspace.

## Scope and verification

- The overview model uses 250 development images. The separate field model uses the WSI-based training partition of HER2-IHC-40x. Both use 77 optical descriptors and 192 extremely randomised trees. The four votes describe research images. An IHC 2+ result stays distinct.
- The image and assay archives describe different populations. Grade links them for control selection. A design index provides a priority for assessment. Measured uptake requires an actual assay.
- The [technical note](docs/methods.md) describes the mask, model reconstruction, rank calculations and exact paired sign test. The [verification record](docs/verification.md) covers checks of numerical accuracy, private project recovery and the Windows build.
- Use for research and laboratory method development. Diagnostic interpretation and treatment decisions require the relevant clinical assessment.

## Run from source

Use 64-bit Python 3.11. From the extracted source directory in PowerShell run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe start.py
```

For a terminal session add `--no-browser` and open the private launch address shown. Run the test suite with `python -m unittest discover -s tests -v` in the configured environment.

## Licence and citation

The [MIT licence](LICENSE) covers the software. See [data and model notices](DATA_NOTICE.md) for third-party attribution and terms. If Tianhao supports your research, please cite the [software release](CITATION.cff) and the original studies contributing measurements or images.

