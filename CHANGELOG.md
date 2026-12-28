# Tianhao release history

## 1.5.0 · Device calibration

- Estimate channel order from a single acquisition batch. Compare automatic calibration against forced RGB, forced BGR or stored values. Inspect the evidence, applied optical density gain and warnings.
- Read a multi-plane RGB TIFF as one observation. Average the eligible planes and preserve each plane's quality record. Compare 78 measurements before and after correction on a common row set.
- Run breast grade transfer directly on the retained optical measurements. The JSON result includes calibration details. The prediction table maps estimates to the original input order.

## 1.4.0 · Four-grade transfer

- Transfer study uses separate boundaries between 0 and 1+, 1+ and 2+, and 2+ and 3+. These boundaries give the intermediate grade its own interval. Small batches and incomplete source scales retain the 1.3.0 estimate.
- The result preview shows the leading category. For breast HER2 grades it also shows the signed margin between 2+ and the largest competing probability, in percentage points. Predictions CSV preserves the input row order and includes every target row.
- Both the desktop application and the Python API accept the existing transfer schema. The optional external prediction and the native estimate retain equal weight. The [transfer guide](docs/transfer.md) gives the calculation and examples.
- Earlier calculations remain available in Python through `transport.generalize_13` for 1.3.0 and `transport.estimate` for 1.2.0.

## 1.3.0 · Multi-domain optical consensus

Source-specific ranks, agreement across six optical feature families and a correction for compressed stain distributions support transfer across collections.

## 1.2.0 · Transfer study

A shared interface accepts labelled optical measurements, an unlabelled batch and an optional prediction matrix. A second calculation reserves two controls per arm across alternative tracer profiles.

