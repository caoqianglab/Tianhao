"""Unlabelled, batch-level colour assessment for brightfield H–DAB images.

Choose the processing mode before looking at grades. The vote quantifies
compatibility with a stain pattern, not the physical order of camera wires.
Always compare a known reference slide when introducing new equipment.
"""
from __future__ import annotations

import hashlib
from io import BytesIO
import warnings

import numpy as np
from PIL import Image, ImageOps

from . import optics, transport
from .optics import InputError

_COLUMNS = (['tissue'] +
            [f'{v}_{k}' for v in ('dab', 'haem', 'share', 'brown', 'density')
             for k in ('mean', 'sd', 'p10', 'p50', 'p75', 'p90', 'p95', 'p99')] +
            ['above_0.05', 'above_0.1', 'above_0.2', 'above_0.4', 'above_0.65',
             'brown_area', 'relative_dab'] +
            [f'{v}_{k}' for v in ('field_dab', 'field_share', 'field_brown')
             for k in ('mean', 'sd', 'p10', 'p50', 'p75', 'p90', 'p95', 'p99')] +
            ['field_hot', 'field_spread', 'dab_edge', 'dab_edge90',
             'haem_edge', 'haem_edge90'])


def _check_size(w, h):
    if min(w, h) < 64 or w*h > optics.LIMIT or max(w, h) > 10*min(w, h):
        raise InputError("Each image plane must be 64 px or larger, up to 32 MP with aspect ratio at most 10:1.")


def _reduce(im):
    w, h = im.size
    _check_size(w, h)
    scale = min(1., 96/max(w, h))
    size = tuple(max(12, 12*round(n*scale/12)) for n in (w, h))
    return np.asarray(im.resize(size, Image.Resampling.BOX))


def _planes(item):
    if isinstance(item, np.ndarray):
        a = item[None] if item.ndim == 3 else item
        if (a.ndim != 4 or a.shape[-1] != 3 or a.dtype != np.uint8
                or not 1 <= len(a) <= 16 or a.size > 3*64_000_000):
            raise InputError("Supply 1 to 16 uint8 RGB planes per specimen, up to 64 MP altogether.")
        _check_size(a.shape[2], a.shape[1])
        return [_reduce(Image.fromarray(rgb)) for rgb in a]
    if not isinstance(item, (bytes, bytearray)) or not 0 < len(item) <= 24*1024**2:
        raise InputError("Choose non-empty images up to 24 MiB each.")
    if not item.startswith((b'II', b'MM')):
        return [_reduce(optics.load_image(item))]
    result = []
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(BytesIO(item), formats=['TIFF']) as im:
                pixels = 0
                first = im.size
                for j in range(17):
                    try:
                        im.seek(j)
                    except EOFError:
                        break
                    _check_size(*im.size)
                    pixels += im.width*im.height
                    if j == 16 or pixels > 64_000_000:
                        raise InputError("Use up to 16 TIFF planes and 64 MP in total per specimen.")
                    if im.mode != 'RGB' or im.size != first:
                        raise InputError("Use equal-sized RGB planes in a TIFF stack.")
                    result.append(_reduce(ImageOps.exif_transpose(im)))
    except InputError:
        raise
    except Exception as exc:
        raise InputError("Cannot decode the RGB TIFF stack.") from exc
    if not result:
        raise InputError("The TIFF file contains no RGB image.")
    return result


def _features(rgb):
    f, m = optics.features(rgb)
    f['tissue'] = m['tissue']
    return [f[k] for k in _COLUMNS], m['white']


def _evidence(rgb, white):
    # Chromaticity of optical density. Tissue selection is symmetric in R/B.
    p = rgb.reshape(-1, 3)
    od = np.maximum(0., optics.LUT[white] - optics.LUT[p])
    total = od.sum(1)
    keep = ((p.max(1) > 35) & (p.min(1) > 9) &
            ((np.ptp(p, axis=1) >= 11) | (total > .38)) & (total > .095))
    # Apply the same contrast floor in both orientations so a channel swap
    # cannot change eligibility in a nearly blank field.
    tissue = od[keep]
    if float(np.std(tissue[:, 1]) + np.std(tissue[:, 0])) < .014:
        raise InputError("Insufficient contrast under channel reversal.")
    r, g, b = (tissue / total[keep, None]).T
    gb, gr = (g-b)**2, (g-r)**2
    # Regularisation bounds the vote of a nearly achromatic observation.
    return float(np.mean((gb-gr)/(.02+gb+gr))), float(np.mean(b-r))


