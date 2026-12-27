# Image, model and assay provenance

The MIT licence covers the Tianhao source code. The files below retain their source terms. Authors of the source studies have not endorsed the software. The Windows bundle also includes dependency notices.

## Tissue images and model inputs

- **ADEL version 0.2**. Gauhar Dunenova, Natalya Glushkova, Aidos Sarsembayev, Alexandr Ivankov, Elvira Satbayeva, Zhanna Kalmatayeva and Dilyara Kaidarova. [HER2 Breast Cancer Digital Image Dataset](https://doi.org/10.5281/zenodo.15872690). [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Twelve development images are re-encoded in RGB with metadata removed and filenames replaced. The mapping is in `tianhao/assets/examples/provenance.csv`. The overview classifier and the development fingerprints derive from the PNG archive. The training script omits images that fail optical quality control.
- **HER2-IHC-40x**. M. S. Nabi, M. F. A. Fauzi, Z. U. Rehman, H. B. A. Karim, P. L. Cheah, S. F. Chiew and L. M. Looi. [Study](https://doi.org/10.1016/j.dib.2025.111922) and [archive](https://doi.org/10.5281/zenodo.15179608). The field classifier and its training fingerprint list derive from the training images in the WSI-based split. We distribute `fields.npz` and `field_ids.txt` under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). No raw field images are bundled. The image transformation, statistics and model fitting procedure are described in [Methods](docs/methods.md).

The above Creative Commons links include the full terms and warranty disclaimers. Changes to third-party material are described above. The retained model files contain numerical parameters, feature names and bounds. A training fingerprint is the SHA-256 digest of a dimension string and the reduced RGB pixels.

## Measurement sources

- Shi et al. [Molecular imaging of HER2 expression in breast cancer patients using a novel peptide-based tracer 99mTc-HP-Ark2](https://doi.org/10.1186/s12967-022-03865-y), Table 1, 2023. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). `ark2.csv` contains IHC grade, two printed ratios and an arbitrary per-subject code. It preserves repeated lesions. Other clinical fields have been removed.
- Geng et al. [HER2 Targeting Peptides Screening and Applications in Tumor Imaging and Drug Delivery](https://doi.org/10.7150/thno.14302), 2016. `ligands.csv` lists four published numerical observations of calculated energy and measured dissociation constants from Table 2 and the corresponding results text. No article text, artwork or peptide sequences are reproduced.

Please cite the studies supplying the data used in your own work. Their participants and specimens have no asserted cross-study linkage.

