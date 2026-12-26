"""Pixel-level oracles independent of the window, using local system fonts."""

from dataclasses import replace

import numpy as np
import pytest
from PySide6.QtGui import QFontDatabase, QRawFont
from PySide6.QtWidgets import QApplication

from pixel_lab.algorithms.overlay import TextStyle, render_text, text_font


@pytest.fixture(scope="module", autouse=True)
def gui():
    app = QApplication.instance() or QApplication([])
    yield app


def test_chinese_english_multiline():
    source = np.zeros((220, 520, 3), np.uint8)
    style = TextStyle(size=52)
    cn, first = render_text(source, "图像", style)
    en, _ = render_text(source, "PixelLab", style)
    both, box = render_text(source, "图像\nPixelLab", style)
    assert cn.any() and en.any() and not np.array_equal(cn, en)
    # Distinct Chinese characters must not collapse to the same missing glyph.
    assert QRawFont.fromFont(text_font(style)).supportsCharacter(ord("中"))
    other, _ = render_text(source, "像图", style)
    assert not np.array_equal(cn, other)
    assert box[3] > first[3]
    assert both[:110].any() and both[110:].any()
    assert np.any((both > 0) & (both < 255))
    assert not source.any()


def test_style_and_fallback():
    blank = np.zeros((150, 500, 3), np.uint8)
    style = TextStyle(size=41)
    normal, _ = render_text(blank, "Signal", style)
    for option in (dict(size=60), dict(bold=True), dict(italic=True),
                   dict(family=QFontDatabase.systemFont(QFontDatabase.FixedFont).family())):
        pixels, _ = render_text(blank, "Signal", replace(style, **option))
        assert not np.array_equal(pixels, normal)
    fallback, _ = render_text(blank, "中文", replace(style, family="Missing-Family-24"))
    assert fallback.any()


@pytest.mark.parametrize("channels,alpha", [(3, 255), (4, 0), (4, 97), (4, 255)])
def test_source_over(channels, alpha):
    original = np.full((130, 180, channels), [13, 69, 239, alpha][:channels], np.uint8)
    before = original.copy()
    style = TextStyle(size=64, color=(245, 128, 12), opacity=128)
    mask_source = np.zeros((130, 180, 4), np.uint8)
    mask, _ = render_text(mask_source, "Aa中", TextStyle(size=64), (7, 9))
    coverage = mask[..., 3]
    assert coverage.max() == 255 and np.any((coverage > 0) & (coverage < 255))
    actual, _ = render_text(original, "Aa中", style, (7, 9))
    np.testing.assert_array_equal(actual[coverage == 0], before[coverage == 0])
    np.testing.assert_array_equal(original, before)
    # Independent normalized floating point source-over on every covered pixel.
    a = np.rint(coverage[coverage > 0].astype(float) * 128 / 255)[:, None] / 255
    b = (1 - a) * alpha / 255
    expected = (a * style.color + b * before[coverage > 0, :3]) / (a + b)
    np.testing.assert_allclose(actual[coverage > 0, :3], expected, atol=.500001)
    if channels == 4:
        np.testing.assert_array_equal(actual[coverage > 0, 3], np.rint(255 * (a + b)).ravel())


@pytest.mark.parametrize("position", [(-27, -16), (39, 20), (0, 0), (-22, 3)])
def test_clip(position):
    style = TextStyle(size=42, italic=True)
    pixels = np.zeros((44, 60, 3), np.uint8)
    small, _ = render_text(pixels, "汉A", style, position)
    x, y = position
    big, _ = render_text(np.zeros((180, 230, 3), np.uint8), "汉A", style, (x + 50, y + 50))
    assert small.any()
    np.testing.assert_array_equal(small, big[50:94, 50:110])


def test_tiny():
    image = np.array([[[153, 89, 11, 0]]], np.uint8)
    larger, _ = render_text(np.zeros((48, 48, 4), np.uint8), "W", TextStyle(size=32), (0, 0))
    y, x = np.argwhere(larger[..., 3] == 255)[0]
    pixel, _ = render_text(image, "W", TextStyle(size=32), (-int(x), -int(y)))
    assert pixel.tolist() == [[[255, 255, 255, 255]]]


@pytest.mark.parametrize("text,opacity,position", [
    ("", 255, None), (" \n\t", 255, None), ("字", 0, None), ("字", 100, (-500, 4)),
    ("字", 50, (22, 22)),
])
def test_identity(text, opacity, position):
    src = np.zeros((22, 22, 3), np.uint8)
    result, _ = render_text(src, text, TextStyle(opacity=opacity), position)
    np.testing.assert_array_equal(result, src)


@pytest.mark.parametrize("kwargs", [dict(size=0), dict(size=2049), dict(size=1.5),
                                     dict(color=(1, 2)), dict(color=(256, 0, 0)),
                                     dict(opacity=-1), dict(opacity=256), dict(family=" ")])
def test_bad_style(kwargs):
    with pytest.raises(ValueError):
        TextStyle(**kwargs)


def test_same_color_and_opaque_alpha():
    white = np.full((120, 330, 4), 255, np.uint8)
    result, _ = render_text(white, "同色 Same", TextStyle())
    np.testing.assert_array_equal(result, white)
    black = np.zeros((120, 330, 3), np.uint8)
    result, _ = render_text(black, "同色 Same", TextStyle(color=(0, 0, 0)))
    np.testing.assert_array_equal(result, black)


def test_large_multiline_matches_crop():
    # Cross multiple blend tiles. The crop starts in the middle of a glyph.
    rgb = np.zeros((820, 1024, 3), np.uint8)
    style = TextStyle(size=230, color=(63, 117, 208), opacity=164)
    full, _ = render_text(rgb, "字 Lab\nAlpha\n编辑", style, (19, 13))
    part, _ = render_text(rgb[200:720, 140:780], "字 Lab\nAlpha\n编辑", style, (-121, -187))
    np.testing.assert_array_equal(part, full[200:720, 140:780])
    assert part.any()


def test_invalid_inputs():
    rgb = np.zeros((2, 2, 3), np.uint8)
    with pytest.raises(ValueError):
        render_text(rgb, "x", TextStyle(), (1.25, 2))
    for image in (rgb.astype(float), rgb[..., :2], rgb[:0], rgb[..., 0]):
        with pytest.raises(ValueError):
            render_text(image, "x", TextStyle())
    for bad in (None, "x"*4097, "\0"):
        with pytest.raises(ValueError):
            render_text(rgb, bad, TextStyle())