def _decision(stats, mode):
    # One vote per input row, irrespective of its tissue area and plane count.
    evidence, chroma, density = np.asarray(stats).T
    score = float(np.median(evidence))
    agreement = float(np.mean(evidence*np.sign(score) > 0))
    confidence = float(agreement * min(1., abs(score)/.10) * min(1., len(stats)/4))
    flags = []
    certain = len(stats) >= 4 and abs(score) >= .04 and agreement >= .60
    if not certain:
        flags.append("Ambiguous channel evidence. Check a reference slide or specify the order.")
    elif agreement < .80:
        flags.append("Mixed colour evidence. Check batch composition and use a reference slide.")
    inferred = 'BGR' if certain and score < 0 else 'RGB'
    order = inferred if mode == 'auto' else ('BGR' if mode == 'bgr' else 'RGB')
    if mode != 'auto' and certain and inferred != order:
        flags.append("The requested order differs from the batch vote.")
    # Increase shallow optical density only when the chromatic range supports
    # multiple stain mixtures. A largely unstained batch must not be stretched.
    width = float(np.ptp(np.quantile(chroma, [.25, .75])))
    level = float(np.median(density))
    gain = 1.
    if mode != 'raw' and len(stats) >= 4 and (certain or mode != 'auto'):
        ramp = float(np.clip((1.-level)/.3, 0., 1.) * np.clip((width-.06)/.06, 0., 1.))
        gain += ramp * (float(np.clip(1.2 / max(level, .01), 1., 3.))-1.)
    if level < .7 and gain == 1.:
        flags.append("Low optical density. Review the stain on a known control.")
    return dict(mode=mode, order=order, confidence=confidence, agreement=agreement,
                score=score, gain=gain, density=level, chromaIQR=width, warnings=flags)


def prepare(items, mode='auto'):
    """Calibrate one acquisition batch, preserving original and adjusted matrices.

    Each item is encoded image bytes or a uint8 RGB array with H,W,3 or
    planes,H,W,3 axes. A same-size RGB TIFF stack contributes one observation.
    Quality eligibility is determined on stored pixels. Both matrices contain
    exactly the rows in indices (zero-based). Records also list omitted rows.
    """
    if not isinstance(mode, str) or mode not in ('auto', 'rgb', 'bgr', 'raw'):
        raise InputError("Choose auto, rgb, bgr or raw.")
    if isinstance(items, (bytes, bytearray, str, dict)):
        raise InputError("Pass an ordered batch of images.")
    try:
        size = len(items)
    except TypeError:
        raise InputError("Pass a batch with a known image count.") from None
    if not 1 <= size <= 3000:
        raise InputError("Use 1 to 3,000 specimens.")
    records, stats, groups, raw, indices = [], [], [], [], []
    total = 0
    for i, item in enumerate(items):
        if i >= size:
            raise InputError("Image count changed during import.")
        planes = _planes(item)
        total += len(planes)
        if total > 6500:
            raise InputError("Use at most 6,500 image planes per batch.")
        qc, features, evidence, kept = [], [], [], []
        for j, rgb in enumerate(planes):
            plane = dict(plane=j+1, digest=optics.pixel_id(rgb), reason='')
            qc.append(plane)
            try:
                values, white = _features(rgb)
                vote = _evidence(rgb, white)
            except InputError as exc:
                plane['reason'] = str(exc)
                continue
            features.append(values)
            evidence.append((*vote, values[_COLUMNS.index('density_p95')]))
            kept.append((rgb, plane))
        digest = qc[0]['digest'] if len(qc) == 1 else hashlib.sha256(
            ''.join(q['digest'] for q in qc).encode('ascii')).hexdigest()
        records.append(dict(index=i, planes=len(planes), used=len(kept), digest=digest,
                            reason='' if kept else 'No eligible plane.', planesQC=qc))
        if kept:
            indices.append(i)
            raw.append(np.mean(features, axis=0).tolist())
            stats.append(np.mean(evidence, axis=0))
            groups.append(kept)
    if len(records) != size:
        raise InputError("Image count changed during import.")
    if not stats:
        raise InputError("No image passes the tissue and contrast checks.")
    result = _decision(stats, mode)
    if len(indices) < size:
        result['warnings'].append("Some rows have no eligible plane. See the row report.")
    gain = result['gain']
    lut = np.round(256*((np.arange(256)+1.)/256)**gain-1.).clip(0, 255).astype('u1')
    corrected = []
    for group in groups:
        vectors = []
        for rgb, plane in group:
            z = rgb[:, :, ::-1] if result['order'] == 'BGR' else rgb
            z = lut[z]
            try:
                vector, _ = _features(z)
            except InputError:
                # Never drop a different subset in one arm of a comparison.
                z = rgb
                vector, _ = _features(z)
                plane['fallback'] = True
            plane['correctedDigest'] = optics.pixel_id(z)
            vectors.append(vector)
        corrected.append(np.mean(vectors, axis=0).tolist())
    if any(q.get('fallback') for group in groups for _, q in group):
        result['warnings'].append("Some adjusted planes failed quality checks. Original features retained and flagged.")
    result.update(records=records, raw=raw, corrected=corrected, indices=indices,
                  columns=list(_COLUMNS))
    return result


def analyse(X, y, items, base=None, domain=None, mode='auto'):
    """Run calibration and ordinal transfer with optional base predictions."""
    report = prepare(items, mode)
    if base is not None:
        n = len(report['records'])
        base = transport._matrix(base, (n, n), 4, 'base')[report['indices']]
    out = transport.analyse(X, y, report['corrected'], base, domain, 'breast')
    out['calibration'] = report
    return out
