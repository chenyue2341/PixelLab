"""Gaussian smoothing and unsharp masking of uint8 RGB(A) documents."""

from math import ceil

import cv2
import numpy as np


def gaussian(rgb, alpha, sigma):
    """Normalized convolution at straight-alpha edges. RGB is float32."""
    size = 2 * ceil(3 * sigma) + 1

    def blur(values):
        return cv2.GaussianBlur(values, (size, size), sigma, sigmaY=sigma,
                                borderType=cv2.BORDER_REFLECT_101)

    if alpha is None:
        return blur(rgb)
    # A common factor of 255 cancels. Avoid broadcasting strided channel
    # arrays during multiplication and division on full-resolution previews.
    weights = cv2.merge([alpha] * 3)
    weighted = blur(cv2.multiply(rgb, weights))
    coverage = blur(alpha)
    # No contributing pixel implies a zero numerator as well.
    coverage[coverage == 0] = 1
    return cv2.divide(weighted, cv2.merge([coverage] * 3))


def detail(image, sharpen=0, smooth=0):
    """Smooth first, then boost residuals. Strengths range from 0 to 100."""
    if not (0 <= sharpen <= 100 and 0 <= smooth <= 100):
        raise ValueError("细节强度超出范围")
    if not (sharpen or smooth):
        return image

    sigma = 0.04 * smooth
    radius = ceil(3 * sigma)
    if sharpen:
        radius += 4  # ceil(3 * 1.2). Both stages need their full neighbourhood.
    result = image.copy()
    rows = max(1, 524288 // image.shape[1])
    for start in range(0, len(image), rows):
        stop = min(start + rows, len(image))
        top = max(0, start - radius)
        block = image[top:stop + radius]
        alpha = None
        if image.shape[2] == 4:
            rgb = cv2.cvtColor(block, cv2.COLOR_RGBA2RGB)
            alpha = cv2.extractChannel(block, 3).astype(np.float32)
        else:
            rgb = block
        rgb = rgb.astype(np.float32)
        if smooth:
            rgb = gaussian(rgb, alpha, sigma)
        if sharpen:
            low = gaussian(rgb, alpha, 1.2)
            gain = sharpen / 50
            rgb = cv2.addWeighted(rgb, 1 + gain, low, -gain, 0)
        core = slice(start - top, stop - top)
        pixels = cv2.add(rgb[core], 0, dtype=cv2.CV_8U)
        if alpha is None:
            result[start:stop] = pixels
        else:
            rgba = cv2.cvtColor(pixels, cv2.COLOR_RGB2RGBA)
            rgba[..., 3] = block[core, :, 3]
            cv2.copyTo(rgba, rgba[..., 3], result[start:stop])
    return result
