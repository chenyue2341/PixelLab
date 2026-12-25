"""Point operations on encoded sRGB uint8 RGB(A); alpha is never transformed."""

import cv2
import numpy as np


def luma(image):
    return cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)


def byte(values):
    return np.clip(np.rint(values), 0, 255).astype(np.uint8)


def map_rgb(image, lut):
    result = image.copy()
    result[..., :3] = cv2.LUT(image[..., :3], lut)
    if image.shape[2] == 4:
        hidden = image[..., 3] == 0
        result[hidden] = image[hidden]
    return result


def shift_luma(image, delta):
    """Add the same signed shift to all three channels, saturating at gamut edges."""
    result = image.copy()
    if image.shape[2] == 4:
        delta = np.where(image[..., 3] == 0, 0, delta)
    for channel in range(3):
        result[..., channel] = np.clip(image[..., channel] + delta, 0, 255)
    return result


def light(image, sense=0, brightness=0, ev=0, contrast=0):
    """Exposure (linear) -> light response -> offset -> contrast around 128."""
    if not (-3 <= ev <= 3 and all(-100 <= v <= 100 for v in (sense, brightness, contrast))):
        raise ValueError("光照参数超出范围")
    levels = np.arange(256, dtype=float)
    if ev:
        x = levels / 255
        linear = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055)**2.4)
        y = np.minimum(linear * 2**ev, 1)
        encoded = np.where(y <= .0031308, 12.92*y, 1.055*y**(1/2.4) - .055)
        image = map_rgb(image, byte(encoded * 255))
    if sense:
        weights = np.interp(levels, [0, 64, 128, 192, 255], [0, 48, 36, 12, 0])
        delta = np.rint(weights * sense / 100).astype(np.int16)
        image = shift_luma(image, delta[luma(image)])
    if brightness or contrast:
        shifted = np.clip(levels + brightness, 0, 255)
        image = map_rgb(image, byte(128 + (shifted - 128) * (1 + contrast / 100)))
    return image
