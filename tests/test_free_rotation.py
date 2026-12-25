"""Geometry checks use pixel-cell edges and independent inverse sampling."""

import math
from pathlib import Path

import numpy as np
import pytest

from pixel_lab.algorithms.geometry import expanded_transform, rotate
from pixel_lab.state import Document


@pytest.mark.parametrize("degrees", [0, 90, 180, 270, 360])
@pytest.mark.parametrize("channels", [3, 4])
def test_exact_path(degrees, channels, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("A quarter turn reached the interpolation path")

    monkeypatch.setattr("cv2.warpAffine", unexpected)
    image = np.arange(35 * channels, dtype=np.uint8).reshape(5, 7, channels)
    result = rotate(image, float(degrees))
    np.testing.assert_array_equal(result, np.rot90(image, -degrees // 90))
    assert not np.shares_memory(result, image)


@pytest.mark.parametrize("degrees", [15, 30, 45, 73.5, 135, 359.9])
def test_canvas_and_direction(degrees):
    h, w = 61, 123
    pixels = np.zeros((h, w, 3), dtype=np.uint8)
    pixels[28:33, 99:104, 0] = 255
    matrix, (width, height) = expanded_transform(w, h, degrees)
    corners = np.array([[-0.5, -0.5], [w - 0.5, -0.5],
                        [-0.5, h - 0.5], [w - 0.5, h - 0.5]])
    mapped = corners @ matrix[:, :2].T + matrix[:, 2]
    # The padding on each side must be nonnegative and below half a pixel.
    margins = np.r_[mapped.min(0) + 0.5, [width - 0.5, height - 0.5] - mapped.max(0)]
    assert np.all(margins >= -1e-9) and np.all(margins < 0.5 + 1e-9)
    result = rotate(pixels, degrees)
    theta = math.radians(degrees)
    c, s = math.cos(theta), math.sin(theta)
    assert width == math.ceil(w * abs(c) + h * abs(s))
    assert height == math.ceil(h * abs(c) + w * abs(s))
    assert result.shape == (height, width, 4)
    # Subpixel corners can be entirely inside the bilinear footprint near 360°.
    assert np.any(result[:, :, 3] < 255)
    if degrees != 359.9:
        assert result[0, 0, 3] == 0
    # A red patch 40 pixels right of centre travels down for clockwise angles.
    y, x = np.indices((height, width))
    weight = result[:, :, 0].astype(float)
    expected = [(width - 1) / 2 + 40 * c, (height - 1) / 2 + 40 * s]
    np.testing.assert_allclose([np.average(x, weights=weight), np.average(y, weights=weight)],
                               expected, atol=0.1)


def test_premultiplied_edge_and_hidden_color():
    pixels = np.full((19, 47, 4), [0, 255, 0, 0], dtype=np.uint8)
    pixels[:, :23] = [240, 32, 96, 191]
    result = rotate(pixels, 30)
    alpha = result[:, :, 3]
    assert alpha.min() == 0 and alpha.max() == 191
    assert np.any((alpha > 0) & (alpha < 191))
    assert np.all(result[alpha == 0] == 0)
    assert np.all(result[alpha > 0, :3] == [240, 32, 96])


def test_rgb_edges_are_not_black():
    source = np.full((25, 50, 3), 255, dtype=np.uint8)
    result = rotate(source, 45)
    alpha = result[:, :, 3]
    assert alpha[0, 0] == 0 and np.any((alpha > 0) & (alpha < 255))
    assert np.all(result[alpha > 0, :3] == 255)


def test_linear_ramp_interpolation():
    y, x = np.indices((51, 101))
    image = np.stack((2 * x, 4 * y, x + y), axis=-1).astype(np.uint8)
    rotated = rotate(image, 73.5)
    h, w = rotated.shape[:2]
    v, u = np.indices((h, w)) - np.array([h - 1, w - 1])[:, None, None] / 2
    theta = math.radians(73.5)
    sx = u * math.cos(theta) + v * math.sin(theta) + 50
    sy = -u * math.sin(theta) + v * math.cos(theta) + 25
    inside = (sx >= 1) & (sx <= 99) & (sy >= 1) & (sy <= 49)
    expected = np.stack((2 * sx, 4 * sy, sx + sy), axis=-1)
    assert inside.sum() > 4000
    assert np.abs(rotated[inside, :3] - expected[inside]).max() < 0.65
    assert np.all(rotated[inside, 3] == 255)


def test_identity_and_multiple_previews():
    pixels = np.arange(165, dtype=np.uint8).reshape(5, 11, 3)
    doc = Document(Path("sample.png"), pixels)
    for angle in [15, 45, 135, 0, 30, 360]:
        doc.preview_rotation(angle)
    doc.apply()
    assert not doc.dirty and not doc.can_undo and doc.preview is None
    for angle in [30, 45, 73.5]:
        doc.preview_rotation(angle)
    assert doc.preview == 73.5
    doc.apply()
    np.testing.assert_array_equal(doc.current, rotate(pixels, 73.5))
    applied = doc.current
    doc.preview_rotation(15)
    assert doc.preview == 15 and doc.current is applied
    doc.cancel()
    doc.undo()
    assert doc.current is doc.original and not doc.can_undo
    doc.preview_rotation(360)
    doc.apply()
    assert doc.can_redo
    doc.redo()
    assert doc.current is applied
    doc.restore()
    assert doc.current is doc.original
    doc.undo()
    assert doc.current is applied


def test_history_budget_across_expanded_images():
    source = np.zeros((10, 10, 3), dtype=np.uint8)
    doc = Document(Path("a.png"), source, history_bytes=600)
    doc.preview_rotation(45)
    doc.apply()
    assert doc.current.nbytes > 600 and doc.can_undo
    doc.undo()
    assert not doc.can_redo
    np.testing.assert_array_equal(doc.current, source)
