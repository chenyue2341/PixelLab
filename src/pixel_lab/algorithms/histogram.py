"""Visible-pixel luma counts, empirical CDF and minimum-corrected equalization."""

import numpy as np

from pixel_lab.algorithms.tone import byte, luma, shift_luma


def distribution(image):
    levels = luma(image)
    visible = levels if image.shape[2] == 3 else levels[image[..., 3] != 0]
    counts = np.bincount(visible.ravel(), minlength=256)
    cumulative = np.cumsum(counts, dtype=np.int64)
    return counts, cumulative / max(1, cumulative[-1])


def equalize(image):
    counts, _ = distribution(image)
    used = np.flatnonzero(counts)
    if len(used) < 2:
        return image
    # Compute the normalized CDF difference in counts to avoid cancellation.
    cumulative = np.cumsum(counts, dtype=np.int64)
    start = cumulative[used[0]]
    lut = byte(255 * (cumulative - start) / (cumulative[-1] - start))
    levels = luma(image)
    return shift_luma(image, lut[levels].astype(np.int16) - levels)
