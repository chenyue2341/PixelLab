"""Cropping and clockwise rotation in RGB/RGBA uint8 pixel coordinates."""

import math

import cv2
import numpy as np


def rotation_size(width: int, height: int, degrees: float) -> tuple[int, int]:
    """Full-resolution bounding box without generating any pixels."""
    if not math.isfinite(degrees):
        raise ValueError("旋转角度必须是有限数值")
    if degrees % 90 == 0:
        return (height, width) if degrees % 180 else (width, height)
    radians = math.radians(degrees % 360)
    c, s = abs(math.cos(radians)), abs(math.sin(radians))
    return math.ceil(width * c + height * s), math.ceil(width * s + height * c)


def expanded_transform(width: int, height: int, degrees: float):
    """Forward affine matrix and (width, height) including pixel footprints."""
    center = ((width - 1) / 2, (height - 1) / 2)
    matrix = cv2.getRotationMatrix2D(center, -degrees, 1.0)
    out_w, out_h = rotation_size(width, height, degrees)
    matrix[0, 2] += (out_w - width) / 2
    matrix[1, 2] += (out_h - height) / 2
    return matrix, (out_w, out_h)


def _affine_rgba(image, degrees):
    height, width, channels = image.shape
    matrix, size = expanded_transform(width, height, degrees)
    if max(width, height, *size) >= 32767:
        raise ValueError("仿射旋转要求输入和输出的边长都小于 32767 像素")

    # Interpolate coverage and premultiplied color with identical weights.
    source = np.empty((height, width, 4), dtype=np.float32)
    source[:, :, :3] = image[:, :, :3]
    if channels == 4:
        source[:, :, 3] = image[:, :, 3]
        source[:, :, :3] *= source[:, :, 3:] / 255.0
    else:
        source[:, :, 3] = 255
    pixels = cv2.warpAffine(source, matrix, size, flags=cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    alpha = pixels[:, :, 3:]
    rgb = pixels[:, :, :3]
    # Convert back to straight RGBA for Qt and Pillow. Never divide by zero.
    rgb *= np.divide(255.0, alpha, out=np.zeros_like(alpha), where=alpha > 0)
    rgb[alpha[:, :, 0] <= 0.5] = 0
    np.clip(pixels, 0, 255, out=pixels)
    return np.rint(pixels, out=pixels).astype(np.uint8)


def rotate(image: np.ndarray, degrees: float) -> np.ndarray:
    """Positive angles turn clockwise. Only oblique angles introduce alpha."""
    if not math.isfinite(degrees):
        raise ValueError("旋转角度必须是有限数值")
    if image.ndim != 3 or image.shape[2] not in (3, 4) or image.dtype != np.uint8:
        raise ValueError("旋转需要 uint8 RGB 或 RGBA 图片")
    if degrees % 90:
        return _affine_rgba(image, degrees % 360)
    turns = int(degrees // 90) % 4
    if turns == 1:
        # (y, x) -> (x, height - 1 - y)
        result = image.transpose(1, 0, 2)[:, ::-1]
    elif turns == 2:
        result = image[::-1, ::-1]
    elif turns == 3:
        result = image.transpose(1, 0, 2)[::-1]
    else:
        result = image
    return result.copy(order="C")


def crop_size(image, box):
    """Validate half-open pixel bounds without allocating the result."""
    left, top, right, bottom = box
    h, w = image.shape[:2]
    if not all(isinstance(n, (int, np.integer)) for n in box) or not (
            0 <= left < right <= w and 0 <= top < bottom <= h):
        raise ValueError("裁剪框必须在图内且至少包含一个像素")
    return right - left, bottom - top


def crop(image, box):
    """Copy all channels without resampling, including RGB under zero alpha."""
    crop_size(image, box)
    left, top, right, bottom = box
    return image[top:bottom, left:right].copy()


def fit_ratio(width, height, ratio):
    """Largest inscribed rectangle, rounding the dependent side to a pixel."""
    if width / height > ratio:
        return max(1, round(height * ratio)), height
    return width, max(1, round(width / ratio))
