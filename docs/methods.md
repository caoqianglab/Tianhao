# From pixels to a matched allocation

Tianhao organises a tissue experiment around three separate quantities. The image classifier describes staining. The imaging assay describes the distribution of reported ratios by grade. Returned readings describe a particular experiment. Only the last quantity is measured on the allocated specimens.

## Image unit and scale

Use one scale per project. The **overview** model uses the PNG files in ADEL version 0.2. These images summarise tissue over a much larger area than the 1,024 × 1,024 fields in the **40× field** model. The latter was developed using the training portion of the HER2-IHC-40x WSI-based split. The archive labels are 0, 1+, 2+ and 3+. A 2+ image remains in its own category. A class vote is an empirical model output, without calibration to a clinical probability.

The viewer expects a single exported plane, with at least 64 pixels per side, at most 32 million pixels, a long-to-short ratio no larger than ten and no more than 24 MiB. Supported containers are PNG, JPEG, BMP, single-plane TIFF and WebP. The decoder reads the actual byte format. Use a slide viewer to export an appropriate field from a pyramid.

Orientation follows EXIF. Transparency is flattened against white. Each dimension is rounded to a multiple of 12 after restricting the long side to 576 pixels. The project preserves these RGB pixels with lossless encoding. The program identifies duplicate analysis images by SHA-256 over the shape string and pixel bytes. Because this occurs before masking, masking cannot turn a repeated image into a fresh specimen.

## Optical measurements

Per-channel references are empirical 98.5th percentiles in the retained area, bounded between 220 and 255. Optical density is the positive part of log((reference + 1)/(pixel + 1)). The least-squares projection uses haematoxylin (0.650, 0.704, 0.286) and DAB (0.268, 0.570, 0.776) directions. Negative coefficients are truncated at zero.

Pixels must have a maximum channel above 35, a minimum above 9, total optical density above 0.095 and either a channel range of at least 11 or a summed density above 0.38. Every image must contain at least 256 retained pixels and cover at least 0.2% of the frame. Near-uniform and effectively grey fields are rejected. The optical summary uses these pixels, including any in tiles below the local coverage threshold. A brown pixel has DAB above 0.095 and blue minus red optical density above 0.060.

A 12 × 12 lattice summarises regional staining. A tile requires eight foreground pixels and at least 4% coverage for the regional summaries. The peak tile is the eligible tile with highest mean DAB. Masks exclude tiles before computing white reference, tissue area and other features. Tissue fraction always uses the entire frame as its denominator. The map legend is local to the image. Compare numerical DAB values between images.

The 77 features include optical distributions, threshold fractions, local summaries and neighbour differences. The classifier averages 192 extremely randomised trees with square-root feature subsampling, minimum leaf count 3, maximum depth 12 and seed 222. The package stores numerical arrays, with no pickled estimator. Each development script checks predictions against the fitted scikit-learn model at tolerance 10⁻¹². The score shown beside a specimen is the weighted mean of 0, 1, 2 and 3. The alternate model always receives the same features.

Quality flags indicate sparse tissue below 2.5%, dense fields above 93%, fewer than six occupied tiles, a white reference below 230, combined mean neighbour differences below 0.016, or eight or more features outside their development ranges. Flags prompt review. They do not automatically change eligibility. Tissue segmentation does not identify invasive tumour or membrane completeness.

## Assay and compound tables

An imaging file contains `subject,grade,ratio` and optionally `reference`. A subject may have repeated rows at one grade. Compute each subject's mean ratio separately in each channel, then assign (average rank − 0.5) / N across all subjects. Take the mean of these relative ranks within each grade. At least two subjects are required for each grade. The comparator must be measured on the same rows.

