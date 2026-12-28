# Release verification

## Device calibration in 1.5.0

The upload regression combines five bundled fields in one RGB TIFF, inserts a blank image, then supplies a single PNG. It checks that automatic, forced RGB, forced BGR and raw processing match direct Python calls. The retained indices are 0 and 2. The tests also cover truncated transfers, invalid modes, empty files and trailing bytes. To repeat the check from the repository root, run `python -m unittest discover -s tests -p test_device_upload.py`.

## Original release

Tianhao 1.0.0 was checked at three boundaries. The tests concern computation and software behaviour. The twelve bundled ADEL images are development examples and are not an evaluation set.

| Check | Reference | Result |
|---|---|---|
| Printed imaging ratios | Shi et al., Table 1, 36 paired lesion rows | 72 numerical cells matched. Recalculation from the displayed means agreed to rounding, with a largest absolute difference of 0.005. |
| Relative ranks and deletion ranges | Independently computed average ranks on 35 sets with ties and repeat observations | Maximum absolute discrepancy below 10⁻¹² |
| Fixed-arm tissue matching | Linear sum assignment on 108 allocations | Identical minimum total cost to numerical precision |
| Two-sided paired signs | 881 exact binomial calculations | Maximum absolute discrepancy below 10⁻¹² |
| Optical projection | Double-precision normal equations on 36 development images | Maximum absolute mean DAB difference below 2.1 × 10⁻⁷ |
| Compact tree arrays | Predictions from both fitted scikit-learn estimators | Agreement to 10⁻¹² on 416 overview images and 9,940 fields |
| Browser workflow | Reference image review, candidate reversal, four selection rules, token sheets, paired return, restoration and reporting | Completed in Chrome on Windows. Layout checks included widths from 320 to 1,500 pixels. |
| Optional provider | An instrumented loopback endpoint and a local Qwen2.5-1.5B-Instruct Q4_K_M server | The request matched the preview. Eight final local requests on two count fixtures returned valid identifier sets. This checks the connector and response format. |
| Packaged execution | Two independent processes in a Unicode directory, four clients and 52 repeated measurements | Source and executable votes agreed exactly. Both sessions stopped and closed their ports. |

Run `python -m unittest discover -s tests -v` for the bundled regression checks. They use the supplied data, numerical fixtures and a local provider stub. No external account or model service is needed.

