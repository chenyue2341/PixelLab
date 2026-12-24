"""Lossless rotations of RGB and RGBA images."""

import numpy as np


def rotate(image: np.ndarray, degrees: int) -> np.ndarray:
    """Rotate clockwise in quarter turns, preserving every channel."""
    if degrees % 90:
        raise ValueError("旋转角度必须是 90° 的整数倍")
    turns = (degrees // 90) % 4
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