The compound audit accepts `candidate,energy,kd_nm`. Use one modelling protocol and one experimental assay per table. pKᴅ = 9 − log₁₀(Kᴅ in nM). Pairwise concordance counts pairs whose energy difference and measured Kᴅ difference have the same sign. A zero difference in either measure is a tie. Concordance excludes ties and the interface shows up to 100 reversed pairs. The supplied four compounds were selected by the source authors. Their descriptive agreement concerns those four measurements.

## Panel construction

Give all images of a specimen the same code. Equal-weight averaging produces one vector of four votes for each active code. A held-out image contributes no weight. Match codes to the appropriate biological unit before allocation.

| Profile | Four weights |
|---|---|
| Probe | Grade-specific mean ranks of the probe |
| Comparator | Grade-specific mean ranks of the paired comparator |
| Probe − comparator | 0.5 plus half the grade-specific difference of mean ranks |
| Ordinal IHC | 0, 1/3, 2/3 and 1 |

Each index is a dot product of the specimen vote vector with the chosen weights. A budget of k pairs selects the lowest and highest k distinct specimens. The program orders scores rounded to twelve decimal places, resolving ties by a digest of the sorted constituent fingerprints. Boundary ties are displayed. A completely flat allocation cannot be locked. Within each arm, sort by tissue fraction and pair corresponding positions. This minimises the total absolute difference of fractions across the fixed sets.

Selection stability is the fraction of leave-one-subject-out profiles that retain a selected specimen in its initial arm. Each omission recalculates all relative ranks. The comparison table also recomputes selection after changing the rule or image classifier. Retention requires the same arm. Reversal requires the opposite arm. A specimen may instead move to reserve. These sensitivity analyses quantify different dependencies.

## Readout and privacy

Locking creates a random, position-indexed permutation of the selected specimens and unique random tokens. The blind file contains position, token and empty signal columns. The private key links a token to the code, arm and pair. Tokens are labels for blinding. File access controls remain the responsibility of the study team.

Return a positive signal per measured token, with an optional paired reference. Leave missing readings blank. A two-channel row requires either both readings or neither. The program checks unknown tokens, duplicates, position inconsistencies and nonpositive values. A complete pair contributes log₂(upper) − log₂(lower). With two channels, subtract the comparator log ratio from the probe log ratio within each complete pair. Two-sided exact sign tests exclude absolute differences no larger than 10⁻¹². The null assigns probability 0.5 to each sign among independent non-tied pairs. Empty and all-tied contrasts have no sign-test p value.

The optional review connector sends a user-inspectable count summary and a fixed set of checks to a selected provider. It accepts only three distinct, valid card identifiers and renders local card text. It cannot modify a measurement, assignment or test. The browser sends a key to the local process for the requested call. Credentials do not enter saved files. Use approved destinations and de-identified research material. Session files are private and unencrypted.

## Rebuild the two image models

Use Python 3.11 on Windows. See [source data](../DATA_NOTICE.md) for permanent links. The ADEL file is `her2_dataset.zip` and the second archive is `her2-ihc-40x-wsi.zip`. The scripts verify the source archives before processing.

```powershell
python -m pip install -r methods/requirements.txt
python methods/develop.py D:\data\her2_dataset.zip results\overview --example
python methods/fields.py D:\data\her2-ihc-40x-wsi.zip results\field
python methods/reference.py D:\data\PMC9835228.xml results\ark2.csv --audit results\ratios.csv
```

The overview script sorts each grade on SHA-256 of `Tianhao-01|` followed by the image filename. After eligibility checks, the first round(0.40 × group size) images are reserved for evaluation. All twelve example images come from the development partition. For fields, the archive's WSI-based training and test files stay apart. The separate patch-split archive is never appended to either source. The optional `methods/archive_audit.py` checks byte reuse across the source partitions.

The scripts write into the specified output directory. Adding `--deploy` to an image script deliberately replaces the corresponding model and training fingerprints in a source checkout. For a fresh build of the Windows distribution use `python -m pip install -r build-requirements.txt` and `.\build.ps1`. Keep the entire output directory together.

